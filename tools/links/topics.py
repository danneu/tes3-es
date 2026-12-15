#!/usr/bin/env python3
"""The topic registry: which English dialogue topic each Spanish one translates.

Usage:
    python3 -m tools.links.topics seed  [--layer <id>] [--registry <tsv>]
    python3 -m tools.links.topics check [--layer <id>] [--registry <tsv>]
                                        [--out <tsv>] [--no-heuristics]

A layer's `topics.tsv` (tools/layout.py places it) is the committed answer to "which English topic
is this Spanish topic". Before it, `align.pair_topics` guessed the pairing on
every run through four heuristic stages, and a rename, a lost entry or a
changed filter could re-pair a topic without anything failing. Now the
registry is stage 0 of the pairing and this checker is a gate in `just lint`.

Columns, one row per topic the translation carries:

    master  kind  topic_en  topic_es  note

`master` is the English master the pairing belongs to (Morrowind, Tribunal,
Bloodmoon). `kind` is the dialogue
type. `topic_es` empty means the English topic has no Spanish record of its
own; `topic_en` empty means the Spanish topic has no English original --
either a Spanish-only addition or a pairing still unsettled. Both cases need
a note. Ids are stored as the records write them and compared as the engine
folds them (tools/tree/fold.py#engine_fold).

Which kinds need rows
---------------------
Only `Topic`. Greeting, Voice and Persuasion ids are engine-fixed and
identical in both languages, and a Journal id is internal and also
identical. A Spanish record of another kind whose id differs (a replace pass
once mangled journal ids) takes a row, so the divergence is recorded rather
than tolerated. So the registry
holds every `Topic` record of both languages plus a row for any record of
another kind whose id does not exist in English, and `check` requires, for
the other kinds, that a Spanish id names an English record of the same kind.
The reverse is deliberately not required outside `Topic`: an English master
may declare a Journal or a Greeting record that the Spanish plugin of that
master simply does not override, which is not a translation decision.

What `check` reports (one line each, exit 1 if any):
  * a live Spanish Topic record with no row, and an English Topic record
    with no row;
  * a row naming a topic that no record carries (stale), including one that
    exists under another kind or in another master;
  * more rows than records for one topic id (a duplicate or an over-claim);
  * a Spanish record of another kind whose id is in no English master;
  * a Spanish Topic id paired with two English ids (`merged`): OpenMW
    merges every record of one id into one topic, so an NPC who answers
    both hears the first line that fits and loses the other topic's. The
    masters count as one, since the engine merges across them. A fold the
    project keeps is declared by a note on each of its rows that reads
    `<DEV id>: <why>` (tools/checks/deviations.py#note_problem), the id a
    live entry of the layer's DEVIATIONS.md, the why citing its DEC- or
    TOOL- entry; such a note on a row no other English id shares is
    `stale-fold`. One master's topic shipped under two English ids is
    folded the same way, but one row keeps its Spanish side empty, since
    the master holds one Spanish record: it takes the Spanish id of the
    row of its master that cites the same DEV id (`fold_targets`), and a
    fold with no such id, or two, is `fold-target`.
  * a Spanish Topic id the layer's last release shipped that no row
    carries any more (`shipped`): OpenMW 0.51 cannot migrate a renamed id
    in a save (plan 261210-2200 D5). The `releases` table names each
    layer's last release and its commit; the registry at that commit is
    what shipped, and a layer with no release is exempt. The layer's
    `shipped-topics-keep` allows a drop with a reason; a row that allows
    nothing is `stale-keep` (`shipped_problems`).
  * a row of the layer's `held-topic-ids` table that does not hold
    (`held`, `held_problems`): a shipped id kept while its lines show a
    new word. Its shipped id must be a Topic id of the registry and of
    the registry at the release the row names; its wanted id must be no
    Topic id of the registry; and the layer's phrase-forms rows must show
    the wanted word as the shipped id: every row whose phrase folds to the
    wanted id opens the shipped id, and one such row exists while a
    marker of the layer's lines writes the wanted word. A held id no line
    marks by its new word (one an AddTopic teaches) needs no row.
With `--heuristics` (the default) the four pairing stages are run once more
with an empty registry and every pair they would assign differently is
printed as a warning; warnings are not problems and do not fail the check.
Their count is always on stderr (`topics: N heuristic warnings`), so the
check runner can ratchet it.
"""

from __future__ import annotations

import argparse
import collections
import io
import os
import subprocess
import sys
from dataclasses import dataclass
from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING

from tools.checks import deviations
from tools.tree import keeps
from tools.tree import align  # noqa: E402
from tools.tree.atomic import atomic_text  # noqa: E402
from tools.tree.protect import engine_fold  # noqa: E402

