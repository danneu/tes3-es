#!/usr/bin/env python3
"""The cell-names table: the name the player sees for each cell, by its English name.

Usage:
    python3 -m tools.tree.cell_names check [--layer <id>]

OpenMW shows a cell's name through a `<plugin>.cel` file beside the plugin:
`key<TAB>value`, the key matched exactly and case-sensitively against the
cell's own name, the value shown in its place (research/2/F1, F7). The
layer's `cell-names` part (tools/layout.py#PARTS) is the tracked source of
those rows: UTF-8, LF, no BOM, one `english<TAB>spanish` row per cell, a
line starting with `#` a comment, no header, rows sorted by the English name
in code point order. It holds the interiors, named exteriors and regions of
the English masters, and the default exterior name, whose shown name
differs from the English, and nothing else (plan/261112-1733/D4,
plan/261112-2155/D5). A mod layer's own table holds the interiors, named
exteriors and regions its English mod adds and no master spells
(`mod_lasting`, plan/261113-0007/D3, D4, TOOL-0635). The records keep
every English name (DEC-0634).
This module owns the table's rules and checks them.
The rows and their reader live in tools/tree/cell_table.py, which reads
nothing but the table, so tools/tree/cel_files.py and the checks beside
`align` can use them without the English dumps this gate reads
(plan/261112-1826/D5, plan/261112-1915/D1).

`check` is the gate, on the root layer or a mod layer (`mod_main`, which
reads the layer's pinned English mod; a mod layer with no table has only
its cells' parts judged).
One line per problem, the root layer's rules first:

  format      the file is not UTF-8, starts with a BOM, has a CR LF line
              end, or a row is not exactly two non-empty fields (I0);
  key         a key is not exactly the name the last master record gives an
              interior, a named exterior or a region, nor the last master's
              `sDefaultCellname` (I1);
  spelling    the masters spell a cell name, or a named travel destination,
              two ways: the engine keys on one spelling only (I1);
  repeat      a key repeats, case folded (I2);
  value       a value is the key itself, holds a CR, has a space at an end,
              or has a character Windows-1252 cannot encode (I3);
  order       a row sorts before the row above it (I4);
  shown       two cells or regions would show the same name, case folded (I5);
  part        an English part of the layer's cell names shows two Spanish
              parts, or one its ancestors do not show while they show the
              part (tools/tree/cell_parts.py);
  stale       a `cell-parts-keep` row excuses no part.

A cell whose shown name splits into another number of parts than its
English is not judged by `part`; a line counts those.

A mod layer's table keeps `format`, `repeat`, `value` and `order`; its
`key` is a name the mod's last record gives an interior, a named exterior
or a region that no master spells and no other layer's table keys, and
no test or holding cell; its `shown` is a value that a master's cell, an
unrenamed name of the mod, another row or a key of the layer already
shows (`mod_lasting`). A mod layer also fails on:

  hold        a door, travel line, AI package, line or script of its
              English mod reaches a holding cell (`TR_HOLD_`), save a
              script its `hold-keep` file pins (tools/mods/cells.py#hold_problems);
  donor       a row says what a donor layer's row gives without it
              (tools/tree/cell_table.py#repeated);
  stale       a `hold-keep` row pins no such script, or a `cell-names-kept`
              row names a cell gone or one with a row (tools/mods/cells.py#kept_problems).

Summary:
    cell-names: N problems, R rows
Exit 1 on any problem.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

from tools.layout import Tree, tree
from tools.tree import cell_parts, cell_table
from tools.tree import english as english_dumps
# The table's rows and reader live in a module that reads nothing else, so
# the build and the checks beside `align` can use them (plan/261112-1915/D1).
from tools.tree.cell_table import PART, Problem, Row, parse  # noqa: F401

ENCODING = "cp1252"

Record = dict[str, Any]
Grid = tuple[int, int]


# --- the masters' cells -------------------------------------------------------

def deleted(rec: Record) -> bool:
    return "DELETED" in str(rec.get("flags", ""))


def is_interior(rec: Record) -> bool:
    return "IS_INTERIOR" in str((rec.get("data") or {}).get("flags", ""))


@dataclass
class Cells:
    """The cells after one load order: interiors by folded name, each with
    the spelling of its last record; exteriors by grid, each with its last
    record's name ("" for an unnamed one)."""
    interiors: dict[str, str] = field(default_factory=dict)
    exteriors: dict[Grid, str] = field(default_factory=dict)

    def named(self) -> dict[str, str]:
        """Folded name -> spelling of every interior and named exterior."""
        out = {name.lower(): name for name in self.exteriors.values() if name}
        out.update(self.interiors)
        return out


