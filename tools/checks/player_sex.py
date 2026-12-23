#!/usr/bin/env python3
"""Lines split by player sex: the pair table, its gate, and the tools around it.

Usage:
    python3 -m tools.checks.player_sex check [--layer <id>]
    python3 -m tools.checks.player_sex sync  [--layer <id>] [<id>...] [--ids-file <path>] [--dry-run]
                                             [--drafts]
    python3 -m tools.checks.player_sex unsplit [--layer <id>] [<id>...] [--ids-file <path>] [--dry-run]
    python3 -m tools.checks.player_sex split [--layer <id>] <in.tsv> [--dry-run]
                                             [--allow-protected <id>]...
    python3 -m tools.checks.player_sex reslot [--layer <id>] [<id>...] [--ids-file <path>]
                                              [--dry-run] [--allow-protected <id>]...

DEC-0388 splits a Topic, Greeting, Persuasion or Voice line that
genders the player into two stored lines. The male line M keeps its id and
gains a last filter `PcSex Equal 0`, in the highest slot its other filters
leave free (align.free_slot); its female twin F has the id M + "F"
(align.twin_id), the same filter set to 1, and follows M directly, with
`prev_id` M (placement P2 of docs/plans/20261015-player-sex-split-design.md
section 5). Everything else that decides when and how the line fires is the
same in both, and so is the result script but for its shown literals
(align.player_sex_copy_of).

The layer's `player-sex-pairs` table (tools/layout.py) lists every pair:
plugin (the plugin directory), male_id, dialogue (the topic, only for an
INFO id Bethesda reused in two topics; empty otherwise; `rename_topic.py`
renames it), male and female (the hashes each half was accepted
with, `male_hash`, `female_hash`), state, note. Its own reader: the dialogue
column may be empty. The state is `draft` from `split` until `sync` accepts
the pair, then `accepted`: a run commits its draft twins before the writers
review them, and many drafts still say what the male line says.
The state is a column of its own, not a note or a sentinel hash: the note
carries the "identical:" excuse, and a draft needs its hashes, since an
edit to one half during a run is still a half that moved (`changed`).

`check` is the gate. It reports, one line each:
  missing     a row whose male line is not in its plugin, or is in two
              topics while the row names none;
  kind        a pair in a Journal topic (no filter is evaluated there);
  twin        a row whose male line is not followed by its twin;
  filters     the halves' last filters are not PcSex 0 and 1, the line has
              more filters than the six slots (the Construction Set's
              limit), the male line tests PcSex elsewhere too, or the
              twin's other filters or its PcSex slot differ;
  slot        two filters of the line share a slot index (split lines
              only: no unsplit line shares one, so the layer needs no
              slot check of its own);
  fields      the halves differ in speaker, data, sound, flags or result
              script beyond its shown literals; a voiced twin may sit on
              its own sound path instead (align.twin_sound, DEC-0399(3));
  race        the twin puts an article or adjective on %PCRace ("una
              %PCRace", "%PCRace lista"): a race name prints in its one
              masculine form, so nothing agrees across it (DEC-0398(1),
              `race_agreement`);
  article     the twin made a word feminine but kept the masculine
              determiner the male line has before it ("a un asesina" for
              "a un asesino"; `article_agreement`);
  order      the chain is broken: F.prev_id is not M, M.next_id is not F,
              another line of M's topic names M as its prev_id, a line
              whose prev_id is F sits before F in the file (placed_before),
              or a later plugin would reorder the pair (later_conflicts:
              in a renamed topic, a later line must name F, not M);
  changed     a half's text, script, filters or place changed since the
              pair was last accepted; the message names the half that moved,
              so an edit to M that F did not follow is caught;
  identical   an accepted pair whose twin says what its male line says
              (text and result script, `identical`), unless the note starts
              "identical:" and says why; or a note that starts so on a pair
              that differs. A draft is exempt until its sync;
  reworded    an accepted pair whose twin says more or less than its male
              line beyond the words that follow her sex: other %PC tags,
              another number of sentences, or words added or dropped
              (`divergence`), unless the note starts "reworded:" and says
              why; or a note that starts so on a pair that no longer
              drifts. On a mod layer the excuse of a pair it splits itself
              is the twin's store `_note`, ours or that of the donor layer
              whose text the twin takes, and a donor split carries its
              donor row's (`mod_pairs`);
  unlisted    a female twin (an id ending in "F") no row names;
  duplicate   two rows for one line.
Summary:
    player-sex: N problems, P pairs
Exit 1 on any problem.

On a mod layer `check` judges the parent's pairs whose male line the
layer's plugin writes, as the engine holds them after the plugin loads
(`mod_pairs`). `unsplit` there undoes the lines the layer splits itself
(`mod_unsplit_rows`); no other command applies.

No word list says how a twin words her sex, as the `twins-sex-words` list
does for speaker-sex halves (tools/checks/twin_drift.py): no list predicts
a twin's free wording. `reworded` only bounds how far it may stray, and
counts a `twins-sex-words` row as gendered.

`sync` accepts the pairs as they stand: it rewrites the hashes of every row
(or of the rows the ids given name) whose pair has no problem but `changed`,
marks it accepted, and refuses the others and any id given that names no
row. `--drafts` takes only the draft rows among them, and the accepted
rows whose two halves both moved and are both named, and skips an id that
names none: `just run finish --apply` syncs a run's drafts and the pairs
it edited whole so before its check set (tools/runs/run_loop.py).
`--dry-run` reports the same and writes nothing.

The chain is the prev_id links, not the order of the file, and a prev_id may
name a line of another plugin; `split` and `unsplit` change only the links
of the male line's own topic file (make_pair), but in a renamed topic, one
no English master holds (`renamed_topics`), where they also relink a later
plugin's line that follows the male line (`relinked`).

An id given to `sync` or `unsplit` is a male id or its twin's, and may name
its topic as `<id>@<topic>`, for an INFO id two rows name (`select`).

`unsplit` undoes the pairs of the ids given: it
deletes the twin, drops the male line's last `PcSex` slot (align.unsplit),
points the lines that followed the twin back at the male line, and deletes
the row.
The male line comes back as it was before `split`. It prints the explicit
link forms the deleted twin carried; `python3 -m tools.links.phrase_forms
check` then names the rows no other line uses. A voiced twin's own clip
(the male clip path plus "F", align.twin_sound_path) has no line left to
play it, so `unsplit` deletes it as `python3 -m tools.voice.clips drop`
does, provenance entry included, and says so; a clip another twin still
plays stays, and the output names that twin.

On a mod layer, the build makes each pair from the line's `split` row
(tools/mods/overrides.py), so `unsplit` deletes that row and the twin's
record in the layer's store (tools/mods/store.py), and the next build emits
the line whole. A line split by the parent, or as its donors are, has no
such row and is refused.

Both take the ids as arguments or from `--ids-file` (one id per line; blank
lines and "#" comments are skipped). An id given twice counts once: a
run's list names a line once per item of it (tools/runs/run_loop.py).

`reslot` moves the PcSex filter of a pair whose slot another filter of the
line uses to a free slot, on both halves (`reslot`); a row whose hash was
current gets the new one. Every row, or the ids given.

`split` reads plugin, male_id, dialogue, text (the twin's text, escaped as
aligned.tsv escapes it; empty or absent, the twin starts as the male
line's text, which the writers then change), an optional note, and an
optional eighth column `script` (SPLIT_COLUMNS): the twin's result script,
escaped the same way, when a Choice label changes; empty, the twin copies
the male line's. So the first three columns of the scan's candidate list
(tools/checks/player_sex_scan.py) are a `split` input as they stand. A
script that differs beyond its shown literals is refused. It makes each
pair in the plugins (the male filter, the twin, the chain) and adds its
table row with fresh hashes, as a draft. A twin text that agrees with
%PCRace is refused, since the gate's `race` rule would fail it; a male
text that does needs a provisional reword in the text column (DEC-0398(1)).
A line of the file whose prev_id is the
male line now follows the twin; when it is itself the male line of a pair
whose recorded hash was current, `split` records the new hash, since only
its place moved (`current_rows`); `unsplit` does the same for the lines it
points back at the male line. `split` refuses a male line such a line sits
before in the file (`placed_before`), and the whole list with it. It also
refuses a male line the layer's `variety-keep` or `spell-nofix` list names,
since no script rewrites such a record, unless `--allow-protected <id>`
names it: an owner-approved split, one id at a time. Its twin is covered by
the male line's row (`tools/tree/align.py#listed_key`).
"""

from __future__ import annotations

import argparse
import copy
import difflib
import hashlib
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict
from collections.abc import Collection, Container, Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tools.layout import tree
from tools.tree import align, markers
from tools.tree.fold import engine_fold
from tools.tree.literals import sub_script_literals

if TYPE_CHECKING:
    from tools.mods.renames import Maps
    from tools.voice import clips
    from tools.voice.ui import audio, store

Record = dict[str, Any]

COLUMNS: tuple[str, ...] = ("plugin", "male_id", "dialogue", "male", "female", "state", "note")
DRAFT, ACCEPTED = "draft", "accepted"
# The category of the scan's batch-extract rows
# (tools/checks/player_sex_scan.py#report_rows), which `batch extract` knows.
REPORT_CATEGORY = "player-sex"
STATES: tuple[str, ...] = (DRAFT, ACCEPTED)
# A note that starts so excuses an accepted twin that says what its male line
# says; the rest of the note says why.
IDENTICAL_NOTE = "identical:"
# The dialogue kinds a line may be split in: the window's spoken kinds and
# the Voice barks (DEC-0388(1), (3)). A journal stage is the first info
# of its index, with no filter evaluated, so it cannot be split.
SPLIT_KINDS: frozenset[str] = frozenset({"Topic", "Greeting", "Persuasion", "Voice"})
# The Construction Set writes a filter slot as one digit and offers six.
MAX_FILTERS = align.FILTER_SLOTS
SHARED_FIELDS: tuple[str, ...] = align.SIG_FIELDS + ("data", "sound_path", "flags")
HASH_LENGTH = 12


@dataclass
class PairRow:
    """One row of the pair table."""
    plugin: str
    male_id: str
    dialogue: str
    male: str
    female: str
    state: str
    note: str
    line: int = 0

    def where(self) -> str:
        return f"player-sex-pairs.tsv:{self.line}" if self.line else "new row"

    def shown(self) -> str:
        return f"{self.plugin} {self.male_id}" + (f"@{self.dialogue}" if self.dialogue else "")

    def fields(self) -> list[str]:
        return [self.plugin, self.male_id, self.dialogue, self.male, self.female, self.state,
                self.note]


@dataclass
class Table:
    """The pair table: its comment lines (header included) and rows."""
    path: str
    head: list[str]
    rows: list[PairRow]


HEAD = [
    "# Lines split by player sex (DEC-0388), read by tools/checks/player_sex.py.",
    "# plugin: the plugin directory; male_id: the male line, whose female twin is",
    "# male_id + \"F\"; dialogue: the topic, only for an INFO id reused in two",
    "# topics; male, female: the hashes each half was accepted with (`sync`).",
    "# A half that changes fails the gate until the other follows and `sync` runs.",
    "# state: draft from `split` until `sync` accepts the pair, then accepted. An",
    "# accepted twin may not say what its male line says, unless the note starts",
    "# \"identical:\" and says why.",
    "# " + "\t".join(COLUMNS),
]


