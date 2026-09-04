#!/usr/bin/env python3
"""Round-trip batches of Spanish text out of src/ and back, for the variety pass.

Usage:
    batch.py extract <report.tsv> <out.json> <src_dir>...
             [--types Type,Type] [--limit N] [--chunk N] [--ids ids.txt]
             [--aligned tmp/aligned.tsv] [--lexicon <tsv>] [--skip <ids.txt>]

        <report.tsv> is what `just variety` writes (type, id, field, category,
        match, snippet). Hits are grouped by (type, id, field) and written as
        a JSON list, one object per group:

            {"type", "id", "field", "en", "es", "flags": ["category:match"],
             "protect": [...], "twins": [{"id", "es"}], "meta": {...}}

        "es" is the field's current Spanish text in src/. `meta.copies` says
        how many plugin files hold the id when more than one does, and
        `meta.copies_disagree` that their text differs -- the copy carrying
        the reported hits is the one shown, and `apply` overwrites them all
        (DECISIONS 11). "en" is the English of the same field from
        tmp/aligned.tsv (`just align` writes it), empty when the aligner
        does not cover the field, which it does not for a record whose id
        differs between the English and Spanish plugins. "flags"
        lists the distinct "category:match" pairs the report holds for the
        group, in the order they occur in the text.

        "protect" lists the Dialogue topic ids and Cell names that occur in
        "es" whole-word: engine identifiers the rewrite has to keep verbatim
        or the hyperlink and the map break (see protect.py). "twins" lists
        the other DialogueInfo entries whose English is the very same, with
        their current Spanish, so the same line does not drift apart in two
        places; both are empty lists when there is nothing to say.

        "meta" carries what a
        translator needs to judge register: for DialogueInfo the speaker,
        race, class, faction and cell, the Dialogue topic the entry lives
        under and its dialogue_type; for Book the item name. "meta.topic"
        is also part of the record's identity -- see `apply` -- so an item
        keeps it.

        Script literals are reported by variety.py as "<field>:script"
        (DialogueInfo result scripts as "script_text:script", Script records
        as "text:script"). They are grouped under the bare field name and
        carry the whole script as "es", because a MessageBox literal cannot
        be edited out of its script; only the literals are rescanned.

        Records listed in spell-nofix.txt and variety-keep.txt are skipped.
        --types keeps only those record types, --ids only the "Type:id" lines
        of a file, --limit caps the number of groups, and --chunk N also
        writes out.000.json, out.001.json ... of N groups each.

    batch.py apply <batch.json> <src_dir>... [--dry-run] [--force]

        <batch.json> is a list of {"type", "id", "field", "es_new", "note"?}.
        Every plugin copy of the record has the field set to "es_new", so the
        copies keep agreeing (DECISIONS 11).

        A DialogueInfo is addressed by its topic as well as its id, taken
        from the item's "meta.topic" (which `extract` writes): Bethesda
        reused a handful of vanilla INFO ids in two topics, and tes3conv
        keys an INFO inside its DIAL group, so the id alone names two
        different records. Without a meta.topic the id is looked up on its
        own, which is refused when it is one of the reused ones.

        The whole batch is checked before anything is written, and refused
        (exit 1) if any item fails, unless --force:

          * es_new is a non-empty string (an item equal to the current text
            is reported as a no-op, not a failure);
          * the %Placeholders in es_new are the same multiset as in es;
          * the <BR>, <DIV>, <FONT>, </FONT> and <IMG> tags and the \\r\\n
            breaks are as many as in es (a difference of one or two is a
            warning, more is a failure);
          * every Dialogue topic id that occurs in es whole-word still
            occurs in es_new, so hyperlinks keep resolving;
          * scripts/variety.py finds no hit left in es_new, unless the
            item's "note" says the text "keeps" something.

        Unbalanced ¿? or ¡! in es_new that were balanced in es are a warning.

        --dry-run runs the checks and prints a unified diff per item without
        writing. Files are rewritten in split.py's format, so an untouched
        record produces no diff.
"""

import argparse
import collections
import difflib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import protect  # noqa: E402
import spell  # noqa: E402
import variety  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_ALIGNED = os.path.join(HERE, "tmp", "aligned.tsv")