def cells(records: Iterable[Record]) -> Cells:
    """The cells `records` leave, in load order: a later record of a cell
    replaces its name, as the engine's store does
    (references/openmw/apps/openmw/mwworld/store.cpp#Store<ESM::Cell>::load)."""
    out = Cells()
    for rec in records:
        if rec.get("type") != "Cell":
            continue
        name = str(rec.get("name") or "")
        if is_interior(rec):
            if deleted(rec):
                out.interiors.pop(name.lower(), None)
            else:
                out.interiors[name.lower()] = name
        else:
            grid = (rec.get("data") or {}).get("grid") or [0, 0]
            out.exteriors[(int(grid[0]), int(grid[1]))] = name
    return out


def shown(layer: str | None, english: Sequence[str] | None = None) -> list[str]:
    """Every name the game shows for a cell of the layer's masters
    (`tools/tree/cell_table.py#shown_names`), from the English dumps
    `english` in load order (default: the layer's masters). With the
    default, a mod layer adds the cells of its pinned English mod, which
    load last, so its own rows show too (plan/261113-0007/D12)."""
    layout = tree()
    paths = english if english is not None else [
        str(layout.english(master)) for master in layout.masters(layer)]
    records = [rec for path in paths for rec in english_dumps.load(path)]
    item = layout.layer(layer)
    if english is None and item.mod is not None:
        from tools.mods import source as mod_source
        records += mod_source.load(layout, item.id, world=False).records
    return cell_table.shown_names(layer, cells(records).named().values())


def spellings(records: Iterable[Record], names: set[str]) -> dict[str, set[str]]:
    """Folded name -> every spelling the records give it, for the folded
    `names`: each live Cell record's name and each travel destination's
    cell. The travel window keys an interior destination on the NPC
    record's own spelling (references/openmw/apps/openmw/mwgui/travelwindow.cpp)."""
    out: dict[str, set[str]] = {}
    for rec in records:
        found: list[str] = []
        if rec.get("type") == "Cell" and not deleted(rec):
            found.append(str(rec.get("name") or ""))
        for dest in rec.get("travel_destinations") or []:
            if isinstance(dest, dict):
                found.append(str(dest.get("cell") or ""))
        for name in found:
            if name and name.lower() in names:
                out.setdefault(name.lower(), set()).add(name)
    return out


def unnamed_names(records: Iterable[Record]) -> dict[str, str]:
    """Folded name -> spelling of each name the engine shows for an unnamed
    exterior, after `records` in load order: the last record's name of each
    Region, and the last `sDefaultCellname` (research/2 D3, F1). A `.cel`
    row renames them as it renames a cell (plan/261112-2155/D5)."""
    regions: dict[str, str] = {}
    default = ""
    for rec in records:
        kind, rid = rec.get("type"), str(rec.get("id") or "").lower()
        if kind == "Region" and rid:
            if deleted(rec):
                regions.pop(rid, None)
            else:
                regions[rid] = str(rec.get("name") or "")
        elif kind == "GameSetting" and rid == "sdefaultcellname":
            default = str((rec.get("value") or {}).get("data") or "")
    names = [*regions.values(), default]
    return {name.lower(): name for name in names if name}


# --- the rules ------------------------------------------------------------------

def lasting(rows: Sequence[Row], english: Sequence[Record]) -> list[Problem]:
    """I1 to I5: the table against the English masters' records, in load
    order."""
    problems: list[Problem] = []
    named = {**unnamed_names(english), **cells(english).named()}
    exact = set(named.values())
    for low, found in sorted(spellings(english, set(named)).items()):
        if len(found) > 1:
            problems.append(Problem("spelling", repr(named[low]),
                                    f"the masters spell it {sorted(found)}; a .cel row "
                                    "matches one spelling only"))
    for row in rows:
        if row.english not in exact:
            spelled = named.get(row.english.lower())
            problems.append(Problem("key", row.where, (
                f"{row.english!r} is spelled {spelled!r} by the last master record"
                if spelled is not None else
                f"{row.english!r} names no interior, named exterior, region or "
                "default name of the masters")))
    problems += row_problems(rows)
    by_key ={row.english: row for row in reversed(rows)}
    shown: dict[str, list[str]] = {}
    for low in sorted(named):
        spelled = named[low]
        hit = by_key.get(spelled)
        shown.setdefault((hit.spanish if hit else spelled).lower(), []).append(spelled)
    for name, owners in sorted(shown.items()):
        if len(owners) > 1:
            hits = [by_key[o].where for o in owners if o in by_key]
            problems.append(Problem("shown", hits[0] if hits else repr(name),
                                    f"{owners} would all show {name!r}"))
    return problems


