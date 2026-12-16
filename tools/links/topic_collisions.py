#!/usr/bin/env python3
"""Report dialogue lines that accidentally hyperlink a Spanish topic id.

Usage:
    python3 -m tools.links.topic_collisions [<aligned.tsv> <src_dir>...]
        [--layer <id>] [--en <english.json>...] [--out <report.tsv>]
        [--map <links.tsv>]

The defaults are the layer's (tools/layout.py): its aligned table, its
ancestry's plugin directories, the English dumps of its masters, a report
in its tmp folder and its manifest.

The engine turns a topic id into a hyperlink case-insensitively in a line
the speaker can say and that speaker has a response on the topic, but not
on whole-word edges: in openmw f4bec41444214a7903bebd178389ca22ca13f646,
apps/openmw/mwdialogue/keywordsearch.cpp:36-64
`KeywordSearch::highlightKeywords` only requires a separator from the set
"\n\r \t'\"([" (`wordSeparators`) *before* a candidate match; nothing is
required after it, so a topic id also links as the prefix of a longer word
("guard" inside "guardia"). English topic ids are proper nouns, so this
never bites; a translated id can be an ordinary Spanish word. "Vas" is a
Dwemer ruin answered by Ulyne Henim and Percius Mercius, and it is also the
verb: every line they can say with "vas a" in it links to the ruin. This
module shares that engine model with `protect.py`
(`protect.trie_matches`/`protect.resolve_overlaps`) rather than
re-approximating it with a whole-word regex.

The check is data-driven, so it also covers Tamriel Rebuilt:

  * every live Topic id is a candidate. Until 2026-09-23 only single-word
    ids hunspell es_ES knew were, which hid ids that are not words but
    prefix ones: `guar` paints "guardia" and "guarida", `Mara` paints
    "maravilloso";
  * a line is reported when its Spanish contains the topic id the way the
    engine would link it (leading separator, no trailing check, overlaps
    resolved longest-first), its English does NOT already spell the English
    topic id as a deliberate whole-word link (a reporting filter -- project
    policy via `protect.whole_word_only`, not the engine's own rule -- so a
    real, deliberate link is not reported), and the line's speaker filters
    are compatible with at least one response of the topic.

Compatibility is field by field over speaker_id, race, class, faction, sex
and cell: compatible when either side is empty or the two are equal, and
for the cell when one is a case-insensitive prefix of the other. The engine
tests a cell filter as a prefix of the player's cell name
(apps/openmw/mwdialogue/filter.cpp:196-203 `Filter::testActor`,
`ciStartsWith`, openmw f4bec41444214a7903bebd178389ca22ca13f646), and a
topic only links in the window of an NPC who answers it (DEC-0300), so
a line said in one cell cannot link a topic answered only in another.
With the game's records the engine's actor test decides the rest
(`compatible`): a creature's id matches only itself, a named NPC must pass
the other side's race, class, faction, rank and sex filters, and when
neither side names a speaker some NPC must pass both. Disposition and the
script filters are ignored. A generic Greeting the named NPC can also say
links just the same.

Output (TSV, --out, default topic-collisions.tsv in the layer's tmp folder):
    topic_es, topic_en, type, id, field, speaker, snippet
`speaker` is the non-empty filter values of the line joined by ";", and
`snippet` 120 characters of the Spanish around the match. `type` and `id`
address the record, so `just ctx DialogueInfo <id>` opens it.

Declared links (default the layer's links.tsv): a match the
hyperlink manifest already declares is not reported. That is a `link` row
for the topic, on the line itself or, for a
speaker-sex copy aligned as one, on its sibling, exactly as `linkmap check`
looks rows up (`linkmap.Manifest.for_line`). The manifest is the only
exception list: the separate ok file this script also read was deleted
(TOOL-0301), and the manifest carried every row of it. This review list
reports no stale rows: `linkmap check` does that for the manifest.

Exit code is always 0; the count is the report.
"""

import argparse
import contextlib
import math
import os
import re
import sys
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from tools.tree import align  # noqa: E402
from tools.tree import markers  # noqa: E402
from tools.tree import protect  # noqa: E402
from tools.tree.english import files as english_files  # noqa: E402
from tools.tree.aligned import read_aligned  # noqa: E402
from tools.tree.protect import engine_fold  # noqa: E402

if TYPE_CHECKING:
    from tools.links.topics import Registry


# Dialogue kinds whose entries are spoken lines the engine hyperlinks. Not
# Voice (Hello, Idle, Attack, Hit, Flee, Thief...): `DialogueManager::say`
# shows those only as a subtitle message box, never through the dialogue
# window's hypertext (openmw f4bec41444214a7903bebd178389ca22ca13f646,
# apps/openmw/mwdialogue/dialoguemanagerimp.cpp:625-656). topic_graph
# and linkmap read this one set rather than each keeping a Voice
# exemption of its own.
LINE_TYPES = {"Topic", "Greeting", "Persuasion"}

# The speaker filters that are compared field by field; the script filters
# and the disposition are ignored. The cell compares by prefix
# (`compatible`). The rank is tested only against a named NPC's record
# (`passes`), so it is kept apart: `FILTER_FIELDS` is every filter
# `compatible` reads, for a caller that caches its answer.
SPEAKER_FIELDS = ("speaker_id", "speaker_race", "speaker_class",
                  "speaker_faction", "sex", "speaker_cell")
FILTER_FIELDS = SPEAKER_FIELDS + ("speaker_rank",)
# The fields `passes` reads, which key `Actors._passing_groups`.
PASSES_FIELDS = ("speaker_race", "speaker_class", "speaker_faction", "speaker_rank", "sex")

# The select filters that pick the speaker, by tes3conv filter_type, and
# the `speaker` field each fills: `Actors.can_say` reads them, the
# compatibility test ignores them (`Actors`). NotLocal is not one: it
# passes an actor whose script lacks the local (filter.cpp#testSelectStructNumeric).
SELECT_FIELDS = {"Local": "locals", "NotId": "not_id", "NotFaction": "not_faction",
                 "NotClass": "not_class", "NotRace": "not_race", "NotCell": "not_cell"}
# The flags `speaker` sets from the select filters and the disposition
# (`select_bars`): no state passes them, or only an NPC, or only an actor
# with a faction, or no NPC (a disposition above an NPC's highest), or only
# an actor outside an ordinary interior (a Weather filter); and the locals
# no value passes, which an actor whose script declares one cannot pass,
# and those no whole number passes, which one declared short or long
# cannot.
BAR_FIELDS = ("never", "npc_only", "faction_only", "no_npc", "weather", "dead_locals",
              "short_locals", "long_locals", "pc_sex", "same_sex", "same_faction",
              "pc_faction", "pc_top_rank", "rank_needed")
# The values a short and a long local hold (components/interpreter/types.hpp).
SHORT_RANGE = (-(1 << 15), (1 << 15) - 1)
LONG_RANGE = (-(1 << 31), (1 << 31) - 1)
# The highest disposition an NPC has (MechanicsManager::getDerivedDisposition
# clamps it).
MAX_DISPOSITION = 100
SAYER_FIELDS = FILTER_FIELDS + tuple(SELECT_FIELDS.values()) + BAR_FIELDS
# Joins the values of one select field (`speaker`).
SEP = "\x1f"

# Functions whose value is 0 or 1 (filter.cpp#getSelectStructBoolean, and
# PcSex), and the filter types whose variable is a whole number (a journal
# index, an item or death count): a comparison outside that range fails.
BOOLEAN_FUNCTIONS = {"samesex", "samerace", "samefaction", "talkedtopc", "pcexpelled",
                     "pcvampire", "pccommondisease", "pcblightdisease", "pccorprus",
                     "alarmed", "detected", "attacked", "shouldattack", "werewolf",
                     "pcsex"}
WHOLE_TYPES = {"Journal", "Item", "Dead"}
# A count of items or of the dead, or a journal index, is 0 or more
# (ContainerStore::count sums stack sizes).
COUNT_TYPES = WHOLE_TYPES
# The functions whose value is a real number (filter.cpp#testSelectStructNumeric
# casts the health percentages to whole numbers); every other function's is
# whole.
REAL_FUNCTIONS = {"pchealth", "pcmagicka", "pcfatigue"}
# The range a function's value keeps to (filter.cpp#getSelectStructInteger).
FUNCTION_RANGE: dict[str, tuple[float, float]] = {
    "friendhit": (0, 4), "creaturetarget": (0, 2), "rankrequirement": (0, 3),
    # A choice condition holds only inside a choice, whose number is 0 or
    # more (filter.cpp#testSelectStruct rejects every one at -1, outside it).
    "choice": (0, float("inf"))}
# A NotLocal comparison read as the Local one it negates.
NEGATED = {"Equal": "NotEqual", "NotEqual": "Equal", "Greater": "LessEqual",
           "GreaterEqual": "Less", "Less": "GreaterEqual", "LessEqual": "Greater"}
# Functions false for a creature, whatever the player
# (filter.cpp#getSelectStructBoolean), and false for an actor with no
# faction (`getPrimaryFaction` is empty).
NPC_FUNCTIONS = {"samesex", "samerace", "werewolf", "reputation"}
FACTION_FUNCTIONS = {"samefaction", "pcexpelled", "rankrequirement",
                     "factionrankdifference"}
# The filter types `select_bars` reads as one variable compared with a
# value. NotLocal passes an actor without the local and negates the
# comparison for one that declares it; the Not filters ignore their
# comparison.
COMPARED_TYPES = {"Function", "Global", "Local", "NotLocal", "Journal", "Item", "Dead"}

# Folds an id as the engine compares one: ASCII letters only
# (components/misc/strings/lower.hpp), so "Ána" and "ána" stay apart.
ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")

