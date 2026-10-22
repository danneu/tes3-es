#!/usr/bin/env python3
"""Lines split by player sex: the pair table, its gate, and the tools around it.

Usage:
    python3 -m tools.checks.player_sex check [--layer <id>]
    python3 -m tools.checks.player_sex sync  [--layer <id>] [<id>...] [--ids-file <path>] [--dry-run]
    python3 -m tools.checks.player_sex unsplit [--layer <id>] [<id>...] [--ids-file <path>] [--dry-run]
    python3 -m tools.checks.player_sex draft [--layer <id>] <in.tsv> <out.tsv>
    python3 -m tools.checks.player_sex split [--layer <id>] <in.tsv> [--dry-run]
                                             [--allow-protected <id>]...

DECISIONS 388 splits a Topic, Greeting, Persuasion or Voice line that
genders the player into two stored lines. The male line M keeps its id and
gains a last filter `PcSex Equal 0`; its female twin F has the id M + "F"
(align.twin_id), the same filter set to 1, and follows M directly, with
`prev_id` M (placement P2 of docs/plans/20261015-player-sex-split-design.md
section 5). Everything else that decides when and how the line fires is the
same in both, and so is the result script but for its shown literals
(align.player_sex_copy_of).

The layer's `player-sex-pairs` table (tools/layout.py) lists every pair:
plugin (the plugin directory), male_id, dialogue (the topic, only for an
INFO id Bethesda reused in two topics; empty otherwise, so a topic rename
leaves the row alone), male and female (the hashes each half was accepted
with, `male_hash`, `female_hash`), state, note. Its own reader: the dialogue
column may be empty. The state is `draft` from `split` until `sync` accepts
the pair, then `accepted`: a run commits its draft twins before the writers
review them, and many drafts still say what the male line says.

`check` is the gate. It reports, one line each:
  missing     a row whose male line is not in its plugin, or is in two
              topics while the row names none;
  kind        a pair in a Journal topic (no filter is evaluated there);
  twin        a row whose male line is not followed by its twin;
  filters     the halves' last slots are not PcSex 0 and 1, the slot is
              past the sixth (the Construction Set's limit), the male line
              tests PcSex elsewhere too, or the twin's other filters differ;
  fields      the halves differ in speaker, data, sound, flags or result
              script beyond its shown literals; a voiced twin may sit on
              its own sound path instead (align.twin_sound, DECISIONS
              399(3));
  race        the twin puts an article or adjective on %PCRace ("una
              %PCRace", "%PCRace lista"): a race name prints in its one
              masculine form, so nothing agrees across it (DECISIONS
              398(1), `race_agreement`);
  article     the twin made a word feminine but kept the masculine
              determiner the male line has before it ("a un asesina" for
              "a un asesino"; `article_agreement`);
  order      the chain is broken: F.prev_id is not M, M.next_id is not F,
              another line of M's topic names M as its prev_id, a line
              whose prev_id is F sits before F in the file (placed_before),
              or a later plugin would reorder the pair (later_conflicts);
  changed     a half's text, script, filters or place changed since the
              pair was last accepted; the message names the half that moved,
              so an edit to M that F did not follow is caught;
  identical   an accepted pair whose twin says what its male line says
              (text and result script, `identical`), unless the note starts
              "identical:" and says why; or a note that starts so on a pair
              that differs. A draft is exempt until its sync;
  unlisted    a female twin (an id ending in "F") no row names;
  duplicate   two rows for one line.
Summary:
    player-sex: N problems, P pairs
Exit 1 on any problem.

`sync` accepts the pairs as they stand: it rewrites the hashes of every row
(or of the rows the ids given name) whose pair has no problem but `changed`,
marks it accepted, and refuses the others and any id given that names no
row. `--dry-run` reports the same and writes nothing.

The chain is the prev_id links, not the order of the file, and a prev_id may
name a line of another plugin; `split` and `unsplit` change only the links
of the male line's own topic file (make_pair).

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

Both take the ids as arguments or from `--ids-file` (one id per line; blank
lines and "#" comments are skipped).

`draft` proposes a female text for each male line of a TSV (plugin, male_id,
dialogue, ...; extra columns are ignored) by the substitutions of the
layer's `player-sex-words` table (masculine, feminine, note: whole words,
case-insensitive, the first letter's case kept, longest first). A
determiner before a swapped word agrees with it, through "buen" or
"gran" ("un hermano" -> "una hermana", "un buen amigo" -> "una buena
amiga"), and so does an adjective or participle right after it ("la
Encarnada profetizado" -> "profetizada", `agree_after`); a match that is
not the player stays (`about_player`:
after "tu" or "su", after the speaker's own "estoy" or "soy", before a
name, and "señor" before another word). It writes the TSV `split` reads,
with the male text and the rules used beside the draft; the rules column
also names, as "left:<hit>", each hit of the scan
(tools/checks/player_sex_scan.py#hits_2p) the draft still holds, a word the
table has no row for; as "unchanged:<word>" each word the draft let
through that a writer must look at, a scan hit's word whose hit no longer
matches or a noun in apposition to a swapped address ("Bienvenida,
argoniano", `unchanged_words`); and as "race:<words>" each agreement with %PCRace
the draft holds (`race_agreement`), which `split` refuses. A line the
layer's `player-sex-reviewed` table holds as a twin also has that row's
words made feminine where the table left them (`audit_draft`), as
"audit:<piece>><feminine>", or named as "left:audit:<piece>". The draft is
for a writer to correct; nothing applies it but `split`.

`split` reads plugin, male_id, dialogue, text (the reviewed female text,
escaped as aligned.tsv escapes it), an optional note, and an optional
eighth column `script`, after `draft`'s male_text and rules (SPLIT_COLUMNS):
the twin's result script, escaped the same way, when a Choice label
changes; empty, the twin copies the male line's. A script that differs
beyond its shown literals is refused. It makes each pair in
the plugins (the male filter, the twin, the chain) and adds its table row
with fresh hashes, as a draft. A twin text that agrees with %PCRace is
refused, since the gate's `race` rule would fail it. A line of the file whose prev_id is the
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
import functools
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
from tools.tree import align, keeps, markers
from tools.tree.literals import sub_script_literals

if TYPE_CHECKING:
    from tools.checks.player_sex_review import Reviewed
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
WORD_COLUMNS: tuple[str, ...] = ("masculine", "feminine", "note")
# The dialogue kinds a line may be split in: the window's spoken kinds and
# the Voice barks (DECISIONS 388(1), (3)). A journal stage is the first info
# of its index, with no filter evaluated, so it cannot be split.
SPLIT_KINDS: frozenset[str] = frozenset({"Topic", "Greeting", "Persuasion", "Voice"})
# The Construction Set writes a filter slot as one digit and offers six.
MAX_FILTERS = 6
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
    "# Lines split by player sex (DECISIONS 388), read by tools/checks/player_sex.py.",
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


def placed_before(records: list[Record], pos: int, led: Iterable[Record]) -> list[str]:
    """The ids of the lines of `led` that the file holds before position `pos`.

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
    return [str(r.get("id") or "") for r in records[:pos] if id(r) in wanted]


