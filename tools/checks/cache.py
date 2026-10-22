"""Reuse a check's last passing result while everything it read is unchanged.

The invariant: a receipt row marked `reused_from` means that every file the
check read, every directory it listed, every path it probed, every
environment variable it or the runner names, the inputs declared below for
the programs a trace cannot see, and the runner's outside fingerprint are
byte-identical to an earlier run in which the check executed and passed.
That run's logs are copied into the new receipt and its metrics recomputed
from them, and the files it wrote must still hold what it wrote.

What a check read comes from `tools/checks/trace.py`, recorded while the
check really runs, never from a hand-kept list. A trace that cannot vouch
for a run (a process that left no record, a program outside `SPAWNS`, a
file read and then rewritten, a directory that changed while the run
went on) stores nothing, and the check runs again next time. Entries are
written only from rows that executed, never from a reused row, so
`reused_from` always names a run where the check executed; every reuse
re-checks the whole entry, so reuse may chain without a limit.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import threading
from typing import Any, Callable, TypeAlias

JsonObject: TypeAlias = dict[str, Any]

# The entry format; a new one misses every old entry.
VERSION = 1
# Set to 1, the runner reuses nothing (`--fresh` does the same).
NO_REUSE = 'TES3ES_NO_REUSE'
TRACE = 'TES3ES_TRACE'

# Checks never reused, and why.
NEVER: dict[str, str] = {
    'build': 'tes3conv, rsync and the archive tool read and write out of sight, '
             'and its out/ files are the product, not a report',
}
# The programs other than Python a check's Python code may start and still
# be reused; each one's inputs are declared in `declared`. Python children
# are traced themselves. A program started from a recipe's shell is
# covered by the justfile, which every key holds
# (tests/test_check_cache.py pins the programs the recipes start).
SPAWNS: dict[str, frozenset[str]] = {
    'spell': frozenset({'just', 'hunspell'}),
    'doc-paths': frozenset({'git'}),
}
# The environment every key holds, besides the names a trace saw read:
# what the recipes, hunspell and Python itself read before any hook.
ENV_NAMES: tuple[str, ...] = ('MW_DATA', 'OPENMW_DATA', 'DICPATH', 'DICTIONARY', 'WORDLIST',
                              'PATH', 'HOME', 'LANG', 'LANGUAGE', 'TZ')
ENV_PREFIXES: tuple[str, ...] = ('LC_', 'PYTHON', 'TES3ES_')
ENV_SKIP: frozenset[str] = frozenset({TRACE, NO_REUSE})
# Repository files every key holds: `just` and bash read the justfile.
ALWAYS: tuple[str, ...] = ('justfile',)


def environment(env: dict[str, str], names: set[str]) -> dict[str, str | None]:
    """The key's environment: the fixed names, every prefixed one, and `names`."""
    chosen = set(ENV_NAMES) | names | {k for k in env if k.startswith(ENV_PREFIXES)}
    return {k: env.get(k) for k in sorted(chosen - ENV_SKIP)}


