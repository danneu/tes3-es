#!/usr/bin/env python3
"""Count same-speaker twin drift: one NPC saying one English line two ways.

Usage:
    twin_drift.py <aligned.tsv> <src_dir>... [--out tmp/twin-drift.tsv]

A group is one speaker id and one English text (DialogueInfo `text`, after
stripping surrounding whitespace) whose Spanish twins do not all read the
same. A player who repeats the choice or reloads hears both, and the
conventions rule is that identical English and filters get identical
Spanish. The count is a ratchet metric in `ratchet.tsv` (it may only fall),
not a gate yet; the audit that found it is
scratch/2026-09-23-cleanup-audit.md, classes 1-2.

The speaker is the DialogueInfo's `speaker_id` in the Spanish plugins (the
last plugin that carries the id wins, as the loader has it). A line with no
speaker id is not counted: different NPCs saying one line a little
differently is not drift a player compares.

Two kinds of difference are deliberate and are not counted, following the
audit's classification:

  * barks (DECISIONS 194(1)): an English line of at most 16 characters and
    two words with no `%` variable, such as "Groan." or "Hmph!". Sounds
    are varied across sibling records on purpose.
  * gender agreement: variants that differ only in gendered endings or
    articles (o/a, os/as, el/la, un/una ...), which follow a sex or item
    filter rather than a choice of wording.

Output (TSV, --out): speaker, en, variants (" || "-joined), ids.
Summary on stderr, so the check runner can ratchet it:
    twin-drift: N groups, M records -> <out>

Exit code is always 0; the count is the report.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import unicodedata
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align  # noqa: E402
from aligned import read_aligned  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_OUT = os.path.join(HERE, "tmp", "twin-drift.tsv")

GENDER_WORDS = {"el", "la", "lo", "los", "las", "un", "una", "del", "al"}


def fold(text: str) -> str:
    """Casefolded, accent-free words only."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^\w]+", " ", text.casefold()).strip()


def is_bark(en: str) -> bool:
    """A short sound line whose Spanish is varied on purpose (DECISIONS 194(1))."""
    return len(en) <= 16 and len(en.split()) <= 2 and "%" not in en


def stem(word: str) -> str:
    return re.sub(r"(os|as|o|a|e|es)$", "", word)


def gender_only(a: str, b: str) -> bool:
    """Whether two Spanish lines differ only in gendered endings or articles."""
    ta, tb = fold(a).split(), fold(b).split()
    if len(ta) != len(tb) or ta == tb:
        return False
    return all(x == y or stem(x) == stem(y) or {x, y} <= GENDER_WORDS
               for x, y in zip(ta, tb))


def deliberate(en: str, variants: list[str]) -> bool:
    """Whether a group's differences are the kinds the docstring exempts."""
    if is_bark(en):
        return True
    return all(gender_only(variants[0], v) for v in variants[1:])


def speakers(src_dirs: list[str]) -> dict[str, str]:
    """DialogueInfo id (lower) -> speaker id (lower); later plugins win."""
    out: dict[str, str] = {}
    for records in align.src_files(src_dirs):
        for rec in records:
            if rec.get("type") == "DialogueInfo" and not align.deleted(rec):
                out[str(rec.get("id") or "").lower()] = \
                    str(rec.get("speaker_id") or "").strip().lower()
    return out


Group = tuple[str, str, dict[str, list[str]]]


def groups(aligned: str, who: dict[str, str]) -> list[Group]:
    """(speaker, English, {Spanish: [ids]}) for every drifting group."""
    table: dict[tuple[str, str], dict[str, list[str]]] = defaultdict(
        lambda: defaultdict(list))
    for row in read_aligned(aligned, core_only=True):
        if row["type"] != "DialogueInfo" or row["field"] != "text":
            continue
        en, es = row["en"].strip(), row["es"].strip()
        speaker = who.get(row["id"].lower(), "")
        if not en or not es or not speaker:
            continue
        ids = table[(speaker, en)][es]
        if row["id"] not in ids:
            ids.append(row["id"])
    found: list[Group] = []
    for (speaker, en), variants in table.items():
        if len(variants) > 1 and not deliberate(en, list(variants)):
            found.append((speaker, en, dict(variants)))
    found.sort(key=lambda g: (g[0], g[1]))
    return found


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("aligned")
    parser.add_argument("src", nargs="+")
    parser.add_argument("--out", default=DEF_OUT)
    args = parser.parse_args(argv[1:])
    found = groups(args.aligned, speakers(args.src))
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("speaker\ten\tvariants\tids\n")
        for speaker, en, variants in found:
            f.write("\t".join([speaker, en, " || ".join(variants),
                               " ".join(i for ids in variants.values()
                                        for i in ids)]) + "\n")
    records = sum(len(ids) for _s, _e, v in found for ids in v.values())
    print(f"twin-drift: {len(found)} groups, {records} records -> {args.out}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