# The speaker_faction value that means "no faction" (ESM::DialInfo
# mFactionLess), lowercased as `speaker` reads it.
FACTIONLESS = "ffff"

SNIPPET = 120


def esc(s):
    return align.esc(s)


# --- src ------------------------------------------------------------------

# Entry id, folded Spanish topic, English text and match kind.
DialogueRow = tuple[str, str, str, str]


class Reads:
    """What a game reads from records, scripts and aligned dialogue,
    kept while `shared_reads` holds: the models one check builds over one
    game's records (linkmap.py#mod_problems) read each record once. A
    record is kept by identity, held so its id stays its own."""

    def __init__(self) -> None:
        self.speakers: dict[int, tuple[dict[str, Any], dict[str, str]]] = {}
        self.dialogue: dict[str, list[DialogueRow]] = {}
        self.calls: dict[str, "Calls"] = {}
        self.locals: dict[str, tuple[frozenset[str], frozenset[str], frozenset[str]]] = {}


# The reads `shared_reads` keeps; None outside it.
_reads: Reads | None = None


@contextlib.contextmanager
def shared_reads() -> Iterator[None]:
    """Keep `Reads` for the block, the outermost block's for a nested one.
    No record, script or alignment may change inside it: each answer is the
    first read's."""
    global _reads
    if _reads is not None:
        yield
        return
    _reads = Reads()
    try:
        yield
    finally:
        _reads = None


def speaker(rec):
    """`read_speaker` of a DialogueInfo, once per record while
    `shared_reads` holds; the caller only reads the answer."""
    if _reads is None:
        return read_speaker(rec)
    held = _reads.speakers.get(id(rec))
    if held is None or held[0] is not rec:
        held = (rec, read_speaker(rec))
        _reads.speakers[id(rec)] = held
    return held[1]


def read_speaker(rec):
    """The filters of one DialogueInfo, lowercased, empty string for "any".

    Besides the speaker fields (`FILTER_FIELDS`) it holds the select
    filters that pick the speaker (`SAYER_FIELDS`, read by `Actors.can_say`
    only): the locals the speaker's script must declare, and the ids,
    factions, classes, races and cells a Not filter excludes, each set
    joined by `SEP`; and `always`, "1" when the engine gives the response to
    any NPC in any state (no speaker, player or select filter; a low
    disposition falls back to Info Refusal, which still answers)."""
    out = {f: str(rec.get(f) or "").strip().translate(ASCII_LOWER)
           for f in SPEAKER_FIELDS if f != "sex"}
    data = rec.get("data") or {}
    sex = str(data.get("speaker_sex") or "").strip().translate(ASCII_LOWER)
    out["sex"] = "" if sex in ("", "any") else sex
    rank = data.get("speaker_rank")
    out["speaker_rank"] = str(rank) if isinstance(rank, int) and rank >= 0 else ""
    picked: dict[str, set[str]] = {slot: set() for slot in SELECT_FIELDS.values()}
    filters = rec.get("filters") or []
    for select in filters:
        slot = SELECT_FIELDS.get(str(select.get("filter_type") or ""))
        name = str(select.get("id") or "").strip().translate(ASCII_LOWER)
        if slot is not None and name:
            picked[slot].add(name)
    for slot, names in picked.items():
        out[slot] = SEP.join(sorted(names))
    out.update(select_bars(filters))
    disposition = data.get("disposition")
    if isinstance(disposition, int) and disposition > MAX_DISPOSITION:
        out["no_npc"] = "1"
    # The player is in this faction (filter.cpp#testPlayer), so a speaker
    # of it fails SameFaction 0 (`not_excluded`).
    out["pc_faction"] = str(rec.get("player_faction") or "").strip().translate(ASCII_LOWER)
    player_rank = data.get("player_rank")
    ranked = isinstance(player_rank, int) and player_rank >= 0
    # RankRequirement is 0 once the player holds rank 9 in the speaker's
    # faction (filter.cpp#getSelectStructInteger): "rank_needed" when no
    # 0 passes, "pc_top_rank" when the player's rank floor is 9.
    out["pc_top_rank"] = "1" if isinstance(player_rank, int) and player_rank >= 9 else ""
    needs = [(str(f.get("comparison") or ""), (f.get("value") or {}).get("data"))
             for f in filters if str(f.get("filter_type") or "") == "Function"
             and str(f.get("function") or "").strip().lower() == "rankrequirement"]
    out["rank_needed"] = "1" if any(isinstance(w, (int, float)) and not compare(c, 0, w)
                                    for c, w in needs) else ""
    if ranked and not str(rec.get("player_faction") or "").strip():
        # The player's rank in the speaker's own faction
        # (filter.cpp#testPlayer): a speaker with none fails, and the player
        # is in it, so SameFaction holds.
        out["faction_only"] = "1"
        same = [(str(f.get("comparison") or ""), (f.get("value") or {}).get("data"))
                for f in filters if str(f.get("filter_type") or "") == "Function"
                and str(f.get("function") or "").strip().lower() == "samefaction"]
        if any(isinstance(w, (int, float)) and not compare(c, 1, w) for c, w in same):
            out["never"] = "1"
        if out["pc_top_rank"] and out["rank_needed"]:
            out["never"] = "1"
    # A response below its disposition falls back to Info Refusal, which
    # may hold no answer for the speaker (filter.cpp#Filter::list).
    # "plain": nothing but the actor fields (`FILTER_FIELDS`) restricts
    # the response, so every actor that passes them gets it.
    out["plain"] = "1" if (
        not filters and not str(rec.get("player_faction") or "").strip() and not ranked
        and not (isinstance(disposition, int) and disposition > 0)) else ""
    out["always"] = "1" if (
        not filters and not any(out[f] for f in FILTER_FIELDS)
        and not str(rec.get("player_faction") or "").strip() and not ranked
        and not (isinstance(disposition, int) and disposition > 0)) else ""
    return out


def compare(comparison: str, have: float, want: float) -> bool:
    """`SelectWrapper::selectCompare` for one tes3conv comparison name."""
    return {"Equal": have == want, "NotEqual": have != want, "Greater": have > want,
            "GreaterEqual": have >= want, "Less": have < want,
            "LessEqual": have <= want}.get(comparison, True)


def satisfiable(tests: list[tuple[str, float]], whole: bool, boolean: bool) -> bool:
    """Whether one value passes every (comparison, value) of `tests`: a
    0 or 1 when `boolean`, a whole number when `whole`, else any real."""
    if boolean:
        return any(all(compare(c, v, w) for c, w in tests) for v in (0, 1))
    lo, lo_open, hi, hi_open = float("-inf"), True, float("inf"), True
    points: set[float] = set()
    banned: set[float] = set()
    for c, w in tests:
        if c == "Equal":
            points.add(w)
        elif c == "NotEqual":
            banned.add(w)
        elif c in ("Greater", "GreaterEqual") and (w, c == "Greater") > (lo, lo_open):
            lo, lo_open = w, c == "Greater"
        elif c in ("Less", "LessEqual") and (w, c != "Less") < (hi, not hi_open):
            hi, hi_open = w, c == "Less"
    if points:
        point = next(iter(points))
        return (len(points) == 1 and not (whole and point != int(point))
                and all(compare(c, point, w) for c, w in tests))
    if whole:
        if lo == float("-inf") or hi == float("inf"):
            return lo < hi
        first = math.floor(lo) + 1 if lo_open else math.ceil(lo)
        last = math.ceil(hi) - 1 if hi_open else math.floor(hi)
        return any(v not in banned for v in range(first, min(last, first + len(banned)) + 1))
    if lo < hi:
        return True
    return lo == hi and not lo_open and not hi_open and lo not in banned


def select_bars(filters: list[dict[str, Any]]) -> dict[str, str]:
    """`BAR_FIELDS` from a line's select filters: "never" when the
    comparisons on one variable leave it no value; "npc_only" when a
    function a creature fails (`NPC_FUNCTIONS`) must hold; "faction_only"
    when one an actor without a faction fails must hold. A value the
    records do not fix (a local, a global, the player) counts as reachable
    (`Actors`)."""
    groups: dict[tuple[str, str, str], list[tuple[str, float]]] = {}
    negated: dict[str, list[tuple[str, float]]] = {}
    out = {f: "" for f in BAR_FIELDS}
    for select in filters:
        kind = str(select.get("filter_type") or "")
        if kind not in COMPARED_TYPES:
            continue
        function = str(select.get("function") or "").strip().translate(ASCII_LOWER)
        if kind == "Function" and function == "weather":
            out["weather"] = "1"
        value = (select.get("value") or {}).get("data")
        comparison = str(select.get("comparison") or "")
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            continue
        name = str(select.get("id") or "").strip().translate(ASCII_LOWER)
        if kind == "NotLocal":
            negated.setdefault(name, []).append((NEGATED.get(comparison, ""), float(value)))
            continue
        groups.setdefault((kind, "" if kind == "Local" else function, name), []).append(
            (comparison, float(value)))
        if kind == "Function" and not compare(comparison, 0, value):
            if function in NPC_FUNCTIONS:
                out["npc_only"] = "1"
            if function in FACTION_FUNCTIONS:
                out["faction_only"] = "1"
    dead_locals: set[str] = set()
    short_locals: set[str] = set()
    long_locals: set[str] = set()
    # A NotLocal on a local no Local filter reads: an actor that declares
    # it must fail every comparison, one that lacks it passes.
    for name in set(negated) - {n for k, _f, n in groups if k == "Local"}:
        groups[("Local", "", name)] = []
    for field, function in (("pc_sex", "pcsex"), ("same_sex", "samesex"),
                            ("same_faction", "samefaction")):
        tests = groups.get(("Function", function, ""), [])
        held = [v for v in (0, 1) if all(compare(c, v, w) for c, w in tests)]
        out[field] = str(held[0]) if tests and len(held) == 1 else ""
    for (kind, function, name), tests in groups.items():
        if kind == "Local":
            tests = tests + [t for t in negated.get(name, []) if t[0]]
            if not satisfiable(tests, False, False):
                dead_locals.add(name)
                continue
            for bound, held in ((LONG_RANGE, long_locals), (SHORT_RANGE, short_locals)):
                ranged = tests + [("GreaterEqual", float(bound[0])),
                                  ("LessEqual", float(bound[1]))]
                if not satisfiable(ranged, True, False):
                    held.add(name)
            continue
        low, high = FUNCTION_RANGE.get(function, (None, None)) if kind == "Function" else (
            None, None)
        if kind in COUNT_TYPES:
            low, high = 0, float("inf")
        if low is not None:
            tests = tests + [("GreaterEqual", float(low))] + (
                [("LessEqual", float(high))] if high != float("inf") else [])
        boolean = kind == "Function" and function in BOOLEAN_FUNCTIONS
        whole = kind in WHOLE_TYPES or kind == "Function" and function not in REAL_FUNCTIONS
        if not satisfiable(tests, whole, boolean):
            out["never"] = "1"
    out["dead_locals"] = SEP.join(sorted(dead_locals))
    out["short_locals"] = SEP.join(sorted(short_locals))
    out["long_locals"] = SEP.join(sorted(long_locals))
    return out


