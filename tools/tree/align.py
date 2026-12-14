#!/usr/bin/env python3
"""Build a table of English vs Spanish text, one row per translatable field.

Usage:
    python3 -m tools.tree.align <out.tsv> [--layer <id>]

The layer (default: the root layer) and its ancestry come from their
layer.toml (tools/layout.py): each layer's English masters, as tes3conv
dumps, and its unpacked Spanish plugin directories, each with the master it
translates. Records are matched by type and id.

Output columns: type, id, field, en, es, match, topic, layer, scope,
en_sources, es_sources, said. `said` is the English a DialogueInfo's recording
says where the `said` table declares it (tools/tree/said.py), else empty;
`en` stays the master's text. Source columns are JSON path lists. Newlines and tabs inside
text are escaped as \\n, \\r, \\t so the file stays one row per field.

`match` says how the English was found: "id" when the two languages use the
same record id, "topic+filters" when it came from the DialogueInfo fallback
below, "sex-copy" for a Spanish-only entry that is the Female (or Male)
copy of the entry right before it in its topic's chain, with identical
filters but the speaker sex, and so translates that entry's English
(`sex_copy_of`, DEC-0274), and "player-sex-copy" for the female twin
of a line split by player sex (`player_sex_copy_of`, DEC-0388).
Readers that only want the text can ignore the column.

`topic` is the Dialogue topic a DialogueInfo lives under, empty for every
other type. A DialogueInfo id is unique only inside its topic: Bethesda
reused a few INFO ids in two topics, and tes3conv keys an INFO inside its
DIAL group, so (type, id) alone does not name one record. Such an id gets
one row per topic, and its English comes from the entry of the same id in
the English topic the pairing below matched the Spanish topic with.

Not covered, because ids differ between the languages: Cell names (the Spanish
plugins delete the English cell and add a renamed one) and Dialogue topics
(the topic name is the id).

Publication
-----------
The table and its candidates sidecar are each written to a temporary
sibling and replaced atomically (tools/tree/atomic.py): the sidecar
first, the table last, and each candidate row carries the table's
SHA-256. This is atomic per file, not a two-file transaction, so after an
interruption the sidecar can be newer than the table. ctx hashes the
snapshot it parsed, drops a sidecar bound to another one and says to
rerun alignment. Nothing coordinates two aligners, or an aligner and a
writer of the plugins, running at once.

The DialogueInfo fallback
-------------------------
The Spanish plugins regenerated the id of ~4000 dialogue entries, so matching
by id alone leaves them without English. Those entries still carry every field
the translator never touched -- speaker, race, class, faction, cell, the data
block and the whole filter list -- so a record has a structural signature that
survives translation. The fallback pairs topics first, then entries inside a
paired topic. Stage 0 is `topics.tsv`, the committed registry (see
tools/links/topics.py): a topic it names is paired, or held apart, as the file
says, and the stages below only run for what the registry does not cover:

  1. topics by shared entry id, one-to-one: the English topic that most of
     the Spanish topic's entries already live in, and no English topic twice.
     Sibling topics that hold the identical set of entry ids (the Sanguine
     artifacts, the named slaves) would otherwise all collapse onto one
     English topic, so ties are broken on the language-independent key of
     each entry (id, signature, result script) and then on the topic id;
  2. topics by topic id, for the ones where every entry id was regenerated
     but the topic name was not (journals, whose id is internal);
  3. topics by signature overlap: the single free English topic of the same
     kind that shares the most distinct entry signatures (at least half).

Inside a paired topic the entries that matched by id are removed from both
sides, the rest are grouped by signature, and a group is paired in record
order only when the two sides hold the same number of entries. Anything
ambiguous is left unmatched rather than guessed.

What is left over is written next to the table as <out>.candidates.tsv
(topic, id, speaker, en): the English entries of a paired topic that no
Spanish entry claimed. ctx.py offers them to a reviewer when an entry ended
up with no English of its own.

<out>.coverage.tsv (side, type, id, topic, field, layer, source, text) is
the other remainder: the table only ever holds pairs, so a live English
field the Spanish never translates and a live Spanish field with no English
original are both invisible in it. Both are collected here while the records
are in memory; `tools/checks/coverage.py` gates on them. See `Coverage`.
An English Script that shows the player text is one more live field there,
though it is never a row of the table (`script_coverage`).

<out>.ids.tsv (topic, id, en_topic, en_id, layer) names, for each Spanish
entry the fallback paired under another id, the English entry it pairs
with (`IdPair`). The table keeps only the English text, so this is how
tools/checks/errata.py finds the master's record of a regenerated id.

<out>.sources.tsv (topic, id, en_topic, en_id, match, layer) names, for
every Spanish DialogueInfo the table pairs, the English record it pairs
with, whatever the match: the same id, a regenerated one, or the line a
sex copy or a female twin copies (`SourceRow`). A loose match with two
English candidates has two rows. tools/checks/script_compile.py reads it.
"""

from __future__ import annotations

import collections
import argparse
import hashlib
import io
import json
import marshal
import os
import re
import sys
from collections.abc import Callable, Container, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, TypedDict, Any

from tools.build import in_place, products
from tools.tree import align_cache, english
from tools.tree import aligned
from tools.tree.aligned import AlignedRow
from tools.tree.fold import engine_fold
from tools.tree import shared
from tools.tree.atomic import atomic_binary
from tools.tree.literals import script_literals, sub_script_literals
from tools.tree.english import load as load_english

if TYPE_CHECKING:
    from tools.layout import Tree
    from tools.tree.provenance import FieldView, RecordIdentity, SourceFile
    from tools.links.topics import Registry

Topic = tuple[str, str, list[tuple[str, str, str, str]]]
Spare = dict[str, list[tuple[str, str]]]

# What stage 4 of `pair_topics` knows about a topic beyond its `Topic`:
# the master it belongs to, the cell-insensitive shape of its entries in
# record order, and the hard tokens of its text. See `topic_meta`.
TopicMeta = tuple[str, tuple[str, ...], "collections.Counter[str]"]


class CandidateRow(TypedDict):
    topic: str
    id: str
    speaker: str
    en: str
    layer: str
    en_sources: list[str]


class IdPair(TypedDict):
    """A Spanish DialogueInfo whose English the fallback found under another
    id: core regenerated the id, and this is the English record it pairs
    with (written to <out>.ids.tsv, `id_pairs_path`)."""
    topic: str      # the Spanish topic
    id: str         # core's id
    en_topic: str   # the English topic it pairs with
    en_id: str      # the English master's id
    layer: str


IDS_COLUMNS = ("topic", "id", "en_topic", "en_id", "layer")


class SourceRow(TypedDict):
    """The English record one Spanish DialogueInfo translates, as the
    alignment found it, whatever the match (written to <out>.sources.tsv,
    `sources_path`). A record with two rows has two English candidates."""
    topic: str      # the Spanish topic
    id: str         # the Spanish id
    en_topic: str   # the English topic, folded
    en_id: str      # the English id, folded
    match: str
    layer: str


SOURCES_COLUMNS = ("topic", "id", "en_topic", "en_id", "match", "layer")


class CoverageRow(TypedDict):
    """One live translatable field that ended up with no partner."""
    side: str    # "en" (no Spanish text) or "es" (no English original)
    type: str
    id: str
    topic: str   # the Dialogue topic, empty for every other type
    field: str
    layer: str
    source: str
    text: str


# The key of a field on one side: type, id, topic (lower), field.
FieldKey = tuple[str, str, str, str]


class Coverage:
    """What the alignment saw on each side, so a gap can be named.

    `align_layer` drops a record it found no English for and a field the
    English record does not carry; both are invisible in `aligned.tsv`,
    which only ever holds pairs. This collects the two remainders while the
    records are already in memory, so `tools/checks/coverage.py` can gate on
    them without parsing the plugins a second time.

    The English side is layer-wide: a child layer inherits its parent's
    masters, so an English field is only unpaired when no layer paired it.
    The Spanish side is per copy, and one row per field is kept -- a record
    a second plugin re-declares is one gap, not two.
    """

    def __init__(self) -> None:
        self.en_live: dict[FieldKey, tuple[str, str, str]] = {}  # -> layer, source, text
        self.en_used: set[FieldKey] = set()
        self.es_gaps: dict[FieldKey, CoverageRow] = {}

    def saw_english(self, identity: RecordIdentity, field: str, text: str,
                    layer: str, source: str) -> None:
        if text.strip():
            self.en_live.setdefault((identity[0], identity[1], identity[2], field),
                                    (layer, source, text))

    def used_english(self, identity: RecordIdentity, field: str) -> None:
        self.en_used.add((identity[0], identity[1], identity[2], field))

    def spanish_gap(self, identity: RecordIdentity, field: str, text: str,
                    layer: str, source: str) -> None:
        if not text.strip():
            return
        key: FieldKey = (identity[0], identity[1], identity[2], field)
        self.es_gaps.setdefault(key, CoverageRow(
            side="es", type=identity[0], id=identity[1], topic=identity[2],
            field=field, layer=layer, source=source, text=text))

    def rows(self) -> list[CoverageRow]:
        out: list[CoverageRow] = []
        for key in sorted(self.en_live.keys() - self.en_used):
            layer, source, text = self.en_live[key]
            out.append(CoverageRow(side="en", type=key[0], id=key[1], topic=key[2],
                                   field=key[3], layer=layer, source=source, text=text))
        out.extend(self.es_gaps[key] for key in sorted(self.es_gaps))
        return out

COVERAGE_COLUMNS = ("side", "type", "id", "topic", "field", "layer",
                    "source", "text")