PLACEHOLDER_RE = re.compile(r"%[A-Za-z]+")
MARKUP = {
    "<BR>": re.compile(r"<BR\s*/?>", re.I),
    "<DIV>": re.compile(r"<DIV\b[^>]*>", re.I),
    "<FONT>": re.compile(r"<FONT\b[^>]*>", re.I),
    "</FONT>": re.compile(r"</FONT\s*>", re.I),
    "<IMG>": re.compile(r"<IMG\b[^>]*>", re.I),
    "\\r\\n": re.compile(r"\r\n|\\r\\n"),
}
MARKUP_SLACK = 2  # tag-count difference still reported as a warning

FIELD_RE = re.compile(r"^([A-Za-z_]+)(?:\[(\d+)\])?$")

# Fields whose value is an identifier the engine matches on: a rename has to
# go through rename_topic.py / rename_cell.py, never through a batch.
ID_FIELDS = {"id"}


# --- src ------------------------------------------------------------------

def load_src(dirs):
    """Yield (path, topic, record) over src/, in align.py's reading order.

    `topic` is the id of the Dialogue record the file opened with, so a
    DialogueInfo can be addressed by (type, id, topic). Its id alone does
    not name one record: Bethesda reused a few vanilla INFO ids in two
    topics, and tes3conv keys an INFO inside its DIAL group.
    """
    for d in dirs:
        for entry in sorted(os.listdir(d)):
            p = os.path.join(d, entry)
            if os.path.isdir(p):
                for name in sorted(os.listdir(p)):
                    if name.endswith(".json"):
                        yield from read_records(os.path.join(p, name))
            elif entry.endswith(".json"):
                yield from read_records(p)


def read_records(path):
    """(path, topic, record) for one file, tracking the Dialogue it opens."""
    topic = None
    with open(path, encoding="utf-8") as f:
        for rec in json.load(f):
            if rec.get("type") == "Dialogue":
                topic = rec.get("id")
            yield path, topic, rec


def rec_key(rec):
    """(type, lowercased id) the way spell.location names a record."""
    loc = spell.location(rec)
    rtype, _, rid = loc.partition(":")
    return rtype, rid.lower()


def full_key(rec, topic):
    """(type, lowercased id, lowercased topic) -- the record's identity.

    The topic is empty for everything but a DialogueInfo, whose id is only
    unique inside its topic (see `load_src`).
    """
    rtype, rid = rec_key(rec)
    return rtype, rid, str(topic or "").lower() if rtype == "DialogueInfo" else ""


def base_field(field):
    """The record field a report row names ("script_text:script" -> ...)."""
    return field.split(":", 1)[0]


def get_field(rec, field):
    m = FIELD_RE.match(field)
    if not m:
        return None
    name, idx = m.group(1), m.group(2)
    v = rec.get(name)
    if idx is not None:
        i = int(idx)
        if isinstance(v, list) and i < len(v) and isinstance(v[i], str):
            return v[i]
        return None
    if name == "value":  # GameSetting
        if isinstance(v, dict) and v.get("type") == "String":
            return v["data"]
        return None
    return v if isinstance(v, str) else None


def set_field(rec, field, text):
    """Write `text` into the field; True when the record actually had it."""
    m = FIELD_RE.match(field)
    if not m:
        return False
    name, idx = m.group(1), m.group(2)
    v = rec.get(name)
    if idx is not None:
        i = int(idx)
        if isinstance(v, list) and i < len(v) and isinstance(v[i], str):
            v[i] = text
            return True
        return False
    if name == "value":
        if isinstance(v, dict) and v.get("type") == "String":
            v["data"] = text
            return True
        return False
    if isinstance(v, str):
        rec[name] = text
        return True
    return False


def is_script(rtype, field):
    """True for a field holding a script (Script.text, *.script_text)."""
    return base_field(field) == "script_text" or (
        rtype == "Script" and base_field(field) == "text")


def scan_texts(rtype, field, text):
    """The pieces of a field that variety.py actually scans.

    A script field is only scanned inside its MessageBox/Choice literals,
    so a batch is not failed by a variable name that looks peninsular.
    """
    if is_script(rtype, field):
        out = []
        for line in spell.SCRIPT_LINE_RE.findall(text):
            out.extend(spell.STRING_RE.findall(line))
        return out
    return [text]


# --- aligned.tsv ----------------------------------------------------------

