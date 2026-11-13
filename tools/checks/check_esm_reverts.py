#!/usr/bin/env python3
"""Report every non-text value of the plugins that differs from the GOG masters.

DEC-0348(3): the plugins carry only the translation. Every non-text
value equals the last master that defines it (Morrowind.esm, Tribunal.esm,
Bloodmoon.esm load in that order and every ESP loads after them), except
what translating requires: renamed topics and cells with their DELETED
stubs, speaker-sex and player-sex splits, and journal flags. Those and the
other excuses the code makes are counted by category, and each category
names the layer's DEVIATIONS.md entries that state it (DEVS); one that
excuses anything with no live entry behind it fails (TOOL-0485). Anything
else needs a row in the layer's `esm-drift-keep` file whose note reads
`<DEV id>: <why>`, the id a live entry of the layer and the why citing its
DECISIONS entry. A finding that equals an earlier master's value is also
counted as a "revert", the class DEC-0200 first gated.

What is compared:
  records    every record a master defines, ids case-folded; text paths
             (name, description, text, rank_names, String GameSettings
             other than `*ID`) are skipped; Script logic is compared with
             comments dropped and literals and cell arguments masked,
             bytecode ignored (DEC-0200), then its non-visible literals
             (ids, see script_ids) one by one, then its cell slots
             (cell_slots); mesh and icon paths fold case and slashes; a
             record no master defines is a finding;
  cells      a reference naming a vanilla RefNum against that reference; a
             renamed interior's clone (every plugin's record of the Spanish
             name) against the English cell's merged references, by object
             and position; cell data against the last master (an
             interior's data.grid is not read by the engine); a clone's
             path grid against the English cell's; a cell's and a path
             grid's name (grid_key) against the master's, and a cell or
             interior path grid no master defines, or a DELETED cell, only
             as a rename (`cell-rename`);
  dialogue   each info against the master info of the same id with the
             fewest differences, cells left out, across topics (or the one
             cell_parity.refit_keys pairs a re-created info with; a female
             twin takes its male line's, whose PcSex slot is excused): speakers,
             data, sound path, filters (a cell filter's id as a cell value),
             script logic (the arguments of ShowMap, AddTopic and Choice
             are text, a cell argument a cell value) and ids (an AddTopic id
             may be its topics.tsv rename), and
             quest_state on Topic infos; a Female copy's and a female twin's
             cell values against its original's partner; the merged order of each topic
             against the English order; an info with no English partner
             that is not a Female copy or a female twin (the `PcSex 0` a split
             adds to its male line is excused); a Journal index a script writes
             that no journal defines; a prev_id or next_id naming no info
             of its topic in any master or plugin (`dangling_links`).

A cell value (an info's speaker cell and cell filter ids, a script's cell
arguments, a door's destination, a travel or AI cell) must equal the
master's in the same slot; until research/2 roadmap C1 (C2 for a mod
layer) it may be a rename of it, counted as `cell-value` (CellPairs,
plan/261112-2029).

One script and one keep file serve every kind, so the check has one
receipt row. A String GameSetting is text unless its id ends in `ID`;
there is no wider guess, since "Acrobat" is both a class id and an
English label.

A mod layer (tools/layout.py) compares its generated plugin with its
pinned English source instead (`mod_findings`), its cells and path grids
reference by reference (`world_diff`).

Usage: python3 -m tools.checks.check_esm_reverts [--json] [--layer ID] [--keep FILE] [plugin-dir ...]
The layer (default: the root layer, tools/layout.py) names the English
masters, their dumps, the plugin directories (its ancestry's, in load order),
the topic registry and the keep file. Prints the findings, the stale rows,
the undeclared problems, then `excused: <category> <count> (<DEV ids>)` per
category and `not read: <what> (<DEV id>)` per NOT_READ item. --json prints
{"reverts": N, "drift": M, "stale": K, "undeclared": U}. Exit status 1 if
any finding is left, any keep row is stale or any problem is undeclared.
"""
from __future__ import annotations

import argparse
import bisect
import collections
import json
import os
import re
import struct
import sys
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Callable, Iterable

from tools.checks import cell_refs
from tools.tree import align, markers
from tools.tree import shared
from tools.tree.english import load as load_english

if TYPE_CHECKING:
    from tools.mods.cells import World

KEEP_COLUMNS: tuple[str, ...] = ("type", "id", "field", "note")

Record = dict[str, Any]
Key = tuple[str, str]
RefNum = tuple[str, int]

WORLD = frozenset({"Cell", "PathGrid", "Landscape"})
DIALOGUE = frozenset({"Dialogue", "DialogueInfo"})
TEXT_FIELDS = frozenset({"name", "description", "text", "rank_names"})
PATH_FIELDS = frozenset({"mesh", "icon", "model", "texture", "sound", "sound_path"})
CELL_FILTERS = frozenset({"Cell", "NotCell"})
INFO_IDS = ("speaker_id", "speaker_race", "speaker_class", "speaker_faction", "player_faction")

# The DEVIATIONS.md entries (tools/checks/deviations.py) that state each
# excuse this check makes, by the layer's `deviations` tag: a category that
# excuses anything must name only live entries, so a logic change cannot
# land on an excuse no entry declares. A category missing here, or naming
# no entry, fails the same way. A mod layer's override rows
# (tools/mods/overrides.py) and a keep row carry their own entry, counted as
# `override <DEV id>` and `keep <DEV id>`. A mod layer's table holds only
# what is particular to it (MOD_DEVS).
DEVS: dict[str, dict[str, tuple[str, ...]]] = {
    "CORE": {
        "header": ("DEV-CORE-1",),          # each plugin's Header, not compared
        "bytecode": ("DEV-CORE-2",),        # a Script's bytecode is not its source's
        "expansion": ("DEV-CORE-3",),       # last defined by a master the plugin does not name
        "cell-rename": ("DEV-CORE-4",),     # DELETED cells
        "cell-value": ("DEV-CORE-4",),      # a cell value renamed (CellPairs)
        "topic-rename": ("DEV-CORE-5",),    # DELETED topics, AddTopic ids, re-created infos
        "topic-merge": ("DEV-CORE-16",),    # two English topics under one Spanish one
        "speaker-sex": ("DEV-CORE-7",),     # Female copies
        "player-sex": ("DEV-CORE-8",),      # female twins and their male lines' PcSex 0
        "journal-flags": ("DEV-CORE-9",),   # a Journal entry's quest_state
        "voiced-twin": ("DEV-CORE-11",),    # a female twin of a voiced line
        "markers": ("DEV-CORE-14",),        # explicit link markers in her lines
    },
    "PFP": {
        "header": ("DEV-PFP-4",),
        "sex-split": ("DEV-PFP-3",),        # core's PcSex, speaker sex and F clip on PfP's lines
        "cell-rename": ("DEV-PFP-6",),      # core's renames carried to the mod
        "cell-value": ("DEV-PFP-6",),
        "clone-ref": ("DEV-PFP-7",),        # a renamed interior's reference on the clone's RefNum
        "topic-rename": ("DEV-PFP-6",),
        "journal-flags": ("DEV-PFP-10",),   # core's quest flag on PfP's entry
        "own-clip": ("DEV-PFP-14",),        # a line kept on its own clip of one voice
    },
}
# What every mod layer's plugin does by construction, stated once in the
# root layer's entries (TOOL-0619): a mod layer's category falls back to
# these when its own table in DEVS names none, so a layer with nothing
# particular declares nothing.
MOD_DEVS: dict[str, tuple[str, ...]] = {
    "header": ("DEV-CORE-18",),
    "cell-rename": ("DEV-CORE-19",),    # core's renames carried to the mod
    "cell-value": ("DEV-CORE-19",),
    "clone-ref": ("DEV-CORE-19",),      # a renamed interior's reference on the clone's RefNum
    "topic-rename": ("DEV-CORE-19",),
    "sex-split": ("DEV-CORE-20",),      # core's split on a vanilla line the mod restates
}
# What the plugins ship beside their records, which this check never reads,
# by the entry that states it; each entry must be live.
NOT_READ: dict[str, tuple[tuple[str, str], ...]] = {
    "CORE": (("the .top files", "DEV-CORE-14"), ("the .cel files", "DEV-CORE-4"),
             ("the font line", "DEV-CORE-15")),
}


def count(tally: "collections.Counter[str] | None", category: str, n: int = 1) -> None:
    if tally is not None and n:
        tally[category] += n


def dev_ids(tag: str, category: str, mod: bool = False) -> tuple[str, ...] | None:
    """The entries that state a category's excuses; None or empty when none
    is declared, which `undeclared` fails alike. `mod` says the tag is a
    mod layer's, whose own table comes before MOD_DEVS."""
    kind, _, dev = category.partition(" ")
    if kind in ("override", "keep") and dev:
        return (dev,)
    own = DEVS.get(tag, {}).get(category)
    return MOD_DEVS.get(category) if own is None and mod else own


def undeclared(tag: str, tally: "collections.Counter[str]", live: frozenset[str],
               mod: bool = False) -> list[str]:
    """A problem per category that excused something with no live entry
    behind it, and per NOT_READ entry that is not live."""
    out: list[str] = []
    for category, n in sorted(tally.items()):
        ids = dev_ids(tag, category, mod)
        if not ids:
            out.append(f"esm-reverts: {category} excuses {n} and names no DEV entry (DEVS)")
        out += [f"esm-reverts: {category} excuses {n} under {d}, no live entry"
                for d in ids or () if d not in live]
    out += [f"esm-reverts: {what} ({d}) is no live entry" for what, d in NOT_READ.get(tag, ())
            if d not in live]
    return out


def survey(tag: str, tally: "collections.Counter[str]", mod: bool = False) -> list[str]:
    """The count of each category's excuses, with its entries."""
    out = [f"excused: {category} {n} "
           f"({', '.join(dev_ids(tag, category, mod) or ()) or 'no DEV entry'})"
           for category, n in sorted(tally.items())]
    return out + [f"not read: {what} ({d})" for what, d in NOT_READ.get(tag, ())]


