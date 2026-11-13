#!/usr/bin/env python3
"""Check that every Spanish cell filter covers the cells its English covers.

A dialogue cell filter (speaker_cell, Cell/NotCell ids) and a GetPCCell
literal match every cell whose name starts with them, case-insensitively
(openmw f4bec414, apps/openmw/mwdialogue/filter.cpp:196-203,
apps/openmw/mwscript/cellextensions.cpp:175); a ShowMap literal does the
same over the exterior cells that carry a name (apps/openmw/mwscript/
guiextensions.cpp:130-134). The Spanish plugins rename cells, so a Spanish
value can name a live cell (what cell_refs.py checks) and still cover other
cells than the English it replaces: "Roca del Cuervo, Mina" covered the
abandoned shaft and missed the entrance that the English "Raven Rock, Mine"
covers (DEC-0236).

Records are compared one to one where the pairing is unambiguous, and by
value where it is not. rename_topic.py rewrites a topic's Dialogue id and
leaves its infos' ids alone, so an info of a renamed topic pairs with its
English by the English topic topics.tsv names and the same id. A Spanish
info whose id no English info has (the upstream translation re-created some
infos under new ids) pairs with the English info align.dialogue_fallback
gives it by the cell-blind `entry_shape` alone (refit_keys). What is left,
the infos of a merged or split topic, which topics.tsv pairs with several
partners in one master, a re-created info whose shape group is ambiguous,
and their English counterparts, is compared by value. Every live Spanish
record of a key is compared with the English, so a plugin's copy that a
later plugin overrides (live when that plugin is not loaded) is checked too.
A Spanish file's master is the one its layer declares for its plugin
directory (tools/layout.py).

Cells are paired English -> Spanish from the tree itself: an exterior by its
grid; an interior by its own name when the Spanish plugins keep it, else by
the references the renamed Spanish cell carries over from the English one
(object id and position, which a rename leaves untouched). A renamed Spanish
interior two English interiors would claim goes to the one sharing more
references with it. An English interior that pairs with no Spanish cell, or
ties, is reported only when a value covers it: then the check cannot say
what that value covers. ShowMap sees an exterior whose English cell carries
a name, so a Spanish override that empties it loses the cell.

With cover(V), the Spanish names of the English cells an English value V
covers, four findings:

  record    a live Spanish Script, or an info paired with an English info as
            above, whose values' cells, as a multiset per role (speaker_cell,
            Cell or NotCell filter, GetPCCell, ShowMap), differ from the
            cover(V) of its English record's values: a value swapped for a
            sibling value, or moved to another role, is caught here, which
            the value checks below cannot see. GetPCCell and ShowMap calls
            are compared in line order where both records hold as many
            (two or more) of the role, so two calls that trade values are
            caught too;
  spanish   a value in any other live Spanish record whose Spanish cells are
            cover(V) for no English value V of the same kind; reported
            against the nearest V;
  running   a value in an English record the Spanish plugins leave running
            (cell_refs.unreplaced), whose Spanish cells are not cover(V) of
            that same value;
  english   a value in an English record the Spanish plugins replace with
            no record of the same key, whose cover(V) no Spanish value of
            the same kind reproduces.

An English bare multi-word ShowMap argument is read by its first word, as
the engine reads it; a bare multi-word GetPCCell does not compile and is
skipped (read_as).
A value that covers no cell at all is cell_refs.py's to report, and is
skipped here, but for one case: in the line-order pass an English call that
covers cells against a Spanish one that covers none is a loss (a Spanish
ShowMap naming only an interior covers nothing, and cell_refs.py accepts
it). Exceptions: the layer's `cell-parity-keep` file (kind, value, note), with
the kind and the value as the report prints them ("ShowMap <value>" for a
ShowMap literal; "<Type> <id>" for a record finding), and the note
`<DEV id>: <why>` naming the layer's live entry and citing its DEC or TOOL
entry (keep_notes).

Not done, and why:
  - one Spanish -> English topic map across masters: the same English
    topic has different Spanish names in two masters ("my trade" is "mi
    oficio" in Morrowind and "mi ocupación" in Tribunal), so a pair is
    one to one within a master, and a merged or split topic, which has
    no one-to-one partner, stays on the value pass;
  - pairing infos by id alone, across topics: the engine orders and
    replaces infos per dialogue;
  - pairing cells through the cell-names table (tools/tree/cell_names.py):
    until the cells revert, that table's own check derives its rows from
    `pair_cells`, and it holds no region names;
  - ShowMap read like a filter over every cell: it never marks an
    interior;
  - a record's values compared as sets: a value written twice where the
    English has two different ones would pass;
  - re-created infos refit with `dialogue_fallback`'s signature groups:
    the signature carries speaker_cell, so where a cell name is the same
    in both languages a swapped info pairs with the English whose value
    it took;
  - line order for every role: a speaker_cell is one value per info, and
    a filter list is a set of conditions;
  - a report of an English call that covers nothing: a vanilla dead
    literal is not the translation's fault;
  - a Spanish ShowMap literal that names only an interior reported by
    cell_refs.py: that check reads names, not what a function can
    reach, and the covers are computed here.

A mod layer (tools/layout.py) compares its generated plugin with its
pinned English source instead (`mod_check`).

Usage:
    cell_parity.py --en <master.json>... --src <plugin_dir>... [--registry topics.tsv]
Prints one block per problem, then
    cell-parity: N problems, M stale (K kept)
and exits non-zero when N or M is not zero.
"""