if TYPE_CHECKING:
    from tools.tree.provenance import SourceFile

from tools.layout import Tree, tree  # noqa: E402

COLUMNS = ("master", "kind", "topic_en", "topic_es", "note")
TOPIC = "Topic"
# The `releases` table (tools/build/release.py#COLUMNS, #BUILT_FROM).
RELEASE_COLUMNS = ("layer", "version", "sha256", "note")
BUILT_FROM = "built from "
# A shipped topic id the registry may drop, and why (`shipped_problems`).
SHIPPED_KEEP_COLUMNS = ("topic", "note")
# A shipped topic id kept while its lines show a new word (`held_problems`).
HELD_COLUMNS = ("shipped", "wanted", "release", "note")


HEADER = """\
# The topic registry: which English dialogue topic each Spanish one
# translates. Read by tools/tree/align.py as stage 0 of `pair_topics` (a topic
# named here is never guessed at) and checked by `just topics`, which is part
# of `just lint`. Written by `python3 -m tools.links.topics seed`; edited by hand
# for the rows the pairing cannot settle, and by tools/edit/rename_topic.py when
# a Spanish topic id changes.
#
# Columns: master<TAB>kind<TAB>topic_en<TAB>topic_es<TAB>note
#   master   the English master the pairing belongs to (Morrowind, Tribunal,
#            Bloodmoon).
#   kind     the dialogue type. Only Topic ids differ between the two
#            languages, so Topic rows are required for every record on both
#            sides; a row of another kind records a divergence that should
#            not exist (a mangled Journal id).
#   topic_en empty: the Spanish topic has no English original -- a
#            Spanish-only addition, or a pairing nobody has settled yet.
#   topic_es empty: the English topic has no Spanish record of its own.
#   note     required whenever one of the two sides is empty; says why.
#            A Spanish id paired with two English ids is a fold: each of its
#            rows reads `<DEV id>: <why>` (`just topics` checks it).
#            A fold within one master leaves topic_es empty on one row:
#            it takes the Spanish id of the row citing the same DEV id.
#
# Sorted by master (load order), kind, topic_en case-folded, topic_es.
# `#` comments and blank lines are allowed anywhere.
"""


@dataclass(frozen=True)
class Row:
    master: str
    kind: str
    topic_en: str
    topic_es: str
    note: str

    @property
    def key(self) -> tuple[str, str, str, str]:
        """What identifies a row: the ids as the engine folds them."""
        return (self.master, self.kind,
                engine_fold(self.topic_en), engine_fold(self.topic_es))


@dataclass(frozen=True)
class Record:
    """One Dialogue record of either language."""
    master: str
    kind: str
    topic: str
    live: bool


def master_key(master: str, masters: list[str] | None = None) -> tuple[int, str]:
    """Sort by the declared load order of the masters (`masters`, by
    default the checkout's); others sort last."""
    if masters is None:
        masters = tree().masters_everywhere()
    return (masters.index(master) if master in masters else len(masters),
            master.lower())


def sort_key(row: Row, masters: list[str] | None = None) -> tuple[tuple[int, str], str, str, str]:
    return (master_key(row.master, masters), row.kind,
            row.topic_en.lower(), row.topic_es.lower())


def fold_targets(rows: Iterable[Row]) -> dict[tuple[str, str, str], list[str]]:
    """(master, kind, English id folded) -> the Spanish ids a row with no
    Spanish id of its own folds into. Such a row is an English topic one
    master ships twice (Bethesda's typo "pligrimage" of "pilgrimage"):
    the translation holds it once, under the Spanish record of the other
    name, so this row claims no record. Its note declares the fold as
    `<DEV id>: <why>`, and its Spanish id is that of each row of the same
    master and kind whose note names the same DEV id and that has one.
    One Spanish id is the rule; none or two is a `fold_problems` finding."""
    rows = list(rows)
    out: dict[tuple[str, str, str], list[str]] = {}
    for row in rows:
        found = deviations.NOTE.fullmatch(row.note)
        if row.topic_es or not row.topic_en or found is None:
            continue
        targets = {engine_fold(other.topic_es): other.topic_es for other in rows
                   if other.topic_es and other.master == row.master
                   and other.kind == row.kind
                   and (m := deviations.NOTE.fullmatch(other.note)) is not None
                   and m.group(1) == found.group(1)}
        out[(row.master, row.kind, engine_fold(row.topic_en))] = sorted(targets.values())
    return out


