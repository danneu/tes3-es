"""Batches of a mod layer's cell names: list, extract, prewrite, judge and
write rows of its `cell-names` table (TOOL-0686).

A mod layer's records keep its English mod's cell names, and the player
sees the rows of the layer's `cell-names` part (TOOL-0635,
tools/tree/cell_names.py). This module gives those rows the batch path a
`names` row has, through the same commands:

  list     `python3 -m tools.mods.strings list --kinds cell` lists each
           interior, named exterior and region the layer's English mod adds
           and no master or ancestor names (`own_cells`), as rows of the
           strings TSV: type `Cell` or `Region`, reason `new` with no row of
           the layer, `own` with one, `kept` with a row of its
           `cell-names-kept` file. A console-only test cell and a
           developer's holding cell (`no_row`) are
           left out and take no row: no door leads into them (DEC-0662),
           which `hold_problems` holds the holding cells to.
  extract  `batch extract` (or `strings units`, which `just run prepare
           --kinds cell` runs) of such a list gives one item per cell
           (`items_for`): type `cells`, id the English name, `es` the name
           shown now, `parts` the Spanish the chain's tables already show
           for each of its ", " parts, `applied_names` the chain's rows that
           share a rare word with it (tools/mods/applied.py), `term_reasons`,
           and `context`: its kind, the cells whose doors lead in and out,
           and the NPCs placed in it. Each site (the name before its first
           ", " or ": ") sits in one chunk; a site larger than a chunk is
           cut by its next part (`sites`).
  prewrite drafts each chunk's `.out.json` from the chain's rows (`Drafter`)
           for a run with `prewritten: true`: a part the rows show one way
           takes that form, a part of the shape of a row's part ("X Mine" as
           "Mina X") takes its pattern, and the rest stays English, named in
           the entry's note for the verifier. The note starts
           "prewritten:", which apply fails, so someone owns each answer.
  apply    `batch apply` of a file of `cells` items (`judge`): `es_new`
           becomes the cell's row, and an answer equal to the English
           deletes the row or writes none, as a cell that keeps its name has
           no row; it keeps the cell in the layer's `cell-names-kept` file
           (cell, note) with its `note`, less the leading "kept:" it needs.
           One whose note starts "held:" waits on the owner and writes
           neither; any other note fails. A Spanish answer drops the cell's
           kept row. An answer fails that keeps, past its first part, an
           English word the chain's rows always translate and Spanish lacks
           (`english_left`). The gate fails a kept row whose cell is gone or has a row
           (`kept_problems`). The edited table must pass the `cell-names` gate's rules
           on what the batch touches: format, key, value, order and shown on
           the whole table (findings the table had before excepted), and the
           part rule on the parts of the batch's cells, judged among the
           ancestors' cells and the layer's cells that have a row or an
           answer, since a cell no wave has reached yet still shows English.
           A row has no note, so a `rationale` fails the item; the reason
           goes in a DECISIONS entry or the table's header comment. The dry
           run prints the row changes and the summary line `just run finish`
           reads. In `apply-each` (its dry run, and a real one's judging
           before any write) each batch is judged against the rows the ones
           before it would leave, so a part split across chunks fails the
           dry run and a real run writes none (TOOL-0694).

Not here: the gate itself (tools/tree/cell_names.py) and the part rule
(tools/tree/cell_parts.py), which this module calls.

Usage:
    python3 -m tools.mods.cells prewrite --layer ID CHUNK... [--force]
"""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
import functools
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

from tools.layout import Tree, tree
from tools.tree import cell_names, cell_parts, cell_table, keeps
from tools.tree import english as english_dumps
from tools.tree.cell_table import Problem, Row
from tools.tree.fold import engine_fold

Record = dict[str, Any]

# The item type of one cell name; its `Type:id` is `cells:<English>`.
CELLS_TYPE = 'cells'
# The strings kind that lists cells (tools/mods/strings.py).
KIND = 'cell'
FIELD = 'name'
NEW, OWN = 'new', 'own'
# The listing reason of a cell a `cell-names-kept` row keeps English.
KEPT = 'kept'
# The listing reason of a cell a donor layer's row shows
# (tools/tree/cell_table.py#donated).
DONOR = 'donor'
# A site's name ends at the first of these; each later one cuts a site
# larger than a chunk.
SITE = re.compile(r', |: ')
# The most door cells and NPCs an item's context names.
CONTEXT_MOST = 8
# A part's pattern is used only when this share of the rows of its shape
# agree on it, and at least TEMPLATE_MIN do.
TEMPLATE_SHARE = 2 / 3
TEMPLATE_MIN = 2


# --- the chain ------------------------------------------------------------------

@dataclass(frozen=True)
class OwnCell:
    """One name the layer's English mod adds: its spelling and kind."""
    english: str
    kind: str   # interior, exterior or region


def own_cells(mod: Sequence[Record], taken: Collection[str]) -> list[OwnCell]:
    """The names `mod` gives an interior, a named exterior or a region,
    each by its last record, less the folded names `taken` (the masters'
    and the ancestors') and the test and holding cells, sorted by the
    English."""
    names = cell_names.mod_names(mod)
    found = cell_names.cells(mod)
    kinds = {name.lower(): 'exterior' for name in found.exteriors.values() if name}
    kinds.update((low, 'interior') for low in found.interiors)
    return sorted((OwnCell(names[low], kinds.get(low, 'region')) for low in names
                   if low not in taken and not no_row(low)),
                  key=lambda cell: cell.english)


def no_row(name: object) -> bool:
    """Whether a cell never takes a `cell-names` row: a console-only test
    cell or a developer's holding cell (tools/mods/names.py#NO_ROW_CELLS)."""
    from tools.mods.names import NO_ROW_CELLS
    return str(name or '').lower().startswith(NO_ROW_CELLS) or held(name)


def held(name: object) -> bool:
    """Whether a cell name is a developer's holding cell: `TR_HOLD_...`, or
    one of tools/mods/names.py#HOLD_NAMED."""
    from tools.mods.names import HOLD_CELLS, HOLD_NAMED
    low = str(name or '').lower()
    return low.startswith(HOLD_CELLS) or low in HOLD_NAMED


def names_held(line: str) -> bool:
    """Whether a line of code names a holding cell (`held`)."""
    from tools.mods.names import HOLD_CELLS, HOLD_NAMED
    low = line.lower()
    return HOLD_CELLS in low or any(re.search(r'(?<!\w)' + re.escape(name) + r'(?!\w)', low)
                                    for name in HOLD_NAMED)


# --- holding cells ---------------------------------------------------------------

