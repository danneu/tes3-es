#!/usr/bin/env python3
"""Check that every cell name a filter or script names still exists at runtime.

The Spanish plugins rename interior cells by deleting the English record and
adding a Spanish one, and rename exterior cells by overriding the grid's
name. A dialogue Cell filter, a NotCell filter or a script literal left
with the English name then points at nothing: OpenMW compares the player's
(or speaker's) current cell name against it (apps/openmw/mwdialogue/
filter.cpp, ciStartsWith; mwscript/cellextensions.cpp OpGetPCCell,
ciCompareLen), and that name is the Spanish one.

The runtime cell names are modelled the way OpenMW's store merges the load
order (English masters, then the Spanish plugins):

  - interior cells are keyed by name; a DELETED record removes the name
    (OpenMW keeps an empty shell in its store, but no door leads there);
  - exterior cells are keyed by grid; a later record replaces the name and,
    when it names one, the region;
  - an exterior with no name displays its region's name, else the
    sDefaultCellname GMST (mwworld/worldimp.cpp World::getCellName).

What is checked, in every live record under the Spanish trees:

  DialogueInfo.speaker_cell, Cell/NotCell filter ids    prefix of a name
  GetPCCell, ShowMap literals                           prefix of a name
  PositionCell, PlaceItemCell, AiEscortCell,
  AiFollowCell, CenterOnCell literals                   a whole name

in Script.text and DialogueInfo.script_text. Comment lines are skipped.
Exceptions: cell-refs-keep.tsv (record, value, note), one row per value
that is knowingly left alone.

Usage:
    cell_refs.py --en <master.json>... --src <plugin_dir>...
Prints one line per problem, then
    cell-refs: N problems, M stale (K kept)
and exits non-zero when N or M is not zero.
"""

from __future__ import annotations

import argparse
import bisect
import json
import os
import re
import sys
from dataclasses import dataclass
from typing import Any, Iterable, Iterator

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keeps  # noqa: E402
import rename_cell  # noqa: E402

Record = dict[str, Any]

KEEP = "cell-refs-keep.tsv"
KEEP_COLUMNS: tuple[str, ...] = ("record", "value", "note")

# Functions whose cell argument is tested as a prefix of the cell name.
PREFIX_FUNCS: tuple[str, ...] = ("GetPCCell", "ShowMap")
# Functions whose cell argument must name a cell outright.
EXACT_FUNCS: tuple[str, ...] = (
    "PositionCell",
    "PlaceItemCell",
    "AiEscortCell",
    "AiFollowCell",
    "CenterOnCell",
)
FUNC_RE = re.compile(
    r"\b(" + "|".join(PREFIX_FUNCS + EXACT_FUNCS) + r")\b", re.IGNORECASE
)
QUOTED_RE = re.compile(r'"([^"\r\n]*)"')


def deleted(rec: Record) -> bool:
    return "DELETED" in str(rec.get("flags", ""))


def interior(rec: Record) -> bool:
    data = rec.get("data") or {}
    return "IS_INTERIOR" in str(data.get("flags", ""))


class Names:
    """The cell names the engine reports, after the whole load order."""

    def __init__(self) -> None:
        self.interiors: dict[str, str] = {}
        self.exteriors: dict[tuple[int, int], tuple[str, str]] = {}
        self.regions: dict[str, str] = {}
        self.default = ""

    def load(self, records: Iterable[Record]) -> None:
        for rec in records:
            t = rec.get("type")
            if t == "GameSetting" and str(rec.get("id", "")).lower() == "sdefaultcellname":
                self.default = str((rec.get("value") or {}).get("data") or "")
            elif t == "Region" and isinstance(rec.get("id"), str):
                if deleted(rec):
                    self.regions.pop(rec["id"].lower(), None)
                else:
                    self.regions[rec["id"].lower()] = rec.get("name") or rec["id"]
            elif t == "Cell":
                name = rec.get("name") or ""
                if interior(rec):
                    if deleted(rec):
                        self.interiors.pop(name.lower(), None)
                    else:
                        self.interiors[name.lower()] = name
                else:
                    grid = (rec.get("data") or {}).get("grid") or [0, 0]
                    key = (int(grid[0]), int(grid[1]))
                    old_region = self.exteriors.get(key, ("", ""))[1]
                    self.exteriors[key] = (name, rec.get("region") or old_region)

    def all(self) -> set[str]:
        out = set(self.interiors)
        for name, region in self.exteriors.values():
            if name:
                out.add(name.lower())
            elif region and self.regions.get(region.lower(), region):
                out.add(self.regions.get(region.lower(), region).lower())
            elif self.default:
                out.add(self.default.lower())
        return out


