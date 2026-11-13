"""Core's aligned outputs before and after the C1 revert, as line multisets.

The evidence of plan/261112-2155/I3 (research/2/F13): the aligned table
loses only its Region and cell-setting rows, and its ids, sources,
candidates and coverage are unchanged. Copy `tmp/core/aligned*.tsv` and
`tmp/core/coverage.tsv` aside before the change, run `just align` after
it, then:

    python3 align_cmp.py <before dir> tmp/core

Prints each file's line counts and the lines gone and new. Read-only.
"""
from __future__ import annotations

import collections
import sys
from pathlib import Path

before, after = Path(sys.argv[1]), Path(sys.argv[2])
for name in ("aligned.tsv", "aligned.ids.tsv", "aligned.sources.tsv", "aligned.candidates.tsv",
             "aligned.coverage.tsv", "coverage.tsv"):
    a = (before / name).read_text(encoding="utf-8").splitlines()
    b = (after / name).read_text(encoding="utf-8").splitlines()
    if name == "aligned.candidates.tsv":  # each row carries the table's sha
        a = ["\t".join(line.split("\t")[:-1]) for line in a]
        b = ["\t".join(line.split("\t")[:-1]) for line in b]
    ca, cb = collections.Counter(a), collections.Counter(b)
    gone, new = ca - cb, cb - ca
    print(f"{name}: {len(a)} -> {len(b)}; {sum(gone.values())} gone, {sum(new.values())} new")
    for line in sorted(gone.elements()):
        print("   -", line[:160])
    for line in sorted(new.elements()):
        print("   +", line[:160])
