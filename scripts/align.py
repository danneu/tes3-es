#!/usr/bin/env python3
"""Build a table of English vs Spanish text, one row per translatable field.

Usage:
    align.py <out.tsv> --en <english.json>... --es <src_dir>...

<english.json> are tes3conv dumps of the Bethesda masters. <src_dir> are the
unpacked plugin directories under src/. Records are matched by type and id.

Output columns: type, id, field, en, es, match, topic. Newlines and tabs inside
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

import collections
import json
import os
import sys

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


def pair_topics(en_topics, es_topics):
    """[(Spanish topic index, English topic index)] for the topics that pair."""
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
        if not votes:
            continue
        best, most = votes.most_common(1)[0]
        if sum(1 for v in votes.values() if v == most) > 1:
            continue  # ambiguous
        if most < MIN_TOPIC_OVERLAP * len(sigs):
            continue
        pairs.append((n, best))
    return pairs


def dialogue_fallback(en_topics, es_topics):
    """({Spanish entry id: English entry id}, {Spanish topic: [(id, speaker)]},
    {Spanish topic index: English topic index}).

    The second value holds the English entries of a paired topic that no
    Spanish entry claimed, so ctx.py can offer them as candidates where the
    pairing was not clean enough to commit to. The third is the topic
    pairing itself, which is what places a reused entry id (see
    `reused_ids`) on the right side of the table.
    """
    out, clash, spare = {}, set(), {}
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
                if out.setdefault(es_id, en_id) != en_id:
                    clash.add(es_id)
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


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    out_path = argv[1]
    en_paths, es_dirs, cur = [], [], None
    for a in argv[2:]:
        if a == "--en":
            cur = en_paths
        elif a == "--es":
            cur = es_dirs
        elif cur is None:
            sys.exit(__doc__)
        else:
            cur.append(a)

    en, en_topics, en_in = scan(json_files(en_paths))
    es, es_topics, es_in = scan(src_files(es_dirs))
    fallback, spare, paired = dialogue_fallback(en_topics, es_topics)
    reused = reused_rows(en, en_in, es_in, es_topics, paired, fallback)
    topic_of = topic_names(es_topics)

    n = fell = 0
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("type\tid\tfield\ten\tes\tmatch\ttopic\n")
        for k in sorted(es):
            copies = reused.get(k)
            if copies is None:
                how, src = MATCH_ID, k
                if k not in en:
                    if k[0] != "DialogueInfo" or k[1] not in fallback:
                        continue
                    how, src = MATCH_FALLBACK, (k[0], fallback[k[1]])
                    if src not in en:
                        continue
                topic = topic_of.get(k[1], "") if k[0] == "DialogueInfo" else ""
                copies = [(topic, es[k], en[src], how)]
            for topic, es_fields, en_fields, how in copies:
                for field, es_text in es_fields.items():
                    en_text = en_fields.get(field)
                    if en_text is None:
                        continue
                    f.write("\t".join([k[0], k[1], field, esc(en_text),
                                       esc(es_text), how, topic]) + "\n")
                    n += 1
                    fell += how == MATCH_FALLBACK
    left = write_candidates(candidates_path(out_path), spare, en)
    print(f"align: {n} fields written to {out_path} "
          f"({fell} matched by {MATCH_FALLBACK}, "
          f"{left} unclaimed English lines listed for review)", file=sys.stderr)


def candidates_path(out_path):
    """The sidecar next to <out.tsv> holding the unclaimed English lines."""
    stem = out_path[:-4] if out_path.endswith(".tsv") else out_path
    return stem + ".candidates.tsv"


def write_candidates(path, spare, en):
    """The English of a paired topic that no Spanish entry claimed.

    Columns: topic (the Spanish topic id), id, speaker, en. ctx.py reads it
    to offer a reviewer something to pick from when an entry got no English.
    """
    n = 0
    with open(path, "w", encoding="utf-8") as f:
        f.write("topic\tid\tspeaker\ten\n")
        for topic in sorted(spare):
            for en_id, speaker in spare[topic]:
                text = (en.get(("DialogueInfo", en_id)) or {}).get("text")
                if not text:
                    continue
                f.write("\t".join([topic, en_id, speaker, esc(text)]) + "\n")
                n += 1
    return n


if __name__ == "__main__":
    main(sys.argv)