def later_conflicts(index: Index, male: Located, led: Iterable[Record]) -> list[str]:
    """How a plugin loading after the male line's would break its pair.

    Every Spanish plugin loads after the English masters, and the engine
    moves an info only when its prev_id differs from the one it holds. So
    the new twin lands right after its male line, and a line X a later
    plugin keeps at its master's prev_id, the male line, stays after the
    twin. Three cases break the pair: a later plugin redefines the male
    line (its filters replace the `PcSex` slot); it redefines a line the
    split chained after the twin (`led`) back to the male line, between the
    halves; or it keeps such an X while `led` is not empty, so the lines of
    `led` jump ahead of X, out of the English order.
    """
    out: list[str] = []
    iid = str(male.rec.get("id") or "")
    led_ids = {str(r.get("id") or "").lower() for r in led}
    for plugin in index.later(male):
        if index.find(plugin, iid, male.topic):
            out.append(f"{plugin} redefines the male line, so its filters replace the split's")
        place = index.topics.get((plugin, male.topic.lower()))
        if place is None:
            continue
        for other in led_by(index.files[place[0]], place[1], iid):
            oid = str(other.get("id") or "")
            if oid.lower() in led_ids:
                out.append(f"{plugin} redefines {oid} with prev_id the male line, "
                           "so the engine puts it between the halves")
            elif led_ids:
                out.append(f"{plugin}'s {oid} also follows the male line, so "
                           + ", ".join(sorted(led_ids)) + " after the twin would jump ahead of it")
    return out


def dialogue_files(directory: Path) -> Iterator[Path]:
    for group in sorted(directory.iterdir()):
        if group.is_dir() and group.name.endswith("_Dialogue"):
            yield from sorted(group.glob("*.json"))


def index_dirs(dirs: Iterable[Path]) -> Index:
    index = Index()
    for directory in dirs:
        plugin = directory.name
        index.plugins.append(plugin)
        for path in dialogue_files(directory):
            records: list[Record] = align.read_json(str(path))
            index.files[str(path)] = records
            topic, kind = "", ""
            for pos, rec in enumerate(records):
                if rec.get("type") == "Dialogue":
                    topic, kind = str(rec.get("id") or ""), str(rec.get("dialogue_type") or "")
                    index.topics[(plugin, topic.lower())] = (str(path), pos)
                elif rec.get("type") == "DialogueInfo" and not align.deleted(rec):
                    index.infos[(plugin, str(rec.get("id") or "").lower())].append(
                        Located(plugin, topic, kind, str(path), records, pos))
    return index


def layer_index(layer: str | None) -> Index:
    return index_dirs(tree().plugin_dirs(layer))


# --- the gate -----------------------------------------------------------------

@dataclass(frozen=True)
class Problem:
    kind: str
    where: str
    detail: str

    def line(self) -> str:
        return f"player-sex: {self.kind} {self.where} -- {self.detail}"