class Registry:
    """The rows of `topics.tsv`, indexed the way the pairing needs them,
    in the load order `masters` gives (`master_key`)."""

    def __init__(self, rows: Iterable[Row], path: str = "",
                 masters: list[str] | None = None) -> None:
        if masters is None:
            masters = tree().masters_everywhere()
        self.rows: list[Row] = sorted(rows, key=lambda row: sort_key(row, masters))
        self.path = path
        self.by_es: dict[tuple[str, str, str], list[Row]] = {}
        self.by_en: dict[tuple[str, str, str], list[Row]] = {}
        for row in self.rows:
            if row.topic_es:
                self.by_es.setdefault(
                    (row.master, row.kind, engine_fold(row.topic_es)), []).append(row)
            if row.topic_en:
                self.by_en.setdefault(
                    (row.master, row.kind, engine_fold(row.topic_en)), []).append(row)
        self.folds: dict[tuple[str, str, str], list[str]] = fold_targets(self.rows)

    def spanish(self, row: Row) -> str:
        """The Spanish id `row` gives its English topic: its own, or for a
        row with none that declares a fold, the one Spanish id the fold
        joins (`fold_targets`); else empty."""
        if row.topic_es or not row.topic_en:
            return row.topic_es
        found = self.folds.get((row.master, row.kind, engine_fold(row.topic_en)), [])
        return found[0] if len(found) == 1 else ""

    def __len__(self) -> int:
        return len(self.rows)

    @property
    def kinds(self) -> frozenset[str]:
        """The dialogue kinds the registry speaks for."""
        return frozenset(row.kind for row in self.rows)

    def notes(self) -> dict[tuple[str, str, str, str], str]:
        return {row.key: row.note for row in self.rows}


def read_registry(path: str | os.PathLike[str] | None = None) -> Registry:
    """Parse a topic registry (default: the root layer's). A missing file is
    an empty registry, not an error: a layer that renames no topic has none."""
    if path is None:
        path = tree().place(None, "topics")
    if not path or not os.path.exists(path):
        return Registry([], str(path))
    with open(path, encoding="utf-8") as stream:
        return registry_text(stream.read(), path)


def registry_text(text: str, path: str | os.PathLike[str],
                  masters: list[str] | None = None) -> Registry:
    """`read_registry` of `text`, the contents the caller read at `path`;
    `masters` as `Registry` takes it."""
    rows: list[Row] = []
    for number, raw in enumerate(io.StringIO(text, newline=None), 1):
        body = raw.rstrip("\n")
        if not body.strip() or body.lstrip().startswith("#"):
            continue
        parts = body.split("\t")
        if len(parts) != len(COLUMNS):
            raise ValueError(f"{path}:{number}: need "
                             + "<TAB>".join(COLUMNS))
        # The two id columns are kept verbatim: Bethesda shipped topics
        # whose id ends in a space ("Telvanni Mouths "), and the engine
        # matches the id as written.
        master, kind, note = parts[0].strip(), parts[1].strip(), parts[4].strip()
        topic_en, topic_es = parts[2], parts[3]
        if not master or not kind:
            raise ValueError(f"{path}:{number}: master and kind are required")
        if not topic_en.strip() and not topic_es.strip():
            raise ValueError(f"{path}:{number}: a row needs a topic")
        if (not topic_en or not topic_es) and not note:
            raise ValueError(
                f"{path}:{number}: a row with an empty side needs a note")
        rows.append(Row(master, kind, topic_en, topic_es, note))
    return Registry(rows, str(path), masters)


def write_registry(path: str | os.PathLike[str], rows: Iterable[Row]) -> int:
    """Write the registry, header and all, sorted. Returns the row count."""
    ordered = sorted(rows, key=sort_key)
    with atomic_text(str(path)) as stream:
        stream.write(HEADER)
        for row in ordered:
            stream.write("\t".join([row.master, row.kind, row.topic_en,
                                    row.topic_es, row.note]) + "\n")
    return len(ordered)


# --- reading both languages ----------------------------------------------

def deleted_topics(files: Iterable[SourceFile]) -> list[bool]:
    """One "is this Dialogue record live?" per topic `align.scan` would see."""
    live: list[bool] = []
    for _path, records in files:
        for rec in records:
            if rec.get("type") == "Dialogue":
                live.append(not align.deleted(rec))
    return live


def side(files: list[SourceFile], master: Callable[[str], str]
         ) -> tuple[list[align.Topic], list[align.TopicMeta], list[Record]]:
    """(topics, meta, records) for one language, all three in the same order."""
    _index, topics, _in_topic = align.scan(items for _, items in files)
    meta = align.topic_meta(files, master)
    live = deleted_topics(files)
    records = [Record(master=meta[n][0], kind=topics[n][1] or "",
                      topic=topics[n][0], live=live[n])
               for n in range(len(topics))]
    return topics, meta, records


