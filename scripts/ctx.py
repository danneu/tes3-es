#!/usr/bin/env python3
"""Everything needed to judge one record's translation, in one place.

Usage:
    ctx.py <aligned.tsv> [<type>] <id> [--full] [--no-twins] [--src <dir>...]

Prints plain text, one labelled section per kind of context. Sections that
have nothing to say are left out.

    == <Type>:<id>       the record, and every plugin file that holds it.
                         A DialogueInfo id is unique only inside its topic
                         (Bethesda reused a few INFO ids), so a reused id
                         gets one section per topic, headed by it
    en:/es:              each text field, English and current Spanish
    copies:              per-file text, only when the plugin copies disagree
    speaker:             DialogueInfo: speaker id, race, class, faction,
                         cell, sex and rank, as far as they are set
    topic:               the Dialogue record the entry lives under, and its
                         dialogue_type
    filters:             one readable line per filter
    script:              the entry's result script, when it has one
    journal:             every entry of a Journal topic a filter names, so
                         the quest situation the line is said in is visible
    neighbours:          the previous and next entry in the same topic
    candidates:          when no English matched the entry, the English
                         lines of its topic that no entry claimed, so a
                         reviewer can pick (align.py writes them next to
                         aligned.tsv as <stem>.candidates.tsv)
    twins:               other entries with the very same English, with
                         their Spanish, so a rewrite can stay consistent
                         ("SAME" marks the ones already translated alike)
    protect:             Dialogue topic ids and Cell names that occur in the
                         Spanish text -- engine identifiers a rewrite has to
                         keep verbatim (see protect.py)

<type> may be left out, and both it and <id> are matched case-insensitively.
`--full` prints long text fields whole instead of the first 600 characters
(dialogue lines are never truncated). `--no-twins` skips the twins section.
The English-text index the twins need is cached in tmp/ctx-twins.json and
rebuilt whenever aligned.tsv changes.

Reads src/ directly, so it always shows what is on disk; the English comes
from aligned.tsv, which `just align` writes.
"""

import argparse
import glob
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align  # noqa: E402
import protect  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_SRC = os.path.join(HERE, "src", "*", "")
TWIN_CACHE = os.path.join(HERE, "tmp", "ctx-twins.json")
TWIN_CACHE_VERSION = 1
TRUNC = 600      # long fields are cut here unless --full
SNIPPET = 120    # neighbours and twins show this much

CMP = {"Equal": "==", "NotEqual": "!=", "Greater": ">", "GreaterEqual": ">=",
       "Less": "<", "LessEqual": "<="}

# filter_type -> how to read the filter's `id` field.
NOT_KINDS = {"NotId": "speaker", "NotClass": "class", "NotRace": "race",
             "NotCell": "cell", "NotFaction": "faction"}

# A gloss for the functions whose meaning is not in the name.
GLOSS = {
    "Choice": "the player picked choice",
    "JournalType": "journal index",
    "DeadType": "kills of",
    "ItemType": "carries",
    "PcExpelled": "expelled from the speaker's faction",
    "TalkedToPc": "has talked to the player before",
    "SameFaction": "shares the player's faction",
    "SameRace": "same race as the player",
    "SameSex": "same sex as the player",
    "RankRequirement": "meets the next rank's requirements",
    "FactionRankDifference": "speaker rank minus player rank",
    "PcClothingModifier": "worth of what the player wears",
    "PcCrimeLevel": "bounty",
    "Reputation": "speaker reputation",
    "PcReputation": "player reputation",
    "PcHealthPercent": "player health %",
    "HealthPercent": "speaker health %",
    "FriendHit": "times the player hit a friend",
    "Weather": "weather",
}


# --- aligned.tsv ----------------------------------------------------------

def read_aligned(path):
    """[(type, id, field, en, es, match, topic)] with the escapes undone."""
    if not os.path.exists(path):
        sys.exit(f"ctx: {path} is missing; run `just align` first")
    rows = []
    with open(path, encoding="utf-8") as f:
        next(f, None)
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 5:
                continue
            rows.append((p[0], p[1], p[2], unesc(p[3]), unesc(p[4]),
                         p[5] if len(p) > 5 else "",
                         p[6] if len(p) > 6 else ""))
    return rows


