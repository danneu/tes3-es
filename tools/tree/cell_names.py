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
in code point order. It holds the interiors and named exteriors of the
English masters whose shown name differs from the English, and nothing else
(plan/261112-1733/D4). This module owns the table's format and rules: it
reads and checks it. tools/tree/cel_files.py builds the `.cel` files from
it with `parse`, apart from here because the build must not read the
English dumps this gate reads (plan/261112-1826/D5).

`check` is the gate, on the root layer. One line per problem:

  format      the file is not UTF-8, starts with a BOM, has a CR LF line
              end, or a row is not exactly two non-empty fields (I0);
  key         a key is not exactly the name the last master record gives an
              interior or a named exterior (I1);
  spelling    the masters spell a cell name, or a named travel destination,
              two ways: the engine keys on one spelling only (I1);
  repeat      a key repeats, case folded (I2);
  value       a value is the key itself, holds a CR, has a space at an end,
              or has a character Windows-1252 cannot encode (I3);
  order       a row sorts before the row above it (I4);
  shown       two cells would show the same name, case folded (I5);

and, until the cells go back to their English names (roadmap C1), the drift
test of `drift`, whose kinds that function lists. Summary:
    cell-names: N problems, R rows
Exit 1 on any problem.
"""

from __future__ import annotations

import argparse
import codecs
import os
import sys
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

from tools.layout import tree
from tools.tree import align
from tools.tree import english as english_dumps

ENCODING = "cp1252"
COMMENT = "#"
PART = "cell-names"

Record = dict[str, Any]
Grid = tuple[int, int]


@dataclass(frozen=True)
class Row:
    """One cell: its English name as the masters spell it, the name shown."""
    english: str
    spanish: str
    where: str


@dataclass(frozen=True)
class Problem:
    kind: str
    where: str
    detail: str

    def line(self) -> str:
        return f"cell-names: {self.kind} {self.where} -- {self.detail}"


def parse(data: bytes, name: str) -> tuple[list[Row], list[Problem]]:
    """The rows of the table's bytes, and each break of its format (I0).

    Its own reader: a key keeps its exact spelling, which a `.cel` key needs
    (plan/261112-1733/D2), so no field is stripped or folded.
    """
    problems: list[Problem] = []
    if data.startswith(codecs.BOM_UTF8):
        problems.append(Problem("format", f"{name}:1", "starts with a byte order mark"))
        data = data[len(codecs.BOM_UTF8):]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        return [], [*problems, Problem("format", name, f"not UTF-8 at byte {error.start}")]
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    rows: list[Row] = []
    for number, body in enumerate(lines, 1):
        where = f"{name}:{number}"
        if body.endswith("\r"):
            problems.append(Problem("format", where, "a CR LF line end"))
            body = body[:-1]
        if body.startswith(COMMENT):
            continue
        fields = body.split("\t")
        if len(fields) != 2:
            problems.append(Problem("format", where,
                                    f"{len(fields)} fields, not english<TAB>spanish"))
        elif not all(fields):
            problems.append(Problem("format", where, "an empty field"))
        else:
            rows.append(Row(fields[0], fields[1], where))
    return rows, problems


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


# --- the lasting rules ----------------------------------------------------------

def lasting(rows: Sequence[Row], english: Sequence[Record]) -> list[Problem]:
    """I1 to I5: the table against the English masters' records, in load
    order. These rules outlive the clones."""
    problems: list[Problem] = []
    named = cells(english).named()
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
                f"{row.english!r} names no interior or named exterior of the masters")))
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
    by_key = {row.english: row for row in reversed(rows)}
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


# --- the drift test, until roadmap C1 ---------------------------------------------
# Self-contained, so C1 deletes it whole: once the records carry the English
# names again, nothing derives a row and this test would fail every row
# (plan/261112-1733/D7).

def interiors(records: Iterable[Record]) -> list[Record]:
    return [rec for rec in records if rec.get("type") == "Cell" and is_interior(rec)]


def drift(rows: Sequence[Row], english: Sequence[Record],
          spanish: Sequence[Record]) -> list[Problem]:
    """I6 and I7: the table against what today's records say, `english`
    the masters' records and `spanish` the Spanish plugins', each in load
    order. Kinds:

      drift       a row whose value is not the name the records give; the
                  fix is to copy the derived value the line names (I7);
      missing     a cell the records rename that has no row;
      extra       a row the records do not derive and that is no hand row:
                  a hand row's key is an English interior the pairing leaves
                  unpaired, and its value a renamed Spanish interior no
                  other row names (plan/261112-1733/D5);
      emptied     a Spanish override empties a named exterior's name, so the
                  engine would show the region's name instead;
      two-values  a key the records show two ways, an unchanged name
                  counting as one: one row would rename them all;
      unclaimed   a renamed Spanish interior that is not the value of
                  exactly one row.

    A named exterior pairs by grid, an interior kept under its name by
    that name, and a renamed interior as
    tools/checks/cell_parity.py#pair_cells pairs it. Names are compared as
    spelled, so a change of capitals alone is a row.
    """
    from tools.checks.cell_parity import World, pair_cells
    problems: list[Problem] = []
    values: dict[str, set[str]] = {}
    en_cells, es_cells = cells(english), cells([*english, *spanish])
    for grid, name in sorted(en_cells.exteriors.items()):
        if not name:
            continue
        shown = es_cells.exteriors.get(grid, name)
        if not shown:
            problems.append(Problem("emptied", f"grid {grid[0]},{grid[1]}",
                                    f"a Spanish record empties the name {name!r}"))
            continue
        values.setdefault(name, set()).add(shown)
    en, es = World(), World()
    masters = interiors(english)
    en.load(masters)
    es.load(masters)
    es.load(interiors(spanish))
    pairs, unpaired = pair_cells(en, es)
    for pair in pairs:
        values.setdefault(en.interiors[pair.english], set()).add(es.interiors[pair.spanish])
    derived: dict[str, str] = {}
    for key, found in sorted(values.items()):
        if len(found) > 1:
            problems.append(Problem("two-values", repr(key),
                                    f"the records show it as {sorted(found)}"))
        elif found != {key}:
            derived[key] = next(iter(found))
    by_key = {row.english: row for row in reversed(rows)}
    for key, value in derived.items():
        row = by_key.get(key)
        if row is None:
            problems.append(Problem("missing", repr(key),
                                    f"no row; the records show it as {value!r}"))
        elif row.spanish != value:
            problems.append(Problem("drift", row.where,
                                    f"{key!r}: the table says {row.spanish!r}, the records "
                                    f"{value!r}; copy {value!r}"))
    renamed = {low: name for low, name in es.interiors.items() if low not in en.interiors}
    named = Counter(row.spanish.lower() for row in rows)
    taken = {value.lower() for value in derived.values()}
    for row in rows:
        if row.english in derived or len(values.get(row.english, ())) > 1:
            continue
        if row.english in values:
            reason = "the records keep this name"
        elif row.english not in unpaired:
            reason = "no unpaired English interior has this name"
        elif renamed.get(row.spanish.lower()) != row.spanish:
            reason = f"{row.spanish!r} is no renamed Spanish interior"
        elif named[row.spanish.lower()] > 1 or row.spanish.lower() in taken:
            reason = f"{row.spanish!r} is another row's value"
        else:
            continue
        problems.append(Problem("extra", row.where, f"{row.english!r}: {reason}"))
    for low, name in sorted(renamed.items()):
        if named[low] != 1:
            problems.append(Problem("unclaimed", repr(name),
                                    f"the value of {named[low]} rows, not one"))
    return problems


# --- the gate -----------------------------------------------------------------------

def check(data: bytes, name: str, english: Sequence[Record],
          spanish: Sequence[Record]) -> tuple[list[Row], list[Problem]]:
    """The table's rows and every problem: I0, then I1 to I5, then I6."""
    rows, problems = parse(data, name)
    return rows, problems + lasting(rows, english) + drift(rows, english, spanish)


def cell_files(dirs: Sequence[str]) -> list[str]:
    """The plugin files that can hold a Cell record: tools/tree/split.py
    writes each plugin's cells, with their path grids, into its one
    `NN_Cell` folder."""
    return [path for path in align.src_paths(dirs)
            if os.path.basename(os.path.dirname(path)).partition("_")[2] == "Cell"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=("check",))
    parser.add_argument("--layer", default="", help="the layer (default: the root layer)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    if layer != layout.root_id:
        # A mod layer's rows join at roadmap C2 (plan/261112-1733/OOS4).
        print(f"cell-names: {layer} is not the root layer", file=sys.stderr)
        return 2
    path = layout.path(layer, PART)
    english = [rec for master in layout.masters(layer)
               for rec in english_dumps.load(layout.english(master))]
    dirs = [str(d) for d in layout.plugin_dirs(layer)]
    spanish = [rec for file in cell_files(dirs) for rec in align.read_json(file)]
    rows, problems = check(path.read_bytes(), path.name, english, spanish)
    for problem in problems:
        print(problem.line())
    print(f"cell-names: {len(problems)} problems, {len(rows)} rows")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