def unesc(s):
    """Undo align.esc: \\n, \\r, \\t and \\\\ back to their characters."""
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            out.append({"n": "\n", "r": "\r", "t": "\t",
                        "\\": "\\"}.get(s[i + 1], "\\" + s[i + 1]))
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def read_aligned(path):
    """(type, id, field, topic) -> English text.

    align.py gives a DialogueInfo id that occurs under two topics one row
    per topic, so the topic is part of the key; the entry under topic ""
    is the id-only fallback, for a caller that does not know the topic.
    """
    if not os.path.exists(path):
        sys.exit(f"batch: {path} is missing; run `just align` first")
    out = {}
    with open(path, encoding="utf-8") as f:
        next(f, None)
        for line in f:
            row = line.rstrip("\n").split("\t")
            if len(row) < 5:
                continue
            en = unesc(row[3])
            topic = row[6] if len(row) > 6 else ""
            out[(row[0], row[1].lower(), row[2], topic)] = en
            out.setdefault((row[0], row[1].lower(), row[2], ""), en)
    return out


def english(aligned, rtype, rid, field, topic):
    """The English of one field, by topic where the table knows it."""
    return (aligned.get((rtype, rid, field, topic or ""))
            or aligned.get((rtype, rid, field, ""), ""))


def english_twins(aligned):
    """English dialogue line -> the entry ids that share it (two or more)."""
    groups = {}
    for (rtype, rid, field, topic), en in aligned.items():
        if rtype == "DialogueInfo" and field == "text" and topic and en.strip():
            groups.setdefault(en, []).append(rid)
    return {k: v for k, v in groups.items() if len(v) > 1}


def twins_of(rtype, rid, en, groups, said):
    """[{"id", "es"}] for the other entries that say the same in English."""
    if rtype != "DialogueInfo" or not en.strip():
        return []
    return [{"id": other, "es": said.get(other, "")}
            for other in groups.get(en, ()) if other != rid]


def read_ids(path):
    ids = set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if line:
                ids.add(line.lower())
    return ids


# --- extract --------------------------------------------------------------

def read_report(path):
    """(type, id, field) -> [(category, match)] in report order."""
    groups = collections.OrderedDict()
    with open(path, encoding="utf-8") as f:
        header = next(f, "").rstrip("\n").split("\t")
        if header[:3] != ["type", "id", "field"]:
            sys.exit(f"batch: {path} is not a variety.py report")
        for line in f:
            row = line.rstrip("\n").split("\t")
            if len(row) < 5:
                continue
            key = (row[0], row[1].lower(), base_field(row[2]))
            groups.setdefault(key, []).append((row[3], row[4]))
    return groups


def order_flags(pairs, es, rtype, field, lexicon):
    """"category:match" strings, deduped, in the order they occur in `es`."""
    pos = {}
    off = 0
    for piece in scan_texts(rtype, field, es):
        for a, _, word, cat in variety.hits(piece, lexicon):
            pos.setdefault((cat, word), off + a)
        off += len(piece)
    seen, ordered = set(), []
    for i, pair in enumerate(pairs):
        if pair in seen:
            continue
        seen.add(pair)
        # Pairs the rescan does not place keep their report order, after
        # everything it did place.
        ordered.append((pos.get(pair, len(es) + i), pair))
    ordered.sort(key=lambda x: x[0])
    return [f"{cat}:{match}" for _, (cat, match) in ordered]


def meta_for(rec, topic, topic_type, copies):
    meta = {}
    if rec.get("type") == "DialogueInfo":
        for key, src in (("speaker", "speaker_id"), ("race", "speaker_race"),
                         ("class", "speaker_class"),
                         ("faction", "speaker_faction"),
                         ("cell", "speaker_cell")):
            if rec.get(src):
                meta[key] = rec[src]
        if topic:
            meta["topic"] = topic
        dtype = topic_type or (rec.get("data") or {}).get("dialogue_type")
        if dtype:
            meta["dialogue_type"] = dtype
    elif rec.get("type") == "Book":
        if rec.get("name"):
            meta["name"] = rec["name"]
    if copies > 1:
        meta["copies"] = copies
    return meta