def sides(layout: Tree, layer: str | None) -> tuple[list[SourceFile], list[SourceFile]]:
    """(English files, Spanish files) of one layer, as `align.read_inputs`
    reads them: the ancestry's English masters and the layer's own plugins."""
    from tools.tree import provenance
    from tools.tree.english import load as load_english
    en_files: list[SourceFile] = []
    for item in layout.ancestry(layer):
        en_files += [(os.path.realpath(p), load_english(p))
                     for p in (layout.english(m) for m in item.masters)]
    es_files = list(provenance.source_files(str(d) for d in layout.plugin_dirs(layer)))
    return en_files, es_files


def counted(records: Iterable[Record], live_only: bool
            ) -> collections.Counter[tuple[str, str, str]]:
    return collections.Counter(
        (r.master, r.kind, engine_fold(r.topic)) for r in records
        if r.topic.strip() and (r.live or not live_only))


def as_written(records: Iterable[Record]) -> dict[tuple[str, str, str], str]:
    """(master, kind, id) -> the id as the record spells it, for the report."""
    return {(r.master, r.kind, engine_fold(r.topic)): r.topic
            for r in records if r.topic.strip()}


# --- seed -----------------------------------------------------------------

def seed_rows(en_files: list[SourceFile], es_files: list[SourceFile],
              registry: Registry, master: Callable[[str], str]) -> list[Row]:
    """The registry the current pairing implies, keeping the notes already written.

    `master` names each file's declared master (`layout.Tree.file_master`)."""
    en_topics, en_meta, en_records = side(en_files, master)
    es_topics, es_meta, es_records = side(es_files, master)
    pairs = dict(align.pair_topics(en_topics, es_topics, None,
                                   en_meta, es_meta, registry))
    notes = registry.notes()
    en_ids = counted(en_records, live_only=False)
    rows: list[Row] = []
    claimed: set[int] = set()

    def note_for(row: Row, fallback: str) -> str:
        return notes.get(row.key) or fallback

    for n, record in enumerate(es_records):
        if not record.live or not record.topic.strip():
            continue
        if record.kind == TOPIC:
            j = pairs.get(n)
            if j is not None and en_records[j].topic.strip():
                claimed.add(j)
                row = Row(en_records[j].master, TOPIC,
                          en_records[j].topic, record.topic, "")
                rows.append(Row(row.master, row.kind, row.topic_en, row.topic_es,
                                note_for(row, "")))
                continue
            row = Row(record.master, TOPIC, "", record.topic, "")
            rows.append(Row(row.master, row.kind, row.topic_en, row.topic_es,
                            note_for(row, "unpaired by the seed: decide by "
                                          "reading both topics")))
            continue
        # Another kind: a row only where the Spanish id is in no English master.
        if any((m, record.kind, engine_fold(record.topic)) in en_ids
               for m in {key[0] for key in en_ids}):
            continue
        row = Row(record.master, record.kind, "", record.topic, "")
        rows.append(Row(row.master, row.kind, row.topic_en, row.topic_es,
                        note_for(row, f"no English {record.kind} record "
                                      "carries this id")))

    live_es = [r for r in es_records if r.live and r.topic.strip()]
    es_ids = counted(live_es, live_only=True)
    for j, record in enumerate(en_records):
        if record.kind != TOPIC or not record.topic.strip() or j in claimed:
            continue
        elsewhere = sorted(m for m in {key[0] for key in es_ids} if m != record.master
                           and (m, TOPIC, engine_fold(record.topic)) in es_ids)
        row = Row(record.master, TOPIC, record.topic, "", "")
        rows.append(Row(row.master, row.kind, row.topic_en, row.topic_es,
                        note_for(row, "no Spanish record of its own"
                                 + (f"; the translation carries the id in "
                                    f"{', '.join(elsewhere)}" if elsewhere else ""))))
    return rows


def seed(layout: Tree, layer: str | None, path: str) -> int:
    registry = read_registry(path)
    en_files, es_files = sides(layout, layer)
    rows = seed_rows(en_files, es_files, registry, layout.file_master)
    written = write_registry(path, rows)
    by_kind = collections.Counter(r.kind for r in rows)
    print(f"topics: {written} rows -> {path} "
          f"({', '.join(f'{k} {n}' for k, n in sorted(by_kind.items()))}, "
          f"{sum(1 for r in rows if not r.topic_en)} without English, "
          f"{sum(1 for r in rows if not r.topic_es)} without Spanish)")
    return 0


# --- check ----------------------------------------------------------------

@dataclass(frozen=True)
class Problem:
    kind: str        # the problem class, for the report's first column
    master: str
    dialogue: str    # the dialogue kind the row or record carries
    topic_en: str
    topic_es: str
    detail: str

    def line(self) -> str:
        return (f"topics: {self.kind}: {self.master} {self.dialogue} "
                f"{self.topic_en or '(none)'} -> {self.topic_es or '(none)'}"
                f": {self.detail}")