def hold_problems(source: Sequence[Record], kept: keeps.Keeps) -> list[Problem]:
    """What in a layer's own English mod `source` reaches a holding cell
    (`held`), which no player may enter (TOOL-0689): a door of a cell that
    is no holding cell, an NPC's or creature's travel line or AI package
    (AiEscortCell, AiFollowCell), a line's cell filter or result script,
    and a script's code (comments left out), whatever its command
    (PositionCell, PlaceItemCell, ...). A script that names one yet moves no player there, such as
    one that places an item in it, is a row of the layer's `hold-keep` file
    (`HOLD_COLUMNS`), pinned to the fingerprint of its code as `unseen-keep`
    pins one (tools/mods/names.py#script_problems); a row that pins no such
    script is stale. Each layer judges its own records, and the name alone
    marks a holding cell, so the gates of a set's layers cover every plugin
    it loads."""
    from tools.mods.names import code_lines
    from tools.mods.source import fingerprint
    out: list[Problem] = []
    used: set[keeps.Key] = set()
    pinned = {key[0]: key for key in kept.rows}

    def where_of(rec: Record) -> str:
        return f'{rec.get("type")}:{rec.get("id")}'
    for rec in source:
        kind = rec.get('type')
        if kind == 'Cell':
            if held(rec.get('name')):
                continue    # its doors lead between holding cells, or out
            for ref in rec.get('references') or ():
                dest = ref.get('destination')
                if isinstance(dest, dict) and held(dest.get('cell')):
                    out.append(Problem('hold', repr(Context.label(rec)),
                                       f'the door {ref.get("id")} leads into the holding cell '
                                       f'{dest["cell"]!r}'))
        elif kind in ('Npc', 'Creature'):
            for dest in rec.get('travel_destinations') or ():
                if isinstance(dest, dict) and held(dest.get('cell')):
                    out.append(Problem('hold', where_of(rec), 'a travel line leads into the '
                                       f'holding cell {dest["cell"]!r}'))
            for package in rec.get('ai_packages') or ():
                if isinstance(package, dict) and held(package.get('cell')):
                    out.append(Problem('hold', where_of(rec), f'its {package.get("type")} '
                                       f'package names the holding cell {package["cell"]!r}'))
        elif kind == 'DialogueInfo':
            # A NotCell filter keeps a line out of a cell, which reaches none.
            if held(rec.get('speaker_cell')):
                out.append(Problem('hold', f'line {rec.get("id")}', 'its cell filter names the '
                                   f'holding cell {rec["speaker_cell"]!r}'))
            if any(names_held(line) for line in code_lines(str(rec.get('script_text') or ''))):
                out.append(Problem('hold', f'line {rec.get("id")}',
                                   'its result script names a holding cell'))
        elif kind == 'Script':
            code = code_lines(str(rec.get('text') or ''))
            if not any(names_held(line) for line in code):
                continue
            sid = str(rec.get('id', ''))
            digest = fingerprint(code)
            key = kept.key(sid, digest)
            if key in kept:
                used.add(key)
                continue
            before = pinned.get(key[0])
            if before is not None:
                used.add(before)
            out.append(Problem('hold', f'script {sid}', (
                'names a holding cell' + (f', and its code is not what {kept.rows[before].where()} '
                                          'pinned' if before is not None else '')
                + ': if it moves no player there, pin it with a row of the layer\'s '
                f'{HOLD_KEEP} file, {sid}<TAB>{digest}<TAB><why>')))
    out += [Problem('stale', row.where(), f'script {row.values[0]} names no holding cell '
                    'with that code: delete the row') for row in kept.stale(used)]
    return out


HOLD_KEEP = 'hold-keep'
HOLD_COLUMNS: tuple[str, ...] = ('script', 'code', 'note')


def read_hold_keeps(layout: Tree, layer: str) -> keeps.Keeps:
    """The layer's `hold-keep` rows; a layer with none has none."""
    return keeps.read(str(layout.place(layer, HOLD_KEEP)), HOLD_COLUMNS, pinned=('code',))


# --- kept cells --------------------------------------------------------------------

# The layer's cells that keep their English name, with why (owner, Q48).
KEPT_PART = 'cell-names-kept'
KEPT_COLUMNS: tuple[str, ...] = ('cell', 'note')
# The note prefix of an English answer that waits on an owner call: no row.
HELD_NOTE = 'held:'
KEPT_NOTE = 'kept:'
# The note prefix `prewrite` gives a draft; a writer or verifier who owns
# the answer replaces the note, so apply fails one still carrying it.
PREWRITTEN_NOTE = 'prewritten:'


def read_kept(layout: Tree, layer: str) -> keeps.Keeps:
    """The layer's `cell-names-kept` rows; a layer with none has none."""
    return keeps.read(str(layout.place(layer, KEPT_PART)), KEPT_COLUMNS)


def kept_problems(kept: keeps.Keeps, own: Collection[str], rows: Collection[str]) -> list[Problem]:
    """A `cell-names-kept` row is stale when its cell is no longer one of
    the layer's `own` cells (English names) or now has a row of the
    layer's table (`rows`, English keys)."""
    mine = {engine_fold(name) for name in own}
    shown = {engine_fold(name) for name in rows}
    out: list[Problem] = []
    for key, row in kept.rows.items():
        if key[0] not in mine:
            out.append(Problem('stale', row.where(), f'{row.values[0]!r} names no cell the '
                               "layer's English mod adds now: delete the row"))
        elif key[0] in shown:
            out.append(Problem('stale', row.where(), f'{row.values[0]!r} has a Spanish row: '
                               'delete the kept row'))
    return out


@dataclass
class Chain:
    """What a cell batch is judged against, loaded once per session
    (tools/mods/batch.py#Session): the masters' and the mod sources'
    records, the chain's cells with their owners, the ancestors' rows and
    keep rows. The layer's own table is read on every judgment."""
    layout: Tree
    layer: str
    english: list[Record]                 # the masters' records, in load order
    mod: list[Record]                     # the layer's English mod
    ancestors: list[Record]               # each mod ancestor's English mod
    names: list[tuple[str, str]]          # (owner, English) of every chain cell
    own: dict[str, OwnCell]               # the layer's own cells by English
    above: dict[str, str]                 # English -> the ancestors' rows' Spanish
    donated: dict[str, Row]               # English -> the donor layer's row that shows it
    kept: dict[str, keeps.Keeps]
    held: dict[str, str]                  # folded key -> the other layer whose table keys it
    masters_shown: list[str]
    keys: cell_names.Keys                 # read once: each judgment holds rows to it
    _context: Context | None = None
    # The table and kept rows (cell -> note) the staged batches judged so
    # far would leave (`judge`'s `staged`); None until the first.
    staged: tuple[list[Row], dict[str, str]] | None = None

    @property
    def path(self) -> Path:
        return self.layout.place(self.layer, cell_table.PART)

    def rows(self) -> list[Row]:
        """The layer's own rows as the table holds them, or Refused."""
        return cell_table.read(self.path) if self.path.exists() else []

    def kept_cells(self) -> keeps.Keeps:
        """The layer's `cell-names-kept` rows as the file holds them now."""
        return read_kept(self.layout, self.layer)

    def context(self) -> Context:
        if self._context is None:
            self._context = Context([*self.english, *self.ancestors, *self.mod])
        return self._context


