"""Parsed plugin files and English dumps, loaded once for every forked check.

The check runner starts one loader process (tools/checks/zygote.py) that
parses the layer's plugin files, and later the English dumps, into this
module's stores, then forks one child per check; the children share the
parsed values copy-on-write. Every reader of a plugin file asks `parsed`
and every reader of a dump asks `tools/tree/english.py#load`, which asks
`english`. Outside a forked check both stores are empty, so each call reads
and parses the file as before.

A child gets the stored value of a file the first time it asks, as long
as the file's size, inode and times are still the ones the loader saw;
any later ask, or a changed file, reads the file again, so a caller may
change what it gets, as with `json.load`. Each stored value a child takes
counts as a read of its file in the child's trace (tools/checks/trace.py),
exactly as the open it replaces would have.
"""
from __future__ import annotations

import json
import os
from typing import Any, Callable, TypeAlias

from tools.checks import trace

Signature: TypeAlias = tuple[int, int, int, int]

# absolute path -> (the file's signature when parsed, the parsed value)
_PLUGINS: dict[str, tuple[Signature, Any]] = {}
_ENGLISH: dict[str, tuple[Signature, Any]] = {}
# The paths whose stored value this process has handed out.
_TAKEN: set[str] = set()


def signature(path: str) -> Signature | None:
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (st.st_size, st.st_ino, st.st_mtime_ns, st.st_ctime_ns)


def key(path: str | os.PathLike[str]) -> str:
    return os.path.abspath(os.fspath(path))


def read_json(path: str | os.PathLike[str]) -> Any:
    """`json.load` of a file, as every plugin reader did before."""
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def _take(store: dict[str, tuple[Signature, Any]], path: str | os.PathLike[str]) -> tuple[bool, Any]:
    if not store:
        return False, None
    full = key(path)
    found = store.get(full)
    if found is None or full in _TAKEN or signature(full) != found[0]:
        return False, None
    _TAKEN.add(full)
    if trace.RECORDER is not None:
        trace.RECORDER.mark('reads', full)
    return True, found[1]


def parsed(path: str | os.PathLike[str]) -> Any:
    """The parsed JSON of one plugin file (see the module docstring)."""
    hit, value = _take(_PLUGINS, path)
    return value if hit else read_json(path)


def english(path: str | os.PathLike[str], load: Callable[[str | os.PathLike[str]], Any]) -> Any:
    """The parsed dump at `path` from the store, or `load(path)`."""
    hit, value = _take(_ENGLISH, path)
    return value if hit else load(path)


def _preload(store: dict[str, tuple[Signature, Any]], paths: list[str],
             load: Callable[[str], Any]) -> None:
    for path in paths:
        full = key(path)
        before = signature(full)
        try:
            value = load(full)
        except (OSError, ValueError):
            continue  # the check reads it itself, and reports what it finds
        if before is not None and signature(full) == before:
            store[full] = (before, value)


def preload_plugins(paths: list[str]) -> None:
    """Parse every plugin file into the store (the loader process only)."""
    _preload(_PLUGINS, paths, read_json)


def preload_english(paths: list[str], load: Callable[[str], Any]) -> None:
    """Load every English dump into the store (the loader process only)."""
    _preload(_ENGLISH, paths, load)


def holds(path: str | os.PathLike[str]) -> bool:
    """Whether `parsed` or `english` would hand out the store's value of
    `path` now, without reading the file."""
    full = key(path)
    found = _PLUGINS.get(full) or _ENGLISH.get(full)
    return found is not None and full not in _TAKEN and signature(full) == found[0]


def stored() -> list[str]:
    """Every path the stores hold."""
    return sorted(_PLUGINS) + sorted(_ENGLISH)