class Hashes:
    """File digests for one run: seeded from the runner's basis (repository
    files, by relative path) and otherwise remembered by path and stat.
    `still` is for one moment in which nothing moves (the end of a run):
    listings and kinds are then remembered by path too; a lookup during
    the run must see each path as it is when the check's turn comes."""

    def __init__(self, root: Path, seed: dict[str, str] | None = None,
                 still: bool = False) -> None:
        self.root = root
        self.base = str(root)
        self.seed = dict(seed or {})
        self.memo: dict[tuple[str, int, int, int, int], str] = {}
        self.still: dict[tuple[str, str], str | None] | None = {} if still else None
        self.lock = threading.Lock()

    def full(self, path: str) -> str:
        return os.path.join(self.base, path)

    def file(self, path: str) -> str | None:
        """The sha256 of a file, or None when it is not a readable file."""
        if path in self.seed:
            return self.seed[path]
        full = self.full(path)
        try:
            st = os.stat(full)
        except OSError:
            return None
        if not stat.S_ISREG(st.st_mode):
            return 'dir' if stat.S_ISDIR(st.st_mode) else None
        key = (full, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
        with self.lock:
            found = self.memo.get(key)
        if found is None:
            try:
                with open(full, 'rb') as handle:
                    found = hashlib.file_digest(handle, 'sha256').hexdigest()
            except OSError:
                return None
            with self.lock:
                self.memo[key] = found
        return found

    def remembered(self, what: str, path: str, measure: Callable[[str], str | None]) -> str | None:
        if self.still is None:
            return measure(path)
        with self.lock:
            if (what, path) in self.still:
                return self.still[(what, path)]
        found = measure(path)
        with self.lock:
            self.still[(what, path)] = found
        return found

    def listing(self, path: str) -> str | None:
        """A digest of a directory's entry names and kinds, or None."""
        return self.remembered('listing', path, self._listing)

    def _listing(self, path: str) -> str | None:
        try:
            with os.scandir(self.full(path)) as entries:
                names = sorted(f"{e.name}{'/' if e.is_dir() else ''}" for e in entries)
        except OSError:
            return None
        return hashlib.sha256('\0'.join(names).encode('utf-8', 'surrogateescape')).hexdigest()

    def kind(self, path: str) -> str | None:
        """'dir', 'file', 'other' or None for a path that is not there."""
        return self.remembered('kind', path, self._kind)

    def _kind(self, path: str) -> str | None:
        full = self.full(path)
        try:
            mode = os.stat(full).st_mode
        except OSError:
            return 'other' if os.path.lexists(full) else None
        return 'dir' if stat.S_ISDIR(mode) else 'file' if stat.S_ISREG(mode) else 'other'


def declared(name: str, root: Path, env: dict[str, str]) -> dict[str, Any]:
    """The inputs of the programs a check starts that no trace sees."""
    if name == 'doc-paths':
        # tools/checks/doc_paths.py#tracked reads the index through git,
        # and `doc_paths.py#once_tracked` the history HEAD names.
        out = subprocess.run(['git', '-c', 'core.quotepath=false', 'ls-files', '-z'], cwd=root,
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             check=True).stdout
        head = subprocess.run(['git', 'rev-parse', '--verify', '-q', 'HEAD'], cwd=root, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
        return {'git ls-files': hashlib.sha256(out).hexdigest(),
                'git HEAD': head.decode().strip()}
    if name == 'spell':
        # hunspell finds es_ES in the working directory, DICPATH, then its
        # defaults, and reads a personal dictionary from HOME. A store path
        # is its content; anything else is hashed.
        hashes = Hashes(root)
        found: dict[str, Any] = {'hunspell': shutil.which('hunspell', path=env.get('PATH'))}
        places = [str(root)] + [p for p in env.get('DICPATH', '').split(':') if p]
        for place in places:
            if place.startswith('/nix/store/'):
                continue
            for suffix in ('dic', 'aff'):
                path = os.path.join(place, f'es_ES.{suffix}')
                found[path] = hashes.file(path)
        home = env.get('HOME', '')
        for personal in ('.hunspell_default', '.hunspell_es_ES'):
            path = os.path.join(home, personal)
            found[path] = hashes.file(path) if home else None
        return found
    return {}


@dataclass
class Manifest:
    """What one executed check job read and wrote, from its traces."""
    files: set[str] = field(default_factory=set)
    dirs: set[str] = field(default_factory=set)
    probes: set[str] = field(default_factory=set)
    outputs: set[str] = field(default_factory=set)
    env: set[str] = field(default_factory=set)


def relative(root: Path, path: str) -> str:
    """A path as an entry keeps it: relative to the root when inside it.
    Both are normalized absolute paths (the traces' and the runner's), so a
    prefix test answers; `Path.relative_to` cost seconds per run."""
    prefix = str(root).rstrip(os.sep) + os.sep
    return path[len(prefix):] if path.startswith(prefix) else path


def manifest(name: str, folder: Path, root: Path, started_ns: int, repository: set[str],
             written: set[str]) -> Manifest | str:
    """The job's manifest from its trace folder, or why it cannot vouch.

    `started_ns` is when the job started (time.time_ns). `repository` holds
    the files the runner's basis compares before and after the run (a
    change to one fails the run); any other input changed since the job
    started cannot vouch. `written` are files the job writes out of its
    traces' sight (absolute paths): outputs, never inputs."""
    starts = {p.stem for p in folder.glob('*.start')}
    records: list[JsonObject] = []
    for path in folder.glob('*.json'):
        records.append(json.loads(path.read_text()))
    if starts != {str(r['pid']) for r in records}:
        return 'a traced process left no record'
    if not records:
        return 'no Python process was traced'
    allowed = SPAWNS.get(name, frozenset())
    children: dict[int, int] = {}
    for record in records:
        children[record['ppid']] = children.get(record['ppid'], 0) + 1
    reads: dict[str, int] = {}
    writes: dict[str, int] = {}
    result = Manifest()
    traces = str(folder.parent) + os.sep  # the run's own trace files are no output
    for record in records:
        if record['problems']:
            return f"trace problem: {record['problems'][0]}"
        pythons = 0
        for argv in record['spawned']:
            program = os.path.basename(argv[0]) if argv else ''
            if program.startswith('python'):
                pythons += 1
            elif program not in allowed:
                return f'started {program}, which has no declared inputs'
        if children.get(record['pid'], 0) < pythons:
            return 'a Python child was not traced'
        for table, merged in ((record['reads'], reads), (record['writes'], writes)):
            for path, stamp in table.items():
                if not path.startswith(traces):
                    merged[path] = min(stamp, merged.get(path, stamp))
        result.dirs.update(record['listed'])
        result.probes.update(record['probed'])
        result.env.update(record['env'])
        result.files.update(record['modules'])
    for path, stamp in reads.items():
        if path in writes:
            if stamp < writes[path]:
                return f'read and then rewrote {relative(root, path)}'
            continue  # it read what it wrote itself
        result.files.add(path)
    result.outputs = {p for p in set(writes) | written if os.path.isfile(p)}
    result.files -= result.outputs | written
    for path in result.files:
        if relative(root, path) in repository:
            continue
        try:
            if os.stat(path).st_ctime_ns >= started_ns:
                return f'{relative(root, path)} changed while the check ran'
        except OSError:
            pass
    for directory in result.dirs:
        try:
            if os.stat(directory).st_mtime_ns >= started_ns:
                return f'{relative(root, directory)} changed while the check ran'
        except OSError:
            pass
    result.probes -= result.files | result.outputs | result.dirs | set(writes)
    return result


def key_parts(name: str, command: list[str], fingerprint: JsonObject, env: dict[str, str],
              names: set[str], root: Path) -> JsonObject:
    """The parts of a key that come from the run, not from the trace."""
    return {'version': VERSION, 'check': name, 'command': command,
            'fingerprint': fingerprint, 'env': environment(env, names),
            'declared': declared(name, root, env)}


def entry_path(cache: Path, name: str) -> Path:
    return cache / f'{name}.json'


def logs(cache: Path, name: str) -> tuple[Path, Path]:
    return cache / f'{name}.stdout.log', cache / f'{name}.stderr.log'


def store(cache: Path, name: str, command: list[str], found: Manifest, fingerprint: JsonObject,
          env: dict[str, str], root: Path, hashes: Hashes, receipt: str,
          stdout: Path, stderr: Path) -> None:
    """Save one executed, passing check's entry and its logs."""
    entry = key_parts(name, command, fingerprint, env, found.env, root)
    rel = sorted({relative(root, p) for p in found.files} | set(ALWAYS))
    entry['files'] = {p: hashes.file(p) for p in rel}
    entry['dirs'] = {p: hashes.listing(p) for p in sorted(relative(root, d) for d in found.dirs)}
    entry['probes'] = {p: hashes.kind(p) for p in sorted(relative(root, d) for d in found.probes)}
    entry['outputs'] = {p: hashes.file(p) for p in sorted(relative(root, o) for o in found.outputs)}
    entry['receipt'] = receipt
    cache.mkdir(parents=True, exist_ok=True)
    out, err = logs(cache, name)
    shutil.copyfile(stdout, out)
    shutil.copyfile(stderr, err)
    entry['logs'] = {'stdout': hashes.file(str(out)), 'stderr': hashes.file(str(err))}
    temporary = entry_path(cache, name).with_suffix('.tmp')
    temporary.write_text(json.dumps(entry, ensure_ascii=False, indent=1) + '\n')
    temporary.replace(entry_path(cache, name))


def drop(cache: Path, name: str) -> None:
    entry_path(cache, name).unlink(missing_ok=True)


def lookup(cache: Path, name: str, command: list[str], fingerprint: JsonObject,
           env: dict[str, str], root: Path, hashes: Hashes) -> tuple[JsonObject | None, str]:
    """(the entry that still holds, or None; why it missed). A damaged
    entry, or a declared input that cannot be read, is a miss."""
    if name in NEVER:
        return None, 'never reused'
    try:
        entry = json.loads(entry_path(cache, name).read_text())
    except (OSError, ValueError):
        return None, 'no entry'
    try:
        return holds(cache, name, command, fingerprint, env, root, hashes, entry)
    except (OSError, ValueError, KeyError, TypeError, AttributeError,
            subprocess.CalledProcessError) as error:
        return None, f'entry unusable: {error!r}'


def holds(cache: Path, name: str, command: list[str], fingerprint: JsonObject,
          env: dict[str, str], root: Path, hashes: Hashes,
          entry: JsonObject) -> tuple[JsonObject | None, str]:
    if entry.get('version') != VERSION or entry.get('check') != name:
        return None, 'entry format'
    if entry.get('command') != command:
        return None, 'command changed'
    if entry.get('fingerprint') != fingerprint:
        return None, 'outside inputs changed'
    names = {k for k in entry.get('env', {})}
    if entry.get('env') != environment(env, names):
        return None, 'environment changed'
    checks: list[tuple[str, Callable[[str], Any]]] = [
        ('files', hashes.file), ('outputs', hashes.file), ('dirs', hashes.listing),
        ('probes', hashes.kind)]
    for part, measure in checks:
        for path, value in entry.get(part, {}).items():
            if measure(path) != value:
                return None, f'{part[:-1]} changed: {path}'
    if entry.get('declared') != declared(name, root, env):
        return None, 'declared inputs changed'
    out, err = logs(cache, name)
    if (hashes.file(str(out)) != entry['logs']['stdout']
            or hashes.file(str(err)) != entry['logs']['stderr']):
        return None, 'cached logs damaged'
    return entry, 'hit'
