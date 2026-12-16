"""Reuse a check's last passing result while everything it read is unchanged.

The invariant: a receipt row marked `reused_from` means that every file the
check read (the source of every module it imported, its own entry module
included), every directory it listed (the import system's included), every
path it probed, the status of every regular file it stat'ed for more
than its kind (trace.py#fields), every environment variable it or the
runner names, the inputs declared below for the programs a trace cannot see (sampled while
the check ran), the programs its commands may start (`programs`), and the
runner's outside fingerprint are byte-identical (a module the check only
imported, code-identical: tools/build/inputs.py#code_digest) to an earlier run in which
the check executed and passed, or ended as a draft layer's check whose
summary parsed (tools/checks/runner.py#is_draft): a draft's findings make
it exit non-zero and gate nothing. A listing or probe tells a symbolic link
from what it points to. That run's logs and exit code are copied into the
new receipt and its metrics recomputed from them, so a layer that stops
being a draft fails on a reused non-zero exit; and the files it wrote, traced or
declared for a program no trace sees (tools/checks/runner.py#declared_outputs),
must still hold what they held when it ended. With a shell startup file
set (`STARTUP`), nothing is reused. A module's byte code is keyed only
when the run did not compile it (`private_byte_code`).

A commit passes on reuse (`just check-quick`, run by `just precommit`). A
release runs the full `just check`, where every check executes, and
`--ratchet` refuses a receipt with a reused row
(tools/checks/runner.py#reused), TOOL-0440. A gap in this invariant can
pass a commit, but not a release or a ratchet change.

The unit tests are the one job whose key is declared, not traced: they run
git in throwaway repositories and child processes no trace sees, and a test
reads fixtures, not the real tree (TOOL-0523). Their key (`unit_inputs`)
holds the code, the tests, the recipes and the real files a
test still reads on purpose; a passing run with an unchanged key is reused
by `--reuse` alone, and a failing one drops the entry (TOOL-0790). A test
that reads a real file the key misses can pass a commit on reuse, not a
release.

What a check read comes from `tools/checks/trace.py`, recorded while the
check really runs, never from a hand-kept list. A trace that cannot vouch
for a run (a process that left no record, a program outside `SPAWNS`, a
file read and then rewritten, a directory that changed while the run
went on) stores nothing, and the check runs again next time. Entries are
written only from rows that executed, never from a reused row, so
`reused_from` always names a run where the check executed; every reuse
re-checks the whole entry, so reuse may chain without a limit. A path in
a folder the job made with `tempfile.mkdtemp`, new by construction, is
the job's own scratch, never an input (`manifest`).

Rejected: a hand-kept list of each check's inputs (it goes stale silently
and serves a wrong pass); keying on the whole tree or the whole
environment (any doc edit or terminal variable would miss everything);
tracing in a separate study run (its inputs could differ from the run
reused); trusting stored metrics (a parser change would keep stale
numbers); an age limit on reuse (the key re-checks everything, so a limit
would hide a missing input instead of finding it); never reusing the unit
tests (TOOL-0688; they ended last in most runs, and a declared key matched
in about half the warm ones, TOOL-0790); tracing the unit tests (a test's
programs and throwaway repositories leave reads no trace sees); never
reusing the build and a mod layer's checks by name (TOOL-0522:
declaring their programs' inputs and outputs is cheap); comparing outputs by modified time (a replacement can keep its
time; only content tells). Known gaps, accepted because a release's full run
bounds them (TOOL-0440): a key holds the runner's environment, not the one a recipe
exports (sampling the exported one was rejected: the forked and the
`just` paths export differently), a declared input changed and
restored while the check ran passes, and a directory's status counts only
as its kind and listing (a check that reads a folder's times is unseen).
"""
from __future__ import annotations

import contextlib
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import threading
import time
from typing import Any, Callable, Iterator, TypeAlias

from tools.build.in_place import RACY_NS
from tools.build import inputs as build_inputs
from tools.build.inputs import CHAIN_PROGRAMS, PACKED, program, programs, relative
from tools.checks import trace
from tools.layout import TMP

JsonObject: TypeAlias = dict[str, Any]

# The entry format; a new one misses every old entry.
VERSION = 7
TRACE = 'TES3ES_TRACE'

def base(name: str) -> str:
    """A check's name without its mod layer's prefix
    (tools/checks/runner.py#base_name; this module cannot import it)."""
    return name.rpartition(':')[2]