from __future__ import annotations

import argparse
import bisect
import json
import os
import sys
from collections import Counter
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Iterable

from tools.tree import align  # noqa: E402
from tools.checks import cell_refs  # noqa: E402
from tools.tree import keeps  # noqa: E402
from tools.edit import rename_cell  # noqa: E402
from tools.links import topics  # noqa: E402
from tools.tree.english import load as load_english

if TYPE_CHECKING:
    from tools.layout import Tree
    from tools.mods.renames import Maps

Record = dict[str, Any]
RefKey = tuple[str, int, int, int]
# A value and whether it is a ShowMap literal, which sees named exteriors only.
Value = tuple[bool, str]
Cells = frozenset[str]

KEEP_COLUMNS: tuple[str, ...] = ("kind", "value", "note")
KINDS: tuple[str, ...] = ("record", "spanish", "running", "english")


def label(value: Value) -> str:
    return f"ShowMap {value[1]}" if value[0] else value[1]


ORIGIN = (0.0, 0.0, 0.0)


def ref_keys(rec: Record) -> Counter[RefKey]:
    """The references of a cell as (object id, rounded position)."""
    return Counter((str(ref.get("id", "")).lower(),
                    round(float(pos[0])), round(float(pos[1])), round(float(pos[2])))
                   for ref in rec.get("references") or [] if not ref.get("deleted")
                   for pos in (ref.get("translation") or ORIGIN,))


@dataclass
class World:
    """The cells after one load order: interiors by name, exteriors by grid."""
    interiors: dict[str, str] = field(default_factory=dict)          # lower -> name
    refs: dict[str, Counter[RefKey]] = field(default_factory=dict)  # lower -> refs
    names: cell_refs.Names = field(default_factory=cell_refs.Names)

    def load(self, records: list[Record]) -> None:
        self.names.load(records)
        for rec in records:
            if rec.get("type") != "Cell" or not cell_refs.interior(rec):
                continue
            low = str(rec.get("name") or "").lower()
            if cell_refs.deleted(rec):
                self.interiors.pop(low, None)
                self.refs.pop(low, None)
            else:
                self.interiors[low] = str(rec.get("name") or "")
                self.refs.setdefault(low, Counter()).update(ref_keys(rec))

    def exterior(self, grid: tuple[int, int]) -> str:
        """The name the engine shows for an exterior grid."""
        name, region = self.names.exteriors[grid]
        if name:
            return name
        if region:
            return self.names.regions.get(region.lower(), region)
        return self.names.default

    def mapped(self, grid: tuple[int, int]) -> bool:
        """Whether ShowMap sees the grid: only a cell's own name counts."""
        return bool(self.names.exteriors[grid][0])


@dataclass(frozen=True)
class Pair:
    english: str   # lower case
    spanish: str   # lower case
    mapped: bool   # a named exterior, which ShowMap sees