def unesc(s):
    """Undo align.esc()."""
    out, i = [], 0
    codes = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\"}
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s) and s[i + 1] in codes:
            out.append(codes[s[i + 1]])
            i += 2
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def twin_index(tsv, rows):
    """md5 of an English dialogue line -> the ids that share it (>= 2)."""
    stamp = [TWIN_CACHE_VERSION, os.path.getmtime(tsv), os.path.getsize(tsv)]
    try:
        with open(TWIN_CACHE, encoding="utf-8") as f:
            cached = json.load(f)
        if cached.get("stamp") == stamp:
            return cached["groups"]
    except (OSError, ValueError, KeyError):
        pass
    groups = {}
    for rtype, rid, field, en, _es, _how, _topic in rows:
        if rtype != "DialogueInfo" or not en.strip():
            continue
        groups.setdefault(digest(en), []).append(rid)
    groups = {k: v for k, v in groups.items() if len(v) > 1}
    try:
        os.makedirs(os.path.dirname(TWIN_CACHE), exist_ok=True)
        with open(TWIN_CACHE, "w", encoding="utf-8") as f:
            json.dump({"stamp": stamp, "groups": groups}, f)
    except OSError:
        pass
    return groups


def digest(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


# --- src ------------------------------------------------------------------

class Src:
    """One pass over src/: the protect vocabulary and the dialogue tree."""

    def __init__(self, dirs, want):
        self.vocab = protect.Vocabulary()
        self.infos = []                  # compact dicts, in file order
        self.by_id = {}                  # entry id -> [index into infos]
        self.by_topic = {}               # topic id (lower) -> [index]
        self.hits = []                   # (path, topic, record) for the key
        want_type, want_id = want
        path = topic = ttype = None
        for p, rec in load_src(dirs):
            if p != path:
                path, topic, ttype = p, None, None
            self.vocab.add(rec)
            rtype = rec.get("type")
            if rtype == "Dialogue":
                topic, ttype = rec.get("id"), rec.get("dialogue_type")
            elif rtype == "DialogueInfo" and not align.deleted(rec):
                rid = str(rec.get("id") or "")
                i = len(self.infos)
                self.infos.append({
                    "id": rid, "path": p, "topic": topic, "topic_type": ttype,
                    "speaker": rec.get("speaker_id") or "",
                    "text": rec.get("text") or "",
                    "index": (rec.get("data") or {}).get("disposition"),
                })
                self.by_id.setdefault(rid.lower(), []).append(i)
                if topic:
                    self.by_topic.setdefault(topic.lower(), []).append(i)
            rid = str(rec.get("id") or rec.get("effect_id")
                      or rec.get("skill_id") or "")
            if rid.lower() == want_id and (want_type is None
                                           or str(rtype).lower() == want_type):
                self.hits.append((p, topic, rec))

    def neighbours(self, i):
        """(previous, next) entry in the same topic, or None."""
        out = []
        for step in (-1, 1):
            j = i + step
            if 0 <= j < len(self.infos) \
                    and self.infos[j]["path"] == self.infos[i]["path"] \
                    and self.infos[j]["topic"] == self.infos[i]["topic"]:
                out.append(self.infos[j])
            else:
                out.append(None)
        return out


def load_src(dirs):
    """(path, record) over src/, in the order align.py reads them."""
    for d in dirs:
        for entry in sorted(os.listdir(d)):
            p = os.path.join(d, entry)
            if os.path.isdir(p):
                for topic in sorted(os.listdir(p)):
                    if topic.endswith(".json"):
                        yield from read_json(os.path.join(p, topic))
            elif entry.endswith(".json"):
                yield from read_json(p)


def short(path):
    """The path as written in the repo, when it is inside it."""
    rel = os.path.relpath(path, HERE)
    return path if rel.startswith("..") else rel


def read_json(path):
    with open(path, encoding="utf-8") as f:
        for rec in json.load(f):
            yield path, rec


# --- filters --------------------------------------------------------------

def filter_line(flt):
    """One readable line for a filter, or its raw fields when unfamiliar."""
    if not isinstance(flt, dict):
        return json.dumps(flt, ensure_ascii=False)
    kind = flt.get("filter_type")
    func = flt.get("function") or ""
    op = CMP.get(flt.get("comparison"), str(flt.get("comparison")))
    name = flt.get("id") or ""
    value = flt.get("value")
    val = value.get("data") if isinstance(value, dict) else value

    if kind in NOT_KINDS and name:
        return f"speaker's {NOT_KINDS[kind]} is not {name!r}"
    if kind == "Journal":
        return f"journal {name!r} {op} {val}"
    if kind == "Dead":
        return f"kills of {name!r} {op} {val}"
    if kind == "Item":
        return f"the player carries {name!r} {op} {val}"
    if kind == "Global":
        return f"global {name!r} {op} {val}"
    if kind in ("Local", "NotLocal"):
        return f"local variable {name!r} {op} {val}"
    if kind == "Function":
        gloss = GLOSS.get(func)
        if gloss:
            return f"{gloss} {op} {val}"
        return f"{func} {op} {val}"
    return json.dumps(flt, ensure_ascii=False, sort_keys=True)


# --- printing -------------------------------------------------------------

def snippet(text, n=SNIPPET):
    flat = " ".join((text or "").split())
    return flat if len(flat) <= n else flat[:n] + "..."


def body(text, full, dialogue):
    if full or dialogue or len(text) <= TRUNC:
        return text
    return text[:TRUNC] + f"... [{len(text)} chars, --full for all]"


def main(argv=None):
    p = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(__doc__.split("\n")[3:]))
    p.add_argument("aligned")
    p.add_argument("what", nargs="+", metavar="[TYPE] ID")
    p.add_argument("--full", action="store_true",
                   help="print long text fields whole")
    p.add_argument("--no-twins", dest="twins", action="store_false",
                   help="skip the twins section")
    p.add_argument("--src", nargs="+", help="plugin directories (default src/*/)")
    args = p.parse_args(argv)

    if len(args.what) == 1:
        want_type, want_id = None, args.what[0]
    elif len(args.what) == 2:
        want_type, want_id = args.what[0].lower(), args.what[1]
    else:
        p.error("give an id, optionally preceded by a record type")
    dirs = args.src or sorted(glob.glob(DEF_SRC))
    if not dirs:
        sys.exit("ctx: no plugin directories under src/")

    rows = read_aligned(args.aligned)
    src = Src(dirs, (want_type, want_id.lower()))
    if not src.hits:
        sys.exit(f"ctx: no record matching {' '.join(args.what)} in src/")

    # A DialogueInfo id is unique only inside its topic: Bethesda reused a
    # few INFO ids, so an id can name two records and both are reported.
    by_key = {}
    for path, topic, rec in src.hits:
        rtype = str(rec.get("type"))
        group = topic if rtype == "DialogueInfo" else None
        by_key.setdefault((rtype, group), []).append((path, topic, rec))
    for (rtype, topic), copies in by_key.items():
        report(rtype, topic, copies, rows, src, args)
    return 0