def read_table(path: str) -> Table:
    """The pair table; a missing file has no rows."""
    if not os.path.exists(path):
        return Table(path, list(HEAD), [])
    head: list[str] = []
    rows: list[PairRow] = []
    header = False
    with open(path, encoding="utf-8") as stream:
        for number, raw in enumerate(stream, 1):
            body = raw.rstrip("\n")
            if not body.strip():
                continue
            if body.lstrip().startswith("#"):
                head.append(body)
                named = tuple(p.strip() for p in body.lstrip().lstrip("#").split("\t"))
                header = header or named == COLUMNS
                continue
            parts = [p.strip() for p in body.split("\t")]
            if len(parts) != len(COLUMNS):
                raise ValueError(f"{path}:{number}: need " + "<TAB>".join(COLUMNS))
            for name, value in zip(COLUMNS, parts):
                if not value and name != "dialogue":
                    raise ValueError(f"{path}:{number}: {name} is required")
            if parts[COLUMNS.index("state")] not in STATES:
                raise ValueError(f"{path}:{number}: state must be one of " + ", ".join(STATES))
            rows.append(PairRow(*parts, line=number))
    if not header:
        raise ValueError(f"{path}: no `# " + "<TAB>".join(COLUMNS) + "` header line")
    return Table(path, head, rows)


def write_table(table: Table) -> None:
    lines = table.head + ["\t".join(row.fields()) for row in table.rows]
    Path(table.path).write_text("\n".join(lines) + "\n", encoding="utf-8")


# --- the halves ---------------------------------------------------------------

def digest(value: Any) -> str:
    data = json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()[:HASH_LENGTH]


def male_hash(rec: Record, topic: str) -> str:
    """What a female twin follows in its male line: the text, the result
    script, every filter and condition, and its place (topic and prev_id)."""
    return digest([topic.lower(), rec.get("prev_id") or "", rec.get("text") or "",
                   rec.get("script_text") or "", rec.get("filters") or []]
                  + [rec.get(f) for f in SHARED_FIELDS])


def female_hash(rec: Record) -> str:
    """What a female twin says: its text and its result script."""
    return digest([rec.get("text") or "", rec.get("script_text") or ""])


@dataclass
class Located:
    """One live DialogueInfo of a plugin directory, where it sits."""
    plugin: str
    topic: str
    kind: str
    path: str
    records: list[Record]
    pos: int

    @property
    def rec(self) -> Record:
        return self.records[self.pos]

    def after(self, steps: int = 1) -> Record | None:
        n = self.pos + steps
        if n < len(self.records) and self.records[n].get("type") == "DialogueInfo":
            return self.records[n]
        return None


@dataclass
class Index:
    """The layer's own dialogue, by plugin and lowercased INFO id, with its
    plugins in load order."""
    infos: dict[tuple[str, str], list[Located]] = field(default_factory=lambda: defaultdict(list))
    files: dict[str, list[Record]] = field(default_factory=dict)
    plugins: list[str] = field(default_factory=list)
    # (plugin, lowercased topic) -> (path, position of its Dialogue record)
    topics: dict[tuple[str, str], tuple[str, int]] = field(default_factory=dict)
    # The lowercased topic ids no English master holds (`renamed_topics`).
    renamed: set[str] = field(default_factory=set)

    def is_renamed(self, topic: str) -> bool:
        return topic.lower() in self.renamed

    def find(self, plugin: str, iid: str, dialogue: str = "") -> list[Located]:
        found = self.infos.get((plugin, iid.lower()), [])
        if dialogue:
            found = [f for f in found if f.topic.lower() == dialogue.lower()]
        return found

    def later(self, male: Located) -> list[str]:
        """The plugins that load after the male line's."""
        return self.plugins[self.plugins.index(male.plugin) + 1:] if male.plugin in self.plugins else []


def topic_infos(records: list[Record], pos: int) -> list[Record]:
    """The DialogueInfo records of the topic that holds position `pos`."""
    start = pos
    while start > 0 and records[start].get("type") != "Dialogue":
        start -= 1
    out: list[Record] = []
    for rec in records[start + 1:]:
        if rec.get("type") == "Dialogue":
            break
        if rec.get("type") == "DialogueInfo":
            out.append(rec)
    return out


def led_by(records: list[Record], pos: int, iid: str) -> list[Record]:
    """The lines of the topic at `pos` whose prev_id names `iid`.

    The engine places an info right after its prev_id and ignores next_id
    (references/openmw components/esm3/infoorder.hpp#InfoOrder::insertInfo),
    so these, and not the next record of the file, follow `iid`.
    """
    want = iid.lower()
    return [r for r in topic_infos(records, pos) if str(r.get("prev_id") or "").lower() == want]


def placed_before(records: list[Record], pos: int, led: Iterable[Record],
                  start: int = 0) -> list[str]:
    """The ids of the lines of `led` that the file holds before position `pos`,
    looking from `start` on (the topic's start, when the caller knows it:
    `led` holds lines of one topic).

    The engine reads a plugin's infos in file order
    (references/openmw f4bec414, components/esm3/loaddial.cpp#Dialogue::readInfo)
    and places each after its prev_id, or last in the topic when it does not
    know that id yet (components/esm3/infoorder.hpp#InfoOrder::insertInfo).
    A line whose prev_id is a twin must therefore come after the twin in the
    file: read before it, it names an id the engine has not seen, and it
    moves to the end of the topic.
    """
    wanted = {id(r) for r in led}
    if not wanted:
        return []
    return [str(r.get("id") or "") for r in records[start:pos] if id(r) in wanted]


class TopicView:
    """Each topic's lines by the prev_id they name, read once per topic
    and file: `check` asks `led_by` several times for each pair, and each
    ask read the whole topic again. It holds what the
    records were when first read, so only a pass that changes no record
    (`check`, `sync`) shares one; an edit makes a fresh one per ask."""

    def __init__(self) -> None:
        # id(records) -> (records, each position's topic start): the list
        # is held so its id stays its own while the view lives.
        self._starts: dict[int, tuple[list[Record], list[int]]] = {}
        # (id(records), topic start) -> lowercased prev_id -> its lines
        self._led: dict[tuple[int, int], dict[str, list[Record]]] = {}

    def start(self, records: list[Record], pos: int) -> int:
        """Where `topic_infos` starts reading the topic at `pos`: the
        Dialogue record at or before it, else 0."""
        found = self._starts.get(id(records))
        if found is None:
            starts: list[int] = []
            start = 0
            for n, rec in enumerate(records):
                if n and rec.get("type") == "Dialogue":
                    start = n
                starts.append(start)
            found = self._starts[id(records)] = (records, starts)
        return found[1][pos]

    def led_by(self, records: list[Record], pos: int, iid: str) -> list[Record]:
        """`led_by(records, pos, iid)`, reading each topic once."""
        key = (id(records), self.start(records, pos))
        led = self._led.get(key)
        if led is None:
            led = self._led[key] = defaultdict(list)
            for rec in topic_infos(records, key[1]):
                led[str(rec.get("prev_id") or "").lower()].append(rec)
        return list(led.get(iid.lower(), ()))


@dataclass
class Later:
    """A line of a plugin loading after the male line's, in its topic file."""
    plugin: str
    path: str
    rec: Record

    @property
    def id(self) -> str:
        return str(self.rec.get("id") or "")


def later_led(index: Index, male: Located, iid: str,
              view: TopicView | None = None) -> list[Later]:
    """The lines of the plugins loading after the male line's, in its topic,
    whose prev_id names `iid` (the male line or its twin)."""
    view = view or TopicView()
    out: list[Later] = []
    for plugin in index.later(male):
        place = index.topics.get((plugin, male.topic.lower()))
        if place is not None:
            out.extend(Later(plugin, place[0], other)
                       for other in view.led_by(index.files[place[0]], place[1], iid))
    return out


def relinked(index: Index, male: Located, led: Iterable[Record]) -> list[Later]:
    """The later plugins' lines `split` points at the twin: in a renamed
    topic (`renamed_topics`), each line that follows the male line, but a
    redefinition of a line of `led`, the male line's own followers.

    No master holds a renamed topic, so the engine reads every line of it
    as new and puts a line whose prev_id is the male line right after the
    male line, between the halves. Pointed at the twin, it lands right after
    the twin instead, ahead of the lines of `led`, as the English master
    put it ahead of them after the male line. This adds no dependency: the
    male line itself exists only in the earlier plugin's copy of the topic.
    """
    if not index.is_renamed(male.topic):
        return []
    led_ids = {str(r.get("id") or "").lower() for r in led}
    return [x for x in later_led(index, male, str(male.rec.get("id") or ""))
            if x.id.lower() not in led_ids]


def later_conflicts(index: Index, male: Located, led: Iterable[Record],
                    planned: bool = False, view: TopicView | None = None) -> list[str]:
    """How a plugin loading after the male line's would break its pair.

    Every Spanish plugin loads after the English masters, and in a topic a
    master holds the engine moves an info only when its prev_id differs
    from the one it holds. So the new twin lands right after its male line,
    and a line X a later plugin keeps at its master's prev_id, the male
    line, stays after the twin. Three cases break the pair: a later plugin
    redefines the male line (its filters replace the `PcSex` slot); it
    redefines a line the split chained after the twin (`led`) back to the
    male line, between the halves; or it keeps such an X while `led` is not
    empty, so the lines of `led` jump ahead of X, out of the English order.

    In a renamed topic nothing is held: any X with prev_id the male line
    lands between the halves, unless it names the twin (`relinked`; when
    `planned`, the split is about to point it there). A later line names
    the twin only so: in a topic a master holds, that link is reported.
    """
    view = view or TopicView()
    out: list[str] = []
    iid = str(male.rec.get("id") or "")
    renamed = index.is_renamed(male.topic)
    led_ids = {str(r.get("id") or "").lower() for r in led}
    for plugin in index.later(male):
        if index.find(plugin, iid, male.topic):
            out.append(f"{plugin} redefines the male line, so its filters replace the split's")
    for x in later_led(index, male, iid, view):
        if x.id.lower() in led_ids:
            out.append(f"{x.plugin} redefines {x.id} with prev_id the male line, "
                       "so the engine puts it between the halves")
        elif renamed:
            if not planned:
                out.append(f"{x.plugin}'s {x.id} follows the male line in a renamed topic, "
                           "so the engine puts it between the halves; it must name the twin")
        elif led_ids:
            out.append(f"{x.plugin}'s {x.id} also follows the male line, so "
                       + ", ".join(sorted(led_ids)) + " after the twin would jump ahead of it")
    if not renamed:
        for x in later_led(index, male, align.twin_id(iid), view):
            out.append(f"{x.plugin}'s {x.id} names the twin as its prev_id, but only a "
                       "renamed topic links a later plugin's line to the twin")
    return out


def dialogue_files(directory: Path) -> Iterator[Path]:
    for group in sorted(directory.iterdir()):
        if group.is_dir() and group.name.endswith("_Dialogue"):
            yield from sorted(group.glob("*.json"))


def index_file(index: Index, plugin: str, path: str, records: list[Record],
               only: Container[int] | None = None) -> None:
    """Add one dialogue file's records to `index`; with `only`, just the
    INFOs whose Python id it holds are found, the rest only follow them."""
    index.files[path] = records
    topic, kind = "", ""
    for pos, rec in enumerate(records):
        if rec.get("type") == "Dialogue":
            topic, kind = str(rec.get("id") or ""), str(rec.get("dialogue_type") or "")
            index.topics[(plugin, topic.lower())] = (path, pos)
        elif (rec.get("type") == "DialogueInfo" and not align.deleted(rec)
              and (only is None or id(rec) in only)):
            index.infos[(plugin, str(rec.get("id") or "").lower())].append(
                Located(plugin, topic, kind, path, records, pos))


def index_dirs(dirs: Iterable[Path]) -> Index:
    index = Index()
    for directory in dirs:
        index.plugins.append(directory.name)
        for path in dialogue_files(directory):
            index_file(index, directory.name, str(path), align.read_json(str(path)))
    return index


