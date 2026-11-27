"""A mod layer's Spanish for an object name, once per English name and kind.

Plan/261126-1044/D6. Tamriel_Data gives thousands of containers a few
hundred names; an entry per record would let one name drift between
records (plan/261126-1044/RI6). So the `name` of an object record (a type
of tools/tree/align.py#FIELDS with a `name` field) that neither the
layer's own entry nor its parent partner gives
(tools/mods/generate.py#Texts) takes, in this order:

  1. the layer's row of its `names` part (tools/layout.py);
  2. the row of the nearest mod ancestor that has one;
  3. the one Spanish every record of the translation layer (core) with
     that kind and English name shows (`Maps.core_names`).

A name with none of these is refused for the reason its partner gave, and
one core renders two ways (`RENDERINGS`) until a row names it. The kind is
the record type, and of an Npc its sex too (`Npc:female`, `Npc:male`):
Spanish genders an NPC's name by sex ("Vampiro", "Vampiresa").

The partner by id comes before every row: a record the parent already
has keeps the parent's name, as it did before rows existed. A string
reaches the shared sources only where it was refused before, so a layer
whose every string resolved builds the same plugin (plan/261126-1044/I7).

A row of the `names` part is:

    type     a kind, as `kind_of` spells it;
    english  the mod's English name, exactly;
    spanish  the name the player sees;
    note     why, when that is not plain; required where the row departs
             from what an ancestor's row or core gives.

`batch apply` writes the rows (`update`), one per grouped item of
tools/mods/batch.py. The English keeps any space at its ends, as the
record spells it; the other columns are stripped. `table_problems`
holds the layer's rows to the source, a fault even in a draft: a kind
that names no object, a key twice, a row no record takes, one that repeats what the next source gives, and one that departs from it
with no note. `entry_problems` holds the layer's own entries on names to
the rule: an entry with no `_note` must say what its record would take
without it (its partner's Spanish while their English is the same, else
the shared source), and two such entries with neither must agree.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Any

from tools.layout import Tree
from tools.mods.renames import MapError
from tools.tree import align

Record = dict[str, Any]
# (kind, English name), the English exactly as the record spells it.
Key = tuple[str, str]

COLUMNS: tuple[str, ...] = ('type', 'english', 'spanish', 'note')
FIELD = 'name'
# How a name that takes a shared Spanish resolved (tools/mods/generate.py#Resolved).
ROW = 'name row'
ANCESTOR_ROW = "an ancestor's name row"
CORE_NAME = 'core, same name'
# The refusal of a name core renders more than one way, which only a row settles.
RENDERINGS = 'name row needed: core gives the name more than one Spanish'
CORE = 'core'


class NamesError(ValueError):
    """A `names` file that cannot be read; no record is to blame for it."""


def kind_of(rec: Record) -> str | None:
    """The kind a record's name is shared within: its type, and an Npc's
    sex; None for a record with no `name` field (align.FIELDS)."""
    kind = str(rec.get('type'))
    if FIELD not in align.FIELDS.get(kind, ('', []))[1]:
        return None
    if kind == 'Npc':
        return 'Npc:female' if 'FEMALE' in str(rec.get('npc_flags') or '') else 'Npc:male'
    return kind


KINDS: frozenset[str] = frozenset(
    {kind for kind, (_id, fields) in align.FIELDS.items() if FIELD in fields} - {'Npc'}
    | {'Npc:female', 'Npc:male'})


@dataclass(frozen=True)
class Row:
    kind: str
    english: str
    spanish: str
    note: str
    where: str       # file:line

    @property
    def key(self) -> Key:
        return (self.kind, self.english)


@dataclass(frozen=True)
class Found:
    """The shared Spanish of a name: `status` says which source gave it,
    `where` names that source (a row's file:line, or `core`)."""
    spanish: str
    status: str
    where: str


@dataclass
class Table:
    """One layer's rows by key; a key given twice keeps its first row and
    is listed in `faults`, as is a row of no kind."""
    path: Path
    rows: list[Row] = field(default_factory=list)
    by_key: dict[Key, Row] = field(default_factory=dict)
    faults: list[str] = field(default_factory=list)


def read(layout: Tree, layer: str) -> Table:
    """The layer's rows; a missing file has none. The header line names the
    columns; every field but the note is required."""
    path = layout.place(layer, 'names')
    table = Table(path)
    if not path.is_file():
        return table
    header = '# ' + '\t'.join(COLUMNS)
    try:
        lines = path.read_text(encoding='utf-8').splitlines()
    except (OSError, UnicodeDecodeError) as error:
        raise NamesError(f'{path.name}: {error}') from error
    if not lines or lines[0].rstrip() != header:
        raise NamesError(f'{path.name}: the first line must be {header!r}')
    for number, line in enumerate(lines[1:], 2):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        parts = line.split('\t')
        where = f'{path.name}:{number}'
        if len(parts) != len(COLUMNS):
            raise NamesError(f'{where}: need ' + '<TAB>'.join(COLUMNS))
        kind, spanish, note = (part.strip() for part in (parts[0], parts[2], parts[3]))
        english = parts[1]
        if not kind or not english.strip() or not spanish:
            raise NamesError(f'{where}: type, english and spanish are required')
        row = Row(kind, english, spanish, note, where)
        table.rows.append(row)
        if kind not in KINDS:
            table.faults.append(f'{where}: {kind!r} is no kind of named object '
                                f'({", ".join(sorted(KINDS))})')
            continue
        first = table.by_key.setdefault(row.key, row)
        if first is not row:
            table.faults.append(f'{where}: {kind} {english!r}: a second row '
                                f'(the first is {first.where})')
    return table


def update(layout: Tree, layer: str, edits: dict[Key, tuple[str, str] | None]) -> None:
    """Set each key's row to (spanish, note), or delete it for None: a row
    of the key changes in place, a new one goes at the end, and every other
    line stays as it is. A missing file starts with the header."""
    path = layout.place(layer, 'names')
    header = '# ' + '\t'.join(COLUMNS)
    lines = (path.read_text(encoding='utf-8').splitlines() if path.is_file() else []) or [header]
    left = dict(edits)
    out = lines[:1]
    for line in lines[1:]:
        parts = line.split('\t')
        key = (parts[0].strip(), parts[1]) if len(parts) == len(COLUMNS) else None
        if key is None or key not in left or line.lstrip().startswith('#'):
            out.append(line)
            continue
        edit = left.pop(key)
        if edit is not None:
            out.append('\t'.join((*key, *edit)))
    out += ['\t'.join((*key, *edit)) for key, edit in left.items() if edit is not None]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(out) + '\n', encoding='utf-8')