@dataclass(frozen=True)
class Finding:
    type: str
    id: str
    field: str
    ours: str
    master: str
    revert: bool = False

    def line(self) -> str:
        tag = "revert" if self.revert else "drift"
        return f"{tag}: {self.type} {self.id}: {self.field}\n  ours   {self.ours}\n  master {self.master}"


@dataclass
class Layer:
    """One file of the load order: its name, masters and records."""
    name: str
    masters: list[str]
    records: list[Record]
    paths: list[str] = field(default_factory=list)   # source path per record (plugins)


# --- small helpers -------------------------------------------------------

def is_deleted(rec: Record) -> bool:
    flags = rec.get("flags")
    return (isinstance(flags, str) and "DELETED" in flags) or bool(rec.get("deleted"))


def is_interior(rec: Record) -> bool:
    return "IS_INTERIOR" in str(rec.get("data", {}).get("flags", ""))


def show(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)[:300]


def float32(value: int | float) -> float:
    """`value` as the 32-bit float the ESM stores."""
    return float(struct.unpack('<f', struct.pack('<f', float(value)))[0])


def same(a: Any, b: Any) -> bool:
    # Every rule below only loosens ==, so equal values are the same without
    # the walk; most compared records are untouched copies of the master.
    if a == b:
        return True
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, float) or isinstance(b, float):
        # The ESM stores a float as 32 bits, so two values are the same when
        # they round to one float32: no tolerance to tune, and an exterior
        # reference moved by any amount the file can hold is a difference.
        # Integers stay exact (a float32 would merge large flags and ids).
        return (isinstance(a, (int, float)) and isinstance(b, (int, float))
                and float32(a) == float32(b))
    if isinstance(a, str) and isinstance(b, str):
        return a.replace("/", "\\").lower() == b.replace("/", "\\").lower()
    if isinstance(a, dict) and isinstance(b, dict):
        keys = {k for k in a if not k.startswith("_")} | {k for k in b if not k.startswith("_")}
        return all(k in a and k in b and same(a[k], b[k]) for k in keys)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return bool(a == b)


def walk(path: str, ours: Any, last: Any, skip: frozenset[str], out: list[tuple[str, Any, Any]]) -> None:
    """Every leaf of ours that differs from last; a list of other length is one leaf."""
    if path in skip or same(ours, last):
        return
    if isinstance(ours, dict) and isinstance(last, dict):
        for k in sorted({k for k in ours if not k.startswith("_")} | set(last)):
            walk(f"{path}.{k}", ours.get(k, "<missing>"), last.get(k, "<missing>"), skip, out)
        return
    if isinstance(ours, list) and isinstance(last, list) and len(ours) == len(last) \
            and any(isinstance(x, (dict, list)) for x in ours + last):
        for x, y in zip(ours, last):
            walk(f"{path}[]", x, y, skip, out)
        return
    out.append((path, ours, last))


def lookup(value: Any, path: str) -> Any:
    """The leaf at `path` (as walk spells it) of value, or a marker."""
    cur = value
    for part in [p for p in path.split(".") if p]:
        if part.endswith("[]"):
            return "<list>"
        if not isinstance(cur, dict) or part not in cur:
            return "<missing>"
        cur = cur[part]
    return cur


QUOTED = re.compile(r'"[^"\r\n]*"?')
TEXT_ARG = re.compile(r"^(showmap|addtopic|choice)\b")


# --- cell values -----------------------------------------------------------
#
# Every value that names a cell must equal the master's in the same slot
# (plan/261112-2029). Until research/2 roadmap C1 (C2 for a mod layer) the
# plugins rename cells, so a differing value passes when it is the rename of
# the master's value, counted as `cell-value`.

class CellPairs:
    """(English, Spanish) cell renames, folded, read on the first
    difference: a mod layer's (tools/mods/renames.py#Maps.cell_pairs) loads
    every cell of its parent, which a layer with no differing value never
    needs."""

    def __init__(self, compute: Callable[[], Iterable[tuple[str, str]]]) -> None:
        self.compute = compute
        self.found: dict[str, set[str]] | None = None
        self.english: set[str] = set()

    def english_of(self, spanish: str) -> set[str]:
        """The English names a Spanish name renames, folded."""
        if self.found is None:
            self.found = collections.defaultdict(set)
            for en, es in self.compute():
                self.found[es.lower()].add(en.lower())
                self.english.add(en.lower())
        return self.found.get(spanish.lower(), set())

    def renames(self, english: str) -> bool:
        """Whether some pair renames the English name `english`."""
        self.english_of("")
        return english.lower() in self.english

    def renamed(self, master: str, ours: str, exact: bool) -> bool:
        """Whether `ours` renames a cell `master` names: some pair's Spanish
        is `ours` and its English is `master` (an exact slot) or starts with
        it (a prefix slot). An empty master value renames nothing, so a
        value added where the master has none fails."""
        a = master.lower()
        if not a:
            return False
        names = self.english_of(ours.lower())
        return a in names if exact else any(en.startswith(a) for en in names)


NO_CELLS = CellPairs(lambda: ())


def cell_value(ours: str, master: str, exact: bool, cells: CellPairs,
               tally: "collections.Counter[str] | None" = None,
               category: str = "cell-value") -> bool:
    """Whether a cell value passes: equal to the master's, case folded, or
    its rename, counted under `category` (`cell-rename` for a record's own
    name)."""
    if ours.lower() == master.lower():
        return True
    if cells.renamed(master, ours, exact):
        count(tally, category)
        return True
    return False


CELL_EXACT = frozenset(f.lower() for f in cell_refs.EXACT_FUNCS)


@dataclass(frozen=True)
class CellSlot:
    """A cell value in a code line: where it sits, its value, and whether
    the engine matches it whole (else as a prefix)."""
    start: int
    end: int
    value: str
    exact: bool


def cell_spans(code: str) -> list[CellSlot]:
    """The cell slots of one code line (comment dropped), in order: the
    argument in each cell function's cell position (cell_refs.CELL_ARG),
    quoted or bare, a bare one read as the engine reads it (by its first
    word, a number skipped, as cell_refs.script_refs reads it), and every
    other quoted string up to the next cell function (exact), as
    `line_ids` once read them (ColonySeler's misplaced argument)."""
    out: list[CellSlot] = []
    calls = list(cell_refs.FUNC_RE.finditer(code))
    for n, m in enumerate(calls):
        func = m.group(1).lower()
        end = calls[n + 1].start() if n + 1 < len(calls) else len(code)
        pos, index, closed = cell_refs.CELL_ARG[func], 0, False
        for a in cell_refs.ARG_RE.finditer(code, m.end(), end):
            if a.group(2):
                closed = True
                continue
            at_cell = not closed and index == pos
            index += 1
            if a.group(1) is not None:
                out.append(CellSlot(a.start(), a.end(), a.group(1),
                                    func in CELL_EXACT or not at_cell))
            elif at_cell and not cell_refs.NUMBER_RE.match(a.group(3)) \
                    and cell_refs.WORD_RE.match(a.group(3)):
                out.append(CellSlot(a.start(), a.end(), a.group(3), func in CELL_EXACT))
    return out


def cell_slots(text: str) -> list[tuple[str, bool]]:
    """(value, exact) for each cell slot of a script, in order (cell_spans)."""
    out: list[tuple[str, bool]] = []
    if not text or not cell_refs.FUNC_RE.search(text):
        return out
    for raw in str(text).replace("\r", "").split("\n"):
        if cell_refs.FUNC_RE.search(raw):
            out += [(s.value, s.exact) for s in cell_spans(cell_refs.code_part(raw))]
    return out


def cells_diff(ours_text: str, master_text: str, cells: CellPairs,
               tally: "collections.Counter[str] | None" = None) -> tuple[str, str] | None:
    """(ours, master) when a script's cell slots differ from the master's
    beyond a rename, or are not as many, else None; `tally` counts the
    renames passed. The master's slot says exact or prefix."""
    if ours_text == master_text:
        return None
    ours, theirs = cell_slots(ours_text), cell_slots(master_text)
    if ours == theirs:
        return None
    if len(ours) != len(theirs):
        return (", ".join(repr(v) for v, _e in ours), ", ".join(repr(v) for v, _e in theirs))
    bad = [(a, b) for a, b in zip(ours, theirs) if not cell_value(a[0], b[0], b[1], cells, tally)]
    if not bad:
        return None
    return (", ".join(repr(a) for (a, _e), _b in bad), ", ".join(repr(b) for _a, (b, _e) in bad))


def norm_line(raw: str, cells: bool = True) -> str:
    """The logic of one script line: comment dropped, literals and cell
    arguments (cell_spans: compared as cell values) masked, the
    arguments of ShowMap, AddTopic and Choice (cell names, topic ids,
    labels: text) masked, case and blanks folded. `cells` false says the
    line calls no cell function."""
    if cells and cell_refs.FUNC_RE.search(raw):
        raw = cell_refs.code_part(raw)
        for slot in reversed(cell_spans(raw)):
            raw = raw[:slot.start] + '"S"' + raw[slot.end:]
    line = QUOTED.sub('"S"', raw)
    if ";" in line:
        line = line[: line.index(";")]
    line = " ".join(line.lower().replace(",", " ").split())
    m = TEXT_ARG.match(line)
    if m and m.group(1) in ("showmap", "addtopic"):
        return m.group(1) + " S"
    if m:
        nums = [p for p in re.findall(r'"S"|\d+|[^\s"]+', line[len("choice"):]) if p.isdigit()]
        return "choice " + " ".join(nums)
    return line


def logic(text: str) -> list[str]:
    text = str(text or "")
    cells = cell_refs.FUNC_RE.search(text) is not None
    return [n for n in (norm_line(r, cells) for r in text.replace("\r", "").split("\n")) if n]


# --- script ids ------------------------------------------------------------
#
# logic() masks every literal, so a translated id in a script ("Imperial
# Legión" for the faction "Imperial Legion") left the logic equal and the
# engine silently ignoring the call. script_ids() keeps the literals no
# player sees, by role, and ids_diff() compares them with the master's.

# A line that shows text: its strings are text, but for a `"id"->` target
# and a Say line's sound file (tools/tree/literals.py reads the text).
VISIBLE_HEAD = re.compile(
    r'^[ \t]*(?:(?:"[^"\n]*"|\w+)[ \t]*->[ \t]*)?(MessageBox|Choice|Say)\b', re.I)
