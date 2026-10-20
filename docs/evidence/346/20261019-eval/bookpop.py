"""Recount the DECISIONS 340 book population with and without the exact-case id bug.

340's script looked a book's English up by its src id, while tmp/aligned.tsv
stores Book ids in lower case, so a book whose id has a capital found no
English and dropped out. This prints both populations side by side.

Usage: python3 scratch/20261019-eval/bookpop.py
"""
from __future__ import annotations

import csv
import glob
import json
import re
import sys

csv.field_size_limit(sys.maxsize)

TAG = re.compile(r"<[^>]*>")
WORD = re.compile(r"[A-Za-z0-9']+")
BANDS: list[tuple[int, int]] = [(10, 150), (150, 600), (600, 1500), (1500, 10**9)]


def words(text: str) -> int:
    return len(WORD.findall(TAG.sub(" ", text)))


def unesc(s: str) -> str:
    return s.replace("\\r", "\r").replace("\\n", "\n").replace("\\t", "\t").replace("\\\\", "\\")


def keep_set() -> set[str]:
    keep: set[str] = set()
    for name in ("spell-nofix.txt", "variety-keep.txt"):
        with open(name, encoding="utf-8") as h:
            for line in h:
                line = line.split("#", 1)[0].strip()
                if line:
                    keep.add(line.lower())
    return keep


def main() -> None:
    en: dict[str, str] = {}
    with open("tmp/aligned.tsv", encoding="utf-8", newline="") as h:
        for row in csv.DictReader(h, delimiter="\t", quoting=csv.QUOTE_NONE):
            if row["type"] == "Book" and row["field"] == "text":
                en[row["id"]] = unesc(row["en"])
    keep = keep_set()
    books: dict[str, tuple[str, str]] = {}
    for f in sorted(glob.glob("src/*/*_Book.json")):
        for r in json.load(open(f, encoding="utf-8")):
            if r.get("type") == "Book":
                books[r["id"].lower()] = (r["id"], r.get("text") or "")
    for label, exact in (("340 (exact-case lookup)", True), ("corrected", False)):
        pop: list[int] = []
        for low, (rid, es) in books.items():
            if f"book:{low}" in keep:
                continue
            text = en.get(rid if exact else low, "")
            if not text.strip() or not es.strip():
                continue
            pop.append(words(text))
        ten = [w for w in pop if w >= 10]
        bands = [[w for w in ten if lo <= w < hi] for lo, hi in BANDS]
        print(f"{label}: {len(pop)} books with text, {len(ten)} of 10+ words; bands "
              + " / ".join(f"{len(b)} ({sum(b):,} w)" for b in bands))


if __name__ == "__main__":
    main()