def structure(male: Located, index: Index) -> list[tuple[str, str]]:
    """(kind, detail) for every way a pair breaks the split's shape."""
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
    # A voiced twin plays its male line's clip until the owner makes its own,
    # then sits on its own path (align.twin_sound, DECISIONS 399(3)).
    differ = [f for f in SHARED_FIELDS if f != "sound_path" and rec.get(f) != twin.get(f)]
    if align.twin_sound(twin, rec) == "other":
        differ.append("sound_path")
    if differ:
        out.append(("fields", "the halves differ in " + ", ".join(differ)))
    elif not out and align.player_sex_copy_of(twin, rec) is None:
        out.append(("fields", "the result scripts differ beyond their shown literals"))
    if twin.get("prev_id") != rec.get("id") or rec.get("next_id") != twin.get("id"):
        out.append(("order", "M.next_id and F.prev_id must name each other"))
    for other in led_by(male.records, male.pos, str(rec.get("id") or "")):
        if other is not twin:
            out.append(("order", f"{other.get('id')} names the male line as its prev_id, "
                                 "so the engine puts it between the halves"))
    led = led_by(male.records, male.pos, str(twin.get("id") or ""))
    for early in placed_before(male.records, male.pos + 1, led):
        out.append(("order", f"{early} names the twin as its prev_id but sits before it in "
                             "the file, so the engine moves it to the end of the topic"))
    out.extend(("order", detail) for detail in later_conflicts(index, male, led))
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