# The programs other than Python a check's Python code may start and still
# be reused, by the check's name less its mod layer (`base`); each one's
# inputs are declared in `declared`. Python children are traced themselves.
# A program started from a recipe's shell is covered by the justfile, which
# the key of every job that runs `just` holds (`untraced`;
# tests/test_check_cache.py pins the programs the recipes start).
# tes3conv reads only a file its own job also read (a mod's source,
# hashed against the pin by tools/mods/source.py#located) or wrote (the
# JSON it converts), and what it writes is a declared output
# (tools/checks/runner.py#declared_outputs). dream_archivetool reads only
# the folder the `bsa` recipe stages in the same job, a declared output made
# from the declared assets (`assets`), and writes the archive
# tools/build/outputs.py#archive moves into the out folder, also declared.
SPAWNS: dict[str, frozenset[str]] = {
    'spell': frozenset({'just', 'hunspell'}),
    'doc-paths': frozenset({'git'}),
    'cites': frozenset({'git'}),
    'orphans': frozenset({'git'}),
    'topics': frozenset({'git'}),
    'mod-source': frozenset({'tes3conv'}),
    'build': frozenset({'tes3conv', 'dream_archivetool'}),
    'pack': frozenset({'tes3conv'}),
    'errata-build': frozenset({'tes3conv'}),
    'script-compile': frozenset({'danmw-inspect'}),
    'speaker-sex': frozenset({'danmw-inspect'}),
    'merge-order': frozenset({'danmw-inspect'}),
    # ffprobe reads only the videos it is handed (`declared`).
    'videos': frozenset({'ffprobe'}),
    # The compiler and the driver it builds (tools/links/link_oracle.py).
    # Python reads the driver's source and the engine files it names, so a
    # trace holds them; the files those include are the pinned reference's,
    # which the runner's fingerprint holds by its commit.
    'link-oracle': frozenset({'clang++', 'c++', 'link-oracle'}),
}
# The checks that hand danmw-inspect plugin files, by the module whose
# `load_orders` names them (tools/checks/inspector.py).
INSPECTS: dict[str, str] = {'script-compile': 'tools.checks.script_compile',
                            'speaker-sex': 'tools.checks.speaker_sex',
                            'merge-order': 'tools.checks.merge_order'}
# The environment every key holds, besides the names a trace saw read:
# what the recipes, hunspell and Python itself read before any hook.
ENV_NAMES: tuple[str, ...] = ('MW_DATA', 'OPENMW_DATA', 'DICPATH', 'DICTIONARY', 'WORDLIST',
                              'PATH', 'HOME', 'LANG', 'LANGUAGE', 'TZ', 'SHELLOPTS', 'IFS',
                              'CDPATH', 'GLOBIGNORE', 'POSIXLY_CORRECT')
ENV_PREFIXES: tuple[str, ...] = ('LC_', 'PYTHON', 'TES3ES_', 'BASH', 'JUST')
# Variables that make a shell run a file before any command: a recipe's
# bash would read it out of every trace's sight, so nothing is reused.
STARTUP: tuple[str, ...] = ('BASH_ENV', 'ENV')
# The programs a check's commands may start out of every trace's sight: the
# recipes' shell and the programs the recipes and SPAWNS name
# (tests/test_check_cache.py pins the recipes' against this). A program in
# the nix store is its path; any other is keyed on its content.
SHARED_PROGRAMS = (*CHAIN_PROGRAMS, 'git', 'rsync', 'dream_archivetool', 'rm', 'chmod')
CHECK_PROGRAMS = frozenset.union(*SPAWNS.values()) - set(SHARED_PROGRAMS)
PROGRAMS = (*SHARED_PROGRAMS, *sorted(CHECK_PROGRAMS))
# The run's own byte code folder is new each run (`private_byte_code`).
ENV_SKIP: frozenset[str] = frozenset({TRACE, trace.PYCACHE})
# The repository files `just` reads out of every trace's sight.
JUST_READS: tuple[str, ...] = ('justfile', 'tools/commands.just')


def untraced(name: str, command: list[str]) -> tuple[str, ...]:
    """The repository files a check's key holds though no trace saw them
    read: what `just` reads, when the command runs a recipe or the check
    may start `just` (`SPAWNS`). A check that only reads the justfile is
    traced like any reader."""
    if command[:2] in (['just', 'build'], ['just', 'align']):
        return ('justfile',)
    runs_just = command[:1] == ['just'] or 'just' in SPAWNS.get(base(name), frozenset())
    return JUST_READS if runs_just else ()


@contextlib.contextmanager
def private_byte_code() -> Iterator[None]:
    """Give a run's processes a byte code folder of their own, made empty
    and removed at its end, so no module loads code an earlier run or
    another checkout compiled: its sources alone then key it
    (tools/checks/trace.py#own_byte_code). Byte code beside a source
    holds the source's time and path, so a key on it missed in each new
    checkout; trusting it unkeyed would run code from an older source
    whose second and size matched."""
    folder = os.path.realpath(tempfile.mkdtemp(prefix='check-pyc-'))
    before = os.environ.get(trace.PYCACHE)
    os.environ[trace.PYCACHE] = folder
    try:
        yield
    finally:
        if before is None:
            os.environ.pop(trace.PYCACHE, None)
        else:
            os.environ[trace.PYCACHE] = before
        shutil.rmtree(folder, ignore_errors=True)


def blocked(env: dict[str, str]) -> str | None:
    """Why nothing may be reused under this environment, or None."""
    for name in STARTUP:
        if env.get(name):
            return f'{name} is set: a shell startup file is out of sight'
    return None


def uses_program(name: str, tool: str) -> bool:
    """Recipes and build verification need the shared tools. Only traced
    jobs restrict their other programs to those allowed by SPAWNS."""
    return name == UNIT or tool not in CHECK_PROGRAMS or tool in SPAWNS.get(base(name), ())