def row_problems(rows: Sequence[Row]) -> list[Problem]:
    """I2 to I4, which every layer's table keeps alike: no repeated key, a
    value the engine can show, rows in order."""
    problems: list[Problem] = []
    first: dict[str, Row] = {}
    for row in rows:
        seen = first.setdefault(row.english.lower(), row)
        if seen is not row:
            problems.append(Problem("repeat", row.where,
                                    f"{row.english!r} already has a row at {seen.where}"))
    for row in rows:
        problems += [Problem("value", row.where, detail) for detail in value_problems(row)]
    for before, row in zip(rows, rows[1:]):
        if row.english < before.english:
            problems.append(Problem("order", row.where,
                                    f"{row.english!r} sorts before {before.english!r}"))
    return problems


def mod_names(mod: Sequence[Record]) -> dict[str, str]:
    """Folded name -> spelling of each interior, named exterior and Region
    the English mod's records leave, each by the mod's last record of it."""
    regions: dict[str, str] = {}
    for rec in mod:
        rid = str(rec.get("id") or "").lower()
        if rec.get("type") == "Region" and rid:
            if deleted(rec):
                regions.pop(rid, None)
            else:
                regions[rid] = str(rec.get("name") or "")
    out = {name.lower(): name for name in regions.values() if name}
    out.update(cells(mod).named())
    return out


@dataclass(frozen=True)
class Keys:
    """What a mod layer's table keys are held to, read from the records
    once: the masters' names (folded -> spelled) and the names the mod adds
    that no master spells. A cell batch judges each chunk against the same
    records (tools/mods/cells.py#Chain), so it reads them once."""
    masters: dict[str, str]
    named: dict[str, str]

    @classmethod
    def of(cls, english: Sequence[Record], mod: Sequence[Record]) -> Keys:
        masters = {**unnamed_names(english), **cells(english).named()}
        return cls(masters, {low: name for low, name in mod_names(mod).items()
                             if low not in masters})


def mod_lasting(rows: Sequence[Row], keys_of: Keys, held: dict[str, str],
                masters_shown: Sequence[str], given: Sequence[Row] = ()) -> list[Problem]:
    """A mod layer's table (plan/261113-0007/D3, D4): each key is exactly a
    name its English mod `mod` gives an interior, a named exterior or a
    Region and no master spells, folded: core's `.cel` loads first and wins
    a master's key, so such a row never shows. A key another layer's table
    holds (`held`, folded key -> layer) is refused too, unless no player
    loads both layers (tools/layout.py#Tree.apart). No value may show
    as a name the game already shows: a master's cell, region or default
    name with the ancestry's rows applied (`masters_shown`), a name of the
    mod no row renames, another row's value or a key of the layer. The rows
    donors give the layer (`given`, tools/tree/cell_table.py#donated) show
    too, so they are held to that last rule; their own gate holds them to
    the others. I2 to I4 are core's (`row_problems`)."""
    problems: list[Problem] = []
    masters, named = keys_of.masters, keys_of.named
    exact = set(named.values())
    from tools.mods.cells import no_row
    for row in rows:
        low = row.english.lower()
        if no_row(low):
            problems.append(Problem("key", row.where, (
                f"{row.english!r} is a test or holding cell, which no player enters: it "
                "takes no row (tools/mods/cells.py#no_row)")))
        elif low in masters:
            problems.append(Problem("key", row.where, (
                f"{row.english!r} is the masters' {masters[low]!r}: core's .cel loads first "
                "and wins its key, so the row never shows")))
        elif row.english not in exact:
            spelled = named.get(low)
            problems.append(Problem("key", row.where, (
                f"{row.english!r} is spelled {spelled!r} by the mod's last record"
                if spelled is not None else
                f"{row.english!r} names no interior, named exterior or region the mod adds")))
        elif low in held:
            problems.append(Problem("key", row.where,
                                    f"{row.english!r} is a key of layer {held[low]}'s table"))
    problems += row_problems(rows)
    keys = {row.english for row in rows}
    rows = [*rows, *(row for row in given if row.english not in keys)]
    keys = {row.english for row in rows}
    taken: dict[str, str] = {}
    for name in masters_shown:
        taken.setdefault(name.lower(), f"the name a master's cell shows, {name!r}")
    for name in sorted(exact - keys):
        taken.setdefault(name.lower(), f"the mod's {name!r}, which no row renames")
    for key in sorted(keys):
        taken.setdefault(key.lower(), f"the key {key!r}")
    for row in rows:
        clash = taken.get(row.spanish.lower())
        if clash is not None and clash != f"the key {row.english!r}":
            problems.append(Problem("shown", row.where, f"{row.spanish!r} is also {clash}"))
        taken.setdefault(row.spanish.lower(), f"the value at {row.where}")
    return problems


