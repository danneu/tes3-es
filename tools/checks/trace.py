"""Record what one check process reads, lists, probes, writes and starts.

The check runner reuses a check's last passing result while everything the
check read is unchanged (tools/checks/cache.py). It learns what a check
read from this recorder, never from a hand-kept list: the runner sets
`ENV` to a folder for each check job, and `tools/__init__.py` calls
`install` in every Python process of the job that imports `tools`, which
is every check and every `python3 -m tools.layout` a recipe runs.

The recorder sees, through Python's audit hooks: every file opened (for
reading or writing, `os.open` included), every directory listed
(`os.scandir`, `os.listdir`, so `Path.glob`, `rglob`, `iterdir`, `os.walk`
and `glob.glob`), every rename and removal, and every program started.
There is no audit event for `stat`, so `install` wraps `os.stat` and
`os.lstat`, which pathlib and `os.path` call: a path a check only probed
("is there a keep file?") is recorded with whether it existed. A stat of
a regular file outside a digest or kind query (`KIND_QUERIES`: `exists`,
`isfile`, `realpath` and the like, which see only the kind) is recorded
as 'stated' too, with the inode, size and times it saw (`fields`): a
check that reads a file's size or time from its status depends on them,
though it never opens it. A digest query counts as a read of the data
or code even when the saved digest still holds (tools/build/inputs.py).
A memo that records its own hits uses `STAT` to check its copy of a file
without recording the status (tools/tree/shared.py). A directory's status counts as its kind. Python's
own imports count like any other read: the source each import opens and
each directory the import system lists, so a module a check imported is
in its key even when it left `sys.modules` (as `runpy` restores
`__main__`), and a new module or package that would shadow one changes a
listing. A module loaded from its byte code is read as its source, and
as the byte code too unless the run compiled it (`own_byte_code`). The modules in `sys.modules` at exit are recorded too.
A file only the import system's loader read is also kept as 'code'
(`import_read`): a key holds such a module by its code, not its bytes
(tools/build/inputs.py#code_digest).
The directories the import system searched before the hook went in, and
the search paths it found missing, are taken from
`sys.path_importer_cache` at exit (`Recorder.searched`).
Environment reads through `os.environ` are recorded by name. An open
for reading of a missing file reads nothing: it is a probe that saw no
file, so a file there later changes the probe, and a read always found
its file. A process tries files it may later write, and Python tries a
module's byte code before its source.

Anything it cannot place is a problem, and a trace with a problem gives no
cache entry: a listing by file descriptor, `os.system`, a fork, a network
connection. Each process writes `<pid>.start` when the hook goes in and
`<pid>.json` at exit; a start with no record is an incomplete trace too.

A mod layer's build chain is recorded the same way, into the folder
`BUILD_ENV` names (tools/build/record.py). That recorder also keeps the
directories each process made and, for each directory it listed, the
entries it saw then (`entries`): the chain changes some folders it lists,
and only the names can tell its own changes from anyone else's. A folder
only the import system listed is
'imported', not 'listed', and the record keeps the module names the
process looked up (`import_names`): only an entry by one of those names
can shadow a module, so a new top-level folder or a Finder `.DS_Store` is
no input. A process that checked the bytes it read of a product of its
chain against the chain's note of them raises `BOUND` with the path
(tools/build/products.py#bound); that recorder keeps it as 'bound'.
"""
from __future__ import annotations

import atexit
import importlib.machinery
import importlib.util
import json
import os
import pathlib
import stat
import sys
import time
from typing import Any

from tools.build import in_place, inputs
from tools.mods import source_cache
from tools.tree import align_cache, english

# The folder the runner gives a check job; unset, nothing is recorded.
ENV = 'TES3ES_TRACE'
# The folder a mod layer's build chain records into (tools/build/record.py).
BUILD_ENV = 'TES3ES_BUILD_TRACE'