@dataclass(frozen=True)
class Actor:
    """The facts of one NPC record a speaker filter tests, lowercased."""
    race: str
    cls: str
    faction: str
    rank: int
    sex: str


@dataclass(frozen=True)
class Sayer:
    """What `Actors._declares` reads of one actor: the locals its
    script declares, and those declared short and long."""
    locals: frozenset[str]
    short: frozenset[str]
    long: frozenset[str]


@dataclass
class Sayers:
    """The NPCs of one `Actor` and one `Sayer`, which differ to a line only
    by their ids and their cells: the ids, each one's cells, and every
    cell any of them stands in."""
    keys: set[str] = field(default_factory=set)
    cells: dict[str, frozenset[str]] = field(default_factory=dict)
    every: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class Bars:
    """A line's filters on the actor itself, from its `speaker` fields
    (`Actors._fits`)."""
    not_id: frozenset[str]
    locals: frozenset[str]
    dead: frozenset[str]
    short: frozenset[str]
    long: frozenset[str]
    cell: str
    banned: frozenset[str]
    outside: bool

    @staticmethod
    def of(who: dict[str, str]) -> "Bars":
        return Bars(frozenset(split(who.get("not_id", ""))),
                    frozenset(split(who.get("locals", ""))),
                    frozenset(split(who.get("dead_locals", ""))),
                    frozenset(split(who.get("short_locals", ""))),
                    frozenset(split(who.get("long_locals", ""))),
                    who.get("speaker_cell", ""),
                    frozenset(split(who.get("not_cell", ""))),
                    bool(who.get("weather")))


# Look for a command before matching optional targets. Most lines
# contain no such command, so no word on them can be its target.
TARGET = r'(?:(?:"([^"]+)"|([\w.\'-]+))\s*->\s*)?'
RAISE = r'\braiserank\b'
START = r'\bstartscript\b'
MOVES = (r'\b(positioncell|aifollowcell|aifollow|aiescortcell|aiescort'
         r'|position|setpos|moveworld|move|aitravel)\b')
PLACES = r'\b(?:placeatpc|placeatme|placeitemcell|placeitem)\b'
COMMAND = re.compile('|'.join((RAISE, START, MOVES, PLACES)), re.I)

# A RaiseRank call (not PCRaiseRank), with its explicit target if any:
# `"id"->RaiseRank` or `id->RaiseRank`.
RAISE_RANK = re.compile(TARGET + RAISE, re.I)

# A StartScript call, with its explicit target if any, and the script it
# starts. Without a target the script runs on the caller's own actor: the
# implicit reference of a local script or a dialogue result
# (references/openmw/apps/openmw/mwscript/miscextensions.cpp#OpStartScript).
START_SCRIPT = re.compile(TARGET + START + r'[\s,]*(?:"([^"]+)"|([\w.\'-]+))', re.I)

# A call that can move an actor out of the cells a reference places it in,
# with its explicit target if any (references/openmw/apps/openmw/mwscript/
# transformationextensions.cpp, aiextensions.cpp). PositionCell and the
# follow and escort packages take it anywhere; Position, SetPos, Move,
# MoveWorld and AiTravel move it within its cell, which for an exterior
# actor means across the exteriors (`Actors.roaming`).
MOVE = re.compile(TARGET + MOVES, re.I)
OUTDOOR_MOVES = frozenset({"position", "setpos", "moveworld", "move", "aitravel"})
# A quoted string that names no `->` target: text, not code, to `MOVE`.
LITERAL = re.compile(r'"[^"]*"(\s*->)?')
# A call that places a new reference of the id it names wherever the
# script says: that actor stands anywhere.
SPAWN = re.compile(PLACES + r'[\s,]*(?:"([^"]+)"|([\w.\'-]+))', re.I)
# A `companion` local: the player takes the actor along
# (tools/mods/split_topics.py#COMPANION).
COMPANION = "companion"
# How far an actor roams (`Actors.roaming`): 2 anywhere, 1 across the
# exteriors besides its own cells.
ANYWHERE, OUTDOORS = 2, 1
# How far an actor record's own AI package takes it (tes3conv `ai_packages`).
PACKAGES = {"Follow": ANYWHERE, "Escort": ANYWHERE, "Travel": OUTDOORS}

# A local variable a script declares: `short name`, `long name`, `float name`.
LOCAL = re.compile(r'^\s*(?:short|long|float)\s+"?([^\s";,]+)', re.I)

# A rank no filter asks for: an NPC a script can raise passes every rank.
ANY_RANK = 1 << 30


@dataclass
class Calls:
    """What one script or dialogue result does to actors' ranks: the ids
    its `id->RaiseRank` raises, whether a bare RaiseRank raises its own
    actor, the scripts a bare StartScript runs on its own actor, and the
    (target, script) pairs of its `id->StartScript`."""
    raised: list[str] = field(default_factory=list)
    raises_self: bool = False
    starts_self: set[str] = field(default_factory=set)
    starts_on: list[tuple[str, str]] = field(default_factory=list)
    # The ids it moves or spawns, each with how far (`ANYWHERE`,
    # `OUTDOORS`), and how far a bare move takes its own actor (0: none).
    moved: dict[str, int] = field(default_factory=dict)
    moves_self: int = 0


def calls(code: str) -> Calls:
    """The rank, start and move calls of a script's text, comments aside
    (`Calls`)."""
    out = Calls()
    for raw in code.splitlines():
        line = raw.split(";", 1)[0]
        if not COMMAND.search(line):
            continue
        for m in RAISE_RANK.finditer(line):
            target = m.group(1) or m.group(2)
            if target:
                out.raised.append(target.strip().translate(ASCII_LOWER))
            else:
                out.raises_self = True
        for m in MOVE.finditer(LITERAL.sub(
                lambda q: q.group(0) if q.group(1) else '""', line)):
            target = (m.group(1) or m.group(2) or "").strip().translate(ASCII_LOWER)
            reach = OUTDOORS if m.group(3).lower() in OUTDOOR_MOVES else ANYWHERE
            if target:
                out.moved[target] = max(out.moved.get(target, 0), reach)
            else:
                out.moves_self = max(out.moves_self, reach)
        for m in SPAWN.finditer(line):
            out.moved[(m.group(1) or m.group(2)).strip().translate(ASCII_LOWER)] = ANYWHERE
        for m in START_SCRIPT.finditer(line):
            target = (m.group(1) or m.group(2) or "").strip().translate(ASCII_LOWER)
            script = (m.group(3) or m.group(4) or "").strip().translate(ASCII_LOWER)
            if target:
                out.starts_on.append((target, script))
            elif script:
                out.starts_self.add(script)
    return out


def shared_calls(code: str) -> Calls:
    """`calls`, once per text while `shared_reads` holds, for a reader that
    does not change the answer (`Actors`)."""
    if _reads is None:
        return calls(code)
    found = _reads.calls.get(code)
    if found is None:
        found = _reads.calls[code] = calls(code)
    return found


def script_locals(code: str) -> tuple[frozenset[str], frozenset[str], frozenset[str]]:
    """(`declared_locals`, its short ones, its long ones) of a script's
    text, once per text while `shared_reads` holds."""
    found = None if _reads is None else _reads.locals.get(code)
    if found is None:
        found = (declared_locals(code), typed_locals(code, "short"), typed_locals(code, "long"))
        if _reads is not None:
            _reads.locals[code] = found
    return found


def raise_targets(code: str) -> tuple[list[str], bool]:
    """(the ids a script's explicit `id->RaiseRank` raises, lowercased,
    whether it also raises the actor it runs on), comments aside."""
    found = calls(code)
    return found.raised, found.raises_self


def declared_locals(code: str) -> frozenset[str]:
    """The local variables a script's text declares, lowercased."""
    return frozenset(m.group(1).translate(ASCII_LOWER) for raw in code.splitlines()
                     if (m := LOCAL.match(raw.split(";", 1)[0])))


def typed_locals(code: str, kind: str) -> frozenset[str]:
    """The locals a script's text declares of `kind` ("short", "long"),
    lowercased."""
    return frozenset(m.group(1).translate(ASCII_LOWER) for raw in code.splitlines()
                     if (m := LOCAL.match(raw.split(";", 1)[0]))
                     and raw.strip().translate(ASCII_LOWER).startswith(kind))


