"""A mod layer's English source: the pin, the file in place and its dump.

The English mod is not ours to commit (plan D3), so it sits Git-ignored
under `tools/layout.py#Tree.source` and the layer tracks only its pin
(the `mod-source` part): the file name, the Nexus page, the version, the
sha256 and size, and one fingerprint per record. Every reader goes through
`load`, which hashes the file against the pin before it reads a record,
so the build and every check see only the pinned bytes (plan I5). The
tes3conv dump is named by the file's sha256, so a dump can only ever hold
what those bytes convert to.

Usage:
    python3 -m tools.mods.source fetch --layer ID <plugin or download> [<readme>]
    python3 -m tools.mods.source pin --layer ID <file> [--page URL] [--version V] [--dry-run]
                                     [--with <path in the data folder>]...

`fetch` checks a file the person downloaded against the pin, puts it (and
the readme, when given) in place and dumps it; on a mismatch it names the
records added, removed or changed. Given the whole download instead (an
archive or its unpacked folder), it finds the plugin and readme in it and
also places every file beside the plugin, the mod's meshes and textures. `pin` rewrites the pin from a file, for
a new mod version. With a pin already there, it first compares the file
against the outgoing English, which must still be in place, and reports
each string it changes, adds or removes with the outgoing Spanish
(tools/mods/repin.py); `--dry-run` only prints that. `mod-coverage` then
names the own strings the new pin made stale, and `batch extract` shows
each one's outgoing English and Spanish.

The pin's `[files]` holds every other English file the layer translates,
such as a Lua context's catalog, `l10n/<Context>/en.yaml`, by its path in
the data folder; `pin --with` adds one, and a re-pin hashes each from the
new plugin's folder. `located` checks them as it checks the plugin, so a
mismatch fails the build alike (plan/261126-1044/D11).
"""
from __future__ import annotations

import argparse
from collections.abc import Collection, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from functools import lru_cache
import hashlib
import json
import marshal
import mmap
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from typing import Any
import zipfile

from tools.build import products
from tools.layout import Tree, tree
from tools.mods import source_cache

Record = dict[str, Any]

# The pin's keys besides the record table; `readme` may be empty.
PIN_KEYS: tuple[str, ...] = ('file', 'page', 'version', 'sha256', 'size', 'readme')
# Hex digits kept of a record's or a string's sha256: enough to tell two
# versions of one record apart, short enough to read in a table.
FINGERPRINT = 16
# Suffixes `fetch` reads as a whole download rather than the plugin.
DOWNLOADS: tuple[str, ...] = ('.7z', '.zip', '.rar')


class SourceError(ValueError):
    """The source is missing, does not match its pin, or cannot be read."""


@dataclass(frozen=True)
class Pin:
    """One mod layer's pin (the `mod-source` part). `files` holds every
    other English file the layer translates, such as a Lua context's
    `l10n/<Context>/en.yaml`: its path in the mod's data folder and its
    sha256 (plan/261126-1044/D11, `pinned_files`)."""
    file: str
    page: str
    version: str
    sha256: str
    size: int
    readme: str
    records: dict[str, str] = field(default_factory=dict)
    files: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Source:
    """The pinned English mod, read: its records in file order, the header
    first."""
    pin: Pin
    path: Path
    records: list[Record]


def fingerprint(value: Any) -> str:
    """A short, stable digest of a JSON value (a record or a string)."""
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:FINGERPRINT]


def grid_of(rec: Record) -> str:
    """An exterior cell's or path grid's grid as a key part, `x,y`."""
    grid = (rec.get('data') or {}).get('grid') or [0, 0]
    return f'{grid[0]},{grid[1]}'


def record_key(rec: Record, topic: str) -> str:
    """How the pin and the build's reports name a source record: `Header`,
    `<Type>:<id>`, and an INFO under its topic, `DialogueInfo:<topic>:<id>`
    (INFO ids are unique only inside a topic). An interior cell is keyed by
    its name and an exterior one by its grid, `Cell:x,y`, since exteriors
    may share a name or have none. A path grid is keyed by its cell the
    same way: by name when its grid is 0,0, which is an interior's, as
    OpenMW reads it (`apps/openmw/mwworld/store.cpp#Store<ESM::Pathgrid>::load`),
    else by grid. Land is keyed by its grid."""
    kind = str(rec.get('type'))
    if kind in ('Header', 'TES3'):
        return 'Header'
    if kind == 'DialogueInfo':
        return f'DialogueInfo:{topic}:{rec.get("id")}'
    if kind == 'Cell' and 'IS_INTERIOR' not in str((rec.get('data') or {}).get('flags', '')):
        return f'Cell:{grid_of(rec)}'
    if kind == 'PathGrid':
        grid = grid_of(rec)
        return f'PathGrid:{rec.get("cell") if grid == "0,0" else grid}'
    if kind == 'Landscape':
        grid = rec.get('grid') or [0, 0]
        return f'Landscape:{grid[0]},{grid[1]}'
    rid = rec.get('id') or rec.get('effect_id') or rec.get('skill_id') or rec.get('name')
    return f'{kind}:{rid}'


def keyed(records: Iterable[Record]) -> Iterator[tuple[str, Record]]:
    """Each record with its `record_key`, in file order."""
    topic = ''
    for rec in records:
        if rec.get('type') == 'Dialogue':
            topic = str(rec.get('id'))
        yield record_key(rec, topic), rec


def fingerprints(records: Iterable[Record]) -> dict[str, str]:
    """`record_key` -> `fingerprint` of every record; a repeated key is an error."""
    out: dict[str, str] = {}
    for key, rec in keyed(records):
        if key in out:
            raise SourceError(f'two records share the key {key!r}')
        out[key] = fingerprint(rec)
    return out