# Open flags that make an `os.open` a write.
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
# Paths that never enter a trace, besides the caches their modules name
# (`ignored`): Python's byte code (a read of it is placed by
# `Recorder.tables`) and the read-only, content-addressed nix store (a
# store path changes when its content does, and the paths a check depends
# on reach the key through the environment and the runner's fingerprint).
# No module of this repository writes either, so this module names them.
IGNORED_PARTS = ('/__pycache__/', '/nix/store/')
# The file the macOS Finder leaves in any folder it shows. Git ignores it
# and nothing reads it, so no folder's entries hold it (`entries`) and a
# probe of its kind, as a walk of a folder makes, is no input
# (`Recorder.tables`).
FINDER = '.DS_Store'
# The variable that gives a check run's processes a byte code folder of
# their own (tools/checks/cache.py#private_byte_code).
PYCACHE = 'PYTHONPYCACHEPREFIX'
IGNORED_PREFIXES = ('/dev/', '/nix/store/')
STORE_PART = '/nix/store/'
# The tables of a record, besides the working-directory changes ('cd').
# 'made' holds the directories made, 'imported' the folders only the import
# system listed (a build chain's record only); the cache reads neither.
# 'scratch' holds the directories `tempfile.mkdtemp` made, each new by
# construction, so what lies in one is the process's own
# (tools/checks/cache.py#manifest). 'stated' holds the regular files a
# stat that was no kind query saw, with what it saw (`fields`). 'tried'
# holds the files an open for reading found missing, each with when, as
# 'probed' holds them with what they saw: a job that found no file and then
# wrote it hung on whether it was there.
# 'code' holds the files of 'reads' that only the import system read, a
# module's source for its byte code included: each is held by its code
# (tools/build/inputs.py#code_paths).
KINDS: tuple[str, ...] = ('reads', 'writes', 'removed', 'listed', 'probed', 'made',
                          'imported', 'scratch', 'stated', 'tried', 'code')
# `os.stat` and `os.lstat` before any recorder wraps them: a stat no
# record holds, for a memo that only checks whether its copy of a file is
# current, and for the recorder's own checks.
STAT = os.stat
LSTAT = os.lstat
# The functions that stat a path only to learn its kind, by their code: a
# stat called from one records the kind alone. `realpath` (`Path.resolve`)
# asks each part of a path whether it is a symbolic link.
KIND_QUERIES: frozenset[Any] = frozenset(
    getattr(function, '__code__', None)
    for function in (os.path.exists, os.path.lexists, os.path.isfile, os.path.isdir,
                     os.path.islink, os.path.realpath,
                     pathlib.Path.exists, pathlib.Path.is_file, pathlib.Path.is_dir,
                     pathlib.Path.is_symlink)) - {None}
# `Path.stat` and `Path.lstat`, which pathlib's kind queries call on some
# Python versions (3.13's `Path.exists` calls `self.stat`): a stat from one
# is judged by the function that called it.
PATH_STATS: frozenset[Any] = frozenset(
    getattr(function, '__code__', None)
    for function in (pathlib.Path.stat, pathlib.Path.lstat)) - {None}
# The audit event a build step raises for a product it bound (module doc),
# and the table a build chain's record keeps those paths in.
GENERATED = 'tes3es.generated'
BOUND = 'tes3es.bound'
BOUND_KIND = 'bound'
# The import system's function that lists a folder to search it
# (importlib's FileFinder).
IMPORT_LISTER = '_fill_cache'
# The functions that read a module's source or byte code for its code
# alone: the import system's, and tools/build/inputs.py#read_source.
CODE_READERS: frozenset[Any] = frozenset({
    importlib.machinery.SourceFileLoader.get_data.__code__, inputs.read_source.__code__})
# Open modes that only read, tested before the slower character scan.
READ_MODES = frozenset({'r', 'rb', 'rt', 'br', 'tr'})
# Events that stop a trace from vouching for a run.
UNPLACEABLE = frozenset({'os.system', 'os.fork', 'os.forkpty', 'socket.connect',
                         'socket.getaddrinfo', 'socket.bind', 'os.spawn'})


def seen(mode: int | None, follows: bool) -> str:
    """What a probe saw: `stat:` or `lstat:` (whether it followed a
    symbolic link), then 'dir', 'file', 'link', 'other' or 'missing'."""
    if mode is None:
        kind = 'missing'
    elif stat.S_ISDIR(mode):
        kind = 'dir'
    elif stat.S_ISREG(mode):
        kind = 'file'
    elif stat.S_ISLNK(mode):
        kind = 'link'
    else:
        kind = 'other'
    return ('stat:' if follows else 'lstat:') + kind