@dataclass(frozen=True)
class Entry:
    """One own entry of the layer on a name (tools/mods/store.py), as it
    resolved: `noted` when the record carries a `_note`, `partner` the
    Spanish its parent partner of the same English gives, if any."""
    key: Key
    spanish: str
    noted: bool
    where: str
    partner: str | None = None


class Names:
    """The shared Spanish of the names one mod layer's build meets: the
    layer's rows, its mod ancestors' and core's (`core`, which loads only
    when a name reaches it). It records what the build used and the
    layer's own entries on names, for the two problem lists."""

    def __init__(self, layout: Tree, layer: str,
                 core: Callable[[], dict[Key, frozenset[str]]]) -> None:
        item = layout.layer(layer)
        self.own = read(layout, item.id)
        # Nearest first: the parent's rows before its parent's.
        self.ancestors: list[Table] = [
            read(layout, other.id) for other in reversed(layout.ancestry(item.parent))
            if other.mod is not None] if item.parent else []
        self._core = core
        self.used: set[Key] = set()
        self.entries: list[Entry] = []

    @cached_property
    def core(self) -> dict[Key, frozenset[str]]:
        return self._core()

    def below(self, key: Key) -> Found | None:
        """The Spanish the sources after the layer's own row give: an
        ancestor's row, else core's one rendering. Core's two raise
        MapError (RENDERINGS)."""
        for table in self.ancestors:
            row = table.by_key.get(key)
            if row is not None:
                return Found(row.spanish, ANCESTOR_ROW, row.where)
        found = self.core.get(key)
        if not found:
            return None
        if len(found) > 1:
            kind, english = key
            raise MapError(f'core gives the {kind} name {english!r} {len(found)} Spanish names '
                           f'({", ".join(sorted(found))}): a row of '
                           f'{self.own.path.name} names it', RENDERINGS)
        return Found(next(iter(found)), CORE_NAME, CORE)

    def lookup(self, key: Key, use: bool = True) -> Found | None:
        """The shared Spanish of a name, by plan/261126-1044/D6's order;
        None when no source has it. Core's two renderings with no row raise
        MapError. With `use`, a row that answers counts as needed
        (`table_problems`)."""
        row = self.own.by_key.get(key)
        if row is not None:
            if use:
                self.used.add(key)
            return Found(row.spanish, ROW, row.where)
        return self.below(key)

    def entry(self, key: Key, spanish: str, noted: bool, where: str,
              partner: str | None = None) -> None:
        """Note one own entry the build used on a name."""
        self.entries.append(Entry(key, spanish, noted, where, partner))

    def table_problems(self) -> list[str]:
        """The faults of the layer's own rows (module doc)."""
        out = list(self.own.faults)
        for row in self.own.rows:
            if row.kind not in KINDS or self.own.by_key.get(row.key) is not row:
                continue
            shown = f'{row.where}: {row.kind} {row.english!r}'
            try:
                found = self.below(row.key)
            except MapError:
                found = None  # core's two renderings: the row settles them
            if found is not None and found.spanish == row.spanish:
                out.append(f'{shown}: {found.where} gives {found.spanish!r} already; '
                           'delete the row')
            elif found is not None and not row.note:
                out.append(f'{shown}: {row.spanish!r} departs from {found.where}\'s '
                           f'{found.spanish!r}; a note says why')
            if row.key not in self.used:
                out.append(f'{shown}: no record takes it: no {row.kind} of the source has the '
                           'name without its own entry or its parent partner\'s Spanish')
        return out

    def entry_problems(self) -> list[str]:
        """The layer's own entries on names that break plan/261126-1044/D6
        (module doc). An entry is held to what its record would take
        without it: its partner's Spanish, else the shared source."""
        out: list[str] = []
        loose: dict[Key, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
        for entry in self.entries:
            if entry.noted:
                continue
            if entry.partner is not None:
                found: Found | None = Found(entry.partner, CORE, 'its parent partner')
            else:
                try:
                    found = self.lookup(entry.key, use=False)
                except MapError:
                    found = None
            if found is None:
                loose[entry.key][entry.spanish].append(entry.where)
                continue
            if found.spanish != entry.spanish:
                kind, english = entry.key
                out.append(f'{entry.where}: the {kind} name {english!r} is {entry.spanish!r}, '
                           f'and {found.where} gives {found.spanish!r}: say why in a `_note`, or '
                           'delete the entry')
        for (kind, english), spanish in sorted(loose.items()):
            if len(spanish) > 1:
                shown = '; '.join(f'{name!r} ({", ".join(wheres)})'
                                  for name, wheres in sorted(spanish.items()))
                out.append(f'the own entries on the {kind} name {english!r} disagree: {shown}; '
                           f'make them one, in a row of {self.own.path.name}, or say why in '
                           'each `_note`')
        return out
