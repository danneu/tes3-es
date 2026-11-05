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

Only the English dumps go through here, and only by name: a size
threshold on every JSON read would be implicit and would write caches
for any large JSON a test reads. The plugin files keep their parse in a
cache of their own (tools/tree/shared.py#read_json). This cache sits
beside its dump, not in one place for every checkout, so it goes with the
dump.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator
import hashlib
import json
import marshal
import os
from pathlib import Path
from typing import Any

from tools.build import products
from tools.tree import shared

FOLDER = '.parsed'
# The entries kept per folder: one set of dumps and the one before it.
KEEP = 8
# The parse a cached entry stands for; a new Python or marshal format is a
# new name.
VERSION = shared.VERSION


def entry(path: Path, data: bytes) -> Path:
    """Where the parse of `data`, the bytes of `path`, is kept."""
    return entry_of(path, hashlib.sha256(data).hexdigest())


def entry_of(path: Path, digest: str) -> Path:
    """Where the parse of the bytes of `path` whose sha256 is `digest` is kept."""
    return path.parent / FOLDER / f'{digest}-{VERSION}.marshal'


def load(path: str | os.PathLike[str]) -> Any:
    """The parsed JSON of one English dump (see the module docstring);
    in a forked check, the loader's (tools/tree/shared.py)."""
    return shared.english(path, parse)


def parse(path: str | os.PathLike[str]) -> Any:
    """`load` without the loader's store. In a build chain whose alignment
    wrote the dump, the bytes must be the ones it wrote
    (tools/build/products.py#bound)."""
    source = Path(path)
    data = source.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    products.bound(source, digest)
    kept = entry_of(source, digest)
    try:
        return marshal.loads(kept.read_bytes())
    except (OSError, EOFError, ValueError, TypeError):
        pass
    value = json.loads(data.decode('utf-8'))
    save(kept, value)
    return value


def save(kept: Path, value: Any) -> None:
    """Write one entry atomically and drop the oldest past `KEEP`; a
    failure leaves the cache as it was, since it only saves time."""
    temporary = kept.with_name(f'.{kept.name}.{os.getpid()}.tmp')
    try:
        kept.parent.mkdir(exist_ok=True)
        temporary.write_bytes(marshal.dumps(value))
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
