"""The folder where a mod layer keeps its checked source records.

`tools/mods/source.py#kept_source` keeps the records a load checked
against the pin as marshal entries in `FOLDER` under the layer's tmp
folder, and decides what an entry holds and when one matches. This module
owns the folder: where it is, how an entry is written (`write`), how old
ones go (`prune`), and which paths are in it (`is_cache`).

No build or check trace holds the folder (`is_cache`,
tools/checks/trace.py#ignored). An entry adds no input: its name is the
sha256 of its keys, the code stamp, the pin's bytes and the dump's sha256
(`tools/mods/source.py#kept_keys`), and a load still reads the pin and
hashes the dump, which its trace records. So a changed pin, dump or code
looks up another name, never a stale entry. An entry is written whole, by
rename, its first line the sha256 of the rest, so a reader refuses one
damaged since. Any process may write an entry, so a trace that held one
would hang on which process loaded first. The tracer imports this module
before its hook goes in, so it imports nothing of this repository.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re

FOLDER = 'mod-source-cache'
# This checkout's tmp folder (tools/layout.py#TMP; in a check snapshot, the
# snapshot's), spelled as a trace spells a path: absolute, links kept.
TMP_PREFIX = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), 'tmp') + os.sep
# An entry's name (`tools/mods/source.py#kept_path`), or `write`'s
# temporary of one.
ENTRY = re.compile(r'\.?[0-9a-f]{32}\.marshal(?:\.\d+\.tmp)?')
# The entries kept per layer: the whole and the lean one of the current
# keys and of the ones before.
KEEP = 4


def is_cache(path: str) -> bool:
    """Whether `path`, absolute and normalized (a trailing separator
    allowed), is this cache's: a layer's folder under this checkout's tmp
    folder or a file in one, or an entry (or `write`'s temporary of one)
    in a layer's folder of any tree's tmp folder. A test's tree fills its
    cache as this checkout does: it tries an entry and then writes it,
    which both recorders refuse of an input. Any other name in a folder of
    that name outside this checkout (a checkout's own, say) is no cache."""
    if FOLDER not in path:
        return False
    if path.startswith(TMP_PREFIX):
        parts = path[len(TMP_PREFIX):].rstrip(os.sep).split(os.sep)
        return parts[1:2] == [FOLDER] and len(parts) <= 3
    head, name = os.path.split(path)
    head, folder = os.path.split(head)
    return (folder == FOLDER and os.path.basename(os.path.dirname(head)) == 'tmp'
            and ENTRY.fullmatch(name) is not None)


def write(path: Path, body: bytes) -> None:
    """Write one entry whole, by rename, its first line the sha256 of the
    rest; a failure leaves the folder as it was."""
    temporary = path.with_name(f'.{path.name}.{os.getpid()}.tmp')
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with temporary.open('wb') as handle:
            handle.write(hashlib.sha256(body).hexdigest().encode('ascii') + b'\n')
            handle.write(body)
        os.replace(temporary, path)
    except OSError:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass


def prune(folder: Path) -> None:
    """Drop the oldest entries in `folder` past `KEEP`; a failure drops
    nothing more, since the cache only saves time."""
    try:
        entries = sorted(folder.glob('*.marshal'), key=lambda p: p.stat().st_mtime,
                         reverse=True)
        for old in entries[KEEP:]:
            old.unlink(missing_ok=True)
    except OSError:
        pass
