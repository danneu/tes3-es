#!/usr/bin/env python3
"""Report dialogue lines that accidentally hyperlink a Spanish topic id.

Usage:
    topic_collisions.py <aligned.tsv> <src_dir>...
        --en <english.json>... [--out <report.tsv>] [--ok <exceptions.tsv>]

The engine turns a topic id into a hyperlink wherever it occurs whole-word
and case-insensitively in a line the speaker can say and that speaker has a
response on the topic (vanilla Morrowind and OpenMW's KeywordSearch both
match this way, on non-alphanumeric edges, after lowercasing). English topic
ids are proper nouns, so this never bites; a translated id can be an ordinary
Spanish word. "Vas" is a Dwemer ruin answered by Ulyne Henim and Percius
Mercius, and it is also the verb: every line they can say with "vas a" in it
links to the ruin.

The check is data-driven, so it also covers Tamriel Rebuilt:

  * a topic is a candidate when its id is a single word whose lowercase form
    hunspell es_ES knows (the candidates are listed on stderr to eyeball;
    multi-word ids are skipped, an accidental phrase match is not realistic);
  * a line is reported when its Spanish contains the topic id whole-word, its
    English does NOT contain the English topic id whole-word (so a real,
    deliberate link is not reported), and the line's speaker filters are
    compatible with at least one response of the topic.

Compatibility is field by field over speaker_id, race, class, faction and
sex: compatible when either side is empty or the two are equal. Rank, cell,
disposition and the script filters are ignored. A line with no speaker
filters is compatible with everything, which is the case that matters: a
generic Greeting the named NPC can also say links just the same.

Output (TSV, --out, default tmp/topic-collisions.tsv):
    topic_es, topic_en, type, id, field, speaker, snippet
`speaker` is the non-empty filter values of the line joined by ";", and
`snippet` 120 characters of the Spanish around the match. `type` and `id`
address the record, so `just ctx DialogueInfo <id>` opens it.

Exceptions (TSV, `#` comments allowed), default topic-collisions-ok.tsv
beside glossary.tsv:
    topic_es<TAB>id<TAB>note
One row per reviewed line the owner accepted. Exceptions that matched
nothing are counted on stderr, so a stale one shows up.

Needs `hunspell` on PATH with the es_ES dictionary reachable (DICPATH), as
provided by `nix develop`, the same way spell.py does.

Exit code is always 0; the count is the report.
"""

import argparse
import os
import re
import sys
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align  # noqa: E402
import spell  # noqa: E402
import variety  # noqa: E402
from aligned import read_aligned  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Dialogue kinds whose entries are spoken lines the engine hyperlinks.
LINE_TYPES = {"Topic", "Greeting", "Voice", "Persuasion"}

# The speaker filters that are compared; rank, cell and the script filters
# are ignored, as is the disposition.
SPEAKER_FIELDS = ("speaker_id", "speaker_race", "speaker_class",
                  "speaker_faction", "sex")

SNIPPET = 120


def word_re(term):
    return re.compile(variety.BEG + re.escape(term) + variety.END, re.I)


def esc(s):
    return align.esc(s)


# --- src ------------------------------------------------------------------

def speaker(rec):
    """The filters of one DialogueInfo, lowercased, empty string for "any"."""
    out = {f: str(rec.get(f) or "").strip().lower()
           for f in SPEAKER_FIELDS if f != "sex"}
    sex = str((rec.get("data") or {}).get("speaker_sex") or "").strip().lower()
    out["sex"] = "" if sex in ("", "any") else sex
    return out


def compatible(line, resp):
    """Could one actor pass both filter sets? Empty means "any"."""
    return all(not line[f] or not resp[f] or line[f] == resp[f]
               for f in SPEAKER_FIELDS)


