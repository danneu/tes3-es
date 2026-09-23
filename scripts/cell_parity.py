#!/usr/bin/env python3
"""Check that every Spanish cell filter covers the cells its English covers.

A dialogue cell filter (speaker_cell, Cell/NotCell ids) and a GetPCCell
literal match every cell whose name starts with them, case-insensitively
(openmw f4bec414, apps/openmw/mwdialogue/filter.cpp:196-203,
apps/openmw/mwscript/cellextensions.cpp:175); a ShowMap literal does the
same over the exterior cells that carry a name (apps/openmw/mwscript/
guiextensions.cpp:130-134). The Spanish plugins rename cells, so a Spanish
value can name a live cell (what cell_refs.py checks) and still cover other
cells than the English it replaces: "Roca del Cuervo, Mina" covered the
abandoned shaft and missed the entrance that the English "Raven Rock, Mine"
covers (DECISIONS 239, 242).

The check works on values, never on record ids: rename_topic.py gives the
infos of a renamed topic new ids, so pairing records by id leaves them out.

Cells are paired English -> Spanish from the tree itself: an exterior by its
grid; an interior by its own name when the Spanish plugins keep it, else by
the references the renamed Spanish cell carries over from the English one
(object id and position, which a rename leaves untouched). An English
interior that pairs with no Spanish cell, or ties, is reported only when a
value covers it: then the check cannot say what that value covers.

With cover(V), the Spanish names of the English cells an English value V
covers, three findings:

  spanish   a value in a live Spanish record whose Spanish cells are
            cover(V) for no English value V of the same kind (filter or
            GetPCCell, or ShowMap); reported against the nearest V;
  running   a value in an English record the Spanish plugins leave running
            (cell_refs.unreplaced), whose Spanish cells are not cover(V) of
            that same value;
  english   a value in an English record the Spanish plugins replace whose
            cover(V) no Spanish value of the same kind reproduces.

A value that covers no cell at all is cell_refs.py's to report, and is
skipped here. Exceptions: cell-parity-keep.tsv (kind, value, note), with
the kind and the value as the report prints them ("ShowMap <value>" for a
ShowMap literal).

Usage:
    cell_parity.py --en <master.json>... --src <plugin_dir>...
Prints one block per problem, then
    cell-parity: N problems, M stale (K kept)
and exits non-zero when N or M is not zero.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Iterable

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cell_refs  # noqa: E402
import keeps  # noqa: E402
import rename_cell  # noqa: E402

Record = dict[str, Any]
RefKey = tuple[str, int, int, int]
# A value and whether it is a ShowMap literal, which sees named exteriors only.
Value = tuple[bool, str]
Cells = frozenset[str]

KEEP = "cell-parity-keep.tsv"
KEEP_COLUMNS: tuple[str, ...] = ("kind", "value", "note")
KINDS: tuple[str, ...] = ("spanish", "running", "english")


def label(value: Value) -> str:
    return f"ShowMap {value[1]}" if value[0] else value[1]


def ref_keys(rec: Record) -> Counter[RefKey]:
    """The references of a cell as (object id, rounded position)."""
    out: Counter[RefKey] = Counter()
    for ref in rec.get("references") or []:
        if ref.get("deleted"):
            continue
        pos = ref.get("translation") or [0.0, 0.0, 0.0]
        out[(str(ref.get("id", "")).lower(),
             round(float(pos[0])), round(float(pos[1])), round(float(pos[2])))] += 1
    return out


@dataclass
class World:
    """The cells after one load order: interiors by name, exteriors by grid."""
    interiors: dict[str, str] = field(default_factory=dict)          # lower -> name
    refs: dict[str, Counter[RefKey]] = field(default_factory=dict)  # lower -> refs
    names: cell_refs.Names = field(default_factory=cell_refs.Names)

    def load(self, records: list[Record]) -> None:
        self.names.load(records)
        for rec in records:
            if rec.get("type") != "Cell" or not cell_refs.interior(rec):
                continue
            low = str(rec.get("name") or "").lower()
            if cell_refs.deleted(rec):
                self.interiors.pop(low, None)
                self.refs.pop(low, None)
            else:
                self.interiors[low] = str(rec.get("name") or "")
                self.refs.setdefault(low, Counter()).update(ref_keys(rec))

    def exterior(self, grid: tuple[int, int]) -> str:
        """The name the engine shows for an exterior grid."""
        name, region = self.names.exteriors[grid]
        if name:
            return name
        if region:
            return self.names.regions.get(region.lower(), region)
        return self.names.default

    def mapped(self, grid: tuple[int, int]) -> bool:
        """Whether ShowMap sees the grid: only a cell's own name counts."""
        return bool(self.names.exteriors[grid][0])