def resolve(ids: collections.Counter[tuple[str, str, str]], master: str,
            kind: str, topic: str) -> tuple[int, list[str]]:
    """(records with that id in that master, where else the id occurs)."""
    key = engine_fold(topic)
    here = ids.get((master, kind, key), 0)
    elsewhere = sorted({f"{m} {k}" for (m, k, t), n in ids.items()
                        if t == key and n and (m, k) != (master, kind)})
    return here, elsewhere


def check_side(index: dict[tuple[str, str, str], list[Row]],
               ids: collections.Counter[tuple[str, str, str]],
               language: str) -> list[Problem]:
    """Stale and over-claiming rows, for one side of the registry."""
    out: list[Problem] = []
    for (master, kind, topic), rows in sorted(index.items()):
        here, elsewhere = resolve(ids, master, kind, topic)
        row = rows[0]
        if not here:
            detail = f"no live {language} {kind} record in {master}"
            if elsewhere:
                detail += f"; the id exists as {', '.join(elsewhere)}"
            out.append(Problem("stale", master, kind, row.topic_en,
                               row.topic_es, detail))
        elif len(rows) > here:
            out.append(Problem("over-claimed", master, kind, row.topic_en,
                               row.topic_es,
                               f"{len(rows)} rows name the {language} {kind} "
                               f"{topic!r} but {master} has {here} record(s)"))
    return out


def check_files(registry: Registry, en_files: list[SourceFile],
                es_files: list[SourceFile], heuristics: bool,
                master: Callable[[str], str]) -> tuple[list[Problem], list[str]]:
    """(problems, warnings) for one source layer; `master` names each
    file's declared master."""
    en_topics, en_meta, en_records = side(en_files, master)
    es_topics, es_meta, es_records = side(es_files, master)
    en_ids = counted(en_records, live_only=True)
    es_ids = counted(es_records, live_only=True)
    spelt = as_written(es_records) | as_written(en_records)

    problems: list[Problem] = []
    problems += check_side(registry.by_es, es_ids, "Spanish")
    problems += check_side(registry.by_en, en_ids, "English")

    # Every Topic record of either language needs a row; a record of another
    # kind needs one only when its id is in no English master.
    for (master, kind, topic), count in sorted(es_ids.items()):
        if kind == TOPIC:
            rows = len(registry.by_es.get((master, kind, topic), ()))
            if rows < count:
                problems.append(Problem(
                    "no-row", master, kind, "",
                    spelt[(master, kind, topic)],
                    f"{count} live Spanish record(s), {rows} row(s)"))
            continue
        if any((m, kind, topic) in en_ids for m in {key[0] for key in en_ids}):
            continue
        if not registry.by_es.get((master, kind, topic)):
            problems.append(Problem(
                "no-row", master, kind, "", spelt[(master, kind, topic)],
                f"no English {kind} record carries this id and no row says why"))
    for (master, kind, topic), count in sorted(en_ids.items()):
        if kind != TOPIC:
            continue
        rows = len(registry.by_en.get((master, kind, topic), ()))
        if rows < count:
            problems.append(Problem(
                "no-row", master, kind, spelt[(master, kind, topic)], "",
                f"{count} English record(s), {rows} row(s)"))

    warnings: list[str] = []
    if heuristics:
        warnings = heuristic_warnings(registry, en_topics, es_topics,
                                      en_meta, es_meta, en_records, es_records)
    return problems, warnings


def heuristic_warnings(registry: Registry, en_topics: list[align.Topic],
                       es_topics: list[align.Topic],
                       en_meta: list[align.TopicMeta],
                       es_meta: list[align.TopicMeta],
                       en_records: list[Record], es_records: list[Record]
                       ) -> list[str]:
    """Pairs the four stages would assign differently from the registry.

    Diagnostic only: the registry is the answer, and a warning here means
    either that the heuristics have drifted or that a committed row is worth
    re-reading. It costs a second pairing run, so `--no-heuristics` skips it.

    A stage that refuses to pair a topic the registry pairs is not a
    disagreement -- settling what the stages refuse is what the file is for,
    and every hand-decided row would otherwise warn forever. The two cases
    reported are a stage naming a different English topic, and a stage
    pairing a topic the registry leaves without one.
    """
    guessed = dict(align.pair_topics(en_topics, es_topics, None,
                                     en_meta, es_meta, None))
    out: list[str] = []
    for n, record in enumerate(es_records):
        if not record.live or record.kind != TOPIC or not record.topic.strip():
            continue
        rows = registry.by_es.get((record.master, TOPIC, engine_fold(record.topic)), [])
        if len(rows) != 1:
            continue
        committed = engine_fold(rows[0].topic_en)
        j = guessed.get(n)
        theirs = en_records[j].topic if j is not None else ""
        if engine_fold(theirs) == committed or not theirs.strip():
            continue
        out.append(f"topics: warning: {record.master} Topic "
                   f"{record.topic!r}: the registry says "
                   f"{rows[0].topic_en or '(none)'!r}, the stages say "
                   f"{theirs!r}")
    return out


