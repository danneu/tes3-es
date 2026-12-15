"""The records of what a mod layer's build read, which say whether its two
products are current (plan/261104-1800/D1, I1, I2; plan/261105-0615/D1,
D2).

A mod build makes two products, each with its own record (`KINDS`):

- the records: the built JSON and the files beside it, which the voice
  tools, the text gates and `just ctx` read. The record also holds the
  digest of the strings report (tools/mods/generate.py#strings_report),
  which `just ctx` shows in place of a fresh run. Their chain is the parent's
  alignment, the source check and the generation. It reads no built
  plugin: the seal refuses a chain that read, listed or probed anything
  in a built plugin folder of the layer's ancestry (plan/261105-0615/I3).
- the plugin file in the layer's out folder. Its chain is the parent's
  plugin build and the pack (tools/mods/pack.py), which writes the
  header's parent sizes and converts the records as the plugin ships them,
  which the generation writes beside them (tools/mods/generate.py#shipped_json).
  Its record also holds the digest of the records it packed and each size
  it wrote, and it is current only while the records are current too.

The voice tools rebuild the records alone (tools/voice/rebuild.py#steps);
`just build <mod>` and the check runner run each chain whose record does
not hold. The parent's archive is no part of either: the mod never reads
it, and it packs every clip's bytes, so the `bsa` recipe drops the trace
before it runs (justfile#bsa).

`begin` makes the trace folder. Every Python process of a chain records
into it (tools/checks/trace.py#install_build): the files it opened, the
folders it listed with the entries it saw, the paths it probed, the
folders it made, the programs it started and the code it imported. `seal`
turns a chain's traces into its record, beside the built records
(`record_path`), once its last step has written its product. It also
holds what no trace sees: for the records, the English masters tes3conv
dumps, by name under `MW_DATA` and digest; the programs the chain runs
(tools/build/inputs.py#programs, less the archive's), by what each name
resolves to; and the justfile. A check resolves the masters and programs
again from its own environment. A folder only the import system listed
is held to the entries that could import as a module name the chain
looked up (tools/checks/trace.py#importable), not to its whole listing.
A module the chain only imported is held by its code, not its bytes
(tools/build/inputs.py#code_digest): a comment or docstring is no input.

The chain's own work is no input. A file the chain wrote and then read is
its product. Where its writer noted the bytes it wrote, a reading step
must have checked them (tools/build/products.py, TOOL-0592), since
another process may replace a shared path in between. So is a declared
in-place output (`IN_PLACE`) that the process that read it, or found it
missing, first rewrote (the ini step packs its ini in place; the plugin
build compares each built plugin before it replaces it); a folder made before the chain began is no folder the chain made.
A folder it changed itself may differ from what it listed by exactly the
entries the chain wrote, made or removed there;
anything else that changed during the chain makes the record unable to
vouch: a source file stamped at or after the start, a listing whose
entries differ from what a process saw, a probe that sees another kind,
a file another process read, or found missing, before the chain rewrote
it, a process that left no record,
a program no record declares. Such a record keeps only the reason. The
plugin's chain reads the records, which the records' chain may write
after the plugin's began (the check runner runs both at once): they are
held by the digest the pack read, not as a source file.

`check` holds a record against the tree now and raises StaleBuild with
the first difference. A file whose stat is the one sealed is taken as
unchanged unless it changed within `RACY_NS` of the seal; otherwise its
digest decides, so a retake over an existing clip, whose bytes the chain
never read, leaves the layer current (I2). Inside `one_load`, a path
checked for one layer is not checked again for the next, so the parent's
shared reads cost once per catalog load (plan/261104-1800/PO3).

A third kind, `BELOW`, holds no build: a mod layer's `linkmap check`
writes what its game makes of the rows above it, and seals that file's
record from the check runner's trace of the check (`seal_check`); a
parent layer's check reads the file only while `sealed` holds
(tools/links/linkmap.py#read_below, TOOL-0794). It also holds the value
of each environment variable the check read, and of the programs only
the Python interpreter: the check starts none.

Usage:
    python3 -m tools.build.record begin --layer ID
    python3 -m tools.build.record seal --layer ID [--kind plugin] --trace FOLDER...
    python3 -m tools.build.record check --layer ID [--kind plugin]
"""
from __future__ import annotations

import argparse
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import time
from typing import Any

from tools.build import inputs, outputs, products
from tools.build.in_place import RACY_NS
from tools.checks import trace
from tools.layout import Tree, tree

Record = dict[str, Any]

VERSION = 3
# The two products of a mod build, each with its own record (module doc).
RECORDS = 'records'
PLUGIN = 'plugin'
KINDS: tuple[str, ...] = (RECORDS, PLUGIN)
# What a mod layer's game makes of the rows of the layers above it, which
# its `linkmap check` writes and a parent's check reads
# (tools/links/linkmap.py#below_of, TOOL-0794). Its record is sealed by
# linkmap itself, not by a build chain.
BELOW = 'below'
# The trace folder under the layer's tmp folder.
TRACE = 'build-trace'
# How long before a check's first read of a file a change to it still
# counts as made during the check (`seal_check`): the file system's clock
# and the monotonic one the trace stamps reads with may disagree by this.
SINCE_NS = 50_000_000
# The layout parts a build step rewrites in place, reading them first:
# `ini_text.py pack` packs the ini text into the built ini (justfile#build).
# A translation layer's built plugins are rewritten so too (`Sealer.in_place`).
IN_PLACE: tuple[str, ...] = ('ini-built',)


class StaleBuild(Exception):
    """A mod layer's built records or plugin file are missing, or their
    record is missing, cannot vouch for them, or no longer holds."""


def record_path(layout: Tree, layer: str, kind: str = RECORDS) -> Path:
    """The record of one product (`KINDS`), beside the built records; a
    `BELOW` record beside its file."""
    if kind == BELOW:
        return product(layout, layer, BELOW).with_name('below.record.json')
    from tools.mods import generate  # it imports much `begin` never needs
    built = generate.built_json(layout, layer)
    return built.with_suffix('.record.json' if kind == RECORDS else f'.{kind}-record.json')