# type -> (id field, [text fields])
FIELDS = {
    "Activator": ("id", ["name"]),
    "Alchemy": ("id", ["name"]),
    "Apparatus": ("id", ["name"]),
    "Armor": ("id", ["name"]),
    "Birthsign": ("id", ["name", "description"]),
    "Book": ("id", ["name", "text"]),
    "Class": ("id", ["name", "description"]),
    "Clothing": ("id", ["name"]),
    "Container": ("id", ["name"]),
    "Creature": ("id", ["name"]),
    "DialogueInfo": ("id", ["text"]),
    "Door": ("id", ["name"]),
    "Faction": ("id", ["name", "rank_names"]),
    "GameSetting": ("id", ["value"]),
    "Ini": ("id", ["text"]),  # the layer's ini source, see tools/build/ini_text.py
    "Ingredient": ("id", ["name"]),
    "Light": ("id", ["name"]),
    "Lockpick": ("id", ["name"]),
    "MagicEffect": ("effect_id", ["description"]),
    "MiscItem": ("id", ["name"]),
    "Npc": ("id", ["name"]),
    "Probe": ("id", ["name"]),
    "Race": ("id", ["name", "description"]),
    # No Region: a region name is a cell name, shown through a
    # cell-names.tsv row and the `.cel` (DEC-0634).
    "RepairItem": ("id", ["name"]),
    "Skill": ("skill_id", ["description"]),
    "Spell": ("id", ["name"]),
    "Weapon": ("id", ["name"]),
}


def esc(s):
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")


# The String GameSettings that hold a cell name, not text: the engine
# matches them against cell names, and their Spanish is a cell-names.tsv
# row (DEC-0634). `sStartCellError` quotes the shown name, so it stays text.
CELL_SETTINGS = frozenset({"sdefaultcellname", "sstartcell"})


def texts(rec):
    """Yield (field, text) for each translatable string in a record."""
    spec = FIELDS.get(rec.get("type"))
    if not spec:
        return
    if rec.get("type") == "GameSetting" and str(rec.get("id", "")).lower() in CELL_SETTINGS:
        return
    for field in spec[1]:
        v = rec.get(field)
        if v is None:
            continue
        if field == "value":  # GameSetting
            if isinstance(v, dict) and v.get("type") == "String":
                yield field, v["data"]
        elif isinstance(v, list):
            for i, item in enumerate(v):
                if isinstance(item, str):
                    yield f"{field}[{i}]", item
        elif isinstance(v, str):
            yield field, v


def key(rec):
    """The (type, id) key a record aligns on, or None for an unaligned type.

    The id is lower-cased, so a lookup into aligned.tsv lower-cases its id
    first; an exact-case lookup misses every record with a capital in its id.
    """
    spec = FIELDS.get(rec.get("type"))
    if not spec:
        return None
    rid = rec.get(spec[0])
    if rid is None:
        return None
    return rec["type"], str(rid).lower()


def read_json(path):
    # A forked check takes the loader's parse (tools/tree/shared.py).
    return shared.parsed(path)


def json_files(paths):
    """One list of records per file."""
    for p in paths:
        yield read_json(p)


def src_paths(dirs):
    """Each plugin file under the directories, in the order `src_files` reads them."""
    for d in dirs:
        for entry in sorted(os.listdir(d)):
            p = os.path.join(d, entry)
            if os.path.isdir(p):
                for topic in sorted(os.listdir(p)):
                    if topic.endswith(".json"):
                        yield os.path.join(p, topic)
            elif entry.endswith(".json"):
                yield p


def src_files(dirs):
    """One list of records per file under the plugin directories."""
    for p in src_paths(dirs):
        yield read_json(p)


def load_json_files(paths):
    for records in json_files(paths):
        yield from records


def load_src_dirs(dirs):
    for records in src_files(dirs):
        yield from records


def deleted(rec):
    return "DELETED" in str(rec.get("flags", ""))


# --- the DialogueInfo fallback -------------------------------------------

MATCH_ID = "id"
MATCH_FALLBACK = "topic+filters"
MATCH_SEX_COPY = "sex-copy"

# The speaker_sex values a sex copy and its sibling may carry (DEC-0274).
SEXES = ("Male", "Female")

# Fields a DialogueInfo carries that translation never touches. Together they
# say when the entry fires, which is what identifies it inside its topic.
SIG_FIELDS = ("speaker_id", "speaker_race", "speaker_class", "speaker_faction",
              "speaker_cell", "player_faction")
MIN_TOPIC_OVERLAP = 0.5  # share of signatures a fuzzy topic match must cover


# `json.dumps(value, sort_keys=True)`, without building an encoder per call:
# the signatures below are made once per dialogue line, by several checks.
sorted_json = json.JSONEncoder(sort_keys=True).encode


def info_sig(rec):
    """The structural signature of a DialogueInfo, as a hashable string."""
    return sorted_json([engine_fold(str(rec.get(f) or "")) for f in SIG_FIELDS]
                       + [rec.get("data"), rec.get("filters")])


def _without_sex(rec: dict[str, Any]) -> str:
    """Everything that decides when and how an entry fires, but its speaker sex."""
    data = dict(rec.get("data") or {})
    data.pop("speaker_sex", None)
    return sorted_json([engine_fold(str(rec.get(f) or "")) for f in SIG_FIELDS]
                       + [data, rec.get("filters"), rec.get("script_text") or "",
                          rec.get("sound_path") or ""])


# A line split by player sex (DEC-0388): the male half M keeps its id
# and gains a last filter `PcSex Equal 0`; the female twin, id M + "F",
# follows it directly with the same filter set to 1 and `prev_id` M.
PC_SEX = "PcSex"
# The slots a line's filters may use: SCVR index '0' to '5'. The engine reads
# a filter's slot from its rule, not from its place in the list
# (references/openmw f4bec414,
# components/esm3/dialoguecondition.cpp#DialogueCondition::load), and the
# Construction Set expects each filter of a line in its own slot.
FILTER_SLOTS = 6
TWIN_SUFFIX = "F"
MATCH_PLAYER_SEX_COPY = "player-sex-copy"
# The matches of a Spanish-only copy that shares its sibling's link rows
# (TOOL-0276): a speaker-sex copy and a female twin.
COPY_MATCHES = (MATCH_SEX_COPY, MATCH_PLAYER_SEX_COPY)


def twin_id(male_id: str) -> str:
    """The id of the female twin of the male line `male_id`."""
    return male_id + TWIN_SUFFIX


def listed_key(key: str, listed: Container[str]) -> str | None:
    """The row of a record list that covers the record `key`, else None.

    `key` and the list's rows are lower-cased `Type:id` keys, as the
    layer's `variety-keep`, `spell-nofix` and `spell-skip` lists are read.
    A female twin is covered by its male line's row: the twin carries the
    exemptions of its male line (owner ruling, 2026-10-21), so the row it
    returns is the male line's. A twin's own row is found first.
    """
    if key in listed:
        return key
    suffix = TWIN_SUFFIX.lower()
    if key.startswith("dialogueinfo:") and key.endswith(suffix):
        male = key[:-len(suffix)]
        if male in listed:
            return male
    return None


def pc_sex(rec: dict[str, Any]) -> int | None:
    """The value of a `PcSex Equal <n>` filter last in the record's list.

    Its slot may be any of FILTER_SLOTS: `free_slot` chooses it, and the
    player-sex gate fails a slot another filter of the line uses
    (tools/checks/player_sex.py#structure)."""
    filters = rec.get("filters") or []
    if not filters:
        return None
    last = filters[-1]
    value = last.get("value") or {}
    slot = last.get("index")
    if (last.get("filter_type") == "Function" and last.get("function") == PC_SEX
            and last.get("comparison") == "Equal" and value.get("type") == "Integer"
            and isinstance(slot, int) and 0 <= slot < FILTER_SLOTS):
        return value.get("data")
    return None


def free_slot(filters: list[dict[str, Any]]) -> int | None:
    """The highest slot no filter of `filters` uses, or None.

    Highest, so the low slots stay free for an errata row that bounds
    the line in an empty slot (tools/build/errata.py#empty_slot_problem)."""
    used = {f.get("index") for f in filters}
    return next((s for s in reversed(range(FILTER_SLOTS)) if s not in used), None)


def shared_slots(filters: list[dict[str, Any]]) -> list[int]:
    """The slots two or more filters of `filters` use, in order."""
    seen: dict[Any, int] = {}
    for f in filters:
        seen[f.get("index")] = seen.get(f.get("index"), 0) + 1
    return sorted(s for s, n in seen.items() if n > 1 and isinstance(s, int))


def is_split_male(rec: dict[str, Any], following: dict[str, Any] | None) -> bool:
    """Whether `rec` is the male half of a player-sex split: its female twin
    is the very next record, and its last filter is the split's `PcSex 0`."""
    return (following is not None and following.get("type") == "DialogueInfo"
            and str(following.get("id") or "") == twin_id(str(rec.get("id") or ""))
            and pc_sex(rec) == 0)