def load_chain(layout: Tree, layer: str) -> Chain:
    """The chain a cell batch of the mod layer `layer` is judged against."""
    from tools.mods import source as mod_source
    layer = layout.layer(layer).id
    english = [rec for master in layout.masters(layer)
               for rec in english_dumps.load(layout.english(master))]
    mod = mod_source.load(layout, layer).records
    ancestors = [rec for item in layout.ancestry(layer)[1:-1]
                 for rec in mod_source.load(layout, item.id).records]
    names = cell_parts.chain_names(layout, layer, english, mod)
    taken = {name.lower() for owner, name in names if owner != layer}
    above: dict[str, str] = {}
    for item in layout.ancestry(layer)[:-1]:
        above.update((row.english, row.spanish) for row in cell_table.layer_rows(item.id))
    held: dict[str, str] = {}
    for item in layout.ordered():
        if item.id != layer and layout.has(item.id, cell_table.PART) \
                and not layout.apart(layer, item.id):
            held.update((row.english.lower(), item.id)
                        for row in cell_table.read(layout.path(item.id, cell_table.PART)))
    keys = cell_names.Keys.of(english, mod)
    parent = layout.layer(layer).parent
    return Chain(layout, layer, english, mod, ancestors, names,
                 {cell.english: cell for cell in own_cells(mod, taken)}, above,
                 {row.english: row for row in cell_table.donated(layer, layout)},
                 {item.id: cell_parts.read_keeps(layout, item.id)
                  for item in layout.ancestry(layer)},
                 held, cell_table.shown_names(parent, keys.masters.values()), keys)


def shown_rows(chain: Chain, rows: Iterable[Row]) -> dict[str, str]:
    """English -> the name shown, for every row of the chain with the
    layer's own `rows` in place of its table: a nearer layer's row wins, as
    the `.cel` files load (tools/tree/cell_table.py#shown_names), and an
    own row wins over a donor's."""
    return {**chain.above, **{row.english: row.spanish
                              for row in [*chain.donated.values(), *rows]}}


# --- list -------------------------------------------------------------------------

def listing(chain: Chain, reasons: Collection[str], types: Collection[str]) -> list[dict[str, str]]:
    """The layer's own cells as rows of the strings TSV
    (tools/mods/strings.py#COLUMNS), those of `reasons` (new, own, kept,
    donor) and,
    when given, of `types` (cell, region; lower case)."""
    rows = {row.english: row for row in chain.rows()}
    kept = chain.kept_cells()
    out: list[dict[str, str]] = []
    for cell in chain.own.values():
        kind = 'Region' if cell.kind == 'region' else 'Cell'
        reason = (OWN if cell.english in rows
                  else KEPT if kept.key(cell.english) in kept
                  else DONOR if cell.english in chain.donated else NEW)
        if reason not in reasons or (types and kind.lower() not in types):
            continue
        key = f'{kind}:{cell.english}'
        out.append({'record': key, 'key': key, 'type': kind, 'id': cell.english, 'topic': '',
                    'field': FIELD, 'kind': KIND, 'reason': reason, 'english': cell.english,
                    'core_en': '', 'core_es': ''})
    return out


# --- extract ----------------------------------------------------------------------

def parts(name: str) -> list[str]:
    return name.split(cell_parts.SEP)


def part_forms(shown: Mapping[str, str]) -> dict[str, Counter[str]]:
    """Folded English part -> the Spanish parts the rows `shown` show it
    as, by count, from each row that splits into as many parts."""
    out: dict[str, Counter[str]] = {}
    for english, spanish in shown.items():
        mine, theirs = parts(english), parts(spanish)
        if len(mine) == len(theirs):
            for en, es in zip(mine, theirs):
                out.setdefault(engine_fold(en), Counter())[es] += 1
    return out


class Context:
    """Who uses a cell, from the chain's records: the cells whose doors lead
    into it and out of it, and the NPCs placed in it (the mod's last record
    of each)."""

    def __init__(self, records: Iterable[Record]) -> None:
        self.npcs: dict[str, Record] = {}
        # The last record of each interior, by name, and of each exterior, by grid.
        cells: dict[str, Record] = {}
        for rec in records:
            if rec.get('type') == 'Npc':
                self.npcs[engine_fold(str(rec.get('id') or ''))] = rec
            elif rec.get('type') == 'Cell':
                cells[self.label(rec).lower()] = rec
        self.into: dict[str, list[str]] = {}
        self.out: dict[str, list[str]] = {}
        self.placed: dict[str, list[str]] = {}
        for rec in cells.values():
            here = self.label(rec)
            # A named exterior's grids all count for its name.
            low = str(rec.get('name') or '').lower() or here.lower()
            for ref in rec.get('references') or ():
                target = (ref.get('destination') or {}).get('cell') if isinstance(
                    ref.get('destination'), dict) else None
                if target:
                    self.add(self.into, str(target).lower(), here)
                    self.add(self.out, low, str(target))
                if engine_fold(str(ref.get('id') or '')) in self.npcs:
                    self.placed.setdefault(low, []).append(engine_fold(str(ref['id'])))

    @staticmethod
    def label(rec: Record) -> str:
        """A cell as a door's context names it: its name, else its grid and
        region."""
        name = str(rec.get('name') or '')
        if name and 'IS_INTERIOR' in str((rec.get('data') or {}).get('flags', '')):
            return name
        grid = (rec.get('data') or {}).get('grid') or [0, 0]
        region = str(rec.get('region') or '')
        where = f'exterior {grid[0]},{grid[1]}' + (f' ({region})' if region else '')
        return f'{name}, {where}' if name else where

    @staticmethod
    def add(found: dict[str, list[str]], low: str, name: str) -> None:
        names = found.setdefault(low, [])
        if name not in names:
            names.append(name)

    def of(self, cell: OwnCell) -> dict[str, Any]:
        low = cell.english.lower()
        out: dict[str, Any] = {'kind': cell.kind}
        for key, found in (('doors_in', self.into), ('doors_out', self.out)):
            names = sorted(found.get(low, ()))
            if names:
                out[key] = names[:CONTEXT_MOST] + (
                    [f'... {len(names) - CONTEXT_MOST} more'] if len(names) > CONTEXT_MOST else [])
        npcs = []
        for rid in dict.fromkeys(self.placed.get(low, ())):
            rec = self.npcs[rid]
            npc = {'id': str(rec.get('id')), 'name': str(rec.get('name') or ''),
                   'sex': 'female' if 'FEMALE' in str(rec.get('npc_flags', '')) else 'male'}
            npc.update({k: str(rec[k]) for k in ('class', 'faction') if rec.get(k)})
            npcs.append(npc)
        if npcs:
            out['npcs'] = npcs[:CONTEXT_MOST]
        return out


