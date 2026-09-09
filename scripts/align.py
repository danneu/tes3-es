#!/usr/bin/env python3
"""Build a table of English vs Spanish text, one row per translatable field.

Usage:
    align.py <out.tsv> --en <english.json>... --es <src_dir>...

<english.json> are tes3conv dumps of the Bethesda masters. <src_dir> are the
unpacked plugin directories under src/. Records are matched by type and id.

Output columns: type, id, field, en, es, match, topic, layer, scope,
en_sources, es_sources. Source columns are JSON path lists. Newlines and tabs inside
text are escaped as \\n, \\r, \\t so the file stays one row per field.

`match` says how the English was found: "id" when the two languages use the
same record id, "topic+filters" when it came from the DialogueInfo fallback
below. Readers that only want the text can ignore the column.

`topic` is the Dialogue topic a DialogueInfo lives under, empty for every
other type. A DialogueInfo id is unique only inside its topic: Bethesda
reused a few INFO ids in two topics, and tes3conv keys an INFO inside its
DIAL group, so (type, id) alone does not name one record. Such an id gets
one row per topic, and its English comes from the entry of the same id in
the English topic the pairing below matched the Spanish topic with.

Not covered, because ids differ between the languages: Cell names (the Spanish
plugins delete the English cell and add a renamed one) and Dialogue topics
(the topic name is the id).

The DialogueInfo fallback
-------------------------
The Spanish plugins regenerated the id of ~4000 dialogue entries, so matching
by id alone leaves them without English. Those entries still carry every field
the translator never touched -- speaker, race, class, faction, cell, the data
block and the whole filter list -- so a record has a structural signature that
survives translation. The fallback pairs topics first, then entries inside a
paired topic:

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
"""

from __future__ import annotations

import collections
import argparse
import hashlib
import json
import os
import sys
from typing import TYPE_CHECKING, TypedDict, Any

from aligned import AlignedRow
from atomic import atomic_text

if TYPE_CHECKING:
    from provenance import FieldView, RecordIdentity, SourceFile

Topic = tuple[str, str, list[tuple[str, str, str, str]]]
Spare = dict[str, list[tuple[str, str]]]


class CandidateRow(TypedDict):
    topic: str
    id: str
    speaker: str
    en: str
    layer: str
    en_sources: list[str]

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
    "Ini": ("id", ["text"]),  # ini/Morrowind.json, see scripts/ini_text.py
    "Ingredient": ("id", ["name"]),
    "Light": ("id", ["name"]),
    "Lockpick": ("id", ["name"]),
    "MagicEffect": ("effect_id", ["description"]),
    "MiscItem": ("id", ["name"]),
    "Npc": ("id", ["name"]),
    "Probe": ("id", ["name"]),
    "Race": ("id", ["name", "description"]),
    "Region": ("id", ["name"]),
    "RepairItem": ("id", ["name"]),
    "Skill": ("skill_id", ["description"]),
    "Spell": ("id", ["name"]),
    "Weapon": ("id", ["name"]),
}


def esc(s):
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")


def texts(rec):
    """Yield (field, text) for each translatable string in a record."""
    spec = FIELDS.get(rec.get("type"))
    if not spec:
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
    spec = FIELDS.get(rec.get("type"))
    if not spec:
        return None
    rid = rec.get(spec[0])
    if rid is None:
        return None
    return rec["type"], str(rid).lower()


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def json_files(paths):
    """One list of records per file."""
    for p in paths:
        yield read_json(p)


def src_files(dirs):
    """One list of records per file under the plugin directories."""
    for d in dirs:
        for entry in sorted(os.listdir(d)):
            p = os.path.join(d, entry)
            if os.path.isdir(p):
                for topic in sorted(os.listdir(p)):
                    if topic.endswith(".json"):
                        yield read_json(os.path.join(p, topic))
            elif entry.endswith(".json"):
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

