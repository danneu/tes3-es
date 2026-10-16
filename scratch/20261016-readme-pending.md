# Root README updates waiting on the owner's uncommitted edit

The root README.md holds an uncommitted edit by the owner, so agents leave it
alone. Once that edit is committed or dropped, apply these (STATUS "Waiting on
the owner").

1. TOOLING 323: `just topic-graph` is a diagnostic, not a gate; `linkmap check`
   and `linkmap learnable` are the link gate. Fix the `just topic-graph` line,
   the sentence "now that `topic-graph` gates" (should name `linkmap`), and the
   paragraphs that describe topic-graph as the gate.
2. TOOLING 321, 324: the `topic-graph-keep.tsv` and `topic-collisions-ok.tsv`
   table rows say the files are frozen, enforced by `keep-freeze` (no added
   rows, every row carried in linkmap/links.tsv), read by no gate, and kept
   until the owner approves their deletion.
3. TOOLING 325: replace the paragraph that starts "`batch-extract` turns a
   variety-style report" with:

> `batch-extract` turns a variety-style report into JSON batches: one object per flagged field, with the English, the current Spanish, the flags, the speaker or book, `protect` (cell names, and topic ids for texts the hyperlink manifest does not cover, such as journal entries), `links` for a Topic, Greeting or Persuasion line (its declared rows in `linkmap/links.tsv`: `link` topics that must still link in any wording, `accident` words that may vanish, `en` rows) and `twins` (other entries with identical English and their Spanish). `batch-apply` writes a translated batch back into every plugin copy of each record. It refuses the whole batch if an item drops a `%Placeholder` or a book tag, loses a declared `link`, adds a link that is neither declared nor in the item's `links_new`, or still reads peninsular. It rewrites the touched lines' rows in links.tsv in the same run (`scripts/batch.py` has the checks; TOOLING 325).