ADDTOPIC = re.compile(r"\baddtopic\b", re.I)
ADDTOPIC_ARG = re.compile(r'[\s,]*(?:"([^"\r\n]*)"|([^\s,"()]+))')
STRING = re.compile(r'"([^"\r\n]*)"')

Id = tuple[str, str]   # (role, value): role "id", "topic" or "path"


@dataclass(frozen=True)
class Renames:
    """The renames a plugin value may carry: Spanish topic id -> its
    English ids (topics.tsv, registry_map), for a script's topic ids, and
    the cell renames (CellPairs), for a cell value. Empty, values must be
    equal."""
    topics: dict[str, set[str]] = field(default_factory=dict)
    cells: CellPairs = NO_CELLS


NO_RENAMES = Renames()


def line_ids(code: str) -> list[Id]:
    """The non-visible literals of one code line (comment dropped), in order.

    AddTopic's argument is a topic id, quoted or bare. A cell function's
    quoted arguments are cell values (cell_spans), compared as such, so
    they are left out. Every other quoted string is an id.
    """
    head = VISIBLE_HEAD.match(code)
    if head:
        out: list[Id] = [("id", s) for s in STRING.findall(code[:head.start(1)])]
        if head.group(1).lower() == "say":
            out += [("path", s) for s in STRING.findall(code[head.end():])[:1]]
        return out
    calls = sorted([(m.start(), m.end(), m.group(1).lower()) for m in cell_refs.FUNC_RE.finditer(code)]
                   + [(m.start(), m.end(), "addtopic") for m in ADDTOPIC.finditer(code)])
    if not calls:
        return [("id", s) for s in STRING.findall(code)]
    out = [("id", s) for s in STRING.findall(code[:calls[0][0]])]
    for n, (_start, end, call) in enumerate(calls):
        rest = code[end:calls[n + 1][0] if n + 1 < len(calls) else len(code)]
        if call == "addtopic":
            m = ADDTOPIC_ARG.match(rest)
            if m:
                out.append(("topic", m.group(1) if m.group(1) is not None else m.group(2)))
                rest = rest[m.end():]
            out += [("id", s) for s in STRING.findall(rest)]
    return out


def script_ids(text: str) -> list[Id]:
    """The non-visible literals of a script, in order (line_ids)."""
    out: list[Id] = []
    for raw in str(text or "").replace("\r", "").split("\n"):
        if '"' in raw or ADDTOPIC.search(raw):
            out += line_ids(cell_refs.code_part(raw))
    return out


def id_ok(ours: Id, theirs: Id, renames: Renames) -> bool:
    if ours[0] != theirs[0]:
        return False
    a, b = ours[1].replace("/", "\\").lower(), theirs[1].replace("/", "\\").lower()
    if a == b:
        return True
    return ours[0] == "topic" and b in renames.topics.get(a, ())


def ids_diff(ours_text: str, master_text: str, renames: Renames,
             tally: "collections.Counter[str] | None" = None) -> tuple[str, str] | None:
    """(ours, master) when the non-visible literals of a script differ
    beyond a mapped topic rename, else None; `tally` counts the renames
    passed."""
    ours, theirs = script_ids(ours_text), script_ids(master_text)
    if ours == theirs:
        return None
    if len(ours) == len(theirs):
        bad = [(a, b) for a, b in zip(ours, theirs) if not id_ok(a, b, renames)]
        if not bad:
            for (role, a), (_r, b) in zip(ours, theirs):
                if role == "topic" and a.lower() != b.lower():
                    count(tally, "topic-rename")
            return None
        return (", ".join(f"{r} {v!r}" for (r, v), _b in bad),
                ", ".join(f"{r} {v!r}" for _a, (r, v) in bad))
    return (", ".join(f"{r} {v!r}" for r, v in ours), ", ".join(f"{r} {v!r}" for r, v in theirs))


JOURNAL = re.compile(r'^\s*(?:[\w"\-\' ]+->)?\s*(journal|setjournalindex)\s*,?\s*"?([\w\-]+)"?\s*,?\s*(-?\d+)', re.I)


def journal_writes(text: str) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for raw in str(text or "").replace("\r", "").split("\n"):
        line = raw.split(";", 1)[0]
        m = JOURNAL.match(line)
        if m:
            out.append((m.group(2).lower(), int(m.group(3))))
    return out


# --- records -------------------------------------------------------------

def record_key(rec: Record) -> Key | None:
    rtype = rec.get("type")
    if not isinstance(rtype, str) or rtype in ("Header", "TES3") or rtype in WORLD or rtype in DIALOGUE:
        return None
    if rtype == "Skill":
        return (rtype, str(rec.get("skill_id")).lower())
    if rtype == "MagicEffect":
        return (rtype, str(rec.get("effect_id")).lower())
    return (rtype, str(rec.get("id", "")).lower())


def record_skip(rec: Record) -> frozenset[str]:
    skip = {"." + f for f in TEXT_FIELDS}
    if rec.get("type") == "GameSetting":
        value = rec.get("value", {})
        if isinstance(value.get("data"), str) and not str(rec.get("id", "")).endswith("ID"):
            skip.add(".value.data")
    if rec.get("type") == "Script":
        skip |= {".text", ".bytecode", ".header.bytecode_length"}
    skip |= {".travel_destinations[].cell", ".ai_packages[].cell"}
    return frozenset(skip)


# The String GameSettings that hold a cell name, an identity, not text:
# what an unnamed exterior shows, and the cell a new game starts in, which
# OpenMW reads only in its editor (research/2/F12).
CELL_GMSTS = frozenset({"sdefaultcellname", "sstartcell"})


def name_slots(rec: Record, last: Record) -> list[tuple[str, str, str]]:
    """(path, ours, master) for each cell name a record holds that is not a
    cell value: a Region's name, and the value of a CELL_GMSTS setting."""
    if rec.get("type") == "Region":
        return [(".name", str(rec.get("name") or ""), str(last.get("name") or ""))]
    if rec.get("type") == "GameSetting" and str(rec.get("id", "")).lower() in CELL_GMSTS:
        return [(".value.data", str((rec.get("value") or {}).get("data") or ""),
                 str((last.get("value") or {}).get("data") or ""))]
    return []


def check_records(masters: list[Layer], plugins: list[Layer],
                  renames: Renames = NO_RENAMES,
                  tally: "collections.Counter[str] | None" = None) -> list[Finding]:
    """The findings of every record that is not world or dialogue; `tally`
    counts the excuses made (DEVS). A travel or AI cell and a Script's
    cell slots are cell values (cell_value); a Region's name and a
    CELL_GMSTS value are cell names (`cell-rename`)."""
    tables: list[dict[Key, Record]] = []
    for layer in masters:
        table: dict[Key, Record] = {}
        for rec in layer.records:
            key = record_key(rec)
            if key is not None and not is_deleted(rec):
                table[key] = rec
        tables.append(table)
    out: list[Finding] = []
    names = [m.name.lower() for m in masters]
    for layer in plugins:
        own = {m.lower() for m in layer.masters}
        for rec in layer.records:
            key = record_key(rec)
            if key is None or is_deleted(rec):
                continue
            found = [t[key] for t in tables if key in t]
            if not found:
                out.append(Finding(key[0], key[1], "<record>", "defined", "no master defines it"))
                continue
            last, earlier = found[-1], found[:-1]
            if tally is not None:
                source = next(n for n, t in zip(reversed(names), reversed(tables)) if key in t)
                if source not in own:
                    count(tally, "expansion")
                if key[0] == "Script" and rec.get("bytecode") != last.get("bytecode"):
                    count(tally, "bytecode")
            leaves: list[tuple[str, Any, Any]] = []
            walk("", rec, last, record_skip(rec), leaves)
            for path, ours, theirs in leaves:
                revert = any(same(ours, lookup(e, path)) for e in earlier)
                out.append(Finding(key[0], key[1], path, show(ours), show(theirs), revert))
            for path, mine_n, theirs_n in name_slots(rec, last):
                if not cell_value(mine_n, theirs_n, True, renames.cells, tally, "cell-rename"):
                    out.append(Finding(key[0], key[1], path, show(mine_n), show(theirs_n)))
            if key[0] == "Script" and logic(rec.get("text", "")) != logic(last.get("text", "")):
                revert = any(logic(rec.get("text", "")) == logic(e.get("text", "")) for e in earlier)
                out.append(Finding(key[0], key[1], ".text(logic)", "", "", revert))
            elif key[0] == "Script" and (bad := ids_diff(rec.get("text", ""), last.get("text", ""),
                                                         renames, tally)):
                revert = any(ids_diff(rec.get("text", ""), e.get("text", ""), renames) is None
                             for e in earlier)
                out.append(Finding(key[0], key[1], ".text(ids)", bad[0], bad[1], revert))
            if key[0] == "Script" and (bad := cells_diff(rec.get("text", ""), last.get("text", ""),
                                                          renames.cells, tally)):
                out.append(Finding(key[0], key[1], ".text(cells)", bad[0], bad[1]))
            # A list of another length is a finding of the walk above.
            for listname in ("travel_destinations", "ai_packages"):
                mine, theirs_l = rec.get(listname) or [], last.get(listname) or []
                if len(mine) == len(theirs_l):
                    for a, b in zip(mine, theirs_l):
                        if not (isinstance(a, dict) and isinstance(b, dict) and ("cell" in a or "cell" in b)):
                            continue
                        if not cell_value(str(a.get("cell", "")), str(b.get("cell", "")), True,
                                          renames.cells, tally):
                            out.append(Finding(key[0], key[1], f".{listname}[].cell",
                                               show(a.get("cell")), show(b.get("cell"))))
    return out


# --- cells ---------------------------------------------------------------

def cell_key(rec: Record) -> str:
    if is_interior(rec):
        return "int:" + str(rec.get("name", "")).lower()
    return "ext:%d,%d" % tuple(rec.get("data", {}).get("grid", [0, 0]))


