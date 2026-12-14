"""The English dumps, parsed once per content.

`just align` writes a tes3conv dump of each English master (tools/layout.py
`Tree.english`), and about a dozen checks parse the same three files, the
largest 180 MB, for about a second each. `load` returns what
`json.load(open(path, encoding="utf-8"))` returns, but keeps each parsed
dump as a marshal file in a `.parsed` folder beside it, named by the
sha256 of the dump's bytes and the Python and marshal versions. A reader
hashes the bytes it read, so an entry can only ever hold what those bytes
parse to: a changed dump is a new name, never a stale hit. Every call
returns a fresh object, so a caller may change what it gets.

Only tes3conv dumps go through here, and only by name: the English
dumps, and a mod layer's source dump for a reader that needs its records
whole (tools/mods/widths.py#lint_widths). A size threshold on every JSON
read would be implicit and would write caches for any large JSON a test
reads. The plugin files keep their parse in a cache of their own
(tools/tree/shared.py#read_json). This cache sits beside its dump, not in
one place for every checkout, so it goes with the dump.

No build or check trace holds this cache (`is_cache`,
tools/checks/trace.py#ignored): an entry adds no input, since its reader
hashes the dump bytes it read, and a trace records that read. Any process
may write an entry, so a trace that held one would hang on which process
parsed first. The tracer imports this module before its hook goes in, so
the module imports nothing of this repository at its top.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator
import hashlib
import json
import marshal
import os
from pathlib import Path
import re
import sys
from typing import Any

FOLDER = '.parsed'
# This checkout's tmp folder (tools/layout.py#TMP; in a check snapshot, the
# snapshot's), spelled as a trace spells a path: absolute, links kept.
TMP_PREFIX = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), 'tmp') + os.sep
# An entry's name (`entry_of`), or `write`'s temporary of one.
ENTRY = re.compile(r'\.?[0-9a-f]{64}-py\d+\.\d+-m\d+\.marshal(?:\.\d+\.tmp)?')
# The entries kept per folder: one set of dumps and the one before it.
KEEP = 8
# The parse a cached entry stands for; a new Python or marshal format is a
# new name.
VERSION = f'py{sys.version_info.major}.{sys.version_info.minor}-m{marshal.version}'


def is_cache(path: str) -> bool:
    """Whether `path`, absolute and normalized (a trailing separator
    allowed), is this module's cache: a `FOLDER` under this checkout's tmp
    folder or a file in one, or an entry (or `write`'s temporary of one)
    in a `FOLDER` under any tree's tmp folder. A test's tree fills its
    cache as this checkout does: it tries an entry and then writes it,
    which both recorders refuse of an input. Any other name in a folder of
    that name outside this checkout is no cache."""
    if FOLDER not in path:
        return False
    folder, name = os.path.split(path.rstrip(os.sep))
    if path.startswith(TMP_PREFIX):
        return name == FOLDER or os.path.basename(folder) == FOLDER
    return (os.path.basename(folder) == FOLDER and f'{os.sep}tmp{os.sep}' in folder
            and ENTRY.fullmatch(name) is not None)


def entry(path: Path, data: bytes) -> Path:
    """Where the parse of `data`, the bytes of `path`, is kept."""
    return entry_of(path, hashlib.sha256(data).hexdigest())


def entry_of(path: Path, digest: str) -> Path:
    """Where the parse of the bytes of `path` whose sha256 is `digest` is kept."""
    return path.parent / FOLDER / f'{digest}-{VERSION}.marshal'


def load(path: str | os.PathLike[str]) -> Any:
    """The parsed JSON of one English dump (see the module docstring);
    in a forked check, the loader's (tools/tree/shared.py)."""
    from tools.tree import shared  # module doc: no import at the top
    return shared.english(path, parse)


def parse(path: str | os.PathLike[str]) -> Any:
    """`load` without the loader's store. In a build chain whose alignment
    wrote the dump, the bytes must be the ones it wrote
    (tools/build/products.py#bound)."""
    from tools.build import products  # module doc: no import at the top
    source = Path(path)
    data = source.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    products.bound(source, digest)
    return parse_bytes(source, data, digest)


def parse_bytes(source: Path, data: bytes, digest: str) -> Any:
    """The parse of `data`, the bytes of the dump at `source` whose sha256
    is `digest`, from its kept entry when there is one (module doc). The
    caller has checked the bytes (`products.bound`)."""
    held = kept(source, digest)
    if held is not None:
        return held[0]
    value = json.loads(data.decode('utf-8'))
    keep(source, digest, marshal.dumps(value))
    return value


def kept(source: Path, digest: str) -> tuple[Any] | None:
    """The kept parse of the bytes of `source` whose sha256 is `digest`,
    in a 1-tuple, or None when there is none: the cache's reads alone, for
    a caller that parses apart from them (tools/tree/align.py#compute)."""
    try:
        return (marshal.loads(entry_of(source, digest).read_bytes()),)
    except (OSError, EOFError, ValueError, TypeError):
        return None


def keep(source: Path, digest: str, blob: bytes) -> None:
    """Keep `blob`, the marshal of the parse of those bytes (`kept`)."""
    write(entry_of(source, digest), blob)


def save(kept: Path, value: Any) -> None:
    write(kept, marshal.dumps(value))


def write(kept: Path, blob: bytes) -> None:
    """Write one entry atomically and drop the oldest past `KEEP`; a
    failure leaves the cache as it was, since it only saves time."""
    temporary = kept.with_name(f'.{kept.name}.{os.getpid()}.tmp')
    try:
        kept.parent.mkdir(exist_ok=True)
        temporary.write_bytes(blob)
        os.replace(temporary, kept)
        entries = sorted(kept.parent.glob('*.marshal'),
                         key=lambda p: p.stat().st_mtime, reverse=True)
        for old in entries[KEEP:]:
            old.unlink(missing_ok=True)
    except OSError:
        temporary.unlink(missing_ok=True)


def files(paths: Iterable[str | os.PathLike[str]]) -> Iterator[Any]:
    """`load` of each path, in order, one at a time (as `align.json_files`)."""
    for path in paths:
        yield load(path)