def kind_query(frame: Any) -> bool:
    """Whether the stat `frame` made was for a kind query: past any
    `Path.stat` or `Path.lstat` between them, its caller is one."""
    while frame is not None and frame.f_code in PATH_STATS:
        frame = frame.f_back
    return frame is not None and frame.f_code in KIND_QUERIES


def fields(found: os.stat_result, follows: bool) -> str:
    """What a stat of a regular file saw, as 'stated' keeps it: `seen`,
    then the inode, size, modification and change times, the fields a
    caller or a memo of this repository reads from a status."""
    return (f'{seen(found.st_mode, follows)}:{found.st_ino}:{found.st_size}:'
            f'{found.st_mtime_ns}:{found.st_ctime_ns}')


def probe_now(path: str, how: str) -> str:
    """What the probe `how` (a `seen` or `fields` value) would see at
    `path` now."""
    follows = how.startswith('stat:')
    try:
        found = (STAT if follows else LSTAT)(path)
    except OSError:
        return seen(None, follows)
    if how.count(':') > 1 and stat.S_ISREG(found.st_mode):
        return fields(found, follows)
    return seen(found.st_mode, follows)


def ignored(path: str) -> bool:
    """Whether no trace holds `path`: the paths above, and each cache whose
    entries add no input, as the module that writes it names it (its
    `is_cache`, tools/tree/english.py#is_cache for one)."""
    return (path.startswith(IGNORED_PREFIXES) or any(p in path for p in IGNORED_PARTS)
            or path.endswith('.pyc') or english.is_cache(path)
            or align_cache.is_cache(path) or source_cache.is_cache(path)
            or in_place.is_cache(path))


def own_byte_code(path: str) -> bool:
    """Whether `path` is byte code in the run's own folder, which a traced
    process has only from the runner (tools/checks/cache.py#private_byte_code):
    fresh each run and written only from the run's sources, which may not
    change while it runs, so its code is a function of a source the key
    holds."""
    prefix = sys.pycache_prefix
    return bool(prefix) and path.startswith(os.path.join(os.path.normpath(prefix), ''))


def import_stem(name: str) -> str:
    """The module name a folder entry would import as, folded as a
    case-insensitive disk matches it: `foo` for foo.py, foo.cpython-313.so
    or a folder foo; '' for a dotfile."""
    return name.split('.', 1)[0].casefold()


def importable(found: list[list[str]] | None, names: set[str]) -> list[list[str]] | None:
    """The entries of a folder listing (`entries`) that could import as
    one of `names` (folded module names)."""
    if found is None:
        return None
    return [e for e in found if import_stem(e[0]) in names]


def importing() -> bool:
    """Whether the listing being handled is the import system's search of a
    folder: its caller, past the hook (and a test's dispatcher), is the
    finder's `IMPORT_LISTER`."""
    frame = sys._getframe(2)
    for _ in range(2):
        if frame is None:
            return False
        if frame.f_code.co_name == IMPORT_LISTER:
            return True
        frame = frame.f_back
    return False


def import_read() -> bool:
    """Whether the open being handled is the import system reading a
    module's source or byte code: its caller, past the hook (and a test's
    dispatcher), is one of `CODE_READERS`. An open with no Python
    caller (the interpreter reading a script it runs) is none."""
    try:
        frame: Any = sys._getframe(2)
    except ValueError:
        return False
    for _ in range(2):
        if frame is None:
            return False
        if frame.f_code in CODE_READERS:
            return True
        frame = frame.f_back
    return False


def import_caches() -> dict[str, list[str]]:
    """The names each import search path held when the import system last
    listed it (a FileFinder's `_path_cache`), for the folders it listed
    before a recorder went in."""
    found: dict[str, list[str]] = {}
    for path, finder in list(sys.path_importer_cache.items()):
        names = getattr(finder, '_path_cache', None)
        if (isinstance(path, str) and isinstance(names, set)
                and getattr(finder, '_path_mtime', -1) != -1):
            found[os.path.abspath(path)] = sorted(names)
    return found


def module_target() -> list[str]:
    """The module a `python3 -m` process runs, as its argv named it."""
    argv = getattr(sys, 'orig_argv', [])
    for flag, value in zip(argv, argv[1:]):
        if flag == '-m':
            return [value]
    return []


