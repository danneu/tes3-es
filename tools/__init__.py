"""The repository tools, one package per concern (plan/261020-0900, C3)."""
import gc
import hashlib as _hashlib
import importlib.machinery as _machinery
import os
import sys as _sys

# A check that `just check` runs is a short-lived process that builds one
# large heap of records and exits; the cyclic collector only walks that
# heap again and again. The runner sets this variable for its checks
# (tools/checks/runner.py#NO_GC); every other use keeps the collector,
# since the voice UI and the unit tests are long-lived processes.
if os.environ.get('TES3ES_NO_GC') == '1':
    gc.disable()

# Each source file this process imported from, with its stat taken just
# before Python first read it: (inode, size, mtime, ctime). A file whose
# stat differs now changed after it was imported, so the code that runs is
# not the bytes on disk (tools/tree/align_cache.py#code_key). A file loaded
# again, under another name, with another stat holds None: two versions of
# it may run, and no one digest names both. Taken with the stat no
# recorder wraps, before either recorder goes in. `LOADS` counts the loads
# noted per file: a module object beyond them was loaded before this
# package could note it, from bytes no stat names.
LOADED: dict[str, tuple[int, int, int, int] | None] = {}
LOADS: dict[str, int] = {}
# The files of `LOADED` whose bytes, read after their stat, compiled to the
# code that ran (`_ran_as_noted`), each with those bytes' sha256: only for
# them does the stat say which code ran, since Python may run a stale byte
# code file of another, and only while the file still holds those bytes.
VERIFIED: dict[str, str] = {}
_stat = os.stat


def _note(path: str) -> None:
    try:
        st = _stat(path)
    except OSError:
        return
    where = os.path.abspath(path)
    LOADS[where] = LOADS.get(where, 0) + 1
    stamp = (st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
    LOADED[where] = LOADED.get(where, stamp) if LOADED.get(where, stamp) == stamp else None


_note(__file__)
# This module's code object. Python read this file before `_note` could
# stat it, so the stat alone cannot say it describes the bytes that run:
# the file's bytes, read after that stat, must compile to this code, or
# its stat holds None (tools/build/record.py#imported_stats).
_CODE = _sys._getframe(0).f_code


def _ran_as_noted() -> None:
    where = os.path.abspath(__file__)
    try:
        with open(__file__, 'rb') as handle:
            data = handle.read()
        same = compile(data, __file__, 'exec', dont_inherit=True) == _CODE
    except (OSError, SyntaxError, ValueError):
        same = False
    if same:
        VERIFIED[where] = _hashlib.sha256(data).hexdigest()
    else:
        VERIFIED.pop(where, None)
        LOADED[where] = None


_ran_as_noted()
_path_stats = _machinery.SourceFileLoader.path_stats


def _noted_path_stats(self: _machinery.SourceFileLoader, path: str) -> dict[str, float]:
    _note(path)
    return _path_stats(self, path)


_machinery.SourceFileLoader.path_stats = _noted_path_stats  # type: ignore[method-assign]

# The runner records what each check process reads, so it can reuse a
# check's result while all of it is unchanged (tools/checks/trace.py).
if os.environ.get('TES3ES_TRACE'):
    from tools.checks import trace as _trace
    _trace.install(os.environ['TES3ES_TRACE'])
# A mod layer's build chain records what it reads the same way, so the
# voice tools know whether its records are current (tools/build/record.py).
if os.environ.get('TES3ES_BUILD_TRACE'):
    from tools.checks import trace as _build_trace
    _build_trace.install_build(os.environ['TES3ES_BUILD_TRACE'])
