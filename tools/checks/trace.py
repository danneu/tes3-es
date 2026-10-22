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
("is there a keep file?") is recorded with whether it existed. Python's
own imports are left out (their opens and listings come from frozen
importlib); the modules a process imported from the repository are
recorded at exit instead, from `sys.modules`. Environment reads through
`os.environ` are recorded by name.

Anything it cannot place is a problem, and a trace with a problem gives no
cache entry: a listing by file descriptor, `os.system`, a fork, a network
connection. Each process writes `<pid>.start` when the hook goes in and
`<pid>.json` at exit; a start with no record is an incomplete trace too.
"""
from __future__ import annotations

import atexit
import json
import os
import sys
import time
from typing import Any

# The folder the runner gives a check job; unset, nothing is recorded.
ENV = 'TES3ES_TRACE'

# Open flags that make an `os.open` a write.
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
# Paths that never enter a trace: Python's byte code and the read-only,
# content-addressed nix store (a store path changes when its content does,
# and the paths a check depends on reach the key through the environment
# and the runner's fingerprint).
IGNORED_PARTS = ('/__pycache__/', '/nix/store/')
IGNORED_PREFIXES = ('/dev/', '/nix/store/')
# The tables of a record, besides the working-directory changes ('cd').
KINDS: tuple[str, ...] = ('reads', 'writes', 'removed', 'listed', 'probed')
# Open modes that only read, tested before the slower character scan.
READ_MODES = frozenset({'r', 'rb', 'rt', 'br', 'tr'})
# Events that stop a trace from vouching for a run.
UNPLACEABLE = frozenset({'os.system', 'os.fork', 'os.forkpty', 'socket.connect',
                         'socket.getaddrinfo', 'socket.bind', 'os.spawn'})


def ignored(path: str) -> bool:
    return (path.startswith(IGNORED_PREFIXES) or any(p in path for p in IGNORED_PARTS)
            or path.endswith('.pyc'))


class Recorder:
    """One process's record, written to `<folder>/<pid>.json` at exit."""

    def __init__(self, folder: str) -> None:
        self.folder = folder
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

    def tables(self) -> dict[str, dict[str, int]]:
        """Each kind's absolute paths, with the time each was first seen."""
        found: dict[str, dict[str, int]] = {k: {} for k in KINDS}
        cwd = self.cwd
        for kind, path, stamp in self.events:
            try:
                name = os.fsdecode(os.fspath(path))
            except TypeError:
                self.problems.append(f'unplaceable path {path!r}')
                continue
            full = os.path.normpath(os.path.join(cwd, name))
            if kind == 'cd':
                cwd = full
            elif not ignored(full):
                found[kind].setdefault(full, stamp)
        return found

    def from_importlib(self) -> bool:
        frame = sys._getframe(2)
        for _ in range(6):
            if frame is None:
                return False
            if frame.f_code.co_filename.startswith('<frozen importlib'):
                return True
            frame = frame.f_back
        return False

    def hook(self, event: str, args: tuple[Any, ...]) -> None:
        if self.busy:
            return
        if event == 'open':
            path, mode, flags = args
            # An int is a descriptor already opened (and recorded) by path.
            if path is None or isinstance(path, int):
                return
            # Python's imports open sources and byte code; the modules a
            # process imported are recorded at exit instead.
            if isinstance(path, str) and path.endswith(('.py', '.pyc')) and self.from_importlib():
                return
            if mode.__class__ is str:
                writing = mode not in READ_MODES and any(c in mode for c in 'wax+')
            else:
                writing = bool(flags & WRITE_FLAGS)
            self.events.append(('writes' if writing else 'reads', path, time.monotonic_ns()))
        elif event in ('os.scandir', 'os.listdir'):
            path = args[0] if args else '.'
            if self.from_importlib():
                return
            if isinstance(path, int):
                self.problems.append(f'{event} of a descriptor')
            else:
                self.mark('listed', '.' if path is None else path)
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

    def wrap_stat(self) -> None:
        recorder = self
        for name in ('stat', 'lstat'):
            original = getattr(os, name)

            def probe(path: Any, *args: Any, _original: Any = original,
                      **kwargs: Any) -> os.stat_result:
                if path.__class__ is not int and not recorder.busy:
                    if kwargs.get('dir_fd') is not None:
                        recorder.problems.append('stat relative to a descriptor')
                    recorder.events.append(('probed', path, 0))
                return _original(path, *args, **kwargs)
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

    def record(self) -> dict[str, Any]:
        return {'pid': self.pid, 'ppid': os.getppid(), 'argv': sys.argv,
                'cwd': self.cwd, **self.tables(),
                'spawned': self.spawned, 'env': sorted(self.env),
                'modules': self.modules(), 'problems': self.problems}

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