def renamed_topics(*registries: str | os.PathLike[str]) -> set[str]:
    """The lowercased Spanish topic ids of the rename registry (topics.tsv,
    tools/links/topics.py) that are no English topic's id: no master holds
    them, so the engine reads every line of such a topic as new.

    The registry decides, not the masters: it already pairs every Spanish
    topic with its English one. Several registries (a layer's ancestry,
    `ancestry_renamed`) are read as one."""
    from tools.links import topics  # noqa: E402
    rows = [row for registry in registries for row in topics.read_registry(registry).rows]
    english = {row.topic_en.lower() for row in rows if row.topic_en}
    return {row.topic_es.lower() for row in rows if row.topic_es} - english


def ancestry_renamed(layer: str) -> set[str]:
    """`renamed_topics` of every `topics.tsv` of a layer's ancestry: the
    topics a translation layer renames and those a mod ancestor adds, alike
    to a mod layer on it (plan/261126-1044/D2)."""
    layout = tree()
    return renamed_topics(*(layout.place(item.id, "topics") for item in layout.ancestry(layer)))


def layer_index(layer: str | None) -> Index:
    """The lines a layer's verdicts and pairs name: its plugin directories,
    or for a mod layer the lines its plugin places as the engine holds them
    (tools/mods/dialogue.py#live_dialogue), a draft's lines that wait
    for their Spanish included, under the plugin's name."""
    layout = tree()
    item = layout.layer(layer)
    if item.mod is not None:
        from tools.mods.dialogue import live_dialogue  # noqa: E402
        assert item.parent is not None
        live = live_dialogue(layout, item.id)
        index = Index(plugins=[live.plugin])
        index_file(index, live.plugin, live.plugin, live.records, live.placed)
        index.renamed = ancestry_renamed(item.parent)
        return index
    index = index_dirs(layout.plugin_dirs(layer))
    index.renamed = renamed_topics(layout.place(layout.layer(layer).id, "topics"))
    return index


# --- the gate -----------------------------------------------------------------

@dataclass(frozen=True)
class Problem:
    kind: str
    where: str
    detail: str

    def line(self) -> str:
        return f"player-sex: {self.kind} {self.where} -- {self.detail}"


def structure(male: Located, index: Index,
              view: TopicView | None = None) -> list[tuple[str, str]]:
    """(kind, detail) for every way a pair breaks the split's shape. `view`
    is the pass's, when it changes no record (`TopicView`)."""
    view = view or TopicView()
    out: list[tuple[str, str]] = []
    rec = male.rec
    if male.kind not in SPLIT_KINDS:
        out.append(("kind", f"a {male.kind or 'topicless'} line cannot be split by player sex"))
    twin = male.after()
    want = align.twin_id(str(rec.get("id") or ""))
    if twin is None or str(twin.get("id") or "") != want:
        out.append(("twin", f"the line after it is not its twin {want}"))
        return out
    filters, twin_filters = rec.get("filters") or [], twin.get("filters") or []
    if align.pc_sex(rec) != 0 or align.pc_sex(twin) != 1:
        out.append(("filters", "the last slots must be PcSex Equal 0 (male) and 1 (female)"))
    elif len(filters) > MAX_FILTERS:
        out.append(("filters", f"{len(filters)} filters, more than the {MAX_FILTERS} slots"))
    elif any(f.get("function") == align.PC_SEX for f in filters[:-1]):
        out.append(("filters", "the male line already tests PcSex"))
    elif filters[:-1] != twin_filters[:-1]:
        out.append(("filters", "the halves' other filters differ"))
    elif filters[-1].get("index") != twin_filters[-1].get("index"):
        out.append(("filters", "the halves' PcSex filters sit in different slots"))
    elif align.shared_slots(filters):
        shared = align.shared_slots(filters)
        out.append(("slot", "two filters share slot " + ", ".join(map(str, shared))
                    + ("; `reslot` moves PcSex to a free one"
                       if filters[-1].get("index") in shared else "")))
    # A voiced twin plays its male line's clip until the owner makes its own,
    # then sits on its own path (align.twin_sound, DEC-0399(3)).
    differ = [f for f in SHARED_FIELDS if f != "sound_path" and rec.get(f) != twin.get(f)]
    if align.twin_sound(twin, rec) == "other":
        differ.append("sound_path")
    if differ:
        out.append(("fields", "the halves differ in " + ", ".join(differ)))
    elif not out and align.player_sex_copy_of(twin, rec) is None:
        out.append(("fields", "the result scripts differ beyond their shown literals"))
    if twin.get("prev_id") != rec.get("id") or rec.get("next_id") != twin.get("id"):
        out.append(("order", "M.next_id and F.prev_id must name each other"))
    for other in view.led_by(male.records, male.pos, str(rec.get("id") or "")):
        if other is not twin:
            out.append(("order", f"{other.get('id')} names the male line as its prev_id, "
                                 "so the engine puts it between the halves"))
    led = view.led_by(male.records, male.pos, str(twin.get("id") or ""))
    for early in placed_before(male.records, male.pos + 1, led,
                               view.start(male.records, male.pos)):
        out.append(("order", f"{early} names the twin as its prev_id but sits before it in "
                             "the file, so the engine moves it to the end of the topic"))
    out.extend(("order", detail) for detail in later_conflicts(index, male, led, view=view))
    return out


def resolve(row: PairRow, index: Index) -> tuple[Located | None, str]:
    """The row's male line, or why it has none."""
    found = index.find(row.plugin, row.male_id, row.dialogue)
    if not found:
        return None, "no such line in its plugin"
    if len(found) > 1:
        topics = ", ".join(sorted({f.topic for f in found}))
        return None, f"the id sits in {topics}; name the topic in the dialogue column"
    return found[0], ""


def rehash_renamed(path: str, dirs: Iterable[str], old: str, new: str,
                   dry_run: bool = False, ids: set[str] | None = None) -> int:
    """Re-hash the male half of each pair in the renamed topic that was in
    sync under `old`, since `male_hash` holds the topic; how many rows.
    `tools/edit/rename_topic.py` runs it after the rename, so a rename alone
    leaves no pair failing. A pair that had already moved keeps its old hash
    and still fails. `ids`, when given, limits it to those male lines: the
    lines of one of two topics that share `old`."""
    if not path or not os.path.exists(path):
        return 0
    table = read_table(path)
    index = index_dirs(Path(d) for d in dirs)
    changed_rows = 0
    for row in table.rows:
        if ids is not None and row.male_id not in ids:
            continue
        male, _why = resolve(row, index)
        if male is None or male.topic.lower() not in (old.lower(), new.lower()):
            continue
        if row.male != male_hash(male.rec, old):
            continue
        fresh = male_hash(male.rec, new)
        if fresh != row.male:
            row.male = fresh
            changed_rows += 1
    if changed_rows and not dry_run:
        write_table(table)
    return changed_rows


def moved(row: PairRow, male: Located) -> list[str]:
    """The halves ("male", "female") that moved since the row was accepted."""
    twin = male.after()
    assert twin is not None
    return [name for name, recorded, current in
            (("male", row.male, male_hash(male.rec, male.topic)),
             ("female", row.female, female_hash(twin)))
            if recorded != current]


def changed(row: PairRow, male: Located) -> str:
    """Which half moved since the row was accepted, or ""."""
    moved_halves = moved(row, male)
    if moved_halves == ["male"]:
        return "the male line changed alone; make the twin follow, then sync"
    if moved_halves == ["female"]:
        return "the female twin changed alone; check it against the male line, then sync"
    if moved_halves:
        return "both halves changed; sync once they agree"
    return ""


def identical(male: Record, twin: Record) -> bool:
    """Whether a twin says what its male line says: the same shown text and
    the same result script. A twin split only for a Choice label differs in
    its script."""
    return (markers.shown(str(male.get("text") or "")) == markers.shown(str(twin.get("text") or ""))
            and (male.get("script_text") or "") == (twin.get("script_text") or ""))


def sameness(row: PairRow, male: Located) -> str:
    """Why an accepted pair breaks the identical rule, or ""."""
    twin = male.after()
    assert twin is not None
    excused = row.note.lower().startswith(IDENTICAL_NOTE)
    same = identical(male.rec, twin)
    if same and not excused:
        return ("the twin says what the male line says; make it follow her sex, "
                f"or start the note with \"{IDENTICAL_NOTE}\" and say why")
    if excused and not same:
        return f"the note starts \"{IDENTICAL_NOTE}\" but the halves differ; drop the excuse"
    return ""


# The words that agree with a noun right before it: articles, determiners
# and the short adjectives that drop their ending ("buen", "mal").
RACE_DETERMINERS: frozenset[str] = frozenset({
    "un", "una", "unos", "unas", "el", "la", "los", "las", "este", "esta", "estos", "estas",
    "ese", "esa", "esos", "esas", "aquel", "aquella", "otro", "otra", "otros", "otras",
    "ningún", "ninguno", "ninguna", "algún", "alguno", "alguna", "buen", "buena", "mal",
    "mala", "gran", "todo", "toda", "nuestro", "nuestra", "vuestro", "vuestra", "tanto",
    "tanta", "mucho", "mucha", "cierto", "cierta", "del", "al"})
# Words in -o or -a next to %PCRace that agree with nothing: prepositions,
# adverbs and pronouns, and the noun "raza" that the tag names ("de raza
# %PCRace").
RACE_FUNCTION: frozenset[str] = frozenset({
    "para", "como", "contra", "hasta", "nada", "ahora", "cada", "algo", "eso", "esto",
    "aquello", "nunca", "pero", "tampoco", "luego", "solo", "sola", "raza"})
RACE_BEFORE = re.compile(r"(?<![\w%])(\w+)\s+(?=%PCRace\b)", re.IGNORECASE)
RACE_AFTER = re.compile(r"(?<=%PCRace)\s+(\w+)\b", re.IGNORECASE)


def race_agreement(text: str) -> list[str]:
    """The words of `text` that agree with %PCRace: a determiner right
    before it, or a word in -o, -a, -os, -as right before or after it that
    is not one of RACE_FUNCTION ("maldito %PCRace", "%PCRace lista")."""
    out: list[str] = []
    if "%pcrace" not in text.lower():
        return out
    for before, pattern in ((True, RACE_BEFORE), (False, RACE_AFTER)):
        for m in pattern.finditer(text):
            word = m.group(1).lower()
            if word in RACE_FUNCTION:
                continue
            if (before and word in RACE_DETERMINERS) or re.search(r"[oa]s?$", word):
                out.append(f"{m.group(1)} %PCRace" if before else f"%PCRace {m.group(1)}")
    return out


# The masculine determiners a female twin must change with the noun right
# after them: "a un asesino" -> "a una asesina" (RUN-A384, where seven twins
# read "a un asesina").
MASCULINE_DETERMINERS: frozenset[str] = frozenset({
    "un", "el", "del", "al", "este", "ese", "aquel", "nuestro", "vuestro", "mismo",
    "ningún", "algún", "otro", "buen",
    "los", "unos", "estos", "esos", "aquellos", "nuestros", "vuestros", "mismos", "otros",
    "algunos"})
# The singular forms a feminine noun with a stressed "a" takes: "el ama",
# "un hacha" (the feminine of "el amo" keeps "el").
STRESSED_A_DETERMINERS: frozenset[str] = frozenset({"un", "el", "del", "al", "algún", "ningún"})
STRESSED_A: frozenset[str] = frozenset({
    "ama", "alma", "agua", "águila", "hacha", "arma", "hada", "área", "ave", "ala", "hambre"})