def entries(path: str) -> list[list[str]] | None:
    """A directory's entries, sorted: each name, its kind ('dir', 'file' or
    'link') and a link's target, less the Finder's own file (`FINDER`,
    TOOL-0919); None when it cannot be listed."""
    def entry(found: os.DirEntry[str]) -> list[str]:
        if found.is_symlink():
            return [found.name, 'link', os.readlink(found.path)]
        return [found.name, 'dir' if found.is_dir(follow_symlinks=False) else 'file', '']
    try:
        with os.scandir(path) as listing:
            return sorted(entry(e) for e in listing if e.name != FINDER)
    except OSError:
        return None


class Recorder:
    """One process's record, written to `<folder>/<pid>.json` at exit.
    With `snap`, each directory's entries are kept as first listed
    (`entries`), in the record's 'saw' table."""

    def __init__(self, folder: str, snap: bool = False) -> None:
        self.folder = folder
        self.snap = snap
        self.generated: dict[str, str] = {}
        self.saw: dict[str, list[list[str]] | None] = {}
        # The modules looked up while recording, found or not (`snap` only).
        self.looked: set[str] = set(module_target())
        # The names in each folder the import system listed before this
        # recorder went in (`import_caches`, `snap` only).
        self.import_saw: dict[str, list[str]] = {}
        self.pid = os.getpid()
        self.cwd = os.getcwd()
        # (kind, path as given, monotonic time), placed only at exit so the
        # hook stays cheap: a check opens thousands of files.
        self.events: list[tuple[str, Any, int]] = []
        self.spawned: list[list[str]] = []
        self.env: set[str] = set()
        self.problems: list[str] = []
        self.busy = False
        # The loader process forks its checks on purpose (tools/checks/zygote.py).
        self.forking = False

    def mark(self, kind: str, path: Any) -> None:
        self.events.append((kind, path, time.monotonic_ns()))

    def tables(self) -> dict[str, dict[str, Any]]:
        """Each kind's absolute paths, with the time each was first seen
        (for a probe or a stat, what it first saw)."""
        found: dict[str, dict[str, Any]] = {
            k: {} for k in KINDS + ((BOUND_KIND,) if self.snap else ())}
        cwd = self.cwd
        # The files read other than by the import system, and those it read.
        data: set[str] = set()
        code: set[str] = set()
        for kind, path, stamp in self.events:
            try:
                name = os.fsdecode(os.fspath(path))
            except TypeError:
                self.problems.append(f'unplaceable path {path!r}')
                continue
            full = os.path.normpath(os.path.join(cwd, name))
            imported = kind == 'code'
            if imported:
                kind = 'reads'
            if kind == 'cd':
                cwd = full
            elif kind == 'reads' and full.endswith('.pyc') and STORE_PART not in full:
                # A module loaded from its byte code: Python checks the
                # source only by its time and size, so both are inputs,
                # unless this run compiled it (`own_byte_code`).
                if not own_byte_code(full):
                    found[kind].setdefault(full, stamp)
                try:
                    source = importlib.util.source_from_cache(full)
                except ValueError:
                    continue
                found[kind].setdefault(source, stamp)
                (code if imported else data).add(source)
            elif kind == 'reads' and not ignored(full):
                found[kind].setdefault(full, stamp)
                (code if imported else data).add(full)
            elif kind == 'probed' and os.path.basename(full) == FINDER:
                pass
            elif kind == 'probed' and own_byte_code(full):
                pass
            elif kind == 'probed' and full.endswith('.pyc') and STORE_PART not in full:
                # Byte code Python found none of: it may write it next, so
                # a check's key holds it as it is at the end
                # (tools/checks/cache.py#manifest).
                found[kind].setdefault(full, stamp)
            elif not ignored(full):
                found[kind].setdefault(full, stamp)
        found['code'] = {p: found['reads'][p] for p in sorted(code - data)}
        return found

    def hook(self, event: str, args: tuple[Any, ...]) -> None:
        if self.busy:
            return
        if event == 'open':
            path, mode, flags = args
            # An int is a descriptor already opened (and recorded) by path.
            if path is None or isinstance(path, int):
                return
            if mode.__class__ is str:
                writing = mode not in READ_MODES and any(c in mode for c in 'wax+')
            else:
                writing = bool(flags & WRITE_FLAGS)
            if not writing and not self.there(path):
                # An open that will fail read nothing: it saw no file
                # (module doc).
                self.events.append(('probed', path, seen(None, True)))
                self.mark('tried', path)
                return
            kind = 'writes' if writing else 'code' if import_read() else 'reads'
            self.events.append((kind, path, time.monotonic_ns()))
        elif event in ('os.scandir', 'os.listdir'):
            path = args[0] if args else '.'
            if isinstance(path, int):
                self.problems.append(f'{event} of a descriptor')
            else:
                imported = self.snap and importing()
                self.mark('imported' if imported else 'listed', '.' if path is None else path)
                if self.snap:
                    self.see('.' if path is None else path)
        elif event == 'import':
            if self.snap:
                self.looked.add(args[0])
        elif event == GENERATED and self.snap:
            self.generated[args[0]] = args[1]
        elif event == BOUND:
            if self.snap:
                self.mark(BOUND_KIND, args[0])
        elif event == 'os.mkdir':
            self.mark('made', args[0])
        elif event == 'tempfile.mkdtemp':
            self.mark('scratch', args[0])
        elif event == 'os.chdir':
            if isinstance(args[0], int):
                self.problems.append('os.chdir to a descriptor')
            else:
                self.mark('cd', args[0])
        elif event == 'os.rename':
            self.mark('removed', args[0])
            self.mark('writes', args[1])
        elif event in ('os.remove', 'os.rmdir', 'shutil.rmtree'):
            self.mark('removed', args[0])
        elif event == 'subprocess.Popen':
            self.spawned.append([os.fsdecode(a) for a in args[1]] if args[1] is not None
                                else [os.fsdecode(args[0])])
        elif event in ('os.posix_spawn', 'os.exec'):
            self.spawned.append([os.fsdecode(a) for a in args[1]])
        elif event in UNPLACEABLE and not (self.forking and event == 'os.fork'):
            self.problems.append(f'event {event}')

    def there(self, path: Any) -> bool:
        """Whether a path exists, unrecorded."""
        self.busy = True
        try:
            return os.path.exists(path)
        finally:
            self.busy = False

    def see(self, path: Any) -> None:
        """Keep a directory's entries as this process first lists it."""
        try:
            full = os.path.abspath(os.fsdecode(os.fspath(path)))
        except TypeError:
            return  # `tables` reports the unplaceable path
        if full in self.saw or ignored(full + os.sep):
            return
        self.busy = True
        try:
            self.saw[full] = entries(full)
        finally:
            self.busy = False

    def wrap_stat(self) -> None:
        """Record each path a process probes with what it saw (`seen`), so
        the cache can tell whether it changed before the end of the run."""
        recorder = self
        for name in ('stat', 'lstat'):
            original = getattr(os, name)
            follows = name == 'stat'

            def probe(path: Any, *args: Any, _original: Any = original, _follows: bool = follows,
                      **kwargs: Any) -> os.stat_result:
                if path.__class__ is int or recorder.busy:
                    return _original(path, *args, **kwargs)
                if kwargs.get('dir_fd') is not None:
                    recorder.problems.append('stat relative to a descriptor')
                if not kwargs.get('follow_symlinks', True):
                    _follows = False
                try:
                    found = _original(path, *args, **kwargs)
                except OSError:
                    recorder.events.append(('probed', path, seen(None, _follows)))
                    raise
                if stat.S_ISREG(found.st_mode):
                    caller = sys._getframe(1)
                    if caller.f_code is inputs.data_stat.__code__:
                        recorder.mark('reads', path)
                        return found
                    if caller.f_code is inputs.code_stat.__code__:
                        recorder.mark('code', path)
                        return found
                    if not kind_query(caller):
                        recorder.events.append(('stated', path, fields(found, _follows)))
                recorder.events.append(('probed', path, seen(found.st_mode, _follows)))
                return found
            setattr(os, name, probe)

    def wrap_environ(self) -> None:
        recorder = self
        base = type(os.environ)

        class Recorded(base):  # type: ignore[valid-type, misc]
            def __getitem__(self, key: str) -> str:
                recorder.env.add(os.fsdecode(key) if isinstance(key, bytes) else str(key))
                return base.__getitem__(self, key)
        os.environ.__class__ = Recorded

    def modules(self) -> list[str]:
        found: list[str] = []
        for module in list(sys.modules.values()):
            name = getattr(module, '__file__', None)
            if isinstance(name, str) and name.endswith('.py'):
                found.append(os.path.normpath(os.path.join(os.getcwd(), name)))
        return sorted(set(found))

    def searched(self) -> None:
        """Mark every directory the import system searched as listed, those
        it listed before `install` included: a new module or package in
        one could shadow a module the process imported. A search path it
        found no directory at (no finder) is probed as missing: one that
        appears could shadow a module too."""
        for path, finder in list(sys.path_importer_cache.items()):
            if not isinstance(path, str):
                continue
            if finder is None:
                self.events.append(('probed', path, seen(None, True)))
            elif os.path.isdir(path):
                self.mark('imported' if self.snap else 'listed', path)

    def record(self) -> dict[str, Any]:
        self.searched()
        found = {'pid': self.pid, 'ppid': os.getppid(), 'argv': sys.argv,
                 'cwd': self.cwd, **self.tables(),
                 'spawned': self.spawned, 'env': sorted(self.env),
                 'modules': self.modules(), 'problems': self.problems}
        if self.snap:
            if self.generated:
                found['generated'] = self.generated
            found['saw'] = self.saw
            found['import_saw'] = self.import_saw
            names = self.looked | set(sys.modules)
            found['import_names'] = sorted({part.casefold() for name in names
                                            for part in name.split('.')})
        return found

    def write(self) -> None:
        self.busy = True
        if os.getpid() != self.pid:
            return  # a forked child without exec; `os.fork` is a problem already
        save(self.folder, self.record())

    def snapshot(self, leave: set[str]) -> dict[str, Any]:
        """What the loader read before a fork, for each child's trace: its
        reads, listings, probes and environment reads, without the files in
        `leave` (the stores, which count only when a child takes a value)
        and without its writes, which are no child's outputs."""
        busy, self.busy = self.busy, True
        try:
            found = self.record()
        finally:
            self.busy = busy
        found['reads'] = {p: t for p, t in found['reads'].items() if p not in leave}
        found['code'] = {p: t for p, t in found['code'].items() if p not in leave}
        found['writes'], found['removed'] = {}, {}
        return found

    def rebind(self, folder: str) -> None:
        """Start a fresh record in a forked child, into `folder`."""
        self.folder, self.pid, self.cwd = folder, os.getpid(), os.getcwd()
        self.events, self.spawned, self.env, self.problems = [], [], set(), []
        self.forking = False
        self.busy = True
        try:
            start(folder, self.pid)
        finally:
            self.busy = False