def sampled(name: str, root: Path, env: dict[str, str], command: list[str],
            hashes: Hashes | None = None) -> JsonObject:
    """The parts of a key no trace records, sampled when the check starts
    and again when it ends (`runner.py#Pool.run`): the declared inputs of
    its programs and the programs themselves. Lookups share the run's
    hashes. Each sample around an executed job starts fresh."""
    inputs = declared(name, root, env, command, hashes)
    path = env.get('PATH')
    if hashes is None:
        names = tuple(tool for tool in PROGRAMS if uses_program(name, tool))
        return {'declared': inputs, 'programs': programs(path, root, names)}
    if path not in hashes.tools:
        hashes.tools[path] = programs(path, root, PROGRAMS)
    used = {tool: value for tool, value in hashes.tools[path].items() if uses_program(name, tool)}
    return {'declared': inputs, 'programs': used}


def environment(env: dict[str, str], names: set[str]) -> dict[str, str | None]:
    """The key's environment: the fixed names, every prefixed one, and `names`."""
    chosen = set(ENV_NAMES) | names | {k for k in env if k.startswith(ENV_PREFIXES)}
    return {k: env.get(k) for k in sorted(chosen - ENV_SKIP)}


def file_status(st: os.stat_result) -> tuple[int, int, int, int, int]:
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


class Hashes:
    """File digests for one run: seeded from the runner's basis (repository
    files, by relative path, with `regular` holding stat fields for regular
    files) and otherwise remembered by path and stat. A basis path that
    changes during the run fails it (tools/checks/runner.py#Scan.changed),
    so the seed stands for the whole run. `still` is for one moment in
    which nothing moves (the end of a run): listings and kinds are then
    remembered by path too; a lookup during the run must see each other
    path as it is when the check's turn comes, so a listing is remembered
    only by its directory's stat."""

    def __init__(self, root: Path, seed: dict[str, str] | None = None,
                 still: bool = False, regular: dict[str, str] | None = None,
                 codes: Path | None = None) -> None:
        self.root = root
        self.started_ns = time.time_ns()
        # Each code digest by the sha256 of the bytes it was taken of,
        # kept in `codes` across runs: by content, so never stale.
        self.codes_path = codes
        self.codes: dict[str, str] | None = None
        self.new_codes = False
        self.tools: dict[str | None, dict[str, str | None]] = {}
        self.base = str(root)
        self.seed = dict(seed or {})
        self.regular = regular or {}
        self.memo: dict[tuple[str, tuple[int, ...]], str] = {}
        self.products: dict[str, list[int | str]] = {}
        self.listings: dict[tuple[str, int, int, int, int], str | None] = {}
        self.still: dict[tuple[str, str], str | None] | None = {} if still else None
        self.lock = threading.Lock()

    def changed_programs(self, paths: dict[str, str | None]) -> list[str]:
        """Recheck the tool searches that supplied hits before accepting the run."""
        changed: set[str] = set()
        for path in set(paths.values()):
            before = self.tools[path]
            after = programs(path, self.root, PROGRAMS)
            for tool in before.keys() | after.keys():
                if before.get(tool) != after.get(tool) and any(
                        p == path and uses_program(name, tool) for name, p in paths.items()):
                    changed.add(tool)
        return [f'program {name}' for name in sorted(changed)]

    def full(self, path: str) -> str:
        return os.path.join(self.base, path)

    def file(self, path: str, expected: str | None = None, saved: object = None) -> str | None:
        """The sha256 of a file, or None when it is not a readable file.
        A generated input can keep its expected digest while the open
        file still has the identity and times saved with that digest."""
        if path in self.seed:
            return self.seed[path]
        full = self.full(path)
        try:
            st = os.stat(full)
        except OSError:
            return None
        if not stat.S_ISREG(st.st_mode):
            return 'dir' if stat.S_ISDIR(st.st_mode) else None
        status = file_status(st)
        key = (full, status)
        with self.lock:
            found = self.memo.get(key)
        if found is None:
            try:
                with open(full, 'rb') as handle:
                    product = path.startswith(TMP + os.sep)
                    if (product and expected is not None and saved == [expected, *status]
                            and file_status(os.fstat(handle.fileno())) == status):
                        return expected
                    found = hashlib.file_digest(handle, 'sha256').hexdigest()
                    # A write in the same clock tick could keep a recent
                    # status. Only save an older one that held through the read.
                    if (product and self.still is not None
                            and max(st.st_mtime_ns, st.st_ctime_ns) < self.started_ns - RACY_NS
                            and file_status(os.fstat(handle.fileno())) == status):
                        self.products[path] = [found, *status]
            except OSError:
                return None
            with self.lock:
                self.memo[key] = found
        return found

    def code(self, path: str) -> str | None:
        """A module's code digest (tools/build/inputs.py#code_digest), found
        by the digest of its bytes (`file`); None when it is not a readable
        file or changed since `file` hashed it."""
        sha = self.file(path)
        if sha is None or sha == 'dir':
            return None
        with self.lock:
            if self.codes is None:
                self.codes = load_codes(self.codes_path)
            codes = self.codes
            found = codes.get(sha)
        if found is not None:
            return found
        try:
            with open(self.full(path), 'rb') as handle:
                data = handle.read()
        except OSError:
            return None
        if hashlib.sha256(data).hexdigest() != sha:
            return None
        found = build_inputs.code_text_digest(data)
        with self.lock:
            codes[sha] = found
            self.new_codes = True
        return found

    def save_codes(self) -> None:
        """Merge the code digests this run took into `codes_path`."""
        with self.lock:
            if self.codes_path is None or not self.new_codes or self.codes is None:
                return
            merged = {**load_codes(self.codes_path), **self.codes}
            self.new_codes = False
        temporary = self.codes_path.with_name(f'.{self.codes_path.name}.{os.getpid()}.tmp')
        try:
            self.codes_path.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(json.dumps(merged, sort_keys=True))
            temporary.replace(self.codes_path)
        except OSError:
            temporary.unlink(missing_ok=True)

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
        return self.remembered('listing', path, self._stat_listing)

    def _stat_listing(self, path: str) -> str | None:
        """`_listing`, remembered by the directory's stat: adding, removing,
        renaming or replacing an entry changes the directory's mtime and
        ctime. One changed within `RACY_NS` of now is listed again."""
        now = time.time_ns()
        try:
            st = os.stat(self.full(path))
        except OSError:
            return None
        key = (path, st.st_dev, st.st_ino, st.st_mtime_ns, st.st_ctime_ns)
        with self.lock:
            if key in self.listings:
                return self.listings[key]
        found = self._listing(path)
        if stat.S_ISDIR(st.st_mode) and st.st_ctime_ns < now - RACY_NS:
            with self.lock:
                self.listings[key] = found
        return found

    def _listing(self, path: str) -> str | None:
        """Each entry's name and kind, a symbolic link with its target
        (`rglob` and `os.walk` do not follow one; a reader of a path does),
        as JSON, so no name can pass for another entry."""
        def entry(found: os.DirEntry[str]) -> list[str]:
            if found.is_symlink():
                return [found.name, 'link', os.readlink(found.path)]
            return [found.name, 'dir' if found.is_dir(follow_symlinks=False) else 'file', '']
        try:
            with os.scandir(self.full(path)) as entries:
                names = sorted(entry(e) for e in entries)
        except OSError:
            return None
        return hashlib.sha256(json.dumps(names).encode('utf-8', 'surrogateescape')).hexdigest()

    def status(self, path: str, how: str) -> str:
        """A regular basis file has the same stat and lstat. The final
        scan checks any status a reused job relied on."""
        found = self.regular.get(path)
        if found is None:
            return trace.probe_now(self.full(path), how)
        return 'l' + found if how.startswith('lstat:') else found

    def kind(self, path: str) -> str | None:
        """'dir', 'file', 'other' or None for a path that is not there; a
        symbolic link is 'link:<target>:' and the kind it leads to."""
        if path in self.regular:
            return 'file'
        return self.remembered('kind', path, self._kind)

    def _kind(self, path: str) -> str | None:
        """One `lstat` answers for all but a symbolic link."""
        full = self.full(path)
        try:
            mode = os.lstat(full).st_mode
        except OSError:
            return None
        if not stat.S_ISLNK(mode):
            return kind_of(mode)
        try:
            link = f'link:{os.readlink(full)}:'
        except OSError:
            link = 'link:?:'
        try:
            return link + kind_of(os.stat(full).st_mode)
        except OSError:
            return link + 'missing'