def product(layout: Tree, layer: str, kind: str) -> Path:
    """The file a record of `kind` vouches for: the built records, the
    plugin file in the layer's out folder, or the game's `BELOW` file."""
    if kind == BELOW:
        return layout.tmp(layer) / 'linkmap' / 'below.json'
    from tools.mods import generate
    if kind == RECORDS:
        return generate.built_json(layout, layer)
    return layout.out(layer) / str(layout.layer(layer).overlay)


def begin(layout: Tree, layer: str) -> Path:
    """An empty trace folder for a chain that builds `layer`."""
    folder = layout.tmp(layer) / TRACE
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    return folder


# --- what a file, a folder or a program is now ---------------------------------------


def signature(st: os.stat_result) -> list[int]:
    return [st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def digest(path: str) -> str | None:
    """A file's sha256, 'dir' for a directory, None when there is neither."""
    try:
        st = os.stat(path)
    except OSError:
        return None
    if stat.S_ISDIR(st.st_mode):
        return 'dir'
    try:
        with open(path, 'rb') as handle:
            return hashlib.file_digest(handle, 'sha256').hexdigest()
    except OSError:
        return None


def listing(path: str) -> str | None:
    """A digest of a directory's entries (tools/checks/trace.py#entries)."""
    return listed(trace.entries(path))


def listed(found: list[list[str]] | None) -> str | None:
    """The digest `listing` takes of entries already listed."""
    if found is None:
        return None
    return hashlib.sha256(json.dumps(found).encode('utf-8', 'surrogateescape')).hexdigest()


def shown(root: str, path: str) -> str:
    """A path as the record and its messages show it: relative to the
    root, '.' for the root itself."""
    return '.' if path.rstrip(os.sep) == root.rstrip(os.sep) else inputs.relative(Path(root), path)


def steady(st: os.stat_result, now: int) -> list[int] | None:
    """The stat a check may trust for `st`, or None for one too recent."""
    if max(st.st_mtime_ns, st.st_ctime_ns) >= now - RACY_NS:
        return None
    return signature(st)


def program_path(found: str) -> str | None:
    """The file an `inputs.program` value names, when it is not in the store."""
    path, sep, _sha = found.rpartition(' sha256:')
    return path if sep else None


def programs_now(root: Path) -> dict[str, str | None]:
    """What each program of the chain resolves to in this environment, as
    the check cache keys them (tools/build/inputs.py#programs)."""
    found = inputs.programs(os.environ.get('PATH'), root, inputs.CHAIN_PROGRAMS)
    found['tes3conv'] = inputs.program(shutil.which(os.environ.get('TES3CONV') or 'tes3conv'))
    return found


def master_path(name: str) -> str | None:
    """Where tes3conv finds the English master `name` in this
    environment, or None with no `MW_DATA`."""
    data = os.environ.get('MW_DATA', '')
    return os.path.join(data, f'{name}.esm') if data else None


# --- sealing -----------------------------------------------------------------------


class Traces:
    """Every process record of a chain's trace folders, merged, for the
    chain that began at `started`."""

    def __init__(self, folders: list[Path], started: int) -> None:
        self.folders = folders
        self.records: list[Record] = []
        self.problem: str | None = None
        for folder in folders:
            starts = {p.stem for p in folder.glob('*.start')}
            found = [json.loads(p.read_text()) for p in folder.glob('*.json')]
            if starts != {str(r['pid']) for r in found}:
                self.problem = 'a process of the chain left no record'
            self.records += found
        if not self.records and self.problem is None:
            self.problem = 'no process of the chain was recorded'
        self.reads: dict[str, int] = {}
        self.writes: dict[str, int] = {}
        # Each file an open for reading found missing, first when
        # (tools/checks/trace.py#KINDS).
        self.tried: dict[str, int] = {}
        # The files a process read or tried and then rewrote itself, no
        # other process having read or tried them first.
        self.rewrote: set[str] = set()
        first: dict[str, tuple[int, int]] = {}
        rewriters: dict[str, set[int]] = {}
        self.imported: set[str] = set()
        self.import_names: set[str] = set()
        # The names each folder held when a process's import system listed
        # it before its recorder went in (tools/checks/trace.py#import_caches).
        self.import_saw: dict[str, list[list[str]]] = {}
        self.removed: set[str] = set()
        self.made: set[str] = set()
        self.listed: set[str] = set()
        self.probed: list[tuple[str, str]] = []
        self.saw: list[tuple[str, list[list[str]] | None]] = []
        self.modules: set[str] = set()
        # The chain's products folder is its own, as its trace folders are:
        # its notes are no input (tools/build/products.py).
        shelves = sorted({products.folder_of(f) for f in folders})
        prefixes = tuple(str(f) + os.sep for f in [*folders, *shelves])
        shelf_paths = {str(f) for f in shelves}

        def own(path: str) -> bool:
            return path.startswith(prefixes) or path in shelf_paths

        # The products a step of the chain noted, which a later step may
        # read only through a check of their bytes (`products.bound`).
        noted: set[str] = set()
        for shelf in shelves:
            try:
                noted |= products.noted(shelf)
            except ValueError as error:
                self.problem = self.problem or str(error)
        children: dict[int, int] = {}
        for rec in self.records:
            children[rec['ppid']] = children.get(rec['ppid'], 0) + 1
        allowed = {'tes3conv', os.path.basename(os.environ.get('TES3CONV', 'tes3conv'))}
        for rec in self.records:
            if rec['problems'] and self.problem is None:
                self.problem = f"trace problem: {rec['problems'][0]}"
            pythons = 0
            for argv in rec['spawned']:
                name = os.path.basename(argv[0]) if argv else ''
                if name.startswith('python'):
                    pythons += 1
                elif name not in allowed and self.problem is None:
                    self.problem = f'the chain started {name}, which no record declares'
            if children.get(rec['pid'], 0) < pythons and self.problem is None:
                self.problem = 'a Python child of the chain was not recorded'
            for table, merged in ((rec['reads'], self.reads), (rec['writes'], self.writes),
                                  (rec.get('tried', {}), self.tried)):
                for path, stamp in table.items():
                    if not own(path):
                        merged[path] = min(stamp, merged.get(path, stamp))
            checked = rec.get(trace.BOUND_KIND, {})
            for path in sorted(noted & set(rec['reads'])):
                if path not in rec['writes'] and path not in checked and self.problem is None:
                    self.problem = (f'a step of the chain read {path}, which another step '
                                    'wrote, without checking it holds the bytes written')
            for path, stamp in [*rec['reads'].items(), *rec.get('tried', {}).items()]:
                if stamp < first.get(path, (stamp + 1, 0))[0]:
                    first[path] = (stamp, rec['pid'])
                if path in rec['writes']:
                    rewriters.setdefault(path, set()).add(rec['pid'])
            self.imported.update(p for p in rec.get('imported', {}) if not own(p))
            self.import_names.update(rec.get('import_names', []))
            self.removed.update(p for p in rec['removed'] if not own(p))
            self.made.update(p for p in rec.get('made', {}) if not own(p))
            self.listed.update(p for p in rec['listed'] if not own(p))
            self.probed += [(p, how) for p, how in rec['probed'].items()
                            if not own(p)]
            self.saw += [(p, seen) for p, seen in rec.get('saw', {}).items()
                         if not own(p)]
            for path, names in rec.get('import_saw', {}).items():
                self.import_saw.setdefault(path, []).append(names)
            self.modules.update(rec['modules'])
        self.rewrote = {p for p, pids in rewriters.items() if first[p][1] in pids}
        # A folder that was there before the chain began is none it made,
        # though a process asked for it (`mkdir(exist_ok=True)`).
        self.made = {p for p in self.made if born(p, started)}
        # What the chain changed itself: the paths it wrote, removed or
        # made, the folders they sit in, and every folder above them.
        self.changed = set(self.writes) | self.removed | self.made
        self.changed_dirs = {os.path.dirname(p) for p in self.changed}
        self.touched = set(self.changed)
        for path in self.changed:
            parent = os.path.dirname(path)
            while parent not in self.touched and parent != os.path.dirname(parent):
                self.touched.add(parent)
                parent = os.path.dirname(parent)
        # The modules the chain only imported, held by their code.
        self.code = inputs.code_paths(self.records)


def born(path: str, started: int) -> bool:
    """Whether the folder at `path` may have been made at or after
    `started`: by its birth time where the disk keeps one (to its
    float's precision), else its ctime; a folder gone since counts."""
    try:
        st = os.stat(path)
    except OSError:
        return True
    birth = getattr(st, 'st_birthtime', None)
    if birth is not None:
        return int(birth * 1e9) >= started - 1_000_000
    return st.st_ctime_ns >= started


class Sealer:
    """One record being sealed from `traces` (module doc); `problem` is the
    first change the chain did not make itself."""

    def __init__(self, layout: Tree, layer: str, traces: Traces, started: int,
                 previous: Record | None, kind: str = RECORDS) -> None:
        self.layout = layout
        self.root = str(layout.root)
        self.layer = layer
        self.kind = kind
        self.traces = traces
        self.started = started
        self.now = outputs.clock_ns(layout.tmp(layer))
        # Digests of the last record, reused for a file whose stat is the same.
        self.known: dict[str, tuple[str | None, list[int] | None]] = {}
        if previous is not None and not previous.get('problem'):
            self.known = {p: (d, s) for p, (d, s) in previous.get('files', {}).items()
                          if s is not None}
            self.known.update((p, (d, s)) for p, d, s in previous.get('masters', {}).values()
                              if s is not None)
        self.problem: str | None = traces.problem
        # A file's or folder's own start, by its absolute path, where the
        # seal knows when it was first read or listed (`seal_check`).
        self.since: dict[str, int] = {}
        # An imported file's stat before its import, and the digest of the
        # bytes that compiled (`imported_stats`): it must still be exactly
        # both.
        self.loaded: dict[str, tuple[tuple[int, int, int, int], str]] = {}

    def shown(self, path: str) -> str:
        return shown(self.root, path)

    @property
    def in_place(self) -> set[str]:
        """The files the parent's build declares it rewrites in place
        (`IN_PLACE`), and its built plugins, which it reads to keep one
        whose bytes are unchanged (tools/build/outputs.py#publish): a
        process may read one before it rewrites it."""
        found = {str(self.layout.place(item.id, part))
                 for item in self.layout.ancestry(self.layer) for part in IN_PLACE}
        for item in self.layout.ancestry(self.layer):
            if item.mod is None:
                found.update(str(self.layout.out(item.id) / f'{folder.name}.esp')
                             for folder in self.layout.plugin_dirs(item.id))
        return found

    def named(self, path: str) -> str:
        return named(self.shown(path))

    def fail(self, why: str) -> None:
        if self.problem is None:
            self.problem = why

    def file(self, path: str, code: bool = False) -> tuple[str | None, list[int] | None]:
        """A source file's digest (its code's for a module only imported,
        tools/build/inputs.py#code_digest) and trusted stat, failing when it
        changed during the chain (the module doc's rule)."""
        try:
            st = os.stat(path)
        except OSError:
            if self.vanished(path):
                self.fail(f'{self.shown(path)} went missing during the chain')
            return None, None
        held = self.loaded.get(path)
        if held is not None:
            if (st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns) != held[0]:
                self.fail(f'{self.shown(path)} changed during the chain')
        elif st.st_ctime_ns >= self.since.get(path, self.started):
            self.fail(f'{self.shown(path)} changed during the chain')
        sig = steady(st, self.now)
        key = self.shown(path)
        verified: str | None = None
        if (held is None and sig is not None and key in self.known
                and self.known[key][1] == sig and inputs.is_code(self.known[key][0]) == code):
            found = self.known[key][0]
        else:
            if held is not None:
                # One read gives both the bytes `held` names and the code.
                try:
                    with open(path, 'rb') as handle:
                        data = handle.read()
                except OSError:
                    data = None
                verified = None if data is None else hashlib.sha256(data).hexdigest()
                found = (inputs.code_text_digest(data) if code and data is not None
                         else verified)
            else:
                found = inputs.code_digest(path) if code else digest(path)
            # The bytes hashed must be the bytes the stat describes.
            try:
                after = os.stat(path)
            except OSError:
                after = None
            if after is None or signature(after) != signature(st):
                self.fail(f'{self.shown(path)} changed during the chain')
        # A same-tick edit can keep the whole stat: the bytes must be the
        # ones that compiled to the code that ran (TOOL-0799).
        if held is not None and verified != held[1]:
            self.fail(f'{self.shown(path)} changed during the chain')
        return found, sig

    def vanished(self, path: str) -> bool:
        """Whether a file read and missing now may have been there when it
        was read: a process saw it listed, or the nearest folder above it
        that the chain did not change itself changed since the start."""
        name = os.path.basename(path)
        parent = os.path.dirname(path)
        for folder, seen in self.traces.saw:
            if folder == parent and seen is not None and any(e[0] == name for e in seen):
                return True
        while parent and parent != os.path.dirname(parent):
            if parent in self.traces.changed_dirs:
                return False
            try:
                return os.stat(parent).st_mtime_ns >= self.started
            except OSError:
                parent = os.path.dirname(parent)
        return True

    def files(self) -> dict[str, list[Any]]:
        traces = self.traces
        sources: set[str] = set()
        for path, stamp in traces.reads.items():
            if path in traces.writes:
                if stamp < traces.writes[path] and not (path in traces.rewrote
                                                        and path in self.in_place):
                    self.fail(f'the chain read {self.shown(path)} before it rewrote it')
                continue  # its own product
            if path not in traces.removed:
                sources.add(path)
        # A step that found no file and then wrote it hung on whether the
        # file was there: its next run reads it first, which the read rule
        # above refuses, so it is held the same way, and its probe of the
        # path is dropped as the chain's own (`probes`).
        for path, stamp in traces.tried.items():
            if (path in traces.writes and stamp < traces.writes[path]
                    and not (path in traces.rewrote and path in self.in_place)):
                self.fail(f'the chain found no {self.shown(path)} and then wrote it')
        sources |= {p for p in traces.modules if not trace.ignored(p)}
        sources.add(os.path.join(self.root, 'justfile'))
        sources = {p for p in sources if not p.endswith('.pyc') and not trace.ignored(p)}
        if self.kind == PLUGIN:
            # Held by the digest the pack read (`packed`), not as a source,
            # with the shipped records the records' chain writes beside them.
            from tools.mods import generate
            sources.discard(str(product(self.layout, self.layer, RECORDS)))
            sources.discard(os.path.abspath(generate.shipped_json(self.layout, self.layer)))
        code = traces.code
        return {self.shown(p): list(self.file(p, p in code)) for p in sorted(sources)}

    def no_plugin_read(self) -> None:
        """Fail if the records' chain read, listed or probed anything in a
        built plugin folder of the layer's ancestry (module doc)."""
        folders = tuple(str(self.layout.out(item.id)) for item in self.layout.ancestry(self.layer))
        traces = self.traces
        seen = [*traces.reads, *traces.listed, *(p for p, _how in traces.probed),
                *(p for p, _entries in traces.saw)]
        for path in sorted(seen):
            if path in folders or path.startswith(tuple(f + os.sep for f in folders)):
                self.fail(f'the chain read {self.shown(path)}, in a built plugin folder, which '
                          'no product of the records may depend on')
                return

    def masters(self) -> dict[str, list[Any]]:
        """The English masters `just align` dumps for the parent with
        tes3conv, which no trace sees read: each by name, with where
        `MW_DATA` put it, its digest and its trusted stat."""
        parent = self.layout.layer(self.layer).parent
        found: dict[str, list[Any]] = {}
        if self.kind != RECORDS:
            return found  # the plugin's chain converts JSON alone
        for name in self.layout.masters(parent) if parent is not None else []:
            path = master_path(name)
            if path is not None:
                found[name] = [self.shown(path), *self.file(path)]
        return found

    def dirs(self) -> dict[str, list[Any]]:
        """Each folder the chain listed and did not change itself, with its
        entries' digest; a folder it changed is held to the changes it made."""
        traces = self.traces
        seen: dict[str, list[list[list[str]] | None]] = {}
        for folder, entries in traces.saw:
            seen.setdefault(folder, []).append(entries)
        found: dict[str, list[Any]] = {}
        for folder in sorted(traces.listed):
            if trace.ignored(folder + os.sep):
                continue
            try:
                st: os.stat_result | None = os.stat(folder)
            except OSError:
                st = None
            # Stat first, then list once: the stat kept is then no newer
            # than the entries digested.
            now = trace.entries(folder)
            if folder in traces.changed_dirs:
                self.own_changes(folder, now, seen.get(folder, []))
                continue
            for entries in seen.get(folder, []):
                if entries != now:
                    self.fail(f'{self.named(folder)} changed during the chain')
            if st is None or now is None:
                found[self.shown(folder)] = [None, None]
                continue
            if folder not in seen and st.st_mtime_ns >= self.since.get(folder, self.started):
                # Listed before its process recorded entries: only the
                # time can tell.
                self.fail(f'{self.named(folder)} changed during the chain')
            found[self.shown(folder)] = [listed(now), self.dir_sig(st)]
        return found

    def imports(self) -> dict[str, list[list[str]] | None]:
        """Each folder only the import system listed, with its entries
        that could import as a name the chain looked up (module doc)."""
        traces = self.traces
        names = traces.import_names
        found: dict[str, list[list[str]] | None] = {}
        # The names each process saw there: from its own listing, or from
        # the import system's, made before its recorder went in.
        saw: dict[str, list[set[str] | None]] = {}
        for folder, entries in traces.saw:
            matching = trace.importable(entries, names)
            saw.setdefault(folder, []).append(
                None if matching is None else {e[0] for e in matching})
        for folder, lists in traces.import_saw.items():
            saw.setdefault(folder, []).extend(
                {n for n in listed_names if trace.import_stem(n) in names}
                for listed_names in lists)
        for folder in sorted(traces.imported - traces.listed):
            if trace.ignored(folder + os.sep):
                continue
            now = trace.importable(trace.entries(folder), names)
            now_names = None if now is None else {e[0] for e in now}
            if any(seen != now_names for seen in saw.get(folder, [])):
                self.fail(f'{self.named(folder)} changed during the chain')
            found[self.shown(folder)] = now
        return found

    def dir_sig(self, st: os.stat_result) -> list[int] | None:
        sig = steady(st, self.now)
        return None if sig is None else [sig[0], sig[2], sig[3]]

    def own_changes(self, folder: str, now: list[list[str]] | None,
                    seen: list[list[list[str]] | None]) -> None:
        """Fail unless a folder the chain changed differs from what each of
        its processes listed only by entries the chain wrote, made or
        removed there."""
        names_now = {e[0] for e in now or []}
        traces = self.traces
        added = {os.path.basename(p) for p in set(traces.writes) | traces.made
                 if os.path.dirname(p) == folder}
        removed = {os.path.basename(p) for p in traces.removed if os.path.dirname(p) == folder}
        for entries in seen:
            names = {e[0] for e in entries or []}
            extra = sorted(names_now - names - added)
            lost = sorted(names - names_now - removed)
            if extra:
                self.fail(f'{self.shown(os.path.join(folder, extra[0]))} appeared during the '
                          f'chain, made by something else')
            if lost:
                self.fail(f'{self.shown(os.path.join(folder, lost[0]))} was removed during the '
                          f'chain by something else')

    def probes(self) -> dict[str, str]:
        found: dict[str, str] = {}
        for path, how in self.traces.probed:
            if path in self.traces.touched or path.endswith('.pyc') or trace.ignored(path):
                continue
            if trace.probe_now(path, how) != how:
                self.fail(f'{self.shown(path)} changed during the chain')
            found.setdefault(self.shown(path), how)
        return found

    def programs(self) -> dict[str, str | None]:
        found = programs_now(self.layout.root)
        if self.kind == BELOW:
            # The check starts no program (`seal`): only the interpreter
            # that ran it counts.
            found = {name: value for name, value in found.items()
                     if name.startswith('python')}
        for value in found.values():
            path = program_path(value) if value else None
            try:
                if path is not None and os.stat(path).st_ctime_ns >= self.started:
                    self.fail(f'{path} changed during the chain')
            except OSError:
                pass
        return found

    def packed(self) -> tuple[str | None, dict[str, int]]:
        """The digest of the records the chain's pack packed and each parent
        size it wrote (tools/mods/pack.py#packed_path), failing unless the
        records, the parent plugins and the plugin file are still what it
        read and wrote."""
        from tools.mods import pack
        path = pack.packed_path(self.layout, self.layer)
        if os.path.abspath(path) not in self.traces.writes:
            self.fail(f'no pack of the chain wrote {self.shown(str(path))}')
            return None, {}
        try:
            done = json.loads(path.read_text(encoding='utf-8'))
            records, sizes, plugin = str(done['records']), dict(done['sizes']), done['plugin']
        except (OSError, ValueError, KeyError, TypeError):
            self.fail(f'{self.shown(str(path))} is missing or unreadable')
            return None, {}
        built = str(product(self.layout, self.layer, RECORDS))
        if digest(built) != records:
            self.fail(f'{self.shown(built)} changed during the chain')
        from tools.mods import generate
        shipped = str(generate.shipped_json(self.layout, self.layer))
        if digest(shipped) != done.get('shipped'):
            self.fail(f'{self.shown(shipped)} changed during the chain')
        target = str(product(self.layout, self.layer, PLUGIN))
        if digest(target) != plugin:
            self.fail(f'{self.shown(target)} changed during the chain')
        found: dict[str, int] = {}
        for parent, size in sorted(sizes.items()):
            found[self.shown(parent)] = int(size)
            try:
                now: int | None = os.stat(parent).st_size
            except OSError:
                now = None
            if now != size:
                self.fail(f'{self.shown(parent)} changed during the chain')
        return records, found


def seal(layout: Tree, layer: str, folders: list[Path], started: int,
         kind: str = RECORDS, since: dict[str, int] | None = None,
         written: str | None = None,
         loaded: dict[str, tuple[tuple[int, int, int, int], str]] | None = None) -> Record:
    """Write the record of the `kind` chain whose traces are in `folders`
    and that began at `started`, and return it; its 'problem' says why it
    cannot vouch, if it cannot."""
    name = layout.layer(layer).id
    built = product(layout, name, kind)
    target = record_path(layout, name, kind)
    # A `BELOW` seal reads no earlier record: its writer is a check job,
    # whose cache entry refuses a job that read a file and then rewrote it
    # (tools/checks/cache.py#manifest).
    sealer = Sealer(layout, name, Traces(folders, started), started,
                    None if kind == BELOW else reusable(layout, name, kind), kind)
    sealer.since = since or {}
    sealer.loaded = loaded or {}
    out: Record = {'version': VERSION, 'kind': kind, 'layer': name, 'started_ns': started,
                   'problem': None}
    try:
        st = os.stat(built)
    except OSError:
        sealer.fail(f'{sealer.shown(str(built))} is missing or unreadable')
    else:
        out['built'] = [digest(str(built)), signature(st)]
    if kind == BELOW:
        if out.get('built') is not None and out['built'][0] != written:
            sealer.fail(f'another process rewrote {sealer.shown(str(built))} before the seal')
        if any(rec['spawned'] for rec in sealer.traces.records):
            sealer.fail('the check started a program, whose reads no trace holds')
        names = sorted({n for rec in sealer.traces.records for n in rec.get('env', [])})
        out['env'] = {n: os.environ.get(n) for n in names}
    if kind == RECORDS:
        from tools.mods import generate
        report = str(generate.strings_report(layout, name))
        try:
            out['report'] = [digest(report), signature(os.stat(report))]
        except OSError:
            out['report'] = [None, None]
        for step in sealer.traces.records:
            emitted = step.get('generated', {})
            if str(built) in emitted and report in emitted:
                if (not out.get('built') or emitted[str(built)] != out['built'][0]
                        or emitted[report] != out['report'][0]):
                    sealer.fail('records or strings changed between generation and seal')
                else:
                    out['generated'] = True
        sealer.no_plugin_read()
    elif kind == PLUGIN:
        out['records'], out['plugins'] = sealer.packed()
    if sealer.problem is None:
        out['files'] = sealer.files()
        out['masters'] = sealer.masters()
        out['dirs'] = sealer.dirs()
        out['imports'] = sealer.imports()
        out['import_names'] = sorted(sealer.traces.import_names)
        out['probes'] = sealer.probes()
        out['programs'] = sealer.programs()
    if sealer.problem is not None:
        out = {'version': VERSION, 'kind': kind, 'layer': name, 'started_ns': started,
               'problem': sealer.problem, 'built': out.get('built')}
    # Named by the process: two seals of one layer may run at once.
    temporary = target.with_name(f'.{target.name}.{os.getpid()}.tmp')
    temporary.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    os.replace(temporary, target)
    return out


def seal_check(layout: Tree, layer: str, written: str) -> Record | None:
    """Seal the layer's `BELOW` record from what this check process, and
    the loader it was forked from (tools/checks/zygote.py), read so far, as
    the check runner's recorder holds it (tools/checks/trace.py#RECORDER);
    call it once the `BELOW` file is written, with the digest of the bytes
    it wrote (`written`): a record of other bytes, another process's,
    cannot vouch. Outside a traced run there is no complete trace, so it
    removes any record and returns None: the file then cannot vouch, and a
    reader computes the game again.

    A file a process only stat'ed for more than its kind counts as read:
    the build chains' records hold no such stats. The record starts when
    the earliest traced read or listing was made, less `RACY_NS`; each file
    or folder is held from when it was first read or listed, less
    `SINCE_NS`: the loader reads some files before the run's `align`
    rewrites others, which the check reads later.

    The recorder does not see the seal's own work, whose scratch is this
    process's alone: the job's trace folder changes until it ends, and
    a removal of a folder lists it by descriptor. It sees the record
    written, an output of the job."""
    target = record_path(layout, layer, BELOW)
    recorder = trace.RECORDER
    if recorder is None or recorder.pid != os.getpid():
        target.unlink(missing_ok=True)
        return None
    busy, recorder.busy = recorder.busy, True
    try:
        sealed_now = _seal_check(layout, layer, written, recorder, target)
    finally:
        recorder.busy = busy
    recorder.mark('writes', str(target))
    return sealed_now


def imported_stats() -> dict[str, tuple[tuple[int, int, int, int], str]]:
    """Each source file this process imported whose running code was
    checked against its bytes (`tools.VERIFIED`, `tools/__init__.py`
    itself), with the stat `tools/__init__.py` took (`tools.LOADED`; a
    forked check inherits its loader's) and the sha256 of the bytes that
    compiled. No trace sees that file read, as
    it loads before any recorder, so the seal holds it to that whole stat
    instead of a read time (`Sealer.file`). Any other module keeps its read
    time: a matching stat does not show Python ran its source, not a stale
    byte code file (TOOL-0799)."""
    import tools
    return {path: (stamp, tools.VERIFIED[path]) for path, stamp in tools.LOADED.items()
            if stamp is not None and path in tools.VERIFIED}


def clock_offset_ns(folder: Path) -> int:
    """What to add to a trace's monotonic stamp to get the time of `folder`'s
    file system then. A pause between the two clock reads makes it too
    small by the pause, which holds a file from earlier than its read: a
    check that cannot vouch, never one that vouches for a later change.
    `SINCE_NS` absorbs a short pause."""
    return outputs.clock_ns(folder) - time.monotonic_ns()


def _seal_check(layout: Tree, layer: str, written: str, recorder: trace.Recorder,
                target: Path) -> Record:
    folder = target.with_name(f'.below-trace-{os.getpid()}')
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    own = recorder.record()
    records: list[Record] = [own]
    for path in Path(recorder.folder).glob('*.json'):
        if path.stem != str(own['pid']):
            records.append(json.loads(path.read_text()))
    starts = {p.stem for p in Path(recorder.folder).glob('*.start')}
    stamps = [stamp for rec in records for kind in ('reads', 'listed', 'writes')
              for stamp in rec[kind].values()]
    first = min(stamps, default=time.monotonic_ns())
    offset = clock_offset_ns(folder)
    started = first + offset - RACY_NS
    since: dict[str, int] = {}
    # The file and its record are the job's product, never its input: a job
    # that found them unable to vouch reads them before it rewrites them
    # (tools/links/linkmap.py#below_main).
    own_files = {str(product(layout, layer, BELOW)), str(target)}
    for rec in records:
        for kind in ('reads', 'stated'):
            for path in own_files & set(rec.get(kind, {})):
                del rec[kind][path]
        for path in rec.get('stated', {}):
            rec['reads'].setdefault(path, first)
        for kind in ('reads', 'listed'):
            for path, stamp in rec[kind].items():
                since[path] = min(since.get(path, stamp + offset - SINCE_NS),
                                  stamp + offset - SINCE_NS)
        trace.save(str(folder), rec)
    for pid in starts | {str(own['pid'])}:
        trace.start(str(folder), int(pid))
    try:
        return seal(layout, layer, [folder], started, BELOW, since, written, imported_stats())
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def reusable(layout: Tree, name: str, kind: str) -> Record | None:
    """The record whose digests a seal of `name`'s `kind` record reuses for
    a file whose stat is the one it holds (`Sealer.known`): the layer's own
    last one, or, when that cannot vouch, the first sibling's of the same
    kind that can, since siblings share their parent's reads. Without one,
    a seal hashes every source again (TOOL-0591)."""
    own = load(record_path(layout, name, kind))
    if own is not None and not own.get('problem'):
        return own
    parent = layout.layer(name).parent
    for other in layout.layers:
        if other == name or parent is None or layout.layer(other).parent != parent:
            continue
        found = load(record_path(layout, other, kind))
        if found is not None and not found.get('problem'):
            return found
    return None


def load(path: Path) -> Record | None:
    try:
        found = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return found if isinstance(found, dict) and found.get('version') == VERSION else None


# --- checking ----------------------------------------------------------------------

# Keep the last sealed value and verdict for each input in this load.
# Sibling builds often hold the same value, but can disagree after an edit.
_Load = dict[tuple[str, str, str], tuple[Any, str | None]]
_LOAD: ContextVar[_Load | None] = ContextVar('_LOAD', default=None)
# What the chain's programs resolve to now, once per check or per load.
_PROGRAMS: ContextVar[dict[str, dict[str, str | None]] | None] = ContextVar('_PROGRAMS',
                                                                          default=None)
# The layers whose records `vouch` found current, by root and layer id,
# with their built records' status then: one load's inside `one_load`,
# else the process's (`_VOUCHED`).
_LAYERS: ContextVar[dict[tuple[str, str], Any] | None] = ContextVar('_LAYERS', default=None)
_VOUCHED: dict[tuple[str, str], Any] = {}


@contextmanager
def one_load() -> Iterator[None]:
    """Check each path once inside the block, whichever layer's or
    product's record names it: they share their parent's reads. Inside
    another such block, it is that block's load."""
    if _LOAD.get() is not None:
        yield
        return
    token = _LOAD.set({})
    programs = _PROGRAMS.set({})
    layers = _LAYERS.set({})
    try:
        yield
    finally:
        _LAYERS.reset(layers)
        _PROGRAMS.reset(programs)
        _LOAD.reset(token)


def building() -> bool:
    """Whether this process is a step of a build (tools/build/lock.py#STEP).
    Such a step reads products its own chain is still making, which only
    the chain's seal vouches for. A check run's checks run under the build
    lock too, but are no build's steps, so they ask the record first."""
    from tools.build import lock
    return bool(os.environ.get(lock.STEP))


def vouch(layout: Tree, layer: str) -> None:
    """Raise StaleBuild unless the mod layer's records hold (`check`),
    once per process, or once per `one_load` block inside one, while the
    built records keep their status: a long process outlives a build, and
    its loads check again. A layer found current vouches for its mod
    ancestors too, as `check` holds them. A build step checks nothing
    (`building`)."""
    if building():
        return
    seen = _LAYERS.get()
    if seen is None:
        seen = _VOUCHED
    root = str(layout.root)
    name = layout.layer(layer).id
    key = (root, name)
    if key in seen and seen[key] == status_of(product(layout, name, RECORDS)):
        return
    check(layout, name)
    item: str | None = name
    while item is not None and layout.layer(item).mod is not None:
        seen[(root, item)] = status_of(product(layout, item, RECORDS))
        item = layout.layer(item).parent


def status_of(path: Path) -> Any:
    """The file's status, which no trace records
    (tools/tree/shared.py#signature), or None when it is missing."""
    from tools.tree import shared
    return shared.signature(os.path.abspath(path))


def program_now(root: str, name: str) -> str | None:
    """What the chain's program `name` resolves to now (`programs_now`),
    resolved once per check or load."""
    memo = _PROGRAMS.get()
    if memo is None:
        return programs_now(Path(root)).get(name)
    if root not in memo:
        memo[root] = programs_now(Path(root))
    return memo[root].get(name)


def file_differs(full: str, sealed: list[Any]) -> bool:
    found, sig = sealed
    try:
        st = os.stat(full)
    except OSError:
        return found is not None
    if found is None:
        return True
    if sig is not None and signature(st) == sig:
        return False
    if inputs.is_code(found):
        return inputs.code_digest(full) != found
    return digest(full) != found


def dir_differs(full: str, sealed: list[Any]) -> bool:
    found, sig = sealed
    try:
        st = os.stat(full)
    except OSError:
        return found is not None
    if sig is not None and [st.st_ino, st.st_mtime_ns, st.st_ctime_ns] == sig:
        return False
    return listing(full) != found


def differences(rec: Record) -> Iterator[tuple[str, str, str, Any]]:
    """Each (part, path, why, sealed value) the record names, cheapest first."""
    for name, found in rec.get('programs', {}).items():
        yield 'program', name, f'the program {name} changed', found
    for path, size in rec.get('plugins', {}).items():
        yield 'plugin', path, f'{path} changed', size
    for path, found in rec.get('files', {}).items():
        yield 'file', path, f'{path} changed, appeared or went missing', found
    for name, found in rec.get('masters', {}).items():
        yield 'master', name, f'the English master {name} changed or moved', found
    for path, found in rec.get('dirs', {}).items():
        yield 'dir', path, f'{named(path)} gained, lost or renamed an entry', found
    names = rec.get('import_names', [])
    for path, found in rec.get('imports', {}).items():
        yield ('import', path,
               f'{named(path)} gained or lost an entry that could shadow a module',
               {'names': names, 'entries': found})
    for path, how in rec.get('probes', {}).items():
        yield 'probe', path, f'{path} changed, appeared or went missing', how
    for name, value in rec.get('env', {}).items():
        yield 'env', name, f'the environment variable {name} changed', value


def named(path: str) -> str:
    """A recorded folder as a message names it."""
    return 'the repository root' if path == '.' else path


def differs(root: str, part: str, path: str, sealed: Any) -> bool:
    full = os.path.join(root, path)
    if part == 'program':
        return program_now(root, path) != sealed
    if part == 'master':
        where = master_path(path)
        if where is None:
            return True
        shown_then, found, sig = sealed
        if shown(root, where) == shown_then:
            return file_differs(where, [found, sig])
        return digest(where) != found  # another install: the same bytes are the same master
    if part == 'import':
        found = trace.entries(full)
        return trace.importable(found, set(sealed['names'])) != sealed['entries']
    if part == 'plugin':
        try:
            return os.stat(full).st_size != sealed
        except OSError:
            return True
    if part == 'file':
        return file_differs(full, sealed)
    if part == 'dir':
        return dir_differs(full, sealed)
    if part == 'env':
        return os.environ.get(path) != sealed
    return trace.probe_now(full, sealed) != sealed


def check(layout: Tree, layer: str, kind: str = RECORDS) -> Path:
    """The file the layer's `kind` record vouches for (`product`), raising
    StaleBuild unless that record vouches for it and still holds (module
    doc). The plugin file holds only while the records hold, and only if
    it was packed from them. A product of a layer on a mod layer holds
    only while its parent's same product does, and so each mod ancestor's:
    its build read the parent's records, or packed the parent plugin's
    size, which a stale parent's next build changes (plan/261126-1044/D2).
    """
    name = layout.layer(layer).id
    parent = layout.layer(name).parent
    if parent is not None and layout.layer(parent).mod is not None:
        try:
            check(layout, parent, kind)
        except StaleBuild as error:
            shown = product(layout, name, kind).relative_to(layout.root)
            raise StaleBuild(f'{shown} is stale: its parent {parent} is ({error}); '
                             f'run `just build {name}`') from error
    held = sealed(layout, name, RECORDS)
    if kind == RECORDS:
        return product(layout, name, RECORDS)
    plugin = product(layout, name, PLUGIN)
    shown = plugin.relative_to(layout.root)
    rec = sealed(layout, name, PLUGIN)
    if rec.get('records') != (held.get('built') or [None])[0]:
        raise StaleBuild(f'{shown} is stale: it was packed from other records than the '
                         f'current ones; run `just build {name}`')
    return plugin


def sealed(layout: Tree, name: str, kind: str) -> Record:
    """The layer's `kind` record, raising StaleBuild unless it vouches for
    its product and still holds."""
    built = product(layout, name, kind)
    shown = built.relative_to(layout.root)
    # Only a traced run's check seals a `BELOW` record (`seal_check`).
    rebuild = (f'run `just check-quick {name}`' if kind == BELOW
               else f'run `just build {name}`')
    if not built.is_file():
        raise StaleBuild(f'{shown} is missing; {rebuild}')
    rec = load(record_path(layout, name, kind))
    if rec is None or rec.get('kind') != kind:
        raise StaleBuild(f'{shown} has no record of what its build read; {rebuild}')
    if rec.get('problem'):
        raise StaleBuild(f'{shown} is unverified: {rec["problem"]}; {rebuild}')
    if rec.get('built') is None or file_differs(str(built), rec['built']):
        raise StaleBuild(f'{shown} is not the build its record vouches for; {rebuild}')
    if kind == RECORDS:
        from tools.mods import generate
        report = generate.strings_report(layout, name)
        if file_differs(str(report), rec['report']):
            raise StaleBuild(f'{report.relative_to(layout.root)} is not the report its record '
                             f'vouches for; {rebuild}')
    if rec.get('masters') and not os.environ.get('MW_DATA'):
        raise StaleBuild(f'{shown} cannot be checked: MW_DATA is not set, and its build '
                         'read the English masters there')
    memo = _LOAD.get()
    root = str(layout.root)
    programs = _PROGRAMS.set({}) if _PROGRAMS.get() is None else None
    try:
        for part, path, why, value in differences(rec):
            key = (root, part, path)
            previous = memo.get(key) if memo is not None else None
            if previous is not None and previous[0] == value:
                found = previous[1]
            else:
                found = why if differs(root, part, path, value) else None
                if memo is not None:
                    memo[key] = (value, found)
            if found is not None:
                raise StaleBuild(f'{shown} is stale: {found} since its build; {rebuild}')
    finally:
        if programs is not None:
            _PROGRAMS.reset(programs)
    return rec


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    commands = parser.add_subparsers(dest='command', required=True)
    began = commands.add_parser('begin', help='an empty trace folder; prints its path')
    began.add_argument('--layer', required=True)
    sealing = commands.add_parser('seal', help='the record of a finished chain')
    sealing.add_argument('--layer', required=True)
    sealing.add_argument('--kind', choices=KINDS, default=RECORDS)
    sealing.add_argument('--check', action='store_true',
                         help='verify the saved record before exiting')
    sealing.add_argument('--trace', type=Path, action='append', required=True)
    checked = commands.add_parser('check', help="fail unless the layer's record vouches for "
                                  'its product and still holds')
    checked.add_argument('--layer', required=True)
    checked.add_argument('--kind', choices=KINDS, default=RECORDS)
    args = parser.parse_args(argv)
    layout = tree()
    if args.command == 'begin':
        print(begin(layout, args.layer))
        return 0
    if args.command == 'seal':
        try:
            started = outputs.started_ns(layout, args.layer)
        except outputs.StepFailed as error:
            print(f'record: {error}', file=sys.stderr)
            return 1
        done = seal(layout, args.layer, list(args.trace), started, args.kind)
        if done['problem']:
            what = 'records' if args.kind == RECORDS else 'plugin file'
            print(f"record: {args.layer}'s {what} cannot be vouched for, so it reads as stale: "
                  f"{done['problem']}", file=sys.stderr)
        if not args.check:
            return 0
    try:
        check(layout, args.layer, args.kind)
    except StaleBuild as error:
        print(f'record: {error}', file=sys.stderr)
        return 1
    what = '' if args.kind == RECORDS else f"'s {args.kind}"
    print(f'record: {layout.layer(args.layer).id}{what} is current')
    return 0


if __name__ == '__main__':
    sys.exit(main())