def scan_src(dirs):
    """(topics, lines, es_topics) over src/.

    topics:    Topic id as written -> [speaker filters of its responses]
    lines:     [(id, topic id, speaker filters, Spanish text)] for every
               spoken DialogueInfo, one entry per plugin copy.
    es_topics: the same dialogue in align.scan's shape, so align's own
               topic pairing can name the English topic.
    """
    topics, lines, es_topics = {}, [], []
    for records in align.src_files(dirs):
        cur, kind, sig = None, None, None
        for rec in records:
            t = rec.get("type")
            if t == "Dialogue":
                cur, kind = str(rec.get("id") or ""), rec.get("dialogue_type")
                sig = (cur, kind, [])
                es_topics.append(sig)  # align.scan's shape: deleted ones too
                if align.deleted(rec):
                    # The English topic the Spanish plugin replaced with a
                    # renamed copy: no longer a topic in the built plugin.
                    cur, kind = None, None
                elif kind == "Topic" and cur.strip():
                    topics.setdefault(cur, [])
            elif t == "DialogueInfo" and cur is not None:
                if align.deleted(rec):
                    continue
                sig[2].append((str(rec.get("id") or "").lower(),
                               align.info_sig(rec),
                               str(rec.get("speaker_id") or ""),
                               str(rec.get("script_text") or "")))
                who = speaker(rec)
                if kind == "Topic":
                    topics[cur].append(who)
                if kind in LINE_TYPES:
                    lines.append((str(rec.get("id") or ""), cur, who,
                                  str(rec.get("text") or "")))
    return topics, lines, es_topics


# --- English --------------------------------------------------------------

def english_ids(en_paths: list[str], es_topics: list[align.Topic],
                failures: list[dict[str, Any]] | None = None) -> dict[str, list[str]]:
    """Spanish topic id (lower) -> all paired English topic names.

    align.py already pairs the two dialogue trees -- by shared entry id, by
    topic id, then by structural signature -- because the Spanish plugins
    regenerated ~4000 entry ids. Reusing it keeps one answer in the project
    for "which English topics share this translated name". A topic it cannot pair falls back to
    an identical id, which is what a topic named after a place has ("Vas").
    """
    _en, en_topics, _in = align.scan(align.json_files(en_paths))
    names: dict[str, str] = {}
    for tid, dtype, _infos in en_topics:
        if dtype == "Topic" and tid.strip():
            names.setdefault(tid.lower(), tid)
    origins: dict[str, dict[str, str]] = {}
    paired = dict(align.pair_topics(en_topics, es_topics, failures))
    for i, j in paired.items():
        es_id, en_id = es_topics[i][0].lower(), en_topics[j][0]
        if es_id and en_id:
            origins.setdefault(es_id, {}).setdefault(en_id.lower(), en_id)
    for tid, dtype, _infos in es_topics:
        if not origins.get(tid.lower()) and tid.lower() in names:
            origins[tid.lower()] = {tid.lower(): names[tid.lower()]}
    return {topic: sorted(labels.values(), key=str.lower)
            for topic, labels in origins.items()}


def read_english(aligned: str | os.PathLike[str]) -> tuple[dict[tuple[str, str], str], dict[str, str]]:
    """(id (lower), topic (lower)) -> English text, plus an id-only index."""
    by_key: dict[tuple[str, str], str] = {}
    by_id: dict[str, str] = {}
    rows = list(read_aligned(aligned, core_only=True))
    for d in rows:
        if d.get("type") != "DialogueInfo" or d.get("field") != "text":
            continue
        i, topic = d["id"].lower(), d.get("topic", "").lower()
        if (i, topic) in by_key and by_key[(i, topic)] != d["en"]:
            raise ValueError(f"topic-collisions: ambiguous English for {i} topic {topic}")
        by_key[(i, topic)] = d["en"]
        # Only genuinely topic-less legacy rows allow an id-only lookup.
        if not topic:
            by_id[i] = d["en"]
    return by_key, by_id


# --- candidates -----------------------------------------------------------

def common_words(topics):
    """The topic ids that are a single Spanish dictionary word."""
    single = sorted({t for t in topics if t.strip() and not re.search(r"\s", t)})
    if not single:
        return []
    words = [t.lower() for t in single]
    bad = spell.hunspell(words)
    return [t for t, w in zip(single, words) if w not in bad]