# A placed reference: (cell name, reference id, whether the cell is an
# ordinary interior), and optionally the exterior's grid or None.
PlacedRef = tuple[str, str, bool] | tuple[str, str, bool, tuple[int, int] | None]


@dataclass
class Placed:
    """A game's placed references (`PlacedRef`) of each live one, and each
    exterior's name by its grid (`Actors.place`). One value carries both,
    so a caller cannot place actors without the grid."""
    refs: Sequence[PlacedRef]
    exteriors: dict[tuple[int, int], str]


class Actors:
    """The speakers a game holds, as the speaker tests read them: each NPC
    record's facts, the creature ids, each actor's script and the locals
    it declares, who a script can raise in rank, and, once `place` has
    run, the cells each actor stands in.

    Fed record by record in load order (`add`): a later record replaces an
    earlier one, a deleted one removes it.

    Three tests read it, and each errs on its own safe side.
    `compatible` asks whether a link might work, so it reads a raisable
    NPC's rank as any rank and ignores the select filters and the cells
    (`witness`). `can_say` takes away a row's unjudged protection
    (linkmap.py#unjudged), so it claims a speaker only for an actor the
    records prove: placed, at its record's rank, passing every filter that
    picks the speaker (`SAYER_FIELDS`). `may_answer` takes away an owed
    English link, so it reads the same filters on a line and a response
    together but denies an actor only what the records prove it lacks
    (`roaming`). Player and world state (journal, globals, items,
    disposition) they treat as reachable, as every link test does."""

    def __init__(self) -> None:
        self.npcs: dict[str, Actor] = {}
        self.creatures: set[str] = set()
        self.npc_script: dict[str, str] = {}
        self.creature_script: dict[str, str] = {}
        self.script_locals: dict[str, frozenset[str]] = {}
        self.script_short: dict[str, frozenset[str]] = {}
        self.script_long: dict[str, frozenset[str]] = {}
        self.script_calls: dict[str, Calls] = {}
        # Each dialogue result's calls, by (speaker id, speaker faction),
        # either "" when the line does not filter on it.
        self.result_calls: dict[tuple[str, str], list[Calls]] = {}
        # Each dialogue result that starts a script or moves an actor, with
        # its line's filters (`speaker`): it acts on whoever says it
        # (`roaming`).
        self.result_moves: list[tuple[dict[str, str], Calls]] = []
        # Levelled list id -> the actor ids it may spawn, and actor id -> how
        # far its record's AI packages take it (`roaming`).
        self.lists: dict[str, frozenset[str]] = {}
        self.packaged: dict[str, int] = {}
        # Actor id -> the cells (lowercased names) it stands in; None until
        # `place` runs, when no placement is tested.
        self.placed: dict[str, set[str]] | None = None
        # The placed cells that are ordinary interiors, where every Weather
        # filter fails (filter.cpp#testSelectStruct).
        self.indoor: set[str] = set()
        # Actor id -> the exterior cells next to the ones it stands in, where
        # the player may stand to talk to it; and every exterior's name
        # (`place`, `may_stand`).
        self.near: dict[str, set[str]] = {}
        # Actor id -> the ordinary interiors among its cells: a Weather
        # filter fails there, though an exterior may share the name.
        self.inner: dict[str, set[str]] = {}
        self.outdoors: frozenset[str] = frozenset()
        self._rising: tuple[set[str], set[str], bool] | None = None
        self._roaming: dict[str, int] | None = None
        self._groups: dict[Actor, dict[Sayer, Sayers]] | None = None
        self._reach_groups: dict[tuple[Actor, Sayer], list[str]] | None = None
        self._passing: dict[tuple[str, ...], set[tuple[Actor, Sayer]]] = {}
        self._say: dict[tuple[str, ...], bool] = {}
        self._answer: dict[tuple[tuple[str, ...], tuple[str, ...], bool], bool] = {}
        self._outdoor: dict[tuple[str, frozenset[str]], bool] = {}

    def __bool__(self) -> bool:
        """Whether the game holds any NPC: without one there is no speaker
        to test (`compatible`)."""
        return bool(self.npcs)

    def copy(self) -> "Actors":
        """Actors to add to that leave these as they are."""
        out = Actors()
        out.npcs, out.creatures = dict(self.npcs), set(self.creatures)
        out.npc_script, out.creature_script = dict(self.npc_script), dict(self.creature_script)
        out.script_locals, out.script_calls = dict(self.script_locals), dict(self.script_calls)
        out.script_short, out.script_long = dict(self.script_short), dict(self.script_long)
        out.indoor = set(self.indoor)
        out.result_calls = {k: list(v) for k, v in self.result_calls.items()}
        out.result_moves = list(self.result_moves)
        out.lists, out.packaged = dict(self.lists), dict(self.packaged)
        out.placed = None if self.placed is None else dict(self.placed)
        out.near, out.outdoors = dict(self.near), self.outdoors
        out.inner = dict(self.inner)
        return out

    def add(self, rec: dict[str, Any]) -> None:
        """Take one record: an Npc, a Creature, a Script, or a
        DialogueInfo whose result can raise its speaker. Others are
        ignored."""
        kind = rec.get("type")
        key = str(rec.get("id") or "").strip().translate(ASCII_LOWER)
        gone = align.deleted(rec)
        script = str(rec.get("script") or "").strip().translate(ASCII_LOWER)
        if kind in ("Npc", "Creature"):
            # A Follow or Escort package takes the actor anywhere, a Travel
            # one across the exteriors (`roaming`).
            self.packaged.pop(key, None)
            far = max((PACKAGES.get(str(p.get("type") or ""), 0)
                       for p in rec.get("ai_packages") or () if isinstance(p, dict)),
                      default=0)
            if far and not gone:
                self.packaged[key] = far
        if kind == "Npc":
            self.npcs.pop(key, None)
            self.npc_script.pop(key, None)
            self.creatures.discard(key)
            self.creature_script.pop(key, None)
            if not gone:
                rank = (rec.get("data") or {}).get("rank")
                self.npcs[key] = Actor(
                    str(rec.get("race") or "").strip().translate(ASCII_LOWER),
                    str(rec.get("class") or "").strip().translate(ASCII_LOWER),
                    str(rec.get("faction") or "").strip().translate(ASCII_LOWER),
                    rank if isinstance(rank, int) else 0,
                    "female" if "FEMALE" in str(rec.get("npc_flags") or "").upper()
                    else "male")
                if script:
                    self.npc_script[key] = script
        elif kind == "Creature":
            self.creatures.discard(key)
            self.creature_script.pop(key, None)
            self.npcs.pop(key, None)
            self.npc_script.pop(key, None)
            if not gone:
                self.creatures.add(key)
                if script:
                    self.creature_script[key] = script
        elif kind == "Script":
            self.script_calls.pop(key, None)
            self.script_locals.pop(key, None)
            self.script_short.pop(key, None)
            self.script_long.pop(key, None)
            if not gone:
                text = str(rec.get("text") or "")
                self.script_calls[key] = shared_calls(text)
                (self.script_locals[key], self.script_short[key],
                 self.script_long[key]) = script_locals(text)
        elif kind == "DialogueInfo" and not gone:
            found = shared_calls(str(rec.get("script_text") or ""))
            if found.raised or found.raises_self or found.starts_self or found.starts_on:
                who = str(rec.get("speaker_id") or "").strip().translate(ASCII_LOWER)
                faction = str(rec.get("speaker_faction") or "").strip().translate(ASCII_LOWER)
                self.result_calls.setdefault((who, faction), []).append(found)
            if found.moved or found.moves_self or found.starts_self or found.starts_on:
                self.result_moves.append((speaker(rec), found))
        elif kind == "LeveledCreature":
            self.lists.pop(key, None)
            if not gone:
                self.lists[key] = frozenset(
                    str(entry[0]).strip().translate(ASCII_LOWER)
                    for entry in rec.get("creatures") or () if entry)
        else:
            return
        self._changed()

    def place(self, placement: Placed) -> None:
        """Take the game's placed references (`Placed`), after every record
        is added: the cells each NPC and creature stands in, which
        `can_say` reads. An actor no reference places (a record another
        project places, one only a script or a levelled list brings) says
        nothing here.

        The exteriors' grid places an exterior actor's neighbours: the
        player may stand in a cell next to his while they talk
        (filter.cpp#testPlayer tests the player's cell), which only
        `may_answer` reads. It comes with the references, so no side can
        take one without the other."""
        placed: dict[str, set[str]] = {}
        indoor: set[str] = set()
        near: dict[str, set[str]] = {}
        inner: dict[str, set[str]] = {}
        names = placement.exteriors
        for ref in placement.refs:
            cell, rid, inside = ref[0], ref[1], ref[2]
            key = rid.strip().translate(ASCII_LOWER)
            if key in self.npcs or key in self.creatures:
                placed.setdefault(key, set()).add(cell.strip().translate(ASCII_LOWER))
                if inside:
                    indoor.add(cell.strip().translate(ASCII_LOWER))
                    inner.setdefault(key, set()).add(cell.strip().translate(ASCII_LOWER))
                grid = ref[3] if len(ref) > 3 else None  # type: ignore[misc]
                if grid is not None and names:
                    x, y = grid
                    near.setdefault(key, set()).update(
                        names[(x + dx, y + dy)].strip().translate(ASCII_LOWER)
                        for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (x + dx, y + dy) in names)
        self.placed, self.indoor, self.near = placed, indoor, near
        self.inner = inner
        self.outdoors = frozenset(n.strip().translate(ASCII_LOWER) for n in names.values())
        self._changed()

    def _changed(self) -> None:
        self._rising = None
        self._roaming = None
        self._groups = None
        self._reach_groups = None
        self._passing.clear()
        self._say.clear()
        self._answer.clear()
        self._outdoor.clear()

    def rising(self) -> tuple[set[str], set[str], bool]:
        """(the ids a script or result can raise in rank, the factions whose
        every member a result can raise, whether a result can raise any
        speaker). A script raises its own actor when it holds a bare
        RaiseRank or a bare StartScript of a script that does; it raises an
        actor it is the local script of, that an `id->StartScript` runs it
        on, or that a result starts it on. A result raises its speaker: the
        id it names, else any member of the faction it names, else
        anyone."""
        if self._rising is not None:
            return self._rising
        selfish = {name for name, c in self.script_calls.items() if c.raises_self}
        grown = True
        while grown:
            grown = False
            for name, c in self.script_calls.items():
                if name not in selfish and c.starts_self & selfish:
                    selfish.add(name)
                    grown = True
        raised: set[str] = set()
        factions: set[str] = set()
        anyone = False
        every = [("", c) for c in self.script_calls.values()] + [
            (who, c) for (who, _f), found in self.result_calls.items() for c in found]
        for _who, c in every:
            raised.update(c.raised)
            raised.update(target for target, name in c.starts_on if name in selfish)
        for (who, faction), found in self.result_calls.items():
            if any(c.raises_self or c.starts_self & selfish for c in found):
                if who:
                    raised.add(who)
                elif faction:
                    factions.add(faction)
                else:
                    anyone = True
        for key, script in self.npc_script.items():
            if script in selfish:
                raised.add(key)
        self._rising = (raised, factions, anyone)
        return self._rising

    def npc(self, key: str) -> Actor | None:
        """The NPC `key` names, its rank lifted past every filter when a
        script or a dialogue result can raise it (RaiseRank)."""
        npc = self.npcs.get(key)
        if npc is not None and self.can_rise(key):
            npc = Actor(npc.race, npc.cls, npc.faction, ANY_RANK, npc.sex)
        return npc

    def can_rise(self, key: str) -> bool:
        raised, factions, anyone = self.rising()
        npc = self.npcs.get(key)
        return anyone or key in raised or (npc is not None and npc.faction in factions)

    def can_say(self, who: dict[str, str]) -> bool:
        """Whether some actor of the game, as its records prove it, passes
        every filter that picks a line's speaker (`passes` at the record's
        rank, `SAYER_FIELDS`, the cell): the creature or NPC the line
        names, else some NPC. Without `place` the cell and the placing go
        untested (a fixture with no cell)."""
        key = tuple(who.get(f, "") for f in SAYER_FIELDS)
        found = self._say.get(key)
        if found is None:
            found = self._can_say(who)
            self._say[key] = found
        return found

    def _can_say(self, who: dict[str, str]) -> bool:
        if who.get("never"):
            return False
        bars = Bars.of(who)
        named = who["speaker_id"]
        if named:
            script = self.npc_script.get(named, "")
            if named in self.creatures:
                if who.get("npc_only") or who.get("faction_only"):
                    return False
                script = self.creature_script.get(named, "")
            else:
                npc = self.npcs.get(named)
                if (npc is None or who.get("no_npc") or not passes(npc, who)
                        or not not_excluded(npc, who)):
                    return False
            return (named not in bars.not_id and self._declares(self.sayer(script), bars)
                    and self._stands(self.cells(named), bars))
        if who.get("no_npc"):
            return False
        if self._groups is None:
            groups: dict[Actor, dict[Sayer, Sayers]] = {}
            for key, npc in self.npcs.items():
                group = groups.setdefault(npc, {}).setdefault(
                    self.sayer(self.npc_script.get(key, "")), Sayers())
                group.keys.add(key)
                if self.placed is not None:
                    group.cells[key] = frozenset(self.placed.get(key, ()))
                    group.every.update(group.cells[key])
            self._groups = groups
        return any(passes(npc, who) and not_excluded(npc, who)
                   and any(self._declares(sayer, bars) and self._group_stands(group, bars)
                           for sayer, group in sayers.items())
                   for npc, sayers in self._groups.items())

    def _group_stands(self, group: Sayers, bars: Bars) -> bool:
        """Whether some NPC of `group` no NotId names stands in a cell the
        line allows (`_stands`). With none of them named, that is whether
        any cell one of them stands in is allowed."""
        if self.placed is None:
            return not group.keys <= bars.not_id
        if not bars.not_id & group.keys:
            return self._stands(group.every, bars)
        return any(key not in bars.not_id and self._stands(cells, bars)
                   for key, cells in group.cells.items())

    def sayer(self, script: str) -> Sayer:
        """What `_declares` reads of an actor running `script`."""
        return Sayer(self.script_locals.get(script, frozenset()),
                     self.script_short.get(script, frozenset()),
                     self.script_long.get(script, frozenset()))

    def cells(self, key: str) -> Iterable[str] | None:
        """The cells the actor `key` stands in; None when no placement is
        tested."""
        return None if self.placed is None else self.placed.get(key, ())

    @staticmethod
    def _declares(sayer: Sayer, bars: Bars) -> bool:
        """Whether an actor's script (`sayer`) declares every local a Local
        filter reads (`Filter::testFunctionLocal` rejects an actor without
        one) and none no value passes."""
        if bars.locals and not bars.locals <= sayer.locals:
            return False
        return not (bars.dead & sayer.locals or bars.short & sayer.short
                    or bars.long & sayer.long)

    def _stands(self, cells: Iterable[str] | None, bars: Bars) -> bool:
        """Whether one of `cells` passes the line's cell, NotCell and
        Weather filters; None (no placement tested) passes."""
        if cells is None:
            return True
        return any(name.startswith(bars.cell)
                   and not any(name.startswith(b) for b in bars.banned)
                   and not (bars.outside and name in self.indoor)
                   for name in cells)

    def witness(self, a: dict[str, str], b: dict[str, str]) -> bool:
        """Whether any group of NPCs passes both sets of record filters."""
        return not self._passing_groups(a).isdisjoint(self._passing_groups(b))

    def may_answer(self, line: dict[str, str], resp: dict[str, str],
                   cells: bool = True, stand: bool = True) -> bool:
        """Whether some actor may pass both a line's filters and a
        response's: `can_say` on the two filter sets at once, Local and Not
        filters, cells and bars together, but erring the other way. It says
        no only where the records prove it: an id with no record, an actor
        no reference places, and one a script, a result or a levelled list
        can move or spawn (`roaming`) may stand anywhere it can reach, an
        exterior actor talks to a player in the next cell (`place`), and a
        rank a RaiseRank can lift passes. `cells=False` drops the line's
        cell, named in another language than the placements. `stand=False`
        leaves out where the actor stands: the records alone (Locals, Not
        filters, the actor fields) decide. A game with no NPC record is not
        tested (`compatible`)."""
        if not self:
            return True
        if not cells:
            line = dict(line, speaker_cell="")
        key = (tuple(line.get(f, "") for f in SAYER_FIELDS),
               tuple(resp.get(f, "") for f in SAYER_FIELDS), stand)
        found = self._answer.get(key)
        if found is None:
            found = self._may_answer(line, resp, stand)
            self._answer[key] = found
        return found

    def _may_answer(self, line: dict[str, str], resp: dict[str, str],
                    stand: bool = True) -> bool:
        if line.get("never") or resp.get("never"):
            return False
        a, b = Bars.of(line), Bars.of(resp)
        if a.cell and b.cell and not (a.cell.startswith(b.cell) or b.cell.startswith(a.cell)):
            return False
        bars = Bars(a.not_id | b.not_id, a.locals | b.locals, a.dead | b.dead,
                    a.short | b.short, a.long | b.long, max(a.cell, b.cell, key=len),
                    a.banned | b.banned, a.outside or b.outside)
        # A NotCell naming a prefix of the cell required bars every cell
        # that cell names: no placement is needed to prove it.
        if any(ban and bars.cell.startswith(ban) for ban in bars.banned):
            return False
        ids = {line["speaker_id"], resp["speaker_id"]} - {""}
        if len(ids) > 1:
            return False
        sides = (line, resp)
        if ids:
            named = ids.pop()
            if named in self.creatures:
                if line["speaker_id"] != resp["speaker_id"] or any(
                        w.get("npc_only") or w.get("faction_only") for w in sides):
                    return False
                script = self.creature_script.get(named, "")
            else:
                npc = self.npc(named)
                if npc is None:
                    return True
                if any(w.get("no_npc") or not passes(npc, w) or not not_excluded(npc, w)
                       for w in sides):
                    return False
                script = self.npc_script.get(named, "")
            return (named not in bars.not_id and self._declares(self.sayer(script), bars)
                    and (not stand or self._may_stand(named, bars)))
        if line.get("no_npc") or resp.get("no_npc"):
            return False
        groups = self.reach_groups()
        for npc, sayer in self._passing_groups(line) & self._passing_groups(resp):
            if (not_excluded(npc, line) and not_excluded(npc, resp)
                    and self._declares(sayer, bars)
                    and any(k not in bars.not_id and (not stand or self._may_stand(k, bars))
                            for k in groups[(npc, sayer)])):
                return True
        return False

    def reach_groups(self) -> dict[tuple[Actor, Sayer], list[str]]:
        """The NPC ids by what `may_answer` reads of their records: the
        record, its rank lifted when a RaiseRank can (`npc`), and its
        script's locals (`Sayer`)."""
        if self._reach_groups is None:
            groups: dict[tuple[Actor, Sayer], list[str]] = {}
            for key in self.npcs:
                npc = self.npc(key)
                assert npc is not None
                groups.setdefault((npc, self.sayer(self.npc_script.get(key, ""))), []).append(key)
            self._reach_groups = groups
        return self._reach_groups

    def _passing_groups(self, who: dict[str, str]) -> set[tuple[Actor, Sayer]]:
        """Keep the groups that pass one side's record filters. Different
        lines and responses can share them even when their cells differ."""
        key = tuple(who.get(f, "") for f in PASSES_FIELDS)
        found = self._passing.get(key)
        if found is None:
            found = {g for g in self.reach_groups() if passes(g[0], who)}
            self._passing[key] = found
        return found

    def roaming(self) -> dict[str, int]:
        """Actor id -> how far it may leave the cells its references stand
        in (`ANYWHERE`, or `OUTDOORS`: across the exteriors): a move call
        naming it (`MOVE`), a spawn of its id (`SPAWN`), a levelled list
        holding it, its record's AI package (`PACKAGES`), a bare move or a `companion` local in its own script or
        one started on it, or a bare move in a result it may say. A result
        with no speaker id moves every NPC that passes its filters."""
        if self._roaming is not None:
            return self._roaming
        out: dict[str, int] = {}

        def mark(key: str, far: int) -> None:
            if far > out.get(key, 0):
                out[key] = far
        # How far each script moves the actor it runs on, StartScript too.
        selfish = {name: c.moves_self for name, c in self.script_calls.items() if c.moves_self}
        for name, declared in self.script_locals.items():
            if COMPANION in declared:
                selfish[name] = ANYWHERE
        grown = True
        while grown:
            grown = False
            for name, c in self.script_calls.items():
                far = max((selfish.get(s, 0) for s in c.starts_self), default=0)
                if far > selfish.get(name, 0):
                    selfish[name] = far
                    grown = True
        for c in [*self.script_calls.values(), *(c for _w, c in self.result_moves)]:
            for key, far in c.moved.items():
                mark(key, far)
            for key, script in c.starts_on:
                mark(key, selfish.get(script, 0))
        for scripts in (self.npc_script, self.creature_script):
            for key, script in scripts.items():
                mark(key, selfish.get(script, 0))
        for members in self.lists.values():
            for key in members:
                mark(key, ANYWHERE)
        for key, far in self.packaged.items():
            mark(key, far)
        for who, c in self.result_moves:
            far = max([c.moves_self, *(selfish.get(s, 0) for s in c.starts_self)])
            if not far:
                continue
            if who["speaker_id"]:
                mark(who["speaker_id"], far)
                continue
            bars = Bars.of(who)
            for (npc, sayer), keys in self.reach_groups().items():
                if passes(npc, who) and not_excluded(npc, who) and self._declares(sayer, bars):
                    for key in keys:
                        if key not in bars.not_id:
                            mark(key, far)
        self._roaming = out
        return out

    def _may_stand(self, key: str, bars: Bars) -> bool:
        """Whether the actor `key` may stand where the player passes the
        cell, NotCell and Weather filters of `bars`: anywhere when no
        placement is tested, no reference places it, or it roams
        (`roaming`); else in its cells and the exteriors next to them,
        and in any exterior when it stands in one (`near`) and roams
        outdoors."""
        if self.placed is None:
            return True
        cells = self.placed.get(key)
        far = self.roaming().get(key, 0)
        if cells is None or far >= ANYWHERE:
            return True
        inner = self.inner.get(key, set())
        outer = (cells - inner) | self.near.get(key, set())
        if any(name.startswith(bars.cell)
               and not any(name.startswith(b) for b in bars.banned)
               and not (bars.outside and name in inner and name not in outer)
               for name in cells | outer):
            return True
        return far >= OUTDOORS and key in self.near and self._outside(bars)

    def _outside(self, bars: Bars) -> bool:
        """Whether some exterior passes the cell and NotCell filters."""
        key = (bars.cell, bars.banned)
        found = self._outdoor.get(key)
        if found is None:
            found = any(name.startswith(bars.cell)
                        and not any(name.startswith(b) for b in bars.banned)
                        for name in self.outdoors)
            self._outdoor[key] = found
        return found