def unsplit(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The records with each split male line as it was before the split.

    The structural signatures (`info_sig`, `entry_shape`) pair a Spanish
    line with its English by its filters when its id was regenerated; the
    `PcSex 0` the split adds to M is not in the English, so the signers read
    M without it. A female twin keeps its `PcSex 1`: it has no English of
    its own and is paired through `sex_copy_of`.
    """
    out: list[dict[str, Any]] = []
    for n, rec in enumerate(records):
        following = records[n + 1] if n + 1 < len(records) else None
        if rec.get("type") == "DialogueInfo" and is_split_male(rec, following):
            rec = dict(rec, filters=list(rec["filters"][:-1]))
        out.append(rec)
    return out


def _shared_with_twin(rec: dict[str, Any]) -> str:
    """What the halves of a player-sex split must share: everything that
    decides when and how the line fires but its PcSex value, and its result
    script with the shown literals (Choice labels, messages) blanked."""
    script = sub_script_literals(str(rec.get("script_text") or ""), lambda _s: "")
    return sorted_json([engine_fold(str(rec.get(f) or "")) for f in SIG_FIELDS]
                       + [rec.get("data"), (rec.get("filters") or [])[:-1], script,
                          rec.get("sound_path") or ""])


def twin_sound_path(male_path: str) -> str:
    """The sound path a voiced female twin moves to once the owner makes its
    own clip (DEC-0399(3)): the male path with `TWIN_SUFFIX` before
    the extension: vo/n/m/Hlo_NM022.mp3 -> vo/n/m/Hlo_NM022F.mp3.

    One twin path per male file, not per twin id: the engine plays one file
    per sound path, and twins of lines that share a recording say, or must
    say, the same thing."""
    cut = max(male_path.rfind("/"), male_path.rfind("\\"))
    dot = male_path.rfind(".")
    if dot <= cut:
        return male_path + TWIN_SUFFIX
    return male_path[:dot] + TWIN_SUFFIX + male_path[dot:]


def twin_sound(twin: dict[str, Any], male: dict[str, Any]) -> str:
    """Where a female twin's sound stands against its male line's: "" when it
    has none, "male" on the male line's path (it plays the male clip),
    "own" on `twin_sound_path` of it (its own clip), "other" otherwise.
    Paths compare as the engine finds files: case and slash folded."""
    mine = str(twin.get("sound_path") or "")
    his = str(male.get("sound_path") or "")
    if not mine and not his:
        return ""
    fold = lambda path: path.replace("\\", "/").lower()  # noqa: E731
    if fold(mine) == fold(his):
        return "male"
    if his and fold(mine) == fold(twin_sound_path(his)):
        return "own"
    return "other"


def player_sex_copy_of(rec: dict[str, Any], prev: dict[str, Any] | None) -> str | None:
    """The id of the male line `rec` is the female twin of, or None.

    By place, id and filters alone (DEC-0388): `rec` follows `prev`
    in the chain, its id is `twin_id(prev)`, the two carry `PcSex` 1 and 0
    in the last slot, and they share everything else that decides when and
    how the line fires (`_shared_with_twin`). A twin may sit on its own
    sound path instead of its male line's (`twin_sound`, DEC-0399(3)).
    """
    if prev is None or rec.get("prev_id") != prev.get("id"):
        return None
    if str(rec.get("id") or "") != twin_id(str(prev.get("id") or "")):
        return None
    if pc_sex(rec) != 1 or pc_sex(prev) != 0:
        return None
    if twin_sound(rec, prev) == "own":
        rec = dict(rec, sound_path=prev.get("sound_path"))
    if _shared_with_twin(rec) != _shared_with_twin(prev):
        return None
    return str(prev.get("id"))


def sex_copy_of(rec: dict[str, Any], prev: dict[str, Any] | None,
                before_prev: dict[str, Any] | None = None) -> str | None:
    """The id of the entry `rec` copies by speaker or player sex, or None.

    A female twin of a player-sex split copies the line right before it
    (`player_sex_copy_of`). A speaker-sex copy (DEC-0274) copies its
    Male sibling: the line right before it, or, when that line is itself a
    female twin, the one before the twin (`before_prev`), so a line split
    both ways chains Mm, MmF, Fm, FmF (design 20261015 section 5).
    """
    twin = player_sex_copy_of(rec, prev)
    if twin is not None:
        return twin
    if (prev is not None and before_prev is not None
            and player_sex_copy_of(prev, before_prev) is not None):
        if rec.get("prev_id") != prev.get("id"):
            return None
        return speaker_sex_copy_of(dict(rec, prev_id=before_prev.get("id")), before_prev)
    return speaker_sex_copy_of(rec, prev)


def speaker_sex_copy_of(rec: dict[str, Any], prev: dict[str, Any] | None) -> str | None:
    """The id of the entry `rec` is the speaker-sex copy of, or None.

    Spanish marks gender where English does not, so a line whose English
    serves a speaker of either sex can be split into a Male entry and a
    Female entry (DEC-0274). The Male one keeps the English id; the
    Female one is a Spanish-only entry that translates the same English. It
    is recognised by its place and its filters, nothing else: it follows its
    sibling directly in the prev_id chain of the same topic, the two carry
    opposite speaker_sex filters (Male and Female), and every other filter,
    the result script and the sound file are identical.

    A copy out of place, with another filter or with no sex filter, keeps
    no English and stays a coverage finding. Rejected: a side table naming
    each copy's English id (a second source of truth beside the chain and
    the filters), and a keep row per split line.
    """
    if prev is None or rec.get("prev_id") != prev.get("id"):
        return None
    sexes = {str((rec.get("data") or {}).get("speaker_sex")),
             str((prev.get("data") or {}).get("speaker_sex"))}
    if sexes != set(SEXES) or _without_sex(rec) != _without_sex(prev):
        return None
    return str(prev.get("id"))


def scan(files):
    """One pass over `files`: the (type, id) index, the dialogue topics, and
    the per-topic DialogueInfo index.

    A topic is (topic id, dialogue_type, [(entry id, signature, speaker,
    result script), ...]) in
    record order, which is the order tes3conv lays dialogue out: a Dialogue
    record followed by the DialogueInfo entries that belong to it. Topics do
    not run across a file boundary, so `files` yields one list of records
    per file (a plugin directory keeps one topic per file).

    The third value is {(topic index, entry id): {field: text}}, which is
    what addresses a DialogueInfo whose id is reused in another topic.
    """
    index, topics, in_topic = {}, [], {}
    for records in files:
        cur = None
        for rec in unsplit(records):
            rtype = rec.get("type")
            if rtype == "Dialogue":
                cur = (str(rec.get("id") or ""), rec.get("dialogue_type"), [])
                topics.append(cur)
            elif rtype == "DialogueInfo" and cur is not None and not deleted(rec):
                cur[2].append((str(rec.get("id") or "").lower(), info_sig(rec),
                               str(rec.get("speaker_id") or ""),
                               str(rec.get("script_text") or "")))
            k = key(rec)
            if k is None or deleted(rec):
                continue
            fields = dict(texts(rec))
            if fields:
                index[k] = fields
                if rtype == "DialogueInfo" and cur is not None:
                    in_topic.setdefault((len(topics) - 1, k[1]), fields)
    return index, topics, in_topic


def index(records):
    """(type, id) -> {field: text}. Later records override earlier ones."""
    return scan([records])[0]


# --- stage 4 evidence -----------------------------------------------------

# The dialogue kinds the registry steers the pairing for. Greeting, Voice,
# Persuasion and Journal ids are identical in both languages -- stage 2
# pairs them by id -- so a row of one of those kinds records a divergence
# for `tools/links/topics.py check` and is never used as a pairing.
REGISTRY_KINDS = ("Topic",)

# The filter fields stage 4 compares. `speaker_cell` is absent: until
# research/2 roadmap C1 the plugins renamed cells, so "Skaal Village" read
# "Poblado Skaal" and the signature `info_sig` builds diverged on every
# cell-filtered entry. Core's cells now keep their English names
# (DEC-0634), so it could join; that moves the pairing and is measured
# first (plan/261112-2155/FU1). Only whether a cell filter is present is
# kept. SIG_FIELDS is left alone: it decides the entry pairing inside an
# already paired topic, and changing it would move the whole alignment.
PAIR_FIELDS = ("speaker_id", "speaker_race", "speaker_class",
               "speaker_faction", "player_faction")

# Text that survives translation: proper nouns, %Placeholders and numbers.
HARD_TOKEN = re.compile(r"%\w+|\b\d+\b|\b[A-Z][a-zA-Z'-]{2,}\b")
HARD_STOP = frozenset("""The This That You Your They There What When Who And
But For Not Los Las Una Uno Por Que Con Del Esto Esta Este Ese Esa Sus Como
Cuando Donde Pero Todo Yes No Ahora Bien Nunca Solo Tal Tan Well Just Now
Here Some Has Have Are Was Its""".split())


def entry_shape(rec) -> str:
    """When an entry fires, minus anything translation can touch.

    Everything `SIG_FIELDS` holds except the cell name, which is replaced by
    a bare "does it filter on a cell", plus the disposition and the whole
    filter list -- the journal and global ids in it are engine identifiers
    and are the strongest untranslated evidence a topic carries.
    """
    data = rec.get("data") or {}
    return sorted_json([
        [engine_fold(str(rec.get(f) or "")) for f in PAIR_FIELDS],
        bool(str(rec.get("speaker_cell") or "").strip()),
        str(data.get("speaker_sex") or "").lower(),
        data.get("speaker_rank"), data.get("player_rank"),
        data.get("disposition"), [cell_blind(f) for f in rec.get("filters") or []],
    ])


def cell_blind(flt):
    """A filter with the cell name of a Cell / NotCell filter blanked.

    Every layer's cell values equal their English plugin's (DEC-0634,
    TOOL-0635), so no rename hides behind the blank any more. It stays
    because comparing the name moves the whole alignment, which must be
    measured first (plan/261112-2155/FU1). That the filter tests a cell is
    kept.
    """
    if isinstance(flt, dict) and flt.get("filter_type") in ("Cell", "NotCell"):
        return {**flt, "id": ""}
    return flt


def hard_tokens(text: str) -> collections.Counter[str]:
    return collections.Counter(t for t in HARD_TOKEN.findall(text or "")
                               if t not in HARD_STOP)


def topic_meta(files: Iterable[SourceFile],
               master: Callable[[str], str]) -> list[TopicMeta]:
    """One `TopicMeta` per topic `scan` would produce, in the same order.

    Walks the same in-memory record lists, so it costs no extra parsing.
    `master` names a file's master as its layer declares it
    (`layout.Tree.file_master`); no file name is read for it
    (plan/261020-0900/I3).
    """
    out: list[TopicMeta] = []
    for path, records in files:
        master_name = master(path)
        shapes: list[str] | None = None
        tokens: collections.Counter[str] | None = None
        for rec in unsplit(records):
            rtype = rec.get("type")
            if rtype == "Dialogue":
                shapes, tokens = [], collections.Counter()
                out.append((master_name, shapes, tokens))  # tuples are fixed below
            elif rtype == "DialogueInfo" and shapes is not None and not deleted(rec):
                shapes.append(entry_shape(rec))
                # hard_tokens, counted straight into the topic's tally
                tokens.update(t for t in HARD_TOKEN.findall(str(rec.get("text") or ""))
                              if t not in HARD_STOP)
    return [(master, tuple(shapes), tokens) for master, shapes, tokens in out]


def read_topics(path: str | os.PathLike[str] | None = None) -> Registry:
    """A committed topic registry; see tools/links/topics.py. The default is
    the root layer's.

    Imported lazily so that `topics.py`, which builds on this module, can
    own the file format without a circular import at module level.
    """
    from tools.links.topics import read_registry
    return read_registry(path)


def topic_names(topics):
    """entry id -> the topic id it first occurs under."""
    out = {}
    for tid, _dtype, infos in topics:
        for iid, _s, _sp, _st in infos:
            out.setdefault(iid, tid)
    return out


def reused_ids(topics):
    """{entry id: {topic id (lower): [topic index, ...]}} for reused ids.

    An id Bethesda gave entries in two different topics; the id names a
    record only together with its topic.
    """
    where = {}
    for i, (tid, _dtype, infos) in enumerate(topics):
        for iid, _s, _sp, _st in infos:
            where.setdefault(iid, {}).setdefault(tid.lower(), []).append(i)
    return {iid: t for iid, t in where.items() if len(t) > 1}


def entry_keys(infos):
    """The language-independent key of every entry of a topic, as a multiset.

    Entry id, structural signature (speaker, filters, data) and result
    script: none of the three is what a translator edits, apart from the
    MessageBox literals inside a script, which only ever cost a match.
    """
    return collections.Counter(
        (iid, sig, script) for iid, sig, _sp, script in infos)


def topic_score(es_topic, en_topic, shared):
    """How well an English topic fits a Spanish one; bigger is better.

    Sibling topics that hold the very same entry ids (the 27 Sanguine
    artifacts, the six named slaves) all tie on `shared`, so the entries'
    own keys break the tie -- each copy names its own item in its result
    script -- and the topic id, identical in both languages when it is a
    proper name, breaks what is left.
    """
    agree = entry_keys(es_topic[2]) & entry_keys(en_topic[2])
    return (shared, sum(agree.values()),
            es_topic[0].lower() == en_topic[0].lower())


def topic_index(topics: list[Topic], meta: list[TopicMeta] | None
                ) -> dict[tuple[str, str, str], list[int]]:
    """(master, kind, id) -> the topic indices that carry it, in record order.

    Without `meta` there is no master to key on and every topic lands under
    the empty master, which is how a caller that reads one language out of
    context (`topic_collisions.english_ids`) sees the tree.
    """
    out: dict[tuple[str, str, str], list[int]] = {}
    for i, (tid, dtype, _infos) in enumerate(topics):
        if dtype not in REGISTRY_KINDS or not tid.strip():
            continue
        master = meta[i][0] if meta else ""
        out.setdefault((master, dtype or "", tid.lower()), []).append(i)
    return out


def forced_pairs(en_topics: list[Topic], es_topics: list[Topic],
                 registry: Registry,
                 en_meta: list[TopicMeta] | None = None,
                 es_meta: list[TopicMeta] | None = None,
                 ) -> tuple[list[tuple[int, int]], list[str],
                            set[int], set[int]]:
    """Stage 0: (the registry's pairs, stale-row messages, the topics it
    takes out of the running on each side).

    A topic id names one record per master, not one record: `Advancement` is
    a Morrowind topic of 164 entries and a Tribunal and a Bloodmoon topic of
    4 each. A row is therefore resolved inside its own master, and a row
    whose id exists only elsewhere is stale rather than pointed at the wrong
    record -- claiming the Morrowind `Advancement` for the Tribunal `Avance`
    would take that topic away from the Spanish `Ascenso`, whose entries the
    fallback places through it.

    A row with one side empty blocks the topic it names: an English topic
    the translation does not carry, or a Spanish topic with no English
    original, must not be guessed into a pair by the stages below. Blocking
    needs `en_meta`/`es_meta`, because without a master the row cannot be
    resolved to one record; `topic_collisions.english_ids`, which runs the
    pairing over one merged tree and has its own evidence (a vote over the
    aligned lines) for what is left unpaired, therefore keeps its stages.

    Two records of one master can share an id (the Spanish plugin once gave
    `Empire` and `the Empire` the same name, `Imperio`; `just topics` now
    fails such a pair unless it is a declared fold), and so can two rows.
    Such a row cannot say which record it means, so it is skipped in silence
    and the stages decide, exactly as they did before the registry. The same
    holds for every row when the caller supplies no `en_meta`/`es_meta`: the
    master is unknown there, so only an id unique in both trees resolves.
    """
    en_by = topic_index(en_topics, en_meta)
    es_by = topic_index(es_topics, es_meta)

    def look(index: dict[tuple[str, str, str], list[int]], master: str,
             kind: str, topic: str) -> list[int]:
        key = topic.lower()
        return index.get((master, kind, key), [])

    def elsewhere(index: dict[tuple[str, str, str], list[int]], kind: str,
                  topic: str) -> list[str]:
        return sorted({m for (m, k, t) in index
                       if k == kind and t == topic.lower() and m})

    pairs: list[tuple[int, int]] = []
    stale: list[str] = []
    blocked_es: set[int] = set()
    blocked_en: set[int] = set()
    used_es: set[int] = set()
    used_en: set[int] = set()
    known = bool(en_meta) and bool(es_meta)
    for row in registry.rows:
        if row.kind not in REGISTRY_KINDS:
            continue
        master = row.master if known else ""
        named = f"{row.topic_en or '(none)'} / {row.topic_es or '(none)'}"
        es_rows = look(es_by, master, row.kind, row.topic_es) if row.topic_es else []
        en_rows = look(en_by, master, row.kind, row.topic_en) if row.topic_en else []
        if row.topic_es and not es_rows:
            where = elsewhere(es_by, row.kind, row.topic_es)
            stale.append(f"{named}: no Spanish {row.kind} {row.topic_es!r}"
                         + (f" in {row.master}; it exists in {', '.join(where)}"
                            if where and known else ""))
            continue
        if row.topic_en and not en_rows:
            where = elsewhere(en_by, row.kind, row.topic_en)
            stale.append(f"{named}: no English {row.kind} {row.topic_en!r}"
                         + (f" in {row.master}; it exists in {', '.join(where)}"
                            if where and known else ""))
            continue
        if not row.topic_en:  # a Spanish topic with no English original
            if known and len(es_rows) == 1:
                blocked_es.add(es_rows[0])
            continue
        if not row.topic_es:  # an English topic the translation does not carry
            if known and len(en_rows) == 1:
                blocked_en.add(en_rows[0])
            continue
        free_es = [n for n in es_rows if n not in used_es]
        free_en = [j for j in en_rows if j not in used_en]
        if len(es_rows) != 1 or len(en_rows) != 1 or not free_es or not free_en:
            continue  # the row cannot name one record: leave it to the stages
        used_es.add(free_es[0])
        used_en.add(free_en[0])
        pairs.append((free_es[0], free_en[0]))
    return pairs, stale, blocked_es, blocked_en


def pair_topics(en_topics: list[Topic], es_topics: list[Topic],
                failures: list[dict[str, Any]] | None = None,
                en_meta: list[TopicMeta] | None = None,
                es_meta: list[TopicMeta] | None = None,
                registry: Registry | None = None,
                ) -> list[tuple[int, int]]:
    """Pair topics; optionally append structural refusals without changing matches.

    Candidate indices address the supplied topic snapshots, including copies.
    The pre-structural candidate pool stays fixed throughout stage 3.

    `registry` (see tools/links/topics.py) is stage 0 and is never contradicted:
    a topic the registry names -- paired, dropped or Spanish-only -- is out
    of the running for all four stages, which then only run for what the
    registry does not cover. `en_meta`/`es_meta` (see `topic_meta`) switch on
    stage 4, which pairs the renamed topics whose entry ids were all
    regenerated and whose entries are cell-filtered, where the signature of
    stage 3 cannot see through the translated cell names. Without them the
    function behaves exactly as before.
    """
    by_entry, by_name = {}, {}
    for i, (tid, dtype, infos) in enumerate(en_topics):
        by_name.setdefault((tid.lower(), dtype), []).append(i)
        for iid, _s, _sp, _st in infos:
            by_entry.setdefault(iid, []).append(i)

    # 0. the committed registry, before anything is guessed.
    pairs: list[tuple[int, int]] = []
    done_es: set[int] = set()
    done_en: set[int] = set()
    if registry is not None and len(registry):
        pairs, stale, blocked_es, blocked_en = forced_pairs(
            en_topics, es_topics, registry, en_meta, es_meta)
        done_es = {n for n, _ in pairs} | blocked_es
        done_en = {j for _, j in pairs} | blocked_en
        for message in stale:
            print(f"topics: stale row, {message}", file=sys.stderr)

    # 1. shared entry ids, matched one-to-one: the best-scoring pair is
    # taken first, and neither of its two topics can be claimed again.
    rest = []
    cands, most_voted = [], {}
    for n, topic in enumerate(es_topics):
        if n in done_es:
            continue
        votes = collections.Counter()
        for iid, _s, _sp, _st in topic[2]:
            for i in by_entry.get(iid, ()):
                if i not in done_en:
                    votes[i] += 1
        if not votes:
            rest.append(n)
            continue
        most_voted[n] = votes.most_common(1)[0][0]
        for i, shared in votes.items():
            cands.append((topic_score(topic, en_topics[i], shared), n, i))
    cands.sort(key=lambda c: (c[0], -c[1], -c[2]), reverse=True)
    used_es, used_en = set(done_es), set(done_en)
    for _score, n, i in cands:
        if n in used_es or i in used_en:
            continue
        used_es.add(n)
        used_en.add(i)
        pairs.append((n, i))
    for n in sorted(most_voted):  # every candidate already claimed: keep
        if n not in used_es:      # the old many-to-one answer
            pairs.append((n, most_voted[n]))

    rest2 = []
    for n in rest:  # 2. same topic id and kind
        topic = es_topics[n]
        cand = [i for i in by_name.get((topic[0].lower(), topic[1]), [])
                if i not in done_en]
        if len(cand) == 1:
            pairs.append((n, cand[0]))
        else:
            rest2.append(n)

    refused: list[dict[str, Any]] = []
    taken = {i for _, i in pairs} | done_en
    by_sig = {}
    for i, (_, _, infos) in enumerate(en_topics):
        if i in taken:
            continue
        for s in {s for _i, s, _sp, _st in infos}:
            by_sig.setdefault(s, []).append(i)
    # 3. signature overlap, when it names one topic. A translation turns
    # one English topic into one Spanish topic, so an English topic is
    # claimed once here: where several Spanish topics name it, the one whose
    # signatures it covers by the strictly largest share takes it, and the
    # rest are refused (`claimed`). Lines that fire anywhere in a town share
    # their signature with every such topic of the town (Bloodmoon's "little
    # advice" and five Skaal topics), so a lone vote proves nothing.
    picks: dict[int, list[tuple[float, int]]] = {}
    judged: list[tuple[int, int | None, dict[str, Any]]] = []
    for n in rest2:
        topic = es_topics[n]
        sigs = {s for _i, s, _sp, _st in topic[2]}
        votes = collections.Counter()
        for s in sigs:
            for i in by_sig.get(s, ()):
                if en_topics[i][1] == topic[1]:
                    votes[i] += 1
        most = max(votes.values(), default=0)
        reason = ('no_overlap' if not votes else
                  'tied_candidates' if sum(v == most for v in votes.values()) > 1 else
                  'below_threshold' if most < MIN_TOPIC_OVERLAP * len(sigs) else '')
        row = dict(topic_es=topic[0], spanish_topic_index=n,
                   reason=reason, signature_count=len(sigs), best_overlap=most,
                   minimum_overlap=MIN_TOPIC_OVERLAP * len(sigs),
                   candidates=[dict(topic_en=en_topics[i][0], english_topic_index=i,
                                    overlap=count, best=count == most)
                               for i, count in sorted(votes.items(),
                                   key=lambda item: (-item[1], en_topics[item[0]][0].lower(), item[0]))])
        if reason:
            judged.append((n, None, row))
            continue
        i = votes.most_common(1)[0][0]
        picks.setdefault(i, []).append((most / len(sigs), n))
        judged.append((n, i, row))
    owner: dict[int, int] = {}
    for i, claims in picks.items():
        best = max(share for share, _n in claims)
        winners = [n for share, n in claims if share == best]
        if len(winners) == 1:
            owner[i] = winners[0]
    for n, i, row in judged:
        if i is None:
            refused.append(row)
        elif owner.get(i) == n:
            pairs.append((n, i))
        else:
            refused.append({**row, "reason": "claimed"})

    # 4. the renamed topics stage 3 cannot see: same master, same entry
    # count, the same cell-insensitive filter sequence, and where that still
    # names more than one English topic, the hard tokens of the text.
    if en_meta and es_meta:
        pairs.extend(pair_by_shape(en_topics, es_topics, en_meta, es_meta,
                                   {i for _, i in pairs} | done_en, refused))
    if failures is not None:
        failures.extend(refused)
    return pairs


def pair_by_shape(en_topics: list[Topic], es_topics: list[Topic],
                  en_meta: list[TopicMeta], es_meta: list[TopicMeta],
                  taken: set[int], refused: list[dict[str, Any]]
                  ) -> list[tuple[int, int]]:
    """Stage 4. Consumes the refusals it resolves and rewrites the rest.

    The pool is the unclaimed English Topics of the same master with the
    identical `entry_shape` sequence -- a translation adds and removes no
    entries and cannot touch a filter, so the sequence is an exact
    fingerprint once the translated cell name is out of it. Where the pool
    still holds several topics, the hard tokens of the entry texts decide,
    and only a strictly unique maximum above zero does: `Hrothmund's Barrow`
    and `recover the amulet` are told apart by the word "Hrothmund", and two
    topics sharing no proper noun are left to the owner. Assignment then
    runs to a fixpoint, because an English topic can be claimed once.

    Rejected: dropping `speaker_cell` from `SIG_FIELDS` (it changes every
    signature of stage 3); pairing by AddTopic (none of the topics this
    stage pairs is granted by one) or by record order (consecutive pairs
    ascend too rarely); pairing on a subsequence of the entries (that
    starts guessing).
    """
    en_masters = {en_meta[j][0] for j in range(len(en_topics))}
    pool: dict[int, list[int]] = {}
    still: dict[int, dict[str, Any]] = {}
    for row in refused:
        n = row["spanish_topic_index"]
        still[n] = row
        master, shape, _tokens = es_meta[n]
        wild = master not in en_masters
        pool[n] = [j for j in range(len(en_topics))
                   if j not in taken and en_topics[j][1] == es_topics[n][1]
                   and (wild or en_meta[j][0] == master)
                   and en_meta[j][1] == shape]

    pairs: list[tuple[int, int]] = []
    claimed: set[int] = set()
    changed = True
    while changed:
        changed = False
        for n in sorted(pool):
            left = [j for j in pool[n] if j not in claimed]
            if not left:
                pool[n] = left
                continue
            if len(left) == 1:
                choice = left[0]
            else:
                mine = es_meta[n][2]
                scored = [(sum((mine & en_meta[j][2]).values()), j) for j in left]
                best = max(score for score, _ in scored)
                top = [j for score, j in scored if score == best]
                if best <= 0 or len(top) != 1:
                    pool[n] = left
                    continue
                choice = top[0]
            claimed.add(choice)
            pairs.append((n, choice))
            pool.pop(n)
            still.pop(n, None)
            changed = True

    for n, row in still.items():
        left = [j for j in pool.get(n, ()) if j not in claimed]
        mine = es_meta[n][2]
        row["reason"] = "shape_tied" if left else "shape_no_candidate"
        row["candidates"] = [
            dict(topic_en=en_topics[j][0], english_topic_index=j,
                 overlap=sum((mine & en_meta[j][2]).values()), best=True)
            for j in sorted(left, key=lambda j: (en_topics[j][0].lower(), j))]
    refused[:] = [row for row in refused
                  if row["spanish_topic_index"] in still]
    return pairs


def dialogue_fallback(en_topics: list[Topic], es_topics: list[Topic],
                      scoped: bool = False,
                      en_meta: list[TopicMeta] | None = None,
                      es_meta: list[TopicMeta] | None = None,
                      registry: Registry | None = None,
                      shape_only: bool = False) -> tuple[
                          dict[str | tuple[int, str], str], Spare, dict[int, int]]:
    """({Spanish entry id: English entry id}, {Spanish topic: [(id, speaker)]},
    {Spanish topic index: English topic index}).

    `shape_only` skips the signature groups and pairs entries by
    `entry_shape` alone (it needs the metas): `info_sig` carries
    `speaker_cell`, so where a cell name is the same in both languages a
    signature group follows a value swapped between two entries, and a
    caller comparing the cells themselves (check_esm_reverts.py) must not
    pair by them.

    The second value holds the English entries of a paired topic that no
    Spanish entry claimed, so ctx.py can offer them as candidates where the
    pairing was not clean enough to commit to. The third is the topic
    pairing itself, which is what places a reused entry id (see
    `reused_ids`) on the right side of the table.
    """
    out: dict[str | tuple[int, str], str] = {}
    clash: set[str | tuple[int, str]] = set()
    spare: Spare = {}
    pairs = pair_topics(en_topics, es_topics, None, en_meta, es_meta, registry)
    for n, i in pairs:
        topic = es_topics[n]
        en_infos = en_topics[i][2]
        en_ids = {iid for iid, _s, _sp, _st in en_infos}
        used = {iid for iid, _s, _sp, _st in topic[2] if iid in en_ids}
        free = collections.defaultdict(list)
        for iid, s, _sp, _st in en_infos:
            if iid not in used:
                free[s].append(iid)
        want = collections.defaultdict(list)
        for iid, s, _sp, _st in topic[2]:
            if iid not in en_ids:
                want[s].append(iid)
        taken = set()
        matched: set[str] = set()
        for s, ids in ({} if shape_only else want).items():
            cand = free.get(s, [])
            if len(cand) != len(ids):
                continue  # not a clean one-to-one group: leave it unmatched
            taken.update(cand)
            matched.update(ids)
            for es_id, en_id in zip(ids, cand):
                key = (n, es_id) if scoped else es_id
                if out.setdefault(key, en_id) != en_id:
                    clash.add(key)
        if en_meta and es_meta:
            # What the signature groups could not place, because `info_sig`
            # carries the translated cell name: inside a topic that is
            # already paired, the cell-insensitive shape (`entry_shape`)
            # groups the rest, and a group pairs in record order only when
            # the two sides hold the same number of entries -- the same rule
            # the signature groups use, so a Spanish topic that rewrote only
            # part of the English one is placed entry by entry and an
            # ambiguous group is left alone. Only entries with no English at
            # all take part, so nothing already matched can move.
            spare_en: dict[str, list[str]] = collections.defaultdict(list)
            for k, (iid, _s, _sp, _st) in enumerate(en_infos):
                if iid not in used and iid not in taken:
                    spare_en[en_meta[i][1][k]].append(iid)
            spare_es: dict[str, list[str]] = collections.defaultdict(list)
            for k, (iid, _s, _sp, _st) in enumerate(topic[2]):
                if iid not in en_ids and iid not in matched:
                    spare_es[es_meta[n][1][k]].append(iid)
            for shape, ids in spare_es.items():
                cand = spare_en.get(shape, [])
                if len(cand) != len(ids):
                    continue  # ambiguous: leave the group unmatched
                for es_id, en_id in zip(ids, cand):
                    key = (n, es_id) if scoped else es_id
                    if out.setdefault(key, en_id) != en_id:
                        clash.add(key)
                    taken.add(en_id)
        if want:  # entries left over: what a reviewer can choose from
            left = [(iid, sp) for iid, _s, sp, _st in en_infos
                    if iid not in used and iid not in taken]
            if left:
                spare.setdefault(topic[0].lower(), []).extend(left)
    for es_id in clash:  # the same entry paired two ways: trust neither
        out.pop(es_id, None)
    return out, spare, dict(pairs)


def reused_rows(en, en_in, es_in, es_topics, paired, fallback):
    """{("DialogueInfo", id): [(topic id, es fields, en fields, match)]}.

    One row per topic for every entry id that occurs under more than one
    Spanish topic, so a reused vanilla id does not collapse into a single
    line of the table. The English is the entry of the same id inside the
    English topic `pair_topics` matched the Spanish topic with; where that
    pairing is missing the id lookup (and then the fallback) is used, which
    is what the table did for every copy before.
    """
    out = {}
    for iid, by_topic in reused_ids(es_topics).items():
        rows = []
        for tid in sorted(by_topic, key=lambda t: by_topic[t][0]):
            i = by_topic[tid][0]
            es_fields = es_in.get((i, iid))
            if not es_fields:
                continue
            how = MATCH_ID
            j = paired.get(i)
            en_fields = en_in.get((j, iid)) if j is not None else None
            if en_fields is None:
                en_fields = en.get(("DialogueInfo", iid))
            if en_fields is None and iid in fallback:
                how = MATCH_FALLBACK
                en_fields = en.get(("DialogueInfo", fallback[iid]))
            if en_fields is None:
                continue
            rows.append((es_topics[i][0], es_fields, en_fields, how))
        if rows:
            out[("DialogueInfo", iid)] = rows
    return out


def last_scripts(files: list[SourceFile]) -> dict[str, tuple[dict[str, Any], str]]:
    """Script id (lower) -> (the record the load order keeps, its source)."""
    out: dict[str, tuple[dict[str, Any], str]] = {}
    for source, items in files:
        for rec in items:
            if rec.get("type") == "Script" and rec.get("id"):
                out[str(rec["id"]).lower()] = (rec, source)
    return out


def script_coverage(coverage: Coverage, en_files: list[SourceFile],
                    es_files: list[SourceFile], layer: str) -> None:
    """Add the Scripts to `coverage`: an English Script that shows the player
    text (a MessageBox, Choice or Say literal, tools/tree/literals.py) is a
    live field `text`, paired by any live Spanish Script of the same id.

    A Script is not in FIELDS, so none of this reaches the aligned table,
    whose every reader would otherwise get whole script bodies; the
    literals are only what the gap row shows. The pairing is by record, not
    by literal; whether each literal reads as Spanish is the spell and
    typography checks' business."""
    for sid, (rec, source) in last_scripts(en_files).items():
        if deleted(rec):
            continue
        shown = script_literals(str(rec.get("text") or ""))
        if any(s.strip() for s in shown):
            coverage.saw_english(("Script", sid, ""), "text", " | ".join(shown),
                                 layer, source)
    for sid, (rec, _source) in last_scripts(es_files).items():
        if not deleted(rec):
            coverage.used_english(("Script", sid, ""), "text")