def report(rtype, topic, copies, rows, src, args):
    rec = copies[0][2]
    rid = str(rec.get("id") or rec.get("effect_id") or rec.get("skill_id"))
    print(f"== {rtype}:{rid}" + (f"  topic: {topic}" if topic else ""))
    for path, _topic, _rec in copies:
        print(f"file: {short(path)}")

    aligned = {r[2]: r for r in rows
               if r[0] == rtype and r[1].lower() == rid.lower()
               and (not topic or not r[6] or r[6] == topic)}
    dialogue = rtype == "DialogueInfo"
    es_parts = []
    for field, text in align.texts(rec):
        row = aligned.get(field)
        note = "" if not row or row[5] in ("", "id") \
            else f"  [English matched by {row[5]}]"
        print(f"{field}:{note}")
        if row:
            print(f"  en: {body(row[3], args.full, dialogue)}")
        else:
            print("  en: (no English in aligned.tsv for this field)")
        print(f"  es: {body(text, args.full, dialogue)}")
        es_parts.append(text)
        # Only the copy read first is shown above; say so when they differ.
        others = {p: t for p, _tp, r in copies
                  for f2, t in align.texts(r) if f2 == field}
        if len(set(others.values())) > 1:
            print("  copies:")
            for path, text2 in others.items():
                print(f"    {short(path)}: {text2}")

    if dialogue:
        row = aligned.get("text")
        dialogue_sections(rec, rid, topic, row[3] if row else "",
                          rows, src, args)

    found = src.vocab.found("\n".join(es_parts))
    if found:
        print("protect:")
        for name, kind in found:
            print(f"  {kind:5s} {name}")
    print()


def dialogue_sections(rec, rid, topic, en_text, rows, src, args):
    bits = [f"{k}={rec[s]!r}" for k, s in
            (("race", "speaker_race"), ("class", "speaker_class"),
             ("faction", "speaker_faction"), ("cell", "speaker_cell"),
             ("pc_faction", "player_faction")) if rec.get(s)]
    data = rec.get("data") or {}
    if data.get("speaker_sex") not in (None, "Any"):
        bits.append(f"sex={data['speaker_sex']}")
    for k, s in (("rank", "speaker_rank"), ("pc_rank", "player_rank")):
        if data.get(s, -1) not in (None, -1):
            bits.append(f"{k}={data[s]}")
    # A journal entry keeps its index where a spoken line keeps a disposition.
    if data.get("disposition"):
        bits.append(f"index={data['disposition']}"
                    if data.get("dialogue_type") == "Journal"
                    else f"disposition>={data['disposition']}")
    print("speaker: " + (rec.get("speaker_id") or "(anyone)")
          + ("  " + " ".join(bits) if bits else ""))

    here = [i for i in src.by_id.get(rid.lower(), [])
            if not topic or src.infos[i]["topic"] == topic]
    # The entry can sit in several plugins; show the copy with the most
    # neighbours, which is the plugin that carries the whole topic.
    here.sort(key=lambda i: -sum(1 for n in src.neighbours(i) if n))
    info = src.infos[here[0]] if here else None
    if info and info["topic"]:
        print(f"topic: {info['topic']} ({info['topic_type']})")

    filters = rec.get("filters") or []
    if filters:
        print("filters:")
        for flt in filters:
            print(f"  {filter_line(flt)}")
    if (rec.get("script_text") or "").strip():
        print("script: " + " ; ".join(rec["script_text"].split("\n")))

    en_of = english_lookup(rows)
    for flt in filters:
        if isinstance(flt, dict) and flt.get("filter_type") == "Journal":
            journal(flt.get("id") or "", src, en_of)

    if info:
        prev, nxt = src.neighbours(here[0])
        if prev or nxt:
            print("neighbours:")
            for label, other in (("prev", prev), ("next", nxt)):
                if not other:
                    continue
                print(f"  {label} {other['id']} "
                      f"({other['speaker'] or 'anyone'})")
                print(f"    en: {snippet(en_of(other['id'], other['topic']))}")
                print(f"    es: {snippet(other['text'])}")

    if info and not en_text.strip():
        candidates(info, args.aligned)

    if args.twins:
        show_twins(rid, en_text, info["text"] if info else "",
                   rows, src, args.aligned)


