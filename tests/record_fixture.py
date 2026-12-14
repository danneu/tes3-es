"""Record a build step in the test's own process, as a step of a mod
layer's chain records itself (tools/checks/trace.py#install_build,
tools/build/record.py).

An audit hook cannot be removed, so one hook goes in on first use and
hands each event to the recording open at the time, if any; `os.stat` and
`os.lstat` are wrapped only inside the block. Each block writes one
process record under its own number, so several steps can share a folder,
and sees only its own thread, as a process of the chain sees only itself
(a test's server thread runs beside it). A recorded process wraps `os.stat` before it imports shutil, which then
removes a tree by path; this process imported shutil first, so the block's
thread removes trees by path too (`_rmtree_by_path`) rather than list a
folder by descriptor, which the recording cannot place.
"""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
import itertools
import os
from pathlib import Path
import shutil
import sys
import threading
from typing import Any, Callable

from tools.checks import trace

# The open recordings, each with its thread; `outside` sets _PAUSED.
_OPEN: list[tuple[trace.Recorder, int]] = []
_PAUSED: list[bool] = []
_HOOKED: list[bool] = []
_NUMBERS = itertools.count(10 ** 9)


def _dispatch(event: str, args: tuple[Any, ...]) -> None:
    if _OPEN and not _PAUSED and _OPEN[-1][1] == threading.get_ident():
        _OPEN[-1][0].hook(event, args)


def _own_thread(wrapped: Callable[..., Any], plain: Callable[..., Any],
                thread: int) -> Callable[..., Any]:
    def call(*args: Any, **kwargs: Any) -> Any:
        if threading.get_ident() == thread and not _PAUSED:
            return wrapped(*args, **kwargs)
        return plain(*args, **kwargs)
    return call


def _rmtree_by_path(path: Any, ignore_errors: bool = False, onerror: Any = None,
                    *, onexc: Any = None, dir_fd: int | None = None) -> None:
    """`shutil.rmtree` as a recorded process runs it: by path, never by
    descriptor. The tree's own symlinks are removed, not followed; a
    failure is ignored or raised, as `ignore_errors` says (no caller in a
    recorded step passes `onerror` or `onexc`, so neither is called)."""
    sys.audit('shutil.rmtree', path, dir_fd)
    try:
        if os.path.islink(path):
            raise OSError(f'Cannot call rmtree on a symbolic link: {path}')
        for top, dirs, files in os.walk(path, topdown=False):
            for name in files:
                os.unlink(os.path.join(top, name))
            for name in dirs:
                inner = os.path.join(top, name)
                (os.unlink if os.path.islink(inner) else os.rmdir)(inner)
        os.rmdir(path)
    except OSError:
        if not ignore_errors:
            raise


@contextmanager
def recording(folder: Path, snap: bool = True) -> Iterator[trace.Recorder]:
    """Record what the block reads into `folder` as one process would: of
    a build chain, or with `snap` False, of a check job."""
    if not _HOOKED:
        sys.addaudithook(_dispatch)
        _HOOKED.append(True)
    folder.mkdir(parents=True, exist_ok=True)
    recorder = trace.Recorder(str(folder), snap=snap)
    recorder.pid = next(_NUMBERS)
    trace.start(str(folder), recorder.pid)
    saved = os.stat, os.lstat
    remover = shutil.rmtree
    recorder.wrap_stat()
    thread = threading.get_ident()
    shutil.rmtree = _own_thread(_rmtree_by_path, remover, thread)  # type: ignore[assignment]
    os.stat = _own_thread(os.stat, saved[0], thread)  # type: ignore[assignment]
    os.lstat = _own_thread(os.lstat, saved[1], thread)  # type: ignore[assignment]
    _OPEN.append((recorder, thread))
    try:
        yield recorder
    finally:
        _OPEN.remove((recorder, thread))
        os.stat, os.lstat = saved
        shutil.rmtree = remover  # type: ignore[assignment]
        recorder.busy = True
        trace.save(str(folder), recorder.record())


@contextmanager
def outside() -> Iterator[None]:
    """Run the block unrecorded, as another process changing the tree
    while a step of the chain runs."""
    _PAUSED.append(True)
    try:
        yield
    finally:
        _PAUSED.pop()