def copy_source(rec: dict[str, Any], ti: int,
                es_infos: dict[tuple[int, str], dict[str, Any]],
                has_english: Callable[[str], bool] | None = None
                ) -> tuple[str | None, str]:
    """(the id whose English a Spanish-only copy translates, its match).

    Follows the copies back to the first line that is no copy, so the female
    twin of a speaker-sex copy (FmF of the chain Mm, MmF, Fm, FmF) reaches
    Mm. The walk also stops at a line `has_english` names: one with English
    of its own is the source, though place and filters make it look like a
    speaker-sex copy of the line before it (Regression, RUN-A377: Zainab's
    10508252262594319629F took the English of 774318286171811680, a vanilla
    line of the other speaker sex right before its male line). The match is
    `MATCH_PLAYER_SEX_COPY` when `rec` itself is a female twin,
    `MATCH_SEX_COPY` otherwise.
    """
    def prev_of(info: dict[str, Any]) -> dict[str, Any] | None:
        return es_infos.get((ti, str(info.get("prev_id") or "").lower()))

    how = MATCH_SEX_COPY
    current, sibling = rec, None
    for step in range(4):  # Mm, MmF, Fm, FmF: at most three copies deep
        prev = prev_of(current)
        found = sex_copy_of(current, prev, prev_of(prev) if prev else None)
        if found is None:
            break
        if step == 0 and player_sex_copy_of(current, prev) is not None:
            how = MATCH_PLAYER_SEX_COPY
        sibling = found
        if has_english is not None and has_english(found):
            break
        current = es_infos.get((ti, found.lower()))
        if current is None:
            break
    return sibling, how


