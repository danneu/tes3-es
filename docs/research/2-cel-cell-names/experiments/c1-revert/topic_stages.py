"""Which pairing stage makes each heuristic topic guess, and whether the
registry agrees (research/2 F13, the `topics` warnings after C1).

Runs `tools/tree/align.py#pair_topics` the way
`tools/links/topics.py#heuristic_warnings` does (no registry), three times:
stage 3 switched off (`MIN_TOPIC_OVERLAP` infinite), stages 1 to 3, and all
four stages. Each live Spanish Topic with one registry row gets the first
run that pairs it as its stage. The argument is a repository root (this
one, or a copy of an older tree to compare), whose tools and data it uses:

    python3 docs/research/2-cel-cell-names/experiments/c1-revert/topic_stages.py <root> > out.tsv

Prints `master<TAB>topic<TAB>stage<TAB>guess<TAB>registry<TAB>verdict`,
verdict `agree`, `differ` (a warning) or `none` (no guess). Read-only.
"""
from __future__ import annotations

import os
import sys

os.chdir(sys.argv[1])
sys.path.insert(0, os.getcwd())
from tools.layout import tree  # noqa: E402
from tools.links import topics  # noqa: E402
from tools.tree import align  # noqa: E402

layout = tree()
registry = topics.read_registry(str(layout.place(None, "topics")))
en_files, es_files = topics.sides(layout, None)
en_t, en_m, en_r = topics.side(en_files, layout.file_master)
es_t, es_m, es_r = topics.side(es_files, layout.file_master)

keep = align.MIN_TOPIC_OVERLAP
align.MIN_TOPIC_OVERLAP = float("inf")
runs: list[tuple[str, dict[int, int]]] = [("1-2", dict(align.pair_topics(en_t, es_t)))]
align.MIN_TOPIC_OVERLAP = keep
runs.append(("3", dict(align.pair_topics(en_t, es_t))))
runs.append(("4", dict(align.pair_topics(en_t, es_t, None, en_m, es_m, None))))
final = runs[-1][1]

for n, rec in enumerate(es_r):
    if not rec.live or rec.kind != topics.TOPIC or not rec.topic.strip():
        continue
    rows = registry.by_es.get((rec.master, topics.TOPIC, rec.topic.lower()), [])
    if len(rows) != 1:
        continue
    j = final.get(n)
    stage = next((name for name, pairs in runs if n in pairs), "-")
    guess = en_r[j].topic if j is not None else ""
    want = rows[0].topic_en
    verdict = ("none" if not guess.strip() else
               "agree" if guess.lower() == want.lower() else "differ")
    print("\t".join([rec.master, rec.topic, stage, guess, want, verdict]))