def split(joined: str) -> set[str]:
    """A `SEP`-joined set of `speaker` (empty for none)."""
    return set(joined.split(SEP)) if joined else set()


def not_excluded(npc: Actor, who: dict[str, str]) -> bool:
    """Whether the NPC passes the line's NotFaction, NotClass and NotRace
    filters (`Filter::getSelectStructBoolean`), has a faction when a
    function needs one, and leaves the player a sex PcSex and SameSex both
    allow (`select_bars`; PcSex is 1 for a female player)."""
    pc, same = who.get("pc_sex", ""), who.get("same_sex", "")
    if pc and same and (pc == "1") != ((npc.sex == "female") == (same == "1")):
        return False
    if (who.get("pc_faction") and npc.faction == who["pc_faction"]
            and (who.get("same_faction") == "0"
                 or (who.get("pc_top_rank") and who.get("rank_needed")))):
        return False
    return ((npc.faction or not who.get("faction_only"))
            and npc.faction not in split(who.get("not_faction", ""))
            and npc.cls not in split(who.get("not_class", ""))
            and npc.race not in split(who.get("not_race", "")))


def passes(npc: Actor, filters: dict[str, str]) -> bool:
    """Whether the NPC passes the race, class, faction, rank and sex
    filters of `filters`, as `Filter::testActor` tests them
    (references/openmw/apps/openmw/mwdialogue/filter.cpp). The rank is the
    record's (`Npc::getPrimaryFactionRank`), unless a RaiseRank can lift it
    (`Actors.npc`)."""
    race, cls = filters["speaker_race"], filters["speaker_class"]
    if (race and race != npc.race) or (cls and cls != npc.cls):
        return False
    faction, rank = filters["speaker_faction"], filters.get("speaker_rank", "")
    own_rank = npc.rank if npc.faction else -1
    if faction == FACTIONLESS:
        if npc.faction:
            return False
    elif faction:
        if faction != npc.faction or (rank and own_rank < int(rank)):
            return False
    elif rank and own_rank < int(rank):
        return False
    return not filters["sex"] or filters["sex"] == npc.sex