def kind_of(mode: int) -> str:
    return 'dir' if stat.S_ISDIR(mode) else 'file' if stat.S_ISREG(mode) else 'other'


def declared(name: str, root: Path, env: dict[str, str], command: list[str] | None = None,
             hashes: Hashes | None = None) -> dict[str, Any]:
    """The inputs of the programs a check starts that no trace sees;
    `command` is the check's, which names the layer a build packs."""
    hashes = hashes or Hashes(root)
    if name == UNIT:
        return unit_inputs(hashes, env)
    if name == 'build':
        # The `bsa` recipe's rsync copies the assets `git ls-files` lists
        # (justfile#bsa) into the archive; the rest of the build's programs
        # read only what its own job wrote.
        return assets(hashes, env, command[-1] if command else None)
    name = base(name)
    if name == 'topics':
        from tools.layout import Tree
        from tools.links import topics
        layout = Tree(root)
        layer = layout.layer(command[-1] if command else None).id
        _, read = topics.shipped_inputs(layout, layer, env)
        return {'shipped topics': {} if read is None else {
            read[0]: hashlib.sha256(read[1].encode()).hexdigest()
            if read[1] is not None else None}}
    if name in ('doc-paths', 'cites', 'orphans'):
        # tools/checks/doc_paths.py#tracked, tools/checks/cites.py#check and
        # tools/checks/orphans.py#main list the tracked files through
        # `git ls-files`.
        out = subprocess.run(['git', '-c', 'core.quotepath=false', 'ls-files', '-z'], cwd=root,
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             check=True).stdout
        return {'git ls-files': hashlib.sha256(out).hexdigest()}
    if name in INSPECTS:
        # danmw-inspect reads each plugin file it is handed, in order (the
        # module's `load_orders`): every load order, each file by path and
        # content, a missing one as None.
        import importlib
        from tools.layout import Tree  # the layout imports much this module never needs
        from tools.checks.inspector import InspectError
        load_orders = importlib.import_module(INSPECTS[name]).load_orders
        layer = command[-1] if command else None
        try:
            orders = load_orders(Tree(root), layer or '', env.get('MW_DATA', ''))
        except (InspectError, OSError, ValueError) as error:
            return {'danmw-inspect': f'unreadable: {error}'}
        return {'danmw-inspect': [[[relative(root, path), hashes.file(path)] for path in order]
                                  for order in orders]}
    if name == 'link-oracle':
        # The engine's driver reads the `.cel`, `.top` and `.mrk` beside
        # each content file it loads (tools/checks/link_oracle.py#companions),
        # each by content, a missing one as None.
        from tools.layout import Tree  # the layout imports much this module never needs
        from tools.checks.link_oracle import companions
        try:
            paths = companions(Tree(root), command[-1] if command else '')
        except (OSError, ValueError) as error:
            return {'link-oracle': f'unreadable: {error}'}
        return {'link-oracle': [[relative(root, str(path)), hashes.file(str(path))]
                                for path in paths]}
    if name == 'videos':
        return videos(hashes, env, command[-1] if command else None)
    if name == 'spell':
        # hunspell finds es_ES in the working directory, DICPATH, then its
        # defaults, and reads a personal dictionary from HOME. A store path
        # is its content; anything else is hashed. A mod layer's run asks
        # en_US too (tools/checks/spell.py#kept_names), so its files count.
        found: dict[str, Any] = {'hunspell': shutil.which('hunspell', path=env.get('PATH'))}
        places = [str(root)] + [p for p in env.get('DICPATH', '').split(':') if p]
        for place in places:
            if place.startswith('/nix/store/'):
                continue
            for dictionary in ('es_ES', 'en_US'):
                for suffix in ('dic', 'aff'):
                    path = os.path.join(place, f'{dictionary}.{suffix}')
                    found[relative(root, path)] = hashes.file(path)
        home = env.get('HOME', '')
        for personal in ('.hunspell_default', '.hunspell_es_ES', '.hunspell_en_US'):
            path = os.path.join(home, personal)
            found[path] = hashes.file(path) if home else None
        return found
    return {}