def pos_key(ref: Record) -> tuple[str, int, int, int]:
    t = ref.get("translation", [0, 0, 0])
    return (str(ref.get("id", "")).lower(), round(t[0]), round(t[1]), round(t[2]))


def owner(layer: Layer, ref: Record) -> str:
    mi = int(ref.get("mast_index", 0))
    return layer.name if mi == 0 else layer.masters[mi - 1]


REF_SKIP = frozenset({".mast_index", ".refr_index", ".destination.cell", ".id"})
# The top-level fields REF_SKIP names, as keys.
REF_TOP_SKIP = frozenset(p[1:] for p in REF_SKIP if p.count(".") == 1)
CELL_DATA_SKIP = frozenset({".references", ".type", ".name", ".flags"})


def ref_diff(ours: Record, van: Record) -> list[tuple[str, Any, Any]]:
    a, b = dict(ours), dict(van)
    for d in (a, b):   # explicit tes3conv defaults equal absence
        if d.get("object_count") == 1:
            d.pop("object_count")
    # Most references are untouched copies: when every field `walk` would
    # visit is skipped or equal, it would find no leaf.
    if all(k in REF_TOP_SKIP or a.get(k, "<missing>") == b.get(k, "<missing>")
           for keys in ((k for k in a if not k.startswith("_")), b) for k in keys):
        return []
    leaves: list[tuple[str, Any, Any]] = []
    walk("", a, b, REF_SKIP, leaves)
    return leaves


def interiors(layers: Iterable[Layer]) -> set[str]:
    """The folded names of the live interior Cells `layers` hold."""
    return {str(rec.get("name", "")).lower() for layer in layers for rec in layer.records
            if rec.get("type") == "Cell" and is_interior(rec) and not is_deleted(rec)}


def grid_key(rec: Record, inside: set[str]) -> str:
    """The cell a path grid belongs to, by OpenMW's rule
    (references/openmw/apps/openmw/mwworld/store.cpp#Store<ESM::Pathgrid>::load):
    an interior's when its grid is (0,0) and its `cell` names an interior
    of the load order (`inside`), else the exterior's at its grid, whose
    `cell` holds the cell's or its region's name."""
    grid = tuple((rec.get("data") or {}).get("grid", [0, 0]))
    cell = str(rec.get("cell") or "").lower()
    return "int:" + cell if grid == (0, 0) and cell in inside else "ext:%d,%d" % grid


def vanilla_world(masters: list[Layer]) -> tuple[dict[str, dict[RefNum, Record]], dict[str, Record], dict[str, Record]]:
    refs: dict[str, dict[RefNum, Record]] = collections.defaultdict(dict)
    cells: dict[str, Record] = {}
    grids: dict[str, Record] = {}
    inside = interiors(masters)
    for layer in masters:
        for rec in layer.records:
            if rec.get("type") == "Cell":
                k = cell_key(rec)
                cells[k] = rec
                for ref in rec.get("references", []) or []:
                    num = (owner(layer, ref), int(ref["refr_index"]))
                    if ref.get("deleted"):
                        refs[k].pop(num, None)
                    else:
                        refs[k][num] = ref
            elif rec.get("type") == "PathGrid":
                grids[grid_key(rec, inside)] = rec
    return refs, cells, grids


def clone_map(masters: list[Layer], plugins: list[Layer],
              van_refs: dict[str, dict[RefNum, Record]] | None = None) -> dict[str, str]:
    """English interior name -> Spanish clone name (both folded), by the
    clone that shares the most (object, position) pairs; `van_refs` is
    vanilla_world's, when the caller has it."""
    if van_refs is None:
        van_refs = vanilla_world(masters)[0]
    stubs: set[str] = set()
    index: dict[tuple[str, int, int, int], set[str]] = collections.defaultdict(set)
    for layer in plugins:
        for rec in layer.records:
            if rec.get("type") != "Cell" or not is_interior(rec):
                continue
            if is_deleted(rec):
                stubs.add(str(rec.get("name", "")).lower())
                continue
            for ref in rec.get("references", []) or []:
                if int(ref.get("mast_index", 0)) == 0 and not ref.get("deleted"):
                    index[pos_key(ref)].add(str(rec.get("name", "")).lower())
    out: dict[str, str] = {}
    for name in stubs:
        votes: collections.Counter[str] = collections.Counter()
        for ref in van_refs.get("int:" + name, {}).values():
            for c in index.get(pos_key(ref), set()):
                if c not in stubs:
                    votes[c] += 1
        if votes:
            out[name] = votes.most_common(1)[0][0]
    return out


def clone_own(records: list[tuple[Layer, Record]]) -> list[tuple[Layer, Record]]:
    """The live references a renamed interior's clone records create, each
    with the plugin that owns it, in plugin and record order."""
    return [(layer, ref) for layer, rec in records for ref in rec.get("references", []) or []
            if int(ref.get("mast_index", 0)) == 0 and not ref.get("deleted")]


def pair_clone_refs(vanilla: dict[RefNum, Record], own: list[Record]) -> dict[RefNum, int]:
    """Each vanilla reference of a renamed interior -> the position in `own`
    (the clone's references, `clone_own`) of the one that re-creates it: by
    object and position (pos_key), the vanilla RefNums in sorted order, each
    taking the first such reference not taken yet. A vanilla reference with
    none is left out."""
    free: dict[tuple[str, int, int, int], list[int]] = collections.defaultdict(list)
    for i, ref in enumerate(own):
        free[pos_key(ref)].append(i)
    out: dict[RefNum, int] = {}
    for num, v in sorted(vanilla.items()):
        cands = free.get(pos_key(v))
        if cands:
            out[num] = cands.pop(0)
    return out


@dataclass(frozen=True)
class CloneRef:
    """A clone's reference that re-creates a vanilla one: the plugin that
    owns it and the reference."""
    file: str
    ref: Record


def clone_refs(vanilla: dict[RefNum, Record],
               records: list[tuple[Layer, Record]]) -> dict[RefNum, CloneRef]:
    """Each vanilla reference of a renamed interior (by RefNum) -> the clone's
    reference that re-creates it, over the clone's records in load order,
    paired as check_cells pairs them (pair_clone_refs)."""
    own = clone_own(records)
    paired = pair_clone_refs(vanilla, [ref for _l, ref in own])
    return {num: CloneRef(own[i][0].name, own[i][1]) for num, i in paired.items()}


def door_diff(ref: Record, van: Record, cells: CellPairs,
              tally: "collections.Counter[str] | None" = None) -> tuple[str, Any, Any] | None:
    """A door's destination cell against the vanilla reference's, a cell
    value (cell_value); ref_diff compares the rest of the destination."""
    mine, theirs = ref.get("destination"), van.get("destination")
    if not mine or not theirs:  # one added or dropped is ref_diff's
        return None
    a, b = str(mine.get("cell") or ""), str(theirs.get("cell") or "")
    return None if a == b or cell_value(a, b, True, cells, tally) else (".destination.cell", a, b)


def check_cells(masters: list[Layer], plugins: list[Layer], clone: dict[str, str],
                tally: "collections.Counter[str] | None" = None,
                world: tuple[dict[str, dict[RefNum, Record]], dict[str, Record],
                             dict[str, Record]] | None = None,
                cells: CellPairs = NO_CELLS) -> list[Finding]:
    """The findings of every cell and path grid. A cell's or path grid's
    name is a cell name: a named exterior's and an exterior grid's equal
    the master's at the same grid, or rename it. A DELETED cell, a live
    interior or an interior path grid no master defines is a finding
    unless it is a rename: the DELETED name a renamed master interior's,
    the live one its Spanish name. `tally` counts each rename under
    `cell-rename`, and each door destination `cells` renames under
    `cell-value`. `world` is vanilla_world's, when the caller has it."""
    van_refs, van_cell, van_grid = world if world is not None else vanilla_world(masters)
    out: list[Finding] = []
    live: dict[str, list[tuple[Layer, Record]]] = collections.defaultdict(list)
    grids: dict[str, list[Record]] = collections.defaultdict(list)
    inside = interiors(list(masters) + list(plugins))

    def renamed_interior(name: str) -> bool:
        return any("int:" + en in van_cell for en in cells.english_of(name))

    for layer in plugins:
        for rec in layer.records:
            if rec.get("type") == "PathGrid":
                grids[grid_key(rec, inside)].append(rec)
            elif rec.get("type") == "Cell" and not is_deleted(rec):
                live[cell_key(rec)].append((layer, rec))
            elif rec.get("type") == "Cell":
                name = str(rec.get("name") or "")
                if cell_key(rec) in van_cell and cells.renames(name):
                    count(tally, "cell-rename")
                else:
                    out.append(Finding("Cell", cell_key(rec), "<deleted>", show(name),
                                       "no master interior a rename replaces"))
    cell_skip = CELL_DATA_SKIP

    def data_diff(k: str, rec: Record, van: Record, label: str) -> None:
        skip = cell_skip | ({".data.grid"} if is_interior(van) else set())
        leaves: list[tuple[str, Any, Any]] = []
        walk("", rec, van, frozenset(skip), leaves)
        for path, a, b in leaves:
            out.append(Finding("Cell", label, path, show(a), show(b)))

    for k, entries in sorted(live.items()):
        for layer, rec in entries:
            for ref in rec.get("references", []) or []:
                if int(ref.get("mast_index", 0)) == 0 or ref.get("deleted"):
                    continue
                num = (owner(layer, ref), int(ref["refr_index"]))
                v = van_refs.get(k, {}).get(num)
                if v is None:
                    out.append(Finding("Cell", k, f"{num[0]}#{num[1]}", str(ref.get("id")), "no vanilla reference"))
                    continue
                door = door_diff(ref, v, cells, tally)
                for path, a, b in ref_diff(ref, v) + ([door] if door else []):
                    out.append(Finding("Cell", k, f"{num[0]}#{num[1]} {ref.get('id')}{path}", show(a), show(b)))
            if k in van_cell:
                data_diff(k, rec, van_cell[k], k)
                mine_n, theirs_n = str(rec.get("name") or ""), str(van_cell[k].get("name") or "")
                if not cell_value(mine_n, theirs_n, True, cells, tally, "cell-rename"):
                    out.append(Finding("Cell", k, ".name", show(mine_n), show(theirs_n)))
            elif k.startswith("int:") and renamed_interior(str(rec.get("name") or "")):
                count(tally, "cell-rename")
            elif k.startswith("int:"):
                out.append(Finding("Cell", k, "<record>", "defined", "no master defines it"))
    for k, found in sorted(grids.items()):
        vg = van_grid.get(k)
        for g in found:
            if vg is not None:
                if not same({x: y for x, y in g.items() if x not in ("cell", "type")},
                            {x: y for x, y in vg.items() if x not in ("cell", "type")}):
                    out.append(Finding("PathGrid", k, "<grid>", "differs", "vanilla"))
                mine_n, theirs_n = str(g.get("cell") or ""), str(vg.get("cell") or "")
                if not cell_value(mine_n, theirs_n, True, cells, tally, "cell-rename"):
                    out.append(Finding("PathGrid", k, ".cell", show(mine_n), show(theirs_n)))
            elif k.startswith("int:") and renamed_interior(k[4:]):
                count(tally, "cell-rename")
            else:
                out.append(Finding("PathGrid", k, "<record>", "defined", "no master defines it"))
    for name, cname in sorted(clone.items()):
        k, ck = "int:" + name, "int:" + cname
        label = f"{k} -> {cname}"
        vrefs = van_refs.get(k, {})
        own = [ref for _l, ref in clone_own(live.get(ck, []))]
        paired = pair_clone_refs(vrefs, own)
        used = set(paired.values())
        for num, v in sorted(vrefs.items()):
            if num not in paired:
                out.append(Finding("Cell", label, f"{num[0]}#{num[1]} {v.get('id')}", "missing", show(v.get("translation"))))
                continue
            door = door_diff(own[paired[num]], v, cells, tally)
            for path, a, b in ref_diff(own[paired[num]], v) + ([door] if door else []):
                out.append(Finding("Cell", label, f"{num[0]}#{num[1]} {v.get('id')}{path}", show(a), show(b)))
        for i, ref in enumerate(own):
            if i not in used:
                out.append(Finding("Cell", label, f"#{ref.get('refr_index')} {ref.get('id')}", "added", show(ref.get("translation"))))
        if k in van_cell:
            for _l, rec in live.get(ck, []):
                data_diff(k, rec, van_cell[k], label)
        vg = van_grid.get(k)
        cg = grids.get(ck, [])
        if vg is not None and not cg:
            out.append(Finding("PathGrid", label, "<grid>", "missing", "vanilla"))
        for g in cg:
            if vg is None or not same({x: y for x, y in g.items() if x not in ("cell", "type")},
                                      {x: y for x, y in vg.items() if x not in ("cell", "type")}):
                out.append(Finding("PathGrid", label, "<grid>", "differs", "vanilla" if vg else "none"))
    return out