def read_candidates(tsv):
    """Spanish topic id -> [(entry id, speaker, English)] from the sidecar."""
    path = align.candidates_path(tsv)
    out = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as f:
        next(f, None)
        for line in f:
            row = line.rstrip("\n").split("\t")
            if len(row) < 4:
                continue
            out.setdefault(row[0], []).append((row[1], row[2], unesc(row[3])))
    return out


def english_lookup(rows):
    """(entry id, topic) -> English, falling back to the id on its own.

    A DialogueInfo id is unique only inside its topic (align.py gives a
    reused id one row per topic), so the topic picks the right row where
    there is more than one.
    """
    by_id = {r[1].lower(): r[3] for r in rows if r[0] == "DialogueInfo"}
    by_topic = {(r[1].lower(), r[6]): r[3] for r in rows
                if r[0] == "DialogueInfo" and r[6]}

    def look(rid, topic=None):
        return (by_topic.get((str(rid).lower(), topic))
                or by_id.get(str(rid).lower(), ""))
    return look


def candidates(info, tsv):
    """When no English matched, the English lines a reviewer can pick from.

    align.py cannot always pair a regenerated id with its English (see the
    fallback there). It writes the English entries of the same topic that no
    Spanish entry claimed to a sidecar next to aligned.tsv; those, narrowed
    to the same speaker where that narrows anything, are the candidates.
    """
    topic = (info["topic"] or "").lower()
    rows = read_candidates(tsv).get(topic, [])
    mine = [r for r in rows if r[1].lower() == info["speaker"].lower()]
    rows = mine or rows
    if not rows:
        return
    print(f"candidates: {len(rows)} English lines of this topic that no "
          "Spanish entry claimed")
    for en_id, speaker, en in rows[:12]:
        print(f"  {en_id} ({speaker or 'anyone'})")
        print(f"    en: {snippet(en, 240)}")
    if len(rows) > 12:
        print(f"  ... and {len(rows) - 12} more in "
              f"{short(align.candidates_path(tsv))}")


def journal(name, src, en_of):
    """The whole of one journal topic, so the quest situation is visible."""
    entries = src.by_topic.get(name.lower(), [])
    print(f"journal: {name}" + ("" if entries else "  (not in src)"))
    # A journal can live in more than one plugin. Merge the copies by index,
    # and name the file only where two copies of an index disagree.
    by_index = {}
    for i in entries:
        e = src.infos[i]
        idx = e["index"] if e["index"] is not None else -1
        variants = by_index.setdefault(idx, {})
        variants.setdefault((en_of(e["id"], e["topic"]), e["text"]),
                            []).append(e["path"])
    for idx in sorted(by_index):
        for (en, es), paths in by_index[idx].items():
            print(f"  {idx if idx >= 0 else '?'}"
                  + (f"  ({short(paths[0])})" if len(by_index[idx]) > 1 else ""))
            print(f"    en: {en}")
            print(f"    es: {es}")


def show_twins(rid, en, mine, rows, src, tsv):
    if not en or not en.strip():
        return
    groups = twin_index(tsv, rows)
    ids = [i for i in groups.get(digest(en), []) if i.lower() != rid.lower()]
    if not ids:
        return
    print(f"twins: {len(ids)} other entries with the same English")
    for other in ids:
        idxs = src.by_id.get(other.lower(), [])
        if not idxs:
            print(f"  {other}  (not in src)")
            continue
        e = src.infos[idxs[0]]
        same = "  SAME" if e["text"] == mine else ""
        print(f"  {other} ({e['speaker'] or 'anyone'}){same}")
        if not same:
            print(f"    es: {snippet(e['text'], 240)}")


if __name__ == "__main__":
    sys.exit(main())