def align_layer(layer: str, en_files: list[SourceFile], es_files: list[SourceFile],
                parent_fields: FieldView, coverage: Coverage | None = None, *,
                master: Callable[[str], str], registry: Registry,
                pairs: list[IdPair] | None = None,
                source_rows: list[SourceRow] | None = None
                ) -> tuple[list[AlignedRow], FieldView, list[CandidateRow]]:
    """Align one content layer without collapsing Spanish plugin copies.

    `master` names each file's declared master and `registry` is the layer's
    topic registry. `coverage`, when given, also collects the fields that
    end up on neither side of a pair; see `Coverage`. `pairs`, when given,
    collects each DialogueInfo the fallback paired under another id
    (`IdPair`), and `source_rows` the English record each Spanish DialogueInfo
    translates (`SourceRow`). None of them changes a single aligned row.
    """
    from tools.tree import provenance

    en, en_topics, en_in = scan(items for _, items in en_files)
    _es, es_topics, _es_in = scan(items for _, items in es_files)
    fallback, spare, paired = dialogue_fallback(
        en_topics, es_topics, scoped=True,
        en_meta=topic_meta(en_files, master), es_meta=topic_meta(es_files, master),
        registry=registry)
    copies = list(provenance.records(es_files))
    fields, effective = provenance.resolve_fields(copies, layer, parent_fields)
    # Spanish entries by (topic index, id), to find a sex copy's sibling.
    es_infos: dict[tuple[int, str], dict[str, Any]] = {
        (ti, identity[1]): rec for identity, _s, ti, rec in copies
        if identity[0] == "DialogueInfo"}

    # English masters have an explicit load order, as in the legacy scanner.
    # Keep the winning record's location and unpaired candidates for checks.
    en_sources: dict[tuple[str, str], str] = {}
    en_effective: dict[RecordIdentity, tuple[dict[str, str], str]] = {}
    en_copies: dict[tuple[str, str], list[tuple[dict[str, str], str]]] = collections.defaultdict(list)
    en_identities: dict[tuple[str, str], list[RecordIdentity]] = collections.defaultdict(list)
    for identity, source, _ti, rec in provenance.records(en_files):
        values = dict(texts(rec))
        if not values:
            continue
        en_sources[identity[:2]] = source
        en_effective[identity] = (values, source)
        en_copies[identity[:2]].append((values, source))
        en_identities[identity[:2]].append(identity)
    if coverage is not None:
        for identity, (values, source) in en_effective.items():
            for field, text in values.items():
                coverage.saw_english(identity, field, text, layer, source)
        script_coverage(coverage, en_files, es_files, layer)

    rows: dict[tuple[str, ...], AlignedRow] = {}
    # One SourceRow per (Spanish topic, id, English topic, id): a record
    # copied into two plugins is one record.
    found_sources: dict[tuple[str, str, str, str], SourceRow] | None = (
        None if source_rows is None else {})
    for identity, source, ti, rec in copies:
        k = identity[:2]
        how = MATCH_ID
        en_fields: dict[str, str] | None = None
        sources: list[str] = []
        en_keys: list[RecordIdentity] = []
        if k[0] == "DialogueInfo":
            j = paired.get(ti)
            en_fields = en_in.get((j, k[1]))
            en_id = k[1]
            if en_fields is None and (ti, k[1]) in fallback:
                en_id = fallback[(ti, k[1])]
                en_fields = en_in.get((j, en_id))
                how = MATCH_FALLBACK
            if en_fields is None:
                def has_english(iid: str, ti: int = ti, j: int | None = j) -> bool:
                    key = iid.lower()
                    return (ti, key) in fallback or en_in.get((j, key)) is not None
                sibling, how_copy = copy_source(rec, ti, es_infos, has_english)
                if sibling is not None:
                    en_id = sibling
                    en_fields = en_in.get((j, sibling))
                    if en_fields is None and (ti, sibling) in fallback:
                        en_id = fallback[(ti, sibling)]
                        en_fields = en_in.get((j, en_id))
                    if en_fields is not None:
                        how = how_copy
                    else:
                        en_id = k[1]
            if en_fields is not None and j is not None:
                # Multiple masters may carry the same English topic. Use its
                # last declared copy, regardless of which copy paired first.
                en_key = (k[0], en_id, en_topics[j][0].lower())
                en_fields, en_source = en_effective[en_key]
                if pairs is not None and how == MATCH_FALLBACK:
                    pair = IdPair(topic=es_topics[ti][0], id=k[1], en_topic=en_topics[j][0],
                                  en_id=en_id, layer=layer)
                    if pair not in pairs:
                        pairs.append(pair)
                sources = [en_source]
                en_keys = [en_key]
            else:
                # Without a topic pairing only a unique English value is safe.
                loose = k if k in en else None
                en_fields = None
                if loose is not None:
                    unpaired_copies = en_copies[loose]
                    if len({sorted_json(v) for v, _ in unpaired_copies}) == 1:
                        en_fields = unpaired_copies[0][0]
                        sources = sorted({s for _, s in unpaired_copies})
                        en_keys = list(en_identities[loose])
                        if loose != k:
                            how = MATCH_FALLBACK
        else:
            en_fields = en.get(k)
            if en_fields is not None:
                sources = [en_sources[k]]
                en_keys = list(en_identities[k])
        if found_sources is not None and en_fields is not None and k[0] == "DialogueInfo":
            for en_key in en_keys:
                found_sources.setdefault(
                    (es_topics[ti][0], k[1], en_key[2], en_key[1]),
                    SourceRow(topic=es_topics[ti][0], id=k[1], en_topic=en_key[2],
                              en_id=en_key[1], match=how, layer=layer))
        if en_fields is None:
            if coverage is not None:
                for field, es_text in texts(rec):
                    coverage.spanish_gap(identity, field, es_text, layer, source)
            continue
        topic = es_topics[ti][0] if k[0] == "DialogueInfo" else ""
        for field, es_text in texts(rec):
            if field not in en_fields:
                if coverage is not None:
                    coverage.spanish_gap(identity, field, es_text, layer, source)
                continue
            if coverage is not None:
                for en_key in en_keys:
                    coverage.used_english(en_key, field)
            resolved = next(v for v in fields[(*identity, field)] if v["value"] == es_text)
            en_text = en_fields[field]
            row_key = (*identity, field, en_text, es_text, how, resolved["scope"])
            if row_key not in rows:
                rows[row_key] = AlignedRow(type=k[0], id=k[1], field=field, en=en_text,
                                          es=es_text, match=how, topic=topic, layer=layer,
                                          scope=resolved["scope"], en_sources=[], es_sources=[])
            row = rows[row_key]
            for s in sources:
                if s not in row["en_sources"]:
                    row["en_sources"].append(s)
            if source not in row["es_sources"]:
                row["es_sources"].append(source)
    candidates: list[CandidateRow] = []
    seen_candidates: set[tuple[str, str, str, str]] = set()
    for ti, j in sorted(paired.items()):
        topic = es_topics[ti][0].lower()
        for iid, speaker in spare.get(topic, []):
            candidate = en_effective.get(("DialogueInfo", iid, en_topics[j][0].lower()))
            if candidate is None:
                continue
            values, source = candidate
            text = values.get("text", "")
            key = (topic, iid, text, source)
            if text and key not in seen_candidates:
                seen_candidates.add(key)
                candidates.append(CandidateRow(topic=topic, id=iid, speaker=speaker,
                                               en=text, layer=layer, en_sources=[source]))
    if source_rows is not None and found_sources is not None:
        source_rows.extend(found_sources[k] for k in sorted(found_sources))
    return [rows[k] for k in sorted(rows)], effective, candidates