def videos(hashes: Hashes, env: dict[str, str], layer: str | None) -> dict[str, Any]:
    """Each video the layer's table names under `$MW_DATA/Video`, by
    content: what ffprobe reads (tools/checks/videos.py#problems)."""
    from tools.layout import Tree  # the layout imports much this module never needs
    from tools.video import table
    layout = Tree(hashes.root)
    try:
        lines = table.read_lines(layout.place(layout.layer(layer or None).id, 'video'))
    except ValueError as error:
        return {'videos': f'unreadable: {error}'}
    data = env.get('MW_DATA', '')
    if not data:
        return {'videos': None}
    named = sorted({line.video for line in lines if line.video})
    return {'videos': {n: hashes.file(os.path.join(data, 'Video', n)) for n in named}}


# The unit tests' job (tools/checks/runner.py#UNIT). No trace records what
# they read (the module docstring says why), so their key is declared here
# (TOOL-0790): every tracked file `UNIT_PATHS` names, of any suffix, the
# real layer files a test still reads on purpose (`layer_files`), and the
# link-oracle driver's inputs (`oracle_inputs`); the runner's fingerprint,
# the environment and the programs (`programs`) join it as they join every
# key. Any other test reads fixtures, not the real tree (TOOL-0523).
UNIT = 'unit-tests'
UNIT_PATHS: tuple[str, ...] = (
    'tools', 'tests', '.claude/workflows', 'justfile', 'flake.nix', 'flake.lock',
    # tests/test_checks.py: the doc of each check; its snapshot tests copy
    # the ignore rules.
    'docs/checks.md', '.gitignore',
    # tests/test_cel_files.py and tests/test_phrase_forms.py: frozen
    # evidence of the engine's own files.
    'docs/research/2-cel-cell-names/experiments/f3-smoke',
    'docs/evidence/243/20261016-smoke',
)
# The programs from PATH a test starts beyond `PROGRAMS` (a traced study
# run of the suite saw them; the rest were a test's own stand-ins).
UNIT_PROGRAMS: tuple[str, ...] = ('ffmpeg', 'magick', 'node')


def unit_files(root: Path, env: dict[str, str]) -> list[str]:
    """The repository files `UNIT_PATHS` names: git's list of them (in a
    snapshot, of the tree the run checks), or the files they match outside
    a git checkout (`walked`)."""
    try:
        out = subprocess.run(['git', '-c', 'core.quotepath=false', 'ls-files', '-z', '--',
                              *UNIT_PATHS], cwd=root, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, check=True).stdout
        found = out.decode('utf-8', 'surrogateescape').split('\0')
    except (OSError, subprocess.CalledProcessError):
        found = walked(root)
    return sorted({p for p in found if p})


def walked(root: Path) -> list[str]:
    """Every file `UNIT_PATHS` matches, but byte code, by relative path."""
    found: list[str] = []
    for spec in UNIT_PATHS:
        for match in sorted(root.glob(spec)):
            if match.is_file():
                found.append(relative(root, str(match)))
            for folder, dirs, names in os.walk(match):
                dirs[:] = [d for d in dirs if d != '__pycache__']
                found += [relative(root, os.path.join(folder, name)) for name in names]
    return found