class Matcher:
    def __init__(self, names: set[str]) -> None:
        self.names = names
        self.sorted = sorted(names)

    def exact(self, value: str) -> bool:
        return value.lower() in self.names

    def prefix(self, value: str) -> bool:
        low = value.lower()

        i = bisect.bisect_left(self.sorted, low)
        return i < len(self.sorted) and self.sorted[i].startswith(low)


@dataclass(frozen=True)
class Ref:
    path: str
    record: str
    value: str
    where: str
    exact: bool


def script_refs(text: str) -> Iterator[tuple[str, str, bool]]:
    """(value, line, exact) for each cell argument in a script text."""
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(";"):
            continue
        m = FUNC_RE.search(line)
        if not m:
            continue
        func = m.group(1).lower()
        rest = line[m.end():]
        # A trailing comment is not part of the call.
        quoted = list(QUOTED_RE.finditer(rest))
        code_end = len(rest)
        inq = False
        for i, ch in enumerate(rest):
            if ch == '"':
                inq = not inq
            elif ch == ";" and not inq:
                code_end = i
                break
        quoted = [q for q in quoted if q.end() <= code_end]
        if not quoted:
            continue
        exact = func in (f.lower() for f in EXACT_FUNCS)
        q = quoted[-1] if exact else quoted[0]
        yield q.group(1), line, exact


def refs(corpus: dict[str, list[Record]]) -> Iterator[Ref]:
    for path, records in sorted(corpus.items()):
        for rec in records:
            if deleted(rec):
                continue
            t = rec.get("type")
            rid = f"{t} {rec.get('id')}"
            if t == "DialogueInfo":
                c = rec.get("speaker_cell")
                if isinstance(c, str) and c:
                    yield Ref(path, rid, c, "speaker_cell", False)
                for f in rec.get("filters") or []:
                    fid = f.get("id")
                    if f.get("filter_type") in ("Cell", "NotCell") and isinstance(fid, str) and fid:
                        yield Ref(path, rid, fid, f"{f['filter_type']} filter", False)
                text = rec.get("script_text")
            elif t == "Script":
                text = rec.get("text")
            else:
                continue
            if isinstance(text, str) and text:
                for value, line, exact in script_refs(text):
                    yield Ref(path, rid, value, line, exact)


def load_json(path: str) -> list[Record]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--en", nargs="+", required=True, help="English masters as tes3conv JSON, in load order")
    ap.add_argument("--src", nargs="+", required=True, help="Spanish plugin trees, in load order")
    ap.add_argument("--keep", default=KEEP)
    args = ap.parse_args(argv[1:])

    names = Names()
    for path in args.en:
        names.load(load_json(path))
    corpus = rename_cell.load_corpus(args.src)
    for d in args.src:
        for path in sorted(p for p in corpus if p.startswith(d.rstrip("/") + "/")):
            names.load(corpus[path])
    match = Matcher(names.all())

    kept = keeps.read(args.keep, KEEP_COLUMNS)
    used: set[keeps.Key] = set()

    problems = 0
    for ref in refs(corpus):
        ok = match.exact(ref.value) if ref.exact else match.prefix(ref.value)
        if ok:
            continue
        key = kept.match((ref.record.lower(), ref.value.lower()))
        if key is not None:
            used.add(key)
            continue
        problems += 1
        kind = "no cell named" if ref.exact else "no cell starts with"
        print(f"{ref.path}: {ref.record}: {kind} {ref.value!r}: {ref.where}")

    stale = kept.stale(used)
    for row in stale:
        print(row.stale_line("cell-refs"))
    print(f"cell-refs: {problems} problems, {keeps.summary(len(stale), len(kept))}")
    return 0 if problems == 0 and not stale else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