def pair_cells(en: World, es: World) -> tuple[list[Pair], dict[str, str]]:
    """A Pair for every English cell the tree pairs, and the English
    interiors it cannot pair, with the reason.

    An exterior pairs per grid, so a name shared by several grids appears
    once per grid; ShowMap sees it when its English carries a name, so a
    Spanish override that empties the name loses it. A renamed Spanish
    interior that several English interiors would claim goes to the one
    that shares the most references with it; the others, or all of them
    on a tie, are unpaired.
    """
    pairs: list[Pair] = []
    unpaired: dict[str, str] = {}
    for grid in sorted(en.names.exteriors):
        if grid in es.names.exteriors:
            pairs.append(Pair(en.exterior(grid).lower(), es.exterior(grid).lower(),
                              en.mapped(grid)))
    new = {low: es.refs.get(low, Counter()) for low in es.interiors
           if low not in en.interiors}
    # Reference -> the renamed Spanish cells that hold it. Only a candidate
    # sharing a reference scores above zero, and a zero score never pairs
    # nor ties a positive one, so scoring just these gives the same result
    # as scoring every candidate.
    holders: dict[RefKey, set[str]] = {}
    for cand, theirs in new.items():
        for ref, n in theirs.items():
            if n > 0:
                holders.setdefault(ref, set()).add(cand)
    best: dict[str, tuple[int, str]] = {}   # English lower -> (score, Spanish lower)
    for low, name in sorted(en.interiors.items()):
        if low in es.interiors:
            pairs.append(Pair(low, low, False))
            continue
        mine = en.refs.get(low, Counter())
        cands = {cand for ref, n in mine.items() if n > 0 for cand in holders.get(ref, ())}
        scored = sorted(((sum((mine & new[cand]).values()), cand) for cand in cands),
                        reverse=True)
        if not scored or scored[0][0] == 0:
            unpaired[name] = "no renamed Spanish cell shares a reference with it"
        elif len(scored) > 1 and scored[1][0] == scored[0][0]:
            unpaired[name] = (f"it shares as many references with {es.interiors[scored[0][1]]!r} "
                              f"as with {es.interiors[scored[1][1]]!r}")
        else:
            best[low] = scored[0]
    claims: dict[str, list[tuple[int, str]]] = {}
    for low, (score, cand) in best.items():
        claims.setdefault(cand, []).append((score, low))
    for cand, who in sorted(claims.items()):
        who.sort(reverse=True)
        top = who[0][0]
        winners = [low for score, low in who if score == top]
        if len(winners) == 1:
            pairs.append(Pair(winners[0], cand, False))
        for score, low in who:
            if len(winners) == 1 and low == winners[0]:
                continue
            rivals = sorted(en.interiors[w] for w in winners if w != low)
            unpaired[en.interiors[low]] = (
                f"{es.interiors[cand]!r} is claimed as strongly by {rivals[0]!r}"
                if score == top else
                f"{rivals[0]!r} shares more references with {es.interiors[cand]!r}")
    return pairs, unpaired


def starting(names: list[str], prefix: str) -> range:
    """The positions of the sorted `names` that start with `prefix`: every
    such name sorts at or after the prefix, and they sort together."""
    first = bisect.bisect_left(names, prefix)
    last = first
    while last < len(names) and names[last].startswith(prefix):
        last += 1
    return range(first, last)


class Cover:
    """The cells a value covers, as lower-cased Spanish names."""

    def __init__(self, pairs: list[Pair], unpaired: dict[str, str], es: World) -> None:
        self.pairs = pairs
        self.unpaired = unpaired
        self.shown_as: dict[str, str] = {low: name for low, name in es.interiors.items()}
        self.all: set[str] = set(self.shown_as)
        self.map: set[str] = set()
        for grid in es.names.exteriors:
            name = es.exterior(grid)
            self.shown_as[name.lower()] = name
            self.all.add(name.lower())
            if es.mapped(grid):
                self.map.add(name.lower())
        # Sorted by name, so the names a prefix covers are one run (`starting`).
        self.by_english = sorted(pairs, key=lambda p: p.english)
        self.english_names = [p.english for p in self.by_english]
        self.sorted_all = sorted(self.all)
        self.sorted_map = sorted(self.map)

    def english(self, value: Value) -> Cells:
        """The Spanish names of the English cells `value` covers."""
        low = value[1].lower()
        return frozenset(self.by_english[n].spanish
                         for n in starting(self.english_names, low)
                         if self.by_english[n].mapped or not value[0])

    def lost(self, value: Value) -> list[str]:
        """The English interiors `value` covers that pair with no Spanish cell."""
        low = value[1].lower()
        return [] if value[0] else sorted(e for e in self.unpaired if e.lower().startswith(low))

    def runtime(self, value: Value) -> Cells:
        """The Spanish cells `value` covers at runtime."""
        low = value[1].lower()
        names = self.sorted_map if value[0] else self.sorted_all
        return frozenset(names[n] for n in starting(names, low))

    def shown(self, cells: Iterable[str]) -> list[str]:
        return sorted(self.shown_as.get(c, c) for c in cells)


def values(corpus: dict[str, list[Record]], english: bool = False) -> dict[Value, list[str]]:
    """Every prefix-matched cell value in the records -> the records naming it.

    An unquoted multi-word argument is read as read_as() says: an English
    ShowMap by its first word, which is what the engine matches; an English
    GetPCCell not at all, since its script does not compile; a Spanish one
    is cell_refs.py's to report, so it is skipped here.
    """
    out: dict[Value, list[str]] = {}
    for ref in cell_refs.refs(corpus):
        if not read_as(ref, english):
            continue
        out.setdefault((ref.func == "showmap", ref.value), []).append(f"{ref.path}: {ref.record}")
    return out


def jaccard(a: Cells, b: Cells) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


def nearest(target: Cells, among: Iterable[Cells]) -> Cells:
    """The cell set closest to `target`; the empty set when there is none."""
    return max(among, key=lambda c: (jaccard(target, c), -len(target ^ c)), default=frozenset())


RecKey = tuple[str, ...]