# --- exceptions -----------------------------------------------------------

def read_ok(path):
    """{(topic (lower), id (lower))} of reviewed, accepted lines."""
    allowed = set()
    if not path or not os.path.exists(path):
        return allowed
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 3 or not parts[2].strip():
                sys.exit(f"{path}:{lineno}: need topic_es<TAB>id<TAB>note")
            allowed.add((parts[0].strip().lower(), parts[1].strip().lower()))
    return allowed


# --- the check ------------------------------------------------------------

def snippet(text, start, end):
    pad = max(0, SNIPPET - (end - start)) // 2
    a, b = max(0, start - pad), min(len(text), end + pad)
    s = text[a:b]
    return ("..." if a else "") + esc(s) + ("..." if b < len(text) else "")


def check(aligned: str, src_dirs: list[str], en_paths: list[str], out: str,
          ok_path: str) -> tuple[int, int]:
    en_by_key, en_by_id = read_english(aligned)
    topics, lines, es_topics = scan_src(src_dirs)
    en_of = english_ids(en_paths, es_topics)

    words = common_words(topics)
    print("topic-collisions: %d common-word topics: %s"
          % (len(words), ", ".join(words)), file=sys.stderr)

    cands = {}
    for t in words:
        origins = en_of.get(t.lower(), [])
        cands[t.lower()] = (t, "; ".join(origins),
                            [word_re(origin) for origin in origins], topics[t])
    if not cands:
        return 0, 0
    rx = re.compile(variety.BEG + "(?:"
                    + "|".join(re.escape(w) for w in
                               sorted(cands, key=lambda s: (-len(s), s)))
                    + ")" + variety.END, re.I)

    allowed, used = read_ok(ok_path), set()
    rows, seen = [], set()
    for iid, topic, who, es in lines:
        for m in rx.finditer(es):
            key = m.group(0).lower()
            hit = cands.get(key)
            if hit is None:
                continue
            t_es, t_en, en_patterns, responses = hit
            if (t_es.lower(), iid.lower()) in allowed:
                used.add((t_es.lower(), iid.lower()))
                continue
            copy_key = (t_es.lower(), iid.lower(), topic.lower(), es,
                        tuple(who[f] for f in SPEAKER_FIELDS))
            if copy_key in seen:
                continue
            en = en_by_key.get((iid.lower(), topic.lower()))
            if en is None:
                en = en_by_id.get(iid.lower(), "")
            if any(pattern.search(en.replace("\\n", " ")) for pattern in en_patterns):
                continue
            if not any(compatible(who, r) for r in responses):
                continue
            seen.add(copy_key)
            rows.append((t_es, t_en, "DialogueInfo", iid, "text",
                         ";".join(v for v in
                                  (who[f] for f in SPEAKER_FIELDS) if v),
                         snippet(es, m.start(), m.end()), topic))

    rows.sort(key=lambda r: (r[0].lower(), r[3]))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("topic_es\ttopic_en\ttype\tid\tfield\tspeaker\tsnippet\ttopic\n")
        for row in rows:
            f.write("\t".join(row) + "\n")

    stale = len(allowed) - len(used)
    if allowed:
        print(f"topic-collisions: {len(used)} allowed by {ok_path}"
              + (f", {stale} stale" if stale else ""), file=sys.stderr)
    return len(rows), len({r[0] for r in rows})


def main(argv):
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("aligned")
    p.add_argument("src", nargs="+")
    p.add_argument("--en", nargs="+", required=True)
    p.add_argument("--out", default=os.path.join(HERE, "tmp",
                                                 "topic-collisions.tsv"))
    p.add_argument("--ok", default=os.path.join(HERE,
                                                "topic-collisions-ok.tsv"))
    p.add_argument("-h", "--help", action="store_true")
    args = p.parse_args(argv[1:])
    if args.help:
        sys.exit(__doc__)
    n, m = check(args.aligned, args.src, args.en, args.out, args.ok)
    print(f"topic-collisions: {n} hits on {m} topics -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
