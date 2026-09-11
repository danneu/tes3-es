#!/usr/bin/env python3
"""The topic registry: which English dialogue topic each Spanish one translates.

Usage:
    topics.py seed  [--terms terms] [--registry topics.tsv]
    topics.py check [--terms terms] [--registry topics.tsv]
                    [--out tmp/topics.tsv] [--no-heuristics]

`topics.tsv` at the repo root is the committed answer to "which English topic
is this Spanish topic". Before it, `align.pair_topics` guessed the pairing on
every run through four heuristic stages, and a rename, a lost entry or a
changed filter could re-pair a topic without anything failing. Now the
registry is stage 0 of the pairing and this checker is a gate in `just lint`.

Columns, one row per topic the translation carries:

    master  kind  topic_en  topic_es  note

`master` is the English master the pairing belongs to (Morrowind, Tribunal,
Bloodmoon); a row for a record of a plugin that only patches those masters
(`Correccion Quests`) names the master it patches. `kind` is the dialogue
type. `topic_es` empty means the English topic has no Spanish record of its
own; `topic_en` empty means the Spanish topic has no English original --
either a Spanish-only addition or a pairing still unsettled. Both cases need
a note. Ids are stored as the records write them and compared case-folded.

Which kinds need rows
---------------------
Only `Topic`. Greeting, Voice and Persuasion ids are engine-fixed and
identical in both languages (10, 8 and 10 ids, no divergence), and a Journal
id is internal and also identical -- with three exceptions, the Spanish
records whose id a replace pass mangled (`HH_SunkenTreaClaro`), which carry a
row each so the divergence is recorded rather than tolerated. So the registry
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
  * a Spanish record of another kind whose id is in no English master.
With `--heuristics` (the default) the four pairing stages are run once more
with an empty registry and every pair they would assign differently is
printed as a warning; warnings are not problems and do not fail the check.
Their count is always on stderr (`topics: N heuristic warnings`), so the
check runner can ratchet it.
"""

from __future__ import annotations

import argparse
import collections
import os
import sys
from dataclasses import dataclass
from collections.abc import Iterable, Iterator
from typing import TYPE_CHECKING, Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import align  # noqa: E402
from atomic import atomic_text  # noqa: E402

if TYPE_CHECKING:
    from provenance import SourceFile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_REGISTRY = os.path.join(HERE, "topics.tsv")
DEF_OUT = os.path.join(HERE, "tmp", "topics.tsv")

COLUMNS = ("master", "kind", "topic_en", "topic_es", "note")
TOPIC = "Topic"

# The masters in load order; anything else is a plugin that patches them and
# sorts last. `master_of` names a Spanish plugin directory after its master.
MASTERS = ("Morrowind", "Tribunal", "Bloodmoon")