# A masculine ending and the feminine one that replaces it, accents folded:
# "asesino" -> "asesina", "señor" -> "señora", "campeón" -> "campeona",
# "jefe" -> "jefa".
FEMININE_ENDINGS: tuple[tuple[str, str], ...] = (
    ("os", "as"), ("o", "a"), ("ores", "oras"), ("or", "ora"), ("ones", "onas"),
    ("on", "ona"), ("es", "as"), ("e", "a"))


WORDS = re.compile(r"[^\W\d_]+")


def fold(word: str) -> str:
    """`word` lowercased with its accents dropped ("campeón" -> "campeon")."""
    plain = unicodedata.normalize("NFD", word.lower())
    return "".join(c for c in plain if not unicodedata.combining(c))


def feminine_of(male: str, female: str) -> bool:
    """Whether `female` is `male` with a feminine ending in place of its
    masculine one (FEMININE_ENDINGS)."""
    m, f = fold(male), fold(female)
    return any(m.endswith(a) and f.endswith(b) and len(m) > len(a)
               and m[:-len(a)] == f[:-len(b)] for a, b in FEMININE_ENDINGS)


def article_agreement(male: str, twin: str) -> list[str]:
    """The places where a female twin changed a noun to its feminine but
    kept the masculine determiner right before it: "un asesina" where the
    male line says "un asesino". The two texts are compared word by word
    (difflib on their shown words); a determiner the male line has at the
    same place, unchanged and with only spaces after it ("de estos, amiga"
    is no article), before a word that differs from the male one only by a
    feminine ending (`feminine_of`), is reported, but for a stressed-a noun
    ("el ama", STRESSED_A) and a word that is itself a determiner, a
    pronoun there ("de estos las vamos a matar")."""
    if male == twin:
        return []
    shown = markers.shown(twin)
    spans = list(WORDS.finditer(shown))
    twin_words = [m.group(0) for m in spans]
    if not MASCULINE_DETERMINERS.intersection(w.lower() for w in twin_words):
        return []
    low_male = [w.lower() for w in WORDS.findall(markers.shown(male))]
    low_twin = [w.lower() for w in twin_words]
    at: dict[int, int] = {}  # twin word -> male word at the same place
    matcher = difflib.SequenceMatcher(None, low_male, low_twin, autojunk=False)
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == "equal" or (op == "replace" and i2 - i1 == j2 - j1):
            at.update((j1 + k, i1 + k) for k in range(j2 - j1))
    out: list[str] = []
    for j in range(1, len(low_twin)):
        i = at.get(j)
        det = low_twin[j - 1]
        if (i is None or at.get(j - 1) != i - 1 or det not in MASCULINE_DETERMINERS
                or shown[spans[j - 1].end():spans[j].start()].strip()
                or low_male[i - 1] != det or low_male[i] == low_twin[j]
                or low_male[i] in MASCULINE_DETERMINERS
                or not feminine_of(low_male[i], low_twin[j])):
            continue
        if low_twin[j] in STRESSED_A and det in STRESSED_A_DETERMINERS:
            continue
        out.append(f"{twin_words[j - 1]} {twin_words[j]}")
    return out


def twin_articles(male: Record, twin: Record) -> list[str]:
    """`article_agreement` over a pair's text and its result script."""
    return [found for name in ("text", "script_text")
            for found in article_agreement(str(male.get(name) or ""), str(twin.get(name) or ""))]


# --- reworded ----------------------------------------------------------------

# A note that starts so excuses an accepted twin that rewords beyond its
# gendered words (`divergence`); the rest of the note says why.
REWORDED_NOTE = "reworded:"
# The words a twin may add, or drop, beyond the gendered ones before the
# gate fails it: two words cover "es"/"eres" and an ellipsis, three is a
# clause.
DRIFT_LIMIT = 3
# The tags whose neighbours a twin must reword, since the tag prints one
# masculine name (DEC-0393(4), DEC-0398(1), DEC-0444(2)), and the most
# words a span next to one may hold on the male side and the twin's.
REWORDED_TAGS: frozenset[str] = frozenset({"%pcrank", "%pcrace", "%nextpcrank", "%pcnextrank"})
TAG_SPAN_MALE, TAG_SPAN_TWIN = 3, 6
# The player's tags a twin keeps as its male line has them, counted: every
# %PC tag (%PCName, %PCCrimeLevel...) and %NextPCRank.
PC_TAG = re.compile(r"%(?:PC\w+|NextPCRank)\b", re.IGNORECASE)
# A sentence end: ".", "!", "?" or an ellipsis, before a space or the end.
SENTENCE_END = re.compile(r"(?:\.\.\.|…|[.!?])+(?=\s|$)")
DRIFT_TOKENS = re.compile(r"%\w+|[^\W\d_]+|" + SENTENCE_END.pattern)
# The token `drift_words` gives a sentence end: never a word, and no tag's
# allowance crosses it.
STOP = "|"
CONTRACTION = re.compile(r"\b(a|de)l\b", re.IGNORECASE)
# Words whose feminine is not a change of ending (`feminine_of`), folded.
GENDER_PAIRS: frozenset[frozenset[str]] = frozenset(frozenset(pair) for pair in (
    ("el", "la"), ("los", "las"), ("un", "una"), ("unos", "unas"), ("este", "esta"),
    ("ese", "esa"), ("aquel", "aquella"), ("ningun", "ninguna"), ("algun", "alguna"),
    ("buen", "buena"), ("mal", "mala"), ("lo", "la"), ("el", "ella"), ("le", "la"),
    ("ellos", "ellas"), ("nosotros", "nosotras"), ("vosotros", "vosotras")))

SexWordRows = Collection[tuple[tuple[str, ...], tuple[str, ...]]]


def drift_words(text: str) -> list[str]:
    """The shown words and tags of `text`, folded, with "al" and "del"
    opened ("a el"), so "al lobo" / "a la loba" is one article swap, and
    each sentence end as STOP."""
    return [STOP if SENTENCE_END.fullmatch(t) else fold(t)
            for t in DRIFT_TOKENS.findall(CONTRACTION.sub(r"\1 el", markers.shown(text)))]


def gender_swap(male: str, female: str) -> bool:
    """Whether folded `female` is folded `male` or its feminine."""
    return (male == female or frozenset((male, female)) in GENDER_PAIRS
            or female == male + "a" or feminine_of(male, female))


def sex_word_rows(layer: str) -> SexWordRows:
    """The rows of the layer's `twins-sex-words` lists as word tuples
    (tools/checks/twin_drift.py#SexWords). They are read, not used, so
    the twins check's stale count stays its own."""
    from tools.checks import twin_drift  # noqa: E402
    rows: list[tuple[tuple[str, ...], tuple[str, ...]]] = []
    for path in tree().chain(layer, "twins-sex-words"):
        for row in twin_drift.read_sex_words(str(path)).keep.rows.values():
            rows.append((tuple(drift_words(row.values[0])), tuple(drift_words(row.values[1]))))
    return rows


def gendered_matches(male: list[str], twin: list[str]) -> int:
    """How many words of `male` the in-order words of `twin` match, a word
    matching its feminine (`gender_swap`): the longest common run, so
    "amigo" / "querida amiga" adds one word, not two."""
    male, twin = [w for w in male if w != STOP], [w for w in twin if w != STOP]
    best = [0] * (len(twin) + 1)
    for a in male:
        prev = 0
        for n, b in enumerate(twin, 1):
            here = best[n]
            best[n] = prev + 1 if gender_swap(a, b) else max(best[n], best[n - 1])
            prev = here
    return best[-1]


def find_run(words: list[str], run: tuple[str, ...]) -> int:
    """Where `run` starts in `words`, or -1."""
    for n in range(len(words) - len(run) + 1):
        if tuple(words[n:n + len(run)]) == run:
            return n
    return -1


def divergence(male: Record, twin: Record, sex_words: SexWordRows = ()) -> list[str]:
    """How a female twin's text says more or less than its male line's
    beyond the words that follow her sex, or nothing:
    - its %PC tags differ, counted: moving one passes, adding, dropping or
      doubling one does not;
    - it has another number of sentences;
    - it adds or drops DRIFT_LIMIT words or more, on difflib over the
      folded words (`drift_words`). A span counts nothing that is a
      same-length run of gender swaps (`gender_swap`), a `twins-sex-words`
      row both sides say (applied first, at every place), or the rewording
      next to or around a REWORDED_TAGS tag within its sentence, up to
      TAG_SPAN_MALE and TAG_SPAN_TWIN
      words in all, the words past them counting ("el primer %PCRank" /
      "la primera con el rango de %PCRank"); spans one word apart count as
      one there. Elsewhere a word that only changes gender matches its
      feminine (`gendered_matches`)."""
    m_text, f_text = str(male.get("text") or ""), str(twin.get("text") or "")
    out: list[str] = []
    m_tags = sorted(t.lower() for t in PC_TAG.findall(m_text))
    f_tags = sorted(t.lower() for t in PC_TAG.findall(f_text))
    if m_tags != f_tags:
        out.append(f"its tags are {', '.join(f_tags) or 'none'}, the male line's "
                   f"{', '.join(m_tags) or 'none'}")
    m_ends = len(SENTENCE_END.findall(markers.shown(m_text).strip()))
    f_ends = len(SENTENCE_END.findall(markers.shown(f_text).strip()))
    if m_ends != f_ends:
        out.append(f"it has {f_ends} sentence ends, the male line {m_ends}")
    m, f = drift_words(m_text), drift_words(f_text)
    # A `twins-sex-words` row the two sides say is applied to every place
    # the male words say it, longest first, as twin_drift.py#SexWords.agree
    # does.
    for masc, fem in sorted(sex_words, key=lambda row: -len(row[0])):
        if not masc or find_run(f, fem) < 0:
            continue
        done: list[str] = []
        at = find_run(m, masc)
        while at >= 0:
            done += m[:at] + list(fem)
            m = m[at + len(masc):]
            at = find_run(m, masc)
        m = done + m

    def at_tag(i1: int, i2: int, j1: int, j2: int) -> bool:
        """Whether the spans touch a tag within one sentence: a span that
        holds a sentence end takes no allowance."""
        if STOP in m[i1:i2] or STOP in f[j1:j2]:
            return False
        near = set(m[max(i1 - 1, 0):i2 + 1]) | set(f[max(j1 - 1, 0):j2 + 1])
        return bool(near & REWORDED_TAGS)

    ops = [op for op in difflib.SequenceMatcher(None, m, f, autojunk=False).get_opcodes()
           if op[0] != "equal"]
    # difflib may match a word of the rewording ("el primer %PCRank" / "la
    # primera con el rango de %PCRank" keeps "el"), so spans one word
    # apart are judged at a tag as one.
    groups: list[list[tuple[str, int, int, int, int]]] = []
    for op in ops:
        last = groups[-1][-1] if groups else None
        if (last and op[1] - last[2] <= 1 and op[3] - last[4] <= 1
                and STOP not in m[last[2]:op[1]] and STOP not in f[last[4]:op[3]]):
            groups[-1].append(op)
        else:
            groups.append([op])
    added = dropped = 0
    for group in groups:
        more = less = 0
        for _op, i1, i2, j1, j2 in group:
            kept = gendered_matches(m[i1:i2], f[j1:j2])
            more += sum(1 for w in f[j1:j2] if w != STOP) - kept
            less += sum(1 for w in m[i1:i2] if w != STOP) - kept
        if at_tag(group[0][1], group[-1][2], group[0][3], group[-1][4]):
            # The allowance holds once for all the rewording at a tag; the
            # words past it count.
            more, less = max(0, more - TAG_SPAN_TWIN), max(0, less - TAG_SPAN_MALE)
        added += more
        dropped += less
    if added >= DRIFT_LIMIT or dropped >= DRIFT_LIMIT:
        out.append(f"it adds {added} and drops {dropped} words beyond the gendered ones")
    return out


