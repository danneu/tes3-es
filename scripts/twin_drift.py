#!/usr/bin/env python3
"""Count same-speaker twin drift: one NPC saying one English line two ways.

Usage:
    twin_drift.py <aligned.tsv> <src_dir>... [--out tmp/twin-drift.tsv]
                  [--keep twins-keep.tsv]

A group is one speaker id and one English text (DialogueInfo `text`, after
stripping surrounding whitespace) whose Spanish twins do not all read the
same. A player who repeats the choice or reloads hears both, and the
conventions rule is that identical English and filters get identical
Spanish. The count is a ratchet metric in `ratchet.tsv`, held at 0 since
the sweep (DECISIONS 258); the audit that found it is
scratch/2026-09-23-cleanup-audit.md, classes 1-2.

The speaker is the DialogueInfo's `speaker_id` in the Spanish plugins (the
last plugin that carries the id wins, as the loader has it). A line with no
speaker id is not counted: different NPCs saying one line a little
differently is not drift a player compares.

Two kinds of difference are deliberate and are not counted, following the
audit's classification:

  * barks (DECISIONS 194(1)): in a Voice topic only, an English line of at
    most 16 characters and two words with no `%` variable, such as "Groan."
    or "Hmph!". Sounds are varied across sibling records on purpose; a
    short answer in a spoken topic ("Very well.") is not a bark.
  * gender agreement: variants that differ only in gendered endings or
    articles (o/a, os/as, el/la, un/una ...), which follow a sex or item
    filter rather than a choice of wording. Only o/a endings are stems, so
    tú against usted ("continúa"/"continúe") still counts.

A group that differs on purpose, where each copy must say something the
other must not (DECISIONS 258: an item word, a topic id only one plugin
has), is excused by a row of twins-keep.tsv (kind, who, en, note; kind
"speaker", who the speaker id, en the English line). A row that excuses no
group is stale, as in every exception file of the tree (keeps.py).

Output (TSV, --out): speaker, en, variants (" || "-joined), ids.
Summary on stderr, so the check runner can ratchet it:
    twin-drift: N groups, M records, S stale (K kept) -> <out>

K counts the groups a keep row excused. The exit code is 1 when a keep row
is stale, else 0; the group count is the report.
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
import keeps  # noqa: E402
from aligned import read_aligned  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_OUT = os.path.join(HERE, "tmp", "twin-drift.tsv")
DEF_KEEP = os.path.join(HERE, "twins-keep.tsv")
KEEP_COLUMNS: tuple[str, ...] = ("kind", "who", "en", "note")
KINDS: tuple[str, ...] = ("speaker",)

GENDER_WORDS = {"el", "la", "lo", "los", "las", "un", "una", "del", "al"}


def fold(text: str) -> str:
    """Casefolded, accent-free words only."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^\w]+", " ", text.casefold()).strip()


def is_bark(en: str, voice: bool) -> bool:
    """A short sound line whose Spanish is varied on purpose (DECISIONS 194(1)).

    Only a Voice topic has barks; a short line of a spoken topic ("Very
    well.") is an answer and must read the same every time.
    """
    return voice and len(en) <= 16 and len(en.split()) <= 2 and "%" not in en


def stem(word: str) -> str:
    """The word without a gendered ending. Only o/a and os/as: stripping -e
    too would make "continúa" and "continúe" (tú and usted) one word."""
    return re.sub(r"(os|as|o|a)$", "", word)


def gender_only(a: str, b: str) -> bool:
    """Whether two Spanish lines differ only in gendered endings or articles."""
    ta, tb = fold(a).split(), fold(b).split()
    if len(ta) != len(tb) or ta == tb:
        return False
    return all(x == y or stem(x) == stem(y) or {x, y} <= GENDER_WORDS
               for x, y in zip(ta, tb))


def deliberate(en: str, variants: list[str], voice: bool) -> bool:
    """Whether a group's differences are the kinds the docstring exempts."""
    if is_bark(en, voice):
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


def voice_topics(src_dirs: list[str]) -> set[str]:
    """Lower-cased ids of the Dialogue records of type Voice."""
    out: set[str] = set()
    for records in align.src_files(src_dirs):
        for rec in records:
            if rec.get("type") == "Dialogue" and rec.get("dialogue_type") == "Voice":
                out.add(str(rec.get("id") or "").lower())
    return out


Group = tuple[str, str, dict[str, list[str]]]


def groups(aligned: str, who: dict[str, str],
           voices: set[str] | None = None) -> list[Group]:
    """(speaker, English, {Spanish: [ids]}) for every drifting group.

    `voices` holds the lower-cased Voice topic ids, whose short lines are
    barks; a group is a bark group when every one of its lines is voiced.
    """
    voices = voices or set()
    table: dict[tuple[str, str], dict[str, list[str]]] = defaultdict(
        lambda: defaultdict(list))
    spoken: set[tuple[str, str]] = set()
    for row in read_aligned(aligned, core_only=True):
        if row["type"] != "DialogueInfo" or row["field"] != "text":
            continue
        en, es = row["en"].strip(), row["es"].strip()
        speaker = who.get(row["id"].lower(), "")
        if not en or not es or not speaker:
            continue
        if row["topic"].lower() not in voices:
            spoken.add((speaker, en))
        ids = table[(speaker, en)][es]
        if row["id"] not in ids:
            ids.append(row["id"])
    found: list[Group] = []
    for (speaker, en), variants in table.items():
        voice = (speaker, en) not in spoken
        if len(variants) > 1 and not deliberate(en, list(variants), voice):
            found.append((speaker, en, dict(variants)))
    found.sort(key=lambda g: (g[0], g[1]))
    return found


def read_keep(path: str) -> keeps.Keeps:
    return keeps.read(path, KEEP_COLUMNS, (), {"kind": KINDS})


def excuse(found: list[Group], kind: str, keep: keeps.Keeps,
           used: set[keeps.Key]) -> tuple[list[Group], int]:
    """The groups no keep row excuses, and how many were excused; the rows
    that excused one are added to `used`."""
    left: list[Group] = []
    kept = 0
    for group in found:
        hit = keep.match((kind, group[0].lower(), group[1].lower()))
        if hit is None:
            left.append(group)
        else:
            used.add(hit)
            kept += 1
    return left, kept


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("aligned")
    parser.add_argument("src", nargs="+")
    parser.add_argument("--out", default=DEF_OUT)
    parser.add_argument("--keep", default=DEF_KEEP,
                        help="groups that differ on purpose (kind, who, en, note)")
    args = parser.parse_args(argv[1:])
    keep = read_keep(args.keep)
    used: set[keeps.Key] = set()
    found, kept = excuse(groups(args.aligned, speakers(args.src), voice_topics(args.src)),
                         "speaker", keep, used)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("speaker\ten\tvariants\tids\n")
        for speaker, en, variants in found:
            f.write("\t".join([speaker, en, " || ".join(variants),
                               " ".join(i for ids in variants.values()
                                        for i in ids)]) + "\n")
    records = sum(len(ids) for _s, _e, v in found for ids in v.values())
    stale = keep.stale(used)
    for row in stale:
        print(row.stale_line("twin-drift"), file=sys.stderr)
    print(f"twin-drift: {len(found)} groups, {records} records, "
          f"{keeps.summary(len(stale), kept)} -> {args.out}", file=sys.stderr)
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
