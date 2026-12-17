#!/usr/bin/env python3
"""The hyperlink manifest: every link of every Spanish dialogue line, declared.

Usage:
    python3 -m tools.links.linkmap seed      [--layer <id>] [--map <tsv>] [common options]
    python3 -m tools.links.linkmap check     [--layer <id>] [--map <tsv>] [--out <tsv>]
    python3 -m tools.links.linkmap learnable [--layer <id>] [--map <tsv>] [--out <tsv>]
    python3 -m tools.links.linkmap prune     [--layer <id>] [--map <tsv>] [--log <tsv>]
    python3 -m tools.links.linkmap counts    [--layer <id>] [--map <tsv>]

Common options: --aligned <tsv> --src <plugin dir>... --en <english.json>...
The defaults are the layer's own inputs (tools/layout.py), the ones
`just topic-graph` reads: its manifest, its aligned table, its ancestry's
plugin directories and the English dumps of its masters; reports go to the
layer's tmp folder.

The links document (docs/links.md) is the design document: the data format, the problem
classes and their message formats, the engine model and its limits, and the
batch round trip (TOOL-0325). In short:

  * `links.tsv` declares, per dialogue line, each Spanish link as `link`
    (keyed by line and topic; every Spanish link is a marker, written on
    purpose), and each English link the Spanish deliberately does not carry
    as `en-accident` or `en-drop`.
  * `check` walks every spoken Spanish line with the engine model of
    tools/links/topic_graph.py (imported, not re-implemented) and reports
    unreachable, undeclared, miscounted, not-carried, unnoted and stale;
    on a mod layer, over its whole game against the English game with the
    mod (`mod_check`).
  * `learnable` asks, per English topic the English makes learnable (a
    linking line or an AddTopic), whether the Spanish still makes one of its
    Spanish topics learnable.
  * `counts` writes each miscounted line's marker count into the layer's
    own file (`count_fixes`), the migration's one-off and a fixer after
    a hand edit.
  * `seed` writes the file from the current tree, splitting today's links by
    the English, and keeps every row and note already written.
  * `prune` deletes from the layer's file the rows `check` reports
    unreachable or stale that no game below the layer needs, and nothing
    else (`prune_main`).
"""

from __future__ import annotations

import argparse
import collections
import copy
import glob
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from tools.layout import tree as layout_tree  # noqa: E402
from tools.tree import align  # noqa: E402
from tools.tree import keeps  # noqa: E402
from tools.tree import markers  # noqa: E402
from tools.tree import protect  # noqa: E402
from tools.tree.protect import engine_fold  # noqa: E402
from tools.links import markup  # noqa: E402
from tools.links import phrase_forms  # noqa: E402
from tools.links import topic_collisions  # noqa: E402
from tools.links import topic_graph  # noqa: E402

if TYPE_CHECKING:
    from tools.mods.renames import Maps
    from tools.links.topics import Registry
    from tools.mods import merge

Record = topic_graph.Record


def default_map(layer: str | None = None) -> str:
    """Where the layer's manifest lives (written by `seed` if it is missing)."""
    return str(layout_tree().place(layer, "links"))

# --- the manifest ------------------------------------------------------------

LINK = "link"                # a Spanish link: (id, topic)
EN_ACCIDENT = "en-accident"  # an English link that is itself an accident
EN_DROP = "en-drop"          # an English link the Spanish cannot carry
KINDS = (LINK, EN_ACCIDENT, EN_DROP)
# A mod layer's row only (`layer_rows`): the parent's `link` row of this id
# and topic does not hold in the layer's build, since the mod's English no
# longer makes that link. Note required.
DROP = "drop"
LAYER_KINDS = KINDS + (DROP,)
EN_KINDS = (EN_ACCIDENT, EN_DROP)
COLUMNS = ("kind", "id", "dialogue", "topic", "count", "note")
# A written count: 2 or more, in ASCII digits (one marker is written empty).
COUNT = re.compile(r"[2-9]|[1-9][0-9]+")
ANY = keeps.ANY

HEADER = """\
# The hyperlink manifest (docs/links.md). One row per declared link of a
# spoken dialogue line (Topic, Greeting, Persuasion; never Voice, never books),
# and per way a journal entry differs from its English entry's links (rule J).
#   link         the Spanish links `topic` on purpose, by a marker; `count`
#                is how many markers of it the line holds, empty for one
#   en-accident  the English links `topic` (an English id) by accident; the
#                Spanish need not carry it. Note required
#   en-drop      the English links `topic` on purpose and the Spanish cannot
#                carry it (gender, number...). Note required
# `dialogue` names the line's own topic only for an INFO id Bethesda reused in
# two topics; it is empty otherwise. `*` as the id of an en-* row covers every
# spoken line. `#` starts a comment line only; the note is free prose.
"""

LAYER_HEADER = """\
# A mod layer's file also holds
#   drop         the parent's `link` row of this id and topic does not hold
#                here: the mod's English no longer makes the link. Note required
# A parent's rows follow a text the mod moves to another INFO id
# (tools/links/linkmap.py#text_moves); a drop row names the id the text has now.
# An id written `<layer>:<id>` names that layer's copy of the journal entry, in
# a game that loads it with this one (Manifest.for_line): the row replaces the
# plain row of its side (link or en-*) and topic for that copy alone.
# An id written `+<layer>:<id>` names the line in a game that loads `<layer>`
# with this one alone, whichever copy it shows: the row replaces the plain row
# of its side and topic there, a drop row hides it, and no other game reads it.
"""

# Joins a layer and an INFO id in a row that covers one copy (`copy_id`).
COPY = ":"
# Opens the id of a row that holds only in a game with a layer (`with_id`).
WITH_LAYER = "+"


def copy_id(layer: str, iid: str) -> str:
    """The id a row writes to cover `layer`'s copy of the INFO `iid`."""
    return layer + COPY + iid


def with_id(layer: str, iid: str) -> str:
    """The id a row writes to cover the INFO `iid` in a game that loads
    `layer` with the row's layer (TOOL-0885)."""
    return WITH_LAYER + layer + COPY + iid


def with_layer(rid: str) -> str:
    """The layer a row of a game with a layer (`with_id`) names; '' for any
    other row."""
    return rid[len(WITH_LAYER):].partition(COPY)[0] if rid.startswith(WITH_LAYER) else ""


def scoped_line(rid: str) -> str:
    """The INFO id a row's id covers: its own, or the one a copy row
    (`copy_id`) or a row of the game with a layer (`with_id`) names."""
    return rid.removeprefix(WITH_LAYER).partition(COPY)[2] if COPY in rid else rid


@dataclass
class Row:
    kind: str
    id: str
    dialogue: str
    topic: str
    # How many markers of `topic` a `link` row's line holds (rule M): empty
    # for one, else an integer of at least 2. Empty on every other kind.
    count: str
    note: str
    line: int = 0
    # The file the row was read from; with `line`, what names the row
    # across the games that read it (`prune_main`).
    path: str = field(default="", compare=False)

    def key(self) -> tuple[str, str, str, str, str]:
        """What identifies a row: its side and its ids as `engine_fold`
        keys them."""
        side = "en" if self.kind in EN_KINDS else "es"
        return (side, engine_fold(self.id), engine_fold(self.dialogue),
                engine_fold(self.topic), "")

    @property
    def n(self) -> int:
        """The markers the row declares: its `count`, 1 when empty."""
        return int(self.count) if self.count else 1

    def shown(self) -> str:
        where = self.id + ("@" + self.dialogue if self.dialogue else "")
        text = f"{self.kind} {where} {self.topic}"
        return text + (f" x{self.count}" if self.count else "")

    def fields(self) -> list[str]:
        return [self.kind, self.id, self.dialogue, self.topic, self.count,
                self.note]


def count_field(n: int) -> str:
    """`Row.count` for `n` markers: empty for one."""
    return "" if n == 1 else str(n)


def read_map(path: str, layered: bool = False) -> list[Row]:
    """The manifest's rows. A missing file declares nothing.

    Format errors raise ValueError: a wrong field count, an unknown kind, an
    empty id or topic, a count on a row that is no `link` or one that is no
    integer of at least 2 (one marker is written empty), `*` anywhere but
    the id of an en-* row, a duplicate key. A
    `drop` row is a kind only a mod layer's file (`layered`) holds, and it
    needs a note.
    """
    kinds = LAYER_KINDS if layered else KINDS
    rows: list[Row] = []
    if not os.path.exists(path):
        return rows
    header = False
    real = os.path.realpath(path)
    seen: dict[tuple[str, str, str, str, str], int] = {}
    with open(path, encoding="utf-8") as stream:
        for number, raw in enumerate(stream, 1):
            body = raw.rstrip("\n")
            if not body.strip():
                continue
            if body.lstrip().startswith("#"):
                named = tuple(p.strip() for p in body.lstrip().lstrip("#").split("\t"))
                if named == COLUMNS:
                    header = True
                continue
            parts = [p.strip() for p in body.split("\t")]
            if len(parts) != len(COLUMNS):
                raise ValueError(f"{path}:{number}: need " + "<TAB>".join(COLUMNS))
            row = Row(*parts, line=number, path=real)
            if row.kind not in kinds:
                raise ValueError(f"{path}:{number}: kind must be " + ", ".join(kinds))
            if row.kind == DROP and not row.note:
                raise ValueError(f"{path}:{number}: a drop row needs a note")
            if not row.id or not row.topic:
                raise ValueError(f"{path}:{number}: id and topic are required")
            if row.count and (row.kind != LINK or not COUNT.fullmatch(row.count)):
                raise ValueError(f"{path}:{number}: count must be empty (one marker) or, "
                                 "on a link row, an integer of at least 2")
            if ANY in (row.topic, row.count, row.dialogue) or (
                    row.id == ANY and row.kind not in EN_KINDS):
                raise ValueError(f"{path}:{number}: `*` only as the id of an "
                                 "en-accident or en-drop row")
            if row.id.startswith(WITH_LAYER) and (
                    not row.id.partition(COPY)[2] or len(row.id.partition(COPY)[0]) < 2):
                raise ValueError(f"{path}:{number}: an id `{WITH_LAYER}<layer>{COPY}<id>` "
                                 "names a layer and an INFO id")
            key = row.key()
            if key in seen:
                raise ValueError(f"{path}:{number}: duplicate row, already at "
                                 f"line {seen[key]}")
            seen[key] = number
            rows.append(row)
    if not header:
        raise ValueError(f"{path}: no `# " + "<TAB>".join(COLUMNS) + "` header line")
    return rows


def sort_key(row: Row) -> tuple[int, str, str, str, str]:
    return (LAYER_KINDS.index(row.kind), row.topic.lower(), row.id.lower(),
            row.dialogue.lower(), row.count)


def map_text(rows: Iterable[Row], layered: bool = False) -> str:
    """The exact text a topic rename writes, including the header."""
    return (HEADER + (LAYER_HEADER if layered else "") + "# " + "\t".join(COLUMNS) + "\n"
            + "".join("\t".join(row.fields()) + "\n" for row in sorted(rows, key=sort_key)))


def write_map(path: str, rows: Iterable[Row], layered: bool = False) -> None:
    text = map_text(rows, layered)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    Path(tmp).write_text(text, encoding="utf-8")
    os.replace(tmp, path)


class Manifest:
    """The rows, indexed the way a line looks them up."""

    def __init__(self, rows: list[Row]) -> None:
        self.rows = rows
        self.by_id: dict[str, list[Row]] = {}
        self.en_rules: dict[str, Row] = {}   # English topic (engine_fold) -> `*` row
        for row in rows:
            if row.id == ANY:
                self.en_rules[engine_fold(row.topic)] = row
            else:
                self.by_id.setdefault(engine_fold(row.id), []).append(row)
        self.used: set[int] = set()          # id() of the rows something used
        self.reached: set[int] = set()       # id() of the link rows some line makes
        self.seen: set[int] = set()          # id() of the rows on some line of the game
        self.spoken: set[int] = set()        # ... on a line some actor can say (`unjudged`)
        # The `marker_key` of each marker this game shows that is not dead
        # (`check_views` rule 6): a game above reads them (`Below.markers`).
        self.live_markers: set[str] = set()
        # ... of those, the ones only on lines no modelled actor says: no
        # evidence that another line of this game links the same text, but
        # a game above keeps them, since its line's text may be the one
        # shown here (`marker_verdicts`).
        self.unjudged_markers: set[str] = set()
        # (INFO id, dialogue, Spanish topic), each engine_fold, of each
        # marker a row this game does not apply declares
        # (`declared_elsewhere`): the game that applies the row judges the
        # marker (`marker_verdicts`).
        self.elsewhere: set[tuple[str, str, str]] = set()
        # INFO id (engine_fold) -> its rows of a game with a layer (`with_id`).
        self.scoped: dict[str, list[Row]] = {}
        for row in rows:
            if row.id.startswith(WITH_LAYER):
                self.scoped.setdefault(engine_fold(scoped_line(row.id)), []).append(row)

    def for_line(self, iid: str, topic: str | None, sibling: str = "",
                 text_of: str = "", loaded: Iterable[str] | None = ()) -> list[Row]:
        """The rows that apply to one line: its own, and its sibling's when it
        is a speaker-sex copy (TOOL-0276). A row with a `dialogue` applies
        only to the line of that topic (a reused INFO id). A `topic` of None
        is a caller that does not know the line's topic: every row of the id
        applies. `loaded` are the layers the game loads outside the rows'
        chain (`with_findings`): a row of the line in a game with one of them
        (`with_id`) replaces the plain row of its side, dialogue and topic
        (TOOL-0885); None takes every such row, for a caller that asks what
        any game may declare. `text_of` is the layer whose text the game
        shows there: a row of that copy (`copy_id`) replaces both, as two
        copies of one id may differ (TOOL-0881). A `drop` row of a game
        with a layer hides the row of its slot there and comes back only
        where it hid one (`without_drops`); `loaded=None` leaves it out,
        since it declares nothing (TOOL-0886)."""
        def mine(key: str) -> Iterator[Row]:
            for row in self.by_id.get(key, ()):
                if (topic is None or not row.dialogue
                        or engine_fold(row.dialogue) == engine_fold(topic)):
                    yield row

        def slot(row: Row) -> tuple[str, ...]:
            side, _id, dialogue, name, _ = row.key()
            return side, dialogue, name

        def replace(out: list[Row], rows: list[Row]) -> list[Row]:
            held = {slot(row) for row in rows}
            # A drop row also hides an inherited row of its own key, which
            # `layer_rows` keeps for it.
            dropped = {slot(row) for row in rows if row.kind == DROP}
            gone = ({slot(row) for row in out if slot(row) in held}
                    | {slot(row) for row in rows if row.kind != DROP and slot(row) in dropped})
            # A drop row (`scoped_drop`) stays only where it hid a row.
            return [row for row in out if slot(row) not in held] + [
                row for row in rows
                if (slot(row) in gone if row.kind == DROP else slot(row) not in dropped)]

        lines = [key for key in (engine_fold(iid), engine_fold(sibling)) if key]
        out = [row for key in lines for row in mine(key)]
        if loaded is None:
            out += [row for key in lines for row in self.scoped.get(key, ())
                    if row.kind != DROP and (topic is None or not row.dialogue
                                             or engine_fold(row.dialogue) == engine_fold(topic))]
        elif self.scoped:
            out = replace(out, [row for layer in loaded for line in (iid, sibling) if line
                                for row in mine(engine_fold(with_id(layer, line)))])
        if text_of:
            out = replace(out, list(mine(engine_fold(copy_id(text_of, iid)))))
        return out

    def use(self, row: Row) -> None:
        self.used.add(id(row))

    def without_drops(self, rows: list[Row]) -> list[Row]:
        """A line's rows (`for_line`) less the drop rows of a game with a
        layer, each of which hid a row there and so is in use (TOOL-0886)."""
        for row in rows:
            if row.kind == DROP:
                self.use(row)
        return [row for row in rows if row.kind != DROP]

    def stale(self) -> list[Row]:
        return [row for row in self.rows if id(row) not in self.used]


# --- the tree, through topic_graph's engine model -------------------------------

# A substitution in a response (%PCName, ^Cell, %PCClass, a global such
# as %_day; components/interpreter/defines.cpp): the player chooses a
# name and a class, and a cell or global can hold any text, so the
# window can link any topic there (`View.free`).
FREE_NAME = re.compile(r"[%^]\w")


@dataclass
class View:
    """One spoken Spanish line (one plugin copy) and what links in it."""
    line: topic_graph.Line
    dialogue: str                   # the line's topic, only for a reused id
    sibling: str                    # the Male original's id, for a sex copy
    en_text: str | None             # the aligned English, None if unaligned
    es_links: dict[str, set[str]]   # Spanish topic (engine_fold) -> matched words
    en_ref: set[str] = field(default_factory=set)   # English whole-word links
    en_all: set[str] = field(default_factory=set)   # every English link
    # The Spanish links some speaker might see (`Side.possible`).
    # A row stays in use even if only one speaker can see the link.
    maybe: dict[str, set[str]] = field(default_factory=dict)

    @property
    def where(self) -> str:
        return self.line.id + ("@" + self.dialogue if self.dialogue else "")

    @property
    def free(self) -> bool:
        """Whether the Spanish text holds a substitution (`FREE_NAME`):
        every row on it may be in use."""
        return bool(FREE_NAME.search(self.line.text))

    @property
    def en_free(self) -> bool:
        return self.en_text is not None and bool(FREE_NAME.search(self.en_text))


@dataclass
class Tree:
    english: topic_graph.Side
    spanish: topic_graph.Side
    lines: list[topic_graph.Line]
    views: list[View]
    en_of: dict[str, list[str]]     # Spanish topic (engine_fold) -> English names
    es_of: dict[str, list[str]]     # English topic (engine_fold) -> Spanish ids
    # `spanish` as it will be once a draft's lines have their Spanish
    # (`draft_files`); None when the game is no draft's.
    waiting: topic_graph.Side | None = None
    # Whether a link needs an actor whose records let it pass the line and
    # an answer together, Locals included (`reached`). False where the
    # side holds only some of the game's scripts: a core batch reads the
    # translation's plugins alone (`Spoken.whole`).
    reach: bool = True
    # The game's journal entries, each with its English entry (`journal_views`).
    journals: list[View] = field(default_factory=list)
    below_only: bool = False
    _marked: dict[int, set[str]] = field(default_factory=dict, repr=False, compare=False)

    def paired(self, topic_es: str) -> set[str]:
        """The English topics (engine_fold) one Spanish topic translates."""
        return {engine_fold(n) for n in self.en_of.get(topic_es, [topic_es])}

    def free_reach(self, view: View, topic: str) -> bool:
        """Whether a substitution in the line may make it link `topic`: the
        window links only the topics its actor answers
        (dialoguemanagerimp.cpp#getAvailableTopics), whatever the name
        put in spells. A name holds no marker, so a markup topic
        (`Side.markup`) is never reached this way."""
        return view.free and any(
            topic not in self.marked(side) and side.answers(topic, view.line.who, cells=True)
            and self.reached(side, view, topic)
            for side in (self.spanish, self.waiting) if side is not None)

    def reached(self, side: topic_graph.Side, view: View, topic: str) -> bool:
        """Whether some actor may pass both the line's filters and one of
        the topic's responses on `side` (`topic_graph.Side.reaches`), by
        its records: its script declares the Locals both read
        (filter.cpp#matchesStaticFilters fails a Local the script lacks)
        and no Not filter bars it. The field test of `Side.possible` alone
        passed markers no actor can say. Where the actor stands is left
        out (`stand=False`): an owed English link reads it, but here it
        would fail thousands of rows on answers filtered to another cell,
        a call for the owner (docs/links.md#the-engine-model-and-its-limits).
        True when not `reach`."""
        return not self.reach or side.reaches(topic, view.line.who, cells=True, stand=False)

    def marked(self, side: topic_graph.Side) -> set[str]:
        """`side.markup()`, computed once per side."""
        if id(side) not in self._marked:
            self._marked[id(side)] = side.markup()
        return self._marked[id(side)]

    def possible_exceptions(self, view: View, topics: set[str]) -> set[str]:
        """English topics a speaker might see that have exception rows."""
        text = view.en_text
        if not text or not topics:
            return set()
        line = view.line
        if view.en_free:
            # A substitution can name every topic the speaker answers.
            who = topic_graph.english_who(self.english, line, text)
            return {t for t in topics if self.english.answers(t, *who)}
        # Markers and alternate keywords can link an id absent from the text.
        if "@" not in text and not self.english.keywords:
            folded = engine_fold(text)
            if not any(t in folded for t in topics):
                return set()
        found = self.english.possible(text, *topic_graph.english_who(self.english, line, text))
        whole = {t for _b, _e, t in protect.whole_word_only(text, found) if t in topics}
        if line.dialogue_type == "Topic":
            whole -= self.paired(engine_fold(line.topic))
        return whole

    def links(self, view: View, topic: str, free: bool = True) -> bool:
        """Whether the view's line links `topic`, or will once the lines
        that answer it have their Spanish (`waiting`). Only a declared link
        asks the second: the game links what it links today, so an
        undeclared link waits for the line that makes it. `free` counts a
        topic the speaker answers on a line with a substitution
        (`View.free`, `free_reach`). Each needs an actor who may say the
        line and answer the topic together (`reached`)."""
        return (topic in view.maybe and self.reached(self.spanish, view, topic)) or (
            free and self.free_reach(view, topic)) or (
            self.waiting is not None
            and topic in spanish_links(view.line, self.waiting.possible(
                view.line.text, view.line.who, cells=True))
            and self.reached(self.waiting, view, topic))