def reworded(row: PairRow, male: Located, sex_words: SexWordRows = ()) -> str:
    """Why an accepted pair breaks the reworded rule, or ""."""
    twin = male.after()
    assert twin is not None
    excused = row.note.lower().startswith(REWORDED_NOTE)
    found = divergence(male.rec, twin, sex_words)
    if found and not excused:
        return ("; ".join(found) + "; make it follow the male line, or start the note with "
                f"\"{REWORDED_NOTE}\" and say why")
    if excused and not found:
        return f"the note starts \"{REWORDED_NOTE}\" but the twin follows its male line; drop the excuse"
    return ""


def check(table: Table, index: Index, sex_words: SexWordRows = ()) -> list[Problem]:
    problems: list[Problem] = []
    listed: set[tuple[str, str]] = set()
    view = TopicView()
    for row in table.rows:
        male, why = resolve(row, index)
        if male is None:
            problems.append(Problem("missing", f"{row.where()} {row.shown()}", why))
            continue
        key = (row.plugin, male.path + "#" + str(male.pos))
        if key in listed:
            problems.append(Problem("duplicate", f"{row.where()} {row.shown()}",
                                    "another row names this line"))
            continue
        listed.add(key)
        broken = structure(male, index, view)
        for kind, detail in broken:
            problems.append(Problem(kind, f"{row.where()} {row.shown()}", detail))
        if not any(kind == "twin" for kind, _ in broken):
            twin = male.after()
            for found in race_agreement(str((twin or {}).get("text") or "")):
                problems.append(Problem("race", f"{row.where()} {row.shown()}",
                                        f"\"{found}\" agrees with %PCRace, which prints one "
                                        "masculine name; reword it (DEC-0398(1))"))
            for found in twin_articles(male.rec, twin or {}):
                problems.append(Problem("article", f"{row.where()} {row.shown()}",
                                        f"\"{found}\": the word follows her sex but the "
                                        "determiner before it does not; make it agree"))
            moved = changed(row, male)
            if moved:
                problems.append(Problem("changed", f"{row.where()} {row.shown()}", moved))
            same = sameness(row, male) if row.state == ACCEPTED else ""
            if same:
                problems.append(Problem("identical", f"{row.where()} {row.shown()}", same))
            drift = reworded(row, male, sex_words) if row.state == ACCEPTED else ""
            if drift:
                problems.append(Problem("reworded", f"{row.where()} {row.shown()}", drift))
    for (plugin, iid), places in sorted(index.infos.items()):
        if not iid.endswith(align.TWIN_SUFFIX.lower()):
            continue
        for place in places:
            stem = iid[:-len(align.TWIN_SUFFIX)]
            before = place.records[place.pos - 1] if place.pos else None
            if (before is not None and str(before.get("id") or "").lower() == stem
                    and (plugin, place.path + "#" + str(place.pos - 1)) in listed):
                continue
            problems.append(Problem("unlisted", f"{plugin} {place.rec.get('id')}@{place.topic}",
                                    "a female twin no row names (or not right after its male line)"))
    return problems


def mod_pairs(layer: str, maps: Maps | None = None) -> tuple[Table, Index]:
    """A mod layer's pairs as the engine holds them (plan G6 of
    docs/plans/20261023-pfp-replacement-layer.md): the plugin's lines in
    the merged order of their topics (tools/mods/dialogue.py#live_dialogue),
    and a row for each of the parent's pairs whose male line the plugin
    writes, with the parent's state and note and the halves' hashes as they
    stand. So `check` holds each pair's shape, order, fields, race,
    articles and sameness, and a twin the parent's table does not name is
    unlisted; `changed` does not apply, since the generator emits both
    halves from one line and refuses a half whose Spanish alone is ours
    (tools/mods/generate.py#Generator.halves_agree). A line the layer keeps
    whole (tools/mods/overrides.py) is no pair: `mod_unsplit` judges it. A
    line the layer splits itself (`split`), or splits as the parent splits
    its donors (tools/mods/generate.py#Generator.donor_split, the twins the
    strings report names with their donors), is an accepted pair of its own,
    in place of any parent row for its id; one its donors keep whole
    (generate.py#donor_whole) is no pair. `maps` is the layer's, when the caller has loaded them."""
    from tools.mods.dialogue import live_dialogue  # noqa: E402
    from tools.mods import generate  # noqa: E402
    from tools.mods.renames import Maps  # noqa: E402
    layout = tree()
    name = layout.layer(layer).id
    parent = layout.layer(name).parent
    assert parent is not None
    maps = maps or Maps(layout, name, world=False)
    live = live_dialogue(layout, name, maps)
    index = Index(plugins=[live.plugin])
    index_file(index, live.plugin, live.plugin, live.records, live.ours)
    index.renamed = ancestry_renamed(parent)
    # The accepted pairs are the translation layer's, the parent's or a mod
    # parent's own (plan/261126-1044/D2).
    pairs = read_table(str(layout.place(maps.translation, "player-sex-pairs")))
    whole = maps.unsplit_lines()
    strings = generate.read_strings(layout, name)
    # A line that takes its donors' Spanish has their shape, not its
    # partner's: split as they are (`donor_twins`, below) or kept whole.
    donated = donor_lines(strings)
    rows: list[PairRow] = []
    for row in pairs.rows:
        found = index.find(live.plugin, row.male_id, row.dialogue)
        if len(found) != 1 or (engine_fold(found[0].topic), engine_fold(row.male_id)) in whole \
                or (engine_fold(found[0].topic), engine_fold(row.male_id)) in donated:
            continue
        twin = found[0].after() or {}
        rows.append(PairRow(live.plugin, row.male_id, row.dialogue,
                            male_hash(found[0].rec, found[0].topic), female_hash(twin),
                            row.state, row.note, row.line))
    # The lines the layer splits itself (tools/mods/overrides.py `split`):
    # accepted pairs, so their twins are listed and held like the parent's.
    # The store `_note` that starts with an excuse, ours or the donor's
    # whose text the twin takes, is the row's note.
    notes = twin_excuses(layout, name, strings)
    for (topic, pid), override in sorted(maps.split_lines().items()):
        found = [item for item in index.find(live.plugin, pid, "")
                 if engine_fold(item.topic) == topic]
        male = found[0] if len(found) == 1 else None
        rows.append(PairRow(live.plugin, str(male.rec.get("id")) if male else pid, "",
                            male_hash(male.rec, male.topic) if male else "",
                            female_hash(male.after() or {}) if male else "",
                            "accepted", notes.get((topic, engine_fold(pid + align.TWIN_SUFFIX)))
                            or f"split by {override.where} ({override.dev})"))
    # The lines split as the parent splits their donors: their twins take
    # the donor twins' text, so the pair is the parent's, accepted there,
    # and a donor row's "reworded:" excuse is the pair's.
    for topic, pid, donors in donor_twins(strings):
        found = [item for item in index.find(live.plugin, pid, "")
                 if item.topic.lower() == topic.lower()]
        male = found[0] if len(found) == 1 else None
        rows.append(PairRow(live.plugin, str(male.rec.get("id")) if male else pid, "",
                            male_hash(male.rec, male.topic) if male else "",
                            female_hash(male.after() or {}) if male else "",
                            "accepted", donor_excuse(donors, pairs.rows)
                            or f"split as its donors are ({donors})"))
    return Table(pairs.path, pairs.head, rows), index


def donor_excuse(donors: str, rows: Iterable[PairRow]) -> str:
    """The "reworded:" note of the first donor of `donors` (as `donor_twins`
    shows them, "topic:id, topic:id") whose row in `rows` has one, or ""."""
    excuses = {engine_fold(row.male_id): row.note for row in rows
               if row.note.lower().startswith(REWORDED_NOTE)}
    for donor in donors.split(", "):
        note = excuses.get(engine_fold(donor.rpartition(":")[2]))
        if note:
            return note
    return ""


def twin_excuses(layout: Any, layer: str,
                 strings: list[dict[str, Any]]) -> dict[tuple[str, str], str]:
    """(folded topic, folded twin id) -> the store `_note` of each twin that
    starts as a pair row's excuse does ("identical:", "reworded:"): the
    layer's own, and for a twin whose Spanish the strings report `strings`
    says a donor layer gave (tools/mods/generate.py#Donors, TOOL-0913), that
    donor's, since the note is about that very text."""
    from tools.mods import generate, overrides, store  # noqa: E402
    notes: dict[store.Key, str] = {}
    donors = generate.Donors(layout, layer, overrides.read(layout, layer))
    for row in strings:
        if row["status"] == generate.DONATED and row["twin_of"] and row["field"] == "text":
            key = ("DialogueInfo", store.fold(row["topic"]), store.fold(row["id"]))
            notes[key] = donors.note(key, row["record"], "text", row["english"])
    notes.update(store.read(layout, layer).notes)
    return {(key[1], key[2]): note for key, note in notes.items()
            if key[0] == "DialogueInfo" and key[2].endswith(align.TWIN_SUFFIX.lower())
            and note.lower().startswith((IDENTICAL_NOTE, REWORDED_NOTE))}


def donor_twins(strings: list[dict[str, Any]]) -> list[tuple[str, str, str]]:
    """(Spanish topic, male id, donors shown) of each line a mod layer's
    build splits as the parent splits its donors: each twin in its strings
    report (tools/mods/generate.py#strings_report) that takes its text from
    donors. A copy by speaker sex (`speaker_copy`) is no player-sex twin."""
    return sorted({(str(row["topic"]), str(row["twin_of"]),
                    ", ".join(f"{t}:{i}" for t, i in row["donors"]))
                   for row in strings if row.get("donors") and row.get("twin_of")
                   and not row.get("speaker_copy")
                   and row["type"] == "DialogueInfo" and row["field"] == "text"})


def donor_lines(strings: list[dict[str, Any]]) -> dict[tuple[str, str], list[tuple[str, str]]]:
    """(folded Spanish topic, folded id) -> its donors, (Spanish topic,
    parent id), of each line of a mod layer's strings report that takes its
    text from donors (tools/mods/generate.py#clip_donors)."""
    return {(engine_fold(str(row["topic"])), engine_fold(str(row["id"]))):
            [(str(t), str(i)) for t, i in row["donors"]]
            for row in strings if row.get("donors") and row["type"] == "DialogueInfo"
            and row["field"] == "text"}


def gendered_phrases(male: str, twin: str) -> list[list[str]]:
    """The word runs where a twin's text differs from its male line's, on
    both sides, each with the word before and after it: what genders the
    player in the pair (`el Nerevarine` / `la Nerevarine`)."""
    m, f = WORDS.findall(male), WORDS.findall(twin)
    out: list[list[str]] = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, m, f, autojunk=False).get_opcodes():
        # A side with no words of its own there (an insertion) has nothing
        # that genders, only the context.
        if op != "equal" and i2 > i1:
            out.append(m[max(i1 - 1, 0):i2 + 1])
        if op != "equal" and j2 > j1:
            out.append(f[max(j1 - 1, 0):j2 + 1])
    return out


def says(text: str, phrase: list[str]) -> bool:
    words = WORDS.findall(text)
    return any(words[n:n + len(phrase)] == phrase for n in range(len(words) - len(phrase) + 1))