def fold_problems(registry: Registry, live: frozenset[str]) -> list[Problem]:
    """A problem per Topic row of a Spanish id two English ids share whose
    note declares no fold, and per fold note on an id no other English id
    shares (the module docstring). A row with no Spanish id of its own
    joins the group of the id it folds into (`Registry.spanish`); one whose
    fold names no Spanish id, or two, is `fold-target`."""
    groups: dict[str, list[Row]] = {}
    out: list[Problem] = []
    for row in registry.rows:
        if row.kind != TOPIC or not row.topic_en:
            continue
        spanish = registry.spanish(row)
        if not row.topic_es:
            targets = registry.folds.get((row.master, row.kind, engine_fold(row.topic_en)))
            if targets is not None and len(targets) != 1:
                dev = deviations.NOTE.fullmatch(row.note)
                assert dev is not None  # fold_targets keys only such rows
                out.append(Problem(
                    "fold-target", row.master, row.kind, row.topic_en, "",
                    f"the note folds the topic by {dev.group(1)}, but "
                    + (f"{len(targets)} Spanish ids of {row.master} declare it "
                       f"({', '.join(targets)})" if targets else
                       f"no row of {row.master} with a Spanish id declares it")))
            if not spanish:
                continue
            row = Row(row.master, row.kind, row.topic_en, spanish, row.note)
        groups.setdefault(engine_fold(row.topic_es), []).append(row)
    for rows in groups.values():
        english = {engine_fold(row.topic_en) for row in rows}
        for row in rows:
            if len(english) > 1:
                why = deviations.note_problem(row.note, live, cite=True)
                if why is None:
                    continue
                others = sorted({f"{r.topic_en!r} ({r.master})" for r in rows
                                 if engine_fold(r.topic_en) != engine_fold(row.topic_en)})
                out.append(Problem(
                    "merged", row.master, row.kind, row.topic_en, row.topic_es,
                    f"the Spanish id also translates {', '.join(others)}, and the "
                    f"engine merges them; rename one (rename_topic.py --english) or "
                    f"declare the fold: {why}"))
            elif deviations.NOTE.fullmatch(row.note):
                out.append(Problem(
                    "stale-fold", row.master, row.kind, row.topic_en, row.topic_es,
                    "the note declares a fold, but no other English topic shares "
                    "the Spanish id"))
    return out


@dataclass(frozen=True)
class Release:
    """A layer's last release: its version and the commit it was built from."""
    layer: str
    version: str
    commit: str


def releases(table: str | os.PathLike[str], layer: str) -> list[Release]:
    """The layer's rows of the `releases` table, oldest version first;
    none for a layer that never shipped. The columns and the note's
    `built from <commit>` are the ones tools/build/release.py#COLUMNS and
    #BUILT_FROM write; they are spelled here so this check does not
    import the release tooling."""
    found: list[tuple[tuple[int, ...], Release]] = []
    for row in keeps.read(str(table), RELEASE_COLUMNS).rows.values():
        name, version, _sha = row.values
        if name != layer:
            continue
        if not row.note.startswith(BUILT_FROM):
            raise ValueError(f"{row.where()}: the note does not say {BUILT_FROM!r}<commit>")
        commit = row.note[len(BUILT_FROM):].split()[0]
        found.append((tuple(int(part) for part in version.split(".")),
                      Release(layer, version, commit)))
    return [release for _version, release in sorted(found)]


def last_release(table: str | os.PathLike[str], layer: str) -> Release | None:
    """The layer's newest release (`releases`), or None for a layer that
    never shipped."""
    found = releases(table, layer)
    return found[-1] if found else None


def shipped_text(root: str | os.PathLike[str], commit: str, path: str,
                 env: dict[str, str] | None = None) -> str | None:
    """The file at `path` (relative to `root`) as `commit` held it; None
    when the commit had no such file. An unknown commit is an error. `env`
    is git's environment (default: this process's)."""
    listed = subprocess.run(["git", "ls-tree", "--name-only", commit, "--", path],
                            cwd=root, capture_output=True, text=True, env=env)
    if listed.returncode != 0:
        raise ValueError(f"git cannot read release commit {commit}: {listed.stderr.strip()}")
    if not listed.stdout.strip():
        return None
    return subprocess.run(["git", "show", f"{commit}:{path}"], cwd=root, env=env,
                          capture_output=True, text=True, check=True).stdout