def changed(row: PairRow, male: Located) -> str:
    """Which half moved since the row was accepted, or ""."""
    twin = male.after()
    assert twin is not None
    moved = [name for name, recorded, current in
             (("male", row.male, male_hash(male.rec, male.topic)),
              ("female", row.female, female_hash(twin)))
             if recorded != current]
    if moved == ["male"]:
        return "the male line changed alone; make the twin follow, then sync"
    if moved == ["female"]:
        return "the female twin changed alone; check it against the male line, then sync"
    if moved:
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
# adverbs and pronouns.
RACE_FUNCTION: frozenset[str] = frozenset({
    "para", "como", "contra", "hasta", "nada", "ahora", "cada", "algo", "eso", "esto",
    "aquello", "nunca", "pero", "tampoco", "luego", "solo", "sola"})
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
# after them: "a un asesino" -> "a una asesina" (STATUS A384, where seven twins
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
    ("el ama", STRESSED_A)."""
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


def check(table: Table, index: Index) -> list[Problem]:
    problems: list[Problem] = []
    listed: set[tuple[str, str]] = set()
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
        broken = structure(male, index)
        for kind, detail in broken:
            problems.append(Problem(kind, f"{row.where()} {row.shown()}", detail))
        if not any(kind == "twin" for kind, _ in broken):
            twin = male.after()
            for found in race_agreement(str((twin or {}).get("text") or "")):
                problems.append(Problem("race", f"{row.where()} {row.shown()}",
                                        f"\"{found}\" agrees with %PCRace, which prints one "
                                        "masculine name; reword it (DECISIONS 398(1))"))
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


def sync(table: Table, index: Index, specs: Iterable[str]) -> list[Problem]:
    """Accept the pairs as they stand (every row, or the rows `specs` name,
    see `select`), marking them accepted; the problems that refused a row."""
    refused: list[Problem] = []
    named = sorted(set(specs))
    chosen: set[int] = set()
    for spec in named:
        rows = select(table, spec)
        if not rows:
            refused.append(Problem("missing", spec, "no row names this id"))
        chosen.update(id(row) for row in rows)
    for row in table.rows:
        if named and id(row) not in chosen:
            continue
        male, why = resolve(row, index)
        if male is None:
            refused.append(Problem("missing", f"{row.where()} {row.shown()}", why))
            continue
        broken = structure(male, index)
        if broken:
            refused.extend(Problem(kind, f"{row.where()} {row.shown()}", detail)
                           for kind, detail in broken)
            continue
        same = sameness(row, male)
        if same:
            refused.append(Problem("identical", f"{row.where()} {row.shown()}", same))
            continue
        twin = male.after()
        assert twin is not None
        row.male, row.female = male_hash(male.rec, male.topic), female_hash(twin)
        row.state = ACCEPTED
    return refused


# --- drafts -------------------------------------------------------------------

@dataclass(frozen=True)
class Swap:
    masculine: str
    feminine: str
    pattern: re.Pattern[str]


def read_words(paths: Iterable[Path]) -> list[Swap]:
    """The substitution rows along the ancestry, longest masculine first."""
    swaps: list[Swap] = []
    for path in paths:
        for row in keeps.read(str(path), WORD_COLUMNS).rows.values():
            masculine, feminine = row.values
            pattern = re.compile(r"(?<![\w@])" + re.escape(masculine) + r"(?![\w#])", re.I)
            swaps.append(Swap(masculine, feminine, pattern))
    return sorted(swaps, key=lambda s: (-len(s.masculine), s.masculine.lower()))


# A determiner right before a swapped noun agrees with it: "como a un
# hermano" -> "como a una hermana" (STATUS A363).
FEMININE_DETERMINERS: dict[str, str] = {
    "un": "una", "el": "la", "del": "de la", "al": "a la", "este": "esta", "ese": "esa",
    "aquel": "aquella", "otro": "otra", "algún": "alguna", "ningún": "ninguna",
    "nuestro": "nuestra", "vuestro": "vuestra", "buen": "buena"}
DETERMINER_BEFORE = re.compile(
    r"(?<![\w@])(" + "|".join(FEMININE_DETERMINERS) + r")(\s+)$", re.IGNORECASE)
# An invariable adjective a determiner agrees across: "un gran amigo".
INVARIABLE_BEFORE = re.compile(r"(?<![\w@])gran(\s+)$", re.IGNORECASE)
# Someone else's: "tu hermano", "su amigo" name a third person.
OTHERS_BEFORE = re.compile(r"(?<![\w@])(?:su|sus|tu|tus)\s+$", re.IGNORECASE)
# A name right after the word: "mi buen amigo Caius" (STATUS A358).
NAME_AFTER = re.compile(r"\s+[A-ZÁÉÍÓÚÜÑ]")
# Words that gender the player only as an address, closed by punctuation or
# a placeholder: before a word, "señor" is a title or a subject ("un señor
# daedra", "mi señor te ve"; STATUS A363), and so is a race or status noun
# ("un orco me atacó"; STATUS A373).
WORD_AFTER = re.compile(r"\s+[^\W\d_]")


@functools.cache
def address_only() -> frozenset[str]:
    """The words a swap leaves before another word: "señor" and the scan's
    address nouns (tools/checks/player_sex_scan.py#ADDRESS_NOUNS)."""
    from tools.checks.player_sex_scan import ADDRESS_NOUNS
    return frozenset({"señor", *ADDRESS_NOUNS})


@functools.cache
def speaker_before() -> re.Pattern[str]:
    """A first-person copula and its degree words right before a word: the
    speaker's own state, "estoy demasiado cansado" (STATUS A363). The verbs
    are the scan's (tools/checks/player_sex_scan.py#PC1)."""
    from tools.checks.player_sex_scan import DEGREE, PC1
    return re.compile(rf"(?<![\w@])(?:{PC1})\s+{DEGREE}$", re.IGNORECASE)


def about_player(before: str, after: str, swap: Swap) -> bool:
    """Whether a match of `swap` between `before` and `after` may be the
    player: not someone else's ("tu hermano"), not the speaker ("estoy
    cansado"), not before a name ("amigo Caius"), and an address-only word
    not before another word ("señor daedra")."""
    if OTHERS_BEFORE.search(before) or speaker_before().search(before):
        return False
    if NAME_AFTER.match(after) and not after.lstrip().startswith("%"):
        return False
    return not (swap.masculine.lower() in address_only() and WORD_AFTER.match(after))


def cased(word: str, like: str) -> str:
    """`word` with the first letter's case of `like`, past a leading "@"."""
    if not like[:1].isupper():
        return word
    at = 1 if word.startswith("@") else 0
    return word[:at] + word[at:at + 1].upper() + word[at + 1:]


def agree_before(head: str) -> str:
    """`head`, the text right before a swapped word, with the determiners
    that end it made feminine, walking back over each one and over an
    invariable "gran": "un buen" -> "una buena", "del gran" -> "de la gran"."""
    end = len(head)
    tail = ""
    while True:
        part = head[:end]
        same = INVARIABLE_BEFORE.search(part)
        if same:
            tail = part[same.start():] + tail
            end = same.start()
            continue
        det = DETERMINER_BEFORE.search(part)
        if det is None:
            return part + tail
        tail = cased(FEMININE_DETERMINERS[det.group(1).lower()], det.group(1)) + det.group(2) + tail
        end = det.start()


# The word right after a swapped one, past spaces only: an adjective or
# participle that agrees with it ("la Encarnada profetizado" -> "profetizada",
# STATUS A366). Lower case, so a name stays.
WORD_AFTER_SWAP = re.compile(r"(\s+)([a-záéíóúüñ]{2,}?)(os|o)(?![\w#])")


@functools.cache
def not_agreeing() -> frozenset[str]:
    """Words in -o/-os that do not agree with a noun before them: the scan's
    STOP words ("como", "todo") and nouns of one gender (FIXED_NOUNS), but
    for the speaker's "mío", which does ("amiga mía")."""
    from tools.checks.player_sex_scan import FIXED_NOUNS, STOP
    return (STOP | FIXED_NOUNS) - {"mío"}


def agree_after(tail: str) -> tuple[str, int]:
    """(the feminine of the adjective or participle that starts `tail`, the
    text right after a swapped word, with the spaces before it; how many
    characters of `tail` it replaces): " profetizado" -> " profetizada",
    " mío" -> " mía". ("", 0) when no such word starts it: a gerund, a STOP
    word or a fixed noun stays."""
    from tools.checks.player_sex_scan import GERUND
    m = WORD_AFTER_SWAP.match(tail)
    if m is None:
        return "", 0
    word = m.group(2) + m.group(3)
    if word in not_agreeing() or GERUND.search(word):
        return "", 0
    return m.group(1) + m.group(2) + ("as" if m.group(3) == "os" else "a"), m.end()


def swap_plain(plain: str, swap: Swap, linked: bool) -> tuple[str, bool]:
    """One row applied to text outside the markers; whether it changed any.

    A match that `about_player` rules out stays; the determiners right before
    a swapped word agree with it (`agree_before`), and so does an adjective
    or participle right after it (`agree_after`).
    """
    word = swap.feminine if linked else markers.shown(swap.feminine)
    pieces: list[str] = []
    pos = 0
    for m in swap.pattern.finditer(plain):
        if not about_player(plain[:m.start()], plain[m.end():], swap):
            continue
        if m.start() < pos:
            continue  # the word `agree_after` already made feminine
        after, used = agree_after(plain[m.end():])
        pieces.append(agree_before(plain[pos:m.start()]) + cased(word, m.group(0)) + after)
        pos = m.end() + used
    if not pieces:
        return plain, False
    pieces.append(plain[pos:])
    return "".join(pieces), True


def draft(text: str, swaps: list[Swap], linked: bool) -> tuple[str, list[str]]:
    """(the drafted female text, the rules applied).

    A feminine form may carry an explicit link (`@forastera#`); in a line
    the engine does not parse for links (`linked` false, a Voice bark) the
    marks are dropped. A rule never applies inside a marker it wrote, nor
    where `about_player` says the word is someone else.
    """
    used: list[str] = []
    out = text
    for swap in swaps:
        protected = markers.explicit(out)
        pieces: list[str] = []
        pos = 0
        hit = False
        for beg, end, _form in protected + [(len(out), len(out), "")]:
            new, changed_here = swap_plain(out[pos:beg], swap, linked)
            hit = hit or changed_here
            pieces.append(new + out[beg:end])
            pos = end
        if hit:
            used.append(f"{swap.masculine}>{swap.feminine}")
            out = "".join(pieces)
    return out, used


def draft_rows(rows: list[list[str]], index: Index, swaps: list[Swap],
               reviewed: Reviewed | None = None) -> list[list[str]]:
    """The `split` TSV for the given (plugin, male_id, dialogue) rows. A line
    the reviewed table holds as a twin also has its `words` drafted
    (`audit_draft`), after the words table."""
    out: list[list[str]] = []
    for row in rows:
        plugin, male_id, dialogue = (row + ["", "", ""])[:3]
        found = index.find(plugin, male_id, dialogue)
        if len(found) != 1:
            raise ValueError(f"{plugin} {male_id}: {len(found)} lines match")
        male = found[0]
        text = str(male.rec.get("text") or "")
        proposal, used = draft(text, swaps, male.kind in markers.MARKED_KINDS)
        verdict = reviewed.find(plugin, male_id, male.topic, bool(dialogue)) if reviewed else None
        audit_left: list[str] = []
        if verdict is not None and verdict.verdict == "twin" and verdict.source != "scan":
            proposal, audit_used = audit_draft(text, proposal, verdict.words)
            used = used + [r for r in audit_used if not r.startswith("left:")]
            audit_left = [r for r in audit_used if r.startswith("left:")]
        race = ["race:" + found for found in race_agreement(markers.shown(proposal))]
        left = left_hits(proposal)
        out.append([plugin, male_id, dialogue, align.esc(proposal), "", align.esc(text),
                    ", ".join(used + left + audit_left
                              + unchanged_words(text, proposal, used, left) + race),
                    ""])
    return out


# The words an audit row's piece keeps: adverbs ("medio muerto", "mucho más
# sano"), pronouns, and the nouns of one gender (the scan's FIXED_NOUNS).
AUDIT_KEEP: frozenset[str] = frozenset({
    "medio", "mucho", "poco", "algo", "tanto", "cuanto", "demasiado", "como", "cuando",
    "pero", "luego", "pronto", "dentro", "bajo", "lejos", "claro", "solo", "sólo", "todo",
    "nos", "vos", "dos", "esto", "eso", "aquello", "ello", "lo"})
AUDIT_REPEAT = re.compile(r"\(x(\d+)\)")
AUDIT_LAST_WORD = re.compile(r"([^\W\d_]+)\s+$")
# A reader's aside in the words: "(address)", "(estés mejor protegido)".
AUDIT_ASIDE = re.compile(r"\([^)]*\)")
AUDIT_ENDINGS: tuple[tuple[str, str], ...] = (("os", "as"), ("o", "a"), ("ón", "ona"),
                                              ("dor", "dora"), ("tor", "tora"), ("sor", "sora"))


def audit_feminine(piece: str) -> str:
    """A piece of an audit row's words made feminine word by word: a
    determiner by FEMININE_DETERMINERS ("del" -> "de la"), a word of three
    letters or more by its ending (-o, -os, -ón, -dor), the rest kept. A
    capitalized word after the first is a name and stays, and so does a
    "del" before it ("maestro del Gremio" -> "maestra del Gremio"); after
    another determiner it is the player's title ("el Necio" -> "la Necia",
    "un Redoran" -> "una Redoran")."""
    from tools.checks.player_sex_scan import FIXED_NOUNS

    def one(m: re.Match[str]) -> str:
        word = m.group(0)
        low = word.lower()
        if m.start() and word[:1].isupper():
            before = AUDIT_LAST_WORD.search(piece, 0, m.start())
            last = before.group(1).lower() if before else ""
            if last not in FEMININE_DETERMINERS or last == "del":
                return word
        if low in FEMININE_DETERMINERS:
            if low == "del" and NAME_AFTER.match(piece, m.end()):
                return word
            return cased(FEMININE_DETERMINERS[low], word)
        if low in AUDIT_KEEP or low in FIXED_NOUNS or len(low) < 3:
            return word
        for masc, fem in AUDIT_ENDINGS:
            if low.endswith(masc):
                return word[:len(word) - len(masc)] + fem
        return word
    return WORDS.sub(one, piece)


def audit_draft(male: str, proposal: str, words: str) -> tuple[str, list[str]]:
    """(`proposal` with an audit row's words made feminine, the rules used).

    `words` lists the pieces that change, separated by commas or
    semicolons, "(xN)" after a piece said N times; another parenthesis is
    an aside and is dropped. A piece the words table already changed is done; a
    piece is swapped only where the draft still holds it as often as the
    row says (once by default), and a bare determiner only when it occurs
    once, as "audit:<piece>><feminine>". A piece not found, found another
    number of times, or with no ending to change, is "left:audit:<piece>"
    for the writer."""
    used: list[str] = []
    for raw in re.split(r"[,;]", words):
        times = AUDIT_REPEAT.search(raw)
        piece = AUDIT_ASIDE.sub("", raw).strip()
        if not piece:
            continue
        want = int(times.group(1)) if times else 1
        pattern = whole_word(piece)
        before, now = len(pattern.findall(male)), len(pattern.findall(proposal))
        if before and not now:
            continue  # the words table changed it
        feminine = audit_feminine(piece)
        if now != want or feminine == piece:
            used.append("left:audit:" + piece)
            continue
        proposal = pattern.sub(lambda m: audit_feminine(m.group(0)), proposal)
        used.append(f"audit:{piece}>{feminine}")
    return proposal, used


def left_hits(proposal: str) -> list[str]:
    """The scan's hits the draft left in place, as "left:<hit>": a word the
    words table has no row for ("hijo mío" before it had one), which the
    writer must change by hand and the table may want."""
    from tools.checks.player_sex_scan import hits_2p
    return ["left:" + hit for hit in hits_2p(markers.shown(proposal))]


WORDS = re.compile(r"[^\W\d_]+")
# A masculine word in apposition to a swapped address: "Bienvenida,
# argoniano", "Bienvenida, guardia rojo" (STATUS A367).
APPOSED = r",\s+(?:[a-záéíóúüñ]+\s+)?([a-záéíóúüñ]+(?:os|o|ón|[dts]or))(?![\w#])"


def whole_word(word: str) -> re.Pattern[str]:
    return re.compile(r"(?<![\w@])" + re.escape(word) + r"(?![\w#])", re.IGNORECASE)


# The ending of a word that names its gender, as APPOSED reads it.
GENDERED = re.compile(r"(?:os|o|ón|[dts]or)$", re.IGNORECASE)


def head_word(body: str) -> str:
    """The word of a hit that agrees with the player: the last one with a
    gendered ending ("muñeco" in "muñeco de nieve", "orco" in "maldito
    orco"), else the last word ("hombre" in "buen hombre")."""
    words = WORDS.findall(body)
    return next((w for w in reversed(words) if GENDERED.search(w)), words[-1])


def unchanged_words(male: str, proposal: str, used: list[str], left: list[str]) -> list[str]:
    """The words the draft let through unchanged that a writer must look at,
    as "unchanged:<word>", each once and none a `left:` hit already names:
    the word of each scan hit on the male text (a title whole, a prophecy
    title with its article, "el Nerevarine", and "el que" likewise) that the
    draft keeps as often as the male line has it, though the hit itself no
    longer matches, but for a `pcrace` hit, which `race:` names; and a lower-case word in -o/-os/-ón/-dor (-tor, -sor)
    set off by a comma after a swapped word, a race or other noun in
    apposition to the address ("Bienvenida, argoniano"), which no scan rule
    takes."""
    from tools.checks.player_sex_scan import hits_2p
    shown, plain = markers.shown(proposal), markers.shown(male)
    named = {w.lower() for hit in left for w in WORDS.findall(hit.split(":", 1)[1])}
    found: list[str] = []
    for hit in hits_2p(plain):
        kind, body = hit.split(":", 1)
        if kind == "pcrace":
            continue  # reworded, not swapped: `race:` and `left:` name it (DECISIONS 398(1))
        word = (body if kind == "title"
                # A prophecy title keeps its word ("la Nerevarine"), and "el
                # que" its pronoun ("la que"): the article is what agrees.
                else " ".join(WORDS.findall(body)[-2:]) if kind in ("prophecy", "relative")
                else head_word(body))
        pattern = whole_word(word)
        if (len(pattern.findall(shown)) >= len(pattern.findall(plain)) > 0
                and not {w.lower() for w in WORDS.findall(word)} <= named):
            found.append(word)
    for rule in used:
        feminine = markers.shown(rule.split(">", 1)[1])
        for m in re.finditer(r"(?<![\w@])(?i:" + re.escape(feminine) + ")" + APPOSED, shown):
            word = m.group(1)
            # Not "no" ("vampira, pero no") nor the speaker's own state
            # ("Ahora no, orca, estoy ocupado"; STATUS A373).
            if (len(word) > 2 and whole_word(word).search(plain)
                    and word.lower() not in named and word.lower() not in not_agreeing()
                    and not speaker_before().search(shown[:m.start(1)])):
                found.append(word)
    return ["unchanged:" + word for word in dict.fromkeys(found)]


# --- split --------------------------------------------------------------------

def unesc(text: str) -> str:
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "r": "\r", "t": "\t"}.get(m.group(1), m.group(1)),
                  text)