def record_key(rec: Record, topic: str) -> RecKey | None:
    """How a record pairs across languages: a Script by id, an info by
    (topic, id), both lower case; None for other records."""
    t, rid = rec.get("type"), str(rec.get("id", "")).lower()
    if t == "Script":
        return ("Script", rid)
    if t == "DialogueInfo":
        return ("DialogueInfo", topic, rid)
    return None


TopicMap = dict[tuple[str, str], str]   # (master, Spanish topic) -> English topic


def master_of(path: str, file_master: dict[str, str] | None) -> str:
    """The master of a content file as its layer declares it (`file_master`,
    built from tools/layout.py); an undeclared file is an error
    (plan/261020-0900/I3)."""
    if not file_master or path not in file_master:
        raise ValueError(f"{path}: no declared master")
    return file_master[path]


def check_masters(corpus: dict[str, list[Record]], file_master: dict[str, str] | None,
                  registry: topics.Registry | None) -> None:
    """Exit when a Spanish file's master is in no registry row: its renamed
    topics would pair with nothing, silently."""
    if registry is None or not len(registry):
        return
    known = {row.master for row in registry.rows}
    for path in corpus:
        master = master_of(path, file_master)
        if master not in known:
            sys.exit(f"cell-parity: {path}: master {master!r} is in no row of the "
                     f"topic registry (known: {', '.join(sorted(known))})")


def topic_map(registry: topics.Registry) -> TopicMap:
    """(master, Spanish Topic id) -> the English Topic id it translates, ids
    lower case, for the topics.tsv pairs that are one to one in their master.

    rename_topic.py rewrites only the Dialogue id and AddTopic literals
    (rename_in_dir) and the registry row (update_registry); the infos keep
    their ids, so an info of a renamed topic pairs with its English by the
    English topic and the same id. A merged or split topic (an id with
    several partners in one master) has no such pairing and is left to the
    value checks.
    """
    es_en: dict[tuple[str, str], set[str]] = {}
    en_es: dict[tuple[str, str], set[str]] = {}
    for row in registry.rows:
        if row.kind != topics.TOPIC or not row.topic_en or not row.topic_es:
            continue
        es, en = row.topic_es.lower(), row.topic_en.lower()
        es_en.setdefault((row.master, es), set()).add(en)
        en_es.setdefault((row.master, en), set()).add(es)
    out: TopicMap = {}
    for (master, es), ens in es_en.items():
        en = next(iter(ens))
        if len(ens) == 1 and len(en_es[(master, en)]) == 1:
            out[(master, es)] = en
    return out


def refit_keys(masters: dict[str, list[Record]], corpus: dict[str, list[Record]],
               registry: topics.Registry | None,
               file_master: dict[str, str] | None) -> dict[int, RecKey]:
    """id(Spanish info) -> the key of the English info it translates, for the
    Spanish infos whose ids no English info has (the upstream translation
    re-created them under new ids).

    The pairing is align.dialogue_fallback's: the topics as pair_topics pairs
    them (topics.tsv first), and inside a paired topic the entries by
    `entry_shape` alone, in record order where both sides hold as many of a
    shape (shape_only). The signature groups are skipped on purpose: their
    `info_sig` carries speaker_cell, so where a cell name is the same in both
    languages they would pair a swapped info with the English whose value it
    took, and the swap would pass.
    """
    en_files = list(masters.items())
    es_files = list(corpus.items())
    _en, en_topics, _en_in = align.scan(recs for _p, recs in en_files)
    _es, es_topics, _es_in = align.scan(recs for _p, recs in es_files)
    fallback, _spare, paired = align.dialogue_fallback(
        en_topics, es_topics, scoped=True,
        en_meta=align.topic_meta(en_files, lambda p: master_of(p, file_master)),
        es_meta=align.topic_meta(es_files, lambda p: master_of(p, file_master)),
        registry=registry, shape_only=True)
    en_ids = {str(rec.get("id", "")).lower() for recs in masters.values() for rec in recs
              if rec.get("type") == "DialogueInfo"}
    out: dict[int, RecKey] = {}
    n = -1
    for _path, records in es_files:
        here: int | None = None   # scan does not carry a topic across files
        for rec in records:
            t = rec.get("type")
            if t == "Dialogue":
                n += 1
                here = n
                continue
            rid = str(rec.get("id", "")).lower()
            if t != "DialogueInfo" or here is None or rid in en_ids:
                continue
            en_id = fallback.get((here, rid))
            if en_id is not None and here in paired:
                out[id(rec)] = ("DialogueInfo", en_topics[paired[here]][0].lower(), en_id)
    return out