def compatible(line, resp, cells: bool = True,
               actors: Actors | None = None) -> bool:
    """Could one actor pass both filter sets? Empty means "any".

    The engine matches a cell filter as a prefix of the current cell's name,
    so two cell filters can both pass when one is a prefix of the other.
    `cells=False` ignores the cell, for a caller whose two sides name cells
    in different languages.

    With the game's speakers (`actors`), the engine's actor test decides
    what the records can decide (`Filter::testActor`):

      * a speaker id naming a creature matches only that id on the other
        side, whatever the NPC filters say: a creature is offered only the
        responses that name it, never says a line that names no speaker,
        and passes every race, class, faction and sex filter;
      * a speaker id naming an NPC must pass the other side's race, class,
        faction, rank and sex filters (`passes`);
      * when neither side names a speaker, some NPC of the game must pass
        both (`Actors.witness`).

    An id with no record stays "any", as does every test without `actors`;
    with no NPC record in them only the creature test runs (a test
    fixture of dialogue alone).
    """
    if cells:
        a, b = line["speaker_cell"], resp["speaker_cell"]
        if a and b and not (a.startswith(b) or b.startswith(a)):
            return False
    if actors is not None:
        for one, other in ((line, resp), (resp, line)):
            key = one["speaker_id"]
            if key and key in actors.creatures:
                return other["speaker_id"] == key
    for f in SPEAKER_FIELDS:
        a, b = line[f], resp[f]
        if f == "speaker_cell" or not a or not b or a == b:
            continue
        return False
    if not actors:
        return True
    ids = (line["speaker_id"], resp["speaker_id"])
    for one, other in ((line, resp), (resp, line)):
        key = one["speaker_id"]
        npc = actors.npc(key) if key else None
        if npc is not None and not passes(npc, other):
            return False
    if not any(ids):
        return actors.witness(line, resp)
    return True


def scan_src(dirs, actors: Actors | None = None):
    """(topics, lines, es_topics, dead) over the plugin directories, each
    record given to `actors` when given (`Actors.add`).

    topics:    Topic id as written -> [speaker filters of its responses]
    lines:     [(id, topic id, speaker filters, Spanish text, sex-copy
               sibling)] for every spoken DialogueInfo, one entry per plugin
               copy. The sibling is `align.sex_copy_of` the previous live
               info of the topic, "" when there is none: one step only;
               `copy_owners` follows the chain to the line with the rows.
    es_topics: the same dialogue in align.scan's shape, so align's own
               topic pairing can name the English topic.
    dead:      the indices of es_topics the plugin deletes -- the rename
               stubs, which are not topics of the built game (see
               `english_ids`).
    """
    topics, lines, es_topics = {}, [], []
    dead: set[int] = set()
    for records in align.src_files(dirs):
        cur, kind, sig = None, None, None
        before = None  # the previous live info of the topic
        before_prev = None  # and the one before it, for align.sex_copy_of
        for rec, signed in zip(records, align.unsplit(records)):
            t = rec.get("type")
            if actors is not None:
                actors.add(rec)
            if t == "Dialogue":
                before = before_prev = None
                cur, kind = str(rec.get("id") or ""), rec.get("dialogue_type")
                sig = (cur, kind, [])
                es_topics.append(sig)  # align.scan's shape: deleted ones too
                if align.deleted(rec):
                    dead.add(len(es_topics) - 1)
                    # The English topic the Spanish plugin replaced with a
                    # renamed copy: no longer a topic in the built plugin.
                    cur, kind = None, None
                elif kind == "Topic" and cur.strip():
                    topics.setdefault(cur, [])
            elif t == "DialogueInfo" and cur is not None:
                if align.deleted(rec):
                    continue
                sig[2].append((str(rec.get("id") or "").lower(),
                               align.info_sig(signed),
                               str(rec.get("speaker_id") or ""),
                               str(rec.get("script_text") or "")))
                who = speaker(rec)
                if kind == "Topic":
                    topics[cur].append(who)
                if kind in LINE_TYPES:
                    lines.append((str(rec.get("id") or ""), cur, who,
                                  str(rec.get("text") or ""),
                                  align.sex_copy_of(rec, before, before_prev) or ""))
                before_prev, before = before, rec
    return topics, lines, es_topics, dead