def layer_files(root: Path) -> list[str]:
    """The real layer files the unit tests read on purpose, by relative
    path, as the layout places them; each with the test that reads it."""
    from tools.build import buttons  # the layout imports much this module never needs
    from tools.layout import DECLARATION, Tree
    from tools.mods import guard, source
    layout = Tree(root)
    core = layout.root_id
    found: list[Path] = []
    for layer in layout.ordered():
        # The layout itself, which `tools/layout.py#tree` reads in most
        # tests; tests/test_check_esm_reverts.py: the live DEV ids.
        found += [layer.home / DECLARATION, layout.place(layer.id, 'deviations'),
                  # tests/test_playtest.py: a TR warning script puts its
                  # `.omwscripts` in the profile.
                  layout.place(layer.id, 'assets') / guard.MENU,
                  # tests/test_release.py: what each folder's notes tell.
                  layout.place(layer.id, 'leeme')]
        if layer.mod is not None:
            # The suite is the same for every layer. Cover the whole set
            # of sources, including the readmes tests/test_release.py reads.
            path = layout.place(layer.id, 'mod-source')
            found.append(path)
            if path.is_file():
                # The key hashes the whole pin. Only the names matter
                # here, so skip the final fingerprint table. A bracket
                # might start another table, including [files].
                raw = path.read_bytes()
                head, mark, rest = raw.partition(b'\n[records]\n')
                pin = source.parse_pin(path, head + mark if mark and b'[' not in rest else raw)
                home = layout.source(layer.id)
                found.append(home / pin.file)
                if pin.readme:
                    found.append(home / pin.readme)
                for name in pin.files:
                    if extra := source.file_place(layout, layer.id, name):
                        found.append(extra)
    # tests/test_checks.py reads the twins rows of the ratchet.
    found.append(layout.place(core, 'ratchet'))
    # tests/test_font.py, tests/test_glyphs.py, tests/test_name_width.py and
    # tests/test_bookart.py: the shipped fonts against their tables.
    fonts = layout.place(core, 'font').parent
    found += [layout.place(core, 'font-coverage'), layout.place(core, 'font-widths'),
              *(p for p in (sorted(fonts.iterdir()) if fonts.is_dir() else []) if p.is_file())]
    # tests/test_buttons.py: the table against the button art it draws.
    textures = layout.place(core, 'assets') / 'Textures'
    found += [layout.place(core, 'buttons'),
              *(textures / name for name in buttons.unlisted(textures, []))]
    # tests/test_playtest.py and tests/test_release.py: the Nexus page.
    found.append(layout.place(core, 'nexus') / 'description.bbcode')
    return sorted({relative(root, str(path)) for path in found})


def oracle_inputs(root: Path) -> str | None:
    """The digest the link-oracle driver is built under
    (tools/links/link_oracle.py#inputs): the compiler, the driver's source
    and the engine files it compiles from the OpenMW reference, local
    edits included. None without the reference or a compiler."""
    from tools.links import link_oracle  # the layout imports much this module never needs
    try:
        return link_oracle.inputs(root)
    except (link_oracle.OracleError, OSError):
        return None


def unit_inputs(hashes: Hashes, env: dict[str, str]) -> dict[str, Any]:
    """The unit tests' declared inputs: each file of `unit_files` and of
    `layer_files` by content, a missing one as None, and the link-oracle's
    inputs."""
    root = hashes.root
    path = env.get('PATH')
    return {'files': {p: hashes.file(p) for p in unit_files(root, env)},
            'layer files': {p: hashes.file(p) for p in layer_files(root)},
            'link-oracle': oracle_inputs(root),
            'programs': {name: program(shutil.which(name, path=path)) for name in UNIT_PROGRAMS}}


def first_difference(old: Any, new: Any, at: str = '') -> str:
    """The first key path at which two declared samples differ."""
    if isinstance(old, dict) and isinstance(new, dict):
        for name in sorted(old.keys() | new.keys(), key=str):
            if old.get(name) != new.get(name):
                return first_difference(old.get(name), new.get(name), f'{at}/{name}')
    return at.lstrip('/') or 'the whole'


def assets(hashes: Hashes, env: dict[str, str], layer: str | None) -> dict[str, Any]:
    """The tracked assets a layer's archive packs: git's list of them, as
    the recipe asks for it, and each listed file's content."""
    from tools.layout import Tree  # the layout imports much this module never needs
    folder = Tree(hashes.root).path(layer, 'assets')
    if not folder.is_dir():
        return {'assets': None}
    out = subprocess.run(['git', 'ls-files', '-z', *PACKED], cwd=folder, env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True).stdout
    names = sorted(n for n in out.decode('utf-8', 'surrogateescape').split('\0') if n)
    return {'git ls-files': hashlib.sha256(out).hexdigest(),
            'assets': {n: hashes.file(str(folder / n)) for n in names}}


def load_codes(path: Path | None) -> dict[str, str]:
    """The code digests kept at `path` (`Hashes.code`); none for a missing
    or damaged file, which costs only their recomputation."""
    if path is None:
        return {}
    try:
        found = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(found, dict):
        return {}
    return {k: v for k, v in found.items() if isinstance(k, str) and isinstance(v, str)}