@dataclass(frozen=True)
class Pair:
    english: str   # lower case
    spanish: str   # lower case
    mapped: bool   # a named exterior, which ShowMap sees


def pair_cells(en: World, es: World) -> tuple[list[Pair], dict[str, str]]:
    """A Pair for every English cell the tree pairs, and the English
    interiors it cannot pair, with the reason.

    An exterior pairs per grid, so a name shared by several grids appears
    once per grid.
    """
    pairs: list[Pair] = []
    unpaired: dict[str, str] = {}
    for grid in sorted(en.names.exteriors):
        if grid in es.names.exteriors:
            pairs.append(Pair(en.exterior(grid).lower(), es.exterior(grid).lower(),
                              en.mapped(grid) and es.mapped(grid)))
    new = {low: es.refs.get(low, Counter()) for low in es.interiors
           if low not in en.interiors}
    claimed: dict[str, str] = {}
    for low, name in sorted(en.interiors.items()):
        if low in es.interiors:
            pairs.append(Pair(low, low, False))
            continue
        mine = en.refs.get(low, Counter())
        scored = sorted(((sum((mine & theirs).values()), cand)
                         for cand, theirs in new.items()), reverse=True)
        if not scored or scored[0][0] == 0:
            unpaired[name] = "no renamed Spanish cell shares a reference with it"
        elif len(scored) > 1 and scored[1][0] == scored[0][0]:
            unpaired[name] = (f"it shares as many references with {es.interiors[scored[0][1]]!r} "
                              f"as with {es.interiors[scored[1][1]]!r}")
        elif scored[0][1] in claimed:
            unpaired[name] = (f"{claimed[scored[0][1]]!r} already pairs with "
                              f"{es.interiors[scored[0][1]]!r}")
        else:
            claimed[scored[0][1]] = name
            pairs.append(Pair(low, scored[0][1], False))
    return pairs, unpaired


class Cover:
    """The cells a value covers, as lower-cased Spanish names."""

    def __init__(self, pairs: list[Pair], unpaired: dict[str, str], es: World) -> None:
        self.pairs = pairs
        self.unpaired = unpaired
        self.shown_as: dict[str, str] = {low: name for low, name in es.interiors.items()}
        self.all: set[str] = set(self.shown_as)
        self.map: set[str] = set()
        for grid in es.names.exteriors:
            name = es.exterior(grid)
            self.shown_as[name.lower()] = name
            self.all.add(name.lower())
            if es.mapped(grid):
                self.map.add(name.lower())

    def english(self, value: Value) -> Cells:
        """The Spanish names of the English cells `value` covers."""
        low = value[1].lower()
        return frozenset(p.spanish for p in self.pairs
                         if p.english.startswith(low) and (p.mapped or not value[0]))

    def lost(self, value: Value) -> list[str]:
        """The English interiors `value` covers that pair with no Spanish cell."""
        low = value[1].lower()
        return [] if value[0] else sorted(e for e in self.unpaired if e.lower().startswith(low))

    def runtime(self, value: Value) -> Cells:
        """The Spanish cells `value` covers at runtime."""
        low = value[1].lower()
        return frozenset(s for s in (self.map if value[0] else self.all) if s.startswith(low))

    def shown(self, cells: Iterable[str]) -> list[str]:
        return sorted(self.shown_as.get(c, c) for c in cells)


def values(corpus: dict[str, list[Record]]) -> dict[Value, list[str]]:
    """Every prefix-matched cell value in the records -> the records naming it."""
    out: dict[Value, list[str]] = {}
    for ref in cell_refs.refs(corpus):
        if ref.exact or ref.multiword:
            continue
        out.setdefault((ref.func == "showmap", ref.value), []).append(f"{ref.path}: {ref.record}")
    return out


