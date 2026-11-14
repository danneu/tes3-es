#!/usr/bin/env python3
"""Report dialogue lines where an inverted mark hides a topic link.

Usage:
    python3 -m tools.links.link_marks [<src_dir>...] [--layer <id>] [--aligned <tsv>]
                                      [--out <tsv>] [--keep <tsv>]

The defaults are the layer's (tools/layout.py): its own plugin directories,
its aligned table, a report in its tmp folder and its `link-keep` file.

OpenMW links a topic id in a line only when the id starts at the text start
or right after one of eight bytes: newline, carriage return, space, tab,
apostrophe, straight double quote, "(" and "[" (references/openmw commit
f4bec414, apps/openmw/mwdialogue/keywordsearch.cpp:45, TOOL-0142). The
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

Output (TSV, --out, default link-marks.tsv in the layer's tmp folder):
    type, id, topic, dialogue_type, speaker, es, en
`es` and `en` are escaped like aligned.tsv (\\n, \\r, \\t); `en` comes from
the layer's aligned table when it is given and has the line; `just ctx DialogueInfo
<id>` opens the rest.

Exceptions are read by `tools/tree/keeps.py`, on the terms every exception file
of the tree keeps (see its docstring); default the layer's `link-keep` file:
    id<TAB>topic<TAB>note
One row per reviewed line the owner accepted (the topic is granted by
another line, or the mark is the natural wording and the link does not
matter). A female twin is covered by its male line's row (`keep_row`). A row that excuses nothing is stale: it is printed one line per
row and the check exits 1, as it does for every exception file.

Summary on stderr, so stdout carries only the report:
    links: N lines lose a topic to an inverted mark, K stale (J kept) -> <out>

Exit code is 1 on a stale row; the line count is the report.

This is an optional diagnostic, outside `just lint` and the check set:
`linkmap check` sees the link result for every cause, and this names one
cause, which helps when researching punctuation. It cannot tell a homonym:
a Spanish topic id that is also an ordinary word ("preparado", "lanza") is
reported whenever it opens a question, though the English line linked
nothing; those lines are `link-keep` rows. `topic_collisions.py` tells them
apart by the English topic id; fold that test in here if the keep file
grows.
"""

import argparse
import os
import sys
from typing import Any

from tools.tree import align  # noqa: E402
from tools.tree import keeps  # noqa: E402
from tools.tree import protect  # noqa: E402
from tools.tree.aligned import read_aligned  # noqa: E402
from tools.tree.protect import engine_fold  # noqa: E402

from tools.layout import tree  # noqa: E402
KEEP_COLUMNS = ("id", "topic", "note")
MARKS = "¿¡"
SPEAKER_FIELDS = ("speaker_id", "speaker_race", "speaker_class",
                  "speaker_faction", "speaker_cell", "player_faction")

Record = dict[str, Any]
Finding = dict[str, str]


def links(text: str, trie: protect.Trie, whole_word: bool = False) -> set[str]:
    """The topic ids, as `engine_fold` keys them, the engine links in `text`."""
    # An explicit link `@form#` needs no separator before it, so a mark
    # never hides one; the walk runs on the plain text between them.
    found = protect.hyperlinks(text, trie)
    if whole_word:
        found = protect.whole_word_only(text, found)
    return {phrase for _, _, phrase in found}


def lost_links(text: str, trie: protect.Trie) -> list[str]:
    """Topic ids `text` would link, whole-word, if "¿" and "¡" were separators.

    Whole-word on the spaced text, because a topic inside a longer word
    ("guardia" in "¡GUARDIAS!", "salud" in "¡Saludos") is an accidental
    prefix link the project never counts (TOOL-0142, `whole_word_only`).
    """
    if not any(m in text for m in MARKS):
        return []
    spaced = "".join(" " if c in MARKS else c for c in text)
    return sorted(links(spaced, trie, whole_word=True) - links(text, trie))


def speaker(rec: Record) -> str:
    return ";".join(str(rec.get(f) or "") for f in SPEAKER_FIELDS
                    if rec.get(f))