@dataclass
class Manifest:
    """What one executed check job read and wrote, from its traces."""
    files: set[str] = field(default_factory=set)
    dirs: set[str] = field(default_factory=set)
    probes: set[str] = field(default_factory=set)
    # Each regular file stat'ed for more than its kind, with what the first
    # such stat saw (tools/checks/trace.py#fields).
    stats: dict[str, str] = field(default_factory=dict)
    outputs: set[str] = field(default_factory=set)
    env: set[str] = field(default_factory=set)
    # The files of `files` the job only imported, keyed by their code
    # (tools/build/inputs.py#code_paths).
    code: set[str] = field(default_factory=set)


def digest(path: str) -> str | None:
    """The sha256 of a file, or None when it is not a readable file."""
    try:
        with open(path, 'rb') as handle:
            return hashlib.file_digest(handle, 'sha256').hexdigest()
    except OSError:
        return None


def completed(folder: Path, written: set[str],
              measure: Callable[[str], str | None] = digest) -> dict[str, str | None]:
    """Each file a job wrote, by its traces in `folder` and `written` (the
    files it writes out of their sight), with its digest when the job
    ended (None for one gone by then). `manifest` compares them."""
    traces = str(folder.parent) + os.sep
    paths = set(written)
    for path in folder.glob('*.json'):
        try:
            record = json.loads(path.read_text())
        except (OSError, ValueError):
            continue  # `manifest` finds the missing record
        paths.update(p for p in record.get('writes', {}) if not p.startswith(traces))
    return {p: measure(p) for p in sorted(paths)}


def traced_reads(folder: Path) -> set[str]:
    """Every path a job's traces in `folder` read, probed or read the
    status of, outside the run's trace files, whether or not its `manifest`
    can vouch: the runner holds them against the other jobs' writes
    (tools/checks/runner.py#races). A probe that found no file hung on
    whether its writer ran first, as a read does."""
    traces = str(folder.parent) + os.sep
    found: set[str] = set()
    for path in folder.glob('*.json'):
        try:
            record = json.loads(path.read_text())
        except (OSError, ValueError):
            continue  # `manifest` finds the missing record
        for kind in ('reads', 'probed', 'stated'):
            found.update(p for p in record.get(kind, {}) if not p.startswith(traces))
    return found


def manifest(name: str, folder: Path, root: Path, started_ns: int, repository: set[str],
             written: set[str], at_end: dict[str, str | None] | None = None,
             measure: Callable[[str], str | None] = digest) -> Manifest | str:
    """The job's manifest from its trace folder, or why it cannot vouch.

    `started_ns` is when the job started (time.time_ns). `repository` holds
    the files the runner's basis compares before and after the run (a
    change to one fails the run); any other input changed since the job
    started, or gone since the check read it, cannot vouch. `written` are
    files the job writes out of its traces' sight (absolute paths):
    outputs, never inputs. A probed path must still look as the check
    first saw it (`trace.py#probe_now`): the key measures its kind at the
    end of the run. Likewise each output must still hold what `completed`
    found when the job ended (`at_end`); without that, nothing vouches."""
    starts = {p.stem for p in folder.glob('*.start')}
    records: list[JsonObject] = []
    for path in folder.glob('*.json'):
        records.append(json.loads(path.read_text()))
    if starts != {str(r['pid']) for r in records}:
        return 'a traced process left no record'
    if not records:
        return 'no Python process was traced'
    allowed = SPAWNS.get(base(name), frozenset())
    children: dict[int, int] = {}
    for record in records:
        children[record['ppid']] = children.get(record['ppid'], 0) + 1
    reads: dict[str, int] = {}
    writes: dict[str, int] = {}
    # Each file an open found missing, first when (trace.py#KINDS).
    tried: dict[str, int] = {}
    observed: dict[str, str] = {}
    # The new directories a process of the job made (`tempfile.mkdtemp`):
    # what it read in one, another program of the job put there (the
    # converted file tools/mods/source.py#tes3conv hashes before moving it).
    scratch: set[str] = set()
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
        for table, merged in ((record['reads'], reads), (record['writes'], writes),
                              (record.get('tried', {}), tried)):
            for path, stamp in table.items():
                if not path.startswith(traces):
                    merged[path] = min(stamp, merged.get(path, stamp))
        result.dirs.update(record['listed'])
        result.probes.update(record['probed'])
        for path, how in record['probed'].items():
            observed.setdefault(path, how)
        for path, how in record.get('stated', {}).items():
            if not path.startswith(traces):
                result.stats.setdefault(path, how)
        result.env.update(record['env'])
        result.files.update(record['modules'])
        scratch.update(p + os.sep for p in record.get('scratch', {}))
    def own(path: str) -> bool:
        return any((path + os.sep).startswith(folder) for folder in scratch)
    if scratch:  # the job's own scratch is never an input
        result.dirs = {d for d in result.dirs if not own(d)}
        result.probes = {p for p in result.probes if not own(p)}
        result.stats = {p: h for p, h in result.stats.items() if not own(p)}
    for path, stamp in reads.items():
        if scratch and own(path):
            continue
        if path in writes:
            if stamp < writes[path]:
                return f'read and then rewrote {relative(root, path)}'
            continue  # it read what it wrote itself
        result.files.add(path)
    for path, stamp in tried.items():
        if path in writes and stamp < writes[path] and not (scratch and own(path)):
            return f'found no {relative(root, path)} and then wrote it'
    if at_end is None:
        return 'its outputs were not hashed when it ended'
    for path in sorted(set(writes) | written):
        if path not in at_end:
            return f'{relative(root, path)} was written after the check ended'
        if measure(path) != at_end[path]:
            return f'{relative(root, path)} changed after the check ended'
    result.outputs = {p for p in set(writes) | written if at_end[p] is not None}
    result.files -= result.outputs | written
    for path in result.files:
        if relative(root, path) in repository:
            continue
        try:
            changed = os.stat(path).st_ctime_ns >= started_ns
        except OSError:
            # A read found its file: an open of a missing one is a probe
            # (trace.py module doc).
            return f'{relative(root, path)} went missing after the check read it'
        # Python may rewrite the byte code of a module it found stale; the
        # key holds the byte code and its source as they are at the end.
        if changed and not path.endswith('.pyc'):
            return f'{relative(root, path)} changed while the check ran'
    # Byte code a process found none of: the key holds it as it is at the
    # end, as it holds byte code read, so byte code that appears later misses.
    code = {p for p in result.probes if p.endswith('.pyc')}
    result.probes -= code
    result.files |= code
    for directory in result.dirs:
        try:
            if os.stat(directory).st_mtime_ns >= started_ns:
                return f'{relative(root, directory)} changed while the check ran'
        except OSError:
            pass
    result.probes -= result.files | result.outputs | result.dirs | set(writes)
    for probe in sorted(result.probes):
        if trace.probe_now(probe, observed[probe]) != observed[probe]:
            return f'{relative(root, probe)} changed after the check probed it'
    # A file the job wrote is its own; any other must still have the status
    # the check saw, as a probe must.
    result.stats = {p: h for p, h in result.stats.items()
                    if p not in writes and p not in result.outputs}
    for path, how in sorted(result.stats.items()):
        if trace.probe_now(path, how) != how:
            return f'{relative(root, path)} changed after the check read its status'
    result.code = build_inputs.code_paths(records) & result.files
    return result