def shipped_problems(release: Release | None, shipped: Registry | None,
                     registry: Registry, keep: keeps.Keeps) -> list[Problem]:
    """A problem per Topic id the layer's last release shipped that its
    registry no longer carries, unless a keep row allows it, and per keep
    row that allows nothing.

    OpenMW 0.51 keeps a save's known topics by id and cannot migrate one
    (plan 261210-2200 D5), so a shipped id that is renamed or dropped
    leaves old saves without that topic. A layer that never shipped
    (`release` None) has no saves to break."""
    out: list[Problem] = []
    used: set[keeps.Key] = set()
    if release is not None and shipped is not None:
        current = {engine_fold(registry.spanish(row)) for row in registry.rows
                   if row.kind == TOPIC}
        gone: dict[str, Row] = {}
        for row in shipped.rows:
            if row.kind == TOPIC and row.topic_es and engine_fold(row.topic_es) not in current:
                gone.setdefault(engine_fold(row.topic_es), row)
        for row in gone.values():
            key = keep.key(row.topic_es)
            if key in keep:
                used.add(key)
                continue
            out.append(Problem(
                "shipped", row.master, row.kind, row.topic_en, row.topic_es,
                f"{release.layer} {release.version} (built from {release.commit}) "
                f"shipped this id and the registry no longer has it; OpenMW drops "
                f"a renamed topic from old saves (plan 261210-2200 D5): keep the id "
                f"and show the new word through phrase-forms, or allow it in "
                f"{os.path.basename(keep.path)}"))
    for row in keep.stale(used):
        out.append(Problem("stale-keep", "", TOPIC, "", row.values[0],
                           f"{row.where()} allows a removed shipped id, but the "
                           f"last release did not ship it or the registry still has "
                           f"it: {row.note}"))
    return out


def held_problems(held: keeps.Keeps, registry: Registry,
                  shipped: Callable[[str], Registry | None],
                  forms: Iterable[tuple[str, str]],
                  marked: Callable[[], set[str]] | None) -> list[Problem]:
    """A problem per row of the `held-topic-ids` table that does not hold
    (the module docstring).

    `shipped` gives the registry a release of the layer shipped, by its
    version, or None for a version the layer never released. `forms` is
    the (phrase, topic) of each phrase-forms row of the layer's ancestry.
    `marked` gives the forms the layer's markers write, folded; None when
    the check does not read the layer's lines (a mod layer), and then
    every held row needs its phrase-forms row. Ids compare as the engine
    folds them."""
    out: list[Problem] = []
    current = {engine_fold(registry.spanish(row)) for row in registry.rows
               if row.kind == TOPIC}
    pairs = list(forms)
    seen: dict[str, keeps.Row] = {}
    marks: set[str] | None = None
    for row in held.rows.values():
        name, wanted, version = row.values
        details: list[str] = []
        if engine_fold(name) in seen:
            details.append(f"the shipped id is held twice, also at "
                           f"{seen[engine_fold(name)].where()}")
        seen.setdefault(engine_fold(name), row)
        if engine_fold(name) not in current:
            details.append("the registry has no Topic id of the held shipped id")
        then = shipped(version)
        if then is None:
            details.append(f"the layer has no release {version} whose registry "
                           f"the check can read")
        elif engine_fold(name) not in {engine_fold(r.topic_es) for r in then.rows
                                       if r.kind == TOPIC}:
            details.append(f"release {version} did not ship the id")
        taken = engine_fold(wanted) in current
        if taken:
            details.append(f"the wanted id {wanted!r} is already a Topic id of the registry")
        opens = [(phrase, topic) for phrase, topic in pairs
                 if engine_fold(phrase) == engine_fold(wanted)]
        details += [f"the phrase-forms row {phrase!r} opens {topic!r}, not the held id"
                    for phrase, topic in opens if engine_fold(topic) != engine_fold(name)]
        # With no row, the wanted word must show through no marker: a mod
        # layer's lines are not read here, so there it needs its row.
        if not opens and not taken:
            if marked is None:
                details.append(f"no phrase-forms row shows {wanted!r} as the held id")
            else:
                if marks is None:
                    marks = marked()
                if engine_fold(wanted) in marks:
                    details.append(f"a marker writes {wanted!r}, but no phrase-forms "
                                   f"row opens the held id")
        out += [Problem("held", "", TOPIC, "", name, f"{row.where()}: {detail}")
                for detail in details]
    return out