# The products of one alignment, by name (`publish`), and where each goes.
PRODUCTS: tuple[str, ...] = ("table", "candidates", "coverage", "ids", "sources")


@dataclass
class LayerInputs:
    """One layer's inputs to the alignment, as read: each English dump as
    (path, real path, bytes, sha256), each Spanish plugin file as (resolved
    path, bytes, sha256), and its topic registry as (path, bytes), with no
    bytes when it has none."""
    id: str
    parent: str | None
    masters: list[str]
    dirs: list[str]
    english: list[tuple[str, str, bytes, str]]
    spanish: list[tuple[str, bytes, str]]
    topics: tuple[str, bytes | None]


@dataclass
class Inputs:
    """Everything the alignment of a layer with its ancestry reads, each
    file read once (`read_inputs`), and the master of each file."""
    layers: list[LayerInputs]
    said: list[tuple[Path, bytes]]
    masters: dict[str, str]
    # The masters every layer of the tree declares, in load order: the
    # topic registries sort their rows by it (tools/links/topics.py#master_key).
    order: list[str]


def read_inputs(layout: Tree, name: str | None) -> Inputs:
    """Find and read every input of the alignment of `name`, parents first
    (plan/261020-0900/D4): each layer's English masters as tes3conv dumps,
    its Spanish plugin directories and its topic registry, and the `said`
    tables along the ancestry. Every master comes from a layer.toml."""
    from tools.tree import provenance, said

    layers: list[LayerInputs] = []
    masters: dict[str, str] = {}
    for layer in layout.ancestry(name):
        en_paths = [layout.english(master) for master in layer.masters]
        for path in en_paths:
            if not path.is_file():
                raise ValueError(f"layer {layer.id}: missing en input {path}")
        dirs = layout.plugin_dirs(layer.id)
        for directory in dirs:
            if not directory.is_dir():
                raise ValueError(f"layer {layer.id}: missing es input {directory}")
        dumps: list[tuple[str, str, bytes, str]] = []
        for path in en_paths:
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            products.bound(path, digest)
            real = os.path.realpath(path)
            dumps.append((str(path), real, data, digest))
            masters[real] = layout.file_master(real)
        spanish: list[tuple[str, bytes, str]] = []
        for found in provenance.source_paths(str(d) for d in dirs):
            with open(found, "rb") as handle:
                data = handle.read()
            spanish.append((found, data, hashlib.sha256(data).hexdigest()))
            masters[found] = layout.file_master(found)
        registry = layout.place(layer.id, "topics")
        layers.append(LayerInputs(
            layer.id, layer.parent, list(layer.masters), [str(d) for d in dirs], dumps,
            spanish, (str(registry), registry.read_bytes() if registry.exists() else None)))
    return Inputs(layers, [(path, path.read_bytes()) for path in said.tables(layout, name)],
                  masters, layout.masters_everywhere())