def extract(args):
    groups = read_report(args.report)
    skip = variety.read_skip(args.skip if args.skip else variety.DEF_SKIP)
    lexicon = variety.read_lexicon(args.lexicon)
    aligned = read_aligned(args.aligned)
    same_en = english_twins(aligned)
    types = set(args.types.split(",")) if args.types else None
    only = read_ids(args.ids) if args.ids else None

    by_record = collections.OrderedDict()
    for (t, i, field), pairs in groups.items():
        by_record.setdefault((t, i), []).append((field, pairs))

    # Keyed by (type, id, topic): a reused DialogueInfo id names one record
    # per topic, and each gets its own group.
    found = collections.OrderedDict()  # full key -> [record, ...]
    topics = {}                        # full key -> (topic id, topic type)
    vocab = protect.Vocabulary()       # what a rewrite must keep verbatim
    said = {}                          # DialogueInfo id -> current Spanish
    topic_type = None
    for path, topic_id, rec in load_src(args.src_dirs):
        vocab.add(rec)
        if rec.get("type") == "Dialogue":
            topic_type = rec.get("dialogue_type")
        elif rec.get("type") == "DialogueInfo":
            said.setdefault(str(rec.get("id") or "").lower(),
                            rec.get("text") or "")
        key = full_key(rec, topic_id)
        if key[:2] not in by_record or "DELETED" in str(rec.get("flags", "")):
            continue
        if key not in found:
            found[key] = []
            topics[key] = (topic_id, topic_type)
        found[key].append(rec)

    out, missing = [], []
    for key, recs in found.items():
        rtype, rid, _topic = key
        loc = f"{rtype}:{rid}".lower()
        if loc in skip:
            continue
        if types and rtype not in types:
            continue
        if only is not None and loc not in only:
            continue
        for field, pairs in by_record[key[:2]]:
            texts = [get_field(rec, field) for rec in recs]
            if all(t is None for t in texts):
                missing.append(f"{rtype}:{rid} {field}")
                continue
            # The report scans every copy, so when the copies disagree the
            # hits may sit in one of the others: take the copy that has them.
            es = next((t for t in texts
                       if t is not None
                       and all(m in t for _, m in pairs)),
                      next(t for t in texts if t is not None))
            rec = recs[texts.index(es)]
            meta = meta_for(rec, *topics[key], len(recs))
            if len({t for t in texts if t is not None}) > 1:
                meta["copies_disagree"] = True
            en = english(aligned, rtype, rid, field, topics[key][0])
            out.append({
                "type": rtype,
                "id": rec.get("id", rid),
                "field": field,
                "en": en,
                "es": es,
                "flags": order_flags(pairs, es, rtype, field, lexicon),
                "protect": [] if rtype == "Book" else [name for name, _kind in vocab.found(es)],
                "twins": twins_of(rtype, rid, en, same_en, said),
                "meta": meta,
            })

    for key in set(by_record) - {k[:2] for k in found}:
        missing.append(f"{key[0]}:{key[1]} (no record in src)")

    if args.limit is not None:
        out = out[:args.limit]
    write_json(args.out, out)

    chunks = 0
    if args.chunk:
        stem = args.out[:-5] if args.out.endswith(".json") else args.out
        for i in range(0, len(out), args.chunk):
            write_json(f"{stem}.{chunks:03d}.json", out[i:i + args.chunk])
            chunks += 1

    by_type = collections.Counter(g["type"] for g in out)
    with_en = sum(1 for g in out if g["en"])
    print(f"batch extract: {len(out)} groups, "
          f"{len({(g['type'], g['id']) for g in out})} records, "
          f"{sum(len(g['flags']) for g in out)} flags -> {args.out}")
    for t, n in by_type.most_common():
        print(f"    {n:6d}  {t}")
    print(f"  {with_en} groups with English text, "
          f"{sum(1 for g in out if g['meta'])} with meta"
          + (f", {chunks} chunks of {args.chunk}" if chunks else ""))
    if missing:
        print(f"  {len(missing)} report rows with no field in src:",
              file=sys.stderr)
        for m in missing[:10]:
            print(f"    {m}", file=sys.stderr)
    return 0