# The lowercased word a match sits in: the match, run on to the end of the
# word it ends in ("vas", "guardias", "gremio de luchadores"). One
# definition, shared with topic_collisions' skip list.
word_at = topic_collisions.word_at


def spanish_links(line: topic_graph.Line, matches: Iterable[protect.Match],
                  check: topic_graph.Side | None = None) -> dict[str, set[str]]:
    """Words linking each Spanish topic, excluding the response's own topic.
    Check the speaker only for matches that have yet to pass that test."""
    out: dict[str, set[str]] = {}
    own = engine_fold(line.topic) if line.dialogue_type == "Topic" else None
    for beg, end, phrase in matches:
        if phrase != own and (check is None or check.answers(phrase, line.who, cells=True)):
            out.setdefault(phrase, set()).add(word_at(line.text, beg, end))
    return out


def marker_counts(spanish: topic_graph.Side, text: str) -> collections.Counter[str]:
    """Spanish topic (engine_fold) -> how many markers of `text` name it in
    this game (`Side.marker_topics`), whoever says the line. Markers never
    overlap and a window links a topic for its speaker or not at all, so
    in a line that links a topic, each of its markers links (rule M)."""
    return collections.Counter(phrase for _b, _e, _form, phrase in spanish.marker_topics(text)
                               if phrase is not None)


def english_links(line: topic_graph.Line, en_text: str, english: topic_graph.Side,
                  own: set[str], reach: bool = True) -> tuple[set[str], set[str]]:
    """The English topics (engine_fold) the English of a Spanish line links
    for its speaker: the whole-word links, which the Spanish owes, and every
    link. `own` are the topics the line's own topic translates, which a
    Topic response names but does not link.

    A whole-word link is owed only where some actor may pass both the
    line's filters and one of the topic's responses, Locals and placement
    included (`topic_graph.Side.reaches`). Every link stays the broader
    field test (`Side.answers`), as `Tree.possible_exceptions` does: the rows that
    excuse a link and the notes an intentional link owes read those.
    `reach=False` keeps every whole-word link of the field test."""
    who, cells = topic_graph.english_who(english, line, en_text)
    whole, linked = english.link_sets(en_text, who, cells,
                                      own=own if line.dialogue_type == "Topic" else ())
    if reach:
        whole = {topic for topic in whole if english.reaches(topic, who, cells)}
    return whole, linked


def topic_pairs(en_paths: list[str],
                english: tuple[list[align.Topic], dict[tuple[int, str], dict[str, str]]],
                es_topics: list[align.Topic], dead: set[int], aligned: str,
                registry: "Registry | None"
                ) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """`Tree.en_of` and `Tree.es_of`: each Spanish topic's English names, and
    each English topic's Spanish ids. `english` is `scan_english_files`'s
    topics and texts."""
    en_of = topic_collisions.english_ids(
        en_paths, es_topics, dead=dead, aligned=aligned, report=False,
        registry=registry, en_snapshot=english)
    es_of: dict[str, list[str]] = {}
    for es_id, en_ids in en_of.items():
        for en_id in en_ids:
            es_of.setdefault(engine_fold(en_id), []).append(es_id)
    return en_of, es_of


def reused_ids(lines: Iterable[topic_graph.Line]) -> set[str]:
    """The INFO ids (engine_fold) that sit under more than one topic."""
    topics_of: dict[str, set[str]] = {}
    for line in lines:
        topics_of.setdefault(engine_fold(line.id), set()).add(engine_fold(line.topic))
    return {i for i, t in topics_of.items() if len(t) > 1}


Owners = dict[tuple[str, str], str]


def owners_of(lines: Iterable[topic_graph.Line], copies: set[str]) -> Owners:
    """`topic_collisions.copy_owners` over the Spanish lines: for each line
    aligned as a copy, the id whose rows it shares."""
    return topic_collisions.copy_owners(
        ((line.id, line.topic, line.copy_of) for line in lines), copies)


def twin_owners(strings: Iterable[dict[str, object]]) -> dict[str, str]:
    """Female twin id (engine_fold) -> the line it copies, from a mod
    build's resolved strings (`twin_of`, tools/mods/generate.py#Resolved.row).
    The merged game's twin may no longer read as a copy of its line (the
    mod changes the pair's filters), but it still shares its rows."""
    return {engine_fold(str(row.get("id", ""))): str(row["twin_of"]) for row in strings
            if row.get("type") == "DialogueInfo" and row.get("twin_of")}


def with_twins(owners: Owners, lines: Iterable[topic_graph.Line],
               twins: dict[str, str]) -> Owners:
    """`owners` with each line `twins` names that it does not already hold,
    owned as its male line is (TOOL-0276). Such a line with no `copy_of`
    gets its male line's id there too, so `topic_graph.english_who` finds
    the male's English cell when the text alone cannot (TOOL-0826)."""
    for line in lines:
        key = (engine_fold(line.id), engine_fold(line.topic))
        male = twins.get(key[0])
        if not male:
            continue
        if key not in owners:
            owners[key] = owners.get((engine_fold(male), key[1]), male)
        if not line.copy_of:
            line.copy_of = male
    return owners


def line_owners(lines: list[topic_graph.Line], copies: set[str],
                twins: Mapping[str, str] | None = None) -> Owners:
    """The owners of a game's lines, in the order the scan gives them: each
    copy aligned.tsv pairs (`owners_of`), then each female twin a mod layer
    splits (`with_twins`). Every reader of a line's rows takes its owners
    from here (`owner_of`), so a gate and `check` cannot disagree."""
    return with_twins(owners_of(lines, copies), lines, dict(twins or {}))


def owner_of(owners: Owners, iid: str, topic: str | None) -> str:
    """The id whose rows the line `iid` of `topic` shares as a sex copy
    (`line_owners`); empty for a line that is none. A topic of None takes
    the first owner the id has under any topic (`Manifest.for_line`)."""
    if topic is not None:
        return owners.get((engine_fold(iid), engine_fold(topic)), "")
    key = engine_fold(iid)
    return next((owner for (copy, _topic), owner in owners.items() if copy == key), "")


def sibling_of(line: topic_graph.Line, owners: Owners) -> str:
    """The id whose rows a sex copy shares, when aligned.tsv pairs the line
    as a copy, followed down a chain of copies; empty otherwise (TOOL-0276;
    `topic_collisions.copy_owners`)."""
    return owner_of(owners, line.id, line.topic)


def spanish_view(line: topic_graph.Line, spanish: topic_graph.Side,
                 reused: set[str], owners: Owners,
                 en_text: str | None = None, *, below_only: bool = False) -> View:
    """The Spanish half of a View: the line's key and what links in it."""
    matches, overlap = spanish.possible_with_overlap(line.text, line.who, cells=True)
    maybe = spanish_links(line, matches)
    exact = {} if below_only else maybe
    if overlap and not below_only:
        exact = spanish_links(line, spanish.matches(line.text), check=spanish)
    return View(line, line.topic if engine_fold(line.id) in reused else "",
                sibling_of(line, owners), en_text, exact, maybe=maybe)


def load_tree(aligned: str, src_dirs: list[str], en_paths: list[str],
              registry: "Registry | None") -> Tree:
    """`load_files_tree` over the dumps at `en_paths` and the NPC and
    Dialogue files of `src_dirs`, each read once as it is scanned. The
    game is the masters with the plugins over them: an NPC or script the
    plugins leave runs as the master has it (`under`), and the masters'
    cells place the actors (`placements`). The game's `.mrk` rows
    (tools/links/markup.py#keywords_for_dirs) keep each topic they name
    to its marker."""
    masters = master_files(en_paths)
    loaded = dict(zip(en_paths, masters, strict=True))
    return load_files_tree(aligned, src_dirs, en_paths, (f.records for f in masters),
                           align.json_files(topic_graph.actor_files(src_dirs)
                                            + topic_graph.spanish_dialogue_files(src_dirs)),
                           registry, keywords=markup.keywords_for_dirs(src_dirs, loaded), under=True,
                           placed=placements(masters), respell=True)


def master_files(en_paths: list[str]) -> list["merge.File"]:
    """The English master dumps at `en_paths` as content files, each named
    as its master (`Morrowind.esm`)."""
    from tools.checks.check_esm_reverts import header_masters  # noqa: E402
    from tools.mods import merge  # noqa: E402
    from tools.tree.english import load as load_english  # noqa: E402
    out: list[merge.File] = []
    for path in en_paths:
        data = load_english(path)
        records = data if isinstance(data, list) else [data]
        out.append(merge.File(os.path.splitext(os.path.basename(path))[0] + ".esm",
                              header_masters(records),
                              [r for r in records if r.get("type") not in ("Header", "TES3")]))
    return out


def world_files(layer: str, items: list[Any] | None = None,
                held: dict[str, "merge.File"] | None = None,
                locations: Mapping[str, tuple[Path, str]] | None = None) -> list["merge.File"]:
    """A mod layer's English game as content files of what places its
    actors: each ancestor's masters' dumps, and each pinned English mod's
    cells, regions and game settings (`sDefaultCellname`), references read (tools/mods/source.py#dumped). The
    translation renames no cell, so the English cells are the game's.
    `items` replace the ancestry: the layers of a `loaded_with` game.
    `locations` supplies the source paths and digests already checked
    for this game. Otherwise verify the sources here.
    `held` keeps each file read, by master path or layer, so the worlds
    of one check's two games read each file once (`mod_game`)."""
    from tools.checks.check_esm_reverts import header_masters  # noqa: E402
    from tools.mods import merge, source as mod_source  # noqa: E402
    layout = layout_tree()
    held = {} if held is None else held
    out: list[merge.File] = []
    loaded: set[str] = set()
    for item in layout.ancestry(layer) if items is None else items:
        for master in item.masters:
            if master in loaded:
                continue
            loaded.add(master)
            path = str(layout.english(master))
            if "master:" + path not in held:
                held["master:" + path] = master_files([path])[0]
            out.append(held["master:" + path])
        if item.mod is not None:
            if "layer:" + item.id not in held:
                if locations is None or item.id not in locations:
                    pin, source = mod_source.located(layout, item.id)
                    digest = pin.sha256
                else:
                    source, digest = locations[item.id]
                kinds = ("Header", "Cell", "Region", "GameSetting")
                records: list[Record] = []
                for rec in mod_source.dumped(layout, item.id, source, digest, kinds):
                    # The cell and any move determine placement. Release the
                    # coordinates before loading the next batch.
                    for ref in rec.get("references") or []:
                        ref.pop("translation", None)
                        ref.pop("rotation", None)
                    records.append(rec)
                held["layer:" + item.id] = merge.File(
                    source.name, header_masters(records),
                    [r for r in records if r.get("type") != "Header"])
            out.append(held["layer:" + item.id])
    return out


# A game's placed references (topic_collisions.py#Placed).
Placed = topic_collisions.Placed


def actor_ids(games: tuple["merge.State", "merge.State"]) -> set[str]:
    """Ids an actor owns in either language."""
    return {rid.strip() for game in games for kind, rid in game.flat
            if kind in ("Npc", "Creature")}


def actor_placements(*worlds: tuple[list["merge.File"], tuple["merge.State", "merge.State"]]
                     ) -> list[Placed | None]:
    """Merge only references that can affect actor placement in these worlds.

    Keep every version of an actor's reference, including a later object or
    deletion. Ignoring the owner can only keep extra references when
    unrelated owners share an index. A move can create an exterior
    even when it moves no actor. Keep all moves and all cell headers.
    """
    from tools.mods import merge  # noqa: E402
    files = {id(f): f for order, _ in worlds for f in order}
    actors = {rid for _, games in worlds for rid in actor_ids(games)}
    indices = {int(ref.get("refr_index") or 0)
               for f in files.values() for rec in f.records if rec.get("type") == "Cell"
               for ref in rec.get("references") or []
               if engine_fold(str(ref.get("id") or "").strip()) in actors}

    def trimmed(rec: Record) -> Record:
        if rec.get("type") != "Cell" or not rec.get("references"):
            return rec
        return dict(rec, references=[ref for ref in rec["references"]
                                     if int(ref.get("refr_index") or 0) in indices
                                     or ref.get("moved_cell") is not None])

    small = {key: merge.File(f.name, f.masters, [trimmed(r) for r in f.records])
             for key, f in files.items()}
    return [placements([small[id(f)] for f in order], games) for order, games in worlds]


def placements(files: list["merge.File"],
               games: tuple["merge.State", "merge.State"] | None = None) -> Placed | None:
    """The live references of the game the content files load (`Placed`),
    as the engine merges cells (tools/mods/merge.py#load_cells) and names
    them: an unnamed exterior by its region's name
    (apps/openmw/mwworld/worldimp.cpp#World::getCellName). An interior that
    behaves like an exterior is none (`Actors.indoor`).
    With both language states, keep only actors from either side.
    None for a game with no cell (a test fixture), whose actors go
    unplaced (`Actors.place`)."""
    from tools.mods import merge  # noqa: E402
    if not any(rec.get("type") == "Cell" for f in files for rec in f.records):
        return None
    regions: dict[str, str] = {}
    default = ""
    for f in files:
        for rec in f.records:
            rid = str(rec.get("id") or "")
            if rec.get("type") == "Region":
                if align.deleted(rec):
                    regions.pop(engine_fold(rid), None)
                else:
                    regions[engine_fold(rid)] = str(rec.get("name") or "") or rid
            elif rec.get("type") == "GameSetting" and rid.lower() == "sdefaultcellname":
                default = str((rec.get("value") or {}).get("data") or "")
    cells = merge.load_cells(files)
    # Resolve actor ids after moves and deletions settle. Keep every exterior
    # name, since the player can stand next to the speaker.
    actors = actor_ids(games) if games is not None else None
    out: list[tuple[str, str, bool, tuple[int, int] | None]] = []
    exteriors: dict[tuple[int, int], str] = {}
    for cell in cells.cells.values():
        # An unnamed exterior shows its region's name, else its id, else
        # `sDefaultCellname` (worldimp.cpp#World::getCellName).
        data = cell.record.get("data") or {}
        flags = str(data.get("flags") or "").upper()
        name = str(cell.record.get("name") or "")
        if not name and "IS_INTERIOR" not in flags:
            name = regions.get(engine_fold(str(cell.record.get("region") or "")), "") or default
        inside = "IS_INTERIOR" in flags and "LIKE_EXTERIOR" not in flags
        grid: tuple[int, int] | None = None
        at = data.get("grid")
        if "IS_INTERIOR" not in flags and isinstance(at, list) and len(at) == 2:
            grid = (int(at[0]), int(at[1]))
            exteriors[grid] = name
        for ref in cell.live().values():
            rid = str(ref.record.get("id") or "")
            if actors is None or engine_fold(rid.strip()) in actors:
                out.append((name, rid, inside, grid))
    return Placed(out, exteriors)


class GameEnglish:
    """The English of each spoken line of a merged English game, by INFO id:
    the English side of a mod layer's check (`mod_check`), whose lines,
    the parent's included, read as the English game with the mod has them,
    not as the parent's aligned table does. `pairs` are the translation's
    INFO pairs, (Spanish topic, Spanish id) -> (English topic, English id),
    for the lines align matched to an English line of another id
    (tools/mods/renames.py#Maps.info_back)."""

    def __init__(self, files: Iterable[list[Record]],
                 pairs: dict[tuple[str, str], tuple[str, str]] | None = None) -> None:
        self.by_key: dict[tuple[str, str], str] = {}   # (id, English topic)
        self.by_id: dict[str, str] = {}                # an id with one text
        self.pairs = pairs or {}
        clash: set[str] = set()
        for records in files:
            topic = ""
            for rec in records:
                kind = rec.get("type")
                if kind == "Dialogue":
                    topic = engine_fold(str(rec.get("id") or ""))
                elif kind == "DialogueInfo" and rec.get("text"):
                    iid, text = engine_fold(str(rec.get("id") or "")), str(rec["text"])
                    self.by_key.setdefault((iid, topic), text)
                    if self.by_id.setdefault(iid, text) != text:
                        clash.add(iid)
        for iid in clash:
            self.by_id.pop(iid, None)

    def text(self, iid: str, topic: str, topics: set[str], sibling: str) -> str | None:
        """The English of the line `iid` of the Spanish `topic`: its paired
        English line's, else the same id's under one of the English `topics`
        (engine_fold), else the id's alone; a speaker-sex copy, which no
        English line has, says its `sibling`'s."""
        for key in (engine_fold(iid), engine_fold(sibling)):
            if not key:
                continue
            pair = self.pairs.get((engine_fold(topic), key))
            if pair is not None:
                found = self.by_key.get((engine_fold(pair[1]), engine_fold(pair[0])))
                if found is not None:
                    return found
            for en_topic in sorted(topics):
                found = self.by_key.get((key, en_topic))
                if found is not None:
                    return found
            if key in self.by_id:
                return self.by_id[key]
        return None


def _scan_topics(aligned: str, src_dirs: list[str], en_paths: list[str],
                 en_files: Iterable[list[Record]], es_files: Iterable[list[Record]],
                 registry: "Registry | None", keywords: dict[str, str] | None,
                 forms: dict[str, str] | None, under: bool, placed: Placed | None,
                 respell: bool, *, spoken: bool = True,
                 learn_lines: list[topic_graph.Line] | None = None) -> Tree:
    """Pair topics and place actors before any per-line or journal comparison."""
    structural = registry is None
    english, en_topics, in_topic = topic_graph.scan_english_files(
        en_files, structural, lines=learn_lines)
    spanish, lines, es_topics, dead = topic_graph.scan_spanish_files(
        es_files, phrase_forms.forms_for_dirs(src_dirs) if forms is None else forms,
        structural, keywords, english.actors.copy() if under else None, respell,
        spoken=spoken)
    if placed is not None:
        spanish.actors.place(placed)
        english.actors.place(placed)
    en_of, es_of = topic_pairs(en_paths, (en_topics, in_topic), es_topics, dead, aligned,
                               registry)
    return Tree(english, spanish, lines, [], en_of, es_of)


def load_files_tree(aligned: str, src_dirs: list[str], en_paths: list[str],
                    en_files: Iterable[list[Record]], es_files: Iterable[list[Record]],
                    registry: "Registry | None", game: GameEnglish | None = None,
                    twins: dict[str, str] | None = None,
                    answers: Iterable[list[Record]] | None = None,
                    keywords: dict[str, str] | None = None,
                    forms: dict[str, str] | None = None, under: bool = False,
                    placed: Placed | None = None,
                    respell: bool = False, views: bool = True,
                    below_only: bool = False) -> Tree:
    """The link model from loaded records: the English masters' (one list per
    dump at `en_paths`) and the Spanish Dialogue files' (one list per
    `topic_graph.spanish_dialogue_files` path of `src_dirs`, whose layer's
    phrase forms it reads). Each line's English is the aligned table's, or
    `game`'s when given (a mod layer's game); `aligned` still names the
    speaker-sex copies, and `twins` the female twins a mod layer splits
    (`twin_owners`). `answers`, when given, says who will answer each
    topic (`Tree.waiting`). `keywords` are the game's `.mrk` rows
    (tools/links/markup.py#keywords): a topic they name links only by its
    marker (DEC-0720). `forms` replace the phrase forms of `src_dirs`'
    layer (a mod layer's own rows join its parent's). `under` loads the
    English masters' actors under `es_files` (a translation's plugins,
    which hold only what they change); `placed` are the game's placed
    references (`placements`), which `Actors.can_say` reads on the Spanish
    side and `Actors.may_answer` on the English (`english_links`).
    `respell` says `keywords` may hold a translation layer's rows
    (tools/links/topic_graph.py#scan_spanish_files). Without `views`, the
    tree holds the journal entries alone (`Tree.journals`), for rule J.
    A parent reads only row and marker use (`Below`). For that, the
    possible links suffice. Only findings need the exact links."""
    en_journals: list[list[Record]] = []
    es_journals: list[list[Record]] = []
    tree = _scan_topics(aligned, src_dirs, en_paths, kept_journals(en_files, en_journals),
                        kept_journals(es_files, es_journals), registry, keywords, forms,
                        under, placed, respell, spoken=views)
    tree.below_only = below_only
    english, spanish, lines = tree.english, tree.spanish, tree.lines
    if answers is not None:
        tree.waiting = spanish.answered_by(topic_graph.responses_of(answers))
    tree.journals = journal_views(en_journals, es_journals)
    if not views:
        return tree
    if game is None:
        by_key, by_id, copies = topic_graph.read_english_text(aligned)
    else:
        copies = topic_graph.aligned_copies(aligned)
    owners = line_owners(lines, copies, twins)
    reused = reused_ids(lines)

    for line in lines:
        if not line.text:
            continue
        if game is not None:
            en_text = game.text(line.id, line.topic, tree.paired(engine_fold(line.topic)),
                                sibling_of(line, owners)) or None
        else:
            raw = by_key.get((engine_fold(line.id), engine_fold(line.topic)))
            if raw is None:
                raw = by_id.get(engine_fold(line.id))
            en_text = topic_graph.unescape(raw) if raw else None
        view = spanish_view(line, spanish, reused, owners, en_text, below_only=below_only)
        if en_text and not below_only:
            own = tree.paired(engine_fold(line.topic))
            view.en_ref, view.en_all = english_links(line, en_text, english, own)
        tree.views.append(view)
    return tree