# Fields a DialogueInfo carries that translation never touches. Together they
# say when the entry fires, which is what identifies it inside its topic.
SIG_FIELDS = ("speaker_id", "speaker_race", "speaker_class", "speaker_faction",
              "speaker_cell", "player_faction")
MIN_TOPIC_OVERLAP = 0.5  # share of signatures a fuzzy topic match must cover


def info_sig(rec):
    """The structural signature of a DialogueInfo, as a hashable string."""
    return json.dumps([str(rec.get(f) or "").lower() for f in SIG_FIELDS]
                      + [rec.get("data"), rec.get("filters")], sort_keys=True)


def scan(files):
    """One pass over `files`: the (type, id) index, the dialogue topics, and
    the per-topic DialogueInfo index.

    A topic is (topic id, dialogue_type, [(entry id, signature, speaker,
    result script), ...]) in
    record order, which is the order tes3conv lays dialogue out: a Dialogue
    record followed by the DialogueInfo entries that belong to it. Topics do
    not run across a file boundary, so `files` yields one list of records
    per file (src/ keeps one topic per file).

    The third value is {(topic index, entry id): {field: text}}, which is
    what addresses a DialogueInfo whose id is reused in another topic.
    """
    index, topics, in_topic = {}, [], {}
    for records in files:
        cur = None
        for rec in records:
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


def pair_topics(en_topics: list[Topic], es_topics: list[Topic],
                failures: list[dict[str, Any]] | None = None) -> list[tuple[int, int]]:
    """Pair topics; optionally append structural refusals without changing matches.

    Candidate indices address the supplied topic snapshots, including copies.
    The pre-structural candidate pool stays fixed throughout stage 3.
    """
    by_entry, by_name = {}, {}
    for i, (tid, dtype, infos) in enumerate(en_topics):
        by_name.setdefault((tid.lower(), dtype), []).append(i)
        for iid, _s, _sp, _st in infos:
            by_entry.setdefault(iid, []).append(i)

    # 1. shared entry ids, matched one-to-one: the best-scoring pair is
    # taken first, and neither of its two topics can be claimed again.
    pairs, rest = [], []
    cands, most_voted = [], {}
    for n, topic in enumerate(es_topics):
        votes = collections.Counter()
        for iid, _s, _sp, _st in topic[2]:
            for i in by_entry.get(iid, ()):
                votes[i] += 1
        if not votes:
            rest.append(n)
            continue
        most_voted[n] = votes.most_common(1)[0][0]
        for i, shared in votes.items():
            cands.append((topic_score(topic, en_topics[i], shared), n, i))
    cands.sort(key=lambda c: (c[0], -c[1], -c[2]), reverse=True)
    used_es, used_en = set(), set()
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
        cand = by_name.get((topic[0].lower(), topic[1]), [])
        if len(cand) == 1:
            pairs.append((n, cand[0]))
        else:
            rest2.append(n)

    taken = {i for _, i in pairs}
    by_sig = {}
    for i, (_, _, infos) in enumerate(en_topics):
        if i in taken:
            continue
        for s in {s for _i, s, _sp, _st in infos}:
            by_sig.setdefault(s, []).append(i)
    for n in rest2:  # 3. signature overlap, when it names one topic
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
        if reason:
            if failures is not None:
                failures.append(dict(topic_es=topic[0], spanish_topic_index=n,
                    reason=reason, signature_count=len(sigs), best_overlap=most,
                    minimum_overlap=MIN_TOPIC_OVERLAP * len(sigs),
                    candidates=[dict(topic_en=en_topics[i][0], english_topic_index=i,
                                     overlap=count, best=count == most)
                                for i, count in sorted(votes.items(),
                                    key=lambda item: (-item[1], en_topics[item[0]][0].lower(), item[0]))]))
            continue
        pairs.append((n, votes.most_common(1)[0][0]))
    return pairs