def items_for(layout: Tree, layer: str, rows: list[dict[str, str]], context: bool = True,
              types: set[str] | None = None, limit: int | None = None,
              chain: Chain | None = None) -> list[dict[str, Any]]:
    """One `cells` item per cell row of a strings list, in the rows' order;
    a row that names no cell of the layer now is reported and skipped."""
    from tools.mods import applied
    chain = chain or load_chain(layout, layer)
    table = {row.english: row for row in chain.rows()}
    kept = chain.kept_cells()
    shown = shown_rows(chain, table.values())
    forms = part_forms(shown)
    index: applied.Index | None = None
    items: list[dict[str, Any]] = []
    for row in rows:
        cell = chain.own.get(row['english'])
        if cell is None:
            print(f'batch: {row["english"]!r}: no cell of {chain.layer}\'s own now',
                  file=sys.stderr)
            continue
        kind = 'Region' if cell.kind == 'region' else 'Cell'
        if types and kind.lower() not in types:
            continue
        mine = table.get(cell.english)
        keep = kept.rows.get(kept.key(cell.english))
        given = chain.donated.get(cell.english)
        item: dict[str, Any] = {
            'type': CELLS_TYPE, 'id': cell.english, 'field': FIELD, 'en': cell.english,
            'es': shown[cell.english] if mine or given else cell.english,
            'flags': [OWN if mine else KEPT if keep else DONOR if given else NEW],
            'protect': [], 'twins': [],
            'meta': {'layer': chain.layer, 'key': f'{CELLS_TYPE}:{cell.english}',
                     'english': cell.english, 'cell': cell.kind}}
        if mine is not None:
            item['row'] = {'es': mine.spanish, 'where': mine.where}
        elif keep is not None:
            item['kept'] = {'note': keep.note, 'where': keep.where()}
        if context:
            hints = [{'en': part, 'es': sorted(forms[engine_fold(part)])}
                     for part in parts(cell.english) if engine_fold(part) in forms
                     and any(es != part for es in forms[engine_fold(part)])]
            if hints:
                item['parts'] = hints
            if index is None:
                index = applied.Index(applied.Applied(KIND, en, es, 'Cell', en)
                                      for en, es in sorted(shown.items()) if en != es)
            related = index.related(KIND, cell.english)
            if related:
                item['applied_names'] = [name.shown() for name in related]
            from tools.terms import glossary
            reasons = glossary.term_reasons(cell.english, FIELD, chain.layer)
            if reasons:
                item['term_reasons'] = reasons
            item['context'] = chain.context().of(cell)
        items.append(item)
        if limit is not None and len(items) >= limit:
            break
    return items


def site_key(name: str, depth: int) -> str:
    return '\x1f'.join(SITE.split(name)[:depth])


def sites(items: Sequence[Mapping[str, Any]], most: int | None) -> dict[str, str]:
    """English -> site, for the `cells` items among `items`: the name up to
    its first ", " or ": ", so `batch extract --together` keeps a site in
    one chunk. A site of more than `most` cells is cut by its next part,
    and so on, so no group outgrows a chunk while a part can still cut it."""
    names = [str(item['en']) for item in items if item.get('type') == CELLS_TYPE]
    out: dict[str, str] = {}

    def place(members: list[str], depth: int) -> None:
        groups: dict[str, list[str]] = {}
        for name in members:
            groups.setdefault(site_key(name, depth), []).append(name)
        for key, group in groups.items():
            deeper = max(len(SITE.split(name)) for name in group) > depth
            if most is not None and len(group) > most and deeper:
                place(group, depth + 1)
            else:
                out.update((name, key) for name in group)
    place(names, 1)
    return out


# --- prewrite ---------------------------------------------------------------------

@dataclass(frozen=True)
class Draft:
    spanish: str
    open: list[str]       # the parts left English
    patterned: list[str]  # the parts a shape's pattern filled
    named: list[str]      # a first part kept English as a name