def mod_unsplit(layer: str, index: Index, maps: Maps | None = None) -> list[Problem]:
    """The problems of the lines a mod layer keeps whole though the parent
    splits them by player sex (tools/mods/overrides.py): each is live once
    in the plugin with no PcSex filter, its twins are not live, and its text
    says none of the words that tell the parent's two halves apart, so it
    reads the same to either sex. The one excuse for such words is a
    current `full-slots` verdict of the layer's that holds for the line
    (tools/checks/player_sex_review.py#full_slots_problem, DEC-0390(4)): its
    published clip speaks for it. A line with no partner by id whose donors
    the parent splits (tools/mods/generate.py#clip_donors) gives up its
    donors' split. `index` is `mod_pairs`'s, and `maps` the layer's, when
    the caller has loaded them."""
    from tools.checks import player_sex_review as review  # noqa: E402
    from tools.checks.player_sex_scan import choices  # noqa: E402
    from tools.mods import generate  # noqa: E402
    from tools.mods.renames import Maps  # noqa: E402
    layout = tree()
    name = layout.layer(layer).id
    maps = maps or Maps(layout, name, world=False)
    plugin = index.plugins[0]
    out: list[Problem] = []
    reviewed: review.Reviewed | None = None
    published: dict[str, tuple[str, str]] = {}

    def full_slots(rec: Record, topic: str) -> bool:
        nonlocal reviewed, published
        if reviewed is None:
            reviewed = review.read(str(layout.place(name, "player-sex-reviewed")))
            published = review.published_texts(name)
        row = reviewed.find(plugin, str(rec.get("id") or ""), topic, False)
        current = review.review_hash(str(rec.get("text") or ""),
                                     choices(str(rec.get("script_text") or "")),
                                     (rec.get("data") or {}).get("dialogue_type"))
        return (row is not None and row.verdict == review.FULL_SLOTS and row.hash == current
                and not review.full_slots_problem(rec, published))

    whole = maps.unsplit_lines()
    donated = donor_lines(generate.read_strings(layout, name)) if whole else {}
    for (topic, pid), row in sorted(whole.items()):
        where = f"{plugin} {pid} ({row.dev})"
        found = [item for item in index.find(plugin, pid, "") if engine_fold(item.topic) == topic]
        if len(found) != 1:
            out.append(Problem("unsplit", where, f"{len(found)} live lines under {topic!r}"))
            continue
        rec = found[0].rec
        if align.pc_sex(rec) is not None:
            out.append(Problem("unsplit", where, "it still tests PcSex"))
        male = maps.split_line(topic, pid)
        copies = maps.copies(topic, pid)
        # The split given up by a line with no partner by id is the one of
        # its donors, which agree; their copies stay live, as core's.
        own = male is not None or bool(copies)
        for donor_topic, donor in [] if own else donated.get((topic, engine_fold(pid)), []):
            male = maps.split_line(donor_topic, donor)
            if male is not None:
                copies = maps.copies(donor_topic, donor)
                twin = align.twin_id(pid)
                if [item for item in index.find(plugin, twin, "")
                        if engine_fold(item.topic) == topic]:
                    out.append(Problem("unsplit", where, f"its twin {twin} is live"))
                break
        for twin, _of in copies if own else []:
            if [item for item in index.find(plugin, str(twin.get("id")), "")
                    if engine_fold(item.topic) == topic]:
                out.append(Problem("unsplit", where, f"its copy {twin.get('id')} is live"))
        twins = [t for t, of in copies if align.player_sex_copy_of(t, male) is not None]
        if male is None or not twins:
            out.append(Problem("unsplit", where, "the parent splits it by player sex no more"))
            continue
        text = str(rec.get("text") or "")
        phrases = [phrase for phrase in gendered_phrases(str(male.get("text") or ""),
                                                         str(twins[0].get("text") or ""))
                   if phrase and says(text, phrase)]
        if phrases and full_slots(rec, found[0].topic):
            continue
        for phrase in phrases:
            out.append(Problem("unsplit", where,
                               f"it says {' '.join(phrase)!r}, which one half of the "
                               "parent's split says and the other does not"))
    return out


@dataclass(frozen=True)
class ModUndone:
    """One split `mod_unsplit_rows` undid: its overrides row, the line's
    folded Spanish topic and male id, and whether the store held a twin."""
    row: Override
    topic: str
    male: str
    stored: bool


def mod_unsplit_rows(layer: str, specs: list[str], dry_run: bool = False,
                     maps: Maps | None = None) -> list[ModUndone]:
    """Undo the splits of a mod layer that `specs` name (male ids or their
    twins', `<id>@<topic>` with the Spanish topic): delete each line's
    `split` row from the layer's overrides and its twin's record from the
    layer's store, unless `dry_run`. Refuses the whole list (nothing
    changed) when a spec names no split row of the layer, or several."""
    from tools.mods import store as mod_store  # noqa: E402
    from tools.mods.renames import Maps  # noqa: E402
    layout = tree()
    name = layout.layer(layer).id
    maps = maps or Maps(layout, name, world=False)
    lines = maps.split_lines()
    suffix = align.TWIN_SUFFIX.lower()
    targets: dict[tuple[str, str], Override] = {}
    for spec in specs:
        iid, _at, topic = spec.partition("@")
        want, where = iid.strip().lower(), topic.strip().lower()
        found = [key for key in lines if key[1] == want and where in ("", key[0])]
        if not found and want.endswith(suffix):
            found = [key for key in lines
                     if key[1] == want[:-len(suffix)] and where in ("", key[0])]
        if not found:
            raise ValueError(f"{spec}: names no line {name} splits itself (a `split` row of "
                             f"{layout.place(name, 'overrides').name})")
        if len(found) > 1:
            raise ValueError(f"{spec}: names a split line in {len(found)} topics; give one "
                             "as <id>@<topic>")
        if found[0] in targets:
            raise ValueError(f"{spec}: names a line another id names")
        targets[found[0]] = lines[found[0]]
    # The twin's store key (tools/mods/store.py#store_key) -> its line.
    twins = {("DialogueInfo", topic, align.twin_id(pid).lower()): (topic, pid)
             for topic, pid in targets}
    found_store = mod_store.read(layout, name)
    files: dict[Path, list[tuple[str, Record]]] = {}
    changed: set[Path] = set()
    stored: set[tuple[str, str]] = set()
    for path, topic, rec in found_store.records:
        key = mod_store.store_key(rec, topic) if rec.get("type") == "DialogueInfo" else None
        if key in twins:
            stored.add(twins[key])
            changed.add(path)
            continue
        files.setdefault(path, []).append((topic, rec))
    undone = [ModUndone(row, topic, pid, (topic, pid) in stored)
              for (topic, pid), row in targets.items()]
    if dry_run:
        return undone
    for path in sorted(changed):
        mod_store.write_file(path, files.get(path, []))
    place = layout.place(name, "overrides")
    gone = {int(row.where.rpartition(":")[2]) for row in targets.values()}
    kept = [line for n, line in enumerate(place.read_text(encoding="utf-8").split("\n"), 1)
            if n not in gone]
    place.write_text("\n".join(kept), encoding="utf-8")
    return undone


def mod_unsplit_main(layer: str, ids: list[str], dry_run: bool) -> int:
    """`unsplit` on a mod layer (`mod_unsplit_rows`), with what it did."""
    if not ids:
        print("player-sex: unsplit needs ids", file=sys.stderr)
        return 2
    try:
        undone = mod_unsplit_rows(layer, ids, dry_run)
    except ValueError as error:
        print(f"player-sex: {error}; nothing changed", file=sys.stderr)
        return 1
    for pair in undone:
        print(f"player-sex: unsplit {pair.male} in {pair.topic}: {pair.row.where} "
              f"({pair.row.dev})" + ("" if pair.stored else ", no twin in the store"))
    print(f"player-sex: {len(undone)} splits undone"
          + (" (dry run)" if dry_run else f"; {layer}'s next build emits the lines whole"))
    return 0


def select(table: Table, spec: str) -> list[PairRow]:
    """The rows an id names: a male id or its twin's, optionally followed by
    `@<topic>`, which drops the rows whose dialogue column names another
    topic (the column is filled exactly for an INFO id reused in two
    topics, so an id in one topic keeps its row)."""
    iid, _at, topic = spec.partition("@")
    want = iid.strip().lower()
    rows = [r for r in table.rows if r.male_id.lower() == want]
    suffix = align.TWIN_SUFFIX.lower()
    if not rows and want.endswith(suffix):
        rows = [r for r in table.rows if r.male_id.lower() == want[:-len(suffix)]]
    if topic.strip():
        rows = [r for r in rows if r.dialogue.lower() in ("", topic.strip().lower())]
    return rows


def sync(table: Table, index: Index, specs: Iterable[str],
         drafts: bool = False, sex_words: SexWordRows = ()) -> list[Problem]:
    """Accept the pairs as they stand (every row, or the rows `specs` name,
    see `select`), marking them accepted; the problems that refused a row.

    With `drafts`, only the draft rows among them, plus the accepted rows
    whose two halves both moved and are both named; an id that names no
    such row is skipped, not refused. `just run finish --apply` gives the
    ids of every line a run edited, most of them unsplit or of accepted
    pairs. An accepted pair the run moved on one side only must still fail
    as `changed`, since its other half did not follow; a pair whose halves
    the run edited together was verified together, so it is accepted
    (RUN-A415 left 103 such pairs failing, TOOL-0457)."""
    refused: list[Problem] = []
    named = sorted(set(specs))
    chosen: set[int] = set()
    halves: dict[int, set[str]] = defaultdict(set)
    view = TopicView()
    for spec in named:
        rows = select(table, spec)
        if not drafts and not rows:
            refused.append(Problem("missing", spec, "no row names this id"))
        want = spec.partition("@")[0].strip().lower()
        for row in rows:
            halves[id(row)].add("male" if want == row.male_id.lower() else "female")
        chosen.update(id(row) for row in rows)
    for row in table.rows:
        both_named = halves.get(id(row)) == {"male", "female"}
        if drafts and row.state != DRAFT and not both_named:
            continue
        if named and id(row) not in chosen:
            continue
        male, why = resolve(row, index)
        if drafts and row.state != DRAFT:
            # An accepted pair: only when both halves moved, else the gate
            # keeps reporting the half that moved alone. One it cannot
            # resolve is the gate's to report too.
            if male is None or male.after() is None or len(moved(row, male)) != 2:
                continue
        if male is None:
            refused.append(Problem("missing", f"{row.where()} {row.shown()}", why))
            continue
        broken = structure(male, index, view)
        if broken:
            refused.extend(Problem(kind, f"{row.where()} {row.shown()}", detail)
                           for kind, detail in broken)
            continue
        same = sameness(row, male)
        if same:
            refused.append(Problem("identical", f"{row.where()} {row.shown()}", same))
            continue
        drift = reworded(row, male, sex_words)
        if drift:
            refused.append(Problem("reworded", f"{row.where()} {row.shown()}", drift))
            continue
        twin = male.after()
        assert twin is not None
        row.male, row.female = male_hash(male.rec, male.topic), female_hash(twin)
        row.state = ACCEPTED
    return refused


# --- split --------------------------------------------------------------------

def unesc(text: str) -> str:
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "r": "\r", "t": "\t"}.get(m.group(1), m.group(1)),
                  text)


def pc_filter(index: int, value: int) -> Record:
    return {"index": index, "filter_type": "Function", "function": align.PC_SEX,
            "comparison": "Equal", "id": "", "value": {"type": "Integer", "data": value}}