def value_problems(row: Row) -> list[str]:
    """What the engine cannot show as written, or need not (I3)."""
    value = row.spanish
    out: list[str] = []
    if value == row.english:
        out.append(f"{value!r} is its key: a cell that keeps its name has no row")
    if "\r" in value or "\t" in value or "\n" in value:
        out.append(f"{value!r} holds a tab, CR or LF")
    if value != value.strip():
        out.append(f"{value!r} has a space at an end")
    try:
        value.encode(ENCODING)
    except UnicodeEncodeError as error:
        out.append(f"{value!r} holds {value[error.start]!r}, which Windows-1252 cannot encode")
    return out


# --- the gate -----------------------------------------------------------------------

def check(data: bytes, name: str, english: Sequence[Record]) -> tuple[list[Row], list[Problem]]:
    """The table's rows and every problem: I0, then I1 to I5."""
    rows, problems = parse(data, name)
    return rows, problems + lasting(rows, english)


def mod_main(layout: Tree, layer: str) -> int:
    """The gate on a mod layer: its own table (`mod_lasting`), when it has
    one, the part rule on the cells its English mod adds
    (tools/tree/cell_parts.py), which judges a cell with no row by its
    English name, the holding cells its records reach
    (tools/mods/cells.py#hold_problems) and its `cell-names-kept` rows
    (tools/mods/cells.py#kept_problems). A layer with no table, no keep
    row of parts or kept cells and a mod that adds no cell is judged on
    its holding cells alone, without reading the masters."""
    from tools.mods import cells as mod_cells
    from tools.mods import source as mod_source
    mod = mod_source.load(layout, layer).records
    try:
        held = mod_cells.hold_problems(mod, mod_cells.read_hold_keeps(layout, layer))
        kept = mod_cells.read_kept(layout, layer)
    except ValueError as error:
        print(f"cell-names: {error}")
        return 1
    has_table = layout.has(layer, PART)
    if not (has_table or kept.rows or layout.has(layer, cell_parts.PART) or mod_names(mod)):
        return report(held, [], cell_parts.Judgment())
    rows: list[Row] = []
    problems: list[Problem] = list(held)
    english = [rec for master in layout.masters(layer)
               for rec in english_dumps.load(layout.english(master))]
    given = cell_table.donated(layer, layout)
    if has_table:
        path = layout.path(layer, PART)
        rows, found = parse(path.read_bytes(), path.name)
        problems += found
        problems += [Problem("donor", row.where, f"{row.english!r} shows as {row.spanish!r} by "
                             f"{other.where} already: delete the row with `python3 -m "
                             "tools.mods.generate prune`")
                     for row, other in cell_table.repeated(layer, layout)]
    if rows or given:
        held_keys: dict[str, str] = {}
        for item in layout.ordered():
            if item.id != layer and layout.has(item.id, PART) \
                    and not layout.apart(layer, item.id):
                other = layout.path(item.id, PART)
                held_keys.update((row.english.lower(), item.id)
                                 for row in parse(other.read_bytes(), other.name)[0])
        parent = layout.layer(layer).parent
        keys_of = Keys.of(english, mod)
        problems += mod_lasting(rows, keys_of, held_keys,
                                cell_table.shown_names(parent, keys_of.masters.values()), given)
    names = cell_parts.chain_names(layout, layer, english, mod)
    problems += mod_cells.kept_problems(kept, [name for owner, name in names if owner == layer],
                                        [row.english for row in rows])
    return report(problems, rows, cell_parts.check(layout, layer, english, mod, names))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=("check",))
    parser.add_argument("--layer", default="", help="the layer (default: the root layer)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    if layout.layer(layer).mod is not None:
        return mod_main(layout, layer)
    if layer != layout.root_id:
        print(f"cell-names: {layer} is neither the root layer nor a mod layer",
              file=sys.stderr)
        return 2
    path = layout.path(layer, PART)
    english = [rec for master in layout.masters(layer)
               for rec in english_dumps.load(layout.english(master))]
    rows, problems = check(path.read_bytes(), path.name, english)
    return report(problems, rows, cell_parts.check(layout, layer, english))


def report(problems: list[Problem], rows: Sequence[Row], parted: cell_parts.Judgment) -> int:
    """Print every problem, the part rule's last, then the summary."""
    problems = [*problems, *parted.problems]
    for problem in problems:
        print(problem.line())
    print(f"cell-names: {len(parted.unpaired)} cells split otherwise in Spanish, "
          "their parts not judged")
    print(f"cell-names: {len(problems)} problems, {len(rows)} rows")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