def pc_filter(index: int, value: int) -> Record:
    return {"index": index, "filter_type": "Function", "function": align.PC_SEX,
            "comparison": "Equal", "id": "", "value": {"type": "Integer", "data": value}}


def make_pair(index: Index, male: Located, text: str, script: str | None = None) -> Record:
    """Split one male line in place; the twin record it inserted. The twin
    takes `script` as its result script when given, else the male line's.

    The lines of the file whose prev_id is the male line now follow the
    twin. A link to a line of another plugin is left alone: that plugin
    loads its own copy, and the engine keeps it where it was.
    """
    rec = male.rec
    iid = str(rec.get("id") or "")
    if any(f.get("function") == align.PC_SEX for f in rec.get("filters") or []):
        raise ValueError(f"{iid}: already tests PcSex")
    if male.after() is not None and str(male.after().get("id")) == align.twin_id(iid):
        raise ValueError(f"{iid}: already split")
    slot = len(rec.get("filters") or [])
    if slot >= MAX_FILTERS:
        raise ValueError(f"{iid}: no free filter slot")
    led = led_by(male.records, male.pos, iid)
    conflicts = later_conflicts(index, male, led)
    early = placed_before(male.records, male.pos, led)
    if early:
        conflicts.append(", ".join(early) + " names the male line as its prev_id but sits "
                         "before it in the file; once that prev_id names the twin, the engine "
                         "reads it before the twin and moves it to the end of the topic")
    if conflicts:
        raise ValueError(f"{iid}: " + "; ".join(conflicts))
    twin = copy.deepcopy(rec)
    rec["filters"] = list(rec.get("filters") or []) + [pc_filter(slot, 0)]
    twin["filters"] = list(twin.get("filters") or []) + [pc_filter(slot, 1)]
    twin["id"] = align.twin_id(iid)
    twin["prev_id"] = rec["id"]
    twin["next_id"] = rec.get("next_id") or ""
    twin["text"] = text
    if script is not None:
        twin["script_text"] = script
    rec["next_id"] = twin["id"]
    for other in led:
        other["prev_id"] = twin["id"]
    male.records.insert(male.pos + 1, twin)
    return twin


