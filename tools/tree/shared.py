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

A process no trace records (`traced`), such as the voice UI or a hand
run, keeps the parse of each plugin file under the root's layers folder
(`read_json`, TOOL-0590): a marshal file in `CACHE`, named by the sha256 of
the bytes read and the Python and marshal versions, as the English dumps'
(tools/tree/english.py). An entry can only hold what those bytes parse to:
an edit is a new name, never a stale hit. A traced process, a build
chain's step or a check, never touches the cache, so no record or check
key holds an entry, a probe of one or the folder's listing. Pruning keeps
every entry a record under the tmp folder names.
"""
from __future__ import annotations

import hashlib
import json
import marshal
import os
from pathlib import Path
import sys
from typing import Any, Callable, TypeAlias

from tools.checks import trace
from tools.layout import LAYERS_DIR, TMP
from tools.repo import ROOT

Signature: TypeAlias = tuple[int, int, int, int]

# absolute path -> (the file's signature when parsed, the parsed value)
_PLUGINS: dict[str, tuple[Signature, Any]] = {}
_ENGLISH: dict[str, tuple[Signature, Any]] = {}
# The paths whose stored value this process has handed out.
_TAKEN: set[str] = set()

# The files whose parse `read_json` keeps, and where it keeps them.
LAYERS = str(ROOT / LAYERS_DIR) + os.sep
CACHE = ROOT / TMP / 'parsed'
# The parse an entry stands for; a new Python or marshal format is a new name.
VERSION = f'py{sys.version_info.major}.{sys.version_info.minor}-m{marshal.version}'
# The entries past which `prune` drops the oldest no record names, down to
# half: a few versions of the whole core tree.
KEEP = 40_000
# Whether this process has pruned once already.
_PRUNED = False


def signature(path: str) -> Signature | None:
    """The status a stored value stands for. A check that takes the value
    records a read of the file; one that does not reads the file itself, so
    this stat is no input and no trace records it (`trace.STAT`)."""
    try:
        st = trace.STAT(path)
    except OSError:
        return None
    return (st.st_size, st.st_ino, st.st_mtime_ns, st.st_ctime_ns)


def key(path: str | os.PathLike[str]) -> str:
    return os.path.abspath(os.fspath(path))


def read_json(path: str | os.PathLike[str]) -> Any:
    """`json.load` of a file, as every plugin reader did before; in a
    process no trace records, for a file under the layers folder, from its
    kept parse when there is one (module doc). Every call returns a fresh
    object."""
    with open(path, 'rb') as handle:
        data = handle.read()
    return parse_json(path, data)


def parse_json(path: str | os.PathLike[str], data: bytes) -> Any:
    """`read_json` of `data`, the bytes the caller read at `path`."""
    if not keeps(path):
        return json.loads(data.decode('utf-8'))
    held = kept(data)
    if held is not None:
        return held[0]
    value = json.loads(data.decode('utf-8'))
    keep(data, marshal.dumps(value))
    return value


def keeps(path: str | os.PathLike[str]) -> bool:
    """Whether this process keeps the parse of the file at `path` (module doc)."""
    return not traced() and key(path).startswith(LAYERS)


def kept(data: bytes) -> tuple[Any] | None:
    """The kept parse of `data`, in a 1-tuple, or None when there is none:
    the cache's reads alone, for a caller that parses apart from them
    (tools/tree/align.py#compute). Only for a file `keeps` names."""
    found = entry(data)
    if not found.is_file():
        return None
    try:
        return (marshal.loads(found.read_bytes()),)
    except (OSError, EOFError, ValueError, TypeError):
        return None


def keep(data: bytes, blob: bytes) -> None:
    """Keep `blob`, the marshal of the parse of `data` (`kept`)."""
    prune()
    write(entry(data), blob)


def building() -> bool:
    """Whether this process is a step of a build chain, which records
    through its own recorder, not `trace.RECORDER`
    (tools/checks/trace.py#install_build)."""
    return bool(os.environ.get(trace.BUILD_ENV))


def traced() -> bool:
    """Whether any trace records this process: a build chain's or a
    check's. A traced process never stats, reads, writes or prunes the
    cache, so its record never holds an entry, a probe of one or the
    folder's listing."""
    return building() or trace.RECORDER is not None


def entry(data: bytes) -> Path:
    """Where the parse of a plugin file whose bytes are `data` is kept."""
    return CACHE / f'{hashlib.sha256(data).hexdigest()}-{VERSION}.marshal'


def save(kept: Path, value: Any) -> None:
    write(kept, marshal.dumps(value))


def write(kept: Path, blob: bytes) -> None:
    """Write one entry whole; a failure leaves the cache as it was, since
    it only saves time."""
    temporary = kept.with_name(f'.{kept.name}.{os.getpid()}.tmp')
    try:
        kept.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_bytes(blob)
        os.replace(temporary, kept)
    except OSError:
        temporary.unlink(missing_ok=True)


def prune() -> None:
    """Once per process with no trace (`traced`), past `KEEP` entries: drop
    the oldest that no record under the tmp folder names, down to half of
    `KEEP`."""
    global _PRUNED
    if _PRUNED or traced():
        return
    _PRUNED = True
    try:
        found = list(os.scandir(CACHE))
    except OSError:
        return
    entries = [e for e in found if e.name.endswith('.marshal')]
    if len(entries) <= KEEP:
        return
    named: set[str] = set()
    for path in CACHE.parent.glob('*/*record.json'):
        try:
            held = json.loads(path.read_text(encoding='utf-8')).get('files', {})
        except (OSError, ValueError, AttributeError):
            return  # a record it cannot read may name any entry
        named.update(os.path.basename(p) for p in held
                     if os.path.basename(os.path.dirname(p)) == CACHE.name)
    left = len(entries)
    for old in sorted(entries, key=lambda e: e.stat().st_mtime_ns):
        if left <= KEEP // 2:
            break
        if old.name not in named:
            Path(old.path).unlink(missing_ok=True)
            left -= 1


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