# --- dialogue ------------------------------------------------------------

class Order:
    """OpenMW's info order (components/esm3/infoorder.hpp#InfoOrder::insertInfo)."""

    # A doubly linked list keyed by info id, as the engine keeps it (an id ->
    # list iterator map), so an insert finds its id and its prev_id without
    # scanning the topic.

    def __init__(self) -> None:
        self.info: dict[str, Record] = {}
        self.before: dict[str, str | None] = {}
        self.after: dict[str, str | None] = {}
        self.head: str | None = None
        self.tail: str | None = None
        self.dead: set[str] = set()

    def _unlink(self, iid: str) -> None:
        p, n = self.before.pop(iid), self.after.pop(iid)
        if p is None:
            self.head = n
        else:
            self.after[p] = n
        if n is None:
            self.tail = p
        else:
            self.before[n] = p
        del self.info[iid]

    def _link(self, iid: str, info: Record, at: str | None) -> None:
        """Place info after `at`, or first when `at` is None."""
        n = self.head if at is None else self.after[at]
        self.before[iid], self.after[iid] = at, n
        if at is None:
            self.head = iid
        else:
            self.after[at] = iid
        if n is None:
            self.tail = iid
        else:
            self.before[n] = iid
        self.info[iid] = info

    def insert(self, info: Record) -> None:
        iid, prev = info["id"], info.get("prev_id") or ""
        cur = self.info.get(iid)
        if cur is not None and (cur.get("prev_id") or "") == prev:
            self.info[iid] = info
        else:
            if cur is not None:
                self._unlink(iid)
            # First without a prev_id, after a known prev_id, else last.
            self._link(iid, info, None if not prev else prev if prev in self.info else self.tail)
        (self.dead.add if is_deleted(info) else self.dead.discard)(iid)

    def final(self) -> list[Record]:
        out: list[Record] = []
        at = self.head
        while at is not None:
            if at not in self.dead:
                out.append(self.info[at])
            at = self.after[at]
        return out


def merged_topics(layers: Iterable[Layer]) -> tuple[dict[str, list[Record]], dict[str, Record]]:
    orders: dict[str, Order] = {}
    dials: dict[str, Record] = {}
    for layer in layers:
        cur: Order | None = None
        for rec in layer.records:
            t = rec.get("type")
            if t == "Dialogue":
                key = str(rec["id"]).lower()
                if is_deleted(rec):
                    orders.pop(key, None)
                    dials.pop(key, None)
                    cur = None
                    continue
                cur = orders.setdefault(key, Order())
                dials[key] = rec
            elif t == "DialogueInfo" and cur is not None:
                cur.insert(dict(rec, _layer=layer.name))
            elif t != "DialogueInfo":
                cur = None
    return {k: v.final() for k, v in orders.items()}, dials


def lis_keep(seq: list[int]) -> set[int]:
    tails: list[int] = []
    tails_at: list[int] = []
    parent = [-1] * len(seq)
    for i, v in enumerate(seq):
        k = bisect.bisect_left(tails, v)
        if k == len(tails):
            tails.append(v)
            tails_at.append(i)
        else:
            tails[k] = v
            tails_at[k] = i
        parent[i] = tails_at[k - 1] if k > 0 else -1
    keep: set[int] = set()
    i = tails_at[-1] if tails_at else -1
    while i >= 0:
        keep.add(i)
        i = parent[i]
    return keep


def norm_filters(fs: list[Record], cells: bool = True) -> list[Any]:
    """The filters as compared: ids folded, a cell filter's id masked (a
    cell value, info_cells), or with `cells` false the cell filters
    dropped."""
    return [dict(f, id="" if f.get("filter_type") in CELL_FILTERS else str(f.get("id", "")).lower())
            for f in fs or [] if cells or f.get("filter_type") not in CELL_FILTERS]


def info_cells(rec: Record, last: Record, cells: CellPairs,
               tally: "collections.Counter[str] | None" = None) -> list[tuple[str, Any, Any]]:
    """The cell values where `rec` differs from the master's `last` beyond
    a rename (cell_value): the speaker cell and each Cell or NotCell
    filter's id, matched by prefix, and the result script's cell slots
    (cells_diff). Cell filters that are not as many are a finding."""
    out: list[tuple[str, Any, Any]] = []
    a, b = str(rec.get("speaker_cell") or ""), str(last.get("speaker_cell") or "")
    if a != b and not cell_value(a, b, False, cells, tally):
        out.append((".speaker_cell", rec.get("speaker_cell"), last.get("speaker_cell")))
    fs, gs = rec.get("filters") or [], last.get("filters") or []
    if fs or gs:
        mine = [str(f.get("id") or "") for f in fs if f.get("filter_type") in CELL_FILTERS]
        theirs = [str(f.get("id") or "") for f in gs if f.get("filter_type") in CELL_FILTERS]
        if len(mine) != len(theirs) or not all([cell_value(x, y, False, cells, tally)
                                                for x, y in zip(mine, theirs)]):
            out.append((".filters(cells)", mine, theirs))
    if (bad := cells_diff(rec.get("script_text", ""), last.get("script_text", ""), cells, tally)):
        out.append((".script_text(cells)", bad[0], bad[1]))
    return out


def info_diff(rec: Record, last: Record, sex_split: bool,
              player_split: bool = False,
              renames: Renames = NO_RENAMES,
              tally: "collections.Counter[str] | None" = None,
              cells: bool = True) -> list[tuple[str, Any, Any]]:
    """The non-text fields where `rec` differs from the master's `last`.

    `sex_split` excuses the speaker sex of a line split by speaker sex
    (DEC-0274); `player_split` the `PcSex 0` a line split by player
    sex adds in its last slot (DEC-0388, align.is_split_male); `renames`
    the topic renames a script id may carry (ids_diff) and the cell renames
    a cell value may (info_cells). `tally` counts the renames and a
    Journal entry's changed quest_state. With `cells` false the cell values
    and cell filters are left out, as the choice of a partner needs: until
    research/2 roadmap C1 every renamed value differs from every candidate.
    """
    if player_split:
        rec = dict(rec, filters=list(rec.get("filters") or [])[:-1])
    out: list[tuple[str, Any, Any]] = []
    for f in INFO_IDS:
        if str(rec.get(f, "")).lower() != str(last.get(f, "")).lower():
            out.append(("." + f, rec.get(f), last.get(f)))
    for k in sorted(set(rec.get("data", {})) | set(last.get("data", {}))):
        if k == "speaker_sex" and sex_split:
            continue
        if not same(rec.get("data", {}).get(k), last.get("data", {}).get(k)):
            out.append((".data." + k, rec.get("data", {}).get(k), last.get("data", {}).get(k)))
    if not same(str(rec.get("sound_path", "")), str(last.get("sound_path", ""))):
        out.append((".sound_path", rec.get("sound_path"), last.get("sound_path")))
    if not same(norm_filters(rec.get("filters", []), cells), norm_filters(last.get("filters", []), cells)):
        out.append((".filters", rec.get("filters"), last.get("filters")))
    if cells:
        out += info_cells(rec, last, renames.cells, tally)
    if logic(rec.get("script_text", "")) != logic(last.get("script_text", "")):
        out.append((".script_text(logic)", rec.get("script_text"), last.get("script_text")))
    elif (bad := ids_diff(rec.get("script_text", ""), last.get("script_text", ""), renames, tally)):
        out.append((".script_text(ids)", bad[0], bad[1]))
    if rec.get("quest_state") != last.get("quest_state"):
        if rec.get("data", {}).get("dialogue_type") != "Journal":
            out.append((".quest_state", rec.get("quest_state"), last.get("quest_state")))
        else:
            count(tally, "journal-flags")
    return out