def input_key(inputs: Inputs) -> list[Any]:
    """The inputs' part of the cache key (tools/tree/align_cache.py): every
    input's identity and digest in the order the computation takes them,
    each file's master and each layer's declaration."""
    def digest(data: bytes | None) -> str | None:
        return None if data is None else hashlib.sha256(data).hexdigest()
    return [
        [[layer.id, layer.parent, layer.masters, layer.dirs,
          [[given, real, inputs.masters[real], sha] for given, real, _d, sha in layer.english],
          [[path, inputs.masters[path], sha] for path, _d, sha in layer.spanish],
          [layer.topics[0], digest(layer.topics[1])]] for layer in inputs.layers],
        [[str(path), digest(data)] for path, data in inputs.said],
        inputs.order]


def text_of(data: bytes) -> str:
    """Bytes decoded as a text-mode read decodes them: UTF-8, universal newlines."""
    return io.StringIO(data.decode("utf-8"), newline=None).read()


def compute(layout: Tree, inputs: Inputs) -> tuple[align_cache.Entry, list[str]]:
    """The products of the alignment of `inputs` (`render`), and what the
    computation reached outside them (tools/tree/align_cache.py#guard).

    Each layer reads its parent's English masters plus its own and its own
    Spanish plugin directories; a field it leaves unchanged keeps its
    parent's scope. Everything from the bytes read to the products' bytes
    runs inside the guard, parsing included. Only the parse caches' own
    reads and writes stay outside it: an entry there is named by the sha256
    of the bytes it parses (tools/tree/english.py, tools/tree/shared.py),
    so the key's digests already fix what it holds. A fresh parse is
    marshalled for its cache at once, before the alignment can change it."""
    from tools.links.topics import Registry, registry_text
    from tools.tree import said

    held_en = [[english.kept(Path(given), sha) for given, _real, _data, sha in layer.english]
               for layer in inputs.layers]
    keeps = [[shared.keeps(path) for path, _data, _sha in layer.spanish]
             for layer in inputs.layers]
    held_es = [[shared.kept(data) if keep else None
                for (_path, data, _sha), keep in zip(layer.spanish, kept)]
               for layer, kept in zip(inputs.layers, keeps)]
    fresh: list[Callable[[], None]] = []

    def parse(data: bytes, held: tuple[Any] | None,
              keep: Callable[[bytes], None] | None) -> Any:
        if held is not None:
            return held[0]
        value = json.loads(data.decode("utf-8"))
        if keep is not None:
            blob = marshal.dumps(value)
            fresh.append(lambda: keep(blob))
        return value

    master = inputs.masters.__getitem__
    with align_cache.guard() as notes:
        parsed: list[tuple[LayerInputs, list[SourceFile], list[SourceFile], Registry]] = []
        for layer, en_held, es_held, es_keeps in zip(inputs.layers, held_en, held_es, keeps):
            own_en = [(real, parse(data, held, lambda blob, g=given, s=sha: english.keep(
                          Path(g), s, blob)))
                      for (given, real, data, sha), held in zip(layer.english, en_held)]
            es_files = [(path, parse(data, held, (lambda blob, d=data: shared.keep(d, blob))
                                     if keep else None))
                        for (path, data, _sha), held, keep
                        in zip(layer.spanish, es_held, es_keeps)]
            path, data = layer.topics
            registry = (Registry([], path, inputs.order) if data is None
                        else registry_text(text_of(data), path, inputs.order))
            parsed.append((layer, own_en, es_files, registry))
        table, _problems = said.from_texts(layout, [(p, text_of(d)) for p, d in inputs.said])
        views: dict[str, FieldView] = {}
        english_files: dict[str, list[SourceFile]] = {}
        rows: list[AlignedRow] = []
        candidates: list[CandidateRow] = []
        coverage = Coverage()
        pairs: list[IdPair] = []
        source_rows: list[SourceRow] = []
        for layer, own_en, es_files, registry in parsed:
            parent = layer.parent
            en_files = list(english_files[parent] if parent else []) + own_en
            aligned, effective, spare = align_layer(
                layer.id, en_files, es_files, views[parent] if parent else {}, coverage,
                master=master, registry=registry, pairs=pairs, source_rows=source_rows)
            views[layer.id], english_files[layer.id] = effective, en_files
            rows.extend(aligned)
            candidates.extend(spare)
        # A malformed row is the `said` check's to report; align uses the rest.
        said.apply(rows, table)
        entry = render(rows, candidates, coverage, pairs, source_rows, str(layout.root))
    for write in fresh:
        write()
    return entry, notes