def save(folder: str, record: dict[str, Any]) -> None:
    """Write one process's record as `<pid>.json` in `folder`."""
    temporary = os.path.join(folder, f".{record['pid']}.tmp")
    with open(temporary, 'w', encoding='utf-8') as handle:
        json.dump(record, handle)
    os.replace(temporary, os.path.join(folder, f"{record['pid']}.json"))


def start(folder: str, pid: int) -> None:
    """Mark a traced process as started; its record must follow."""
    with open(os.path.join(folder, f'{pid}.start'), 'w'):
        pass


# The process's recorder once `install` has run.
RECORDER: Recorder | None = None


def install(folder: str) -> Recorder:
    """Start recording this process into `folder`; returns the recorder."""
    global RECORDER
    recorder = RECORDER = Recorder(folder)
    start(folder, recorder.pid)
    recorder.wrap_stat()
    recorder.wrap_environ()
    sys.addaudithook(recorder.hook)
    atexit.register(recorder.write)
    return recorder


def install_build(folder: str) -> Recorder:
    """Start recording this process of a mod layer's build chain into
    `folder` (module doc). It is no `RECORDER`: a check job's recorder may
    run beside it, and the check loader's forks are not the chain's."""
    recorder = Recorder(folder, snap=True)
    recorder.import_saw = import_caches()
    start(folder, recorder.pid)
    recorder.wrap_stat()
    sys.addaudithook(recorder.hook)
    atexit.register(recorder.write)
    return recorder