def key_parts(name: str, command: list[str], fingerprint: JsonObject, env: dict[str, str],
              names: set[str], inputs: JsonObject) -> JsonObject:
    """The parts of a key that come from the run, not from the trace;
    `inputs` is what `sampled` gave while the check ran."""
    return {'version': VERSION, 'check': name, 'command': command,
            'fingerprint': fingerprint, 'env': environment(env, names), **inputs}


def entry_path(cache: Path, name: str) -> Path:
    return cache / f'{name}.json'


def logs(cache: Path, name: str) -> tuple[Path, Path]:
    return cache / f'{name}.stdout.log', cache / f'{name}.stderr.log'


def store(cache: Path, name: str, command: list[str], found: Manifest, fingerprint: JsonObject,
          env: dict[str, str], root: Path, hashes: Hashes, receipt: str,
          stdout: Path, stderr: Path, inputs: JsonObject, exit_code: int) -> None:
    """Save one executed, passing (or draft) check's entry, its logs and
    its exit code; `inputs` is what `sampled` gave while it ran."""
    entry = key_parts(name, command, fingerprint, env, found.env, inputs)
    entry['exit_code'] = exit_code
    rel = sorted({relative(root, p) for p in found.files} | set(untraced(name, command)))
    code = {relative(root, p) for p in found.code}
    entry['files'] = {p: hashes.code(p) if p in code else hashes.file(p) for p in rel}
    entry['products'] = {p: hashes.products[p] for p in rel if p in hashes.products}
    entry['dirs'] = {p: hashes.listing(p) for p in sorted(relative(root, d) for d in found.dirs)}
    entry['probes'] = {p: hashes.kind(p) for p in sorted(relative(root, d) for d in found.probes)}
    entry['stats'] = {relative(root, p): trace.probe_now(hashes.full(relative(root, p)), how)
                      for p, how in sorted(found.stats.items())}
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
    why = blocked(env)
    if why is not None:
        return None, why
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
    products = entry.get('products', {})
    for path, value in entry['files'].items():
        # Most inputs already match the scan by byte digest. A missing
        # seed says nothing about whether the file exists.
        if value is not None and hashes.seed.get(path) == value:
            continue
        current = (hashes.code(path) if build_inputs.is_code(value)
                   else hashes.file(path, value, products.get(path)))
        if current != value:
            return None, f'file changed: {path}'
    checks: list[tuple[str, Callable[[str], Any]]] = [
        ('outputs', hashes.file), ('dirs', hashes.listing), ('probes', hashes.kind)]
    for part, measure in checks:
        for path, value in entry[part].items():
            if measure(path) != value:
                return None, f'{part[:-1]} changed: {path}'
    for path, value in entry['stats'].items():
        if hashes.status(path, value) != value:
            return None, f'status changed: {path}'
    now = sampled(name, root, env, command, hashes)
    if entry.get('declared') != now['declared']:
        return None, ('declared inputs changed: '
                      + first_difference(entry.get('declared'), now['declared']))
    for program, value in now['programs'].items():
        if entry.get('programs', {}).get(program) != value:
            return None, f'program changed: {program}'
    out, err = logs(cache, name)
    if (hashes.file(str(out)) != entry['logs']['stdout']
            or hashes.file(str(err)) != entry['logs']['stderr']):
        return None, 'cached logs damaged'
    return entry, 'hit'