class Drafter:
    """Drafts a cell name from the chain's rows: each ", " part (or each
    ": " piece of one) the rows show one way takes that form; a part of a
    shape the rows render alike ("X Mine" as "Mina X", "X's House" as "Casa
    de X") takes that pattern when X is a name, no word of it one the rows
    translate more often than they keep; a first part that is such a name
    ("Narsis", "Ald Iuval") stays as a name; the rest stays English, open.
    A piece no row shows takes the preferred Spanish of a term whose English
    form it is, when that Spanish is capitalized as a name is (`terms`,
    `term_forms`: "Old Ebonheart" as "Vieja Ebonheart")."""

    def __init__(self, shown: Mapping[str, str], terms: Mapping[str, str] | None = None) -> None:
        self.terms = dict(terms or {})
        self.forms = part_forms(shown)
        found: dict[tuple[str, str], Counter[str]] = {}
        # Folded word -> how often a row keeps it, less how often it does not.
        keeps, drops = word_uses(shown)
        self.kept: Counter[str] = Counter({word: keeps[word] - drops[word]
                                           for word in {*keeps, *drops}})
        for english, spanish in shown.items():
            mine, theirs = parts(english), parts(spanish)
            if len(mine) != len(theirs):
                continue
            for en, es in zip(mine, theirs):
                pieces, theirs_pieces = en.split(': '), es.split(': ')
                if len(pieces) > 1 and len(pieces) == len(theirs_pieces):
                    for piece, form in zip(pieces, theirs_pieces):
                        self.forms.setdefault(engine_fold(piece), Counter())[form] += 1
                for joint, head, tail in self.splits(en):
                    if len(whole(head).findall(es)) == 1:
                        found.setdefault((joint, engine_fold(tail)), Counter())[
                            whole(head).sub('{X}', es)] += 1
        self.templates: dict[tuple[str, str], str] = {}
        for key, counter in found.items():
            best, count = min(counter.items(), key=lambda kv: (-kv[1], kv[0]))
            if count >= TEMPLATE_MIN and count >= TEMPLATE_SHARE * sum(counter.values()):
                self.templates[key] = best

    @staticmethod
    def splits(part: str) -> list[tuple[str, str, str]]:
        """(joint, head, tail) for each way `part` is a name and a tail:
        "Raathim Ancestral Tomb" is ("", "Raathim", "Ancestral Tomb") and
        ("", "Raathim Ancestral", "Tomb"); "Alof's Farm" and "Ulemis' Tent"
        are possessive, joint "'s". The longest tail first; a part with a
        ": " has none, its pieces are drafted apart."""
        out: list[tuple[str, str, str]] = []
        if ': ' in part:
            return out
        words = part.split(' ')
        for cut in range(1, len(words)):
            head, tail = ' '.join(words[:cut]), ' '.join(words[cut:])
            if head.endswith("'s") or head.endswith("s'"):
                out.append(("'s", head[:-2] if head.endswith("'s") else head[:-1], tail))
            else:
                out.append(('', head, tail))
        return out

    def name_like(self, head: str) -> bool:
        """Whether `head` reads as a name: capitalized, and no word of it
        one the rows translate more often than they keep."""
        return head[:1].isupper() and all(self.kept[engine_fold(word)] >= 0
                                          for word in WORD.findall(head))

    def one(self, piece: str) -> tuple[str, str]:
        """A piece's draft and how it was found: form, pattern or open."""
        counter = self.forms.get(engine_fold(piece))
        if counter:
            best, count = min(counter.items(), key=lambda kv: (-kv[1], kv[0]))
            if count >= TEMPLATE_SHARE * sum(counter.values()):
                return best, 'form'
        from tools.terms import glossary
        term = self.terms.get(glossary.fold(piece))
        if term is not None:
            return term, 'form'
        for joint, head, tail in self.splits(piece):
            template = self.templates.get((joint, engine_fold(tail)))
            if template is not None and self.name_like(head):
                return template.replace('{X}', head), 'pattern'
        return piece, 'open'

    def draft(self, english: str) -> Draft:
        out: list[str] = []
        left: list[str] = []
        patterned: list[str] = []
        named: list[str] = []
        for number, part in enumerate(parts(english)):
            spanish, how = self.one(part)
            if how == 'open' and number == 0 and ': ' not in part and self.name_like(part):
                named.append(part)
                out.append(part)
                continue
            if how == 'open' and ': ' in part:
                pieces = [self.one(piece) for piece in part.split(': ')]
                spanish = ': '.join(es for es, _how in pieces)
                how = ('open' if any(h == 'open' for _es, h in pieces)
                       else 'pattern' if any(h == 'pattern' for _es, h in pieces) else 'form')
            out.append(spanish)
            if how == 'open':
                left.append(part)
            elif how == 'pattern':
                patterned.append(part)
        return Draft(cell_parts.SEP.join(out), left, patterned, named)


WORD = re.compile(r"[^\W\d_][\w'-]*")


@functools.cache
def whole(text: str) -> re.Pattern[str]:
    """`text` as whole words: "Guard" is no match inside "Guardia". Kept
    once per word: a judgment asks for tens of thousands, past `re`'s own
    cache."""
    return re.compile(r'(?<![\w-])' + re.escape(text) + r'(?![\w-])')


def word_uses(shown: Mapping[str, str]) -> tuple[Counter[str], Counter[str]]:
    """Folded English word -> how many of the rows `shown` keep it, and how
    many drop it, counted per ", " part, from each row that splits into as
    many parts in Spanish."""
    keeps: Counter[str] = Counter()
    drops: Counter[str] = Counter()
    for english, spanish in shown.items():
        mine, theirs = parts(english), parts(spanish)
        if len(mine) != len(theirs):
            continue
        for en, es in zip(mine, theirs):
            for word in set(WORD.findall(en)):
                (keeps if whole(word).search(es) else drops)[engine_fold(word)] += 1
    return keeps, drops


def term_forms(layer: str) -> dict[str, str]:
    """Folded English form -> the preferred Spanish of each term of the
    layer's scope whose Spanish starts with a capital, as a cell's part
    does (a name: "Vieja Ebonheart"); a common word's term is lower case."""
    from tools.terms import glossary
    out: dict[str, str] = {}
    for term in glossary.loaded_scope(layer).terms:
        preferred = str(term.resolved.definition['spanish']['preferred'])
        if preferred[:1].isupper():
            for form, _pattern in term.english:
                out.setdefault(glossary.fold(form), preferred)
    return out


def draft_note(draft: Draft) -> str:
    """The note a prewritten entry carries for its verifier, who replaces
    it (`PREWRITTEN_NOTE`). A first part left as it is may be real words,
    a ship's name among them, so the note leaves keeping it to the brief."""
    if not draft.open and not draft.patterned and not draft.named:
        return PREWRITTEN_NOTE + ' every part as the chain\'s rows show it'
    said = []
    if draft.named:
        said.append('first part left English, a name if the brief keeps it, else to '
                    'translate: ' + '; '.join(map(repr, draft.named)))
    if draft.patterned:
        said.append('by a pattern of the rows: ' + '; '.join(map(repr, draft.patterned)))
    if draft.open:
        said.append('left English, to translate or keep: ' + '; '.join(map(repr, draft.open)))
    return PREWRITTEN_NOTE + ' ' + '. '.join(said)


