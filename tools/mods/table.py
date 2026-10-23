"""A mod layer's text table: the Spanish of the visible strings of its source.

At most one row per player-visible string of the pinned English mod (plan
D4): an INFO text, an object's text field, the header description, or one
distinct visible literal of a script or a result script. A string with no
row takes its parent partner's Spanish while their English is equal, as a
`core` row does, so a row is needed only for our own Spanish (plan P0 of
docs/plans/20261023-pfp-replacement-layer.md); the table may be absent
(`layer_rows`). A row names the
source record by its pin key (tools/mods/source.py#record_key), the field
(`text:literal` and `script_text:literal` for literals), a fingerprint of
the English, and either `core`, which takes the text of the parent's
partner record, or our own Spanish with a note saying why it is ours.
A `core` row holds only while the source's English equals the English of
the parent's partner; tools/mods/generate.py#Texts resolves both kinds.

The file format is the keep files' (tools/tree/keeps.py): `#` comments, a
required `# record<TAB>field<TAB>english<TAB>spanish<TAB>note` header, and
tabs, line breaks and backslashes in the Spanish escaped as align writes
them (`\\t`, `\\r`, `\\n`, `\\\\`).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any

from tools.layout import Tree
from tools.mods.source import fingerprint, keyed
from tools.tree import align
from tools.tree.literals import script_literals

Record = dict[str, Any]

COLUMNS: tuple[str, ...] = ('record', 'field', 'english', 'spanish', 'note')
CORE = 'core'
# The field of a script's and a result script's visible literals.
LITERALS: dict[str, str] = {'Script': 'text', 'DialogueInfo': 'script_text'}
LITERAL = ':literal'


class TableError(ValueError):
    """The table cannot be read."""


@dataclass(frozen=True)
class Row:
    record: str
    field: str
    english: str     # the fingerprint of the English
    spanish: str     # CORE, or our own Spanish, unescaped
    note: str
    line: int

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.record, self.field, self.english)


@dataclass(frozen=True)
class String:
    """One visible string of a source record."""
    record: str      # the pin key of the record
    field: str
    english: str     # the text

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.record, self.field, fingerprint(self.english))


ESCAPE = re.compile(r'\\(.)')
UNESCAPED: dict[str, str] = {'t': '\t', 'r': '\r', 'n': '\n', '\\': '\\'}


def unescape(text: str) -> str:
    def one(found: re.Match[str]) -> str:
        if found.group(1) not in UNESCAPED:
            raise TableError(f'unknown escape \\{found.group(1)} in {text!r}')
        return UNESCAPED[found.group(1)]
    return ESCAPE.sub(one, text)


def read(path: Path) -> list[Row]:
    """The table's rows; a missing file, a bad row or a repeated key is an error."""
    try:
        lines = path.read_text(encoding='utf-8').splitlines()
    except OSError as error:
        raise TableError(f'{path}: {error}') from error
    rows: list[Row] = []
    seen: dict[tuple[str, str, str], int] = {}
    header = False
    for number, raw in enumerate(lines, 1):
        if not raw.strip():
            continue
        if raw.lstrip().startswith('#'):
            if tuple(p.strip() for p in raw.lstrip().lstrip('#').split('\t')) == COLUMNS:
                header = True
            continue
        parts = raw.split('\t')
        if len(parts) != len(COLUMNS):
            raise TableError(f'{path.name}:{number}: need ' + '<TAB>'.join(COLUMNS))
        record, field, english, spanish, note = (p.strip() for p in parts)
        if not record or not field or not english or not spanish:
            raise TableError(f'{path.name}:{number}: record, field, english and spanish '
                             'are required')
        if spanish != CORE and not note:
            raise TableError(f'{path.name}:{number}: our own Spanish needs a note')
        row = Row(record, field, english, spanish if spanish == CORE else unescape(spanish),
                  note, number)
        if row.key in seen:
            raise TableError(f'{path.name}:{number}: the same string as line {seen[row.key]}')
        seen[row.key] = number
        rows.append(row)
    if not header:
        raise TableError(f'{path.name}: no `# ' + '<TAB>'.join(COLUMNS) + '` header line')
    return rows


def layer_rows(layout: Tree, layer: str) -> list[Row]:
    """A mod layer's rows; a layer with no table has none, so every string
    takes its parent's Spanish or is refused (tools/mods/generate.py#Texts)."""
    place = layout.place(layer, 'mod-text')
    return read(place) if place.is_file() else []


def record_strings(rec: Record, key: str) -> list[String]:
    """The visible strings of one record, each distinct literal once; an
    empty string shows nothing and needs no row."""
    kind = str(rec.get('type'))
    if 'DELETED' in str(rec.get('flags', '')):
        return []
    out: list[String] = []
    if kind in ('Header', 'TES3') and rec.get('description'):
        out.append(String(key, 'description', str(rec['description'])))
    for field, text in align.texts(rec):
        if text:
            out.append(String(key, field, text))
    if kind in LITERALS:
        field = LITERALS[kind]
        seen: set[str] = set()
        for literal in script_literals(str(rec.get(field) or '')):
            if literal and literal not in seen:
                seen.add(literal)
                out.append(String(key, field + LITERAL, literal))
    return out


def strings(records: list[Record]) -> list[String]:
    """Every visible string of a source, in record order."""
    return [s for key, rec in keyed(records) for s in record_strings(rec, key)]