def write_json(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


# --- apply ----------------------------------------------------------------

def has_hits(rtype, field, text, lexicon):
    """True when variety.py finds anything in this field's text."""
    return any(True
               for piece in scan_texts(rtype, field, text)
               for _ in variety.hits(piece, lexicon))


def counts(text, patterns):
    return {k: len(rx.findall(text)) for k, rx in patterns.items()}


def check_item(item, es, vocab, lexicon):
    """-> (failures, warnings, noop) for one batch item."""
    fails, warns = [], []
    es_new = item.get("es_new")
    if not isinstance(es_new, str) or not es_new.strip():
        return ["es_new is missing or empty"], [], False
    if es_new == es:
        return [], [], True

    field = item.get("field", "")
    if base_field(field) in ID_FIELDS:
        fails.append("field 'id' is an engine identifier: use rename_topic.py")

    old = collections.Counter(PLACEHOLDER_RE.findall(es))
    new = collections.Counter(PLACEHOLDER_RE.findall(es_new))
    if old != new:
        lost = sorted((old - new).elements())
        gained = sorted((new - old).elements())
        fails.append("placeholders changed"
                     + (f", lost {' '.join(lost)}" if lost else "")
                     + (f", added {' '.join(gained)}" if gained else ""))

    a, b = counts(es, MARKUP), counts(es_new, MARKUP)
    diffs = [f"{k} {a[k]}->{b[k]}" for k in MARKUP if a[k] != b[k]]
    if diffs:
        msg = "markup changed: " + ", ".join(diffs)
        if any(abs(a[k] - b[k]) > MARKUP_SLACK for k in MARKUP):
            fails.append(msg)
        else:
            warns.append(msg)

    # Books are never hyperlinked, and the pronoun "vos" matches the town
    # Vos: the topic-link check applies to dialogue and scripts only.
    lost_topics = set()
    if item.get("type") != "Book":
        lost_topics = vocab.topics_in(es) - vocab.topics_in(es_new)
    if lost_topics:
        fails.append("topic links dropped: " + ", ".join(sorted(lost_topics)))

    if "keeps" not in (item.get("note") or "").lower():
        left = []
        for piece in scan_texts(str(item.get("type", "")), field, es_new):
            for _, _, word, cat in variety.hits(piece, lexicon):
                left.append(f"{cat}:{word}")
        if left:
            fails.append("variety hits remain: " + ", ".join(sorted(set(left))))

    for open_c, close_c in (("\u00bf", "?"), ("\u00a1", "!")):  # inverted ? !
        if es.count(open_c) == es.count(close_c) \
                and es_new.count(open_c) != es_new.count(close_c):
            warns.append(f"unbalanced {open_c}{close_c}: "
                         f"{es_new.count(open_c)} vs {es_new.count(close_c)}")
    return fails, warns, False


def copies_of(index, rtype, rid, topic):
    """([(path, record)], failure) for the record an item names.

    With a topic the lookup is exact. Without one it falls back to the id,
    which names a record only while the id sits in a single topic: a
    DialogueInfo id Bethesda reused is ambiguous, and the item has to say
    which topic it means (batch extract writes it as meta.topic).
    """
    if topic:
        copies = index.get((rtype, rid.lower(), topic.lower()), [])
        return copies, "" if copies else \
            f"no {rtype} {rid} under the topic {topic!r} in src"
    keys = [k for k in index if k[:2] == (rtype, rid.lower())]
    if not keys:
        return [], "no record with that type and id in src"
    if len(keys) > 1:
        return [], ("the id is in " + str(len(keys)) + " topics ("
                    + ", ".join(sorted(k[2] for k in keys))
                    + "); the item needs meta.topic to say which")
    return index[keys[0]], ""


def apply(args):
    with open(args.batch, encoding="utf-8") as f:
        items = json.load(f)
    if not isinstance(items, list):
        sys.exit("batch: apply expects a JSON list of items")
    lexicon = variety.read_lexicon(args.lexicon)

    # One pass over src/: the topic ids for the link check, and the records
    # the batch names (keeping every plugin copy of each). Records are
    # indexed by (type, id, topic), because a DialogueInfo id is unique only
    # inside its topic; `copies_of` falls back to the id when it is.
    wanted = {(str(i.get("type", "")), str(i.get("id", "")).lower())
              for i in items}
    vocab, index = protect.Vocabulary(), collections.defaultdict(list)
    for path, topic, rec in load_src(args.src_dirs):
        vocab.add(rec)
        if rec_key(rec) in wanted:
            index[full_key(rec, topic)].append((path, rec))

    fails, warns, noops, plan = [], [], [], []
    for item in items:
        rtype = str(item.get("type", ""))
        rid = str(item.get("id", ""))
        field = str(item.get("field", ""))
        topic = str((item.get("meta") or {}).get("topic") or "")
        where = f"{rtype}:{rid} {field}" + (f" [{topic}]" if topic else "")
        copies, why = copies_of(index, rtype, rid, topic)
        if why:
            fails.append((where, why))
            continue
        texts = [t for t in (get_field(rec, field) for _, rec in copies)
                 if t is not None]
        if not texts:
            fails.append((where, f"no field {field!r} on the record"))
            continue
        # When the copies disagree, check against the one that still reads
        # peninsular -- the copy `extract` showed the translator.
        es = next((t for t in texts if has_hits(rtype, field, t, lexicon)),
                  texts[0])
        if len(set(texts)) > 1:
            warns.append((where, f"the {len(copies)} plugin copies disagree; "
                                 "all are overwritten"))
        item_fails, item_warns, noop = check_item(item, es, vocab, lexicon)
        fails.extend((where, m) for m in item_fails)
        warns.extend((where, m) for m in item_warns)
        if noop:
            noops.append(where)
        elif not item_fails or args.force:
            plan.append((item, es, copies))

    for where, msg in warns:
        print(f"warning: {where}: {msg}", file=sys.stderr)
    for where in noops:
        print(f"no-op: {where}: es_new equals the current text", file=sys.stderr)
    if fails:
        for where, msg in fails:
            print(f"FAIL: {where}: {msg}", file=sys.stderr)
        print(f"batch apply: {len(fails)} checks failed on "
              f"{len({w for w, _ in fails})} items"
              + ("" if args.force else "; nothing written (--force overrides)"),
              file=sys.stderr)
        if not args.force:
            return 1

    if args.dry_run:
        for item, es, _ in plan:
            where = f"{item.get('type')}:{item.get('id')} {item.get('field')}"
            print(f"--- {where} (current)")
            print(f"+++ {where} (es_new)")
            for line in difflib.unified_diff(es.splitlines(),
                                             item["es_new"].splitlines(),
                                             lineterm="", n=1):
                if not line.startswith(("---", "+++")):
                    print(line)
        print(f"batch apply: {len(plan)} items would change, "
              f"{len(noops)} no-ops, {len(warns)} warnings (dry run)")
        return 0

    by_path = collections.defaultdict(list)  # path -> [item]
    for item, _, copies in plan:
        for path, _rec in copies:
            by_path[path].append(item)
    index = None  # the records loaded above go stale as the files are rewritten
    changed_records = changed_files = 0
    for path in sorted(by_path):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        dirty = False
        for item in by_path[path]:
            key = (str(item.get("type", "")), str(item.get("id", "")).lower())
            for rec in data:
                if rec_key(rec) != key:
                    continue
                if get_field(rec, item["field"]) == item["es_new"]:
                    continue
                if set_field(rec, item["field"], item["es_new"]):
                    dirty = True
                    changed_records += 1
        if dirty:
            changed_files += 1
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")
    print(f"batch apply: {changed_records} records in {changed_files} files"
          f", {len(noops)} no-ops, {len(warns)} warnings")
    return 0


# --- cli ------------------------------------------------------------------

def main(argv=None):
    p = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(__doc__.split("\n")[3:]))
    sub = p.add_subparsers(dest="mode", required=True)

    e = sub.add_parser("extract", help="variety report -> batch JSON")
    e.add_argument("report")
    e.add_argument("out")
    e.add_argument("src_dirs", nargs="+")
    e.add_argument("--types", help="comma separated record types to keep")
    e.add_argument("--limit", type=int, help="cap the number of groups")
    e.add_argument("--chunk", type=int, help="also write chunks of N groups")
    e.add_argument("--ids", help="file of Type:id lines to keep")
    e.add_argument("--aligned", default=DEF_ALIGNED,
                   help=f"English/Spanish table (default {DEF_ALIGNED})")
    e.add_argument("--lexicon", default=variety.DEF_LEXICON)
    e.add_argument("--skip", action="append", metavar="FILE",
                   help="records to leave out; repeatable "
                        "(default spell-nofix.txt and variety-keep.txt)")

    a = sub.add_parser("apply", help="batch JSON -> src/")
    a.add_argument("batch")
    a.add_argument("src_dirs", nargs="+")
    a.add_argument("--dry-run", action="store_true")
    a.add_argument("--force", action="store_true",
                   help="write even when checks fail")
    a.add_argument("--lexicon", default=variety.DEF_LEXICON)

    args = p.parse_args(argv)
    return extract(args) if args.mode == "extract" else apply(args)


if __name__ == "__main__":
    sys.exit(main())