def copy_of(rec: Record, by_id: dict[str, Record]) -> Record | None:
    """The original a Female copy follows (DEC-0274): it is chained
    after the original or after another copy of it, speaks for Female
    speakers, and equals the original in every other non-text field."""
    prev = by_id.get(str(rec.get("prev_id") or ""))
    if prev is not None:
        # The female twin of a line split by player sex (DEC-0388)
        # copies the line right before it.
        twin = align.player_sex_copy_of(rec, prev)
        if twin is not None:
            return prev
    if rec.get("data", {}).get("speaker_sex") != "Female":
        return None
    seen: set[str] = set()
    while prev is not None and prev["id"] not in seen:
        seen.add(prev["id"])
        before = by_id.get(str(prev.get("prev_id") or ""))
        if align.player_sex_copy_of(prev, before) is not None:
            prev = before  # a female twin in the chain is no sibling
            continue
        if prev.get("data", {}).get("speaker_sex") == "Male":
            return prev if not info_diff(rec, prev, True) else None
        if prev.get("data", {}).get("speaker_sex") != "Female":
            return None
        prev = by_id.get(str(prev.get("prev_id") or ""))
    return None


def topic_infos(layer: Layer) -> dict[str, dict[str, Record]]:
    """A plugin's infos by lowercased topic, then id: the engine resolves a
    prev_id inside its topic, and Bethesda reused some INFO ids across topics."""
    out: dict[str, dict[str, Record]] = collections.defaultdict(dict)
    topic = ""
    for rec in layer.records:
        if rec.get("type") == "Dialogue":
            topic = str(rec["id"]).lower()
        elif rec.get("type") == "DialogueInfo":
            out[topic][rec["id"]] = rec
    return out


def split_order(infos: list[Record]) -> list[Finding]:
    """A line split by player sex whose twin does not follow it in the merged
    order (DEC-0388): a later plugin moved a line between the halves.

    The English order check skips the twin, so it cannot see this.
    """
    out: list[Finding] = []
    ids = {i["id"] for i in infos}
    for n, info in enumerate(infos):
        twin = align.twin_id(str(info["id"]))
        if align.pc_sex(info) != 0 or twin not in ids:
            continue
        after = infos[n + 1]["id"] if n + 1 < len(infos) else ""
        if after != twin:
            out.append(Finding("DialogueInfo", info["id"], ".prev_id(split)", show(after),
                               f"its twin {twin} must follow it"))
    return out


def dangling_links(masters: list[Layer], plugins: list[Layer]) -> list[Finding]:
    """Each plugin info link naming no info of its topic in any file.

    OpenMW orders by prev_id alone, and puts an info whose prev_id it cannot
    find last, so the order check can pass by luck; it never reads next_id.
    The Construction Set reports both (research/1/F19, TOOL-0562).
    """
    known: set[Key] = set()
    for layer in list(masters) + list(plugins):
        for topic, infos in topic_infos(layer).items():
            known.update((topic, iid) for iid in infos)
    out: list[Finding] = []
    for layer in plugins:
        for topic, infos in topic_infos(layer).items():
            for iid, rec in infos.items():
                for f in ("prev_id", "next_id"):
                    link = str(rec.get(f) or "")
                    if link and (topic, link) not in known:
                        out.append(Finding("DialogueInfo", iid, f".{f}(link)", show(link),
                                           "names no info in its topic"))
    return out


def check_dialogue(masters: list[Layer], plugins: list[Layer],
                   refit: dict[int, tuple[str, str, str]], es_to_en: dict[str, set[str]],
                   cells: CellPairs = NO_CELLS,
                   tally: "collections.Counter[str] | None" = None) -> list[Finding]:
    """The findings of every topic and info; `tally` counts the excuses made
    (DEVS), `cells` the cell renames a cell value may carry."""
    out: list[Finding] = []
    renames = Renames(es_to_en, cells)
    en_order, en_dials = merged_topics(masters)
    by_info_id: dict[str, list[tuple[str, Record]]] = collections.defaultdict(list)
    for topic, infos in en_order.items():
        for info in infos:
            by_info_id[info["id"]].append((topic, info))
    journal_index: dict[str, set[int]] = collections.defaultdict(set)
    for topic, infos in en_order.items():
        if en_dials[topic].get("dialogue_type") == "Journal":
            for info in infos:
                journal_index[topic].add(int(info.get("data", {}).get("disposition", 0)))
    es_order, es_dials = merged_topics(list(masters) + list(plugins))
    for topic, infos in es_order.items():
        if es_dials[topic].get("dialogue_type") == "Journal":
            for info in infos:
                journal_index[topic].add(int(info.get("data", {}).get("disposition", 0)))
    # pairing of every plugin info. A split male line is paired with its
    # `PcSex 0` slot excused, so the slot cannot tip the choice between two
    # topics that reuse its id; its female twin takes the same partner, and
    # with it the male line's excuses (a journal index the English writes).
    # The partner is the fewest differences across topics, with no
    # same-topic limit or tiebreak: Bethesda shipped some lines under two
    # topics ("pilgrimage" and its typo "pligrimage"), and a topic limit
    # moved such a line onto the typo's filters and made new drift.
    partner: dict[int, tuple[str, Record]] = {}
    twins: set[int] = set()
    for layer in plugins:
        topic = ""
        before: Record | None = None
        for n, rec in enumerate(layer.records):
            prev, before = before, (rec if rec.get("type") == "DialogueInfo" else None)
            if rec.get("type") == "Dialogue":
                topic = str(rec["id"]).lower()
                if is_deleted(rec):
                    count(tally, "topic-rename")
                else:
                    if len(es_to_en.get(topic, ())) > 1:
                        count(tally, "topic-merge")
                    mine = rec.get("dialogue_type")
                    for en in sorted(es_to_en.get(topic, set()) | {topic}):
                        if en in en_dials and en_dials[en].get("dialogue_type") != mine:
                            out.append(Finding("Dialogue", topic, ".dialogue_type", show(mine),
                                               show(en_dials[en].get("dialogue_type"))))
                continue
            if rec.get("type") != "DialogueInfo" or is_deleted(rec):
                continue
            if prev is not None and align.player_sex_copy_of(rec, prev) is not None:
                twins.add(id(rec))
                if id(prev) in partner:
                    partner[id(rec)] = partner[id(prev)]
                continue
            following = layer.records[n + 1] if n + 1 < len(layer.records) else None
            split = align.is_split_male(rec, following)
            cands = by_info_id.get(rec["id"], [])
            if not cands and id(rec) in refit:
                _t, en_topic, en_id = refit[id(rec)]
                cands = [(t, i) for t, i in by_info_id.get(en_id, []) if t == en_topic] or \
                        [(en_topic, i) for i in [x for _t, x in by_info_id.get(en_id, [])]]
                count(tally, "topic-rename", 1 if cands else 0)
            if len(cands) == 1:
                partner[id(rec)] = cands[0]
            elif cands:
                partner[id(rec)] = min(cands, key=lambda c: len(info_diff(rec, c[1], True, split, renames,
                                                                          cells=False)))
    # field comparison, with Female copies and their originals; every key is
    # (topic, id), since an INFO id is unique only inside its topic
    copy_ids: set[Key] = set()
    for layer in plugins:
        by_id = topic_infos(layer)
        has_copy: set[Key] = set()
        copies: dict[Key, Record] = {}
        player_split: set[Key] = set()
        topic = ""
        for n, rec in enumerate(layer.records):
            if rec.get("type") == "Dialogue":
                topic = str(rec["id"]).lower()
            if rec.get("type") != "DialogueInfo":
                continue
            following = layer.records[n + 1] if n + 1 < len(layer.records) else None
            if align.is_split_male(rec, following):
                player_split.add((topic, rec["id"]))
            if id(rec) not in partner or id(rec) in twins:
                orig = copy_of(rec, by_id.get(topic, {}))
                if orig is not None:
                    if align.player_sex_copy_of(rec, orig) is None:
                        has_copy.add((topic, orig["id"]))
                        count(tally, "speaker-sex")
                    else:
                        count(tally, "player-sex")
                        count(tally, "voiced-twin", 1 if orig.get("sound_path") else 0)
                    copies[(topic, rec["id"])] = orig
        copy_ids |= set(copies)
        topic = ""
        for rec in layer.records:
            if rec.get("type") == "Dialogue":
                topic = str(rec["id"]).lower()
                continue
            if rec.get("type") != "DialogueInfo" or is_deleted(rec):
                continue
            p = partner.get(id(rec))
            theirs = set(journal_writes(p[1].get("script_text", ""))) if p else set()
            for name, index in journal_writes(rec.get("script_text", "")):
                if (name, index) not in theirs and name in journal_index and index not in journal_index[name]:
                    out.append(Finding("DialogueInfo", rec["id"], ".script_text(journal)",
                                       f"{name} {index}", "no such journal index"))
            if tally is not None and "@" in str(rec.get("text") or "") \
                    and markers.has_marker(str(rec["text"])):
                count(tally, "markers")
            if (topic, rec["id"]) in copies:
                # A copy equals its original (copy_of), so its cell values
                # take the master slots of the first partner up its chain.
                up: Record | None = copies[(topic, rec["id"])]
                climbed: set[int] = set()
                while p is None and up is not None and id(up) not in climbed:
                    climbed.add(id(up))
                    p = partner.get(id(up))
                    up = copies.get((topic, up["id"]))
                for path, a, b in info_cells(rec, p[1], renames.cells, tally) if p else []:
                    out.append(Finding("DialogueInfo", rec["id"], path, show(a), show(b)))
                continue
            if p is None:
                out.append(Finding("DialogueInfo", rec["id"], "<info>", topic, "no English partner"))
                continue
            split = (topic, rec["id"]) in has_copy and rec.get("data", {}).get("speaker_sex") == "Male"
            for path, a, b in info_diff(rec, p[1], split, (topic, rec["id"]) in player_split,
                                        renames, tally):
                out.append(Finding("DialogueInfo", rec["id"], path, show(a), show(b)))
    # Script records' journal writes the master's script does not make
    master_scripts = {str(r.get("id", "")).lower(): r for layer in masters for r in layer.records
                      if r.get("type") == "Script"}
    for layer in plugins:
        for rec in layer.records:
            if rec.get("type") == "Script":
                m = master_scripts.get(str(rec.get("id", "")).lower())
                theirs = set(journal_writes(m.get("text", ""))) if m else set()
                for name, index in journal_writes(rec.get("text", "")):
                    if (name, index) not in theirs and name in journal_index and index not in journal_index[name]:
                        out.append(Finding("Script", str(rec.get("id")), ".text(journal)",
                                           f"{name} {index}", "no such journal index"))
    out.extend(dangling_links(masters, plugins))
    # order
    refit_by_id: dict[Key, tuple[str, str]] = {}
    for layer in plugins:
        topic = ""
        for rec in layer.records:
            if rec.get("type") == "Dialogue":
                topic = str(rec["id"]).lower()
            elif rec.get("type") == "DialogueInfo" and id(rec) in refit:
                refit_by_id[(topic, rec["id"])] = (refit[id(rec)][1], refit[id(rec)][2])
    en_pos = {t: {i["id"]: n for n, i in enumerate(infos)} for t, infos in en_order.items()}
    for topic, infos in sorted(es_order.items()):
        out.extend(split_order(infos))
        targets = sorted(es_to_en.get(topic, set()) | ({topic} if topic in en_order else set()))
        per: dict[str, list[tuple[int, Record]]] = collections.defaultdict(list)
        for info in infos:
            if (topic, info["id"]) in copy_ids:
                continue
            et, eid = refit_by_id.get((topic, info["id"]), ("", info["id"]))
            for t in ([et] if et else targets):
                if t in en_pos and eid in en_pos[t]:
                    per[t].append((en_pos[t][eid], info))
                    break
        for t, seq in per.items():
            keep = lis_keep([p for p, _i in seq])
            for n, (_p, info) in enumerate(seq):
                if n not in keep:
                    out.append(Finding("DialogueInfo", info["id"], ".prev_id(order)",
                                       show(info.get("prev_id")), f"out of the English order of '{t}'"))
    return out