def make_pair(index: Index, male: Located, text: str,
              script: str | None = None) -> tuple[Record, list[Later]]:
    """Split one male line in place; the twin record it inserted, and the
    later plugins' lines it pointed at the twin. The twin takes `script` as
    its result script when given, else the male line's.

    The lines of the file whose prev_id is the male line now follow the
    twin. A link to a line of another plugin is left alone: that plugin
    loads its own copy, and the engine keeps it where it was. In a renamed
    topic a later plugin's line that follows the male line is pointed at the
    twin too (`relinked`).
    """
    rec = male.rec
    iid = str(rec.get("id") or "")
    if any(f.get("function") == align.PC_SEX for f in rec.get("filters") or []):
        raise ValueError(f"{iid}: already tests PcSex")
    if male.after() is not None and str(male.after().get("id")) == align.twin_id(iid):
        raise ValueError(f"{iid}: already split")
    slot = align.free_slot(rec.get("filters") or [])
    if slot is None or len(rec.get("filters") or []) >= MAX_FILTERS:
        raise ValueError(f"{iid}: no free filter slot")
    led = led_by(male.records, male.pos, iid)
    later = relinked(index, male, led)
    conflicts = later_conflicts(index, male, led, planned=True)
    early = placed_before(male.records, male.pos, led)
    if early:
        conflicts.append(", ".join(early) + " names the male line as its prev_id but sits "
                         "before it in the file; once that prev_id names the twin, the engine "
                         "reads it before the twin and moves it to the end of the topic")
    if conflicts:
        raise ValueError(f"{iid}: " + "; ".join(conflicts))
    twin = copy.deepcopy(rec)
    # The note and its pin stay with the male line they explain; the notes
    # check refuses a twin that shows them (tools/tree/notes.py#MARK).
    for key in [k for k in twin if k.startswith("_note")]:
        del twin[key]
    rec["filters"] = list(rec.get("filters") or []) + [pc_filter(slot, 0)]
    twin["filters"] = list(twin.get("filters") or []) + [pc_filter(slot, 1)]
    twin["id"] = align.twin_id(iid)
    twin["prev_id"] = rec["id"]
    twin["next_id"] = rec.get("next_id") or ""
    twin["text"] = text
    if script is not None:
        twin["script_text"] = script
    rec["next_id"] = twin["id"]
    for other in led + [x.rec for x in later]:
        other["prev_id"] = twin["id"]
    male.records.insert(male.pos + 1, twin)
    return twin, later


def current_rows(table: Table, plugin: str, topic: str,
                 recs: Iterable[Record]) -> list[tuple[PairRow, Record]]:
    """The rows of `table` whose male line is one of `recs`, lines of
    `plugin`'s `topic`, and whose recorded male hash is current.

    `split` and `unsplit` repoint such a line's prev_id, and its hash then
    goes stale though only its place moved. A row already stale (an edit
    not yet synced) is left out, so the gate still reports it.
    """
    out: list[tuple[PairRow, Record]] = []
    for rec in recs:
        iid = str(rec.get("id") or "").lower()
        for row in table.rows:
            if (row.plugin == plugin and row.male_id.lower() == iid
                    and row.dialogue.lower() in ("", topic.lower())
                    and row.male == male_hash(rec, topic)):
                out.append((row, rec))
    return out


# The columns of a `split` row, by position: the first three are required,
# an empty `text` copies the male line's, `note` defaults to "DEC-0388
# ", `male_text` and `rules` are ignored (the retired `draft` wrote
# them; kept so `script` stays the eighth column), and `script` is optional.
SPLIT_COLUMNS: tuple[str, ...] = ("plugin", "male_id", "dialogue", "text", "note",
                                  "male_text", "rules", "script")


def blank_literals(script: str) -> str:
    """A result script with its shown literals blanked: what the halves of a
    pair must share (align.player_sex_copy_of)."""
    return sub_script_literals(script, lambda _s: "")


def split_script(row: list[str], male: Record) -> str | None:
    """The twin's result script a `split` row gives in its `script` column
    (escaped as the text is), or None to copy the male line's. Refuses a
    script that differs from the male line's beyond its shown literals."""
    at = SPLIT_COLUMNS.index("script")
    if len(row) <= at or not row[at].strip():
        return None
    script = unesc(row[at])
    if blank_literals(script) != blank_literals(str(male.get("script_text") or "")):
        raise ValueError(f"{row[1]}: the script column differs from the male line's result "
                         "script beyond its shown literals (Choice labels, messages)")
    return script


def split(table: Table, index: Index, rows: list[list[str]],
          protected: Container[str] = frozenset(),
          allowed: Collection[str] = ()) -> list[str]:
    """Make each pair; the paths of the files changed.

    `rows` follow SPLIT_COLUMNS. A row's `script`, when given, is the twin's
    result script, so a Choice label can follow her sex at split time.
    `protected` holds the lower-cased `DialogueInfo:<id>` keys of the
    layer's lists of records no script rewrites (variety.protected_lists).
    A male line they name is refused unless `allowed` names its id, an
    edit the owner approved one id at a time; an allowed id that no row
    splits, or that no list names, is refused too, so a stale permission
    does not linger in a command. A twin text that agrees with %PCRace is
    refused, since the gate's `race` rule would fail it (DEC-0398(1)).
    An empty text starts the twin as the male line's text. Every row is
    checked before any is split.
    """
    wanted = {i.lower() for i in allowed}
    unused = wanted - {row[1].lower() for row in rows
                       if len(row) > 1 and f"dialogueinfo:{row[1]}".lower() in protected}
    if unused:
        raise ValueError(f"--allow-protected {', '.join(sorted(unused))}: "
                         "no row splits a protected line of that id")
    planned: list[tuple[list[str], str, str | None]] = []
    for row in rows:
        plugin, male_id, dialogue, text = (row + ["", "", "", ""])[:4]
        found = index.find(plugin, male_id, dialogue)
        if len(found) != 1:
            raise ValueError(f"{plugin} {male_id}: {len(found)} lines match")
        if not text.strip():
            text = align.esc(str(found[0].rec.get("text") or ""))
        if f"dialogueinfo:{male_id}".lower() in protected and male_id.lower() not in wanted:
            raise ValueError(f"{male_id}: a list of records no script rewrites "
                             "(variety-keep, spell-nofix) names it; split it only "
                             f"with the owner's approval, --allow-protected {male_id}")
        race = race_agreement(markers.shown(unesc(text)))
        if race:
            raise ValueError(f"{male_id}: the twin text puts " + ", ".join(f'"{r}"' for r in race)
                             + " on %PCRace, which prints one masculine name, so the gate's "
                             "`race` rule fails it; give the row's text column a reword, as "
                             "the race as a form of address (DEC-0398(1))")
        planned.append((row, unesc(text), split_script(row, found[0].rec)))
    changed_files: list[str] = []
    for row, text, script in planned:
        plugin, male_id, dialogue = row[:3]
        note = row[4] if len(row) > 4 and row[4] else "DEC-0388"
        male = index.find(plugin, male_id, dialogue)[0]
        led = led_by(male.records, male.pos, str(male.rec.get("id") or ""))
        moved = current_rows(table, male.plugin, male.topic, led)
        for x in relinked(index, male, led):
            moved += current_rows(table, x.plugin, male.topic, [x.rec])
        twin, later = make_pair(index, male, text, script)
        for other_row, other in moved:
            other_row.male = male_hash(other, male.topic)
        for x in later:
            if x.path not in changed_files:
                changed_files.append(x.path)
        # The twin moved every later line of its file down one place.
        for places in index.infos.values():
            for place in places:
                if place.path == male.path and place.pos > male.pos:
                    place.pos += 1
        table.rows.append(PairRow(plugin, str(male.rec["id"]), dialogue,
                                  male_hash(male.rec, male.topic), female_hash(twin), DRAFT,
                                  note))
        if male.path not in changed_files:
            changed_files.append(male.path)
    return changed_files


# --- reslot -------------------------------------------------------------------

def reslot(table: Table, index: Index, specs: Iterable[str],
           protected: Container[str] = frozenset(),
           allowed: Collection[str] = ()) -> tuple[list[str], list[PairRow]]:
    """Move the `PcSex` filter of each pair (every row, or the rows `specs`
    name, see `select`) that shares its slot with another filter of its
    line to `align.free_slot` of the other filters, on both halves; the
    paths of the files changed and the rows moved.

    Only the slot moves, so a row whose recorded male hash was current gets
    the new one and keeps its state; a stale row stays stale, and the gate
    still reports it. Refuses the whole list (nothing changed) for an id
    no row names, a pair that is not PcSex 0 and 1 in its last filters, a
    line whose other filters share a slot, and a male line `protected`
    names unless `allowed` names its id (as `split`); an allowed id that
    names no protected pair this call moves is refused too."""
    wanted = {i.lower() for i in allowed}
    named = sorted(set(specs))
    chosen: set[int] = set()
    for spec in named:
        rows = select(table, spec)
        if not rows:
            raise ValueError(f"{spec}: no row names this id")
        chosen.update(id(row) for row in rows)
    planned: list[tuple[PairRow, Located, int]] = []
    for row in table.rows:
        if named and id(row) not in chosen:
            continue
        male, why = resolve(row, index)
        if male is None:
            raise ValueError(f"{row.shown()}: {why}")
        twin = male.after()
        if twin is None or align.pc_sex(male.rec) != 0 or align.pc_sex(twin) != 1:
            raise ValueError(f"{row.shown()}: not followed by its twin with PcSex 0 and 1")
        filters = male.rec.get("filters") or []
        others = filters[:-1]
        slot = filters[-1].get("index")
        if slot not in {f.get("index") for f in others} \
                and (twin.get("filters") or [])[-1].get("index") == slot:
            continue
        if align.shared_slots(others):
            raise ValueError(f"{row.shown()}: filters other than PcSex share a slot")
        free = align.free_slot(others)
        if free is None:
            raise ValueError(f"{row.shown()}: no free filter slot")
        if f"dialogueinfo:{row.male_id}".lower() in protected and row.male_id.lower() not in wanted:
            raise ValueError(f"{row.male_id}: a list of records no script rewrites "
                             "(variety-keep, spell-nofix) names it; reslot it only with "
                             f"the owner's approval, --allow-protected {row.male_id}")
        planned.append((row, male, free))
    unused = wanted - {row.male_id.lower() for row, _male, _free in planned
                       if f"dialogueinfo:{row.male_id}".lower() in protected}
    if unused:
        raise ValueError(f"--allow-protected {', '.join(sorted(unused))}: "
                         "no pair reslotted here is a protected line of that id")
    changed_files: list[str] = []
    for row, male, free in planned:
        twin = male.after()
        assert twin is not None
        current = row.male == male_hash(male.rec, male.topic)
        for rec in (male.rec, twin):
            rec["filters"][-1]["index"] = free
        if current:
            row.male = male_hash(male.rec, male.topic)
        if male.path not in changed_files:
            changed_files.append(male.path)
    return changed_files, [row for row, _male, _free in planned]


# --- unsplit ------------------------------------------------------------------

@dataclass(frozen=True)
class Undone:
    """One pair `unsplit` removed: where it was, and the explicit link forms
    its twin carried."""
    row: PairRow
    topic: str
    forms: list[str]
    clip: str = ""


def sound_key(sound: str) -> str:
    """The clip key of a sound path, as tools/voice/voice_stale.py#clip_key
    gives it (not imported: the gate stays off the voice modules)."""
    parts = sound.replace("\\", "/").split("/")
    return "/".join(parts[1:] if parts[0].lower() == "vo" else parts)


def twin_clip(male: Record) -> str:
    """The clip key of the path a voiced twin of `male` plays once it has
    its own clip (align.twin_sound_path); "" for an unvoiced line."""
    sound = str(male.get("sound_path") or "")
    return sound_key(align.twin_sound_path(sound)) if sound else ""


@dataclass(frozen=True)
class ClipLeft:
    """A twin clip `unsplit` left without its pair: deleted (`dropped`, None
    when no file or entry stood there), or kept for the lines that still
    play it (`users`)."""
    key: str
    dropped: clips.Dropped | None
    users: list[str]