def keyed_all(corpus: dict[str, list[Record]],
              renamed: TopicMap | None = None,
              file_master: dict[str, str] | None = None,
              refit: dict[int, RecKey] | None = None
              ) -> dict[RecKey, list[tuple[str, Record]]]:
    """Every record of each key in load order, with its path. An info
    under a Topic that `renamed` (topic_map) names for the file's master
    (`file_master`, from the layer declarations)
    is keyed by the English topic; an info `refit` (refit_keys) names, by
    the English info it translates. Two Spanish records can share a key: a
    later plugin's copy of an info (same id, or a re-created one that
    refit_keys pairs with the same English), and each is live wherever the
    later plugin is not loaded."""
    out: dict[RecKey, list[tuple[str, Record]]] = {}
    for path, records in corpus.items():
        topic = ""
        master = master_of(path, file_master) if renamed else ""
        for rec in records:
            if rec.get("type") == "Dialogue":
                topic = str(rec.get("id", "")).lower()
                if renamed and rec.get("dialogue_type") == topics.TOPIC:
                    topic = renamed.get((master, topic), topic)
            key = (refit or {}).get(id(rec)) or record_key(rec, topic)
            if key is not None:
                out.setdefault(key, []).append((path, rec))
    return out


def keyed(corpus: dict[str, list[Record]]) -> dict[RecKey, tuple[str, Record]]:
    """The last record of each key in load order, with its path: the one
    the engine keeps (used for the English masters)."""
    return {key: recs[-1] for key, recs in keyed_all(corpus).items()}


# What a value does in its record: "speaker_cell", "Cell filter", "NotCell
# filter", or the script function ("getpccell", "showmap"). A record that
# turns one role into another covers the same cells for another purpose.
Role = str


# The roles a record states in line order (script calls); see check().
ORDERED_ROLES: tuple[Role, ...] = ("getpccell", "showmap")
# A value in the record pass: its role, whether it is a ShowMap literal, its cells.
CellKey = tuple[Role, bool, Cells]


def role(ref: cell_refs.Ref) -> Role:
    return ref.func or ref.where


def read_as(ref: cell_refs.Ref, english: bool) -> bool:
    """Whether a prefix-matched value is compared at all.

    Of the prefix functions, a bare multi-word argument is read by its first
    word only for ShowMap; a multi-word GetPCCell does not compile
    (cell_refs.first_word_compiles, which cites the engine). An English
    multi-word GetPCCell is therefore skipped; a Spanish multi-word argument
    of any function is cell_refs.py's to report.
    """
    if ref.exact:
        return False
    if not ref.multiword:
        return True
    return english and cell_refs.first_word_compiles(ref.func)


def record_values(path: str, rec: Record, english: bool) -> list[tuple[Role, Value]]:
    """The prefix-matched cell values of one record, as values() reads them,
    each with its role."""
    return [(role(ref), (ref.func == "showmap", ref.value))
            for ref in cell_refs.refs({path: [rec]}) if read_as(ref, english)]