# --- driver --------------------------------------------------------------

def load(path: str) -> list[Record]:
    data = shared.parsed(path)  # the loader's parse in a forked check
    return data if isinstance(data, list) else [data]


def header_masters(recs: list[Record]) -> list[str]:
    for rec in recs:
        if rec.get("type") in ("Header", "TES3"):
            return [name for name, _size in (rec.get("masters") or [])]
    return []


def load_masters(dumps: list[tuple[str, str]]) -> list[Layer]:
    """The English masters in load order, from (master, dump path) pairs."""
    out: list[Layer] = []
    for m, path in dumps:
        data = load_english(path)
        recs = data if isinstance(data, list) else [data]
        out.append(Layer(m + ".esm", header_masters(recs), [r for r in recs if r.get("type") not in ("Header", "TES3")]))
    return out


def load_plugin(root: str) -> Layer:
    masters = header_masters(load(os.path.join(root, "00_Header.json")))
    recs: list[Record] = []
    paths: list[str] = []
    for entry in sorted(os.listdir(root)):
        p = os.path.join(root, entry)
        files = [os.path.join(p, f) for f in sorted(os.listdir(p)) if f.endswith(".json")] if os.path.isdir(p) \
            else ([p] if entry.endswith(".json") and entry != "00_Header.json" else [])
        for f in files:
            got = load(f)
            recs.extend(got)
            paths.extend([f] * len(got))
    return Layer(os.path.basename(os.path.normpath(root)) + ".esp", masters, recs, paths)


def refit_pairs(masters: list[Layer], plugins: list[Layer], roots: list[str],
                registry: str) -> dict[int, tuple[str, str, str]]:
    """The re-created Spanish infos paired by cell_parity.refit_keys, over the
    records already loaded (the masters' headers left out change nothing:
    refit_keys reads only dialogue)."""
    from tools.checks import cell_parity  # noqa: E402
    from tools.layout import tree  # noqa: E402
    from tools.links import topics  # noqa: E402
    names = [layer.name.removesuffix(".esm") for layer in masters]
    dumps = {m + ".json": layer.records for m, layer in zip(names, masters)}
    corpus: dict[str, list[Record]] = {}
    file_master: dict[str, str] = {m + ".json": m for m in names}
    for layer, root in zip(plugins, roots):
        by_path: dict[str, list[Record]] = collections.defaultdict(list)
        for path, rec in zip(layer.paths, layer.records):
            by_path[path].append(rec)
        # refit_keys keys on id(record), so it must see these very objects
        master = tree().plugin_master(root) if by_path else ""
        for path, recs in by_path.items():
            corpus[path] = recs
            file_master[path] = master
    return cell_parity.refit_keys(dumps, corpus, topics.read_registry(registry), file_master)


def registry_map(path: str) -> dict[str, set[str]]:
    """Spanish topic id -> the English topic ids topics.tsv pairs it with (folded)."""
    from tools.links import topics  # noqa: E402
    out: dict[str, set[str]] = collections.defaultdict(set)
    for row in topics.read_registry(path).rows:
        if row.topic_es and row.topic_en:
            out[row.topic_es.lower()].add(row.topic_en.lower())
    return out


def rename_pairs(rows: Iterable[tuple[str, str]], masters: list[Layer],
                 plugins: list[Layer]) -> list[tuple[str, str]]:
    """Core's (English, Spanish) cell renames, folded (plan/261112-2029 D6):
    the `cell-names` table's rows, and each Region's and
    `sDefaultCellname`'s last master value with the plugins' last, which
    are what an unnamed exterior shows. The last two come from the plugins
    themselves until their rows join the table at research/2 roadmap C1."""
    out = [(en.lower(), es.lower()) for en, es in rows]
    names: list[dict[str, str]] = [{}, {}]
    for n, layers in enumerate((masters, plugins)):
        for layer in layers:
            for rec in layer.records:
                t, rid = rec.get("type"), str(rec.get("id", "")).lower()
                if t == "Region" and rec.get("name"):
                    names[n]["region:" + rid] = str(rec["name"]).lower()
                elif t == "GameSetting" and rid == "sdefaultcellname":
                    names[n][rid] = str((rec.get("value") or {}).get("data") or "").lower()
    out += [(names[0][key], es) for key, es in names[1].items() if key in names[0]]
    return out


def check(masters: list[Layer], plugins: list[Layer], refit: dict[int, tuple[str, str, str]],
          es_to_en: dict[str, set[str]],
          tally: "collections.Counter[str] | None" = None,
          cells: CellPairs = NO_CELLS) -> list[Finding]:
    """Every finding of the plugins against the masters; `tally` counts the
    excuses made, each plugin's Header among them (DEVS); `cells` holds the
    cell renames a cell value may carry (rename_pairs)."""
    world = vanilla_world(masters)
    clone = clone_map(masters, plugins, world[0])
    count(tally, "header", len(plugins))
    return (check_records(masters, plugins, Renames(es_to_en, cells), tally)
            + check_cells(masters, plugins, clone, tally, world, cells)
            + check_dialogue(masters, plugins, refit, es_to_en, cells, tally))


def world_diff(world: World, ours: Record, source: Record, our_masters: list[str],
               source_masters: list[str],
               tally: "collections.Counter[str] | None" = None) -> list[Finding]:
    """A mod layer's cell or path grid against its source record
    (tools/mods/cells.py, plan G7). The name may be the parent's name of the
    same cell (`cell-rename`); every other field is the source's. Each
    reference pairs with the source's by RefNum, a renamed interior's
    through the clone's references that re-create the vanilla ones
    (`clone-ref`: the RefNum is the clone's), and differs only in a door
    destination the parent renames (`cell-rename`). `world` is the layer's
    tools/mods/cells.py#World."""
    kind = str(ours.get("type"))
    name_field = "cell" if kind == "PathGrid" else "name"
    label = str(ours.get(name_field) or "%d,%d" % tuple((ours.get("data") or {}).get("grid", [0, 0])))
    out: list[Finding] = []
    if str(ours.get(name_field) or "") != str(source.get(name_field) or ""):
        count(tally, "cell-rename")
    leaves: list[tuple[str, Any, Any]] = []
    walk("", {k: v for k, v in ours.items() if k != "references"},
         {k: v for k, v in source.items() if k != "references"},
         frozenset({"." + name_field}), leaves)
    out += [Finding(kind, label, path, show(a), show(b)) for path, a, b in leaves]
    if kind != "Cell":
        return out
    english = str(source.get("name") or "")
    back: dict[tuple[str, int], tuple[str, int]] = {}
    if is_interior(source) and english.lower() in world.clones:
        for num, found in world.clone_refs(english).items():
            back[(found.file.lower(), int(found.ref.get("refr_index") or 0))] = (
                num[0].lower(), num[1])

    def num_of(ref: Record, masters: list[str], own: str) -> tuple[str, int]:
        index = int(ref.get("mast_index") or 0)
        return (masters[index - 1].lower() if 0 < index <= len(masters) else own,
                int(ref.get("refr_index") or 0))

    theirs = {num_of(ref, source_masters, "<mod>"): ref for ref in source.get("references") or []}
    seen: set[tuple[str, int]] = set()
    for ref in ours.get("references") or []:
        num = num_of(ref, our_masters, "<mod>")
        if num in back:
            num = back[num]
            count(tally, "clone-ref")
        seen.add(num)
        partner = theirs.get(num)
        shown = f"{num[0]}#{num[1]} {ref.get('id')}"
        if partner is None:
            out.append(Finding(kind, label, shown, "defined", "no source reference"))
            continue
        diffs: list[tuple[str, Any, Any]] = []
        walk("", ref, partner, frozenset({".mast_index", ".refr_index", ".destination.cell"}),
             diffs)
        out += [Finding(kind, label, shown + path, show(a), show(b)) for path, a, b in diffs]
        mine_d = str((ref.get("destination") or {}).get("cell") or "")
        their_d = str((partner.get("destination") or {}).get("cell") or "")
        if mine_d.lower() != their_d.lower():
            if world.interior_name(their_d).lower() == mine_d.lower():
                count(tally, "cell-rename")
            else:
                out.append(Finding(kind, label, shown + ".destination.cell", show(mine_d),
                                   show(their_d)))
    out += [Finding(kind, label, f"{num[0]}#{num[1]} {ref.get('id')}", "missing",
                    "a source reference")
            for num, ref in theirs.items() if num not in seen]
    return out