def render(rows: list[AlignedRow], candidates: list[CandidateRow], coverage: Coverage,
           pairs: list[IdPair], source_rows: list[SourceRow], root: str) -> align_cache.Entry:
    """The bytes of each product (`PRODUCTS`) and the counts `main` reports;
    a Spanish source in the tree at `root` is kept relative to it
    (tools/tree/aligned.py#portable)."""
    columns = ["type", "id", "field", "en", "es", "match", "topic",
               "layer", "scope", "en_sources", "es_sources", "said"]
    table = ["\t".join(columns) + "\n"]
    for row in rows:
        values = [row["type"], row["id"], row["field"], row["en"], row["es"],
                  row["match"], row["topic"], row["layer"], row["scope"]]
        table.append("\t".join([esc(v) for v in values] + [
            json.dumps(sorted(row["en_sources"]), ensure_ascii=False),
            json.dumps(sorted(aligned.portable(s, root) for s in row["es_sources"]),
                       ensure_ascii=False),
            esc(row.get("said") or "")]) + "\n")
    table_bytes = "".join(table).encode("utf-8")
    # Each candidate row carries the table's SHA-256, so a reader can reject
    # a sidecar from an interrupted publication (module doc).
    table_hash = hashlib.sha256(table_bytes).hexdigest()
    sidecar = ["topic\tid\tspeaker\ten\tlayer\ten_sources\taligned_sha256\n"]
    for candidate in candidates:
        values = [candidate["topic"], candidate["id"], candidate["speaker"],
                  candidate["en"], candidate["layer"]]
        sidecar.append("\t".join([esc(v) for v in values] + [
            json.dumps(candidate["en_sources"], ensure_ascii=False), table_hash]) + "\n")
    # The coverage sidecar is a diagnostic, not part of the table's contract.
    gaps = ["\t".join(COVERAGE_COLUMNS) + "\n"]
    for gap in coverage.rows():
        gaps.append("\t".join(esc(value) for value in (
            gap["side"], gap["type"], gap["id"], gap["topic"], gap["field"],
            gap["layer"], gap["source"], gap["text"])) + "\n")
    # The fallback's id pairs, for tools/checks/errata.py, which finds
    # the English record of a line whose id core regenerated through them.
    ids = ["\t".join(IDS_COLUMNS) + "\n"]
    for pair in sorted(pairs, key=lambda p: (p["layer"], p["topic"].lower(), p["id"])):
        ids.append("\t".join(esc(pair[c]) for c in IDS_COLUMNS) + "\n")
    # Each Spanish line's English record, for tools/checks/script_compile.py,
    # which judges a translated result against the English it came from.
    found = ["\t".join(SOURCES_COLUMNS) + "\n"]
    for source in source_rows:
        found.append("\t".join(esc(source[c]) for c in SOURCES_COLUMNS) + "\n")
    fell = sum(r["match"] == MATCH_FALLBACK for r in rows)
    return align_cache.Entry(
        [("table", table_bytes)] + [(name, "".join(text).encode("utf-8")) for name, text in (
            ("candidates", sidecar), ("coverage", gaps), ("ids", ids), ("sources", found))],
        (len(rows), fell, len(candidates)))


def product_path(out: str, name: str) -> str:
    return out if name == "table" else sidecar_path(out, name)


def publish(out: str, entry: align_cache.Entry, keep: bool = False) -> None:
    """Write each product whole, and note its bytes for a later step of a
    build chain (tools/build/products.py). The table and its candidates
    are staged together and the table replaces its path last, so a reader
    sees a sidecar newer than its table only after an interruption, which
    the table's hash in each candidate row shows (module doc). With `keep`,
    a product whose file holds its bytes already is left as it is
    (tools/build/in_place.py), so a reader that holds it by its status
    keeps it."""
    data = dict(entry.products)
    if sorted(data) != sorted(PRODUCTS):
        raise ValueError(f"an alignment's products are {', '.join(PRODUCTS)}, "
                         f"not {', '.join(sorted(data))}")
    digests = {name: hashlib.sha256(data[name]).hexdigest() for name in PRODUCTS}
    paths = {name: product_path(out, name) for name in PRODUCTS}
    kept: dict[str, list[int]] = {}
    if keep:
        for name in PRODUCTS:
            sig = in_place.held(paths[name], digests[name])
            if sig is not None:
                kept[name] = sig
    made: dict[str, list[int]] = {}
    if not {"table", "candidates"} & kept.keys():
        with atomic_binary(out) as table, atomic_binary(paths["candidates"]) as sidecar:
            table.write(data["table"])
            # Flush both staged files before either context manager replaces a path.
            table.flush()
            os.fsync(table.fileno())
            sidecar.write(data["candidates"])
            made["table"] = in_place.before_rename(table)
            made["candidates"] = in_place.before_rename(sidecar)
    for name in PRODUCTS:
        if name not in kept and name not in made:
            with atomic_binary(paths[name]) as stream:
                stream.write(data[name])
                made[name] = in_place.before_rename(stream)
    for name in PRODUCTS:
        products.made(paths[name], digests[name])
        if keep:
            in_place.note(paths[name], digests[name], kept.get(name), made.get(name))


def main(argv: list[str], layout: Tree | None = None, cache: bool = False) -> None:
    """Write the aligned table and its sidecars. With `cache` (the command
    line's own run), the computation is kept by the bytes of its inputs and
    code and reused while they are unchanged (tools/tree/align_cache.py)."""
    from tools.layout import LayoutError, tree

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out")
    parser.add_argument("--layer", help="the layer to align with its ancestry "
                        "(default: the root layer)")
    args = parser.parse_args(argv[1:])
    tree_ = layout or tree()
    try:
        inputs = read_inputs(tree_, args.layer)
        # Every module the computation runs is loaded before the code key
        # names the loaded code; one loaded later is in no key.
        from tools.links import topics  # noqa: F401
        key: bytes | None = None
        loaded = set(sys.modules)
        if cache:
            try:
                key = align_cache.key_text(align_cache.code_key(), input_key(inputs))
            except align_cache.Off as off:
                print(f"align: computing without the cache: {off}", file=sys.stderr)
        entry = None if key is None else align_cache.lookup(tree_.root, key, PRODUCTS, 3)
        if entry is not None:
            print("align: reused the computation of these inputs", file=sys.stderr)
        else:
            entry, notes = compute(tree_, inputs)
            notes += [note for note in align_cache.unkeyed_imports(loaded) if note not in notes]
            if key is not None and notes:
                print(f"align: not kept for reuse: the computation reached {notes[0]}",
                      file=sys.stderr)
            elif key is not None:
                align_cache.store(tree_.root, key, entry)
    except (ValueError, OSError, KeyError, LayoutError) as exc:
        parser.error(str(exc))
    publish(args.out, entry, keep=True)
    count, fell, unclaimed = entry.summary
    print(f"align: {count} fields written to {args.out} "
          f"({fell} matched by {MATCH_FALLBACK}, "
          f"{unclaimed} unclaimed English lines listed for review)", file=sys.stderr)


def candidates_path(out_path: str) -> str:
    """The sidecar next to <out.tsv> holding the unclaimed English lines."""
    return sidecar_path(out_path, "candidates")


def coverage_path(out_path: str) -> str:
    """The sidecar next to <out.tsv> holding the fields that found no partner."""
    return sidecar_path(out_path, "coverage")


def id_pairs_path(out_path: str) -> str:
    """The sidecar next to <out.tsv> holding the fallback's id pairs."""
    return sidecar_path(out_path, "ids")


def sources_path(out_path: str) -> str:
    """The sidecar next to <out.tsv> holding each Spanish line's English record."""
    return sidecar_path(out_path, "sources")


def read_sources(path: str | os.PathLike[str]) -> list[SourceRow]:
    """The rows of <out>.sources.tsv; OSError when align has not written it."""
    out: list[SourceRow] = []
    with open(path, encoding="utf-8") as f:
        next(f, None)
        for line in f:
            cells = line.rstrip("\n").split("\t")
            if len(cells) == len(SOURCES_COLUMNS):
                out.append(SourceRow(topic=cells[0], id=cells[1], en_topic=cells[2],
                                     en_id=cells[3], match=cells[4], layer=cells[5]))
    return out


def read_id_pairs(path: str | os.PathLike[str]) -> list[IdPair]:
    """The rows of <out>.ids.tsv; OSError when align has not written it.
    In a build chain whose alignment wrote it, the bytes must be the ones
    it wrote (tools/build/products.py#bound)."""
    out: list[IdPair] = []
    with open(path, "rb") as handle:
        data = handle.read()
    products.bound(path, products.digest_of(data))
    with io.StringIO(data.decode("utf-8"), newline=None) as f:
        next(f, None)
        for line in f:
            cells = line.rstrip("\n").split("\t")
            if len(cells) == len(IDS_COLUMNS):
                out.append(IdPair(topic=cells[0], id=cells[1], en_topic=cells[2],
                                  en_id=cells[3], layer=cells[4]))
    return out


def sidecar_path(out_path: str, name: str) -> str:
    stem = out_path[:-4] if out_path.endswith(".tsv") else out_path
    return f"{stem}.{name}.tsv"



if __name__ == "__main__":
    main(sys.argv, cache=True)