def check(masters: dict[str, list[Record]], corpus: dict[str, list[Record]],
          kept: keeps.Keeps, used: set[keeps.Key],
          registry: topics.Registry | None = None,
          file_master: dict[str, str] | None = None) -> list[str]:
    """Every problem, one block of lines each; `used` collects keep rows.
    `registry` (topics.tsv) pairs the infos of renamed topics; `file_master`
    names the master of each content file, English and Spanish (see master_of)."""
    check_masters(corpus, file_master, registry)
    en, es = World(), World()
    for records in masters.values():
        en.load(records)
        es.load(records)
    for records in corpus.values():
        es.load(records)
    pairs, unpaired = pair_cells(en, es)
    cover = Cover(pairs, unpaired, es)
    lines: list[str] = []

    effective = cell_refs.unreplaced(masters, {})    # the masters' own load order
    running = cell_refs.unreplaced(masters, corpus)  # what the Spanish leave alone
    left = {id(rec) for recs in running.values() for rec in recs}
    replaced = {path: [rec for rec in recs if id(rec) not in left]
                for path, recs in effective.items()}

    # Records that pair by key: a Spanish live Script or info whose English
    # record of the same key it replaces, an info of a renamed topic by the
    # English topic (topic_map), a re-created info by the English info its
    # shape pairs it with (refit_keys). They are compared one to one; the
    # rest (the infos of merged or split topics, ambiguous shapes,
    # Spanish-only records) only by value.
    replaced_ids = {id(rec) for recs in replaced.values() for rec in recs}
    en_keyed = {key: (path, rec) for key, (path, rec) in keyed(masters).items()
                if id(rec) in replaced_ids}
    renamed = topic_map(registry) if registry is not None else {}
    refit = refit_keys(masters, corpus, registry, file_master)
    # Every live Spanish record of a key is compared with the English one.
    es_keyed = {key: live for key, recs
                in keyed_all(corpus, renamed, file_master, refit).items()
                if (live := [(path, rec) for path, rec in recs
                             if not cell_refs.deleted(rec)])}
    paired = sorted(set(en_keyed) & set(es_keyed))
    en_paired = {id(en_keyed[k][1]) for k in paired}
    es_paired = {id(rec) for k in paired for _path, rec in es_keyed[k]}
    replaced_loose = {path: [r for r in recs if id(r) not in en_paired]
                      for path, recs in replaced.items()}
    corpus_loose = {path: [r for r in recs if id(r) not in es_paired]
                    for path, recs in corpus.items()}

    wanted: dict[bool, dict[Cells, list[str]]] = {False: {}, True: {}}
    for value, where in sorted(values(effective, english=True).items()):
        for name in cover.lost(value):
            lines.append(f"cell-parity: {label(value)!r} covers {name!r}, which pairs with "
                         f"no Spanish cell: {unpaired[name]} (e.g. {where[0]})")
        want = cover.english(value)
        if want:
            wanted[value[0]].setdefault(want, []).append(value[1])

    def report(kind: str, value: Value, head: str, want: Cells, got: Cells,
               where: list[str]) -> None:
        key = kept.match((kind, label(value).lower()))
        if key is not None:
            used.add(key)
            return
        block = [f"cell-parity: {kind} {label(value)!r}: {head} "
                 f"({len(where)} records, e.g. {where[0]})"]
        block += [f"  LOST   {s}" for s in cover.shown(want - got)]
        block += [f"  GAINED {s}" for s in cover.shown(got - want)]
        lines.append("\n".join(block))

    for key, (es_path, es_rec) in ((k, x) for k in paired for x in es_keyed[k]):
        en_path, en_rec = en_keyed[key]
        rid = f"{es_rec.get('type')} {es_rec.get('id')}"
        # Keyed by role and cells: a Cell filter turned NotCell, or a
        # speaker_cell turned GetPCCell, covers the same cells to another end.
        want_all = [((rl, value[0], cover.english(value)), value[1])
                    for rl, value in record_values(en_path, en_rec, english=True)]
        got_all = [((rl, value[0], cover.runtime(value)), value[1])
                   for rl, value in record_values(es_path, es_rec, english=False)]
        want_l = [x for x in want_all if x[0][2]]
        got_l = [x for x in got_all if x[0][2]]
        # A script's GetPCCell and ShowMap calls are statements in line
        # order: where both sides hold as many (two or more) of a role, the
        # n-th Spanish call answers the n-th English one, so two swapped
        # calls are found; with different counts the role is compared as a
        # multiset. The calls are paired before a value that covers nothing
        # is dropped, so such a value cannot shift the calls after it onto
        # the wrong partner. A pair is skipped only when its English side
        # covers nothing (a call dead in English asks for nothing); an
        # English call that covers cells against a Spanish one that covers
        # none is a loss: cell_refs.py accepts a Spanish ShowMap naming only
        # an interior, which ShowMap cannot show.
        in_order: list[tuple[CellKey, str, CellKey, str]] = []
        for rl in ORDERED_ROLES:
            w = [x for x in want_all if x[0][0] == rl]
            g = [x for x in got_all if x[0][0] == rl]
            if len(w) != len(g) or len(w) < 2:   # one call each: the multiset says it
                continue
            in_order += [(a[0], a[1], b[0], b[1]) for a, b in zip(w, g)
                         if a[0][2] and a[0] != b[0]]
            want_l = [x for x in want_l if x[0][0] != rl]
            got_l = [x for x in got_l if x[0][0] != rl]
        want_c: Counter[CellKey] = Counter(k for k, _v in want_l)
        want_v: dict[CellKey, str] = {}
        for k, v in want_l:
            want_v.setdefault(k, v)
        got_c: Counter[CellKey] = Counter(k for k, _v in got_l)
        got_v: dict[CellKey, str] = {}
        for k, v in got_l:
            got_v.setdefault(k, v)
        lost, gained = want_c - got_c, got_c - want_c
        if not lost and not gained and not in_order:
            continue
        hit = kept.match(("record", rid.lower()))
        if hit is not None:
            used.add(hit)
            continue
        block = [f"cell-parity: record {rid!r}: covers other cells than its English record "
                 f"({es_path})"]
        for (rl, ismap, want), en_v, (_r, _m, got), es_v in in_order:
            block.append(f"  english {label((ismap, en_v))!r} is spanish "
                         f"{label((ismap, es_v))!r} (in line order)")
            block += [f"    LOST   {s}" for s in cover.shown(want - got)]
            block += [f"    GAINED {s}" for s in cover.shown(got - want)]
        spare = list(gained.elements())
        for lk in sorted(lost.elements(), key=lambda c: (c[1], c[0], sorted(c[2]))):
            rl, ismap, want = lk
            label_en = label((ismap, want_v[lk]))
            same = [c for c in spare if c[1] == ismap]
            near = max(same, key=lambda c: (c[0] == rl, jaccard(want, c[2]), -len(want ^ c[2])),
                       default=None)
            if near is None:
                block.append(f"  english {label_en!r} has no Spanish counterpart")
                block += [f"    LOST   {s}" for s in cover.shown(want)]
                continue
            spare.remove(near)
            roles = "" if near[0] == rl else f" (role {rl} -> {near[0]})"
            block.append(f"  english {label_en!r} is spanish {label((ismap, got_v[near]))!r}{roles}")
            block += [f"    LOST   {s}" for s in cover.shown(want - near[2])]
            block += [f"    GAINED {s}" for s in cover.shown(near[2] - want)]
        for gk in spare:
            block.append(f"  spanish {label((gk[1], got_v[gk]))!r} has no English counterpart")
            block += [f"    GAINED {s}" for s in cover.shown(gk[2])]
        lines.append("\n".join(block))

    spanish = values(corpus_loose)
    for value, where in sorted(spanish.items()):
        got = cover.runtime(value)
        if not got or got in wanted[value[0]]:
            continue
        near = nearest(got, wanted[value[0]])
        hint = f"; nearest {sorted(wanted[value[0]][near])[0]!r}" if near else ""
        report("spanish", value, f"covers what no English value covers{hint}", near, got, where)

    english_running = values(running, english=True)
    for value, where in sorted(english_running.items()):
        want, got = cover.english(value), cover.runtime(value)
        if want and got and want != got:
            report("running", value, "English record left running", want, got, where)

    reproduced: dict[bool, set[Cells]] = {False: set(), True: set()}
    for value in list(values(corpus)) + list(english_running):
        reproduced[value[0]].add(cover.runtime(value))
    for value, where in sorted(values(replaced_loose, english=True).items()):
        want = cover.english(value)
        if want and want not in reproduced[value[0]]:
            report("english", value, "no Spanish value covers what it covers",
                   want, nearest(want, reproduced[value[0]]), where)
    return lines