def clip_users(index: Index, key: str) -> list[str]:
    """The ids of the live lines of `index` whose sound path is clip `key`,
    case folded as the engine finds files."""
    want = key.casefold()
    return [str(place.rec.get("id") or "") for places in index.infos.values()
            for place in places
            if sound_key(str(place.rec.get("sound_path") or "")).casefold() == want]


def drop_twin_clips(undone: list[Undone], index: Index, audio_root: Path,
                    voices: store.Store, cache: audio.AudioCache | None = None,
                    dry_run: bool = False) -> list[ClipLeft]:
    """Delete the own clips of the twins `undone` removed, by
    tools/voice/clips.py#drop, unless a line of `index` (as `unsplit` left
    it) still plays one.

    A removed pair's twin clip goes wherever the twin sat: a clip can stand
    on the twin path while the twin still plays the male clip (a promote
    that failed halfway, a hand edit). `drop` is called with no voiced
    lines, since it would move a twin that is not being undone back to the
    male path; a clip another line still plays is kept for it. Rejected: a
    second delete routine here (`clips.drop` already knows the file's
    spelling, the provenance key, the candidate and the cache; two copies
    would drift)."""
    from tools.voice import clips
    out: list[ClipLeft] = []
    for key in dict.fromkeys(pair.clip for pair in undone if pair.clip):
        users = clip_users(index, key)
        if users:
            out.append(ClipLeft(key, None, users))
            continue
        done = clips.drop(key, [], audio_root, voices, cache, dry_run)
        out.append(ClipLeft(key, done if done.file is not None or done.entry else None, []))
    return out


def row_for(table: Table, spec: str) -> PairRow:
    """The one row an id names (`select`)."""
    rows = select(table, spec)
    if len(rows) != 1:
        raise ValueError(f"{spec}: {len(rows)} rows name it" + (
            "; name its topic as <id>@<topic>" if rows else " (not split, or already undone)"))
    return rows[0]


def unsplit_pair(index: Index, male: Located) -> tuple[Record, list[Later]]:
    """Undo one split in place, the inverse of make_pair; the deleted twin,
    and the later plugins' lines it pointed back at the male line."""
    rec = male.rec
    twin = male.after()
    iid = str(rec.get("id") or "")
    if not align.is_split_male(rec, twin) or twin is None or align.pc_sex(twin) != 1:
        raise ValueError(f"{iid}: not followed by its twin with PcSex 0 and 1")
    if twin.get("prev_id") != rec.get("id") or rec.get("next_id") != twin.get("id"):
        raise ValueError(f"{iid}: M.next_id and F.prev_id do not name each other")
    led = led_by(male.records, male.pos, str(twin.get("id") or ""))
    later = later_led(index, male, str(twin.get("id") or ""))
    restored = align.unsplit([rec, twin])[0]
    restored["next_id"] = twin.get("next_id") or ""
    male.records[male.pos] = restored
    for other in led + [x.rec for x in later]:
        other["prev_id"] = restored["id"]
    del male.records[male.pos + 1]
    for places in index.infos.values():
        places[:] = [p for p in places if not (p.path == male.path and p.pos == male.pos + 1)]
        for place in places:
            if place.path == male.path and place.pos > male.pos + 1:
                place.pos -= 1
    return twin, later


def unsplit(table: Table, index: Index, ids: list[str]) -> tuple[list[str], list[Undone]]:
    """Undo the pairs of `ids`; the paths of the files changed, and the pairs.

    Refuses the whole list (nothing changed) when an id names no single row
    or line, so a typo cannot leave half a run undone.
    """
    targets: list[tuple[PairRow, Located]] = []
    for iid in ids:
        row = row_for(table, iid)
        male, why = resolve(row, index)
        if male is None:
            raise ValueError(f"{iid}: {why}")
        if any(row is seen for seen, _ in targets):
            raise ValueError(f"{iid}: named twice")
        targets.append((row, male))
    changed_files: list[str] = []
    undone: list[Undone] = []
    for row, _ in targets:
        # Positions moved under earlier undos in the same file: look again.
        male, _why = resolve(row, index)
        assert male is not None
        twin_id = str((male.after() or {}).get("id") or "")
        moved = current_rows(table, male.plugin, male.topic,
                             led_by(male.records, male.pos, twin_id))
        for x in later_led(index, male, twin_id):
            moved += current_rows(table, x.plugin, male.topic, [x.rec])
        twin, later = unsplit_pair(index, male)
        for other_row, other in moved:
            other_row.male = male_hash(other, male.topic)
        for x in later:
            if x.path not in changed_files:
                changed_files.append(x.path)
        table.rows.remove(row)
        forms = [form for _beg, _end, form in markers.explicit(str(twin.get("text") or ""))]
        undone.append(Undone(row, male.topic, forms, twin_clip(male.rec)))
        if male.path not in changed_files:
            changed_files.append(male.path)
    return changed_files, undone


def write_json(path: str, records: list[Record]) -> None:
    with open(path, "w", encoding="utf-8") as stream:
        json.dump(records, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def read_tsv(path: str) -> list[list[str]]:
    rows: list[list[str]] = []
    with open(path, encoding="utf-8") as stream:
        for raw in stream:
            body = raw.rstrip("\n")
            if body.strip() and not body.lstrip().startswith("#"):
                rows.append(body.split("\t"))
    return rows


def read_ids(path: str) -> list[str]:
    """The ids of an ids file: one per line, "#" comments and blanks skipped."""
    ids: list[str] = []
    with open(path, encoding="utf-8") as stream:
        for raw in stream:
            body = raw.split("#", 1)[0].strip()
            if body:
                ids.append(body)
    return ids


def report_twin_clips(undone: list[Undone], index: Index, layer: str, dry_run: bool) -> None:
    """Drop the layer's twin clips `unsplit` orphaned (drop_twin_clips) and
    say what happened to each."""
    if not any(pair.clip for pair in undone):
        return
    from tools.voice.ui import audio, store
    layout = tree()
    work = layout.tmp(layer)
    voices = store.Store(work, layout.place(layer, "characters"),
                         layout.place(layer, "voice-provenance"))
    cache = audio.AudioCache(work / "voice-audio-cache.json")
    verb = "would drop" if dry_run else "dropped"
    for left in drop_twin_clips(undone, index, layout.place(layer, "audio"), voices, cache,
                                dry_run):
        if left.users:
            print(f"player-sex: kept twin clip {left.key}, still played by "
                  + ", ".join(left.users))
        elif left.dropped is not None:
            done = left.dropped
            print(f"player-sex: {verb} twin clip {done.key}"
                  + ("" if done.file else " (no file)")
                  + ("" if done.entry else " (no provenance)")
                  + (", its promoted candidate" if done.candidate else ""))
    if not dry_run:
        cache.save()


def run_sync(table: Table, index: Index, ids: list[str], dry_run: bool,
             drafts: bool = False, sex_words: SexWordRows = ()) -> int:
    """The `sync` command: accept, report, and write the table unless
    `dry_run`; the exit status."""
    refused = sync(table, index, ids, drafts, sex_words)
    for problem in refused:
        print(problem.line())
    if not dry_run:
        write_table(table)
    print(f"player-sex: {'would sync' if dry_run else 'synced'}, {len(refused)} refused")
    return 1 if refused else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0], allow_abbrev=False)
    parser.add_argument("command", choices=("check", "sync", "split", "unsplit", "reslot"))
    parser.add_argument("args", nargs="*")
    parser.add_argument("--layer", default="", help="the layer (default: the root layer)")
    parser.add_argument("--dry-run", action="store_true",
                        help="sync, split, unsplit, reslot: report, change nothing")
    parser.add_argument("--ids-file", help="sync, unsplit, reslot: also the ids of this file")
    parser.add_argument("--drafts", action="store_true",
                        help="sync: only the draft rows; an id naming none is skipped")
    parser.add_argument("--allow-protected", action="append", default=[], metavar="ID",
                        help="split, reslot: a male line a protected list names that the "
                             "owner approved editing; repeatable")
    args = parser.parse_args(argv)
    ids = list(args.args)
    if args.ids_file:
        if args.command not in ("sync", "unsplit", "reslot"):
            parser.error("--ids-file is for sync, unsplit and reslot")
        ids += read_ids(args.ids_file)
        if not ids and not args.drafts:
            parser.error(f"{args.ids_file} names no id")
    # A run's list names a line once per item of it (module doc).
    ids = list({spec.strip().lower(): spec for spec in ids}.values())
    if args.allow_protected and args.command not in ("split", "reslot"):
        parser.error("--allow-protected is for split and reslot")
    layout = tree()
    layer = layout.layer(args.layer).id
    if layout.layer(layer).mod is not None:
        if args.command == "unsplit":
            return mod_unsplit_main(layer, ids, args.dry_run)
        if args.command != "check":
            print(f"player-sex: {layer} is a mod layer; only check and unsplit apply",
                  file=sys.stderr)
            return 1
        from tools.mods.renames import Maps  # noqa: E402
        maps = Maps(layout, layer, world=False)
        table, index = mod_pairs(layer, maps)
        extra: list[Problem] = mod_unsplit(layer, index, maps)
    else:
        table = read_table(str(layout.place(layer, "player-sex-pairs")))
        index = layer_index(layer)
        extra = []
    if args.command == "check":
        problems = check(table, index, sex_word_rows(layer)) + extra
        for problem in problems:
            print(problem.line())
        print(f"player-sex: {len(problems)} problems, {len(table.rows)} pairs")
        return 1 if problems else 0
    if args.drafts and args.command != "sync":
        parser.error("--drafts is for sync")
    if args.command == "sync":
        if args.drafts and args.ids_file and not ids:
            print("player-sex: no id to sync")
            return 0
        return run_sync(table, index, ids, args.dry_run, args.drafts, sex_word_rows(layer))
    if args.command == "unsplit":
        if not ids:
            parser.error("unsplit needs ids")
        try:
            changed_files, undone = unsplit(table, index, ids)
        except ValueError as error:
            print(f"player-sex: {error}; nothing changed", file=sys.stderr)
            return 1
        for pair in undone:
            print(f"player-sex: unsplit {pair.row.shown()} in {pair.topic}"
                  + (f" (its twin marked: {', '.join(pair.forms)})" if pair.forms else ""))
        if not args.dry_run:
            for path in changed_files:
                write_json(path, index.files[path])
            write_table(table)
        print(f"player-sex: {len(undone)} pairs undone, {len(changed_files)} files"
              + (" would change" if args.dry_run else " changed"))
        report_twin_clips(undone, index, layer, args.dry_run)
        return 0
    from tools.checks import variety
    protected = variety.read_skip(variety.protected_lists(layer))
    if args.command == "reslot":
        try:
            changed_files, moved = reslot(table, index, ids, protected, args.allow_protected)
        except ValueError as error:
            print(f"player-sex: {error}; nothing changed", file=sys.stderr)
            return 1
        for row in moved:
            print(f"player-sex: reslot {row.shown()}")
        if not args.dry_run:
            for path in changed_files:
                write_json(path, index.files[path])
            write_table(table)
        print(f"player-sex: {len(moved)} pairs reslotted, {len(changed_files)} files"
              + (" would change" if args.dry_run else " changed"))
        return 0
    if len(args.args) != 1:
        parser.error("split needs <in.tsv>")
    try:
        changed_files = split(table, index, read_tsv(args.args[0]), protected,
                              args.allow_protected)
    except ValueError as error:
        print(f"player-sex: {error}; nothing changed", file=sys.stderr)
        return 1
    if not args.dry_run:
        for path in changed_files:
            write_json(path, index.files[path])
        write_table(table)
    print(f"player-sex: {len(changed_files)} files"
          + (" would change" if args.dry_run else " changed"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