def dialogue_fallback(en_topics: list[Topic], es_topics: list[Topic],
                      scoped: bool = False) -> tuple[
                          dict[str | tuple[int, str], str], Spare, dict[int, int]]:
    """({Spanish entry id: English entry id}, {Spanish topic: [(id, speaker)]},
    {Spanish topic index: English topic index}).

    The second value holds the English entries of a paired topic that no
    Spanish entry claimed, so ctx.py can offer them as candidates where the
    pairing was not clean enough to commit to. The third is the topic
    pairing itself, which is what places a reused entry id (see
    `reused_ids`) on the right side of the table.
    """
    out: dict[str | tuple[int, str], str] = {}
    clash: set[str | tuple[int, str]] = set()
    spare: Spare = {}
    pairs = pair_topics(en_topics, es_topics)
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
        for s, ids in want.items():
            cand = free.get(s, [])
            if len(cand) != len(ids):
                continue  # not a clean one-to-one group: leave it unmatched
            taken.update(cand)
            for es_id, en_id in zip(ids, cand):
                key = (n, es_id) if scoped else es_id
                if out.setdefault(key, en_id) != en_id:
                    clash.add(key)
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


def align_layer(layer: str, en_files: list[SourceFile], es_files: list[SourceFile],
                parent_fields: FieldView) -> tuple[list[AlignedRow], FieldView, list[CandidateRow]]:
    """Align one content layer without collapsing Spanish plugin copies."""
    import provenance

    en, en_topics, en_in = scan(items for _, items in en_files)
    _es, es_topics, _es_in = scan(items for _, items in es_files)
    fallback, spare, paired = dialogue_fallback(en_topics, es_topics, scoped=True)
    copies = list(provenance.records(es_files))
    fields, effective = provenance.resolve_fields(copies, layer, parent_fields)

    # English masters have an explicit load order, as in the legacy scanner.
    # Keep the winning record's location and unpaired candidates for checks.
    en_sources: dict[tuple[str, str], str] = {}
    en_effective: dict[RecordIdentity, tuple[dict[str, str], str]] = {}
    en_copies: dict[tuple[str, str], list[tuple[dict[str, str], str]]] = collections.defaultdict(list)
    for identity, source, _ti, rec in provenance.records(en_files):
        values = dict(texts(rec))
        if not values:
            continue
        en_sources[identity[:2]] = source
        en_effective[identity] = (values, source)
        en_copies[identity[:2]].append((values, source))

    rows: dict[tuple[str, ...], AlignedRow] = {}
    for identity, source, ti, rec in copies:
        k = identity[:2]
        how = MATCH_ID
        en_fields: dict[str, str] | None = None
        sources: list[str] = []
        if k[0] == "DialogueInfo":
            j = paired.get(ti)
            en_fields = en_in.get((j, k[1]))
            en_id = k[1]
            if en_fields is None and (ti, k[1]) in fallback:
                en_id = fallback[(ti, k[1])]
                en_fields = en_in.get((j, en_id))
                how = MATCH_FALLBACK
            if en_fields is not None and j is not None:
                # Multiple masters may carry the same English topic. Use its
                # last declared copy, regardless of which copy paired first.
                en_fields, en_source = en_effective[(k[0], en_id, en_topics[j][0].lower())]
                sources = [en_source]
            elif k in en:
                # Without a topic pairing only a unique English value is safe.
                unpaired_copies = en_copies[k]
                if len({json.dumps(v, sort_keys=True) for v, _ in unpaired_copies}) == 1:
                    en_fields = unpaired_copies[0][0]
                    sources = sorted({s for _, s in unpaired_copies})
        else:
            en_fields = en.get(k)
            if en_fields is not None:
                sources = [en_sources[k]]
        if en_fields is None:
            continue
        topic = es_topics[ti][0] if k[0] == "DialogueInfo" else ""
        for field, es_text in texts(rec):
            if field not in en_fields:
                continue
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
    return [rows[k] for k in sorted(rows)], effective, candidates


