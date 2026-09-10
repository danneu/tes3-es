#!/usr/bin/env python3
"""Report dialogue lines where an inverted mark hides a topic link.

Usage:
    link_marks.py <src_dir>... [--aligned tmp/aligned.tsv] [--out tmp/link-marks.tsv]
                  [--keep link-keep.tsv]

OpenMW links a topic id in a line only when the id starts at the text start
or right after one of eight bytes: newline, carriage return, space, tab,
apostrophe, straight double quote, "(" and "[" (references/openmw commit
f4bec414, apps/openmw/mwdialogue/keywordsearch.cpp:45, TOOLING 142). The
check is byte-wise on a char, so the multi-byte "¿" and "¡" are never
separators: in "¿Drulene Falen sigue teniendo un problema?" the name never
links, and since the player learns topics from the text NPCs say, a quest
can stall on it. English never has the problem, its questions start with
an auxiliary.

A line is reported when the engine's keyword walk (protect.trie_matches +
resolve_overlaps, the mirror batch.py uses) links a topic once every "¿"
and "¡" is treated as a space, but not in the text as it is. The
difference is the set of links the marks cost, overlaps included. Not
reported: a topic also linked elsewhere in the same line; a prefix match
("guardia" inside "¡GUARDIAS!"), which the project never counts as a
link; and a Topic response that echoes its own topic ("¿Contrabando? No
sé nada de eso"), since the player already holds the topic they clicked.

Output (TSV, --out, default tmp/link-marks.tsv):
    type, id, topic, dialogue_type, speaker, es, en
`es` and `en` are escaped like aligned.tsv (\\n, \\r, \\t); `en` comes from
tmp/aligned.tsv when it is given and has the line; `just ctx DialogueInfo
<id>` opens the rest.

Exceptions (TSV, `#` comments allowed), default link-keep.tsv at the root:
    id<TAB>topic<TAB>note
One row per reviewed line the owner accepted (the topic is granted by
another line, or the mark is the natural wording and the link does not
matter). Exceptions that matched nothing are counted on stderr, so a stale
one shows up.

Summary on stderr, so `just lint --json` keeps a JSON stdout:
    links: N lines lose a topic to an inverted mark (K kept) -> <out>

Exit code is always 0; the count is the report.
"""

import argparse
import os
import sys
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align  # noqa: E402
import protect  # noqa: E402
from aligned import read_aligned  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_KEEP = os.path.join(HERE, "link-keep.tsv")
DEF_OUT = os.path.join(HERE, "tmp", "link-marks.tsv")
MARKS = "¿¡"
SPEAKER_FIELDS = ("speaker_id", "speaker_race", "speaker_class",
                  "speaker_faction", "speaker_cell", "player_faction")

Record = dict[str, Any]
Finding = dict[str, str]


def links(text: str, trie: protect.Trie, whole_word: bool = False) -> set[str]:
    """The lowercased topic ids the engine links in `text`."""
    found = protect.resolve_overlaps(protect.trie_matches(text, trie))
    if whole_word:
        found = protect.whole_word_only(text, found)
    return {phrase for _, _, phrase in found}


def lost_links(text: str, trie: protect.Trie) -> list[str]:
    """Topic ids `text` would link, whole-word, if "¿" and "¡" were separators.

    Whole-word on the spaced text, because a topic inside a longer word
    ("guardia" in "¡GUARDIAS!", "salud" in "¡Saludos") is an accidental
    prefix link the project never counts (TOOLING 142, `whole_word_only`).
    """
    if not any(m in text for m in MARKS):
        return []
    spaced = "".join(" " if c in MARKS else c for c in text)
    return sorted(links(spaced, trie, whole_word=True) - links(text, trie))


def speaker(rec: Record) -> str:
    return ";".join(str(rec.get(f) or "") for f in SPEAKER_FIELDS
                    if rec.get(f))


def read_keep(path: str) -> dict[tuple[str, str], str]:
    """(id lower, topic lower) -> note."""
    out: dict[tuple[str, str], str] = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            body = line.split("#", 1)[0].rstrip("\n")
            if not body.strip():
                continue
            parts = body.split("\t")
            if len(parts) < 3 or not parts[2].strip():
                raise ValueError(f"{path}:{number}: expected id<TAB>topic<TAB>note")
            out[(parts[0].strip().lower(), parts[1].strip().lower())] = parts[2].strip()
    return out


def read_english(path: str) -> dict[str, str]:
    """DialogueInfo id (lower) -> English text; ambiguous ids are dropped."""
    by_id: dict[str, str] = {}
    clash: set[str] = set()
    for row in read_aligned(path, core_only=True):
        if row.get("type") != "DialogueInfo" or row.get("field") != "text":
            continue
        i = row["id"].lower()
        if i in by_id and by_id[i] != row["en"]:
            clash.add(i)
        by_id.setdefault(i, row["en"])
    for i in clash:
        by_id.pop(i, None)
    return by_id


def check(src_dirs: list[str], aligned: str | None, out: str, keep_path: str
          ) -> tuple[list[Finding], int, int]:
    """Write the report; return (reported findings, kept count, stale exceptions)."""
    files = list(align.src_files(src_dirs))
    records = [rec for recs in files for rec in recs]
    voc = protect.Vocabulary().add_all(records)
    trie = voc.topic_trie()
    english = read_english(aligned) if aligned and os.path.exists(aligned) else {}
    keep = read_keep(keep_path)
    used: set[tuple[str, str]] = set()
    findings: list[Finding] = []
    kept = 0
    for recs in files:
        own = ""
        for rec in recs:
            if rec.get("type") == "Dialogue":
                own = str(rec.get("id", "")).lower()
                continue
            if rec.get("type") != "DialogueInfo" or align.deleted(rec):
                continue
            text = rec.get("text") or ""
            dialogue_type = str((rec.get("data") or {}).get("dialogue_type", ""))
            if dialogue_type == "Voice":
                continue
            rid = str(rec.get("id", ""))
            for topic in lost_links(text, trie):
                if topic == own and dialogue_type == "Topic":
                    continue  # the player clicked this topic to hear the line
                key = (rid.lower(), topic)
                if key in keep:
                    used.add(key)
                    kept += 1
                    continue
                findings.append({
                    "type": "DialogueInfo", "id": rid, "topic": voc.topics[topic],
                    "dialogue_type": dialogue_type, "speaker": speaker(rec),
                    "es": align.esc(text), "en": align.esc(english.get(rid.lower(), "")),
                })
    findings.sort(key=lambda f: (f["topic"].lower(), f["id"]))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    columns = ["type", "id", "topic", "dialogue_type", "speaker", "es", "en"]
    with open(out, "w", encoding="utf-8") as f:
        f.write("\t".join(columns) + "\n")
        for finding in findings:
            f.write("\t".join(finding[c] for c in columns) + "\n")
    return findings, kept, len(set(keep) - used)


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("src_dirs", nargs="+", help="unpacked plugin directories")
    p.add_argument("--aligned", default=None, help="tmp/aligned.tsv, for the English column")
    p.add_argument("--out", default=DEF_OUT, help="TSV report to write")
    p.add_argument("--keep", default=DEF_KEEP, help="accepted lines (id, topic, note)")
    args = p.parse_args(argv)
    findings, kept, stale = check(args.src_dirs, args.aligned, args.out, args.keep)
    if stale:
        print(f"links: {stale} exceptions in {args.keep} matched nothing", file=sys.stderr)
    print(f"links: {len(findings)} lines lose a topic to an inverted mark "
          f"({kept} kept) -> {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