# --- English --------------------------------------------------------------

def english_topic_index(en_topics: list[align.Topic],
                        in_topic: dict[tuple[int, str], dict[str, str]]
                        ) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """(entry id (lower) -> English topic ids, English text -> topic ids),
    the topic ids keyed by `engine_fold`; an entry id keeps the
    lowercase key of align.py's topic signatures.

    Both indexes are restricted to Topic dialogue and are used as votes, so
    each maps to the *set* of topics that hold the evidence: an entry id or
    a line of text that two topics share proves nothing about either.
    """
    by_entry: dict[str, set[str]] = {}
    by_text: dict[str, set[str]] = {}
    for i, (tid, dtype, infos) in enumerate(en_topics):
        if dtype != "Topic" or not tid.strip():
            continue
        for iid, _s, _sp, _st in infos:
            by_entry.setdefault(iid, set()).add(engine_fold(tid))
            text = (in_topic.get((i, iid)) or {}).get("text", "")
            if text.strip():
                by_text.setdefault(align.esc(text), set()).add(engine_fold(tid))
    return by_entry, by_text


def dialogue_rows(aligned: str | os.PathLike[str]) -> Iterable[DialogueRow]:
    """Topic votes and line owners read the same aligned dialogue.
    Keep only the fields they use while sharing a game's reads."""
    path = os.fspath(aligned)
    if _reads is not None and path in _reads.dialogue:
        return _reads.dialogue[path]
    rows = ((r["id"], engine_fold(r["topic"]), r["en"], r["match"])
            for r in read_aligned(path, core_only=True)
            if r["type"] == "DialogueInfo" and r["field"] == "text")
    if _reads is None:
        return rows
    _reads.dialogue[path] = list(rows)
    return _reads.dialogue[path]


def vote_pairs(aligned: str | os.PathLike[str], wanted: set[str],
               by_entry: dict[str, set[str]], by_text: dict[str, set[str]]
               ) -> tuple[dict[str, str], dict[str, list[str]]]:
    """({Spanish topic: English topic}, {topic: tied names}), the topics
    keyed by `engine_fold`.

    The vote that pairs a topic whose entry ids were all regenerated. Every
    aligned DialogueInfo row names its Spanish topic and carries the English
    text align.py paired it with; whichever English Topic that line belongs
    to is one vote for "this Spanish topic is that English topic". A row
    votes only when the evidence names exactly one English topic, by entry
    id where the id survived translation and by the English text otherwise.
    The majority wins; a tie pairs nothing and is reported.
    """
    votes: dict[str, Counter[str]] = {}
    for iid, topic, text, _match in dialogue_rows(aligned):
        if topic not in wanted:
            continue
        cands = by_entry.get(iid.lower()) or by_text.get(text) or set()
        if len(cands) == 1:
            votes.setdefault(topic, Counter())[next(iter(cands))] += 1
    pairs: dict[str, str] = {}
    ties: dict[str, list[str]] = {}
    for topic, counted in votes.items():
        best = max(counted.values())
        winners = sorted(name for name, n in counted.items() if n == best)
        if len(winners) == 1:
            pairs[topic] = winners[0]
        else:
            ties[topic] = winners
    return pairs, ties


def english_ids(en_paths: list[str], es_topics: list[align.Topic],
                failures: list[dict[str, Any]] | None = None,
                dead: set[int] | None = None,
                aligned: str | os.PathLike[str] | None = None,
                report: bool = False,
                registry: "Registry | None" = None,
                en_snapshot: tuple[list[align.Topic],
                                   dict[tuple[int, str], dict[str, str]]]
                | None = None) -> dict[str, list[str]]:
    """Spanish topic id (`engine_fold`) -> all paired English topic names.

    align.py already pairs the two dialogue trees -- by shared entry id, by
    topic id, then by structural signature -- because the Spanish plugins
    regenerated ~4000 entry ids. Reusing it keeps one answer in the project
    for "which English topics share this translated name".

    Two corrections sit on top of it:

      * `dead` names the indices of the `DELETED` Dialogue stubs
        `rename_topic.py` leaves where a topic was renamed. They are not
        topics of the built game, and offering them to `align.pair_topics`
        loses the rename: the empty `pilgrimage` stub wins stage 2 (same
        topic id) against the English `pilgrimage`, so the live
        `peregrinaje` is left to pair with Bethesda's typo topic
        `pligrimage`, and both `topic_collisions.py` and `topic_graph.py`
        then read the graph wrong on either side. Excluding them is not a
        change of pairing policy: `protect.Vocabulary.add` already refuses
        the same records (DEC-0078).
      * `aligned` turns the remaining unpaired live topics over to
        `vote_pairs`, which reads the pairing align.py already committed to
        line by line instead of guessing from signature overlap. That is
        what places the Bloodmoon topics whose entry ids were all
        regenerated and whose names were translated, `snow`/`nieve` and
        `wolves`/`lobos` among them, which `MIN_TOPIC_OVERLAP` never
        reaches.

      * `registry` is the committed `topics.tsv` (`align.read_topics`) and is
        read directly as the authority. Rows for the same Spanish id across
        masters are unioned. Only callers without a registry use the older
        heuristic stages and aligned-row vote.

      * `en_snapshot` lets a caller that already read the English masters
        provide their topics and text index. It changes no pairing result.

    An English topic absent from the registry whose entries all belong to
    one Spanish topic is still attached as an alias (Bethesda's duplicate
    `pilgrimage`/`pligrimage` entries, which the registry also names as a
    fold). A topic still unpaired falls back to
    an identical English id, which is what a topic named after a place has
    ("Vas"). A registry row with an empty English side is settled, not
    unpaired. With `report`, actual ties and unpaired live topics are listed
    on stderr and counted on a summary line of their own.
    """
    if en_snapshot is None:
        _en, en_topics, in_topic = align.scan(english_files(en_paths))
    else:
        en_topics, in_topic = en_snapshot
    names: dict[str, str] = {}
    for tid, dtype, _infos in en_topics:
        if dtype == "Topic" and tid.strip():
            names.setdefault(engine_fold(tid), tid)

    dropped = set(dead or ())
    live = [n for n in range(len(es_topics)) if n not in dropped]
    subset = [es_topics[n] for n in live]
    origins: dict[str, dict[str, str]] = {}
    if registry is not None:
        # The committed registry is the answer, and unlike pair_topics it can
        # be read without reparsing master metadata or guessing through the
        # merged three-master tree. Unioning rows with the same Spanish id is
        # intentional: the id can patch the same topic in several masters.
        live_ids = {engine_fold(tid) for tid, kind, _infos in subset
                    if kind == "Topic" and tid.strip()}
        # A fold's row with no Spanish id of its own takes the id it folds
        # into (tools/links/topics.py#fold_targets).
        for row in registry.rows:
            es_id = engine_fold(registry.spanish(row))
            if (row.kind == "Topic" and es_id in live_ids
                    and row.topic_en):
                origins.setdefault(es_id, {}).setdefault(
                    engine_fold(row.topic_en), row.topic_en)
    else:
        for i, j in align.pair_topics(en_topics, subset, failures):
            es_id, en_id = engine_fold(subset[i][0]), en_topics[j][0]
            if es_id and en_id:
                origins.setdefault(es_id, {}).setdefault(engine_fold(en_id), en_id)

    settled_without_english: set[str] = set()
    if registry is not None:
        paired_names = {engine_fold(row.topic_es) for row in registry.rows
                        if row.kind == "Topic" and row.topic_es and row.topic_en}
        settled_without_english = {
            engine_fold(row.topic_es) for row in registry.rows
            if row.kind == "Topic" and row.topic_es and not row.topic_en
            and engine_fold(row.topic_es) not in paired_names
        }

    # An English topic no Spanish topic claimed, all of whose entries live in
    # one live Spanish topic, is another name for that topic rather than a
    # topic the translation dropped. Bethesda shipped the single entry of
    # "pilgrimage" a second time under the typo "pligrimage": pair_topics is
    # one-to-one, so the Spanish "peregrinaje" can only win one of the two,
    # and the other would read as a missing link on every line.
    owner: dict[str, set[str]] = {}
    for n in live:
        tid, dtype, infos = es_topics[n]
        if dtype != "Topic" or not tid.strip():
            continue
        for iid, _s, _sp, _st in infos:
            owner.setdefault(iid, set()).add(engine_fold(tid))
    claimed = {name for labels in origins.values() for name in labels}
    for tid, dtype, infos in en_topics:
        if dtype != "Topic" or not infos or engine_fold(tid) in claimed:
            continue
        owners = [owner.get(iid) for iid, _s, _sp, _st in infos]
        if all(o and o == owners[0] for o in owners) and len(owners[0]) == 1:
            es_id = next(iter(owners[0]))
            if es_id not in settled_without_english:
                origins.setdefault(es_id, {})[engine_fold(tid)] = tid
    unpaired = {engine_fold(es_topics[n][0]) for n in live
                if es_topics[n][1] == "Topic" and es_topics[n][0].strip()
                and not origins.get(engine_fold(es_topics[n][0]))
                and engine_fold(es_topics[n][0]) not in settled_without_english}
    ties: dict[str, list[str]] = {}
    if aligned and unpaired and os.path.exists(aligned):
        by_entry, by_text = english_topic_index(en_topics, in_topic)
        voted, ties = vote_pairs(aligned, unpaired, by_entry, by_text)
        for es_id, en_id in voted.items():
            origins.setdefault(es_id, {}).setdefault(en_id, names[en_id])
            unpaired.discard(es_id)

    for n in live:  # a topic that kept its English id needs no pairing
        key = engine_fold(es_topics[n][0])
        if (not origins.get(key) and key in names
                and key not in settled_without_english):
            origins[key] = {key: names[key]}
            unpaired.discard(key)
    if report:
        if ties:
            print(f"topic-pairing: {len(ties)} topics tied and stayed unpaired: "
                  + ", ".join(sorted(ties)), file=sys.stderr)
        if unpaired:
            print(f"topic-pairing: {len(unpaired)} live topics unpaired: "
                  + ", ".join(sorted(unpaired)), file=sys.stderr)
        # Unconditional summary, so the check runner can ratchet the counts.
        print(f"topic-pairing: {len(ties)} tied, {len(unpaired)} unpaired",
              file=sys.stderr)
    return {topic: sorted(labels.values(), key=str.lower)
            for topic, labels in origins.items()}