def kept_journals(files: Iterable[list[Record]], into: list[list[Record]]
                  ) -> Iterator[list[Record]]:
    """`files` as they come, with each file's Dialogue records and journal
    entries kept in `into` for `journal_views`, so the files are read once."""
    for records in files:
        into.append([rec for rec in records if rec.get("type") == "Dialogue"
                     or rec.get("type") == "DialogueInfo"
                     and ((rec.get("data") or {}).get("dialogue_type") == "Journal"
                          or align.deleted(rec))])
        yield records


def journal_views(en_files: Iterable[list[Record]], es_files: Iterable[list[Record]]
                  ) -> list[View]:
    """A View of each live Spanish journal entry (topic_graph.py#journal_records)
    with its line's `topic` the journal, and the English entry of its
    journal and id, else of its id alone where one English entry has it;
    None where none does."""
    by_key: dict[tuple[str, str], str] = {}
    by_id: dict[str, str | None] = {}
    for rec, journal in topic_graph.journal_records(en_files):
        iid, text = engine_fold(str(rec.get("id") or "")), str(rec["text"])
        by_key[(engine_fold(journal), iid)] = text
        by_id[iid] = text if by_id.get(iid, text) == text else None
    out: list[View] = []
    for rec, journal in topic_graph.journal_records(es_files):
        iid = engine_fold(str(rec.get("id") or ""))
        en = by_key.get((engine_fold(journal), iid)) or by_id.get(iid)
        out.append(View(topic_graph.Line(rec, journal), "", "", en, {}))
    return out


# --- check ------------------------------------------------------------------

PROBLEMS = ("unreachable", "undeclared", "miscounted", "not-carried", "unnoted", "stale")
# A line whose markers of a declared topic are not as many as its row
# says (rule M). Its own class: `prune` and `layer_findings` read an
# `unreachable` problem as a fault of its row, and the row is right.
MISCOUNTED = "miscounted"
# A marker that links in no game showing its text (rule 6, TOOL-0830). It
# has its own summary line and baseline (`baseline_report`), so the
# `linkmap:` summary does not count it.
DEAD = "dead-marker"
REPORT_COLUMNS = ("problem", "id", "dialogue", "topic", "word", "detail",
                  "speaker", "en", "es")


@dataclass
class Problem:
    problem: str
    view: View | None
    topic: str
    word: str
    detail: str
    row: Row | None = None
    marker: str = ""                # a dead marker's `marker_key`
    found: int = 0                  # a miscounted line's markers of the topic
    # A spoken line's finding only the game with what the layer loads
    # after has (`with_findings`): the baseline holds it (`WITH`).
    spoken_with: bool = False

    def message(self) -> str:
        if self.problem == "stale" and self.row is not None:
            return (f"linkmap: stale links.tsv:{self.row.line} {self.row.shown()}"
                    + (f" [{self.detail}]" if self.detail else "")
                    + (f" -- {self.row.note}" if self.row.note else ""))
        where = self.view.where if self.view else ""
        word = f' "{self.word}"' if self.word else ""
        return f"linkmap: {self.problem} {where} {self.topic}{word} -- {self.detail}"

    def fields(self) -> list[str]:
        if self.view is None:
            row = self.row
            assert row is not None
            return [self.problem, row.id, row.dialogue, row.topic, row.count,
                    f"links.tsv:{row.line} {row.kind}"
                    + (f" -- {row.note}" if row.note else ""), "", "", ""]
        line = self.view.line
        return [self.problem, line.id, self.view.dialogue, self.topic, self.word,
                self.detail, line.shown, align.esc(self.view.en_text or ""),
                align.esc(line.text)]


NO_RESPONSE = "the speaker has no response on this topic"
# The fields pass, but no one actor passes the line and a response together
# (`Tree.reached`).
NO_REACH = ("no actor who says the line can give a response on this topic: "
            "a Local its script lacks, or a Not filter")
# The reasons that blame the speaker, not the text: a sex copy or twin
# whose speaker cannot answer is no fault while another copy makes the
# link (`check_views`, `text_fault`).
SPEAKER_FAULTS = (NO_RESPONSE, NO_REACH)
# A Topic response's marker of its own topic (`check_views` rule 2).
SELF_ECHO = ("a Topic response never marks its own topic (plan D4: the player just "
             "clicked it): strip the marker, keeping the word")


def why_unreachable(tree: Tree, view: View, topic: str) -> str:
    """Which of the engine's three conditions a declared link fails."""
    spanish = tree.spanish
    line = view.line
    if topic not in spanish.names:
        return "not a live Spanish topic id"
    if line.dialogue_type == "Topic" and topic == engine_fold(line.topic):
        return "the line is a response of this topic (self-echo)"
    explicit = [form for _b, _e, form in markers.explicit(line.text)]
    raw = [m for offset, plain in markers.segments(line.text)
           for m in ((b + offset, e + offset, t)
                     for b, e, t in protect.trie_matches(plain, spanish.trie()))]
    if any(protect.explicit_topic(markers.standard_form(form, spanish.forms),
                                  spanish.trie()) == topic for form in explicit):
        return (NO_RESPONSE if not spanish.answers(topic, line.who, cells=True)
                else NO_REACH)
    mine = [m for m in raw if m[2] == topic]
    if not mine and topic in spanish.markup():
        return (f"a topic its game's .mrk names links only by its marker (DEC-0720): "
                f"write @{spanish.names[topic]}# or a form phrase-forms.tsv maps to it")
    if not mine:
        return "the keyword walk does not find it in the text" + (
            "; an explicit link names it only through phrase-forms.tsv"
            if explicit else "")
    if not spanish.answers(topic, line.who, cells=True):
        return NO_RESPONSE
    if not tree.reached(spanish, view, topic):
        return NO_REACH
    # The speaker answers it, so `Side.possible` found a longer topic every
    # NPC answers that hides it in every window.
    beg, end, _ = mine[0]
    over = [m[2] for m in raw if m[2] != topic and m[0] < end and m[1] > beg
            and spanish.always(m[2])]
    name = spanish.names.get(over[0], over[0]) if over else "?"
    return f'overshadowed by the longer topic "{name}", which every NPC answers'