def mod_check(layer: str, kept: keeps.Keeps, used: set[keeps.Key]) -> list[str]:
    """A mod layer's record findings (plan D7): each record of its plugin
    against the pinned source record it maps from
    (tools/mods/generate.py#mapped_key), each role's values compared as a
    multiset of the cells they cover, with the parent's pairing and cover
    (tools/mods/renames.py#Maps.cover); a cell or path grid's exact cell
    names by `world_check`. Only the layer's records are read (plan I6)."""
    from tools.layout import tree
    from tools.mods import generate, source as mod_source
    from tools.mods.renames import Maps
    layout = tree()
    maps = Maps(layout, layer)
    src = mod_source.load(layout, layer)
    built = generate.read_built(layout, layer)
    partners = {key: rec
                for rec, dial in generate.emitted_source(layout, layer, src.records)
                for key in generate.mapped_keys(maps, rec, dial)}
    plugin = str(layout.layer(layer).mod)
    lines: list[str] = []
    for rec, dial in generate.with_dialogue(built):
        if rec.get("type") in ("Cell", "PathGrid"):
            partner = partners.get(generate.emitted_key(rec, dial))
            lines += world_check(maps, rec, partner, kept, used)
            continue
        if rec.get("type") not in ("DialogueInfo", "Script"):
            continue
        partner = partners.get(generate.emitted_key(rec, dial))
        ours = record_values(plugin, rec, english=False)
        theirs = record_values(src.pin.file, partner, english=True) if partner else []
        if not ours and not theirs:
            continue
        cover = maps.cover
        got = Counter((rl, value[0], cover.runtime(value)) for rl, value in ours)
        want = Counter((rl, value[0], cover.english(value)) for rl, value in theirs)
        if got == want:
            continue
        rid = f"{rec.get('type')} {rec.get('id')}"
        hit = kept.match(("record", rid.lower()))
        if hit is not None:
            used.add(hit)
            continue
        block = [f"cell-parity: record {rid!r}: covers other cells than its source record "
                 f"({plugin})"]
        for (rl, _m, cells), n in (want - got).items():
            block += [f"  LOST   {rl} {s}" for s in cover.shown(cells)] or [f"  LOST   {rl}"]
        for (rl, _m, cells), n in (got - want).items():
            block += [f"  GAINED {rl} {s}" for s in cover.shown(cells)] or [f"  GAINED {rl}"]
        lines.append("\n".join(block))
    return lines


def world_names(rec: Record) -> list[tuple[str, str]]:
    """(role, name) of each exact cell name a cell or path grid record
    holds: an interior's own name, each door's destination, an interior
    path grid's cell. An exterior's name is load-order's: it pairs by grid,
    not by name."""
    out: list[tuple[str, str]] = []
    if rec.get("type") == "PathGrid":
        grid = (rec.get("data") or {}).get("grid") or [0, 0]
        if not grid[0] and not grid[1]:
            out.append(("path grid", str(rec.get("cell") or "")))
        return out
    if cell_refs.interior(rec):
        out.append(("cell", str(rec.get("name") or "")))
    for ref in rec.get("references") or []:
        dest = ref.get("destination")
        if isinstance(dest, dict) and dest.get("cell") and not ref.get("deleted"):
            out.append(("door", str(dest["cell"])))
    return out


