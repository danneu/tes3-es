# Topic-graph check brief (2026-09-10)

Goal: a check that the Spanish dialogue's hyperlink graph equals the
English one: every topic the engine links in an English line is linked in
the Spanish line (no missing link), and nothing is linked in Spanish that is
not linked in English (no stray link). Today `just links` covers one cause
of missing links (inverted marks) and `just topic-collisions` covers stray
links only for single-word ids hunspell knows, under nix. The new check
covers both directions for every topic and needs no hunspell.

## Script: scripts/topic_graph.py

Inputs: tmp/aligned.tsv (see scripts/aligned.py read_aligned; Dialogue rows
give the English id -> Spanish id mapping, DialogueInfo rows give text
pairs with topic and speaker filters), src/*/ trees for the Spanish
Dialogue and DialogueInfo records, tmp/en/*.json for the English ones (the
way scripts/topic_collisions.py loads them).

For every DialogueInfo line that has both texts:

- English links: run the engine walk (scripts/protect.py: trie_matches,
  resolve_overlaps, whole_word_only, as scripts/link_marks.py uses them)
  over the English text with the English Topic ids, keeping a topic only
  when the line's speaker filters are compatible with at least one response
  of that topic (reuse the compatibility rule from topic_collisions.py,
  factored into a shared helper if that is cleaner). A Topic response that
  echoes its own topic is not a link.
- Spanish links: the same walk over the Spanish text with the Spanish ids.
- Map Spanish ids to English ids through the Dialogue rows and diff:
  missing = English minus Spanish, stray = Spanish minus English.

Read TOOLING 142 and the docstrings of link_marks.py and
topic_collisions.py first, and cite the OpenMW source in your docstring the
way link_marks.py does (references/openmw is checked out; run `just
fetch-references` if it is empty).

Output: tmp/topic-graph.tsv with columns
    kind (missing|stray), topic_en, topic_es, type, id, dialogue_type,
    speaker, en, es
escaped like aligned.tsv. Summary on stderr in the link_marks.py style
("topic-graph: N missing, M stray (K kept) -> <out>"), stdout empty so
`just lint --json` stays JSON. Exit code 0; the counts are the report.

Exceptions: topic-collisions-ok.tsv (existing: topic_es, id, note) for stray
rows, and a new topic-graph-keep.tsv at the root (topic_en, id, note) for
missing rows the owner accepts (the English over-links: the "bounty"
topic's unfiltered responses make every "bounty hunter" line link in
English). Count stale exceptions on stderr like link_marks.py does. Do not
edit either exceptions file's rows; the orchestrator fills them from the
DECISIONS 163 report.

Performance: aligned.tsv has ~45k rows; the walk over ~15k dialogue lines
with ~1.5k topic ids must finish in well under a minute (build one trie per
language, once). Typed Python, argparse, the module layout of link_marks.py.

## Tests

tests/test_topic_graph.py, behavioral: a missing link, a stray link, a
self-echo that is not a link, a filter-incompatible speaker that is not a
link, an exception that silences a row, a stale exception counted. Build
tiny in-memory records rather than reading src/. Run
`python3 -m unittest discover -s tests` and keep it green (188 tests today
plus yours).

## Report

Run the script on the real tree and write tmp/triage/topic-graph-report.md:
the missing and stray totals, the top 20 topics on each side with counts,
how the stray total compares with `just topic-collisions` (it should be a
superset), and anything in the missing list that looks like a checker bug
rather than a translation gap (say which, with ids). Do not fix
translations; do not edit src/, terms/, justfile, README.md, TOOLING.md,
STATUS.md, DECISIONS.md, or the exceptions files. Never git add or commit.
Do not touch scripts/spell.py, scripts/spell_seed.py, tests/test_spell_batch.py.