def main(argv: list[str]) -> None:
    import provenance

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out")
    parser.add_argument("--en", nargs="+")
    parser.add_argument("--es", nargs="+")
    parser.add_argument("--layers", help="version 1 source-layer manifest")
    parser.add_argument("--terms", help="term-store directory with source-layer declarations")
    args = parser.parse_args(argv[1:])
    if args.layers and args.terms:
        parser.error("choose --layers or --terms")
    if (args.layers or args.terms) and (args.en or args.es):
        parser.error("--layers/--terms cannot be combined with --en or --es")
    if not (args.layers or args.terms) and not (args.en and args.es):
        parser.error("provide --terms, --layers or both --en and --es (core inputs)")
    try:
        if args.terms:
            from term_store import Store
            layers = provenance.ordered_layers(list(Store.load(args.terms).layers.values()))
        else:
            layers = (provenance.layers_from_manifest(args.layers) if args.layers else
                      provenance.ordered_layers([dict(id="core", parent=None,
                                                      en=args.en, es=args.es)]))
        views: dict[str, FieldView] = {}
        english_files: dict[str, list[SourceFile]] = {}
        rows: list[AlignedRow] = []
        candidates: list[CandidateRow] = []
        owned_sources: dict[str, str] = {}
        for layer in layers:
            name, parent = layer["id"], layer["parent"]
            en_files = list(english_files[parent] if parent else []) + [
                (os.path.realpath(p), read_json(p)) for p in layer["en"]]
            es_files = list(provenance.source_files(layer["es"]))
            for path, _ in es_files:
                if path in owned_sources:
                    raise ValueError(f"ambiguous source {path}: {owned_sources[path]} and {name}")
                owned_sources[path] = name
            aligned, effective, spare = align_layer(
                name, en_files, es_files, views[parent] if parent else {})
            views[name], english_files[name] = effective, en_files
            rows.extend(aligned)
            candidates.extend(spare)
    except (ValueError, OSError, KeyError) as exc:
        parser.error(str(exc))

    # Stage both files before publishing either. The main table commits last;
    # its hash lets readers reject a sidecar from an interrupted publication.
    columns = ["type", "id", "field", "en", "es", "match", "topic",
               "layer", "scope", "en_sources", "es_sources"]
    table_hash = hashlib.sha256()
    with atomic_text(args.out) as f, atomic_text(candidates_path(args.out)) as sidecar:
        header = "\t".join(columns) + "\n"
        f.write(header)
        table_hash.update(header.encode('utf-8'))
        for row in rows:
            values = [row["type"], row["id"], row["field"], row["en"], row["es"],
                      row["match"], row["topic"], row["layer"], row["scope"]]
            line = "\t".join([esc(v) for v in values] + [
                json.dumps(sorted(row["en_sources"]), ensure_ascii=False),
                json.dumps(sorted(row["es_sources"]), ensure_ascii=False)]) + "\n"
            f.write(line)
            table_hash.update(line.encode('utf-8'))
        # Flush both staged files before either context manager replaces a path.
        f.flush()
        os.fsync(f.fileno())
        sidecar.write("topic\tid\tspeaker\ten\tlayer\ten_sources\taligned_sha256\n")
        for candidate in candidates:
            values = [candidate["topic"], candidate["id"], candidate["speaker"],
                      candidate["en"], candidate["layer"]]
            sidecar.write("\t".join([esc(v) for v in values] + [
                json.dumps(candidate["en_sources"], ensure_ascii=False),
                table_hash.hexdigest()]) + "\n")
    fell = sum(r["match"] == MATCH_FALLBACK for r in rows)
    print(f"align: {len(rows)} fields written to {args.out} "
          f"({fell} matched by {MATCH_FALLBACK}, "
          f"{len(candidates)} unclaimed English lines listed for review)", file=sys.stderr)


def candidates_path(out_path: str) -> str:
    """The sidecar next to <out.tsv> holding the unclaimed English lines."""
    stem = out_path[:-4] if out_path.endswith(".tsv") else out_path
    return stem + ".candidates.tsv"



if __name__ == "__main__":
    main(sys.argv)