def marker_key(text: str, beg: int) -> str:
    """A marker as every game that shows it names it: a hash of its line's
    text, then where it starts. A line keeps its text when a mod moves it
    to another INFO or carries it as a twin, so the key follows the text,
    not the id."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16] + f":{beg}"


def marker_verdicts(tree: Tree, view: View, intent: Mapping[str, Row], judged: bool,
                    elsewhere: set[tuple[str, str, str]] | frozenset[tuple[str, str, str]]
                    = frozenset()
                    ) -> Iterator[tuple[int, str, str | None, bool]]:
    """Each marker of the view's line: (start, form, the topic it names,
    whether it is live). A marker is live when some speaker of the line may
    see it link (`Tree.links`, a draft's waiting answers included), and
    also, since then no game here can call it dead:
    - when it names no topic: a child layer's conditional target, which
      the marker-resolution gate already judges (DEC-0814,
      tools/links/phrase_forms.py#conditional_targets);
    - when it names the line's own topic (self-echo), which `check_views`
      rule 2 reports in every game;
    - when a `link` row declares it: rule 1 judges that row;
    - when a row this game does not apply declares it for the line
      (`elsewhere`, `declared_elsewhere`), naming the line's dialogue or
      none, as `Manifest.for_line` scopes it: the game that applies the
      row judges it (TOOL-0885);
    - when the line is not `judged`: no modelled actor says it (DEC-0743)."""
    own = engine_fold(view.line.topic) if view.line.dialogue_type == "Topic" else None
    lines = {engine_fold(view.line.id), engine_fold(view.sibling)}
    dialogues = ("", engine_fold(view.line.topic))
    for beg, _end, form, phrase in tree.spanish.marker_topics(view.line.text):
        live = (not judged or phrase is None or phrase == own or phrase in intent
                or any((line, dialogue, phrase) in elsewhere
                       for line in lines for dialogue in dialogues)
                or tree.links(view, phrase, free=False))
        yield beg, form, phrase, live


def check_views(tree: Tree, manifest: Manifest,
                text_of: Mapping[str, str] | None = None,
                loaded: Iterable[str] = ()) -> list[Problem]:
    """Every rule over a game's lines; `text_of` and `loaded` as
    `check_journals` reads them.
    It marks the rows and markers each game needs. A parent only uses
    those marks. Only a full tree can report the line's own faults."""
    below_only = tree.below_only
    problems: list[Problem] = []
    names_es = tree.spanish.names
    names_en = tree.english.names
    # A link row a line's speaker cannot answer, with the first such line:
    # one row covers a line and its sex copies, and a copy whose speaker
    # cannot answer the topic is no fault while another copy makes the
    # link. A copy whose text loses the topic is reported at once: a twin
    # is held to every link of its male line.
    unreached: dict[int, Problem] = {}
    actors = tree.spanish.actors
    for view in tree.views:
        line = view.line
        rows = manifest.without_drops(manifest.for_line(
            line.id, line.topic, view.sibling,
            text_of=(text_of or {}).get(engine_fold(line.id), ""), loaded=loaded))
        # A line a later file replaced or deleted is never said
        # (`topic_graph.Line.live`).
        # An NPC never says a line an earlier INFO answering every NPC
        # shadows (`topic_graph.Line.shadowed`); a creature skips that INFO.
        spoken = line.live and actors.can_say(line.who) and not line.shadowed_named and not (
            line.shadowed and line.who["speaker_id"] not in actors.creatures)
        for row in rows:
            manifest.seen.add(id(row))
            if spoken:
                manifest.spoken.add(id(row))
        intent: dict[str, Row] = {}
        english_rows: dict[str, Row] = {}
        for row in rows:
            if row.kind == LINK:
                intent.setdefault(engine_fold(row.topic), row)
            else:
                english_rows.setdefault(engine_fold(row.topic), row)

        # 1. every intentional link is reachable, on a line the game says: a
        # line a later file replaced shares its rows with the line that
        # replaced it, and is never shown.
        for topic, row in intent.items():
            manifest.use(row)
            if not line.live:
                continue
            if not tree.links(view, topic):
                if below_only:
                    continue
                why = why_unreachable(tree, view, topic)
                problem = Problem("unreachable", view, row.topic, "", why, row)
                if why in SPEAKER_FAULTS:
                    unreached.setdefault(id(row), problem)
                else:
                    problems.append(problem)
                continue
            manifest.reached.add(id(row))
            # A link only a substitution may make owes no note: the text
            # does not make it.
            if (not below_only and view.en_text is not None and not row.note
                  and tree.links(view, topic, free=False)
                  and not (tree.paired(topic) & view.en_all)):
                problems.append(Problem(
                    "unnoted", view, row.topic, "",
                    "an intentional link the English line does not make needs a note"))

        # M. each declared topic has as many markers as its row says, on
        # every line the game shows that some speaker of it sees link the
        # topic, as post-flip-links counted the displayed links: a line of
        # no marker of it, or one no speaker sees link it, is rule 1's.
        if not below_only and line.live and intent:
            counts = marker_counts(tree.spanish, line.text)
            own = engine_fold(line.topic) if line.dialogue_type == "Topic" else ""
            for topic, row in intent.items():
                found = counts[topic]
                if (found and found != row.n and topic != own
                        and tree.links(view, topic, free=False)):
                    problems.append(Problem(
                        MISCOUNTED, view, row.topic, "",
                        f"{found} markers of it; the row {row.shown()} declares {row.n}: "
                        "mark it that often, or give the row the line's count",
                        row, found=found))

        # 2. no undeclared link: a marker is written on purpose (DEC-0720)
        for topic, words in sorted(view.es_links.items()):
            if topic in intent:
                continue
            # A marker no actor who says the line can answer links nowhere:
            # rule 6 calls it dead, and no row could declare it (TOOL-0886).
            if not tree.reached(tree.spanish, view, topic):
                continue
            for word in sorted(words):
                problems.append(Problem(
                    "undeclared", view, names_es.get(topic, topic), word,
                    "a marker is an intentional link: declare it as a link row"))
        # ... and none of a Topic response's own topic (plan D4), which
        # `spanish_links` leaves out: the window links it as it links any
        # topic its actor offers (dialogue.cpp#Response::write), though the
        # player just clicked it. No row can declare it (rule 1 calls such a
        # row unreachable), so it is a finding whatever the rows say.
        if not below_only and line.live and line.dialogue_type == "Topic":
            own_topic = engine_fold(line.topic)
            for _beg, _end, form, phrase in tree.spanish.marker_topics(line.text):
                if phrase == own_topic:
                    problems.append(Problem(
                        "undeclared", view, names_es.get(phrase, phrase), form, SELF_ECHO))

        # 6. no dead marker: each marker the game shows links for some
        # speaker (`marker_verdicts`); a game below may still link it
        # (`layer_findings`).
        if line.live:
            for beg, form, phrase, live in marker_verdicts(tree, view, intent, spoken,
                                                         manifest.elsewhere):
                key = marker_key(line.text, beg)
                if live:
                    (manifest.live_markers if spoken
                     else manifest.unjudged_markers).add(key)
                    continue
                problems.append(Problem(
                    DEAD, view, names_es.get(phrase or "", phrase or ""), form,
                    f"the marker at {beg} links in no game: no speaker of the line "
                    "answers its topic", marker=key))

        # 5. intent against the English
        if view.en_text is None:
            continue
        maybe = tree.possible_exceptions(view, english_rows.keys() | manifest.en_rules.keys())
        for en_topic in maybe - view.en_ref:
            if not any(en_topic in tree.paired(t) for t in intent):
                manifest.use(english_rows.get(en_topic) or manifest.en_rules[en_topic])
        for en_topic in sorted(view.en_ref):
            partners = [t for t in intent if en_topic in tree.paired(t)]
            if partners:
                continue
            row = english_rows.get(en_topic) or manifest.en_rules.get(en_topic)
            if row is not None:
                manifest.use(row)
                if not row.note:
                    problems.append(Problem(
                        "unnoted", view, row.topic, "",
                        f"an {row.kind} row needs a note"))
                continue
            spanish_ids = tree.es_of.get(en_topic, [])
            shown_es = "; ".join(names_es.get(t, t) for t in spanish_ids) or "(none)"
            linked = [t for t in spanish_ids if t in view.es_links]
            state = ("the Spanish links it with no link row"
                     if linked else "the Spanish does not link it")
            problems.append(Problem(
                "not-carried", view, names_en.get(en_topic, en_topic), "",
                f"English link; Spanish {shown_es}: {state}"))

    problems += check_journals(tree, manifest, text_of, loaded)
    problems += [p for key, p in unreached.items() if key not in manifest.reached]
    # A marker is judged by its text: where another line of the game says
    # the same text and links it, neither is dead. A line no modelled actor
    # says proves no link, so it saves no other line here (it still does
    # for a game above, `Below.add`).
    problems = [p for p in problems if p.problem != DEAD or p.marker not in manifest.live_markers]
    # en rows whose English topic the line still links but the Spanish now
    # carries are unused, hence stale, like any row that excuses nothing.
    for row in manifest.stale():
        problems.append(Problem("stale", None, row.topic, "", "", row))
    return problems


def check_journals(tree: Tree, manifest: Manifest,
                   text_of: Mapping[str, str] | None = None,
                   loaded: Iterable[str] = ()) -> list[Problem]:
    """Rule J: each journal entry marks what its English entry links (plan
    D6), judged by count on the entry alone. The journal links any topic
    the player knows (apps/openmw/mwgui/journalviewmodel.cpp), so no
    speaker filters either side. For each Spanish topic, the entry holds
    at most as many markers as the English links its English topics,
    prefix links included (D2 marks such a word whole); more is
    `undeclared` unless a `link` row, with a note, gives the entry's count.
    A `link` row of a topic the entry marks is in use, its count held,
    even where the English links it as often: a child layer's row declares
    a parent's marker of the child's topic (DEC-0814), which the parent's
    `phrase-forms` gate reads (phrase_forms.py#conditional_targets). For each English topic it links as a whole word, the
    entry holds at least that many markers of its Spanish ids; fewer is
    `not-carried` unless an `en-accident` or `en-drop` row of the entry,
    with a note, excuses it. `*` rows never apply: each journal exception
    is the entry's own. A row the entry does not need is stale. `text_of`
    names the layer whose copy of an entry (INFO id, engine_fold) the game
    shows, and `loaded` the layers it loads outside the rows' chain, for
    `Manifest.for_line`."""
    problems: list[Problem] = []
    english, names_es, names_en = tree.english, tree.spanish.names, tree.english.names
    for view in tree.journals:
        line = view.line
        rows = manifest.without_drops(manifest.for_line(
            line.id, line.topic, text_of=(text_of or {}).get(engine_fold(line.id), ""),
            loaded=loaded))
        for row in rows:
            manifest.seen.add(id(row))
            manifest.spoken.add(id(row))
        if view.en_text is None:
            continue
        found = [m for m in english.matches(view.en_text) if english.responses.get(m[2])]
        whole = collections.Counter(p for _b, _e, p in
                                    protect.whole_word_only(view.en_text, found))
        every = collections.Counter(p for _b, _e, p in found)
        marks = marker_counts(tree.spanish, line.text)
        links: dict[str, Row] = {}
        excuses: dict[str, Row] = {}
        for row in rows:
            (links if row.kind == LINK else excuses).setdefault(engine_fold(row.topic), row)
        where = f"journal {line.topic}: "
        for topic, n in sorted(marks.items()):
            cap = sum(every[e] for e in tree.paired(topic))
            row = links.get(topic)
            if n <= cap and row is None:
                continue
            if row is None:
                problems.append(Problem(
                    "undeclared", view, names_es.get(topic, topic), "",
                    where + f"{n} markers of it, {cap} English links: mark what the "
                    "English entry links (plan D6), or declare a noted link row with the "
                    "entry's count"))
                continue
            manifest.use(row)
            manifest.reached.add(id(row))
            if row.n != n:
                problems.append(Problem(
                    MISCOUNTED, view, row.topic, "",
                    where + f"{n} markers of it; the row {row.shown()} declares {row.n}",
                    row, found=n))
            if not row.note and n > cap:
                problems.append(Problem(
                    "unnoted", view, row.topic, "",
                    where + "a link the English entry does not make needs a note"))
        for en_topic, n in sorted(whole.items()):
            spanish_ids = tree.es_of.get(en_topic, [])
            carried = sum(marks[t] for t in spanish_ids)
            if carried >= n:
                continue
            row = excuses.get(en_topic)
            if row is not None:
                manifest.use(row)
                if not row.note:
                    problems.append(Problem("unnoted", view, row.topic, "",
                                            where + f"an {row.kind} row needs a note"))
                continue
            shown_es = "; ".join(names_es.get(t, t) for t in spanish_ids) or "(none)"
            problems.append(Problem(
                "not-carried", view, names_en.get(en_topic, en_topic), "",
                where + f"{n} whole-word English links of it, {carried} markers of "
                f"Spanish {shown_es}: mark them, or excuse it with a noted en-drop or "
                "en-accident row"))
    return problems


def declared_elsewhere(layer: str | None) -> set[tuple[str, str, str]]:
    """(INFO id, dialogue, Spanish topic), each engine_fold, of each `link` row that
    the layer's game reads but does not apply, or never reads: every row of
    a layer outside its ancestry, and the ancestry's rows of a copy
    (`copy_id`) or of a game with a layer (`with_id`). Such a row's own
    game judges the marker it declares, which may show plain here
    (`marker_verdicts`, TOOL-0885). Read raw, since only these columns
    count."""
    layout = layout_tree()
    game = {item.id for item in layout.ancestry(layer)}
    out: set[tuple[str, str, str]] = set()
    for item in layout.ordered():
        if not layout.has(item.id, "links"):
            continue
        mine = item.id in game
        with open(layout.place(item.id, "links"), encoding="utf-8") as stream:
            for line in stream:
                if not line.startswith(LINK + "\t"):
                    continue
                _kind, rid, dialogue, topic, *_rest = line.split("\t")
                if mine and COPY not in rid:
                    continue
                out.add((engine_fold(scoped_line(rid.strip())), engine_fold(dialogue.strip()),
                         engine_fold(topic.strip())))
    return out


def run_check(aligned: str, src_dirs: list[str], en_paths: list[str],
              map_path: str, out: str, registry: "Registry | None",
              layer: str | None = None) -> tuple[list[Problem], Tree, Manifest]:
    """`check_views` of a translation layer, written to the report `out`.
    With `layer`, a row a game below the layer needs is no finding
    (`layer_findings`)."""
    manifest = Manifest(read_map(map_path))
    if layer is not None:
        manifest.elsewhere = declared_elsewhere(layer)
    tree = load_tree(aligned, src_dirs, en_paths, registry)
    found = check_views(tree, manifest)
    if layer is not None:
        found = layer_findings(layer, found, manifest)
    return report(found, out), tree, manifest


def report(found: list[Problem], out: str) -> list[Problem]:
    """`check`'s problems once each, sorted, written to the report `out`."""
    unique: list[Problem] = []
    seen: set[str] = set()
    for p in found:
        msg = p.message()
        if msg in seen:
            continue  # the same record in another plugin copy
        seen.add(msg)
        unique.append(p)
    unique.sort(key=lambda p: ((*PROBLEMS, DEAD).index(p.problem), p.topic.lower(),
                               p.view.where if p.view else "", p.word))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\t".join(REPORT_COLUMNS) + "\n")
        for p in unique:
            f.write("\t".join(p.fields()) + "\n")
    return unique


# --- prune: delete the rows the check proves needless ---------------------------

# The problems that name a row nothing needs. Every other problem is about
# the text, not the manifest, and `prune` leaves it alone.
PRUNED = ("unreachable", "stale")
PRUNE_COLUMNS = ("layer", "kind", "id", "topic", "count", "reason")


@dataclass
class Pruned:
    """A row `prune` deletes, and the problem that proves it needless."""
    row: Row
    reason: str


# A row as every game that reads it names it: its file and line.
RowKey = tuple[str, int]


def row_key(row: Row) -> RowKey:
    return (row.path, row.line)


@dataclass
class Below:
    """What the games below a layer make of its rows, by `row_key`: the
    rows one needs (`needed`), the rows on a line one holds, and the rows
    on a line some actor of one can say (`unjudged`); and the markers one
    shows that are not dead there (`Manifest.live_markers`)."""
    needed: set[RowKey] = field(default_factory=set)
    seen: set[RowKey] = field(default_factory=set)
    spoken: set[RowKey] = field(default_factory=set)
    markers: set[str] = field(default_factory=set)

    def add(self, manifest: Manifest) -> None:
        self.needed |= needed(manifest)
        self.seen |= {row_key(r) for r in manifest.rows if id(r) in manifest.seen}
        self.spoken |= {row_key(r) for r in manifest.rows if id(r) in manifest.spoken}
        self.markers |= manifest.live_markers | manifest.unjudged_markers


def unjudged(row: Row, manifest: Manifest, below: Below) -> bool:
    """Whether a row sits only on lines no actor of any modelled game can
    say: lines this game or one below holds, but whose actor filters no
    NPC or creature of any of them passes (`Actors.can_say`). Tamriel
    Data's lines for Project Cyrodiil's and Skyrim's factions and classes
    are such (DEC-0743): their players hear them, no game here models
    them, so no check can judge their rows, and none is deleted."""
    key = row_key(row)
    if id(row) in manifest.spoken or key in below.spoken:
        return False
    return id(row) in manifest.seen or key in below.seen


def needless(problem: Problem, manifest: Manifest, below: Below | None = None) -> bool:
    """Whether an unreachable or stale problem names a row no game that
    reads it needs: no line of this game makes it (`Manifest.reached`: a
    row covers a line and its copies), no game below the layer reaches or
    uses it (`below`, from `needed`), and some modelled actor can say one
    of its lines (`unjudged`). The one rule of both the check
    (`layer_findings`) and `prune` (`prunable`)."""
    below = below or Below()
    row = problem.row
    if problem.problem not in PRUNED or row is None:
        return False
    if problem.problem == "unreachable" and id(row) in manifest.reached:
        return False
    if unjudged(row, manifest, below):
        return False
    return row_key(row) not in below.needed


def prunable(problems: Iterable[Problem], manifest: Manifest, own: Iterable[Row],
             below: Below | None = None) -> tuple[list[Pruned], list[Problem]]:
    """(the rows of `own` to delete, the unreachable and stale problems
    left), each row once: the rows `needless` holds needless. A row outside
    `own` (a parent's, which the parent's pass judges) is left."""
    mine = {id(row) for row in own}
    out: list[Pruned] = []
    left: list[Problem] = []
    seen: set[int] = set()
    for p in problems:
        if p.problem not in PRUNED:
            continue
        row = p.row
        if not needless(p, manifest, below) or row is None or id(row) not in mine:
            left.append(p)
            continue
        if id(row) not in seen:
            seen.add(id(row))
            out.append(Pruned(row, p.problem + (f": {p.detail}" if p.detail else "")))
    return out, left


def delete_rows(path: str, rows: Iterable[Row]) -> None:
    """Rewrite the manifest at `path` without the lines of `rows`, every
    other line as it was. A line that no longer holds its row raises
    ValueError, so an edit made since the read is never lost."""
    numbers = {row.line: row for row in rows}
    if not numbers:
        return
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    for number, row in numbers.items():
        held = lines[number - 1].rstrip("\n").split("\t") if 0 < number <= len(lines) else []
        if [part.strip() for part in held] != row.fields():
            raise ValueError(f"{path}:{number}: no longer holds {row.shown()}")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.writelines(line for number, line in enumerate(lines, 1) if number not in numbers)
    os.replace(tmp, path)


def write_pruned(log: str, layer: str, pruned: Iterable[Pruned]) -> None:
    """Append the deleted rows to the TSV `log` (`PRUNE_COLUMNS`), with a
    header when the file is new."""
    os.makedirs(os.path.dirname(log) or ".", exist_ok=True)
    new = not os.path.exists(log)
    with open(log, "a", encoding="utf-8") as f:
        if new:
            f.write("\t".join(PRUNE_COLUMNS) + "\n")
        for p in pruned:
            f.write("\t".join([layer, p.row.kind, p.row.id + (f"@{p.row.dialogue}"
                                                              if p.row.dialogue else ""),
                               p.row.topic, p.row.count, p.reason]) + "\n")


# --- batches: what a rewrite may do to a line's links --------------------------

def is_spoken(record_type: str, dialogue_type: str | None) -> bool:
    """True for a line the manifest declares: a Topic, Greeting or Persuasion
    DialogueInfo (`topic_collisions.LINE_TYPES`). Its hyperlinks are governed
    by links.tsv; every other text keeps the batch tool's `protect` check."""
    return record_type == "DialogueInfo" and dialogue_type in topic_collisions.LINE_TYPES


class Spoken:
    """The Spanish tree's spoken lines and the engine model, for a batch.

    The same inputs `load_tree` reads for the Spanish half (`scan_spanish`,
    the sex copies of aligned.tsv) without the English masters, so
    batch.py can declare a line's rows and judge a rewrite of it the way
    `check` judges the tree.
    """

    def __init__(self, src_dirs: list[str], aligned: str,
                 pairs: dict[str, set[str]] | None = None,
                 es_files: Iterable[list[Record]] | None = None,
                 keywords: dict[str, str] | None = None,
                 forms: dict[str, str] | None = None,
                 twins: Mapping[str, str] | None = None, filters: bool = True) -> None:
        # `es_files` replaces the Dialogue files of `src_dirs` (a mod
        # layer's game, `mod_side`, whose `.mrk` rows are `keywords` and
        # whose phrase forms are `forms`, else those of the dirs); `twins`
        # are the female twins its mod layers split (`twin_owners`).
        # Without `filters` the side reads no speaker
        # (topic_graph.py#scan_spanish_files): it serves a gate that needs
        # only the topic ids and the lines' owners (phrase_forms.py#Declared).
        if es_files is None:
            self.spanish, self.lines, self.topics, self.dead = topic_graph.scan_spanish(
                src_dirs, structural=False, filters=filters)
        else:
            self.spanish, self.lines, self.topics, self.dead = topic_graph.scan_spanish_files(
                es_files, phrase_forms.forms_for_dirs(src_dirs) if forms is None else forms,
                structural=False, keywords=keywords, respell=True, filters=filters)
        # Whether the side holds the whole game's actors and scripts, which
        # `Tree.reached` reads: a mod layer's merged game does; a
        # translation's plugins hold only the scripts they change.
        self.whole = es_files is not None
        # A mod layer's parent may have no aligned table yet: no copies then.
        copies = (topic_graph.aligned_copies(aligned)
                  if es_files is None or os.path.exists(aligned) else set())
        self.owners: Owners = line_owners(self.lines, copies, twins)
        self.reused = reused_ids(self.lines)
        # Spanish topic -> the English topics it translates, by engine_fold,
        # from topics.tsv; used only to retire an en-* row a new link carries.
        self.pairs = pairs or {}
        self.by_key: dict[tuple[str, str], list[topic_graph.Line]] = {}
        for line in self.lines:
            self.by_key.setdefault((engine_fold(line.id), engine_fold(line.topic)), []).append(line)

    def find(self, iid: str, topic: str) -> list[topic_graph.Line]:
        """Every plugin copy of the line (id, topic)."""
        return self.by_key.get((engine_fold(iid), engine_fold(topic)), [])

    def rows(self, manifest: Manifest, iid: str, topic: str | None) -> list[Row]:
        """The rows that apply to the line, a sex copy's sibling rows
        included; a topic of None as `Manifest.for_line` reads it."""
        return manifest.for_line(iid, topic, owner_of(self.owners, iid, topic))


class EnglishLinks:
    """The links the English lines of a mod layer's game make, as `check`
    reads them (`load_files_tree`), for a batch's spoken items: `english` is
    the English game's records with the mod (`game_records`), `spoken` its
    Spanish side. `placed` places its actors, as `check` does
    (`english_links`)."""

    def __init__(self, spoken: Spoken, english: list[Record], en_paths: list[str],
                 aligned: str, registry: "Registry", placed: Placed | None = None) -> None:
        self.spoken = spoken
        self.side, topics, texts = topic_graph.scan_english_files([english], structural=False)
        if placed is not None:
            self.side.actors.place(placed)
        self.en_of, self.es_of = topic_pairs(en_paths, (topics, texts), spoken.topics,
                                             spoken.dead, aligned, registry)

    def of(self, iid: str, topic: str, en_text: str) -> dict[str, list[object]]:
        """What a batch item's `links` say of its English: `english`, each
        topic a whole word of it links with the topic's Spanish ids, none
        for a topic with no Spanish id yet; and, only when there are any,
        `english_prefix`, the topics it links through the start of a longer
        word alone, which the Spanish does not owe."""
        lines = self.spoken.find(iid, topic)
        if not lines:
            return {"english": []}
        own = {engine_fold(name) for name in
               self.en_of.get(engine_fold(topic), [engine_fold(topic)])}
        broad, linked = english_links(lines[0], en_text, self.side, own, reach=False)
        who, cells = topic_graph.english_who(self.side, lines[0], en_text)
        whole = {t for t in broad if self.side.reaches(t, who, cells)}
        # A whole word no speaker reaches is no prefix match either.
        return self.shape(whole, linked - (broad - whole))

    def of_journal(self, en_text: str) -> dict[str, list[object]]:
        """`of` for a journal entry, which the journal parses as hypertext
        (tools/tree/protect.py#links_text): no speaker filters it, so it
        links every topic some line answers."""
        found = [m for m in self.side.matches(en_text) if self.side.responses.get(m[2])]
        whole = {phrase for _beg, _end, phrase in protect.whole_word_only(en_text, found)}
        return self.shape(whole, {phrase for _beg, _end, phrase in found})

    def shape(self, whole: set[str], linked: set[str]) -> dict[str, list[object]]:
        names = self.spoken.spanish.names
        out: dict[str, list[object]] = {"english": [
            [self.side.names.get(t, t), [names.get(e, e) for e in self.es_of.get(t, [])]]
            for t in sorted(whole)]}
        if linked - whole:
            out["english_prefix"] = [self.side.names.get(t, t) for t in sorted(linked - whole)]
        return out

    def owed(self, iid: str, topic: str, en_text: str) -> set[str]:
        """The English topics (engine_fold) a batch item's English owes:
        its whole-word links some actor who may say the line may answer
        (`english_links`), as `not_carried` holds the Spanish to them; none
        for a line the game lacks."""
        lines = self.spoken.find(iid, topic)
        if not lines:
            return set()
        own = {engine_fold(name) for name in
               self.en_of.get(engine_fold(topic), [engine_fold(topic)])}
        return english_links(lines[0], en_text, self.side, own)[0]

    def unnamed(self, iid: str, topic: str, en_text: str) -> list[str]:
        """The topics the English of a line links as a whole word that
        have no Spanish id yet: `not_carried` does not owe them, but once
        named, `check` does (tools/mods/topic_ids.py)."""
        lines = self.spoken.find(iid, topic)
        if not lines:
            return []
        own = {engine_fold(name) for name in
               self.en_of.get(engine_fold(topic), [engine_fold(topic)])}
        whole = english_links(lines[0], en_text, self.side, own)[0]
        return [self.side.names.get(t, t) for t in sorted(whole) if not self.es_of.get(t)]

    def not_carried(self, iid: str, topic: str, en_text: str, es_text: str,
                    manifest: Manifest) -> list[str]:
        """`check`'s rule 5 on one line a batch rewrites to `es_text`: its
        not-carried problems against the rows the batch leaves. A topic with
        no Spanish id yet can be neither linked nor declared, so it is not
        owed."""
        lines = self.spoken.find(iid, topic)
        if not lines:
            return []
        line = copy.copy(lines[0])
        line.text = es_text
        view = spanish_view(line, self.spoken.spanish, self.spoken.reused, self.spoken.owners)
        own = {engine_fold(name) for name in
               self.en_of.get(engine_fold(topic), [engine_fold(topic)])}
        view.en_text = en_text
        view.en_ref = {t for t in english_links(line, en_text, self.side, own)[0]
                       if self.es_of.get(t)}
        tree = Tree(self.side, self.spoken.spanish, [line], [view], self.en_of, self.es_of)
        # Only the line's rows: `check_views` also lists every row unused.
        mine = Manifest(self.spoken.rows(manifest, iid, topic)
                        + list(manifest.en_rules.values()))
        return [p.message().removeprefix("linkmap: ") for p in check_views(tree, mine)
                if p.problem == "not-carried"]


def links_object(rows: list[Row]) -> dict[str, Any]:
    """A line's rows as batch-extract shows them to a writer: "count" names
    each link the line marks more than once, as the row the line reads
    says (its own before its sibling's), and only when one does."""
    out: dict[str, Any] = {
        "link": [r.topic for r in rows if r.kind == LINK],
        "en": [[r.topic, r.kind, r.note] for r in rows if r.kind in EN_KINDS],
    }
    first: dict[str, Row] = {}
    for row in rows:
        if row.kind == LINK:
            first.setdefault(engine_fold(row.topic), row)
    counts = {row.topic: row.n for row in first.values() if row.n > 1}
    if counts:
        out["count"] = counts
    return out


def registry_pairs(registry: "Registry | None") -> dict[str, set[str]]:
    """Spanish topic -> English topics, keyed by `engine_fold`, from
    topics.tsv, a fold's rows included (tools/links/topics.py#fold_targets)."""
    out: dict[str, set[str]] = {}
    if registry is None:
        return out
    for row in registry.rows:
        spanish = registry.spanish(row)
        if row.kind == "Topic" and spanish and row.topic_en:
            out.setdefault(engine_fold(spanish), set()).add(engine_fold(row.topic_en))
    return out


@dataclass
class Rewrite:
    """One spoken line a batch rewrites, and the link changes it declares."""
    id: str                          # the record's id, as written
    topic: str                       # the line's own Dialogue id
    text: str                        # es_new
    link: list[tuple[str, str]] = field(default_factory=list)          # (topic, note)
    unprotect: list[str] = field(default_factory=list)                 # link rows to remove
    en: list[tuple[str, str, str]] = field(default_factory=list)       # (English topic, kind, note)
    # topic -> why, from an `unprotect` entry [topic, note]; a mod layer's
    # drop row of a parent row needs it (tools/mods/batch.py#links_of).
    unprotect_notes: dict[str, str] = field(default_factory=dict)
    # topic -> how many markers of it the new text holds, where the item
    # declares it (`links_new` "count"; rule M).
    counts: dict[str, int] = field(default_factory=dict)

    @property
    def where(self) -> str:
        return f"{self.id}@{self.topic}"


@dataclass
class RewriteResult:
    failures: list[tuple[str, str]]  # (line, message)
    rows: list[Row]                  # the whole manifest after the batch
    added: list[Row]
    dropped: list[Row]


def check_rewrites(spoken: Spoken, rows: list[Row], rewrites: list[Rewrite]
                   ) -> RewriteResult:
    """Judge a batch of rewrites by `check`'s rules 1-4 and plan the rows.

    Every line that shares a row with a rewritten line (its plugin copies,
    its speaker-sex sibling or copy, the other topic of a reused id) is
    walked with the batch's text in place, against the rows its id
    declares after the batch: the line's own rows minus the `link` rows
    its `unprotect` removes, plus its `links_new`. A `link` that no longer
    links (`unreachable`), a link no row names (`undeclared`) and a
    declared row the new text does not use are failures. An en-* row of the line whose English topic a new `link` row now
    carries (through topics.tsv). A `links_new` link the line already has
    with another note replaces that row (the note is what changes), and so
    does a `links_new` count of a link with another count (rule M: a line
    whose markers of a topic are not as many as its row says fails). A
    `links_new` en-* row is added, or replaces the line's en-* row of that
    English topic; its English topic must be one topics.tsv pairs, and no
    `link` row of the line after the batch may carry it. Rule 5 needs the
    English masters and is left to `check`.
    """
    failures: list[tuple[str, str]] = []
    names = spoken.spanish.names
    texts: dict[tuple[str, str], str] = {}
    touched: set[str] = set()
    for rw in rewrites:
        lines = spoken.find(rw.id, rw.topic)
        if not lines:
            failures.append((rw.where, "no spoken line with this id and topic "
                                       "in the Spanish dialogue"))
            continue
        texts[(engine_fold(rw.id), engine_fold(rw.topic))] = rw.text
        touched.add(engine_fold(rw.id))
        sibling = sibling_of(lines[0], spoken.owners)
        if sibling:
            touched.add(engine_fold(sibling))

    def scope(row: Row) -> bool:
        return row.kind == LINK and engine_fold(row.id) in touched

    local = [r for r in rows if scope(r)]
    before = Manifest(local)
    have = {r.key() for r in local}
    removed: list[Row] = []
    added: list[Row] = []
    for rw in rewrites:
        if (engine_fold(rw.id), engine_fold(rw.topic)) not in texts:
            continue
        dialogue = rw.topic if engine_fold(rw.id) in spoken.reused else ""

        def own(row: Row) -> bool:
            return (engine_fold(row.id) == engine_fold(rw.id)
                    and (not row.dialogue
                         or engine_fold(row.dialogue) == engine_fold(rw.topic)))

        visible = spoken.rows(before, rw.id, rw.topic)
        for name in rw.unprotect:
            mine = [r for r in visible if r.kind == LINK and own(r)
                    and engine_fold(r.topic) == engine_fold(name)]
            theirs = [r for r in visible if r.kind == LINK and not own(r)
                      and engine_fold(r.topic) == engine_fold(name)]
            if theirs and not mine:
                failures.append((rw.where, f'unprotect "{name}": the link row '
                                 f"belongs to the sibling {theirs[0].id}; "
                                 "rewrite that line instead"))
            removed.extend(mine)
        listed = {engine_fold(name) for name, _note in rw.link}
        counted = {engine_fold(name): n for name, n in rw.counts.items()}
        entries = list(rw.link) + [(name, "") for name in rw.counts
                                   if engine_fold(name) not in listed]
        for name, note in entries:
            if engine_fold(name) not in names:
                failures.append((rw.where, f'links_new link "{name}": not a live '
                                 "Spanish topic id"))
                continue
            n = counted.get(engine_fold(name))
            count = None if n is None else count_field(n)
            row = Row(LINK, rw.id, dialogue, names[engine_fold(name)], count or "", note)
            if row.key() not in have:
                have.add(row.key())
                added.append(row)
            elif note or count is not None:
                # A note or a count on a link the line keeps restates its
                # row; what the item leaves out stays as it was.
                old = [r for r in local if r.key() == row.key() and r.kind == LINK
                       and (note and r.note != note
                            or count is not None and r.count != count)]
                removed.extend(old)
                added.extend(Row(LINK, rw.id, dialogue, row.topic,
                                 r.count if count is None else count, note or r.note)
                             for r in old[:1])

    gone = {id(r) for r in removed}
    after = [r for r in local if id(r) not in gone] + added
    manifest = Manifest(after)

    # The en-* rows the batch declares: a known English topic, and one no
    # `link` row of the line carries after the batch.
    english = {en for ens in spoken.pairs.values() for en in ens}
    en_old: list[Row] = []
    en_new: list[Row] = []
    for rw in rewrites:
        if (engine_fold(rw.id), engine_fold(rw.topic)) not in texts:
            continue
        dialogue = rw.topic if engine_fold(rw.id) in spoken.reused else ""
        carriers = [r for r in spoken.rows(manifest, rw.id, rw.topic) if r.kind == LINK]
        for name, kind, note in rw.en:
            fold = engine_fold(name)
            if fold not in english:
                failures.append((rw.where, f'links_new en "{name}": not an English topic '
                                 "topics.tsv pairs with a Spanish one"))
                continue
            carrier = next((r for r in carriers if fold in spoken.pairs.get(
                engine_fold(r.topic), ())), None)
            if carrier is not None:
                failures.append((rw.where, f'links_new en "{name}": the line\'s row '
                                 f"{carrier.shown()} carries it"))
                continue
            row = Row(kind, rw.id, dialogue, name, "", note)
            same = [r for r in rows if r.kind in EN_KINDS and r.key() == row.key()]
            if any(r.kind == kind and r.note == note for r in same):
                continue
            en_old.extend(same)
            en_new.append(row)
    def judged(texts: dict[tuple[str, str], str], manifest: Manifest) -> list[Problem]:
        """`check_views` over the lines the batch touches, with `texts` in
        place."""
        views: list[View] = []
        for line in spoken.lines:
            sibling = engine_fold(sibling_of(line, spoken.owners))
            if engine_fold(line.id) not in touched and sibling not in touched:
                continue
            text = texts.get((engine_fold(line.id), engine_fold(line.topic)), line.text)
            if not text:
                continue
            if text != line.text:
                line = copy.copy(line)
                line.text = text
            views.append(spanish_view(line, spoken.spanish, spoken.reused, spoken.owners))
        tree = Tree(topic_graph.Side(), spoken.spanish, [v.line for v in views], views,
                    {}, {}, reach=spoken.whole)
        return check_views(tree, manifest)

    # A problem the lines and rows already had before the batch is not the
    # batch's: the layer's own check judges it, with the rules this walk
    # of the touched lines alone cannot apply (a row a game below the
    # layer needs, `layer_findings`; TOOL-0819).
    before = {p.message().removeprefix("linkmap: ")
              for p in judged({}, Manifest(local)) if p.problem != "stale"}
    new_ids = {id(r) for r in added}
    dropped: list[Row] = list(removed)
    seen: set[str] = set(before)
    for problem in judged(texts, manifest):
        if problem.problem == DEAD:
            # A game below the layer may link it, which this walk cannot
            # see: the layer's own check judges it (`layer_findings`).
            continue
        row = problem.row
        if problem.problem == "stale" and row is not None:
            if id(row) in new_ids:
                failures.append((row.id + (f"@{row.dialogue}" if row.dialogue else ""),
                                 f"links_new declares {row.shown()}, which the "
                                 "new text does not make"))
            continue
        message = problem.message().removeprefix("linkmap: ")
        if message not in seen:
            seen.add(message)
            failures.append((problem.view.where if problem.view else "", message))

    # An en-* row of a line is stale once a `link` row of the same line and
    # dialogue carries its English topic.
    carried = {(engine_fold(r.id), engine_fold(r.dialogue), en)
               for r in added if r.kind == LINK
               for en in spoken.pairs.get(engine_fold(r.topic), ())}
    dropped.extend(r for r in rows if r.kind in EN_KINDS
                   and (engine_fold(r.id), engine_fold(r.dialogue), engine_fold(r.topic))
                   in carried)

    dropped.extend(en_old)
    added.extend(en_new)
    out = {id(r) for r in dropped}
    kept = [r for r in rows if id(r) not in out]
    final = kept + [r for r in added if id(r) not in out]
    return RewriteResult(failures, final, [r for r in added if id(r) not in out],
                         [r for r in dropped if id(r) not in new_ids])


# --- seed -------------------------------------------------------------------

@dataclass
class SeedStats:
    views_with_links: int = 0
    lines_with_links: int = 0
    kept_notes: int = 0
    rows: dict[str, int] = field(default_factory=dict)
    noted: dict[str, int] = field(default_factory=dict)
    unaligned_views: int = 0


def seed(tree: Tree, existing: list[Row]) -> tuple[list[Row], SeedStats]:
    """The manifest the current tree declares, keeping written notes and
    earlier classifications of links that still exist."""
    old = Manifest(existing)
    stats = SeedStats()
    out: dict[tuple[str, str, str, str, str], Row] = {}
    names_es = tree.spanish.names
    names_en = tree.english.names

    def put(row: Row) -> None:
        key = row.key()
        have = out.get(key)
        if have is None:
            out[key] = row
        elif not have.note and row.note:
            have.note = row.note

    def noted(prior: Row | None, *fallback: str) -> str:
        if prior is not None and prior.note:
            stats.kept_notes += 1
            return prior.note
        return next((n for n in fallback if n), "")

    # Originals first, so a speaker-sex copy can lean on its sibling's rows;
    # live copies first, so a line's count is the one the game shows.
    views = sorted(tree.views, key=lambda v: (bool(v.sibling), not v.line.live))
    lines_with_links: set[tuple[str, str]] = set()
    for view in views:
        line = view.line
        if view.en_text is None:
            stats.unaligned_views += 1
        prior = old.for_line(line.id, line.topic, view.sibling)
        prior_link = {engine_fold(r.topic): r for r in prior if r.kind == LINK}
        prior_en = {engine_fold(r.topic): r for r in prior if r.kind in EN_KINDS}
        # The sibling's rows that reach this line: unkeyed ones, or those of
        # its topic when the sibling's id is reused and the copy's is not.
        # A copy whose count differs from its sibling's row needs its own.
        sibling_keys: set[tuple[str, str, str]] = set()
        if view.sibling:
            sibling_keys = {(k[0], k[3], row.count) for k, row in out.items()
                            if k[1] == engine_fold(view.sibling)
                            and k[2] in ("", engine_fold(line.topic))}
        counts = marker_counts(tree.spanish, line.text)

        def emit(kind: str, topic: str, count: str, note: str) -> None:
            side = "en" if kind in EN_KINDS else "es"
            if (side, engine_fold(topic), count) in sibling_keys:
                return
            put(Row(kind, line.id, view.dialogue, topic, count, note))

        if view.es_links:
            stats.views_with_links += 1
            lines_with_links.add((engine_fold(line.id), engine_fold(view.dialogue)))
        # Every Spanish link is a marker, written on purpose (DEC-0720).
        intent: set[str] = set(view.es_links)
        for topic in view.es_links:
            emit(LINK, names_es.get(topic, topic), count_field(counts[topic] or 1),
                 noted(prior_link.get(topic)))
        if view.en_text is None:
            continue
        for en_topic in view.en_ref:
            if any(en_topic in tree.paired(t) for t in intent):
                continue
            shown = names_en.get(en_topic, en_topic)
            before = prior_en.get(en_topic) or old.en_rules.get(en_topic)
            if before is not None:
                if before.id == ANY:
                    old.use(before)
                    put(Row(before.kind, ANY, "", before.topic, "", before.note))
                    stats.kept_notes += 1 if before.note else 0
                else:
                    emit(before.kind, shown, "", noted(before))
                continue
            # An uncarried English link nobody has explained: `check`
            # reports the empty note as `unnoted`.
            emit(EN_DROP, shown, "", "")
    stats.lines_with_links = len(lines_with_links)
    # A journal entry's rows are written by hand, never seeded (`check_journals`).
    entries: dict[str, set[str]] = {}
    for view in tree.journals:
        entries.setdefault(engine_fold(view.line.id), set()).add(engine_fold(view.line.topic))
    for row in existing:
        journals = entries.get(engine_fold(row.id))
        if journals and (not row.dialogue or engine_fold(row.dialogue) in journals):
            put(row)
    rows = list(out.values())
    for row in rows:
        stats.rows[row.kind] = stats.rows.get(row.kind, 0) + 1
        if row.note:
            stats.noted[row.kind] = stats.noted.get(row.kind, 0) + 1
    return rows, stats


# --- learnable --------------------------------------------------------------

ADDTOPIC = re.compile(r'\baddtopic\b[\s,]*(?:"([^"]*)"|([^\s;"]+))', re.I)


def addtopic_args(script: str) -> list[str]:
    """The topic ids an MWScript text passes to AddTopic, comments stripped."""
    out: list[str] = []
    for raw in script.splitlines():
        text = raw.split(";", 1)[0]
        for m in ADDTOPIC.finditer(text):
            name = (m.group(1) if m.group(1) is not None else m.group(2)).strip()
            if name:
                out.append(name)
    return out


def dialogue_scripts(files: Iterable[list[Record]]) -> tuple[
        dict[tuple[str, str], list[str]], set[tuple[str, str]], set[str]]:
    """({(topic, info id): AddTopic args} of live infos, every (topic, info
    id) the files carry deleted or not, the topics they delete), every id
    keyed by `engine_fold`."""
    live: dict[tuple[str, str], list[str]] = {}
    carried: set[tuple[str, str]] = set()
    deleted: set[str] = set()
    for records in files:
        current = ""
        dead = False
        for rec in records:
            t = rec.get("type")
            if t == "Dialogue":
                current = engine_fold(str(rec.get("id") or ""))
                dead = align.deleted(rec)
                if dead:
                    deleted.add(current)
            elif t == "DialogueInfo":
                key = (current, engine_fold(str(rec.get("id") or "")))
                carried.add(key)
                if dead or align.deleted(rec):
                    continue
                args = addtopic_args(str(rec.get("script_text") or ""))
                if args:
                    live.setdefault(key, []).extend(args)
    return live, carried, deleted


def script_records(files: Iterable[list[Record]]) -> dict[str, list[str]]:
    """{Script id (engine_fold): AddTopic args} over the files' live Script
    records."""
    out: dict[str, list[str]] = {}
    for records in files:
        for rec in records:
            if rec.get("type") == "Script" and not align.deleted(rec):
                out[engine_fold(str(rec.get("id") or ""))] = addtopic_args(
                    str(rec.get("text") or ""))
    return out


LEARN_STATUSES = ("ok", "unpaired", "lost", "dead-addtopic")
LEARN_FAILS = ("unpaired", "lost", "dead-addtopic")
LEARN_COLUMNS = ("status", "topic_en", "topic_es", "en_lines", "en_addtopic",
                 "es_lines", "es_declared", "es_addtopic")


@dataclass
class Learn:
    status: str
    topic_en: str
    topic_es: list[str]
    en_lines: int
    en_addtopic: int
    es_lines: int
    es_declared: int
    es_addtopic: int

    def fields(self) -> list[str]:
        return [self.status, self.topic_en, "; ".join(self.topic_es),
                str(self.en_lines), str(self.en_addtopic), str(self.es_lines),
                str(self.es_declared), str(self.es_addtopic)]

    def message(self) -> str:
        if self.status == "dead-addtopic":
            return (f'linkmap-learnable: dead-addtopic "{self.topic_en}" in '
                    f"{self.topic_es[0]} -- no live Spanish topic has this id")
        es = "; ".join(self.topic_es) or "(none)"
        return (f"linkmap-learnable: {self.status} {self.topic_en} -> {es} "
                f"(English: {self.en_lines} lines, {self.en_addtopic} AddTopic; "
                f"Spanish: {self.es_lines} lines, {self.es_declared} declared, "
                f"{self.es_addtopic} AddTopic)")


def script_files(src_dirs: list[str]) -> list[str]:
    return sorted(p for d in src_dirs for p in glob.glob(os.path.join(d, "*_Script.json")))


def dead_in_english(arg: str, en_args: Iterable[str], en_names: Mapping[str, str]) -> bool:
    """Whether an AddTopic is the English record's own and names no topic of
    the English game either: the English makes nothing learnable through it,
    so the Spanish loses nothing (TOOL-0781)."""
    fold = engine_fold(arg)
    return fold not in en_names and any(engine_fold(a) == fold for a in en_args)


def en_accident(manifest: Manifest, line: topic_graph.Line, topic: str) -> bool:
    """Whether the manifest calls the English line's link of `topic` (an
    engine_fold English id) an accident: an `en-accident` row of the line,
    or a `*` one. The line's own en-* row wins over a `*` row, as in
    `check_views`. Such a link teaches nothing the Spanish owes (TOOL-0835)."""
    own = next((r for r in manifest.for_line(line.id, line.topic)
                if r.kind in EN_KINDS and engine_fold(r.topic) == topic), None)
    row = own or manifest.en_rules.get(topic)
    return row is not None and row.kind == EN_ACCIDENT


def learn_matches(side: topic_graph.Side, line: topic_graph.Line) -> set[str]:
    """Distinct engine matches, including prefixes. A response cannot
    teach its own topic. The caller tests who can answer each match."""
    topics = {topic for _begin, _end, topic in side.matches(line.text)}
    if line.dialogue_type == "Topic":
        topics.discard(engine_fold(line.topic))
    return topics


def learnable(aligned: str, src_dirs: list[str], en_paths: list[str],
              en_files: list[list[Record]], es_files: list[list[Record]],
              registry: "Registry | None", manifest: Manifest, *,
              es_script_files: Iterable[list[Record]] | None = None,
              keywords: dict[str, str] | None = None, forms: dict[str, str] | None = None,
              under: bool = False, placed: Placed | None = None) -> list[Learn]:
    """Per English topic the English makes learnable, the Spanish answer.

    English learn paths: an English spoken line whose engine walk links the
    topic for its own speaker (not a self-echo) where some actor may pass
    the line and one of the topic's responses, placement included
    (`topic_graph.Side.reaches`) and the manifest does not call the link
    an accident (`en_accident`), or an AddTopic naming it in
    an English Script record or a live info's result script. Spanish learn
    paths: the same over the Spanish tree, where the scripts are the built
    game's -- a Spanish record, else the English master's record it does not
    override -- so an English AddTopic naming a renamed id counts for nothing.
    `es_script_files` replaces the Script files of `src_dirs` as the Spanish
    scripts (a mod layer's game, `mod_game`).
    """
    # Each language teaches a topic independently. No paired lines,
    # possible links, journal views or matched words enter this verdict.
    lines: list[topic_graph.Line] = []
    with topic_collisions.shared_reads():
        tree = _scan_topics(aligned, src_dirs, en_paths, en_files, es_files, registry,
                            keywords, forms, under, placed, respell=True, learn_lines=lines)
        owners = line_owners(tree.lines, topic_graph.aligned_copies(aligned))
    english, spanish = tree.english, tree.spanish
    en_lines: dict[str, int] = {}
    for line in lines:
        for topic in learn_matches(english, line):
            # The engine links the topic only for a speaker who has an
            # answer to it, so the line teaches it only where some actor
            # who may say the line may also give that answer (TOOL-0831).
            if english.reaches(topic, line.who, True) and not en_accident(manifest, line, topic):
                en_lines[topic] = en_lines.get(topic, 0) + 1

    del lines
    es_lines: dict[str, int] = {}
    es_declared: dict[str, int] = {}
    for line in tree.lines:
        linked = {topic for topic in learn_matches(spanish, line)
                  if spanish.answers(topic, line.who, cells=True)}
        if not linked:
            continue
        declared = {engine_fold(r.topic) for r in manifest.for_line(
            line.id, line.topic, sibling_of(line, owners)) if r.kind == LINK}
        for topic in linked:
            es_lines[topic] = es_lines.get(topic, 0) + 1
            if topic in declared:
                es_declared[topic] = es_declared.get(topic, 0) + 1

    en_info, _en_carried, _en_deleted = dialogue_scripts(en_files)
    es_info, es_carried, es_deleted = dialogue_scripts(es_files)
    en_scripts = script_records(en_files)
    es_scripts = script_records(es_script_files if es_script_files is not None
                                else align.json_files(script_files(src_dirs)))

    def count(into: dict[str, int], names: Iterable[str]) -> None:
        for name in names:
            into[engine_fold(name)] = into.get(engine_fold(name), 0) + 1

    en_add: dict[str, int] = {}
    for args in en_info.values():
        count(en_add, args)
    for args in en_scripts.values():
        count(en_add, args)
    # The built game's scripts: a Spanish record, else the English master's
    # record the plugin leaves live. Each AddTopic is kept with its source,
    # and the AddTopics of that source's English record, so one naming no
    # live Spanish topic can be reported.
    # A Spanish line's English record: the same INFO id under its topic's
    # English id, or under the same id where the topic keeps it.
    en_topics_of: dict[str, list[str]] = {}
    for en_topic, partners in tree.es_of.items():
        for partner in partners:
            en_topics_of.setdefault(partner, []).append(en_topic)
    es_sources: list[tuple[str, list[str], list[str]]] = []
    for (topic, iid), args in es_info.items():
        en_args = [arg for en_topic in {topic, *en_topics_of.get(topic, [])}
                   for arg in en_info.get((en_topic, iid), [])]
        es_sources.append((f"DialogueInfo {iid} ({topic})", args, en_args))
    for (topic, iid), args in en_info.items():
        # A line the Spanish carries under the topic's Spanish id is carried:
        # a mod layer renames its mod's own topic without a stub of the
        # English one, which no Spanish line can reach.
        renamed = any((partner, iid) in es_carried for partner in tree.es_of.get(topic, []))
        if (topic, iid) not in es_carried and topic not in es_deleted and not renamed:
            es_sources.append((f"English DialogueInfo {iid} ({topic})", args, args))
    for sid, args in es_scripts.items():
        es_sources.append((f"Script {sid}", args, en_scripts.get(sid, [])))
    for sid, args in en_scripts.items():
        if sid not in es_scripts:
            es_sources.append((f"English Script {sid}", args, args))
    es_add: dict[str, int] = {}
    dead: list[tuple[str, str]] = []
    for source, args, en_args in es_sources:
        count(es_add, args)
        dead.extend((source, a) for a in args if engine_fold(a) not in spanish.names
                    and not dead_in_english(a, en_args, english.names))

    out: list[Learn] = []
    for en_topic, shown in sorted(english.names.items(), key=lambda kv: kv[0]):
        n_lines, n_add = en_lines.get(en_topic, 0), en_add.get(en_topic, 0)
        if not n_lines and not n_add:
            continue
        partners = [t for t in tree.es_of.get(en_topic, []) if t in spanish.names]
        s_lines = sum(es_lines.get(t, 0) for t in partners)
        s_decl = sum(es_declared.get(t, 0) for t in partners)
        s_add = sum(es_add.get(t, 0) for t in partners)
        if not partners:
            status = "unpaired"
        elif not s_lines and not s_add:
            status = "lost"
        else:
            status = "ok"
        out.append(Learn(status, shown, [spanish.names[t] for t in partners],
                         n_lines, n_add, s_lines, s_decl, s_add))
    for source, arg in sorted(set(dead)):
        out.append(Learn("dead-addtopic", arg, [source], 0, 0, 0, 0, 0))
    return out


# --- a mod layer -------------------------------------------------------------

SPEAKER = ("speaker_id", "speaker_race", "speaker_class", "speaker_faction", "speaker_cell")


def text_moves(strings: Iterable[dict[str, object]], placed: Iterable[Record]
               ) -> dict[str, str]:
    """Parent INFO id (engine_fold) -> the id the mod moved its text to.

    A row of the parent's manifest describes the text it was declared on,
    which the parent keys by INFO id. A mod that moves a text to another
    INFO (PfP swaps the texts of two lines of one speaker) takes the text
    away from its id, so the rows follow the text: the parent's line X
    whose English the mod replaced moves to the line Y of the same Spanish
    topic and speaker that now says X's English, in the same words
    (tools/mods/store.py#words), when exactly one line lost those words
    there and exactly one gained them. A female twin's rows follow to the
    target's twin, or to the target when it has none. `strings` are a
    build's resolved strings (tools/mods/generate.py#Resolved.row), and
    `placed` the plugin's records, which give each line's speaker.
    """
    from tools.mods import store as mod_store  # noqa: E402
    changes: list[tuple[str, str, tuple[str, ...] | None, tuple[str, ...]]] = []
    missing: set[tuple[str, tuple[str, ...]]] = set()
    twins: dict[str, str] = {}
    for row in strings:
        if row.get("type") != "DialogueInfo" or row.get("field") != "text" or \
                not is_spoken("DialogueInfo", str(row.get("dialogue_type") or "")):
            continue
        rid = str(row.get("id", ""))
        if row.get("twin_of"):
            twins[engine_fold(str(row["twin_of"]))] = rid
            continue
        new = tuple(mod_store.words(str(row.get("english") or "")))
        core = row.get("core_en")
        old = tuple(mod_store.words(str(core))) if core is not None else None
        if old == new:
            continue
        topic = engine_fold(str(row.get("topic", "")))
        changes.append((rid, topic, old, new))
        if old is not None:
            missing.add((topic, old))

    # Only a text lost and gained under the same topic needs a speaker.
    if not any((topic, new) in missing for _, topic, _, new in changes):
        return {}
    speakers = {engine_fold(str(r.get("id", ""))): tuple(str(r.get(k) or "").lower()
                                                          for k in SPEAKER)
                for r in placed if r.get("type") == "DialogueInfo"}
    lost: dict[tuple[object, ...], list[str]] = {}
    gained: dict[tuple[object, ...], list[str]] = {}
    for rid, topic, old, new in changes:
        where = (topic, speakers.get(engine_fold(rid)))
        if old is not None:
            lost.setdefault(where + (old,), []).append(rid)
        gained.setdefault(where + (new,), []).append(rid)
    moves: dict[str, str] = {}
    for key, ids in lost.items():
        to = gained.get(key, [])
        if len(ids) == 1 and len(to) == 1:
            moves[engine_fold(ids[0])] = to[0]
    for old, new in list(moves.items()):
        if old in twins:
            moves[engine_fold(twins[old])] = twins.get(engine_fold(new), new)
    return moves


@dataclass
class Layered:
    """A mod layer's manifest as its build reads it (`layer_rows`): the
    parent's rows, moved with their texts and less the layer's drops and
    the rows its own rows replace; the layer's own rows; its drop rows; and
    the own rows that only repeat the parent's row they replace (same kind,
    count and note), which `mod_check` reports stale."""
    parent: list[Row]
    own: list[Row]
    drops: list[Row]
    repeats: list[Row] = field(default_factory=list)
    # The drop rows that name no parent `link` row (`layer_rows` with
    # strict=False); a strict read raises on the first.
    orphans: list[Row] = field(default_factory=list)
    # The parent's `link` rows the drop rows hide, which a batch that
    # takes a drop out brings back (tools/mods/batch.py#links_of).
    hidden: list[Row] = field(default_factory=list)


def layer_rows(parent: list[Row], own: list[Row], moves: dict[str, str],
               path: str = "links.tsv", strict: bool = True) -> Layered:
    """The parent's rows with each moved text's rows on the id it moved to
    (`text_moves`; a target's own rows go with its old text), less the
    `link` rows the layer's drop rows name, and the layer's own rows (read
    with `read_map(..., layered=True)`). An own row replaces the parent's
    row of its key (`Row.key`): the layer gives a parent's link its own
    note, or restates an en-* row, without a drop row, which would share
    the key. A drop row of a game with a layer keeps the parent's `link`
    row of its key, which it hides in that game alone (`Manifest.for_line`).
    A drop row that names no parent `link` row raises ValueError,
    as a format error does, unless not `strict`: then it is listed in
    `Layered.orphans` and holds nothing."""
    targets = {engine_fold(new) for new in moves.values()}
    placed: list[Row] = []
    seen: set[tuple[str, str, str, str, str]] = set()
    for row in parent:
        rid = engine_fold(row.id)
        if rid in moves:
            row = Row(row.kind, moves[rid], row.dialogue, row.topic, row.count, row.note,
                      row.line, row.path)
        elif rid in targets:
            continue
        if row.key() not in seen:
            seen.add(row.key())
            placed.append(row)
    # A drop row of a game with a layer (`with_id`) is an own row that
    # `Manifest.for_line` applies there; it names no parent row here.
    drops = [row for row in own if row.kind == DROP and not row.id.startswith(WITH_LAYER)]
    named = {row.key(): row for row in drops}
    found = {row.key() for row in placed if row.kind == LINK and row.key() in named}
    orphans = [row for key, row in named.items() if key not in found]
    if orphans and strict:
        row = orphans[0]
        raise ValueError(f"{path}:{row.line}: {row.shown()} names no `link` row "
                         "of the parent's manifest on that id")
    kept = [row for row in own if row.kind != DROP or row.id.startswith(WITH_LAYER)]
    mine = {row.key(): row for row in kept}
    repeats = [mine[row.key()] for row in placed if row.key() in mine
               and (row.kind, row.count, row.note) == (mine[row.key()].kind,
                                                        mine[row.key()].count,
                                                       mine[row.key()].note)]
    return Layered([row for row in placed if row.key() not in found
                    and (row.key() not in mine
                         or row.kind == LINK and mine[row.key()].kind == DROP)],
                   kept, drops, repeats, orphans,
                   [row for row in placed if row.kind == LINK and row.key() in found])


@dataclass
class LayerLinks:
    """What one mod contributes to either load order."""
    rows: list[Row]
    moves: dict[str, str]
    twins: dict[str, str]


def ancestor_records(layer: str) -> Iterator[Record]:
    """Delay reading an ancestor's speakers until `text_moves` needs them."""
    from tools.mods import generate  # noqa: E402
    yield from generate.read_placed(layout_tree(), layer, world=False)


class GameRows:
    """Read each mod's moves and twins once for both games. The rows a
    move acts on depend on load order, so apply it anew in each game.
    Keep only the indexes once an ancestor's string report is read."""

    def __init__(self, layer: str, strings: list[dict[str, object]], placed: list[Record],
                 strict: bool = True) -> None:
        layout = layout_tree()
        self.layers: dict[str, LayerLinks] = {}
        self.path = default_map(layer)
        self.add(layer, strings, placed)
        chain = [item.id for item in layout.ancestry(layer) if item.mod is not None]
        self.rows, self.twins = self.apply(chain, strict)

    def add(self, layer: str, strings: list[dict[str, object]], placed: Iterable[Record]) -> None:
        self.layers[layer] = LayerLinks(read_map(default_map(layer), layered=True),
                                        text_moves(strings, placed), twin_owners(strings))

    def apply(self, chain: list[str], strict: bool) -> tuple[Layered, dict[str, str]]:
        from tools.mods import generate  # noqa: E402
        layout = layout_tree()
        rows = read_map(default_map(layout.translation(chain[0])))
        twins: dict[str, str] = {}
        for layer in chain:
            if layer not in self.layers:
                self.add(layer, generate.read_strings(layout, layer), ancestor_records(layer))
            links = self.layers[layer]
            twins.update(links.twins)
            result = layer_rows(rows, links.rows, links.moves, default_map(layer), strict)
            rows = result.parent + result.own
        return result, twins


@dataclass
class ModGame:
    """A mod layer's game for `learnable` and `check` (plan G5 of
    docs/plans/20261023-pfp-replacement-layer.md): the English side is the
    masters with the English mod loaded after them, the Spanish side the
    masters, the parent's plugins and the layer's generated plugin, each
    as the engine merges it (tools/mods/merge.py), one record list per side.
    The parent's aligned table, plugin directories (phrase forms) and
    manifest serve, with the layer's own topics.tsv and links.tsv rows
    added to the parent's; `own` are the layer's own rows, drops apart."""
    en_files: list[list[Record]]
    es_files: list[list[Record]]
    aligned: str
    src_dirs: list[str]
    en_paths: list[str]
    registry: "Registry"
    manifest: Manifest
    own: list[Row]
    twins: dict[str, str]                                # `twin_owners` of the chain
    pairs: dict[tuple[str, str], tuple[str, str]]        # `GameEnglish.pairs`
    repeats: list[Row] = field(default_factory=list)     # `Layered.repeats`
    # The game of `draft_files`, which says who will answer each topic.
    answers: list[list[Record]] | None = None
    # The game's `.mrk` rows (tools/links/markup.py#keywords).
    keywords: dict[str, str] = field(default_factory=dict)
    # The phrase forms of the layer's ancestry, its own rows included
    # (tools/links/phrase_forms.py#forms).
    forms: dict[str, str] = field(default_factory=dict)
    # The layer's drop rows that name no parent link row (`Layered.orphans`).
    orphans: list[Row] = field(default_factory=list)
    # The INFO ids (engine_fold) whose text the layer writes itself
    # (`own_texts`): the lines whose dead markers are its findings.
    own_lines: set[str] = field(default_factory=set)
    # The game with what the layer loads after (`with_orders`), when asked
    # and the layer loads after another.
    with_game: "WithGame | None" = None
    placed: Placed | None = None


def own_texts(strings: Iterable[dict[str, object]]) -> set[str]:
    """The INFO ids (engine_fold) of a mod build's resolved strings whose
    text is the layer's own (`status` "own"), not a parent's it carries:
    the parent's check judges a parent's text in this game too
    (`layer_findings`)."""
    return {engine_fold(str(row.get("id", ""))) for row in strings
            if row.get("type") == "DialogueInfo" and row.get("field") == "text"
            and row.get("status") == "own"}


def game_records(state: "merge.State", erased: Iterable[Record] = ()) -> list[Record]:
    """A merged state as one record list: a DELETED stub of each topic
    record in `erased` (the topics the parent renames, which the learn
    paths read as gone), each live topic's record followed by its live
    INFOs in order, then every live Script, NPC, creature and levelled
    creature list, whose records the speaker tests read
    (topic_collisions.py#Actors)."""
    out: list[Record] = [dict(rec, flags="DELETED") for rec in erased]
    for topic in state.topics.values():
        out.append(topic.record)
        out += [line.record for line in topic.order.final()]
    out += [rec for (kind, _rid), (rec, _file) in state.flat.items() if kind == "Script"]
    out += [rec for (kind, _rid), (rec, _file) in state.flat.items()
            if kind in ("Npc", "Creature", "LeveledCreature")]
    return out


def ancestry_registry(maps: "Maps") -> "Registry":
    """The topic rows a mod layer's game holds: every ancestor's
    `topics.tsv` (tools/mods/renames.py#Maps.registries), a mod parent's
    new topics too (plan/261126-1044/D2), then the layer's own."""
    from tools.links.topics import Registry  # noqa: E402
    return Registry([row for found in maps.registries for row in found.rows]
                    + list(maps.own_registry.rows), maps.registry.path)


def draft_files(layer: str, maps: "Maps", placed: list[Record]) -> list["merge.File"] | None:
    """The Spanish game's content list with each draft's placed plugin
    (tools/mods/generate.py#Generated.placed) in place of its built or
    shipped one, the layer's (`placed`) and any mod ancestor's: who answers
    each topic once every line has its Spanish, as the batch that writes
    the links reads it (`mod_spoken`). A draft build refuses each line
    still without Spanish, so a topic whose answers all wait for theirs
    has no response in the built game. None when no layer of the ancestry
    is a draft."""
    from tools.checks.check_esm_reverts import header_masters  # noqa: E402
    from tools.checks.load_order import plugin_file  # noqa: E402
    from tools.mods import generate, merge  # noqa: E402
    layout = layout_tree()
    if layout.draft_of(layer) is None:
        return None
    files = list(maps.english_files)
    at = 0
    for item in layout.ancestry(maps.parent):
        count = len(layout.plugin_dirs(item.id)) + (item.overlay is not None)
        files += maps.parent_files[at:at + count]
        at += count
        if item.overlay is not None and item.draft:
            records = generate.read_placed(layout, item.id, world=False)
            files[-1] = merge.File(item.overlay, header_masters(records),
                                   [r for r in records if r.get("type") not in ("Header", "TES3")])
    return files + [plugin_file(str(layout.layer(layer).mod), placed)]


def merged(*orders: list["merge.File"]) -> list["merge.State"]:
    """Merge each load order, sharing identical files until orders diverge.
    A parent can end at any branch. Its state must stay unchanged when
    a child adds files, so only advance in place if every order continues
    with the same file."""
    from tools.mods import merge  # noqa: E402
    out: dict[int, merge.State] = {}
    stack = [(merge.Merge(), list(range(len(orders))), 0)]
    while stack:
        base, group, depth = stack.pop()
        branches: dict[int, list[int]] = {}
        for i in group:
            if depth == len(orders[i]):
                out[i] = base.done()
            else:
                branches.setdefault(id(orders[i][depth]), []).append(i)
        for indices in branches.values():
            branch = base if len(indices) == len(group) else base.copy()
            branch.add(orders[indices[0]][depth])
            stack.append((branch, indices, depth + 1))
    return [out[i] for i in range(len(orders))]


def mod_game(layer: str, answers: bool = False, strict: bool = True,
             loaded_with: bool = False, *, place: bool = False) -> ModGame:
    """The inputs of `learnable` and `check` for a mod layer (`ModGame`),
    and who answers each topic (`draft_files`) when `answers`. Not
    `strict`, a drop row naming no parent link row is passed over
    (`layer_rows`). With `loaded_with`, also the game with what the layer
    loads after (`WithGame`), its merge sharing the masters'. With
    `place`, place the actors of the layer's own game too."""
    from tools.checks.load_order import plugin_file  # noqa: E402
    from tools.mods import generate, merge  # noqa: E402
    from tools.mods.renames import Maps  # noqa: E402
    layout = layout_tree()
    topics: dict[str, tuple[str, ...]] = {}

    def remember_topics(name: str, records: list[Record]) -> None:
        topics[name] = markup.topic_ids(records)

    maps = Maps(layout, layer, world=False, on_source=remember_topics)
    parent = maps.parent
    source = maps.load_source(layer)
    mod = plugin_file(source.pin.file, source.records)
    name = str(layout.layer(layer).mod)
    placed = generate.read_placed(layout, layer, world=False)
    built = plugin_file(name, generate.read_built(layout, layer, world=False))
    en_parent = maps.english_files
    es_parent = en_parent + maps.parent_files
    orders = [en_parent, es_parent, en_parent + [mod], es_parent + [built]]
    waiting = draft_files(layer, maps, placed) if answers else None
    others = with_orders(layer, maps, mod, built) if loaded_with else None
    en_base, es_base, *states = merged(
        *orders, *([waiting] if waiting is not None else []),
        *(others[1] if others is not None else []))
    english, spanish = states[0], states[1]
    strings = generate.read_strings(layout, layer)
    links = GameRows(layer, strings, placed, strict)
    rows = links.rows
    erased = [en_base.topics[t].record for t in sorted(en_base.topics.keys() - es_base.topics)]
    es = game_records(spanish, erased)
    with_game = None
    # Maps keeps the masters' cells, but strips the mod files' references.
    # Reuse only the complete masters when placing actors.
    by_name = {f.name: f for f in maps.english_files}
    held = {"master:" + str(layout.english(m)): by_name[f"{m}.esm"] for m in maps.masters}
    worlds = []
    if place:
        worlds.append((world_files(layer, held=held, locations=maps.locations), (english, spanish)))
    if others is not None:
        items = layout.ancestry(maps.translation) + others[0]
        worlds.append((world_files(layer, items, held, maps.locations), (states[-2], states[-1])))
    placed_worlds = actor_placements(*worlds)
    del worlds, held
    actors = placed_worlds[0] if place else None
    # Both games share each layer's keyword rows.
    mrk = {maps.translation: markup.translation_rows(maps.translation, layout, by_name)}
    for key in topics:
        mrk[key] = markup.rows(key, layout, loaded=topics)
    if others is not None:
        chain = others[0]
        outside = [item for item in chain
                   if item.id not in {a.id for a in layout.ancestry(layer)}]
        files = {merge.fold(str(n)): item.id for item in outside
                 for n in (item.mod, item.overlay) if n is not None}
        # Only the mod's own game judges a drop with no parent row.
        combined, twins = links.apply([item.id for item in chain], strict=False)
        with_game = WithGame([item.id for item in outside],
                             [game_records(states[-2])], [game_records(states[-1], erased)],
                             chain_registry(maps, chain), Manifest(combined.parent + combined.own),
                             chain_keywords(chain, layout, mrk),
                             {k: v for item in chain
                              for k, v in phrase_forms.forms(item.id).items()},
                             twins,
                             placed_worlds[-1],
                             texts_of(states[-1], files))
    manifest = Manifest(rows.parent + rows.own)
    manifest.elsewhere = declared_elsewhere(layer)
    return ModGame([game_records(english)], [es],
                   str(layout.aligned(maps.translation)),
                   [str(d) for item in layout.ancestry(parent) for d in layout.plugin_dirs(item.id)],
                   [str(layout.english(m)) for m in maps.masters],
                   ancestry_registry(maps), manifest, rows.own,
                   links.twins, maps.info_back, rows.repeats,
                   [game_records(states[2])] if waiting is not None else None,
                   markup.keywords(layer, layout, mrk), phrase_forms.forms(layer),
                   rows.orphans, own_texts(strings), with_game, actors)


@dataclass
class WithGame:
    """The game a player of a mod layer loads with every layer it loads
    after (tools/layout.py#Tree.loaded_with): their records among the
    chain's in load order, so each line and journal entry is the last
    layer's copy.
    `others` are the layers outside the chain; the rest as `ModGame` has
    them, each read along that game's layers."""
    others: list[str]
    en_files: list[list[Record]]
    es_files: list[list[Record]]
    registry: "Registry"
    manifest: Manifest
    keywords: dict[str, str]
    forms: dict[str, str]
    twins: dict[str, str]                                # `twin_owners` of the chain
    placed: Placed | None                                # `placements` of its world
    # The layer outside the chain whose copy of each INFO (engine_fold) the
    # game shows (`texts_of`), for rows of one copy (`copy_id`).
    text_of: dict[str, str] = field(default_factory=dict)


def texts_of(state: "merge.State", files: Mapping[str, str]) -> dict[str, str]:
    """The layer whose file (`files`: merge.fold name -> layer) last wrote
    each live INFO of a merged game, by engine_fold id, for the INFOs those
    files write."""
    from tools.mods import merge  # noqa: E402
    return {engine_fold(str(line.record.get("id") or "")): files[merge.fold(line.file)]
            for topic in state.topics.values() for line in topic.order.final()
            if merge.fold(line.file) in files}


def with_orders(layer: str, maps: "Maps", mod: "merge.File", built: "merge.File"
                ) -> tuple[list[Any], list[list["merge.File"]]] | None:
    """The mod layers of the layer's game with what it loads after
    (`loaded_with`), and that game's English and Spanish content lists: the
    masters, each layer's English mod, then the translation's plugins and
    each layer's plugin, every list in load order, as `mod_game` orders
    the chain's own game. A layer outside the chain loads as it ships.
    None when the layer loads after no other."""
    from tools.checks.check_esm_reverts import header_masters  # noqa: E402
    from tools.mods import generate, merge, overlay  # noqa: E402
    layout = layout_tree()
    chain = layout.loaded_with(layer)
    if not chain:
        return None
    names = {merge.fold(str(n)) for item in layout.ancestry(layer) for n in (item.mod, item.overlay)
             if n is not None}
    by_name = {merge.fold(f.name): f for f in maps.english_files + maps.parent_files}
    masters = [f for f in maps.english_files if merge.fold(f.name) not in names]
    plugins = [f for f in maps.parent_files if merge.fold(f.name) not in names]
    english: list[merge.File] = []
    spanish: list[merge.File] = []
    for item in chain:
        assert item.mod is not None and item.overlay is not None
        if item.id == layer:
            english.append(mod)
            spanish.append(built)
        elif merge.fold(item.overlay) in by_name:
            english.append(by_name[merge.fold(item.mod)])
            spanish.append(by_name[merge.fold(item.overlay)])
        else:
            english.append(overlay.english_file(layout, item.id, maps.load_source(item.id))[0])
            shipped = generate.read_shipped(layout, item.id)
            spanish.append(merge.File(item.overlay, header_masters(shipped),
                                      [r for r in shipped
                                       if r.get("type") not in ("Header", "TES3")]))
    # As in the chain's own game, the layer's English mod is under its
    # plugin in the English game alone.
    return chain, [masters + english, masters + english[:-1] + plugins + spanish]


def chain_registry(maps: "Maps", chain: list[Any]) -> "Registry":
    """`ancestry_registry` along a `loaded_with` chain: the translation's
    `topics.tsv`, then each layer's, in load order."""
    from tools.links.topics import Registry, read_registry  # noqa: E402
    layout = layout_tree()
    rows = [row for item in layout.ancestry(maps.translation)
            for row in read_registry(layout.place(item.id, "topics")).rows]
    rows += [row for item in chain for row in read_registry(layout.place(item.id, "topics")).rows]
    return Registry(rows, maps.registry.path)


def chain_keywords(chain: list[Any], layout: Any,
                   held: dict[str, list[tuple[str, str]]] | None = None) -> dict[str, str]:
    """`markup.keywords` along a `loaded_with` chain: the translation's
    rows, then each layer's, the first row of a key winning; `held` as
    `markup.held_rows` takes it."""
    out = markup.keywords(layout.translation(chain[0].id), layout, held)
    for item in chain:
        for key, value in markup.held_rows(item.id, layout, held):
            out.setdefault(key, value)
    return out


@dataclass
class ModSpoken:
    """A mod layer's spoken lines for a batch (tools/mods/batch.py): `spoken`
    over the masters, the parent's plugins and the layer's placed plugin
    (tools/mods/generate.py#Generated.placed: every line it places, one
    still without Spanish with an empty text), the parent's manifest rows as
    the layer reads them and the layer's own (`layer_rows`), its drop rows,
    and where the layer's own manifest lives. `game` is the merged Spanish
    game `spoken` reads."""
    spoken: Spoken
    parent_rows: list[Row]
    own_rows: list[Row]
    own_path: str
    drops: list[Row]
    game: "merge.State"
    hidden: list[Row] = field(default_factory=list)     # `Layered.hidden`

    def manifest(self) -> Manifest:
        return Manifest(self.parent_rows + self.own_rows)


def ancestry_twins(layer: str, strings: Iterable[dict[str, object]]) -> dict[str, str]:
    """`twin_owners` of every mod layer of the layer's ancestry: the
    layer's own from `strings` (`Resolved.row`), each ancestor's from its
    build's report."""
    from tools.mods import generate  # noqa: E402
    layout = layout_tree()
    twins: dict[str, str] = {}
    for item in layout.ancestry(layer):
        if item.mod is not None:
            twins.update(twin_owners(strings if item.id == layer
                                     else generate.read_strings(layout, item.id)))
    return twins


def mod_side(layer: str, placed: list[Record], strings: Iterable[dict[str, object]],
             maps: "Maps", filters: bool = True, *,
             twins: dict[str, str] | None = None) -> tuple[Spoken, "merge.State"]:
    """The spoken lines of a mod layer's Spanish game, its plugin `placed`
    over the masters and the parent's plugins, with their owners
    (`line_owners`, the twins from `strings`), and that game. Without
    `filters` the spoken lines carry no speaker analysis, `.mrk` rows or
    topic pairs (`Spoken`)."""
    from tools.checks.load_order import plugin_file  # noqa: E402
    from tools.mods import merge  # noqa: E402
    layout = layout_tree()
    name = str(layout.layer(layer).mod)
    spanish = merge.load(maps.english_files + maps.parent_files
                         + [plugin_file(name, placed)])
    es = game_records(spanish, [maps.english_state.topics[t].record
                                for t in sorted(maps.erased_topics)])
    src = [str(d) for item in layout.ancestry(maps.parent) for d in layout.plugin_dirs(item.id)]
    spoken = Spoken(src, str(layout.aligned(maps.translation)),
                    registry_pairs(ancestry_registry(maps)) if filters else None,
                    es_files=[es],
                    keywords=markup.keywords(layer, layout) if filters else None,
                    forms=phrase_forms.forms(layer),
                    twins=ancestry_twins(layer, strings) if twins is None else twins,
                    filters=filters)
    return spoken, spanish


def mod_spoken(layer: str, placed: list[Record], strings: Iterable[dict[str, object]],
               maps: "Maps | None" = None) -> ModSpoken:
    """`ModSpoken` of a mod layer whose placed plugin is `placed`
    (tools/mods/generate.py#Generated.placed, from a fresh run) and whose
    resolved strings are `strings` (`Resolved.row`, for `text_moves`);
    `maps` is that run's, shared to skip a second build of them."""
    from tools.mods.renames import Maps  # noqa: E402
    maps = maps or Maps(layout_tree(), layer)
    strings = list(strings)
    links = GameRows(layer, strings, placed)
    rows = links.rows
    spoken, spanish = mod_side(layer, placed, strings, maps, twins=links.twins)
    return ModSpoken(spoken, rows.parent, rows.own, links.path, rows.drops, spanish, rows.hidden)


def mod_check(layer: str, out: str) -> tuple[list[Problem], int]:
    """`mod_problems` written to the report `out`, without those on a row a
    game below needs (`layer_findings`), and the count of the layer's own
    rows."""
    found, manifest, own = mod_problems(layer)
    # Every layer's, a silent one's too: only `descendants` are read, and
    # asking `speaks` again would parse the pin twice.
    write_below(layer, below_of(manifest))
    return report(layer_findings(layer, found, manifest), out), len(own)


def mod_tree(layer: str, loaded_with: bool = False, *,
             below_only: bool = False) -> tuple[Tree, ModGame]:
    """A speaking mod layer's game (`mod_game`) and its spoken lines, each
    with the English the English game with the mod gives it; `loaded_with`
    as `mod_game` takes it."""
    game = mod_game(layer, answers=True, strict=False, loaded_with=loaded_with, place=True)
    tree = load_files_tree(game.aligned, game.src_dirs, game.en_paths, game.en_files,
                           game.es_files, game.registry,
                           GameEnglish(game.en_files, game.pairs), game.twins, game.answers,
                           game.keywords, game.forms,
                           placed=game.placed, respell=True, below_only=below_only)
    missing = [view.where for view in tree.views if view.en_text is None]
    if missing:
        # Each line of the game is the English game's or a copy of one, so
        # a miss is a fault in the lookup, which would mute rule 5 unseen.
        raise ValueError(f"linkmap: {len(missing)} spoken lines of {layer}'s game have no "
                         "English (GameEnglish finds no partner): " + ", ".join(missing[:10]))
    return tree, game


def mod_problems(layer: str, *, below_only: bool = False
                 ) -> tuple[list[Problem], Manifest, list[Row]]:
    """`check` over a mod layer's game (`mod_game`, plan/261126-1044/PO14),
    and the rows of the layer's own file: every spoken line of the Spanish
    game, the parent's included, so a new Spanish id that links in a
    parent's line is a finding, and each line's English as the English
    game with the mod has it (`GameEnglish`), so a new English topic in a
    parent's line is one too. Only the layer's own rows can be stale or
    unreachable: a parent's row is judged by the parent's check, over every
    game that reads it, this one included (`layer_findings`).
    On a draft, a declared link is reachable when it will be once its
    topic's answers have their Spanish (`Tree.waiting`).
    A parent's row comes back as a finding only as a text fault of one of
    this game's lines. A drop row naming no parent link row (a parent's
    prune deleted it) is stale (`ORPHAN`), the game loading without it. A mod whose pin changes
    neither dialogue nor speakers (`speaks`) leaves the parent's game, which
    the parent's run judges, so every own row is stale and no game is
    loaded. With `below_only`, only the manifest is meaningful. Every
    owed English link with an exception is among the possible exceptions
    (`Tree.possible_exceptions`), so rule 5 marks the same rows without
    computing obligations."""
    layout = layout_tree()
    if not speaks(layer):
        rows = read_map(str(layout.place(layer, "links")), layered=True)
        return ([Problem("stale", None, r.topic, "", "", r) for r in rows],
                Manifest(rows), rows)
    # Both models read the same records: each INFO's filters and each
    # script's facts are read once (topic_collisions.py#shared_reads).
    with topic_collisions.shared_reads():
        tree, game = mod_tree(layer, loaded_with=True, below_only=below_only)
        own = {id(row) for row in game.own}
        repeats = {id(row) for row in game.repeats}
        manifest = game.manifest
        # A parent's row is the parent's to judge, but a line of this game that
        # loses the link the row still makes elsewhere is this game's text
        # fault (`text_fault`): the parent's check never sees a line only this
        # game holds. So is a parent's row the layer's own text loses
        # (`own_loss`), though no other line makes the link.
        # A dead marker in a parent's text is the parent's finding, as the
        # parent's rows are; this game's view of it reaches the parent through
        # `Below.markers`.
        found = [p for p in check_views(tree, manifest)
                 if p.problem == DEAD and p.view is not None
                 and engine_fold(p.view.line.id) in game.own_lines
                 or p.problem not in PRUNED and p.problem != DEAD
                 or id(p.row) in own and id(p.row) not in repeats
                 or text_fault(p, manifest, Below())
                 or own_loss(p, game.own_lines)]
        if game.with_game is not None:
            found = with_findings(layer, game, found, manifest, below_only=below_only)
    # An own row that only repeats the parent's row it replaces adds nothing.
    found += [Problem("stale", None, row.topic, "", "repeats the parent's row", row)
              for row in game.repeats]
    found += [Problem("stale", None, row.topic, "", ORPHAN, row) for row in game.orphans]
    return found, manifest, game.own + game.orphans


def with_findings(layer: str, game: ModGame, found: list[Problem], manifest: Manifest,
                  *, below_only: bool = False) -> list[Problem]:
    """`found` with `check_views` over the game with what the layer loads
    after (`WithGame`), where each spoken line and journal entry is the
    last layer's copy: a copy that drops a marker the chain's line carries
    for this layer's topic, or a line naming a topic only that game
    offers, fails here though it passes in its own layer's game. Its
    problems the chain's own game does not report join `found`, named by
    that game; a stale row or dead marker there is no finding, since the
    layers' own games judge those. A spoken line's finding answers to the
    layer's baseline (`WITH`), a journal entry's to the gate. A row of the
    chain that game uses is
    in use: no stale or unreachable finding, and the games above read it
    as needed (`Below`). A row of a layer outside the chain is judged by
    that layer's own game alone, where a row only this game needs is
    stale: such a row belongs in this layer's file, as a child's row does
    under DEC-0814. With `below_only`, that game only marks the rows it
    uses, as `mod_problems` takes it, and adds no finding."""
    assert game.with_game is not None
    other = game.with_game
    tree = load_files_tree(game.aligned, game.src_dirs, game.en_paths, other.en_files,
                           other.es_files, other.registry,
                           GameEnglish(other.en_files, game.pairs), other.twins,
                           keywords=other.keywords, forms=other.forms, placed=other.placed,
                           respell=True, below_only=below_only)

    def key(p: Problem) -> tuple[str, ...]:
        line = p.view.line if p.view is not None else None
        return (p.problem, engine_fold(p.topic),
                *((engine_fold(line.id), engine_fold(line.topic), line.text) if line else ()))

    shown = {key(p) for p in found}
    own = {row_key(row) for row in game.own}
    where = f"in the game with {', '.join(other.others)}: "
    # As in the chain's own game (`mod_problems`), an unreachable row of
    # another layer is that layer's to judge, unless the line's text lost it:
    # the row links on another line of this game, or in the chain's own game
    # while the copy shown is of a layer whose own game lacks the row
    # (`copy_judges`).
    # A row whose line and topic no actor of this game can reach together
    # (`NO_REACH`) owes no link here, as a marker no actor reaches is dead,
    # which only the layers' own games judge (owner 2026-12-15, TOOL-0886).
    problems = check_views(tree, other.manifest, other.text_of, other.others)
    alone = below_of(manifest)
    extra = [Problem(p.problem, p.view, p.topic, p.word, where + p.detail, p.row, p.marker,
                     p.found, p.view is not None and p.view.line.dialogue_type != "Journal")
             for p in ([] if below_only else problems)
             if p.problem not in ("stale", DEAD) and key(p) not in shown
             and p.detail != NO_REACH
             and (p.problem != "unreachable" or p.row is not None and row_key(p.row) in own
                  or text_fault(p, other.manifest, Below())
                  or text_fault(p, other.manifest, alone)
                  and not copy_judges(p, other.text_of))]
    used = needed(other.manifest)
    for row in manifest.rows:
        if row_key(row) in used:
            manifest.use(row)
            if row.kind == LINK:
                manifest.reached.add(id(row))
    # A line of the chain's own game whose text lost the row's link stays a
    # finding: a player without the other layers sees it.
    return [p for p in found if not (p.problem in PRUNED and p.row is not None
                                     and row_key(p.row) in used)
            or text_fault(p, manifest, Below()) or own_loss(p, game.own_lines)] + extra


def copy_judges(problem: Problem, text_of: Mapping[str, str]) -> bool:
    """Whether the layer whose copy of the problem's line a game shows
    (`WithGame.text_of`) has the problem's row in its own game: that
    layer's check judges what its text makes of the row."""
    if problem.view is None or problem.row is None:
        return False
    copy = text_of.get(engine_fold(problem.view.line.id))
    return copy is not None and os.path.realpath(problem.row.path) in {
        os.path.realpath(default_map(item.id)) for item in layout_tree().ancestry(copy)}


# Why a drop row naming no parent link row is stale (`mod_problems`).
ORPHAN = "a drop naming no parent link row"

# The record types whose records can change a game's dialogue or who passes
# a line's or a response's speaker filters (`speaks`).
SPEAKING = ("Dialogue", "DialogueInfo", "Npc", "Creature", "Class", "Faction", "Race",
            "Script", "Cell", "Region", "LeveledCreature")


def speaks(layer: str) -> bool:
    """Whether a mod layer's pin holds a record that can change its game's
    dialogue or speakers (`SPEAKING`): a mod with none plays its parent's
    game, as far as links go."""
    from tools.mods import source as mod_source  # noqa: E402
    return any(key.split(":", 1)[0] in SPEAKING
               for key in mod_source.pin_of(layout_tree(), layer).records)


def mod_learnable(layer: str) -> list[Learn]:
    """`learnable` over a mod layer's game (`mod_game`), its world's
    cells placing the actors (`placements`)."""
    game = mod_game(layer, place=True)
    return learnable(game.aligned, game.src_dirs, game.en_paths, game.en_files,
                     game.es_files, game.registry, game.manifest,
                     es_script_files=game.es_files, keywords=game.keywords,
                     forms=game.forms, placed=game.placed)


# --- command line -------------------------------------------------------------

def needed(manifest: Manifest) -> set[RowKey]:
    """The rows a checked game needs, by (path, line): each link row some
    line makes, and each other row something used."""
    return {row_key(row) for row in manifest.rows
            if id(row) in (manifest.reached if row.kind == LINK else manifest.used)}


def below_of(manifest: Manifest) -> Below:
    """What a checked game makes of the rows (`Below`)."""
    out = Below()
    out.add(manifest)
    return out


# The parts of a `Below`, as its file keeps them.
BELOW_PARTS: tuple[str, ...] = ("needed", "seen", "spoken")
# The part that holds `Below.markers`, keys rather than rows.
MARKERS = "markers"


def write_below(layer: str, below: Below) -> None:
    """Write what the mod layer's game makes of the rows (`Below`) to its
    file and seal the file's record of what the check read
    (tools/build/record.py#seal_check), so a parent's check reads it while
    that record holds (`read_below`, TOOL-0794). A row's path is kept
    relative to the layout's root: a check run works in a copy of the tree
    (tools/checks/runner.py), each run in its own."""
    from tools.build import record  # noqa: E402
    layout = layout_tree()
    path = record.product(layout, layer, record.BELOW)
    path.parent.mkdir(parents=True, exist_ok=True)
    root = str(layout.root) + os.sep
    data: dict[str, object] = {
        part: sorted([p.removeprefix(root), n] for p, n in getattr(below, part))
        for part in BELOW_PARTS}
    data[MARKERS] = sorted(below.markers)
    raw = (json.dumps(data) + "\n").encode("utf-8")
    part = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    part.write_bytes(raw)
    os.replace(part, path)
    record.seal_check(layout, layer, hashlib.sha256(raw).hexdigest())


def read_below(layer: str) -> Below | str:
    """What the mod layer's game makes of the rows, from the file its own
    check wrote (`write_below`), or why that file cannot vouch: it is
    missing, its record is missing, unsealed or no longer holds, or the
    game's own build is stale (tools/mods/generate.py#current)."""
    from tools.build import record  # noqa: E402
    from tools.mods import generate  # noqa: E402
    layout = layout_tree()
    try:
        with record.one_load():
            held = record.sealed(layout, layer, record.BELOW)
            generate.current(layout, layer)
    except record.StaleBuild as error:
        return str(error)
    path = record.product(layout, layer, record.BELOW)
    try:
        raw = path.read_bytes()
    except OSError as error:
        return f"{path} cannot be read: {error}"
    if hashlib.sha256(raw).hexdigest() != (held.get("built") or [None])[0]:
        return f"{path} was rewritten after its record was checked"
    data = json.loads(raw)
    if MARKERS not in data:
        return f"{path} predates the dead-marker rule: it names no live markers"
    root = str(layout.root)
    return Below(**{part: {(os.path.join(root, p), n) for p, n in data[part]}
                    for part in BELOW_PARTS}, markers=set(data[MARKERS]))


def needed_below(layer: str) -> dict[str, Below]:
    """Each game below `layer` (`descendants`) -> what it makes of the
    rows (`Below`): read from the file the game's own check wrote while
    that file's record holds (`read_below`), else computed here, with a
    note on stderr saying why. A game whose build is missing raises
    MissingGame."""
    from tools.build import record  # noqa: E402
    out: dict[str, Below] = {}
    with record.one_load():  # the games share their parents' reads
        for child in descendants(layer):
            found = read_below(child)
            if isinstance(found, Below):
                out[child] = found
                continue
            out[child] = game_below(layer, child)
            print(f"linkmap: computed {child}'s game here: {found}", file=sys.stderr)
    return out


def game_below(layer: str, child: str) -> Below:
    """What `child`'s game makes of the rows (`mod_problems`), computed
    here. A game whose build is missing or stale raises MissingGame,
    naming `layer`, whose check reads it."""
    from tools.mods import generate  # noqa: E402
    from tools.mods.renames import MapError  # noqa: E402
    try:
        _found, manifest, _own = mod_problems(child, below_only=True)
    except (generate.MissingBuild, MapError) as error:
        # A mod ancestor's missing build comes wrapped (`Maps.spanish`).
        missing = error if isinstance(error, generate.MissingBuild) else error.__cause__
        if not isinstance(missing, generate.MissingBuild):
            raise
        # Judging the rows without that game could delete a row it
        # needs (`prune`), so the check stops in one line (TOOL-0798).
        raise MissingGame(
            f"{layer}'s check reads {child}'s game, whose build is missing or stale "
            f"({missing}); run `just build-records {child}` first") from error
    return below_of(manifest)


def below_main(layer: str) -> int:
    """Make the mod layer's `BELOW` file vouch (`read_below`): keep it
    when its record holds, else compute the game and write it
    (`write_below`). A translation layer's check run starts one such job per
    game outside its set, all at once, and its `linkmap` reads their files
    (tools/checks/runner.py#below_jobs, TOOL-0836). The job judges nothing,
    so a game it cannot load ends it with a note: the reading check stops
    on that game itself (`needed_below`)."""
    from tools.build import record  # noqa: E402
    with record.one_load():
        found = read_below(layer)
        if isinstance(found, Below):
            print(f"linkmap-below: {layer}'s file holds")
            return 0
        try:
            below = game_below(layer, layer)
        except MissingGame as error:
            print(f"linkmap-below: {layer}'s game cannot load ({error.__cause__}); "
                  "a check that reads it stops on it")
            return 0
    write_below(layer, below)
    print(f"linkmap-below: wrote {layer}'s game, as its file could not vouch: {found}")
    return 0


def merged_below(below: dict[str, Below]) -> Below:
    out = Below()
    for each in below.values():
        out.needed |= each.needed
        out.seen |= each.seen
        out.spoken |= each.spoken
        out.markers |= each.markers
    return out


def layer_findings(layer: str, problems: list[Problem], manifest: Manifest
                   ) -> list[Problem]:
    """A layer check's problems without those on a row a game that reads
    it needs (`needless`): the rule `prune` deletes by, so the check fails
    on the rows prune would delete. A line whose text loses a link its row
    declares stays a finding while another line still makes the link
    (`text_fault`): prune keeps that row, and the text needs the fix. The
    rows no modelled actor can judge (`unjudged`) are counted apart, on
    stderr. A dead marker stays a finding only while no game below that
    shows its text links it (`Below.markers`), as a row stays one only
    while no game below needs it."""
    if not any(p.problem in PRUNED or p.problem == DEAD for p in problems):
        return problems
    below = merged_below(needed_below(layer))
    problems = [p for p in problems if p.problem != DEAD or p.marker not in below.markers]
    rows = {id(p.row): p.row for p in problems
            if p.problem in PRUNED and p.row is not None
            and unjudged(p.row, manifest, below)}
    if rows:
        print(f"linkmap: {len(rows)} rows unjudged: no actor of any modelled game can "
              "say their lines (DEC-0743)", file=sys.stderr)
    return [p for p in problems if p.problem not in PRUNED or needless(p, manifest, below)
            or text_fault(p, manifest, below)]


def text_fault(problem: Problem, manifest: Manifest, below: Below) -> bool:
    """Whether an unreachable problem is a line's text, not its speaker
    (`why_unreachable` gives none of `SPEAKER_FAULTS`), on a row a line of this
    game or a game below still links: a sex copy or twin that lost the
    keyword its male line keeps."""
    row = problem.row
    return (problem.problem == "unreachable" and problem.detail not in SPEAKER_FAULTS
            and row is not None
            and (id(row) in manifest.reached or row_key(row) in below.needed))


def own_loss(problem: Problem, own_lines: set[str]) -> bool:
    """Whether an unreachable problem is a line's text, not its speaker
    (`SPEAKER_FAULTS`), on a line whose text the layer writes itself
    (`ModGame.own_lines`): the layer's text lost a parent's row that the
    parent's check judges only on the parent's own text."""
    return (problem.problem == "unreachable" and problem.detail not in SPEAKER_FAULTS
            and problem.row is not None and problem.view is not None
            and engine_fold(problem.view.line.id) in own_lines)


def descendants(layer: str) -> list[str]:
    """The mod layers whose game reads `layer`'s rows, nearest first: every
    layer below it whose pin can change dialogue or speakers (`speaks`; a
    mod with none plays its parent's game)."""
    layout = layout_tree()
    out: list[str] = []
    for item in layout.layers.values():
        chain = [a.id for a in layout.ancestry(item.id)]
        if item.id == layer or layer not in chain or item.mod is None:
            continue
        if speaks(item.id):
            out.append(item.id)
    return sorted(out, key=lambda name: len(layout.ancestry(name)))


def map_refused(layer: str, is_mod: bool, map_path: str) -> bool:
    """Whether check and prune refuse `map_path`, saying so: a mod's game,
    and each game below a layer, read the layer's own links.tsv
    (`mod_problems`, `needed_below`), so another file's rows would be
    judged on that file's evidence."""
    if os.path.realpath(map_path) == os.path.realpath(default_map(layer)):
        return False
    if not is_mod and not descendants(layer):
        return False
    print(f"linkmap: --map must be {layer}'s own links.tsv: its games read that file",
          file=sys.stderr)
    return True


def prune_main(layer: str, is_mod: bool, map_path: str, aligned: str, src: list[str],
               en: list[str], registry: "Registry | None", log: str | None) -> int:
    """`prune` of one layer: the rows its check proves needless
    (`prunable`) that no game below it needs either (`descendants`,
    `needed`): a child game reads the parent's rows and can make a link the
    parent's game cannot. A mod layer's drop rows naming a deleted parent
    row are stale (`mod_problems`), so they go too. Prints the deleted rows
    by kind and every unreachable or stale problem left."""
    pruned: list[Pruned] = []
    if map_refused(layer, is_mod, map_path):
        return 2
    if is_mod:
        problems, manifest, own = mod_problems(layer)
    else:
        manifest = Manifest(read_map(map_path))
        problems = check_views(load_tree(aligned, src, en, registry), manifest)
        own = manifest.rows
    below = needed_below(layer)
    alone, _left = prunable(problems, manifest, own)
    kept: dict[str, int] = {}
    for child, theirs in below.items():
        still = [p for p in alone if row_key(p.row) in theirs.needed]
        if still:
            kept[child] = len(still)
            print(f"linkmap prune: {len(still)} rows kept: {child}'s game needs them",
                  file=sys.stderr)
    everything = merged_below(below)
    picked, left = prunable(problems, manifest, own, everything)
    mine = {id(row) for row in own}
    unjudged_rows = {id(p.row) for p in problems
                     if p.problem in PRUNED and p.row is not None and id(p.row) in mine
                     and unjudged(p.row, manifest, everything)}
    if unjudged_rows:
        print(f"linkmap prune: {len(unjudged_rows)} rows kept: unjudged, no actor of any "
              "modelled game can say their lines (DEC-0743)", file=sys.stderr)
    delete_rows(map_path, [p.row for p in picked])
    pruned += picked
    if log:
        write_pruned(log, layer, pruned)
    kinds: dict[str, int] = {}
    for p in pruned:
        kinds[p.row.kind] = kinds.get(p.row.kind, 0) + 1
    shown: set[str] = set()
    for problem in left:
        if problem.message() not in shown:
            shown.add(problem.message())
            print("linkmap prune: left " + problem.message().removeprefix("linkmap: "))
    print(f"linkmap prune: {len(pruned)} rows deleted from {map_path} ("
          + ", ".join(f"{n} {k}" for k, n in sorted(kinds.items())) + f"); "
          f"{sum(kept.values())} kept for a game below; {len(shown)} "
          "unreachable or stale problems left", file=sys.stderr)
    return 0


# --- counts: write the lines' marker counts (rule M) ----------------------------

@dataclass
class CountFixes:
    """What `count_fixes` changes in a layer's own file."""
    counts: dict[tuple[str, str, str, str, str], str]   # own row key -> new count
    added: list[Row]                                    # own rows for lines reading another's
    clashes: list[str]                                  # lines of one row that disagree


def count_fixes(tree: Tree, manifest: Manifest, own_path: str) -> CountFixes:
    """The counts that make every live line of the game hold as many
    markers of each declared topic as its row says (rule M), the tree's
    markers taken as right, on the lines rule M judges. The row's own line
    sets its count: an own row takes it from the line's text, linked or not
    (a game below may link it); a parent's row gets an own row of its key,
    which replaces it (`layer_rows`), only where the line links. A line that reads another line's row (a sex copy, a
    twin) and differs from it gets an own row with the row's note. Lines of
    one id that disagree on one row (plugin copies, a reused id under one
    row) are listed in `clashes` and left to a hand edit."""
    real = os.path.realpath(own_path)
    reads: dict[int, tuple[Row, list[tuple[View, int]]]] = {}
    for view in tree.views:
        line = view.line
        if not line.live:
            continue
        intent: dict[str, Row] = {}
        for row in manifest.for_line(line.id, line.topic, view.sibling):
            if row.kind == LINK:
                intent.setdefault(engine_fold(row.topic), row)
        if not intent:
            continue
        counts = marker_counts(tree.spanish, line.text)
        own = engine_fold(line.topic) if line.dialogue_type == "Topic" else ""
        for topic, row in intent.items():
            # A line of the row's own id in the row's own file sets its
            # count from its text, linked or not, so the row holds where a
            # game below links it; any other line only where it links.
            mine = (engine_fold(line.id) == engine_fold(row.id)
                    and os.path.realpath(row.path or own_path) == real)
            if counts[topic] and topic != own and (
                    mine or tree.links(view, topic, free=False)):
                reads.setdefault(id(row), (row, []))[1].append((view, counts[topic]))
    fixes = CountFixes({}, [], [])
    added: dict[tuple[str, str, str, str, str], Row] = {}
    for row, seen in reads.values():
        mine = {n for view, n in seen if engine_fold(view.line.id) == engine_fold(row.id)}
        if len(mine) > 1:
            fixes.clashes.append(f"{row.shown()}: its lines hold " + ", ".join(
                str(n) for n in sorted(mine)) + " markers")
            continue
        n = mine.pop() if mine else row.n
        if n != row.n:
            if row.path == real:
                fixes.counts[row.key()] = count_field(n)
            else:
                fixed = Row(LINK, row.id, row.dialogue, row.topic, count_field(n), row.note)
                added[fixed.key()] = fixed
        for view, found in seen:
            if found == n or engine_fold(view.line.id) == engine_fold(row.id):
                continue
            fixed = Row(LINK, view.line.id, view.dialogue, row.topic, count_field(found),
                        row.note)
            if added.get(fixed.key(), fixed).count != fixed.count:
                fixes.clashes.append(f"{fixed.shown()}: its lines disagree")
                continue
            added[fixed.key()] = fixed
    fixes.added = list(added.values())
    return fixes


def counts_main(layer: str, is_mod: bool, map_path: str, aligned: str, src: list[str],
                en: list[str], registry: "Registry | None") -> int:
    """`counts` of one layer: `count_fixes` written into its own file. The
    migration's one-off, while post-flip-links still held the counts, and
    a fixer after a hand edit; never the answer to a batch's count, which
    its `links_new` declares."""
    if map_refused(layer, is_mod, map_path):
        return 2
    if is_mod:
        if not speaks(layer):
            print(f"linkmap counts: {layer} speaks no dialogue; nothing to count",
                  file=sys.stderr)
            return 0
        tree, game = mod_tree(layer)
        manifest = game.manifest
    else:
        manifest = Manifest(read_map(map_path))
        tree = load_tree(aligned, src, en, registry)
    fixes = count_fixes(tree, manifest, map_path)
    rows = read_map(map_path, layered=is_mod)
    for row in rows:
        row.count = fixes.counts.get(row.key(), row.count)
    have = {row.key() for row in rows}
    clash = [row for row in fixes.added if row.key() in have]
    for row in clash:
        fixes.clashes.append(f"{row.shown()}: the file already holds its key")
    new = [row for row in fixes.added if row.key() not in have]
    if fixes.counts or new:
        write_map(map_path, rows + new, layered=is_mod)
    for message in fixes.clashes:
        print(f"linkmap counts: clash {message}")
    print(f"linkmap counts: {len(fixes.counts)} rows recounted, "
          f"{len(fixes.added) - len(clash)} rows added, {len(fixes.clashes)} clashes "
          f"-> {map_path}", file=sys.stderr)
    return 1 if fixes.clashes else 0


class MissingGame(Exception):
    """A game below the checked layer whose build is missing, which the
    check must read (`needed_below`): `main` says so in one line."""


# --- the dead-marker baseline -------------------------------------------------

# A spoken line's finding in the game with what the layer loads after
# (`Problem.spoken_with`), held by identity from when that walk came in.
WITH = "with-spoken"
# The findings a layer's baseline holds by identity: the dead markers
# (rule 6) the rule found when it came in, and the `WITH` findings. A
# draft's not-carried rows and lost topics are counts its ratchet holds at
# 0, as a live layer's gate does (TOOL-0835).
BASELINE_KINDS = (DEAD, WITH)
# The identity, then a free `note` the identity leaves out.
BASELINE_COLUMNS = ("kind", "id", "dialogue", "topic", "speaker", "note")


def dead_identity(problem: Problem) -> tuple[str, ...]:
    """A dead marker as the baseline names it: its line, the line's topic,
    the marker as written and which of its line's markers of that form it
    is, counted from 1 in the speaker column, so a second dead `@bebida#`
    on a line is a new finding."""
    assert problem.view is not None
    line = problem.view.line
    beg = int(problem.marker.rsplit(":", 1)[1])
    nth = sum(1 for at, _end, form in markers.explicit(line.text)
              if form == problem.word and at <= beg)
    return (DEAD, line.id, line.topic, f"@{problem.word}#", str(nth))


def with_identity(problem: Problem) -> tuple[str, ...]:
    """A `WITH` finding as the baseline names it: its line, the line's
    topic, the topic and word it names, and the problem in the speaker
    column."""
    assert problem.view is not None
    line = problem.view.line
    word = f' "{problem.word}"' if problem.word else ""
    return (WITH, line.id, line.topic, problem.topic + word, problem.problem)


def held_identity(problem: Problem) -> tuple[str, ...]:
    """The baseline identity of a finding the baseline holds."""
    return dead_identity(problem) if problem.problem == DEAD else with_identity(problem)


def read_baseline(path: Path) -> set[tuple[str, ...]]:
    """A layer's baseline rows; a missing file holds none."""
    out: set[tuple[str, ...]] = set()
    if not path.exists():
        return out
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        fields = tuple(line.split("\t"))
        if len(fields) != len(BASELINE_COLUMNS) or fields[0] not in BASELINE_KINDS:
            raise ValueError(f"{path}:{number}: need " + "<TAB>".join(BASELINE_COLUMNS)
                             + f", kind one of {', '.join(BASELINE_KINDS)}")
        out.add(fields[:-1])
    return out


# Every row's reason (tools/tree/reasons.py): why the finding may stand.
BASELINE_NOTES = {
    DEAD: ("a marker dead in every game when the dead-marker rule came in "
           "(owner, 2026-12-12): strip it, or let a game link it"),
    WITH: ("a spoken line's finding in the game with what the layer loads after "
           "when that walk came in: mark the line, or give the layer a row"),
}
BASELINE_HEAD = [
    "# A layer's linkmap baseline (docs/links.md#the-dead-marker-baseline): the",
    "# dead markers and with-spoken findings its linkmap may report, by identity.",
    "# `python3 -m tools.links.linkmap check --layer L --baseline` rewrites it",
    "# from the run.",
    "# " + "\t".join(BASELINE_COLUMNS)]


def write_baseline(path: Path, found: set[tuple[str, ...]]) -> None:
    """Replace the baseline's rows by `found`. A baseline left with no row
    is deleted."""
    if not found:
        path.unlink(missing_ok=True)
        return
    lines = BASELINE_HEAD + ["\t".join(row + (BASELINE_NOTES[row[0]],))
                             for row in sorted(found)]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def baseline_report(layer: str, found: set[tuple[str, ...]], write: bool) -> int:
    """Compare a layer's dead markers and `WITH` findings with its baseline
    by identity and print `linkmap-dead: N new, M gone`: a new one is a
    loss, a gone one a
    repair the baseline must record, so a repair cannot hide a loss in a
    count (owner, 2026-12-11). A draft's ratchet holds both at 0, and the
    gate does on any other layer. `write` records the run first. Returns
    N + M."""
    path = layout_tree().place(layer, "links-baseline")
    if write:
        write_baseline(path, found)
    held = read_baseline(path)
    new, gone = sorted(found - held), sorted(held - found)
    for row in new:
        print(f"linkmap: new {row[0]} outside the baseline: "
              + " ".join(part for part in row[1:] if part))
    for row in gone:
        print(f"linkmap: baseline {row[0]} the run no longer reports: "
              + " ".join(part for part in row[1:] if part))
    kinds = ", ".join(f"{sum(1 for row in held if row[0] == kind)} {kind}"
                      for kind in BASELINE_KINDS)
    print(f"linkmap-dead: {len(new)} new, {len(gone)} gone ({kinds} rows) "
          f"-> {path}", file=sys.stderr)
    return len(new) + len(gone)


def main(argv: list[str]) -> int:
    from tools.mods import generate  # noqa: E402
    from tools.mods.renames import MapError  # noqa: E402
    try:
        return run_main(argv)
    except MissingGame as error:
        print(f"linkmap: {error}", file=sys.stderr)
        return 2
    except (generate.GenerateError, MapError) as error:
        # A stale build, the layer's or a mod ancestor's (`Maps.spanish`
        # wraps it), ends the check in one line (generate.py#current).
        stale = error if isinstance(error, generate.StaleBuild) else error.__cause__
        if not isinstance(stale, generate.StaleBuild):
            raise
        print(f"linkmap: {stale}", file=sys.stderr)
        return 2


def run_main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("command", choices=("seed", "check", "learnable", "prune", "counts",
                                       "below"))
    p.add_argument("--layer", help="the layer (default: the root layer)")
    p.add_argument("--map", help="the manifest (default: the layer's)")
    p.add_argument("--aligned")
    p.add_argument("--src", nargs="+", default=None, help="Spanish plugin dirs")
    p.add_argument("--en", nargs="+", help="English master JSON")
    p.add_argument("--out", default=None, help="TSV report")
    p.add_argument("--baseline", action="store_true",
                   help="check: record the run's dead markers as the layer's baseline")
    p.add_argument("--log", default=None,
                   help="prune: a TSV the deleted rows are appended to")
    args = p.parse_args(argv)
    layout = layout_tree()
    layer = layout.layer(args.layer).id
    args.map = args.map or default_map(layer)
    args.aligned = args.aligned or str(layout.aligned(layer))
    args.en = args.en or [str(layout.english(m)) for m in layout.masters(layer)]
    src = args.src or [str(d) for item in layout.ancestry(layer)
                       for d in layout.plugin_dirs(item.id)]
    reports = str(layout.tmp(layer) / "linkmap")
    registry = align.read_topics(layout.place(layer, "topics"))
    is_mod = layout.layer(layer).mod is not None
    if args.command == "below":
        if not is_mod:
            print(f"linkmap: {layer} is no mod layer, so no game below another",
                  file=sys.stderr)
            return 2
        return below_main(layer)
    if args.command == "prune":
        return prune_main(layer, is_mod, args.map, args.aligned, src, args.en, registry,
                          args.log)
    if args.command == "counts":
        return counts_main(layer, is_mod, args.map, args.aligned, src, args.en, registry)

    if is_mod and args.command == "seed":
        print(f"linkmap: {layer} is a mod layer, which has no `seed`: a batch writes its "
              "rows (tools/mods/batch.py#links_of), and `check` says which it lacks",
              file=sys.stderr)
        return 2

    if args.command == "seed":
        existing = read_map(args.map)
        tree = load_tree(args.aligned, src, args.en, registry)
        rows, stats = seed(tree, existing)
        write_map(args.map, rows)
        kinds = ", ".join(f"{stats.rows.get(k, 0)} {k} ({stats.noted.get(k, 0)} noted)"
                          for k in KINDS)
        print(f"linkmap seed: {stats.lines_with_links} lines with links "
              f"({stats.views_with_links} plugin copies, {stats.unaligned_views} "
              f"copies without English); {kinds}; "
              f"{stats.kept_notes} notes kept -> {args.map}", file=sys.stderr)
        return 0

    if args.command == "check":
        out = args.out or os.path.join(reports, "check.tsv")
        if map_refused(layer, is_mod, args.map):
            return 2
        if is_mod:
            problems, rows = mod_check(layer, out)
        else:
            problems, _tree, manifest = run_check(args.aligned, src, args.en,
                                                  args.map, out, registry, layer)
            rows = len(manifest.rows)
            if (layer == layout.root_id and args.map == default_map(layer)
                    and Path(args.map).read_bytes() != map_text(manifest.rows).encode("utf-8")):
                print(f"linkmap: {args.map} differs from write_map format or row order",
                      file=sys.stderr)
                return 1
        # Dead markers and `WITH` findings answer to the baseline alone
        # (`baseline_report`).
        dead = [p for p in problems if p.problem == DEAD or p.spoken_with]
        problems = [p for p in problems if p.problem != DEAD and not p.spoken_with]
        for prob in problems:
            print(prob.message())
        counts = {k: sum(1 for x in problems if x.problem == k) for k in PROBLEMS}
        print("linkmap: " + ", ".join(f"{n} {k}" for k, n in counts.items())
              + f" ({rows} rows) -> {out}", file=sys.stderr)
        # A finding outside the baseline prints in full too, with its
        # topic and place; `--baseline` takes every one in.
        held = set() if args.baseline else read_baseline(layout.place(layer, "links-baseline"))
        for prob in dead:
            if not args.baseline and held_identity(prob) not in held:
                print(prob.message())
        changed = baseline_report(layer, {held_identity(p) for p in dead}, args.baseline)
        return 1 if problems or changed else 0

    out = args.out or os.path.join(reports, "learnable.tsv")
    if is_mod:
        result = mod_learnable(layer)
    else:
        manifest = Manifest(read_map(args.map))
        # Read once: the tree and the learn paths walk the same records.
        masters = master_files(args.en)
        loaded = dict(zip(args.en, masters, strict=True))
        en_files = [f.records for f in masters]
        es_files = list(align.json_files(topic_graph.actor_files(src)
                                         + topic_graph.spanish_dialogue_files(src)))
        result = learnable(args.aligned, src, args.en, en_files, es_files, registry,
                           manifest, keywords=markup.keywords_for_dirs(src, loaded),
                           placed=placements(masters))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\t".join(LEARN_COLUMNS) + "\n")
        for item in result:
            f.write("\t".join(item.fields()) + "\n")
    for item in result:
        if item.status != "ok":
            print(item.message())
    counts: dict[str, int] = {}
    for item in result:
        counts[item.status] = counts.get(item.status, 0) + 1
    topics = sum(1 for item in result if item.status != "dead-addtopic")
    print("linkmap-learnable: " + ", ".join(f"{counts.get(k, 0)} {k}"
                                            for k in LEARN_STATUSES)
          + f" ({topics} English-learnable topics) -> {out}", file=sys.stderr)
    return 1 if any(counts.get(k, 0) for k in LEARN_FAILS) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