def shipped_inputs(layout: Tree, name: str, env: dict[str, str] | None = None
                   ) -> tuple[Release | None, keeps.Keeps | None, dict[str, tuple[str, str | None]]]:
    """The latest release, held ids and each registry the check reads from Git,
    by version. The cache keys the same texts, including an absent file."""
    released = releases(layout.place(layout.root_id, "releases"), name)
    latest = released[-1] if released else None
    wanted = {latest.version} if latest else set()
    held = None
    if layout.has(name, "held-topic-ids"):
        held = keeps.read(str(layout.place(name, "held-topic-ids")), HELD_COLUMNS)
        wanted.update(row.values[2] for row in held.rows.values())
    relative = layout.place(name, "topics").relative_to(layout.root).as_posix()
    texts: dict[str, tuple[str, str | None]] = {}
    for release in released:
        if release.version in wanted and release.version not in texts:
            text = shipped_text(layout.root, release.commit, relative, env)
            texts[release.version] = (f"{release.commit}:{relative}", text)
    return latest, held, texts


def shipped_check(layout: Tree, layer: str | None, registry: Registry,
                  es_files: list[SourceFile] | None = None) -> list[Problem]:
    """`shipped_problems` for the layer, read from its last release, and
    `held_problems` for its `held-topic-ids` table. `es_files` are the
    layer's Spanish files, for the forms its markers write; None for a
    mod layer, whose lines this check does not read."""
    name = layout.layer(layer).id
    release, held, texts = shipped_inputs(layout, name)
    keep = keeps.read(str(layout.place(name, "shipped-topics-keep")), SHIPPED_KEEP_COLUMNS)
    read = {version: registry_text(text, source, layout.masters_everywhere())
            for version, (source, text) in texts.items() if text is not None}
    out = shipped_problems(release, read.get(release.version) if release else None,
                           registry, keep)
    if held is not None:
        from tools.links import phrase_forms
        forms = [(r.phrase, r.topic) for r in phrase_forms.layer_rows(layer)]

        def marked() -> set[str]:
            assert es_files is not None
            used = phrase_forms.used_forms(rec for _path, records in es_files
                                           for rec in records)
            return {engine_fold(form) for form in used}
        out += held_problems(held, registry, read.get, forms,
                             marked if es_files is not None else None)
    return out


def check(layout: Tree, layer: str | None, path: str, out: str, heuristics: bool) -> int:
    registry = read_registry(path)
    problems: list[Problem] = []
    warnings: list[str] = []
    es_files: list[SourceFile] | None = None
    if layout.layer(layer).mod is None:
        en_files, es_files = sides(layout, layer)
        problems, warnings = check_files(registry, en_files, es_files, heuristics,
                                         layout.file_master)
        problems += fold_problems(registry, deviations.live_ids(layout, layer))
    # A mod layer's own pairing is its build's (tools/mods/renames.py#Maps.own_problems);
    # here it is held only to the ids its last release shipped.
    problems += shipped_check(layout, layer, registry, es_files)
    for warning in warnings:
        print(warning, file=sys.stderr)
    for problem in sorted(problems, key=lambda p: (p.kind, master_key(p.master),
                                                   p.dialogue, p.topic_en.lower(),
                                                   p.topic_es.lower())):
        print(problem.line(), file=sys.stderr)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with atomic_text(out) as stream:
        stream.write("problem\tmaster\tkind\ttopic_en\ttopic_es\tdetail\n")
        for problem in sorted(problems, key=lambda p: (p.kind, p.master,
                                                       p.topic_en, p.topic_es)):
            stream.write("\t".join([problem.kind, problem.master, problem.dialogue,
                                    problem.topic_en, problem.topic_es,
                                    problem.detail]) + "\n")
    # Unconditional, so the count is always on the line the check runner
    # ratchets: a warning that appears is a number that has to move.
    print(f"topics: {len(warnings)} heuristic warnings", file=sys.stderr)
    print(f"topics: {len(problems)} problems (rows {len(registry)}) -> {out}",
          file=sys.stderr)
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("seed", "check"))
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    parser.add_argument("--registry", help="default: the layer's topic registry")
    parser.add_argument("--out", help="default: topics.tsv in the layer's tmp folder")
    parser.add_argument("--no-heuristics", dest="heuristics",
                        action="store_false",
                        help="skip the diagnostic second pairing run")
    args = parser.parse_args(argv[1:])
    try:
        layout = tree()
        registry = args.registry or str(layout.place(args.layer, "topics"))
        if args.command == "seed":
            return seed(layout, args.layer, registry)
        out = args.out or str(layout.tmp(args.layer) / "topics.tsv")
        return check(layout, args.layer, registry, out, args.heuristics)
    except (OSError, ValueError, KeyError) as error:
        print(f"topics: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