def world_check(maps: Maps, rec: Record, partner: Record | None, kept: keeps.Keeps,
                used: set[keeps.Key]) -> list[str]:
    """A mod layer's cell or path grid (plan G7): each exact cell name it
    holds is the Spanish cell the parent pairs with the name its source
    record holds in that role (tools/mods/renames.py#Maps.exact_cell)."""
    from tools.mods.renames import MapError
    got = Counter((role, name.lower()) for role, name in world_names(rec))
    want: Counter[tuple[str, str]] = Counter()
    for role, name in world_names(partner) if partner is not None else []:
        try:
            want[(role, maps.exact_cell(name).lower())] += 1
        except MapError:
            want[(role, f"<unpaired {name}>")] += 1
    if got == want:
        return []
    kind = str(rec.get("type"))
    rid = f"{kind} {rec.get('cell' if kind == 'PathGrid' else 'name') or ''}"
    hit = kept.match(("record", rid.lower()))
    if hit is not None:
        used.add(hit)
        return []
    block = [f"cell-parity: record {rid!r}: names other cells than its source record"]
    block += [f"  LOST   {role} {name}" for (role, name), _n in (want - got).items()]
    block += [f"  GAINED {role} {name}" for (role, name), _n in (got - want).items()]
    return ["\n".join(block)]


def load_json(path: str) -> list[Record]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def keep_notes(layout: Tree, layer: str, kept: keeps.Keeps) -> list[str]:
    """A problem per keep row whose note does not read `<DEV id>: <why>`
    with a live entry of the layer and a DEC or TOOL cite: a row sanctions a
    cell value that covers other cells than the English, a logic change."""
    if not kept.rows:
        return []
    from tools.checks import deviations  # noqa: E402
    live = deviations.live_ids(layout, layer)
    return [f"cell-parity: {row.where()} {problem}" for row in kept.rows.values()
            if (problem := deviations.note_problem(row.note, live, cite=True)) is not None]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--layer", help="the layer (default: the root layer)")
    ap.add_argument("--en", nargs="+",
                    help="English masters as tes3conv JSON, in load order "
                         "(default: the layer's masters)")
    ap.add_argument("--src", nargs="+",
                    help="Spanish plugin trees, in load order (default: the layer's "
                         "ancestry's plugin directories)")
    ap.add_argument("--keep")
    ap.add_argument("--registry", help="the topic registry that pairs renamed topics")
    args = ap.parse_args(argv[1:])
    from tools.layout import tree
    layout = tree()
    layer = layout.layer(args.layer).id
    if layout.layer(layer).mod is not None:
        kept = keeps.read(args.keep or str(layout.place(layer, "cell-parity-keep")),
                          KEEP_COLUMNS, choices={"kind": KINDS})
        used: set[keeps.Key] = set()
        lines = keep_notes(layout, layer, kept) + mod_check(layer, kept, used)
        for line in lines:
            print(line)
        stale = kept.stale(used)
        for row in stale:
            print(row.stale_line("cell-parity"))
        print(f"cell-parity: {len(lines)} problems, {keeps.summary(len(stale), len(kept))}")
        return 0 if not lines and not stale else 1
    en = args.en or [str(layout.english(m)) for m in layout.masters(layer)]
    src = args.src or [str(d) for item in layout.ancestry(layer)
                       for d in layout.plugin_dirs(item.id)]
    keep = args.keep or str(layout.path(layer, "cell-parity-keep"))
    registry = args.registry or str(layout.place(layer, "topics"))

    masters = {os.path.basename(p): data if isinstance(data := load_english(p), list) else []
               for p in en}
    # Every content file's master, as the layers declare it (I3).
    file_master: dict[str, str] = {os.path.basename(p): layout.english_master(p) for p in en}
    corpus: dict[str, list[Record]] = {}
    for directory in src:
        part = rename_cell.load_corpus([directory])
        corpus.update(part)
        file_master.update(dict.fromkeys(part, layout.plugin_master(directory)))
    kept = keeps.read(keep, KEEP_COLUMNS, choices={"kind": KINDS})
    used = set()
    lines = keep_notes(layout, layer, kept) + check(masters, corpus, kept, used,
                                                    topics.read_registry(registry), file_master)
    for line in lines:
        print(line)
    stale = kept.stale(used)
    for row in stale:
        print(row.stale_line("cell-parity"))
    print(f"cell-parity: {len(lines)} problems, {keeps.summary(len(stale), len(kept))}")
    return 0 if not lines and not stale else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
