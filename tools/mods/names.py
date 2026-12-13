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

A row whose note starts with `UNSEEN` (`unseen:`, lower case) keeps a
developer's name in English (a template, a placeholder, a deprecated
record): no player sees it, so its Spanish is its English, the rest of the
note says how that was shown, and no default batch sends it to a writer.
`unseen_problems` holds such a row, the layer's or an ancestor's, to the
layer's source: no record that shows the name in English may stand in a
cell outside the test cells (`TEST_CELLS`), alone (unless the game never
draws its mesh, `HIDDEN_MESHES`) or in what such a placed
record holds (an inventory, a leveled list, an NPC's class or faction, at
any depth), nor may a line's result script of the source name one in its
code (`code_lines`; a comment names nothing), nor
may a class the player can pick keep one. A region's sleep list and a soul
gem's soul are not followed. The
cells walked are the source's and its ancestry's English, so a child that
puts a kept record into a container an ancestor places is caught.

A record whose name resolves through such a row keeps the rest of its
text in English too (`UNSEEN_TEXT`, tools/mods/generate.py#Texts): a book's
template text, a faction's rank names. The record is what the row keeps,
so this goes by the record whose name is kept, never by the text.

A script record is not followed: TD's news scripts name unused slots in
branches no value they are given reaches, and telling a live branch from a
dead one needs the values the scripts set. So a source script whose code
names a kept record or holder (`naming`, `script_ids`) is a row of the
layer's `unseen-keep` file (`KEEP_COLUMNS`): the script, the `fingerprint`
of its whole code (`code_lines`: comments and blanks dropped), and why no
value reaches those uses. The whole code, so a changed branch condition
counts too; one row per script, as TD's news scripts name kept records in
hundreds of lines. A script no row pins stops the build, as one whose code
changed does, and so does a row of a script that names no kept record any
more. Another script that starts to reach a pinned branch changes no
pinned code, and in TD the values come from Mainland's scripts and lines,
so a person re-reads them at each pin of the set (docs/DEVELOPMENT.md#commands).

`batch apply` writes the rows (`update`), one per grouped item of
tools/mods/batch.py. The English keeps any space at its ends, as the
record spells it; the other columns are stripped. `table_problems`
holds the layer's rows to the source, a fault even in a draft: a kind
that names no object, a key twice, a row no record takes, one that repeats what the next source gives (`Names.repeats`), and one that departs from it
with no note. A repeat needs no judgment, so the tools delete it: `batch
apply` the descendants' rows on the keys it writes (`prune_below`), and
`python3 -m tools.mods.generate prune` the layer's own (`prune`). A row
whose Spanish differs stays, held to the note rule. `entry_problems` holds the layer's own entries on names to
the rule: an entry with no `_note` must say what its record would take
without it (its partner's Spanish while their English is the same, else
the shared source), and two such entries with neither must agree.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Collection, Iterable
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
import re
from typing import Any

from tools.checks.check_esm_reverts import code_part
from tools.layout import Tree
from tools.mods.renames import MapError
from tools.mods.source import fingerprint
from tools.tree import align, keeps

Record = dict[str, Any]
# (kind, English name), the English exactly as the record spells it.
Key = tuple[str, str]

COLUMNS: tuple[str, ...] = ('type', 'english', 'spanish', 'note')
FIELD = 'name'
# How a name that takes a shared Spanish resolved (tools/mods/generate.py#Resolved).
ROW = 'name row'
ANCESTOR_ROW = "an ancestor's name row"
CORE_NAME = 'core, same name'
# A name an `UNSEEN` row of the layer or an ancestor keeps in English.
UNSEEN_ROW = 'an unseen name row'
# Any other text of a record whose name resolved as UNSEEN_ROW, kept in English.
UNSEEN_TEXT = "an unseen record's text"
# The columns of the `unseen-keep` file (tools/tree/keeps.py): a script that
# names a kept record and the `fingerprint` of its code (`code_lines`).
KEEP_COLUMNS: tuple[str, ...] = ('script', 'code', 'note')
KEEP_PINNED: tuple[str, ...] = ('code',)
# The refusal of a name core renders more than one way, which only a row settles.
RENDERINGS = 'name row needed: core gives the name more than one Spanish'
CORE = 'core'
# The note prefix of a row that keeps a name no player sees in English.
UNSEEN = 'unseen:'
# How a line about a row `prune` deleted begins (`Pruned.line`);
# tools/runs/run_loop.py#finish shows these lines of an apply.
PRUNED = 'names: pruned '
# How the console-only test cells of Tamriel_Data and its children begin
# (T_Test_HF, T_Test_PC, ...), folded; no door leads into them.
TEST_CELLS = 't_test'
# How Mainland's developer holding cells begin (TR_HOLD_Akuband, ...), folded:
# storage for cells not yet placed, which no door, travel line, AI package,
# line filter or script reaches (TOOL-0689, tools/mods/cells.py#hold_problems).
HOLD_CELLS = 'tr_hold_'
# Holding cells named without that prefix, folded, each matched whole: the
# same rules hold them (tools/mods/cells.py#held). SaylenusHoldingCell is
# where TR_m4_NPC_Saylenus_Ramaril moves its own NPC under OpenMW; nothing
# leads a player in.
HOLD_NAMED: tuple[str, ...] = ('saylenusholdingcell',)
# The prefixes of the cells that never take a `cell-names` row: no player
# stands in one (tools/mods/cells.py#no_row adds HOLD_NAMED).
NO_ROW_CELLS: tuple[str, ...] = (TEST_CELLS, HOLD_CELLS)
# The meshes the game never draws, folded with `\` (`mesh_key`): a record of
# one placed in a cell stays unseen (DEC-0662). Add one only once its file is
# shown hidden: each of these, in Tamriel_Data's data files or the game's
# (TOOL-0698), has a root node whose extra data is the string "MRK" and only geometry named "Tri
# EditorMarker...", which OpenMW leaves out of both the scene and the
# collision (references/openmw/components/nifosg/nifloader.cpp,
# components/nifbullet/bulletnifloader.cpp), as Morrowind does.
HIDDEN_MESHES: frozenset[str] = frozenset({
    'tr\\tr_editormarker_npc.nif',       # TR's NPC position markers
    'tr\\tr_editormarker_landmark.nif',  # TR's landmark markers
    'tr\\tr_note_pin.nif',               # TR's pinned developer notes
    'editormarker.nif',                  # the game's own marker
})
# A word or quoted id of a result script, which may name a record.
RESULT_TOKEN = re.compile(r'"([^"]+)"|([\w.\'-]+)')
# An unquoted word of a script: a cheap first look for a named record.
WORD = re.compile(r'[\w.\'-]+')
# A function called on a record (`id->AddItem`): the id stands before it.
ARROW = re.compile(r'->')
# The records whose inventory holds objects, and how a leveled list names its own.
HOLDERS: frozenset[str] = frozenset({'Npc', 'Creature', 'Container'})
LISTS: dict[str, Callable[[Record], list[list[Any]]]] = {
    'LeveledItem': lambda rec: rec.get('items') or [],
    'LeveledCreature': lambda rec: rec.get('creatures') or []}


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

    @property
    def unseen(self) -> bool:
        """A developer's name no player sees, kept in English (module doc)."""
        return self.note.startswith(UNSEEN)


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
    layer: str = ''


def read(layout: Tree, layer: str) -> Table:
    """The layer's rows; a missing file has none. The header line names the
    columns; every field but the note is required."""
    path = layout.place(layer, 'names')
    if not path.is_file():
        return Table(path, layer=layout.layer(layer).id)
    try:
        text = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as error:
        raise NamesError(f'{path.name}: {error}') from error
    return parse(text, path, layout.layer(layer).id)


def parse(text: str, path: Path, layer: str) -> Table:
    """The rows of a `names` file's text (`read`), named by `path`."""
    table = Table(path, layer=layer)
    header = '# ' + '\t'.join(COLUMNS)
    lines = text.splitlines()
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


def kept_lines(layout: Tree, layer: str) -> keeps.Keeps:
    """The layer's `unseen-keep` rows: the script lines that name a record
    kept English as unseen, pinned (module doc). A missing file pins none."""
    try:
        return keeps.read(str(layout.place(layer, 'unseen-keep')), KEEP_COLUMNS,
                          pinned=KEEP_PINNED)
    except ValueError as error:
        raise NamesError(str(error)) from error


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
        self.kept = kept_lines(layout, item.id)
        self.used: set[Key] = set()
        self.entries: list[Entry] = []

    @cached_property
    def core(self) -> dict[Key, frozenset[str]]:
        return self._core()

    def unseen(self, key: Key) -> bool:
        """Whether an `UNSEEN` row of the layer or an ancestor keeps the name."""
        return any(row is not None and row.unseen
                   for row in (table.by_key.get(key) for table in (self.own, *self.ancestors)))

    def below(self, key: Key) -> Found | None:
        """The Spanish the sources after the layer's own row give: an
        ancestor's row, else core's one rendering. Core's two raise
        MapError (RENDERINGS)."""
        for table in self.ancestors:
            row = table.by_key.get(key)
            if row is not None:
                return Found(row.spanish, UNSEEN_ROW if row.unseen else ANCESTOR_ROW, row.where)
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
            return Found(row.spanish, UNSEEN_ROW if row.unseen else ROW, row.where)
        return self.below(key)

    def entry(self, key: Key, spanish: str, noted: bool, where: str,
              partner: str | None = None) -> None:
        """Note one own entry the build used on a name."""
        self.entries.append(Entry(key, spanish, noted, where, partner))

    def judged(self) -> list[Row]:
        """The layer's rows the rules hold: of a kind, and the first of
        their key (a second is a fault of `read`)."""
        return [row for row in self.own.rows
                if row.kind in KINDS and self.own.by_key.get(row.key) is row]

    def repeats(self, keys: Collection[Key] | None = None) -> list[tuple[Row, Found]]:
        """The layer's rows (of `keys`, if given) whose Spanish the sources
        after them give already (`below`), each with what gives it. The
        build refuses them (`table_problems`); `prune` deletes them. A
        name core renders two ways repeats nothing: the row settles it."""
        out: list[tuple[Row, Found]] = []
        for row in self.judged():
            if keys is not None and row.key not in keys:
                continue
            try:
                found = self.below(row.key)
            except MapError:
                continue
            if found is not None and found.spanish == row.spanish:
                out.append((row, found))
        return out

    def giver(self, key: Key) -> str:
        """The layer whose row `below` reads for `key`, else `core`."""
        return next((table.layer for table in self.ancestors if key in table.by_key), CORE)

    def table_problems(self) -> list[str]:
        """The faults of the layer's own rows (module doc)."""
        out = list(self.own.faults)
        repeated = {id(row): found for row, found in self.repeats()}
        for row in self.judged():
            shown = f'{row.where}: {row.kind} {row.english!r}'
            if row.unseen and row.spanish != row.english.strip():
                out.append(f'{shown}: an {UNSEEN!r} row keeps the English, so its spanish is '
                           f'{row.english.strip()!r}, not {row.spanish!r}')
            try:
                found = self.below(row.key)
            except MapError:
                found = None  # core's two renderings: the row settles them
            if id(row) in repeated:
                found = repeated[id(row)]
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

    def unseen_problems(self, source: list[Record], shown: dict[str, str],
                        english: Callable[[], Iterable[tuple[Record, Record | None]]],
                        cells: Callable[[], Iterable[Record]] = lambda: ()) -> list[str]:
        """Each `UNSEEN` row, the layer's or an ancestor's, whose name a
        record shows in English that the layer's `source` places in a cell
        outside the test cells, alone or inside a placed holder (module
        doc). A source record shows the name its build resolved, `shown`
        by folded id; an ancestor's record the source does not restate
        shows what the parent ships for it, which `english` pairs with each
        record of the ancestry's English, read only when a row is unseen,
        as are the ancestry's `cells`, which may place a holder the source
        restates. An NPC holds its class and faction, which a player sees
        through it. A line's result script that names a kept record or
        holder counts as well. So does a source script's line, unless a row
        of the layer's `unseen-keep` file (`kept`) pins it, and a row that
        pins no such line is stale (module doc)."""
        kept = self.kept
        rows: dict[Key, tuple[Row, Table]] = {}
        for table in (self.own, *self.ancestors):
            for row in table.rows:
                if row.unseen and row.kind in KINDS:
                    rows.setdefault(row.key, (row, table))
        if not rows:
            return script_problems(source, {}, kept)
        mine = {str(rec.get('id', '')).lower() for rec in source if 'id' in rec}
        held: dict[str, Key] = {}
        # The kept records whose mesh the game never draws (HIDDEN_MESHES).
        hidden: set[str] = set()
        holders: dict[str, set[str]] = defaultdict(set)
        playable: list[tuple[str, str]] = []
        for rec, shipped in [*((rec, None) for rec in source), *english()]:
            rid = str(rec.get('id', '')).lower()
            if shipped is not None and rid in mine:
                continue  # the source restates it: its own record decides
            kind = kind_of(rec)
            name = str(rec.get(FIELD))
            seen = shown.get(rid) if shipped is None else shipped.get(FIELD)
            if kind is not None and (kind, name) in rows and seen == name.strip():
                held[rid] = (kind, name)
                if mesh_key(rec.get('mesh')) in HIDDEN_MESHES:
                    hidden.add(rid)
                if kind == 'Class' and 'PLAYABLE' in str((rec.get('data') or {}).get('flags')):
                    playable.append((rid, f'{rec.get("id")} is a class the player can pick'))
            for target in holdings(rec):
                holders[target].add(rid)
        if not held:
            return script_problems(source, {}, kept)
        # Each record that is or holds, at any depth, a record of a kept name.
        carries: dict[str, str] = {rid: rid for rid in held}
        todo = list(held)
        while todo:
            item = todo.pop()
            for holder in holders.get(item, ()):
                if holder not in carries:
                    carries[holder] = carries[item]
                    todo.append(holder)
        found: dict[Key, list[str]] = defaultdict(list)
        for rid, how in playable:
            found[held[rid]].append(how)

        def use(rid: str, how: str) -> None:
            item = carries[rid]
            found[held[item]].append(how + (f', which holds {item}' if item != rid else ''))
        for rec in (*source, *cells()):
            if rec.get('type') == 'DialogueInfo':
                for said in script_ids('\n'.join(code_lines(str(rec.get('script_text') or '')))):
                    rid = said.lower()
                    if rid in carries:
                        use(rid, f'line {rec.get("id")} names {said}')
            if rec.get('type') != 'Cell':
                continue
            cell = str(rec.get('name') or '')
            if cell.lower().startswith(TEST_CELLS):
                continue
            where = cell or 'exterior ' + ','.join(
                str(n) for n in (rec.get('data') or {}).get('grid', ()))
            for ref in rec.get('references') or ():
                rid = str(ref.get('id', '')).lower()
                if rid in carries and rid not in hidden:
                    use(rid, f'{where} places {ref.get("id")}')
        out: list[str] = []
        for key, places in found.items():
            row, table = rows[key]
            out.append(f'{table.path.parent.parent.name}/{row.where}: the {row.kind} name '
                       f'{row.english!r} is kept English as unseen, but {places[0]}'
                       + (f' (and {len(places) - 1} more)' if len(places) > 1 else '')
                       + ': delete the row, so a batch translates the name, or give the '
                       'record its own Spanish')
        return out + script_problems(source, carries, kept)


@dataclass(frozen=True)
class Pruned:
    """A row `prune` deleted from `layer`'s table, and what gives its
    Spanish without it: `giver`'s row at `found.where`, or core."""
    layer: str
    row: Row
    found: Found
    giver: str

    def line(self) -> str:
        """One line a commit body can cite: the row deleted and its giver."""
        given = self.giver if self.giver == CORE else f'{self.giver}/{self.found.where}'
        return (f'{PRUNED}{self.layer}/{self.row.where}: {self.row.kind} '
                f'{self.row.english!r}: {given} gives {self.row.spanish!r} already')


def prune(layout: Tree, layer: str, core: Callable[[], dict[Key, frozenset[str]]],
          keys: Collection[Key] | None = None) -> list[Pruned]:
    """Delete the layer's rows (of `keys`, if given) that repeat what the
    sources after them give (`Names.repeats`, the build's own test), and
    return them. A row whose Spanish differs stays. NamesError when the
    layer's table does not read."""
    names = Names(layout, layer, core)
    found = names.repeats(keys)
    if found:
        update(layout, layer, {row.key: None for row, _found in found})
    return [Pruned(names.own.layer, row, given, names.giver(row.key)) for row, given in found]


def prune_below(layout: Tree, layer: str, core: Callable[[], dict[Key, frozenset[str]]],
                keys: Collection[Key]) -> list[Pruned]:
    """`prune` each layer below `layer` on `keys`, the rows `layer` just
    changed, parents first: a grandchild is judged against the rows its
    parent keeps, so a row that repeats a pruned one goes too."""
    out: list[Pruned] = []
    if not keys:
        return out
    for child in layout.descendants(layer):
        out += prune(layout, child.id, core, keys)
    return out


def mesh_key(mesh: object) -> str:
    """A record's mesh path as HIDDEN_MESHES spells it: folded, with `\\`."""
    return str(mesh or '').replace('/', '\\').lower()


def script_problems(source: list[Record], carries: dict[str, str],
                    kept: keeps.Keeps) -> list[str]:
    """Each source script whose code names a record of `carries` (a kept
    record or a holder of one, folded id -> the kept record) and whose code
    (`code_lines`) no row of `kept` pins, then each row of `kept` that pins
    no such script (module doc). A script is read line by line only when a
    word of it may name such a record, which few do."""
    out: list[str] = []
    used: set[keeps.Key] = set()
    words = frozenset(carries)
    # The ids no WORD spells whole, such as one with a space: looked for as text.
    odd = [rid for rid in carries if not WORD.fullmatch(rid)]
    pinned = {key[0]: key for key in kept.rows}
    for rec in source:
        if rec.get('type') != 'Script' or not words:
            continue
        text = str(rec.get('text') or '')
        low = text.lower()
        found = WORD.findall(low)
        if (words.isdisjoint(found)
                and words.isdisjoint(word.rsplit('.', 1)[0] for word in found if '.' in word)
                and not any(rid in low for rid in odd)):
            continue
        named = naming(text, carries)
        if not named:
            continue
        sid = str(rec.get('id', ''))
        digest = fingerprint(code_lines(text))
        key = kept.key(sid, digest)
        if key in kept:
            used.add(key)
            continue
        before = pinned.get(key[0])
        if before is not None:
            used.add(before)
        shown = ', '.join(named) + ''.join(
            f' (held: {carries[rid]})' for rid in named[:1] if carries[rid] != rid)
        out.append(f'script {sid} names records kept English as unseen ({shown})'
                   + (f', and its code is not what {kept.rows[before].where()} pinned'
                      if before is not None else '')
                   + ': if no value the scripts set reaches those uses, pin the script with a '
                   f'row of the layer\'s unseen-keep file, {sid}<TAB>{digest}<TAB><why>; else '
                   'delete the name\'s unseen row')
    for row in kept.stale(used):
        out.append(f'{row.where()}: script {row.values[0]} names no record kept English as '
                   'unseen: delete the row')
    return out


def script_ids(code: str) -> list[str]:
    """Each word or quoted id of script code that may name a record, as
    the code spells it: `id->Func` names `id`, and `id.var` names `id` as
    well as itself."""
    out: list[str] = []
    for token in RESULT_TOKEN.findall(ARROW.sub(' ', code)):
        said = token[0] or token[1]
        out.append(said)
        if not token[0] and '.' in said:
            out.append(said.rsplit('.', 1)[0])
    return out


def code_lines(text: str) -> list[str]:
    """A script's code: each line with its comment and outer blanks
    dropped, blank lines left out."""
    return [code for code in (code_part(line).strip() for line in text.splitlines()) if code]


def naming(text: str, carries: dict[str, str]) -> list[str]:
    """The ids of `carries` a script's code names, folded, in the order
    it first names them."""
    out: dict[str, None] = {}
    for code in code_lines(text):
        for said in script_ids(code):
            if said.lower() in carries:
                out.setdefault(said.lower())
    return list(out)


def holdings(rec: Record) -> list[str]:
    """The folded ids a record holds: an inventory's, a leveled list's
    entries, and an NPC's class and faction."""
    kind = rec.get('type')
    out: list[str] = []
    if kind in HOLDERS:
        out += [str(entry[1]).lower() for entry in rec.get('inventory') or ()]
    out += [str(entry[0]).lower() for entry in LISTS.get(str(kind), lambda _rec: [])(rec)]
    if kind == 'Npc':
        out += [str(rec[field]).lower() for field in ('class', 'faction') if rec.get(field)]
    return out