def file_sha(path: Path) -> str:
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


# --- the pin ---------------------------------------------------------------

def pin_bytes(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as error:
        raise SourceError(f'{path}: {error}') from error


def read_pin(path: Path) -> Pin:
    return parse_pin(path, pin_bytes(path))


def pin_names(layout: Tree, layer: str) -> tuple[str, tuple[str, ...]]:
    """The English plugin and extra files the checks must hash or load.
    Read the whole pin each time so a trace sees it and edits take effect."""
    path = layout.path(layer, 'mod-source')
    return _pin_names(path, pin_bytes(path))


@lru_cache(maxsize=32)
def _pin_names(path: Path, raw: bytes) -> tuple[str, tuple[str, ...]]:
    """Share only immutable names. A full Pin has mutable record and file tables."""
    pin = parse_pin(path, raw)
    return pin.file, tuple(pin.files)


def parse_pin(path: Path, raw: bytes) -> Pin:
    """The pin whose bytes, read at `path`, are `raw`, its lines read as
    `Path.read_text` reads them."""
    text = raw.decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise SourceError(f'{path}: {error}') from error
    if not set(PIN_KEYS) | {'records'} <= set(data) <= set(PIN_KEYS) | {'records', 'files'}:
        raise SourceError(f'{path}: keys must be exactly {sorted(PIN_KEYS)}, [records] and '
                          'an optional [files]')
    for key in PIN_KEYS:
        wanted = int if key == 'size' else str
        if not isinstance(data[key], wanted) or (key != 'readme' and not data[key]):
            raise SourceError(f'{path}: {key} must be a nonempty {wanted.__name__}')
    records = data['records']
    if not isinstance(records, dict) or not all(isinstance(v, str) for v in records.values()):
        raise SourceError(f'{path}: [records] maps record keys to fingerprints')
    if '/' in data['file'] or '/' in data['readme']:
        raise SourceError(f'{path}: file and readme are file names')
    files = data.get('files', {})
    if not isinstance(files, dict) or not all(
            isinstance(v, str) and is_data_path(k) for k, v in files.items()):
        raise SourceError(f'{path}: [files] maps relative paths in the data folder to sha256s')
    return Pin(data['file'], data['page'], data['version'], data['sha256'], data['size'],
               data['readme'], dict(records), dict(files))


def is_data_path(path: str) -> bool:
    """Whether `path` is a relative path inside a data folder, with `/`
    between its parts."""
    parts = path.split('/')
    return bool(path) and '\\' not in path and all(part not in ('', '.', '..') for part in parts)


def toml_string(value: str) -> str:
    # A JSON string is a TOML basic string for every character JSON escapes.
    return json.dumps(value, ensure_ascii=False)


def write_pin(path: Path, pin: Pin) -> None:
    lines = ['# The pinned English source of this mod layer (tools/mods/source.py).',
             '# Put the file in place with `python3 -m tools.mods.source fetch`;',
             '# `records` holds one fingerprint per record, by record key.', '']
    for key in PIN_KEYS:
        value = getattr(pin, key)
        lines.append(f'{key} = {value if isinstance(value, int) else toml_string(value)}')
    if pin.files:
        lines += ['', '[files]']
        lines += [f'{toml_string(key)} = {toml_string(value)}'
                  for key, value in sorted(pin.files.items())]
    lines += ['', '[records]']
    lines += [f'{toml_string(key)} = {toml_string(value)}' for key, value in pin.records.items()]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def pin_of(layout: Tree, layer: str) -> Pin:
    return read_pin(layout.path(layer, 'mod-source'))


# --- the file in place -----------------------------------------------------

def fetch_text(layout: Tree, layer: str, pin: Pin) -> str:
    """What to do when the source is not in place."""
    return (f'download {pin.file} version {pin.version} from {pin.page} and run '
            f'`python3 -m tools.mods.source fetch --layer {layer} <downloaded file>'
            + (' <readme>' if pin.readme else '') + '`; it is checked against '
            f'{layout.place(layer, "mod-source").relative_to(layout.root)} and placed in '
            f'{layout.source(layer).relative_to(layout.root)}/')


def located(layout: Tree, layer: str) -> tuple[Pin, Path]:
    """The pin and the source file, checked against it: a missing file or
    another sha256 is a SourceError that says how to fetch the pinned one."""
    pin = pin_of(layout, layer)
    return pin, placed(layout, layer, pin)


def placed(layout: Tree, layer: str, pin: Pin) -> Path:
    """The source file of `pin`, checked against it as `located` checks it."""
    path = layout.source(layer) / pin.file
    if not path.is_file():
        raise SourceError(f'{path.relative_to(layout.root)} is missing; '
                          + fetch_text(layout, layer, pin))
    sha = file_sha(path)
    if sha != pin.sha256:
        raise SourceError(f'{path.relative_to(layout.root)} has sha256 {sha}, the pin '
                          f'{pin.sha256}; ' + fetch_text(layout, layer, pin))
    pinned_files(layout, layer, pin)
    return path


def file_place(layout: Tree, layer: str, name: str) -> Path | None:
    """Where the pinned file `name` (a path in the mod's data folder) sits
    in the layer's source folder: at that path, as `fetch` places a
    download, or under one folder of an unpacked download (`00 Core/`).
    None when it is in neither place; two copies under such folders are a
    SourceError, since the pin could not say which one it checks."""
    home = layout.source(layer)
    direct = home / name
    if direct.is_file():
        return direct
    found = sorted(p for p in home.glob(f'*/{name}') if p.is_file()) if home.is_dir() else []
    if len(found) > 1:
        raise SourceError(f'{len(found)} copies of {name} in {home.relative_to(layout.root)}/: '
                          + ', '.join(str(p.relative_to(home)) for p in found))
    return found[0] if found else None


def pinned_files(layout: Tree, layer: str, pin: Pin | None = None) -> dict[str, Path]:
    """Each file of the pin's `files`, by its name there, checked against
    its sha256: a missing or other file is a SourceError that says how to
    fetch the pinned one, as for the plugin (plan/261126-1044/D11)."""
    pin = pin or pin_of(layout, layer)
    out: dict[str, Path] = {}
    for name, want in pin.files.items():
        path = file_place(layout, layer, name)
        if path is None:
            raise SourceError(f'{name} of {pin.file} {pin.version} is missing from '
                              f'{layout.source(layer).relative_to(layout.root)}/; '
                              + fetch_text(layout, layer, pin))
        sha = file_sha(path)
        if sha != want:
            raise SourceError(f'{path.relative_to(layout.root)} has sha256 {sha}, the pin '
                              f'{want}; ' + fetch_text(layout, layer, pin))
        out[name] = path
    return out


# A Lua context's English catalog in a mod's data folder.
CATALOG = re.compile(r'l10n/([^/]+)/en\.yaml')


def catalogs(layout: Tree, layer: str) -> dict[str, Path]:
    """The English catalog of each Lua context the layer's pin holds, by
    context, checked against the pin (`pinned_files`)."""
    return {match[1]: path for name, path in pinned_files(layout, layer).items()
            if (match := CATALOG.fullmatch(name))}


def tes3conv(source: Path, target: Path) -> str:
    """Convert a plugin to tes3conv JSON (or back), atomically; return the
    sha256 of the bytes it put at `target`, taken before they replaced it
    (tools/build/products.py)."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        part = Path(scratch) / target.name
        try:
            subprocess.run([os.environ.get('TES3CONV', 'tes3conv'), str(source), str(part)],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        except (OSError, subprocess.CalledProcessError) as error:
            said = ''
            if isinstance(error, subprocess.CalledProcessError) and error.stderr:
                said = ': ' + error.stderr.decode(errors='replace').strip()
            raise SourceError(f'tes3conv {source}: {error}{said}') from error
        made = file_sha(part)
        os.replace(part, target)
    return made


def dump_path(layout: Tree, layer: str, sha: str) -> Path:
    """The tes3conv dump of the source whose sha256 is `sha`."""
    return layout.tmp(layer) / 'source' / f'{sha[:FINGERPRINT]}.json'


# The fields that hold nearly all of a large mod's text and that most
# readers never look at, by record type.
WORLD_FIELDS: dict[str, tuple[str, ...]] = {
    'Cell': ('references',),
    'PathGrid': ('points', 'connections'),
    'Landscape': ('vertex_normals', 'vertex_heights', 'world_map_data', 'vertex_colors',
                  'texture_indices')}


class Unread:
    """The value of a `WORLD_FIELDS` field a reader asked to leave out: any
    use of it raises, so a reader that does need the field fails rather
    than see it empty. Each record has its own, or comparing two records
    would take them for equal."""

    def refuse(self, *_args: object) -> Any:
        raise TypeError('a field of a record read with world=False')

    __bool__ = __len__ = __iter__ = __contains__ = __getitem__ = refuse
    __eq__ = __ne__ = __str__ = __repr__ = refuse  # type: ignore[assignment]
    __hash__ = None  # type: ignore[assignment]


def without_world(rec: Record) -> Record:
    """The record, its `WORLD_FIELDS` replaced by an `Unread` in place."""
    for name in WORLD_FIELDS.get(str(rec.get('type')), ()):
        if name in rec:
            rec[name] = Unread()
    return rec


# A record's end and the next one's start in a list written two spaces
# deep, as tes3conv and the generator write theirs: a JSON string holds no
# raw line break, so the text means nothing else in such a list.
BOUNDARY = re.compile(rb'\n  \},\n  \{')
KIND = re.compile(rb'  \{\n    "type": "(\w+)"')
# The start of a field of a record, in the same form.
FIELD = b'\n    "'
# The text parsed at once: enough records that they share the strings of
# their keys, few enough that the text stays small beside what it parses to.
BATCH_BYTES = 2**23


@contextmanager
def mapped(path: Path) -> Iterator[bytes | mmap.mmap]:
    """The bytes of a file, left in the system's file cache rather than
    copied; every record list is replaced whole, so they cannot change."""
    with mapped_file(path) as (raw, _status):
        yield raw


@contextmanager
def mapped_file(path: Path) -> Iterator[tuple[bytes | mmap.mmap, tuple[int, int, int, int]]]:
    """`mapped`, with the status of the very file mapped, taken from its
    descriptor: (inode, size, modified and changed times). Two mappings
    with one status hold the same bytes, since a list is replaced whole."""
    with path.open('rb') as handle:
        st = os.fstat(handle.fileno())
        status = (st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
        if st.st_size == 0:
            yield b'', status
            return
        with mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as raw:
            yield raw, status


def spaced(raw: bytes | mmap.mmap) -> bool:
    """Whether a list is written two spaces deep (`BOUNDARY`)."""
    return raw[:6] == b'[\n  {\n' and raw[-16:].rstrip().endswith(b'\n  }\n]')


def pieces(raw: bytes | mmap.mmap) -> Iterator[bytes]:
    """The text of each record of a list written two spaces deep (`spaced`)."""
    start = len(b'[\n')
    end = raw.rfind(b'\n  }\n]') + len(b'\n  }')
    while match := BOUNDARY.search(raw, start, end):
        yield raw[start:match.start() + len(b'\n  }')]
        start = match.end() - len(b'  {')
    yield raw[start:end]


def without_text(piece: bytes) -> bytes:
    """A record's text, each of its `WORLD_FIELDS` set to null unparsed."""
    kind = KIND.match(piece)
    for name in WORLD_FIELDS.get(kind[1].decode(), ()) if kind is not None else ():
        head = FIELD + name.encode() + b'": '
        at = piece.find(head)
        if at >= 0:
            end = piece.find(FIELD, at + len(head))
            end, comma = (end, b',') if end >= 0 else (piece.rfind(b'\n  }'), b'')
            piece = piece[:at] + head + b'null' + comma + piece[end:]
    return piece


def batches(raw: bytes | mmap.mmap, path: Path, kinds: Collection[str] | None = None,
            world: bool = True) -> Iterator[list[Record]]:
    """The records of a JSON list, a part of the list at a time, so its
    whole text is never held beside what it parses to: those whose type is
    one of `kinds` when given, the text of any other skipped, and without
    `world` each one's `WORLD_FIELDS` unread. A list not written two spaces
    deep is parsed whole."""
    def parsed(text: bytes) -> list[Record]:
        data = json.loads(text.decode('utf-8'))
        if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
            raise SourceError(f'{path}: not a tes3conv record list')
        return [rec if world else without_world(rec) for rec in data
                if kinds is None or rec.get('type') in kinds]

    if not spaced(raw):
        yield parsed(raw[:])
        return
    held: list[bytes] = []
    size = 0
    for piece in pieces(raw):
        kind = KIND.match(piece)
        if kinds is not None and kind is not None and kind[1].decode() not in kinds:
            continue
        held.append(piece if world else without_text(piece))
        size += len(held[-1])
        if size >= BATCH_BYTES:
            yield parsed(b'[' + b','.join(held) + b']')
            held, size = [], 0
    if held:
        yield parsed(b'[' + b','.join(held) + b']')


def read_batches(path: Path, kinds: Collection[str] | None = None,
                 world: bool = True) -> Iterator[list[Record]]:
    """The records of a tes3conv JSON list in file order (`batches`)."""
    with mapped(path) as raw:
        yield from batches(raw, path, kinds, world)


def read_records(path: Path, kinds: Collection[str] | None = None,
                 world: bool = True) -> list[Record]:
    """`read_batches`, whole."""
    return [rec for batch in read_batches(path, kinds, world) for rec in batch]


def read_kinds(path: Path, kinds: Collection[str]) -> list[Record]:
    """The records of a tes3conv JSON list whose type is one of `kinds`:
    a large mod's cells and lands are nearly all of its list."""
    return read_records(path, kinds)


def dump_of(layout: Tree, layer: str, path: Path, sha: str) -> Path:
    """The dump of the file at `path` (sha256 `sha`), made once."""
    dump = dump_path(layout, layer, sha)
    if not dump.is_file():
        products.made(dump, tes3conv(path, dump))
    return dump


@dataclass(frozen=True)
class PinHead:
    """A pin's top-level keys that name the pinned file (`pin_head`)."""
    file: str
    version: str
    sha256: str
    size: int


def pin_head(layout: Tree, layer: str) -> PinHead:
    """The pin's top-level keys alone: TOML puts them before any table, so
    the `[records]` table, nearly all of a large pin, is neither read nor
    parsed. A head that does not parse falls back to the whole pin
    (`pin_of`), which says what is wrong with it."""
    lines: list[str] = []
    with layout.path(layer, 'mod-source').open(encoding='utf-8') as handle:
        for line in handle:
            if line.lstrip().startswith('['):
                break
            lines.append(line)
    try:
        data = tomllib.loads(''.join(lines))
        head = PinHead(data['file'], data['version'], data['sha256'], data['size'])
        if (all(isinstance(value, str) and value
                for value in (head.file, head.version, head.sha256))
                and type(head.size) is int
                and '/' not in head.file):  # a file name, as `read_pin` requires
            return head
    except (tomllib.TOMLDecodeError, KeyError):
        pass
    pin = pin_of(layout, layer)
    return PinHead(pin.file, pin.version, pin.sha256, pin.size)


def pinned_dump(layout: Tree, layer: str) -> tuple[str, Path]:
    """(the pinned file's name, where its dump goes), from the pin's head
    alone (`pin_head`)."""
    head = pin_head(layout, layer)
    return head.file, dump_path(layout, layer, head.sha256)


def dump_each(layout: Tree, layers: Iterable[str]) -> None:
    """Dump the source of each of `layers` that has no dump of its pinned
    file yet, as tools/checks/mod_source.py does, one at a time. A build
    chain's start is taken after this (TOOL-0789): a dump written during a
    chain that one of its steps did not write fails the chain's seal, and
    the pack reads the dump the records chain's `mod-source` would write.
    So is the source of the layer each leaves records to, which its
    records chain reads (`load`).
    A dump whose source changed while it was made is removed, so the
    chain's `mod-source` makes it again; a source that cannot be dumped is
    left to `mod-source`, which reports why."""
    read = [name for layer in layers for name in (layer, layout.layer(layer).leaves_to) if name]
    for layer in dict.fromkeys(read):
        try:
            name, dump = pinned_dump(layout, layer)
            path = layout.source(layer) / name
            if dump.is_file() or not path.is_file():
                continue
            sha = file_sha(path)
            made = dump_of(layout, layer, path, sha)
            try:
                same = file_sha(path) == sha
            except OSError:
                same = False
            if not same:
                made.unlink(missing_ok=True)
        except (SourceError, OSError, ValueError):
            continue


def dumped(layout: Tree, layer: str, path: Path, sha: str,
           kinds: Collection[str] | None = None) -> Iterator[Record]:
    """The records of the file at `path` (sha256 `sha`), dumped once, only
    those whose type is one of `kinds` when given. In a build chain whose
    step wrote the dump, its bytes must be the ones written
    (tools/build/products.py#bound)."""
    dump = dump_of(layout, layer, path, sha)
    with mapped(dump) as raw:
        products.bound(dump, products.digest_of(raw))
        for batch in batches(raw, dump, kinds):
            yield from batch


def load_records(layout: Tree, layer: str, keys: Collection[str]) -> dict[str, Record]:
    """The pinned source's records of these `record_key`s, by key. The file
    is checked against the pin as `load` checks it, and each record given
    against its own fingerprint, so what this returns is always the pinned
    text; a record no key names is not checked."""
    pin, path = located(layout, layer)
    kinds = {key.partition(':')[0] for key in keys}
    if 'DialogueInfo' in kinds:
        kinds.add('Dialogue')  # an INFO's key names the topic before it
    records = read_kinds(dump_of(layout, layer, path, pin.sha256), kinds)
    found = {key: rec for key, rec in keyed(records) if key in keys}
    for key in keys:
        if key not in found or fingerprint(found[key]) != pin.records.get(key):
            raise SourceError(f'{key} of {pin.file} does not match the pin\'s [records]; '
                              'rewrite the pin with `python3 -m tools.mods.source pin`')
    return found


def load(layout: Tree | None = None, layer: str | None = None, world: bool = True,
         whole: bool = False) -> Source:
    """The pinned source of a mod layer, its bytes checked against the pin;
    a record whose fingerprint the pin does not list is an error too, since
    the pin then no longer describes the file. Without `world` each
    record's `WORLD_FIELDS` are `Unread`, once its fingerprint is taken.
    The records a layer leaves to a later one (`[mod] leaves_to`) are not
    among them (tools/mods/shadow.py), so no reader takes one for the
    layer's to translate or ship; `whole` gives the file as it is, for a
    replay of the real files."""
    layout = layout or tree()
    item = layout.layer(layer)
    if whole or item.leaves_to is None:
        return loaded(layout, item.id, world)
    # Imported here: tools/mods/shadow.py reads this module's keys.
    from tools.mods import shadow
    if HELD is not None and world and (item.id, True) in HELD:
        return HELD[(item.id, True)]
    found = loaded(layout, item.id, world)
    found = replace(found, records=shadow.kept(
        found.records, read_source(layout, item.leaves_to, world=False).records))
    if HELD is not None and world:
        HELD[(item.id, True)] = found
    return found


def loaded(layout: Tree, name: str, world: bool) -> Source:
    """The layer's file whole (`load`), read once in a `held` block."""
    if HELD is None or not world:
        return read_source(layout, name, world)
    if (name, False) not in HELD:
        HELD[(name, False)] = read_source(layout, name)
    return HELD[(name, False)]


def read_source(layout: Tree, name: str, world: bool = True) -> Source:
    """`load` without `held`: the layer's kept records when every key of
    the entry holds (`kept_source`), else read and checked as ever and
    then kept."""
    place = layout.path(name, 'mod-source')
    try:
        raw = place.read_bytes()
    except OSError as error:
        raise SourceError(f'{place}: {error}') from error
    sha = pinned_sha(raw)
    dump = dump_path(layout, name, sha) if sha is not None else None
    if dump is not None and code_stamp() is not None and dump.is_file():
        # The mapping closes before an entry loads, so the dump's pages and
        # the entry are never both held. A miss parses the dump from a new
        # mapping only when it maps the very file the hash read
        # (`mapped_file`); another is hashed again below.
        with mapped_file(dump) as (text, seen):
            digest = products.digest_of(text)
        products.bound(dump, digest)
        found = kept_source(layout, name, raw, digest, world)
        if found is not None:
            return found
        pin = parse_pin(place, raw)
        path = placed(layout, name, pin)
        records: list[Record] | None = None
        if pin.sha256 == sha:
            with mapped_file(dump) as (text, again):
                if again == seen:
                    records = checked(pin, dump, text, world)
        if records is not None:
            keep_source(layout, name, raw, digest, pin, records, world)
            return Source(pin, path, records)
    pin = parse_pin(place, raw)
    path = placed(layout, name, pin)
    dump = dump_of(layout, name, path, pin.sha256)
    with mapped(dump) as text:
        digest = products.digest_of(text)
        products.bound(dump, digest)
        whole = checked(pin, dump, text, world)
    keep_source(layout, name, raw, digest, pin, whole, world)
    return Source(pin, path, whole)


def checked(pin: Pin, dump: Path, text: bytes | mmap.mmap, world: bool) -> list[Record]:
    """The records of the dump whose bytes are `text`, each checked
    against `pin`; without `world`, each `WORLD_FIELDS` unread once its
    fingerprint is taken."""
    records: list[Record] = []

    def kept() -> Iterator[Record]:
        for batch in batches(text, dump):
            for rec in batch:
                yield rec
                records.append(rec if world else without_world(rec))

    if fingerprints(kept()) != pin.records:
        raise SourceError(f'the records of {pin.file} do not match the pin\'s [records]; '
                          'rewrite the pin with `python3 -m tools.mods.source pin`')
    return records


# --- the checked records, kept -----------------------------------------------
#
# Every check of a large mod's layer loads its source, and the check takes
# far longer than the reading: parsing the dump and fingerprinting each
# record against the pin. So once a load has checked the records, it keeps
# them, and the pin, as marshal files in the layer's cache folder
# (tools/mods/source_cache.py), one whole and one without the
# `WORLD_FIELDS` (lean), named by their keys (`kept_keys`): the sha256 of
# the pin's bytes, of the dump's bytes and of the code. A later load reads
# the pin and hashes the dump and the source file as before, all traced as
# before, and takes an entry only when all three keys match; any change to
# one is another name, never a stale hit. No trace records a path in the
# folder (tools/mods/source_cache.py#is_cache): an entry is a function of
# inputs the process reads and records itself.

# The form of an entry; a new form is a new name.
KEPT_FORMAT = 1
# The code stamp of this process, once taken: a 1-tuple, None inside when
# the code cannot be shown (`code_stamp`).
_STAMP: list[str | None] = []


def code_stamp() -> str | None:
    """The sha256 of this entry form, the Python install and the source of
    this module and of the cache folder's writer as the process imported
    them; None when that cannot be shown
    (tools/tree/align_cache.py#module_digest), and then nothing is kept."""
    if not _STAMP:
        from tools.tree import align_cache
        try:
            parts = [KEPT_FORMAT, sys.version, os.path.realpath(sys.prefix), marshal.version,
                     align_cache.module_digest(os.path.abspath(__file__)),
                     align_cache.module_digest(os.path.abspath(source_cache.__file__))]
        except align_cache.Off:
            _STAMP.append(None)
        else:
            _STAMP.append(hashlib.sha256(json.dumps(parts).encode()).hexdigest())
    return _STAMP[0]


def kept_keys(raw: bytes, digest: str, world: bool) -> list[str] | None:
    """The keys of the entry of the pin whose bytes are `raw` and the dump
    whose sha256 is `digest`, whole or lean; None without a code stamp."""
    stamp = code_stamp()
    if stamp is None:
        return None
    return [stamp, hashlib.sha256(raw).hexdigest(), digest, 'whole' if world else 'lean']


def kept_path(layout: Tree, name: str, keys: list[str]) -> Path:
    named = hashlib.sha256(json.dumps(keys).encode()).hexdigest()[:32]
    return layout.tmp(name) / source_cache.FOLDER / f'{named}.marshal'


def pinned_sha(raw: bytes) -> str | None:
    """The source's sha256 the pin's head names, from the text before its
    `[records]`, so the dump is found without parsing every record; None
    when the pin is not in `write_pin`'s form. Only a name: the entry the
    dump leads to holds the pin these bytes parse to."""
    try:
        text = raw.decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')  # as `parse_pin`
        head, mark, _rest = text.partition('\n[records]\n')
        sha = tomllib.loads(head).get('sha256') if mark else None
    except (UnicodeDecodeError, tomllib.TOMLDecodeError):
        return None
    return sha if isinstance(sha, str) and re.fullmatch('[0-9a-f]{64}', sha) else None


def kept_source(layout: Tree, name: str, raw: bytes, digest: str,
                world: bool) -> Source | None:
    """The source from its kept entry, the pin's bytes being `raw` and the
    dump's sha256 `digest`, or None when there is none whose keys all
    match. The source file is checked against the kept pin as `located`
    checks it."""
    keys = kept_keys(raw, digest, world)
    if keys is None:
        return None
    try:
        # Mapped, and the body read through a view: no copy of the entry.
        with mapped(kept_path(layout, name, keys)) as blob, memoryview(blob) as whole:
            cut = blob.find(b'\n')
            with whole[cut + 1:] as body:
                if cut != 64 or bytes(whole[:cut]).decode('ascii') \
                        != hashlib.sha256(body).hexdigest():
                    return None  # damaged after it was written
                entry = marshal.loads(body)
    except (OSError, EOFError, ValueError, TypeError):
        return None
    if not isinstance(entry, tuple) or len(entry) != 3 or entry[0] != keys:
        return None
    _keys, held, records = entry
    try:
        pin = Pin(*held)
    except TypeError:
        return None
    if not isinstance(records, list):
        return None
    path = placed(layout, name, pin)
    if not world:
        for rec in records:
            without_world(rec)
    return Source(pin, path, records)


def lean(rec: Record) -> Record:
    """The record, its `WORLD_FIELDS` null (whole or already `Unread`), for
    a lean entry: a new dict when it has one, so the record itself is never
    changed."""
    names = [n for n in WORLD_FIELDS.get(str(rec.get('type')), ()) if n in rec]
    return {**rec, **dict.fromkeys(names)} if names else rec


def keep_source(layout: Tree, name: str, raw: bytes, digest: str, pin: Pin,
                records: list[Record], world: bool) -> None:
    """Keep the checked records of the pin whose bytes are `raw` and the
    dump whose sha256 is `digest`: whole and lean from a whole read, lean
    alone from a lean one, whose records were stripped as they were checked
    so it never holds the whole dump; and drop the oldest entries
    (tools/mods/source_cache.py#prune). A failure keeps nothing more, since
    the cache only saves time; `records` are not changed."""
    held = (pin.file, pin.page, pin.version, pin.sha256, pin.size, pin.readme,
            pin.records, pin.files)
    for whole in (True, False) if world else (False,):
        keys = kept_keys(raw, digest, whole)
        if keys is None:
            return
        rows = records if whole else [lean(rec) for rec in records]
        source_cache.write(kept_path(layout, name, keys), marshal.dumps((keys, held, rows)))
    source_cache.prune(layout.tmp(name) / source_cache.FOLDER)


# The sources a `held` block has loaded, by layer and whether they lack
# the records the layer leaves to a later one (`load`).
HELD: dict[tuple[str, bool], Source] | None = None
# The built lists the innermost open `held` block has read, which share
# its sources' records, so they live and die with it
# (tools/mods/generate.py#record_list).
HELD_LISTS: dict[Any, Any] | None = None


@contextmanager
def held() -> Iterator[None]:
    """Inside the block each whole source is loaded once, and a build's
    world records (`WORLD_FIELDS`) that equal the source's are the source's
    own objects (`share`): a check that reads both, and several layers'
    chains, holds a large mod's world once rather than once per read. No
    reader may change a record it is handed (tools/mods/generate.py#json_copy)."""
    global HELD, HELD_LISTS
    before, HELD = HELD, {}
    lists, HELD_LISTS = HELD_LISTS, {}
    try:
        yield
    finally:
        HELD, HELD_LISTS = before, lists


def share(layout: Tree, layer: str, records: Iterable[list[Record]]) -> list[Record]:
    """The records, in a `held` block each world record the layer's source
    holds alike replaced by the source's; `records` come a batch at a time,
    so the copies are never all live."""
    if HELD is None:
        return [rec for batch in records for rec in batch]
    theirs = {record_key(rec, ''): rec for rec in load(layout, layer).records
              if rec.get('type') in WORLD_FIELDS}

    def own(rec: Record) -> Record:
        there = theirs.get(record_key(rec, '')) if rec.get('type') in WORLD_FIELDS else None
        return there if there is not None and there == rec else rec

    return [own(rec) for batch in records for rec in batch]


# --- comparing two versions -------------------------------------------------

@dataclass(frozen=True)
class Changes:
    """How a file's records differ from the pin's, by record key."""
    added: list[str]
    removed: list[str]
    changed: list[str]

    def __bool__(self) -> bool:
        return bool(self.added or self.removed or self.changed)

    def lines(self) -> list[str]:
        return ([f'added {key}' for key in self.added] + [f'removed {key}' for key in self.removed]
                + [f'changed {key}' for key in self.changed])


def changes(pinned: dict[str, str], found: dict[str, str]) -> Changes:
    return Changes(added=[k for k in found if k not in pinned],
                   removed=[k for k in pinned if k not in found],
                   changed=[k for k in pinned if k in found and pinned[k] != found[k]])


def candidate(layout: Tree, layer: str, path: Path) -> tuple[str, dict[str, str], Record | None]:
    """The sha256 of a file, its records' fingerprints and its header
    record (None when it has none), dumped beside the source's dumps under
    its own sha256. The header is kept from the one pass that
    fingerprints, so it costs no second read."""
    sha = file_sha(path)
    head: list[Record] = []

    def noting(records: Iterable[Record]) -> Iterator[Record]:
        for rec in records:
            if not head and rec.get('type') in ('Header', 'TES3'):
                head.append(rec)
            yield rec
    found = fingerprints(noting(dumped(layout, layer, path, sha)))
    return sha, found, head[0] if head else None


# --- commands ----------------------------------------------------------------

def unpack(archive: Path, into: Path) -> None:
    """Unpack a download: a zip with the standard library, anything else
    (a 7z, a rar) with bsdtar."""
    if archive.suffix.lower() == '.zip':
        with zipfile.ZipFile(archive) as zipped:
            zipped.extractall(into)
        return
    if shutil.which('bsdtar') is None:
        raise SourceError(f'{archive.name}: bsdtar is needed to unpack it; unpack it by hand '
                          'and fetch the folder')
    try:
        subprocess.run(['bsdtar', '-xf', str(archive), '-C', str(into)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as error:
        raise SourceError(f'bsdtar {archive.name}: {error.stderr.decode(errors="replace")}') \
            from error


def find(root: Path, name: str) -> Path | None:
    """The one file under `root` called `name`, ignoring case; two is an error."""
    found = [p for p in root.rglob('*') if p.is_file() and p.name.lower() == name.lower()]
    if len(found) > 1:
        raise SourceError(f'{len(found)} files called {name} in the download')
    return found[0] if found else None


def fetch_download(layout: Tree, layer: str, download: Path, readme: Path | None) -> int:
    """Fetch the plugin from a whole download (an archive or an unpacked
    folder) and every file beside it, its data folder, so a test install
    (`tools/build/playtest.py`) has the mod's meshes and textures. The pin
    names the plugin and the readme, wherever the download keeps them; the
    plugin and the pin's other files are checked before anything is placed."""
    pin = pin_of(layout, layer)
    scratch_parent = layout.tmp(layer)
    scratch_parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch_parent) as scratch:
        root = download
        if not download.is_dir():
            root = Path(scratch)
            unpack(download, root)
        plugin = find(root, pin.file)
        if plugin is None:
            print(f'fetch: {download.name} holds no {pin.file}', file=sys.stderr)
            return 1
        if readme is None and pin.readme:
            readme = find(root, pin.readme)
        data = plugin.parent
        if file_sha(plugin) != pin.sha256:
            return fetch(layout, layer, plugin, readme)  # names what changed, places nothing
        # The pin's other files are checked in the download before any is
        # placed, so a wrong one never replaces the pinned one.
        for name, want in pin.files.items():
            found = data / name
            if not found.is_file() or file_sha(found) != want:
                print(f'fetch: {name} of the download is '
                      + ('missing' if not found.is_file() else 'not the pinned one')
                      + '; nothing placed; a new version needs a new pin '
                      '(`python3 -m tools.mods.source pin`)', file=sys.stderr)
                return 1
        home = layout.source(layer)
        files = [p for p in data.rglob('*') if p.is_file() and p != plugin]
        for path in files:
            target = home / path.relative_to(data)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
        status = fetch(layout, layer, plugin, readme)
        if status:
            return status
    print(f'fetch: {len(files)} more files of the download placed in '
          f'{home.relative_to(layout.root)}/')
    return 0


def fetch(layout: Tree, layer: str, path: Path, readme: Path | None) -> int:
    if path.is_dir() or path.suffix.lower() in DOWNLOADS:
        return fetch_download(layout, layer, path, readme)
    pin = pin_of(layout, layer)
    sha = file_sha(path)
    if sha != pin.sha256:
        print(f'fetch: {path} has sha256 {sha}, the pin {pin.sha256} '
              f'({pin.file} version {pin.version})', file=sys.stderr)
        try:
            _sha, found, _head = candidate(layout, layer, path)
            for line in changes(pin.records, found).lines():
                print(f'fetch: {line}', file=sys.stderr)
        except SourceError as error:
            print(f'fetch: {error}', file=sys.stderr)
        print('fetch: nothing placed; a new version needs a new pin '
              '(`python3 -m tools.mods.source pin`)', file=sys.stderr)
        return 1
    home = layout.source(layer)
    home.mkdir(parents=True, exist_ok=True)
    target = home / pin.file
    if path.resolve() != target.resolve():
        shutil.copyfile(path, target)
    if readme is not None:
        if not pin.readme:
            print('fetch: the pin names no readme', file=sys.stderr)
            return 1
        if readme.resolve() != (home / pin.readme).resolve():
            shutil.copyfile(readme, home / pin.readme)
    records = load(layout, layer).records
    print(f'fetch: {target.relative_to(layout.root)} matches the pin ({len(records)} records)')
    return 0


def repin(layout: Tree, layer: str, path: Path, page: str | None, version: str | None,
          readme: str | None, dry_run: bool = False, files: Iterable[str] = ()) -> int:
    """Pin `path`. A layer with a pin is first compared against the
    outgoing English, its pinned file in place (tools/mods/repin.py): the
    strings it changes, adds and removes, with the Spanish the outgoing
    build gives them, are printed and, unless `dry_run`, written to the
    re-pin report before the pin is replaced. A dry run writes no pin or
    report. The outgoing pin's `files` and `files` are pinned from the
    data folder `path` sits in."""
    from tools.mods import repin as mod_repin
    place = layout.place(layer, 'mod-source')
    old = read_pin(place) if place.is_file() else None
    beside: dict[str, str] = {}
    for name in sorted({*(old.files if old else {}), *files}):
        if not is_data_path(name):
            print(f'pin: {name} is no relative path in the data folder', file=sys.stderr)
            return 1
        if not (path.parent / name).is_file():
            print(f'pin: {path.parent / name} is missing; the pin holds {name}',
                  file=sys.stderr)
            return 1
        beside[name] = file_sha(path.parent / name)
    sha = file_sha(path)
    records = list(dumped(layout, layer, path, sha))
    found = fingerprints(records)
    new = Pin(file=path.name, page=page or (old.page if old else ''),
              version=version or (old.version if old else ''), sha256=sha,
              size=path.stat().st_size,
              readme=readme if readme is not None else (old.readme if old else ''),
              records=found, files=beside)
    if not new.page or not new.version:
        print('pin: give --page and --version for a new pin', file=sys.stderr)
        return 1
    entries: list[Any] = []
    if old is not None:
        if old.sha256 == sha:
            print(f'pin: {path.name} is the pinned file; nothing to compare')
        else:
            entries = outgoing_changes(layout, layer, records)
    if not dry_run:
        if old is not None and old.sha256 != sha:
            # Even an empty report links the chain `repin.evidence` walks.
            report = mod_repin.report_path(layout, layer, old, new)
            mod_repin.write_report(report, layer, old, new, entries)
            print(f'pin: wrote {report.relative_to(layout.root)}')
        write_pin(place, new)
    if old is not None:
        for line in changes(old.files, beside).lines():
            print(f'pin: file {line}')
        for line in changes(old.records, found).lines() + mod_repin.lines(entries):
            print(f'pin: {line}')
        print(f'pin: strings from {old.version} to {new.version}: {mod_repin.counts(entries)}')
    verb = 'would pin' if dry_run else 'pins'
    print(f'pin: {place.relative_to(layout.root)} {verb} {new.file} ({len(found)} records)')
    return 0


def outgoing_changes(layout: Tree, layer: str, records: list[Record]) -> list[Any]:
    """The re-pin's strings against the outgoing pin's file in place
    (`load`, so a missing or other file is the SourceError that says how to
    fetch it) and the Spanish a fresh generator run gives it."""
    from tools.mods import generate, repin as mod_repin, strings as mod_strings
    outgoing = load(layout, layer)
    try:
        resolved = mod_strings.resolve(layout, layer)
    except generate.GenerateError as error:
        raise SourceError(f'the outgoing build fails, so its Spanish cannot be shown: {error}') \
            from error
    return mod_repin.compare(outgoing.records, records, mod_repin.outgoing_spanish(resolved))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = parser.add_subparsers(dest='command', required=True)
    get = sub.add_parser('fetch', help='check a downloaded file against the pin and place it')
    get.add_argument('--layer', required=True)
    get.add_argument('file', type=Path)
    get.add_argument('readme', type=Path, nargs='?')
    put = sub.add_parser('pin', help="rewrite the layer's pin from a file")
    put.add_argument('--layer', required=True)
    put.add_argument('file', type=Path)
    put.add_argument('--page')
    put.add_argument('--version')
    put.add_argument('--readme')
    put.add_argument('--dry-run', action='store_true',
                     help='compare against the outgoing English; write nothing')
    put.add_argument('--with', dest='files', action='append', default=[], metavar='PATH',
                     help='also pin this file of the data folder the plugin sits in, such as '
                          'l10n/<Context>/en.yaml; repeatable')
    args = parser.parse_args(argv)
    layout = tree()
    try:
        layer = layout.layer(args.layer).id
        if args.command == 'fetch':
            return fetch(layout, layer, args.file, args.readme)
        return repin(layout, layer, args.file, args.page, args.version, args.readme,
                     args.dry_run, args.files)
    except (SourceError, ValueError, OSError) as error:
        print(f'{args.command}: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