HEADER = """\
# The topic registry: which English dialogue topic each Spanish one
# translates. Read by scripts/align.py as stage 0 of `pair_topics` (a topic
# named here is never guessed at) and checked by `just topics`, which is part
# of `just lint`. Written by `python3 scripts/topics.py seed`; edited by hand
# for the rows the pairing cannot settle, and by scripts/rename_topic.py when
# a Spanish topic id changes.
#
# Columns: master<TAB>kind<TAB>topic_en<TAB>topic_es<TAB>note
#   master   the English master the pairing belongs to (Morrowind, Tribunal,
#            Bloodmoon); a row for a record of a plugin that only patches
#            them ("Correccion Quests") names the master it patches.
#   kind     the dialogue type. Only Topic ids differ between the two
#            languages, so Topic rows are required for every record on both
#            sides; a row of another kind records a divergence that should
#            not exist (a mangled Journal id).
#   topic_en empty: the Spanish topic has no English original -- a
#            Spanish-only addition, or a pairing nobody has settled yet.
#   topic_es empty: the English topic has no Spanish record of its own.
#   note     required whenever one of the two sides is empty; says why.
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
        """What identifies a row: the ids case-folded."""
        return (self.master, self.kind,
                self.topic_en.lower(), self.topic_es.lower())


@dataclass(frozen=True)
class Record:
    """One Dialogue record of either language."""
    master: str
    kind: str
    topic: str
    live: bool


def master_key(master: str) -> tuple[int, str]:
    return (MASTERS.index(master) if master in MASTERS else len(MASTERS),
            master.lower())


def sort_key(row: Row) -> tuple[tuple[int, str], str, str, str]:
    return (master_key(row.master), row.kind,
            row.topic_en.lower(), row.topic_es.lower())


class Registry:
    """The rows of `topics.tsv`, indexed the way the pairing needs them."""

    def __init__(self, rows: Iterable[Row], path: str = DEF_REGISTRY) -> None:
        self.rows: list[Row] = sorted(rows, key=sort_key)
        self.path = path
        self.by_es: dict[tuple[str, str, str], list[Row]] = {}
        self.by_en: dict[tuple[str, str, str], list[Row]] = {}
        for row in self.rows:
            if row.topic_es:
                self.by_es.setdefault(
                    (row.master, row.kind, row.topic_es.lower()), []).append(row)
            if row.topic_en:
                self.by_en.setdefault(
                    (row.master, row.kind, row.topic_en.lower()), []).append(row)

    def __len__(self) -> int:
        return len(self.rows)

    @property
    def kinds(self) -> frozenset[str]:
        """The dialogue kinds the registry speaks for."""
        return frozenset(row.kind for row in self.rows)

    def notes(self) -> dict[tuple[str, str, str, str], str]:
        return {row.key: row.note for row in self.rows}


def read_registry(path: str | os.PathLike[str] = DEF_REGISTRY) -> Registry:
    """Parse `topics.tsv`. A missing file is an empty registry, not an error."""
    rows: list[Row] = []
    if not path or not os.path.exists(path):
        return Registry(rows, str(path))
    with open(path, encoding="utf-8") as stream:
        for number, raw in enumerate(stream, 1):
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
    return Registry(rows, str(path))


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


def side(files: list[SourceFile]) -> tuple[list[align.Topic],
                                           list[align.TopicMeta], list[Record]]:
    """(topics, meta, records) for one language, all three in the same order."""
    _index, topics, _in_topic = align.scan(items for _, items in files)
    meta = align.topic_meta(files)
    live = deleted_topics(files)
    records = [Record(master=meta[n][0], kind=topics[n][1] or "",
                      topic=topics[n][0], live=live[n])
               for n in range(len(topics))]
    return topics, meta, records


def layers(terms: str) -> list[dict[str, Any]]:
    import provenance
    from term_store import Store
    return provenance.ordered_layers(list(Store.load(terms).layers.values()))


def sides(terms: str) -> Iterator[tuple[list[SourceFile], list[SourceFile]]]:
    """(English files, Spanish files) per source layer, as align.main builds them."""
    import provenance
    english: dict[str, list[SourceFile]] = {}
    for layer in layers(terms):
        name, parent = layer["id"], layer["parent"]
        en_files = list(english[parent] if parent else []) + [
            (os.path.realpath(p), align.read_json(p)) for p in layer["en"]]
        english[name] = en_files
        yield en_files, list(provenance.source_files(layer["es"]))


def counted(records: Iterable[Record], live_only: bool
            ) -> collections.Counter[tuple[str, str, str]]:
    return collections.Counter(
        (r.master, r.kind, r.topic.lower()) for r in records
        if r.topic.strip() and (r.live or not live_only))


def as_written(records: Iterable[Record]) -> dict[tuple[str, str, str], str]:
    """(master, kind, id) -> the id as the record spells it, for the report."""
    return {(r.master, r.kind, r.topic.lower()): r.topic
            for r in records if r.topic.strip()}


# --- seed -----------------------------------------------------------------

def seed_rows(en_files: list[SourceFile], es_files: list[SourceFile],
              registry: Registry) -> list[Row]:
    """The registry the current pairing implies, keeping the notes already written."""
    en_topics, en_meta, en_records = side(en_files)
    es_topics, es_meta, es_records = side(es_files)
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
        if any((m, record.kind, record.topic.lower()) in en_ids for m in MASTERS):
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
        elsewhere = sorted(m for m in MASTERS if m != record.master
                           and (m, TOPIC, record.topic.lower()) in es_ids)
        row = Row(record.master, TOPIC, record.topic, "", "")
        rows.append(Row(row.master, row.kind, row.topic_en, row.topic_es,
                        note_for(row, "no Spanish record of its own"
                                 + (f"; the translation carries the id in "
                                    f"{', '.join(elsewhere)}" if elsewhere else ""))))
    return rows


def seed(terms: str, path: str) -> int:
    registry = read_registry(path)
    rows: list[Row] = []
    for en_files, es_files in sides(terms):
        rows.extend(seed_rows(en_files, es_files, registry))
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
    """(records with that id in that master, where else the id occurs).

    A row of a patch plugin ("Correccion Quests") names the master it
    patches, so its records are looked for in every master.
    """
    low = topic.lower()
    here = ids.get((master, kind, low), 0)
    if master not in MASTERS:
        here = sum(n for (m, k, t), n in ids.items() if k == kind and t == low)
    elsewhere = sorted({f"{m} {k}" for (m, k, t), n in ids.items()
                        if t == low and n and (m, k) != (master, kind)})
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
                es_files: list[SourceFile], heuristics: bool
                ) -> tuple[list[Problem], list[str]]:
    """(problems, warnings) for one source layer."""
    en_topics, en_meta, en_records = side(en_files)
    es_topics, es_meta, es_records = side(es_files)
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
            if master not in MASTERS:
                rows = sum(len(v) for (m, k, t), v in registry.by_es.items()
                           if k == kind and t == topic)
            if rows < count:
                problems.append(Problem(
                    "no-row", master, kind, "",
                    spelt[(master, kind, topic)],
                    f"{count} live Spanish record(s), {rows} row(s)"))
            continue
        if any((m, kind, topic) in en_ids for m in MASTERS):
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
        rows = registry.by_es.get((record.master, TOPIC, record.topic.lower()), [])
        if len(rows) != 1:
            continue
        committed = rows[0].topic_en.lower()
        j = guessed.get(n)
        theirs = en_records[j].topic if j is not None else ""
        if theirs.lower() == committed or not theirs.strip():
            continue
        out.append(f"topics: warning: {record.master} Topic "
                   f"{record.topic!r}: the registry says "
                   f"{rows[0].topic_en or '(none)'!r}, the stages say "
                   f"{theirs!r}")
    return out


def check(terms: str, path: str, out: str, heuristics: bool) -> int:
    registry = read_registry(path)
    problems: list[Problem] = []
    warnings: list[str] = []
    for en_files, es_files in sides(terms):
        found, warned = check_files(registry, en_files, es_files, heuristics)
        problems.extend(found)
        warnings.extend(warned)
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
    parser.add_argument("--terms", default=os.path.join(HERE, "terms"))
    parser.add_argument("--registry", default=DEF_REGISTRY)
    parser.add_argument("--out", default=DEF_OUT)
    parser.add_argument("--no-heuristics", dest="heuristics",
                        action="store_false",
                        help="skip the diagnostic second pairing run")
    args = parser.parse_args(argv[1:])
    try:
        if args.command == "seed":
            return seed(args.terms, args.registry)
        return check(args.terms, args.registry, args.out, args.heuristics)
    except (OSError, ValueError, KeyError) as error:
        print(f"topics: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