def read_keep(path: str) -> keeps.Keeps:
    """The exception rows, on the shared terms of tools/tree/keeps.py."""
    return keeps.read(path, KEEP_COLUMNS)


def keep_row(keep: keeps.Keeps, rid: str, topic: str) -> keeps.Key | None:
    """The row excusing the topic id `topic` (as written) in line `rid`, a
    female twin's own row first.

    A twin keeps its male line's wording around the topic, so the male
    line's row covers it, as `align.listed_key` does for the record lists.
    The keep file lowercases its keys as every keep file does
    (tools/tree/keeps.py), so the topic takes that key here, not
    `engine_fold`.
    """
    own = keep.match((rid.lower(), topic.lower()))
    suffix = align.TWIN_SUFFIX.lower()
    if own is None and rid.lower().endswith(suffix):
        return keep.match((rid.lower()[:-len(suffix)], topic.lower()))
    return own


def read_english(path: str) -> dict[str, str]:
    """DialogueInfo id (engine_fold) -> English text; ambiguous ids are dropped."""
    by_id: dict[str, str] = {}
    clash: set[str] = set()
    for row in read_aligned(path, core_only=True):
        if row.get("type") != "DialogueInfo" or row.get("field") != "text":
            continue
        i = engine_fold(row["id"])
        if i in by_id and by_id[i] != row["en"]:
            clash.add(i)
        by_id.setdefault(i, row["en"])
    for i in clash:
        by_id.pop(i, None)
    return by_id


def check(src_dirs: list[str], aligned: str | None, out: str, keep_path: str
          ) -> tuple[list[Finding], int, list[keeps.Row]]:
    """Write the report; return (reported findings, kept count, stale rows)."""
    files = list(align.src_files(src_dirs))
    records = [rec for recs in files for rec in recs]
    voc = protect.Vocabulary().add_all(records)
    trie = voc.topic_trie()
    english = read_english(aligned) if aligned and os.path.exists(aligned) else {}
    keep = read_keep(keep_path)
    used: set[keeps.Key] = set()
    findings: list[Finding] = []
    kept = 0
    for recs in files:
        own = ""
        for rec in recs:
            if rec.get("type") == "Dialogue":
                own = engine_fold(str(rec.get("id", "")))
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
                excuse = keep_row(keep, rid, voc.topics[topic])
                if excuse is not None:
                    used.add(excuse)
                    kept += 1
                    continue
                findings.append({
                    "type": "DialogueInfo", "id": rid, "topic": voc.topics[topic],
                    "dialogue_type": dialogue_type, "speaker": speaker(rec),
                    "es": align.esc(text), "en": align.esc(english.get(engine_fold(rid), "")),
                })
    findings.sort(key=lambda f: (f["topic"].lower(), f["id"]))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    columns = ["type", "id", "topic", "dialogue_type", "speaker", "es", "en"]
    with open(out, "w", encoding="utf-8") as f:
        f.write("\t".join(columns) + "\n")
        for finding in findings:
            f.write("\t".join(finding[c] for c in columns) + "\n")
    return findings, kept, keep.stale(used)


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("src_dirs", nargs="*", help="unpacked plugin directories")
    p.add_argument("--layer", help="the layer (default: the root layer)")
    p.add_argument("--aligned", default=None, help="the aligned table, for the English column")
    p.add_argument("--out", help="TSV report to write")
    p.add_argument("--keep", help="accepted lines (id, topic, note)")
    args = p.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    args.src_dirs = args.src_dirs or [str(d) for d in layout.plugin_dirs(layer)]
    args.out = args.out or str(layout.tmp(layer) / "link-marks.tsv")
    args.keep = args.keep or str(layout.path(layer, "link-keep"))
    findings, kept, stale = check(args.src_dirs, args.aligned, args.out, args.keep)
    for row in stale:
        print(row.stale_line("links"), file=sys.stderr)
    print(f"links: {len(findings)} lines lose a topic to an inverted mark, "
          f"{keeps.summary(len(stale), kept)} -> {args.out}", file=sys.stderr)
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