def mod_findings(layer: str, tally: "collections.Counter[str] | None" = None) -> list[Finding]:
    """A mod layer's findings (plan D7, I2): the English side is the
    masters plus the pinned source, the Spanish side the layer's plugin, and
    each emitted record is compared with the source record it maps from
    (tools/mods/generate.py#mapped_key). Only the mapped classes may differ:
    topic and INFO ids, prev_id and next_id (the `load-order` check's), cell
    values by a rename of the parent's (`cell-value`, CellPairs over
    tools/mods/renames.py#Maps.cell_pairs), hidden script ids by a mapped
    rename, and a cell
    or path grid's names and a renamed interior's RefNums (`world_diff`). Each
    half of a line the parent splits by sex (generate.mapped_keys) may also
    add the split's `PcSex` filter and speaker sex, and a twin on its own
    clip its path. The layer's declared changes (tools/mods/overrides.py)
    are the source's logic for it: its dropped filter slots, a Say's sound
    file it changes, and the copies
    it deletes to keep a line whole are not compared, and the halves of a
    line it splits by player sex itself are held as a parent's split. Only
    the layer's records are read, so the parent's findings and keep rows
    stay the parent's (plan I6). `tally` counts the excuses made (DEVS):
    the header, each half's split excuse, and each override by its entry."""
    from tools.layout import tree  # noqa: E402
    from tools.mods import generate, merge, source as mod_source  # noqa: E402
    from tools.mods.renames import Maps  # noqa: E402
    layout = tree()
    maps = Maps(layout, layer)
    src = mod_source.load(layout, layer)
    built = generate.read_built(layout, layer)
    plain = ("Header", "TES3")
    masters = [Layer(f.name, f.masters, f.records) for f in maps.english_files]
    source_records: list[Record] = []
    for rec in src.records:
        if rec.get("type") in plain:
            continue
        if rec.get("type") == "Script" and maps.overrides.of(pin := mod_source.record_key(rec, "")):
            # A declared change to a Say's sound file is the source's logic
            # for the layer (tools/mods/overrides.py).
            rec = dict(rec, text=maps.overrides.script_text(pin, str(rec.get("text") or "")))
            for row in maps.overrides.of(pin):
                count(tally, f"override {row.dev}")
        source_records.append(rec)
    masters.append(Layer(src.pin.file, header_masters(src.records), source_records))
    # The pinned source counts as a master the plugin names. The build's
    # records stand in its place, under its name (tools/layout.py#Layer.mod).
    plugin = Layer(str(layout.layer(layer).mod), header_masters(built) + [src.pin.file],
                   [r for r in built if r.get("type") not in plain])
    src_masters = header_masters(src.records)
    # The parent's renames, and the layer's own Region names, which come
    # from its plugin as core's do (rename_pairs) until roadmap C2.
    renames = Renames(maps.es_to_en, CellPairs(lambda: rename_pairs(maps.cell_pairs, masters,
                                                                    [plugin])))
    count(tally, "header")
    out = check_records(masters, [plugin], renames, tally)
    partners: dict[tuple[str, ...], Record] = {}
    # The halves of the lines the parent splits by sex (generate.mapped_keys):
    # each may add the split's PcSex filter in its last slot and its speaker sex.
    halves: set[tuple[str, ...]] = set()
    # The copies the layer deletes to keep a split line whole: no logic of
    # the source's is left in them to compare (tools/mods/overrides.py).
    dropped: set[tuple[str, ...]] = set()
    # The halves of the lines the layer splits by player sex itself: their
    # excuse is the override row's entry, counted once per row below.
    own_split: set[tuple[str, ...]] = set()
    for rec, dial in generate.emitted_source(layout, layer, src.records):
        states = generate.mapped_states(maps, rec, dial)
        keys = [key for key, _gone in states]
        if rec.get("type") == "DialogueInfo" and dial is not None:
            # A declared change to the mod's filters is the source's logic
            # for the layer (tools/mods/overrides.py).
            pin = mod_source.record_key(rec, str(dial.get("id")))
            if maps.overrides.of(pin):
                rec = dict(rec, filters=maps.overrides.filters(pin, rec))
                for row in maps.overrides.of(pin):
                    count(tally, f"override {row.dev}")
                if maps.overrides.split(pin) is not None:
                    own_split.update(keys)
            # A line the mod moves within one voice keeping its words stays
            # on the master's clip (generate.own_clip).
            kept = generate.own_clip(maps, rec, dial) if not merge.deleted(rec) else None
            if kept is not None:
                rec = dict(rec, sound_path=kept)
                count(tally, "own-clip")
            if not merge.deleted(rec):
                dropped.update(key for key, gone in states if gone)
        partners.update((key, rec) for key in keys)
        if rec.get("type") == "DialogueInfo" and len(keys) > 1:
            halves.update(keys)
    for rec, dial in generate.with_dialogue(built):
        kind = str(rec.get("type"))
        if kind in plain:
            continue
        key = generate.emitted_key(rec, dial)
        partner = partners.get(key)
        if partner is None:
            out.append(Finding(kind, str(rec.get("id")), "<record>", "defined",
                               "no source record maps to it"))
        elif kind == "Dialogue" and rec.get("dialogue_type") != partner.get("dialogue_type"):
            out.append(Finding(kind, str(rec.get("id")), ".dialogue_type",
                               show(rec.get("dialogue_type")), show(partner.get("dialogue_type"))))
        elif kind in WORLD:
            out += world_diff(maps.world, rec, partner, plugin.masters, src_masters, tally)
        elif kind == "DialogueInfo" and key in dropped:
            continue
        elif kind == "DialogueInfo":
            player = speaker = False
            if key in halves:
                player = align.pc_sex(rec) is not None and align.pc_sex(partner) is None
                speaker = str(partner.get("data", {}).get("speaker_sex") or "Any") == "Any"
                # A twin on its own clip plays the male path plus F (DEC-0399(3)).
                sound = str(partner.get("sound_path") or "")
                clip = bool(sound) and str(rec.get("sound_path") or "") == align.twin_sound_path(sound)
                if clip:
                    rec = dict(rec, sound_path=partner.get("sound_path"))
                ours_sex = rec.get("data", {}).get("speaker_sex")
                if key not in own_split:
                    count(tally, "sex-split", player + clip
                          + (speaker and ours_sex != partner.get("data", {}).get("speaker_sex")))
            for path, ours, theirs in info_diff(rec, partner, speaker, player, renames, tally):
                out.append(Finding(kind, str(rec.get("id")), path, show(ours), show(theirs)))
    return out


def main(argv: list[str]) -> int:
    from tools.checks import deviations  # noqa: E402
    from tools.layout import tree  # noqa: E402
    from tools.tree import keeps  # noqa: E402
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--json", action="store_true",
                    help='print {"reverts": N, "drift": M, "stale": K, "undeclared": U}')
    ap.add_argument("--layer", help="the layer (default: the root layer)")
    ap.add_argument("--keep")
    ap.add_argument("roots", nargs="*")
    args = ap.parse_args(argv[1:])
    layout = tree()
    layer = layout.layer(args.layer).id
    tag = str(layout.layer(layer).deviations)
    tally: collections.Counter[str] = collections.Counter()
    mod = layout.layer(layer).mod is not None
    if mod:
        findings = mod_findings(layer, tally)
        keep = args.keep or str(layout.place(layer, "esm-drift-keep"))
    else:
        dumps = [(m, str(layout.english(m))) for m in layout.masters(layer)]
        roots = args.roots or [str(d) for item in layout.ancestry(layer)
                               for d in layout.plugin_dirs(item.id)]
        keep = args.keep or str(layout.path(layer, "esm-drift-keep"))
        registry = str(layout.place(layer, "topics"))
        masters = load_masters(dumps)
        plugins = [load_plugin(r) for r in roots]
        from tools.tree import cell_table  # noqa: E402
        cells = CellPairs(lambda: rename_pairs(((r.english, r.spanish)
                                                for r in cell_table.own_rows(layer)),
                                               masters, plugins))
        findings = check(masters, plugins, refit_pairs(masters, plugins, roots, registry),
                         registry_map(registry), tally, cells)
    kept = keeps.read(keep, KEEP_COLUMNS, wildcard=("field",))
    # A keep row sanctions a logic change, so it names the layer's live entry
    # that states it, and the DEC or TOOL entry that holds the reason.
    live = deviations.live_ids(layout)
    own = frozenset(d for d in live if d.startswith(f"DEV-{tag}-"))
    problems = undeclared(tag, tally, live, mod)
    for row in kept.rows.values():
        problem = deviations.note_problem(row.note, own, cite=True)
        if problem is not None:
            problems.append(f"esm-reverts: {row.where()} {problem}")
        else:
            count(tally, "keep " + row.note.split(":", 1)[0])
    used: set[keeps.Key] = set()
    left: list[Finding] = []
    for f in findings:
        hit = kept.match((f.type.lower(), f.id.lower(), f.field.lower()))
        if hit is None:
            left.append(f)
        else:
            used.add(hit)
    stale = kept.stale(used)
    reverts = sum(1 for f in left if f.revert)
    if args.json:
        print(json.dumps({"reverts": reverts, "drift": len(left), "stale": len(stale),
                          "undeclared": len(problems)}))
    else:
        for f in left:
            print(f.line())
        for row in stale:
            print(row.stale_line("esm-reverts"))
        for line in problems + survey(tag, tally, mod):
            print(line)
        print(f"esm-reverts: {len(left)} drift ({reverts} reverts), {keeps.summary(len(stale), len(kept))}, "
              f"{len(problems)} undeclared")
    return 1 if left or stale or problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
