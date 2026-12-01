"""Bind what a build chain reads of its own products to the bytes it wrote
(TOOL-0592).

A file the chain wrote and then read is its product, not a source
(tools/build/record.py), so its record holds no stat or digest of it. Yet
the file sits at a shared path: a hand-run `just align` that began
earlier, on older inputs, may replace the parent's aligned tables or an
English dump after the chain wrote it and before a later step reads it,
and a hand-run source check may replace a mod's source dump with other
bytes for the same records, which its pin cannot tell apart
(tools/mods/source.py#load). The record would then vouch for records made
from another alignment or another dump.

So in a chain's step (one `trace.BUILD_ENV` names), each writer of a
product a later step reads notes the sha256 of the bytes it wrote, taken
before it replaced the shared path (`made`). The note sits in the chain's
own products folder (`folder_of`), beside its trace folders, where
nothing outside the chain writes and `record.begin` clears it. A reader
hashes the very bytes it parses and checks them against the note
(`bound`): a difference fails the step, and a match is marked in its
trace, so the seal can refuse a read of a noted product that no check
covered (record.py#Traces). The seal drops every path in that folder, as
it drops the trace folders: its notes never enter a record. Outside a
chain nothing is noted or checked.
"""
from __future__ import annotations

import hashlib
import json
import mmap
import os
from pathlib import Path
import sys
from typing import TextIO

from tools.checks import trace

# The chain's products folder, beside its trace folders, and its notes'
# suffix, which no process record of the chain has.
PRODUCTS = 'products'
NOTE = '.note'


class Replaced(RuntimeError):
    """A product of the chain whose bytes are not the ones it wrote."""


def folder_of(traced: str | os.PathLike[str]) -> Path:
    """The products folder of the chain whose trace folder is `traced`:
    every trace folder of a chain sits in one folder (record.py#begin)."""
    return Path(traced).parent / PRODUCTS


def folder() -> Path | None:
    """This step's chain's products folder, or None outside a chain."""
    traced = os.environ.get(trace.BUILD_ENV)
    return folder_of(traced) if traced else None


def where(path: str | os.PathLike[str]) -> str:
    """A path as a trace places it: absolute and normalized."""
    return os.path.abspath(os.fspath(path))


def note_path(products: Path, path: str | os.PathLike[str]) -> Path:
    return products / f'{hashlib.sha256(where(path).encode()).hexdigest()[:32]}{NOTE}'


def made(path: str | os.PathLike[str], digest: str) -> None:
    """Note that this chain wrote `digest`'s bytes at `path` (module doc)."""
    products = folder()
    if products is None:
        return
    products.mkdir(exist_ok=True)
    note = note_path(products, path)
    part = note.with_name(f'.{note.name}.{os.getpid()}.tmp')
    part.write_text(json.dumps({'path': where(path), 'sha256': digest}) + '\n',
                    encoding='utf-8')
    os.replace(part, note)


def bound(path: str | os.PathLike[str], digest: str) -> None:
    """Check that `digest`, of the bytes just read at `path`, is what this
    chain wrote there, if it wrote it; raise Replaced otherwise."""
    products = folder()
    if products is None:
        return
    note = note_path(products, path)
    # A probe, not an open: a check's recorder takes a failed open for a
    # read of a file that went missing (tools/checks/cache.py#manifest).
    if not note.exists():
        return  # no step of the chain wrote it: a source, which the record holds
    try:
        held = json.loads(note.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return
    if held.get('path') != where(path) or held.get('sha256') != digest:
        raise Replaced(f'{path} is not the file this build chain wrote: another process '
                       'replaced it during the chain; run the build again')
    sys.audit(trace.BOUND, where(path))


def noted(products: Path) -> set[str]:
    """Every path the chain noted in `products` (`made`); ValueError for a
    note that cannot be read, since the seal could not tell what it binds."""
    found: set[str] = set()
    for note in products.glob(f'*{NOTE}') if products.is_dir() else ():
        try:
            found.add(str(json.loads(note.read_text(encoding='utf-8'))['path']))
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise ValueError(f'the product note {note} cannot be read: {error}') from error
    return found


def digest_of(data: bytes | mmap.mmap) -> str:
    return hashlib.sha256(data).hexdigest()


class Hashed:
    """A text stream whose writes are hashed as the UTF-8 bytes they write
    (the stream must not translate newlines)."""

    def __init__(self, stream: TextIO) -> None:
        self.stream = stream
        self.sha = hashlib.sha256()

    def write(self, text: str) -> int:
        self.sha.update(text.encode('utf-8'))
        return self.stream.write(text)

    def hexdigest(self) -> str:
        return self.sha.hexdigest()