def current_rows(table: Table, male: Located, recs: Iterable[Record]) -> list[tuple[PairRow, Record]]:
    """The rows of `table` whose male line is one of `recs`, lines of
    `male`'s topic, and whose recorded male hash is current.

    `split` and `unsplit` repoint such a line's prev_id, and its hash then
    goes stale though only its place moved. A row already stale (an edit
    not yet synced) is left out, so the gate still reports it.
    """
    out: list[tuple[PairRow, Record]] = []
    for rec in recs:
        iid = str(rec.get("id") or "").lower()
        for row in table.rows:
            if (row.plugin == male.plugin and row.male_id.lower() == iid
                    and row.dialogue.lower() in ("", male.topic.lower())
                    and row.male == male_hash(rec, male.topic)):
                out.append((row, rec))
    return out


# The columns of a `split` row, by position: the first four are required,
# `note` defaults to "DECISIONS 388", `male_text` and `rules` are what
# `draft` writes for the writer and are ignored, and `script` is optional.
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
    refused, since the gate's `race` rule would fail it (DECISIONS 398(1));
    `draft` marks such a row "race:" in its rules column. Every row is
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
            raise ValueError(f"{plugin} {male_id}: no female text")
        if f"dialogueinfo:{male_id}".lower() in protected and male_id.lower() not in wanted:
            raise ValueError(f"{male_id}: a list of records no script rewrites "
                             "(variety-keep, spell-nofix) names it; split it only "
                             f"with the owner's approval, --allow-protected {male_id}")
        race = race_agreement(markers.shown(unesc(text)))
        if race:
            raise ValueError(f"{male_id}: the twin text puts " + ", ".join(f'"{r}"' for r in race)
                             + " on %PCRace, which prints one masculine name, so the gate's "
                             "`race` rule fails it; reword it, as the race as a form of "
                             "address (DECISIONS 398(1)); `draft` marks the row \"race:\" "
                             "in its rules column")
        planned.append((row, unesc(text), split_script(row, found[0].rec)))
    changed_files: list[str] = []
    for row, text, script in planned:
        plugin, male_id, dialogue = row[:3]
        note = row[4] if len(row) > 4 and row[4] else "DECISIONS 388"
        male = index.find(plugin, male_id, dialogue)[0]
        moved = current_rows(table, male, led_by(male.records, male.pos,
                                                 str(male.rec.get("id") or "")))
        twin = make_pair(index, male, text, script)
        for other_row, other in moved:
            other_row.male = male_hash(other, male.topic)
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
    it) still plays one."""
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


def unsplit_pair(index: Index, male: Located) -> Record:
    """Undo one split in place, the inverse of make_pair; the deleted twin."""
    rec = male.rec
    twin = male.after()
    iid = str(rec.get("id") or "")
    if not align.is_split_male(rec, twin) or twin is None or align.pc_sex(twin) != 1:
        raise ValueError(f"{iid}: not followed by its twin with PcSex 0 and 1")
    if twin.get("prev_id") != rec.get("id") or rec.get("next_id") != twin.get("id"):
        raise ValueError(f"{iid}: M.next_id and F.prev_id do not name each other")
    led = led_by(male.records, male.pos, str(twin.get("id") or ""))
    restored = align.unsplit([rec, twin])[0]
    restored["next_id"] = twin.get("next_id") or ""
    male.records[male.pos] = restored
    for other in led:
        other["prev_id"] = restored["id"]
    del male.records[male.pos + 1]
    for places in index.infos.values():
        places[:] = [p for p in places if not (p.path == male.path and p.pos == male.pos + 1)]
        for place in places:
            if place.path == male.path and place.pos > male.pos + 1:
                place.pos -= 1
    return twin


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
        twin = male.after()
        moved = current_rows(table, male, led_by(male.records, male.pos,
                                                 str((twin or {}).get("id") or "")))
        twin = unsplit_pair(index, male)
        for other_row, other in moved:
            other_row.male = male_hash(other, male.topic)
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
    voices = store.Store(work, layout.place(layer, "voices"),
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


def run_sync(table: Table, index: Index, ids: list[str], dry_run: bool) -> int:
    """The `sync` command: accept, report, and write the table unless
    `dry_run`; the exit status."""
    refused = sync(table, index, ids)
    for problem in refused:
        print(problem.line())
    if not dry_run:
        write_table(table)
    print(f"player-sex: {'would sync' if dry_run else 'synced'}, {len(refused)} refused")
    return 1 if refused else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("check", "sync", "draft", "split", "unsplit"))
    parser.add_argument("args", nargs="*")
    parser.add_argument("--layer", default="", help="the layer (default: the root layer)")
    parser.add_argument("--dry-run", action="store_true",
                        help="sync, split, unsplit: report, change nothing")
    parser.add_argument("--ids-file", help="sync, unsplit: also the ids of this file")
    parser.add_argument("--allow-protected", action="append", default=[], metavar="ID",
                        help="split: a male line a protected list names that the owner "
                             "approved splitting; repeatable")
    args = parser.parse_args(argv)
    ids = list(args.args)
    if args.ids_file:
        if args.command not in ("sync", "unsplit"):
            parser.error("--ids-file is for sync and unsplit")
        ids += read_ids(args.ids_file)
        if not ids:
            parser.error(f"{args.ids_file} names no id")
    if args.allow_protected and args.command != "split":
        parser.error("--allow-protected is for split")
    layout = tree()
    layer = layout.layer(args.layer).id
    table = read_table(str(layout.place(layer, "player-sex-pairs")))
    index = layer_index(layer)
    if args.command == "check":
        problems = check(table, index)
        for problem in problems:
            print(problem.line())
        print(f"player-sex: {len(problems)} problems, {len(table.rows)} pairs")
        return 1 if problems else 0
    if args.command == "sync":
        return run_sync(table, index, ids, args.dry_run)
    if args.command == "draft":
        if len(args.args) != 2:
            parser.error("draft needs <in.tsv> <out.tsv>")
        paths = [layout.place(item.id, "player-sex-words") for item in layout.ancestry(layer)
                 if layout.has(item.id, "player-sex-words")]
        from tools.checks import player_sex_review
        reviewed = player_sex_review.read(str(layout.place(layer, "player-sex-reviewed")))
        out = draft_rows(read_tsv(args.args[0]), index, read_words(paths), reviewed)
        head = "# plugin\tmale_id\tdialogue\ttext\tnote\tmale_text\trules\tscript\n"
        Path(args.args[1]).write_text(head + "".join("\t".join(r) + "\n" for r in out),
                                      encoding="utf-8")
        print(f"player-sex: {len(out)} drafts -> {args.args[1]}")
        return 0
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
    if len(args.args) != 1:
        parser.error("split needs <in.tsv>")
    from tools.checks import variety
    protected = variety.read_skip(variety.protected_lists(layer))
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
