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

in Script.text and DialogueInfo.script_text, every call on a line. Comment
lines and trailing comments are skipped.

The same is checked in the English Script and DialogueInfo records that
still run because the Spanish plugins do not replace them: no Spanish record
has their id (an info's, in the same topic), and no Spanish plugin DELETEs an
info's topic, even one a later plugin declares again. Their
English literals meet the Spanish cell names. A value that names no English
cell either (a vanilla typo, already dead in English) is skipped; the fix
for the rest is a Spanish override of the record. A bare (unquoted) argument counts
as its first word, which is all the engine reads; a Spanish bare argument
followed by another word is always a problem (quote it), never a keep row,
and an English one is read by its first word except in GetPCCell, where it
does not compile (`first_word_compiles`).
A script that nothing starts is not skipped: telling one apart needs every
object's script field and every StartScript of both languages, and such a
record takes a keep row instead.
Exceptions: the layer's `cell-refs-keep` file (record, value, note), one row per value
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
from dataclasses import dataclass, replace
from typing import Any, Iterable, Iterator

from tools.tree import keeps  # noqa: E402
from tools.edit import rename_cell  # noqa: E402
from tools.tree.english import load as load_english

Record = dict[str, Any]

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
    multiword: bool = False
    func: str = ""  # the script function, lower case; "" for a dialogue filter


# Where each function's cell argument sits among its arguments.
CELL_ARG: dict[str, int] = {
    "getpccell": 0,
    "showmap": 0,
    "centeroncell": 0,
    "positioncell": 4,
    "placeitemcell": 1,
    "aiescortcell": 1,
    "aifollowcell": 1,
}
# One argument: a quoted string or a bare token; commas separate, a closing
# parenthesis ends the call.
ARG_RE = re.compile(r'"([^"\r\n]*)"|(\))|([^\s,()"]+)')
NUMBER_RE = re.compile(r"[-+]?\d")
WORD_RE = re.compile(r"[^\W\d_]", re.UNICODE)


def code_part(line: str) -> str:
    """The line up to a comment, ignoring ';' inside quotes."""
    inq = False
    for i, ch in enumerate(line):
        if ch == '"':
            inq = not inq
        elif ch == ";" and not inq:
            return line[:i]
    return line


def args_of(rest: str) -> list[tuple[str, bool]]:
    """(value, quoted) for each argument in `rest`, up to a ')'."""
    out: list[tuple[str, bool]] = []
    for m in ARG_RE.finditer(rest):
        if m.group(2):
            break
        if m.group(1) is not None:
            out.append((m.group(1), True))
        else:
            out.append((m.group(3), False))
    return out


def script_refs(text: str) -> Iterator[tuple[str, str, bool, bool, str]]:
    """(value, line, exact, multiword, function) for each cell argument in a script text.

    Every cell function on a line is checked. A bare (unquoted) argument is
    read the way the engine reads it, as its first word only; `multiword`
    flags a bare argument followed by another word, which the engine drops.
    """
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(";"):
            continue
        code = code_part(line)
        calls = list(FUNC_RE.finditer(code))
        for n, m in enumerate(calls):
            func = m.group(1).lower()
            end = calls[n + 1].start() if n + 1 < len(calls) else len(code)
            args = args_of(code[m.end():end])
            pos = CELL_ARG[func]
            if pos >= len(args):
                continue
            value, quoted = args[pos]
            if not quoted and (NUMBER_RE.match(value) or not WORD_RE.match(value)):
                continue
            nxt = args[pos + 1] if pos + 1 < len(args) else None
            multiword = (not quoted and nxt is not None and not nxt[1]
                         and bool(WORD_RE.match(nxt[0])))
            exact = func in (f.lower() for f in EXACT_FUNCS)
            yield value, line, exact, multiword, func


def first_word_compiles(func: str) -> bool:
    """Whether a bare multi-word argument of `func` compiles, read by its first word.

    Every cell function but GetPCCell is an instruction (openmw f4bec414,
    components/compiler/extensions0.cpp: showmap "Sxxxx" :211, centeroncell
    "S" :87, positioncell "ffffczz" :523, placeitemcell "ccffffX" :524,
    aiescortcell/aifollowcell "ccffff/l" :37, :40). Its cell argument takes
    the first word; the words after it are discarded by an 'x' or 'z' slot
    (components/compiler/exprparser.cpp:656-684, 699-709), dropped by the
    SkipParser that ends every instruction (components/compiler/
    lineparser.cpp:278-284), or taken by a float slot as an operand name
    (exprparser.cpp:302-347): a local variable of that name (:309-316), else
    a global (:318-326), else an object id, kept as the explicit reference
    of the next operand (:328-332), else a number, with a warning
    (:334-347). Either way the cell argument is the first word. GetPCCell is
    a function, signature "c" (extensions0.cpp:93), parsed inside an
    expression: the second word is put back as an unexpected name
    (exprparser.cpp:349-353), which the enclosing parser rejects with
    reportSeriousError (controlparser.cpp:184-185, parser.cpp:13-16,
    102-105), so the script does not compile and the value matches nothing.

    A script that does not compile runs none of its lines, so its other
    cell literals are dead too; `refs` still reports them. The masters hold
    no English bare multi-word GetPCCell, so skipping them
    would guard nothing today, and a finding on a dead line is noise a
    reviewer can keep, never a missed break.
    """
    return func != "getpccell"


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
                for value, line, exact, multiword, func in script_refs(text):
                    yield Ref(path, rid, value, line, exact, multiword, func)


def unreplaced(masters: dict[str, list[Record]],
               corpus: dict[str, list[Record]]) -> dict[str, list[Record]]:
    """The English Scripts and DialogueInfos the Spanish plugins leave running.

    A Spanish record of the same type and id replaces one (a DELETED one
    removes it); an info is keyed by its topic and id on both sides, since
    the engine orders and replaces infos per dialogue (components/esm3/
    infoorder.hpp). An info also goes when a Spanish plugin DELETEs its
    topic (DEC-0004), for good: the DELETE erases the Dialogue with
    the infos the masters gave it, and a later plugin that declares the
    topic again starts it empty: the loader erases a DELETED record at
    load time (apps/openmw/mwworld/esmstore.cpp:450-454, openmw f4bec414),
    and for a Dialogue that erase is Store<ESM::Dialogue>::eraseStatic
    (apps/openmw/mwworld/store.cpp:1087-1093). A later master's record
    replaces an earlier master's.
    """
    es_ids: set[tuple[str, ...]] = set()
    topic_dead: dict[str, bool] = {}
    for path in corpus:  # load order
        topic = ""
        for rec in corpus[path]:
            t, rid = rec.get("type"), str(rec.get("id", "")).lower()
            if t == "Script":
                es_ids.add((t, rid))
            elif t == "DialogueInfo":
                es_ids.add((t, topic, rid))
            elif t == "Dialogue":
                topic = rid
                topic_dead[rid] = topic_dead.get(rid, False) or deleted(rec)
    last: dict[tuple[str, ...], tuple[str, Record, bool]] = {}
    for path, records in masters.items():
        topic = ""
        for rec in records:
            t, rid = rec.get("type"), str(rec.get("id", "")).lower()
            if t == "Dialogue":
                topic = rid
            elif t == "Script":
                last[(t, rid)] = (path, rec, not deleted(rec))
            elif t == "DialogueInfo":
                live = not deleted(rec) and not topic_dead.get(topic, False)
                last[(t, topic, rid)] = (path, rec, live)
    out: dict[str, list[Record]] = {}
    for key, (path, rec, live) in last.items():
        if live and key not in es_ids:
            out.setdefault(path, []).append(rec)
    return out


def load_json(path: str) -> list[Record]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--layer", help="the layer (default: the root layer)")
    ap.add_argument("--en", nargs="+", help="English masters as tes3conv JSON, in load "
                    "order (default: the layer's masters)")
    ap.add_argument("--src", nargs="+", help="Spanish plugin trees, in load order "
                    "(default: the layer's ancestry's plugin directories)")
    ap.add_argument("--keep")
    args = ap.parse_args(argv[1:])
    from tools.layout import tree
    layout = tree()
    layer = layout.layer(args.layer).id
    args.en = args.en or [str(layout.english(m)) for m in layout.masters(layer)]
    args.src = args.src or [str(d) for item in layout.ancestry(layer)
                            for d in layout.plugin_dirs(item.id)]
    args.keep = args.keep or str(layout.path(layer, "cell-refs-keep"))

    names = Names()
    en_names = Names()
    masters: dict[str, list[Record]] = {}
    for path in args.en:
        data = load_english(path)
        masters[os.path.basename(path)] = data if isinstance(data, list) else []
        names.load(masters[os.path.basename(path)])
        en_names.load(masters[os.path.basename(path)])
    en_match = Matcher(en_names.all())
    corpus = rename_cell.load_corpus(args.src)
    for d in args.src:
        for path in sorted(p for p in corpus if p.startswith(d.rstrip("/") + "/")):
            names.load(corpus[path])
    match = Matcher(names.all())

    kept = keeps.read(args.keep, KEEP_COLUMNS)
    used: set[keeps.Key] = set()

    # English literals already dead in English are not ours to report. An
    # English bare multi-word argument is read by its first word where the
    # engine compiles it that way, and is dead otherwise (GetPCCell).
    english = [replace(ref, multiword=False) for ref in refs(unreplaced(masters, corpus))
               if (not ref.multiword or first_word_compiles(ref.func))
               and (en_match.exact(ref.value) if ref.exact else en_match.prefix(ref.value))]

    problems = 0
    for ref in list(refs(corpus)) + english:
        if ref.multiword:
            # Unquoted, the engine reads only the first word: never kept.
            problems += 1
            print(f"{ref.path}: {ref.record}: unquoted multi-word cell argument: {ref.where}")
            continue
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