def jaccard(a: Cells, b: Cells) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


def nearest(target: Cells, among: Iterable[Cells]) -> Cells:
    """The cell set closest to `target`; the empty set when there is none."""
    return max(among, key=lambda c: (jaccard(target, c), -len(target ^ c)), default=frozenset())


def check(masters: dict[str, list[Record]], corpus: dict[str, list[Record]],
          kept: keeps.Keeps, used: set[keeps.Key]) -> list[str]:
    """Every problem, one block of lines each; `used` collects keep rows."""
    en, es = World(), World()
    for records in masters.values():
        en.load(records)
        es.load(records)
    for records in corpus.values():
        es.load(records)
    pairs, unpaired = pair_cells(en, es)
    cover = Cover(pairs, unpaired, es)
    lines: list[str] = []

    effective = cell_refs.unreplaced(masters, {})    # the masters' own load order
    running = cell_refs.unreplaced(masters, corpus)  # what the Spanish leave alone
    left = {id(rec) for recs in running.values() for rec in recs}
    replaced = {path: [rec for rec in recs if id(rec) not in left]
                for path, recs in effective.items()}

    wanted: dict[bool, dict[Cells, list[str]]] = {False: {}, True: {}}
    for value, where in sorted(values(effective).items()):
        for name in cover.lost(value):
            lines.append(f"cell-parity: {label(value)!r} covers {name!r}, which pairs with "
                         f"no Spanish cell: {unpaired[name]} (e.g. {where[0]})")
        want = cover.english(value)
        if want:
            wanted[value[0]].setdefault(want, []).append(value[1])

    def report(kind: str, value: Value, head: str, want: Cells, got: Cells,
               where: list[str]) -> None:
        key = kept.match((kind, label(value).lower()))
        if key is not None:
            used.add(key)
            return
        block = [f"cell-parity: {kind} {label(value)!r}: {head} "
                 f"({len(where)} records, e.g. {where[0]})"]
        block += [f"  LOST   {s}" for s in cover.shown(want - got)]
        block += [f"  GAINED {s}" for s in cover.shown(got - want)]
        lines.append("\n".join(block))

    spanish = values(corpus)
    for value, where in sorted(spanish.items()):
        got = cover.runtime(value)
        if not got or got in wanted[value[0]]:
            continue
        near = nearest(got, wanted[value[0]])
        hint = f"; nearest {sorted(wanted[value[0]][near])[0]!r}" if near else ""
        report("spanish", value, f"covers what no English value covers{hint}", near, got, where)

    english_running = values(running)
    for value, where in sorted(english_running.items()):
        want, got = cover.english(value), cover.runtime(value)
        if want and got and want != got:
            report("running", value, "English record left running", want, got, where)

    reproduced: dict[bool, set[Cells]] = {False: set(), True: set()}
    for value in list(spanish) + list(english_running):
        reproduced[value[0]].add(cover.runtime(value))
    for value, where in sorted(values(replaced).items()):
        want = cover.english(value)
        if want and want not in reproduced[value[0]]:
            report("english", value, "no Spanish value covers what it covers",
                   want, nearest(want, reproduced[value[0]]), where)
    return lines


def load_json(path: str) -> list[Record]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--en", nargs="+", required=True,
                    help="English masters as tes3conv JSON, in load order")
    ap.add_argument("--src", nargs="+", required=True, help="Spanish plugin trees, in load order")
    ap.add_argument("--keep", default=KEEP)
    args = ap.parse_args(argv[1:])

    masters = {os.path.basename(p): load_json(p) for p in args.en}
    corpus = rename_cell.load_corpus(args.src)
    kept = keeps.read(args.keep, KEEP_COLUMNS, choices={"kind": KINDS})
    used: set[keeps.Key] = set()
    lines = check(masters, corpus, kept, used)
    for line in lines:
        print(line)
    stale = kept.stale(used)
    for row in stale:
        print(row.stale_line("cell-parity"))
    print(f"cell-parity: {len(lines)} problems, {keeps.summary(len(stale), len(kept))}")
    return 0 if not lines and not stale else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