def prewrite(chain: Chain, chunks: Sequence[Path], force: bool = False) -> int:
    """Write each chunk's `.out.json` from `Drafter`; refuse to replace an
    existing one without `force`, since it may hold a writer's work."""
    drafter = Drafter(shown_rows(chain, chain.rows()), term_forms(chain.layer))
    for chunk in chunks:
        out = chunk.with_name(chunk.name.replace('.json', '.out.json'))
        if out.exists() and not force:
            print(f'cells: {out} exists; pass --force to replace it', file=sys.stderr)
            return 1
    for chunk in chunks:
        items = json.loads(chunk.read_text(encoding='utf-8'))
        entries: list[dict[str, Any]] = []
        whole = 0
        for item in items:
            if not isinstance(item, dict) or item.get('type') != CELLS_TYPE:
                print(f'cells: {chunk}: {item.get("type") if isinstance(item, dict) else item!r} '
                      'is no cells item', file=sys.stderr)
                return 1
            draft = drafter.draft(str(item['en']))
            whole += not draft.open
            entries.append({'type': CELLS_TYPE, 'id': item['id'], 'field': FIELD,
                            'es_new': draft.spanish, 'note': draft_note(draft),
                            'meta': item['meta']})
        out = chunk.with_name(chunk.name.replace('.json', '.out.json'))
        out.write_text(json.dumps(entries, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print(f'cells: {out}: {whole} of {len(entries)} drafted whole')
    return 0


# --- apply ------------------------------------------------------------------------

@dataclass
class Answer:
    """One item judged: the cell and its Spanish, or why neither. An
    answer equal to the English carries the `cell-names-kept` note it
    writes, or None for one that waits on the owner (`HELD_NOTE`)."""
    problems: list[str] = field(default_factory=list)
    english: str = ''
    spanish: str = ''
    kept: str | None = None


def answer_of(item: Any, chain: Chain) -> Answer:
    if not isinstance(item, dict):
        return Answer(['an item must be an object'])
    meta = item.get('meta') if isinstance(item.get('meta'), dict) else {}
    english = str(meta.get('english') or item.get('id') or '')
    if str(item.get('id') or english) != english:
        return Answer([f'id {item.get("id")!r} and meta.english {english!r} differ'])
    if english not in chain.own:
        return Answer([f'{english!r} names no cell {chain.layer}\'s English mod adds now '
                       '(id and meta.english must be the extracted ones; copy the input meta)'])
    es = item.get('es_new')
    if not isinstance(es, str) or not es.strip():
        return Answer(['es_new is empty'], english)
    from tools.checks import typography
    # An answer equal to the English writes no row, so nothing shows it.
    problems = [] if es == english else [
        *cell_names.value_problems(Row(english, es, '')),
        *(p.line() for p in typography.problems_of(typography.Text(f'Cell:{es}', FIELD, es, None),
                                                   typography.calque_rows(chain.layer)))]
    if item.get('rationale'):
        problems.append('a cell-names row has no note: put the reason in `note` for this run, '
                        'or drop `rationale`')
    kept: str | None = None
    note = str(item.get('note') or '').strip()
    low = note.lower()
    if low.startswith(PREWRITTEN_NOTE):
        problems.append(f'the note is still the prewrite\'s ("{PREWRITTEN_NOTE} ..."): check '
                        'the draft and write your own note, or none')
    if es == english and not low.startswith(HELD_NOTE):
        kept = note[len(KEPT_NOTE):].strip() if low.startswith(KEPT_NOTE) else ''
        if not kept:
            problems.append(f'an answer that keeps the English says why in a note starting '
                            f'"{KEPT_NOTE} <why>", or "{HELD_NOTE} <question>" while it waits '
                            'on the owner')
        elif any(c in kept for c in '\t\r\n'):
            problems.append('a kept note holds no tab and no line break')
    return Answer(problems, english, es, kept)


def english_left(chain: Chain, rows: Sequence[Row],
                 answers: Mapping[str, Answer]) -> dict[str, list[str]]:
    """English cell -> the English words its answer keeps past its first
    part: a word of the cell's English that at least TEMPLATE_MIN of the
    chain's parts (`rows` for the layer's) drop and none keeps, which the
    Spanish dictionary does not know ("Lower" in "Robed Warden, Cubierta
    Lower"; "General" is Spanish too). The first part is left out, as it
    is where a kept name stands. A held answer waits, so it is not judged.
    Raises ValueError when hunspell cannot answer."""
    keeps, drops = word_uses(shown_rows(chain, rows))
    translated = {word for word, count in drops.items() if count >= TEMPLATE_MIN
                  and not keeps[word]}
    found: dict[str, list[str]] = {}
    for english, answer in answers.items():
        if answer.spanish == english and answer.kept is None:
            continue
        tail = parts(answer.spanish)[1:]
        words = [word for part in parts(english)[1:] for word in WORD.findall(part)
                 if engine_fold(word) in translated
                 and any(whole(word).search(piece) for piece in tail)]
        if words:
            found[english] = list(dict.fromkeys(words))
    if not found:
        return {}
    from tools.checks import spell
    try:
        unknown = spell.ask(sorted({word for words in found.values() for word in words}))
    except (OSError, subprocess.CalledProcessError) as error:
        raise ValueError(f'hunspell, which judges a kept English word, failed: {error} '
                         '(run in the dev shell)') from error
    return {english: kept for english, words in found.items()
            if (kept := [word for word in words if word in unknown])}


def lasting_lines(chain: Chain, rows: Sequence[Row]) -> list[Problem]:
    return cell_names.mod_lasting(rows, chain.keys, chain.held, chain.masters_shown,
                                  list(chain.donated.values()))


def parts_judged(chain: Chain, rows: Sequence[Row], answered: Collection[str]) -> cell_parts.Judgment:
    """The part rule on the parts of the `answered` cells, among the
    ancestors' cells and those of the layer with a row or an answer."""
    shown = shown_rows(chain, rows)
    keyed = {row.english for row in rows} | set(answered)
    cells = [cell_parts.Cell(owner, name, shown.get(name, name)) for owner, name in chain.names
             if owner != chain.layer or name in keyed]
    touched = {engine_fold(part) for name in answered for part in parts(name)}
    return cell_parts.judge(cells, chain.layer, chain.kept, touched)


def judge(items: list[Any], chain: Chain, args: argparse.Namespace,
          staged: bool = False) -> tuple[int, bool]:
    """Judge a batch of `cells` items against the layer's table and, unless a
    dry run, write the table and the `cell-names-kept` file; the exit code
    and whether it wrote. An English answer keeps its cell in the kept file
    with its note, save one that waits (`HELD_NOTE`); a Spanish one, or a
    held one, drops its cell's kept row.

    A `staged` dry run judges against the rows the staged batches before it
    would leave (`Chain.staged`) and, when it passes, leaves its own there:
    a run's batches are judged against each other, in order, as a real
    apply of them one by one would judge them (TOOL-0694)."""
    name = chain.path.name
    if staged and chain.staged is not None:
        before, kept_now = chain.staged[0], dict(chain.staged[1])
    else:
        try:
            before = chain.rows()
            kept = chain.kept_cells()
        except cell_table.Refused as refused:
            for line in refused.lines:
                print(f'batch: FAIL {line}', file=sys.stderr)
            return 1, False
        except ValueError as error:
            print(f'batch: FAIL {error}', file=sys.stderr)
            return 1, False
        kept_now = {row.values[0]: row.note for row in kept.rows.values()}
    table = {row.english: row.spanish for row in before}
    failed = 0
    answered: dict[str, Answer] = {}
    for item in items:
        answer = answer_of(item, chain)
        where = f"{CELLS_TYPE}:{item.get('id') if isinstance(item, dict) else item!r}"
        if answer.english in answered:
            answer.problems.append('a second item of the cell')
        if answer.problems:
            failed += 1
            for problem in answer.problems:
                print(f'batch: FAIL {where}: {problem}', file=sys.stderr)
            if not args.force or not answer.spanish or not answer.english:
                continue
        answered[answer.english] = answer
    try:
        left = english_left(chain, before, answered)
    except ValueError as error:
        print(f'batch: FAIL {error}', file=sys.stderr)
        return 1, False
    for english, words in left.items():
        failed += 1
        print(f'batch: FAIL {CELLS_TYPE}:{english!r}: {", ".join(map(repr, words))} stays English '
              'past the first part, where the chain\'s rows always translate it',
              file=sys.stderr)
        if not args.force:
            del answered[english]
    edits: dict[str, str | None] = {}
    kept_edits: dict[str, str | None] = {}
    spelled = {engine_fold(cell): cell for cell in kept_now}
    for english, answer in answered.items():
        target = None if answer.spanish == english else answer.spanish
        if table.get(english) != target:
            edits[english] = target
        held_as = spelled.get(engine_fold(english))
        keep = answer.kept if answer.spanish == english else None
        if (kept_now[held_as] if held_as is not None else None) != keep:
            kept_edits[english] = keep
    changing = set(edits) | set(kept_edits)
    noops = len(answered) - len(changing)
    after = dict(table)
    for english, spanish in edits.items():
        if spanish is None:
            after.pop(english, None)
        else:
            after[english] = spanish
    rows = [Row(english, after[english], f'{name}:{english}') for english in sorted(after)]
    labelled = [Row(row.english, row.spanish, f'{name}:{row.english}') for row in before]
    had = {problem.line() for problem in lasting_lines(chain, labelled)}
    found = [p for p in lasting_lines(chain, rows) if p.line() not in had]
    judged = parts_judged(chain, rows, {english: a.spanish for english, a in answered.items()})
    for problem in [*found, *judged.problems]:
        failed += 1
        print(f'batch: FAIL {problem.line()}', file=sys.stderr)
    unpaired = [cell for cell in judged.unpaired if cell in answered]
    if unpaired:
        print(f'cells: {len(unpaired)} answers split otherwise than their English, their parts '
              'not judged: ' + '; '.join(map(repr, unpaired)))
    gone = sum(1 for english in edits if english in table)
    added = sum(1 for spanish in edits.values() if spanish is not None)
    for english, spanish in edits.items():
        if english in table:
            print(f'{name}: - {english}\t{table[english]}')
        if spanish is not None:
            print(f'{name}: + {english}\t{spanish}')
    kept_file = chain.layout.place(chain.layer, KEPT_PART).name
    kept_after = dict(kept_now)
    for english, note in kept_edits.items():
        held_as = spelled.get(engine_fold(english))
        if held_as is not None:
            print(f'{kept_file}: - {held_as}\t{kept_after.pop(held_as)}')
        if note is not None:
            kept_after[english] = note
            print(f'{kept_file}: + {english}\t{note}')
    if kept_edits:
        print(f'{kept_file} -{sum(1 for e in kept_edits if engine_fold(e) in spelled)} '
              f'+{sum(1 for n in kept_edits.values() if n is not None)} rows')
    counts = f'{name} -{gone} +{added} rows'
    if failed and not args.force:
        print(f'batch apply: {failed} items fail; nothing written', file=sys.stderr)
        return 1, False
    if args.dry_run:
        if staged:
            chain.staged = (rows, kept_after)
        # tools/runs/run_loop.py#DRY_LINE reads this line's shape.
        print(f'batch apply: {len(changing)} items would change, {noops} no-ops, {failed} '
              f'warnings, {counts} (dry run)')
        return 0, False
    if edits:
        write_table(chain, rows)
    if kept_edits:
        write_kept(chain, kept_after)
    print(f'batch apply: {len(changing)} cells in the table of {chain.layer}, {noops} no-ops, '
          f'{failed} warnings, {counts}')
    return 0, bool(changing)


def header(chain: Chain) -> list[str]:
    """The comment a new table starts with, as Firemoth's does."""
    overlay = Path(chain.layout.content(chain.layer)[0]).stem
    mod = chain.layout.layer(chain.layer).mod
    return ['# The Spanish names of the interiors, named exteriors and regions',
            f'# {mod} adds and no master or ancestor names, which the pack writes',
            f'# to `{overlay}.cel` (tools/tree/cell_names.py#mod_lasting, TOOL-0635):',
            '# english<TAB>spanish, sorted by the English. `batch apply` of a',
            '# `cells` batch writes it (tools/mods/cells.py).']


def write_table(chain: Chain, rows: Sequence[Row]) -> None:
    """The table with `rows`, its leading comment kept (or `header` for a
    new one). A comment after a row has no place to go, so it refuses."""
    path = chain.path
    comments: list[str] = []
    if path.exists():
        lines = path.read_text(encoding='utf-8').splitlines()
        lead = 0
        while lead < len(lines) and lines[lead].startswith(cell_table.COMMENT):
            lead += 1
        if any(line.startswith(cell_table.COMMENT) for line in lines[lead:]):
            raise ValueError(f'{path}: a comment after a row; move it to the top first')
        comments = lines[:lead]
    else:
        comments = header(chain)
        path.parent.mkdir(parents=True, exist_ok=True)
    body = [f'{row.english}\t{row.spanish}' for row in sorted(rows, key=lambda r: r.english)]
    path.write_text(''.join(line + '\n' for line in [*comments, *body]), encoding='utf-8')


def write_kept(chain: Chain, rows: Mapping[str, str]) -> None:
    """The layer's `cell-names-kept` file with `rows` (cell -> note),
    sorted by the cell, its leading comment kept (a new file's says what
    it is and names the columns); with no row, no file."""
    path = chain.layout.place(chain.layer, KEPT_PART)
    if not rows:
        path.unlink(missing_ok=True)
        return
    comments = ['# The cells of this layer that keep their English name, each with why',
                '# (tools/mods/cells.py#kept_problems). `batch apply` of a `cells`',
                "# batch writes it from each English answer's note.",
                '# ' + '\t'.join(KEPT_COLUMNS)]
    if path.exists():
        lines = path.read_text(encoding='utf-8').splitlines()
        lead = 0
        while lead < len(lines) and lines[lead].lstrip().startswith('#'):
            lead += 1
        comments = lines[:lead] or comments
    path.parent.mkdir(parents=True, exist_ok=True)
    body = [f'{cell}\t{rows[cell]}' for cell in sorted(rows)]
    path.write_text(''.join(line + '\n' for line in [*comments, *body]), encoding='utf-8')


# --- the cell rows a name relates to ------------------------------------------------

# Words that relate a name to no cell on their own.
ROW_STOP: frozenset[str] = frozenset(
    {'a', 'an', 'and', 'at', 'for', 'in', 'key', 'keys', 'of', 'on', 'the', 'to', 'with'})
# A word relates a name to the cells that hold it only when at most this
# many cells of the rows hold it.
ROW_RARE = 30
# The most cell rows one item lists, and the most cells one record's
# placements add.
ROW_MOST = 10
PLACED_MOST = 3
ROW_WORD = re.compile(r"[A-Za-z][A-Za-z'\-]+")


def row_words(text: str) -> set[str]:
    """The lowercased words of `text` that may relate it to a cell: three
    letters or more, no ROW_STOP, a possessive's "'s" dropped."""
    out: set[str] = set()
    for word in ROW_WORD.findall(text):
        word = re.sub(r"'s$|'$", '', word).lower()
        if len(word) >= 3 and word not in ROW_STOP:
            out.add(word)
    return out


class CellRows:
    """The cells a mod layer's name item relates to, each with the name the
    chain shows for it (TOOL-0695): the cells a key's locks open, or the
    cell of the lock when its door leads nowhere, the cell where the
    lock sits, the cells whose name shares the item's rarest words (ROW_RARE),
    and the cells where its records are placed (PLACED_MOST each). A key,
    banner or note then follows its cell's Spanish name. A cell shows its
    row (`shown`, the chain's rows as `shown_rows` gives them), else its
    `kept` row's English with that row's note, else no Spanish and why.
    Locks and placements come from the layer's English mod (`mod`); the
    words, from the cells with a row or a kept row."""

    def __init__(self, shown: Mapping[str, str], kept: Mapping[str, str],
                 own: Collection[str], mod: Iterable[Record]) -> None:
        self.shown = shown
        self.kept = kept
        self.own = own
        # Folded record id -> the first PLACED_MOST cells it is placed in,
        # in record order. A mod places a million references of a few
        # thousand ids, so each id is folded once and a list stops growing.
        self.placed: dict[str, list[str]] = {}
        # Folded key id -> (cell of the lock, the cell its door leads to).
        self.locks: dict[str, list[tuple[str, str]]] = {}
        folded: dict[str, str] = {}
        for rec in mod:
            name = str(rec.get('name') or '') if rec.get('type') == 'Cell' else ''
            if not name:
                continue
            for ref in rec.get('references') or ():
                raw = str(ref.get('id') or '')
                rid = folded.get(raw)
                if rid is None:
                    rid = folded[raw] = engine_fold(raw)
                cells = self.placed.get(rid)
                if cells is None:
                    self.placed[rid] = [name]
                elif len(cells) < PLACED_MOST and name not in cells:
                    cells.append(name)
                if ref.get('key'):
                    dest = (ref.get('destination') or {}).get('cell') or ''
                    self.locks.setdefault(engine_fold(str(ref['key'])), []).append(
                        (name, str(dest)))
        self.count: Counter[str] = Counter()
        self.by_word: dict[str, list[str]] = {}
        for cell in [*shown, *(cell for cell in kept if cell not in shown)]:
            for word in row_words(cell):
                self.count[word] += 1
                self.by_word.setdefault(word, []).append(cell)

    def row(self, cell: str, why: str) -> dict[str, Any]:
        if cell in self.shown:
            return {'cell': cell, 'es': self.shown[cell], 'why': why}
        if cell in self.kept:
            return {'cell': cell, 'es': cell, 'why': why, 'kept': self.kept[cell]}
        return {'cell': cell, 'es': None, 'why': why,
                'note': 'own cell, no row' if cell in self.own else 'no row in the chain'}

    def of(self, english: str, ids: Iterable[str]) -> list[dict[str, Any]]:
        """The rows of the item whose English is `english` and whose records
        have the ids `ids`, at most ROW_MOST, in the class doc's order."""
        ids = [engine_fold(rid) for rid in ids]
        found: dict[str, dict[str, Any]] = {}

        def add(cell: str, why: str) -> None:
            if cell and cell not in found and len(found) < ROW_MOST:
                found[cell] = self.row(cell, why)
        for rid in ids:
            for cell, dest in self.locks.get(rid, ()):
                add(dest or cell, 'opens' if dest else 'opens a lock in')
                add(cell, 'lock is in')
        rare = {word for word in row_words(english) if 0 < self.count[word] <= ROW_RARE}
        score: Counter[str] = Counter()
        for word in rare:
            for cell in self.by_word[word]:
                score[cell] += 1
        if score:
            best = max(score.values())
            for cell, shared in sorted(score.items(), key=lambda pair: (-pair[1], pair[0])):
                if shared == best:
                    add(cell, 'shares ' + ', '.join(sorted(rare & row_words(cell))))
        for rid in ids:
            for cell in self.placed.get(rid, ()):
                add(cell, 'placed in')
        return list(found.values())


def cell_rows(layout: Tree, layer: str, mod: Sequence[Record],
              below: Iterable[Sequence[Record]]) -> CellRows:
    """The `CellRows` of a mod layer as its build shows them: every table
    of its ancestry with its own last (`shown_rows`), its kept rows, and
    its own cells, those its English mod `mod` names and no file of
    `below` (the masters' dumps and the ancestors' English mods, which
    the batch has loaded already) names. Reads no record file."""
    shown: dict[str, str] = {}
    for item in layout.ancestry(layer):
        shown.update((row.english, row.spanish) for row in cell_table.layer_rows(item.id))
    kept = {row.values[0]: row.note for row in read_kept(layout, layer).rows.values()}
    taken: set[str] = set()
    for records in below:
        taken.update(cell_names.cells(records).named())
        taken.update(cell_names.unnamed_names(records))
    return CellRows(shown, kept, {cell.english for cell in own_cells(mod, taken)}, mod)


def is_cells(items: Sequence[Any]) -> bool | None:
    """True for a batch of `cells` items, False for one with none, None for
    a mix, which no one batch may be: they write different files."""
    kinds = {isinstance(item, dict) and item.get('type') == CELLS_TYPE for item in items}
    return None if len(kinds) > 1 else (kinds == {True})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    sub = parser.add_subparsers(dest='command', required=True)
    pre = sub.add_parser('prewrite', help="draft each chunk's .out.json from the chain's rows")
    pre.add_argument('chunks', nargs='+', type=Path)
    pre.add_argument('--layer', required=True)
    pre.add_argument('--force', action='store_true', help='replace an existing .out.json')
    args = parser.parse_args(argv)
    layout = tree()
    try:
        chain = load_chain(layout, args.layer)
        return prewrite(chain, args.chunks, args.force)
    except (ValueError, OSError) as error:
        print(f'cells: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