def copy_owners(lines: Iterable[tuple[str, str, str]], copies: set[str]
                ) -> dict[tuple[str, str], str]:
    """(id, topic) -> the id whose links.tsv rows the line shares, for each
    line aligned as a copy (TOOL-0276), the ids keyed by `engine_fold`.

    `lines` gives (id, topic, copy_of), copy_of being `align.sex_copy_of`
    the line before it. A copy can copy a copy: in a line split by speaker
    and by player sex (DEC-0390(3)) FmF copies Fm, which copies Mm, and
    only Mm holds rows. So the walk follows copy_of while each line on the
    way is aligned as a copy, and stops at the first line that is not
    (Regression: 4177538260429124847F found only its sibling's sibling's
    rows one step away and failed linkmap)."""
    step: dict[tuple[str, str], str] = {}
    for iid, topic, copy_of in lines:
        if copy_of:
            step.setdefault((engine_fold(iid), engine_fold(topic)), copy_of)
    owners: dict[tuple[str, str], str] = {}
    for (iid, topic) in step:
        if iid not in copies:
            continue
        owner, current, seen = "", iid, {iid}
        while current in copies:
            nxt = step.get((current, topic), "")
            if not nxt or engine_fold(nxt) in seen:
                break
            owner, current = nxt, engine_fold(nxt)
            seen.add(current)
        if owner:
            owners[(iid, topic)] = owner
    return owners


def read_english(aligned: str | os.PathLike[str],
                 copies: set[str] | None = None
                 ) -> tuple[dict[tuple[str, str], str], dict[str, str]]:
    """(id, topic) -> English text, plus an id-only index, the ids keyed by
    `engine_fold`.

    `copies`, when given, collects the ids aligned as speaker-sex copies,
    the ones whose sibling's manifest rows apply (TOOL-0276)."""
    by_key: dict[tuple[str, str], str] = {}
    by_id: dict[str, str] = {}
    for iid, topic, text, match in dialogue_rows(aligned):
        i = engine_fold(iid)
        if copies is not None and match in align.COPY_MATCHES:
            copies.add(i)
        if (i, topic) in by_key and by_key[(i, topic)] != text:
            raise ValueError(f"topic-collisions: ambiguous English for {i} topic {topic}")
        by_key[(i, topic)] = text
        # Only genuinely topic-less legacy rows allow an id-only lookup.
        if not topic:
            by_id[i] = text
    return by_key, by_id


# --- exceptions -----------------------------------------------------------

def read_manifest(path: str | None) -> Any:
    """The hyperlink manifest as `linkmap check` indexes it, or None when
    there is no file. linkmap imports this module, so it is imported here,
    when the check runs."""
    if not path or not os.path.exists(path):
        return None
    from tools.links import linkmap  # noqa: E402
    return linkmap.Manifest(linkmap.read_map(path))


def declared(manifest: Any, iid: str, topic: str, sibling: str, t_es: str) -> bool:
    """Whether the manifest declares this match: a `link` row for the topic."""
    key = engine_fold(t_es)
    for row in manifest.for_line(iid, topic, sibling):
        if engine_fold(row.topic) != key:
            continue
        if row.kind == "link":
            return True
    return False


# --- the check ------------------------------------------------------------

def word_at(text: str, beg: int, end: int) -> str:
    """The lowercased word a match sits in: the match, run on to the end of
    the word it ends in ("vas", "guardias"); reports name a match by it
    (`linkmap.word_at` is this function). An explicit
    link `@form#` sits in its shown form."""
    if text.startswith("@", beg) and text[end - 1:end] == "#":
        return markers.name(text[beg + 1:end - 1]).lower()
    stop = end
    while stop < len(text) and text[stop].isalnum():
        stop += 1
    return text[beg:stop].lower()


def snippet(text, start, end):
    pad = max(0, SNIPPET - (end - start)) // 2
    a, b = max(0, start - pad), min(len(text), end + pad)
    s = text[a:b]
    return ("..." if a else "") + esc(s) + ("..." if b < len(text) else "")


def check(aligned: str, src_dirs: list[str], en_paths: list[str], out: str,
          map_path: str | None = None, registry: str | None = None) -> tuple[int, int]:
    copies: set[str] = set()
    en_by_key, en_by_id = read_english(aligned, copies)
    actors = Actors()
    topics, lines, es_topics, dead = scan_src(src_dirs, actors)
    en_of = english_ids(en_paths, es_topics, dead=dead, aligned=aligned,
                        report=True, registry=align.read_topics(registry))

    words = sorted(t for t in topics if t.strip())

    cands = {}
    for t in words:
        origins = en_of.get(engine_fold(t), [])
        # The English side is a reporting filter, not the engine model: a
        # deliberate whole-word link in the English line means the Spanish
        # occurrence is a real, intended translation of it, so it is
        # narrowed with protect.whole_word_only rather than left as an
        # engine-true (prefix-permitting) match.
        origin_trie = protect.build_trie(origins) if origins else None
        cands[engine_fold(t)] = (t, "; ".join(origins), origin_trie, topics[t])
    if not cands:
        return 0, 0
    topic_trie = protect.build_trie(cand[0] for cand in cands.values())

    manifest = read_manifest(map_path)
    by_manifest: set[tuple[str, str, str]] = set()
    rows, seen = [], set()
    owners = copy_owners(((iid, topic, copy_of) for iid, topic, _who, _es, copy_of in lines),
                         copies)
    for iid, topic, who, es, _copy_of in lines:
        line_key = (engine_fold(iid), engine_fold(topic))
        sibling = owners.get(line_key, "")
        # The engine model: a separator required before a match, nothing
        # required after it, longest match wins on overlap.
        matches = protect.hyperlinks(es, topic_trie)
        for beg, end, key in matches:
            if protect.is_explicit(es, (beg, end, key)):
                continue  # deliberate by construction: phrase-forms.tsv maps it
            hit = cands.get(key)
            if hit is None:
                continue
            t_es, t_en, origin_trie, responses = hit
            if manifest is not None and declared(manifest, iid, topic, sibling, t_es):
                by_manifest.add((key, *line_key))
                continue
            copy_key = (key, *line_key, es, tuple(who[f] for f in SPEAKER_FIELDS))
            if copy_key in seen:
                continue
            en = en_by_key.get(line_key)
            if en is None:
                en = en_by_id.get(line_key[0], "")
            en = en.replace("\\n", " ")
            if origin_trie is not None:
                en_matches = protect.resolve_overlaps(
                    protect.trie_matches(en, origin_trie))
                if protect.whole_word_only(en, en_matches):
                    continue
            if not any(compatible(who, r, actors=actors) for r in responses):
                continue
            seen.add(copy_key)
            rows.append((t_es, t_en, "DialogueInfo", iid, "text",
                         ";".join(v for v in
                                  (who[f] for f in SPEAKER_FIELDS) if v),
                         snippet(es, beg, end), topic))

    rows.sort(key=lambda r: (r[0].lower(), r[3]))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("topic_es\ttopic_en\ttype\tid\tfield\tspeaker\tsnippet\ttopic\n")
        for row in rows:
            f.write("\t".join(row) + "\n")

    if manifest is not None:
        print(f"topic-collisions: {len(by_manifest)} line links declared in "
              f"{map_path} skipped", file=sys.stderr)
    return len(rows), len({r[0] for r in rows})


def main(argv):
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("aligned", nargs="?")
    p.add_argument("src", nargs="*")
    p.add_argument("--layer")
    p.add_argument("--en", nargs="+")
    p.add_argument("--out")
    p.add_argument("--map")
    p.add_argument("-h", "--help", action="store_true")
    args = p.parse_args(argv[1:])
    if args.help:
        sys.exit(__doc__)
    from tools.layout import tree
    layout = tree()
    layer = layout.layer(args.layer).id
    args.aligned = args.aligned or str(layout.aligned(layer))
    args.src = args.src or [str(d) for item in layout.ancestry(layer)
                            for d in layout.plugin_dirs(item.id)]
    args.en = args.en or [str(layout.english(m)) for m in layout.masters(layer)]
    args.out = args.out or str(layout.tmp(layer) / "topic-collisions.tsv")
    args.map = args.map or str(layout.place(layer, "links"))
    n, m = check(args.aligned, args.src, args.en, args.out, args.map,
                 str(layout.place(layer, "topics")))
    print(f"topic-collisions: {n} hits on {m} topics -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
