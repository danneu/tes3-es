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
4. The linkmap text in `linkmap/ORCHESTRATOR-todo.md` section 2: the
   `just linkmap` line in the command list and the paragraph on `linkmap`
   as the link gate. The README does not mention linkmap at all yet.
5. TOOLING 323 (4): `just lint` runs `linkmap`, not `topic-graph`. Fix
   "`links` and `topic-graph` are both run by `just lint`" (neither is),
   "Both counts must be 0 (TOOLING 167)" in the `topic-graph` paragraph, and
   "(in `just lint`)" in the two keep-file table rows.
6. The exception-file paragraph ("Every checker that accepts a reviewed
   finding keeps its exceptions in a file ...") says a row that excuses
   nothing is printed as stale. No checker does that for the two frozen
   keep files any more; `keep-freeze` reads them for added and uncarried
   rows instead (TOOLING 324).
7. A172 (draft TOOLING 326): the `ctx` paragraph ends "and `protect`: the
   topic ids and cell names in the Spanish, which a rewrite must keep
   verbatim". Replace that clause with: "`links` for a Topic, Greeting or
   Persuasion line (its declared rows in `linkmap/links.tsv`, the same
   object `batch-extract` gives it), and `protect`: the cell names, plus the
   topic ids for any other text, which a rewrite must keep verbatim".
8. TOOLING 327: after item 3's paragraph (the one that starts
   "`batch-extract` turns a variety-style report"), add:

> Each DialogueInfo item also carries `context`, what `just ctx` shows beyond those fields: the speaker line, the decoded filters, the result script, the previous and next line of the topic, candidate English lines when the English is missing, and the names of the journals the filters name. Each named journal is written once, whole, to `<batch>.journals.json` beside the batch file and each chunk. Books get no `context`, since their text is already whole. `--no-context` leaves it out, and `batch-apply` never reads it.

   In the workflow paragraph, after "against a brief (`scratch/*-brief.md`)",
   add "reading each item's `context` and journals file instead of running
   `just ctx`".
9. TOOLING 328: in the `lint` paragraph, replace "Matching is whole-word,
   case- and accent-folded, and only a term's listed forms are enforced:
   contextual qualifications stay human-only and overlapping concepts
   produce explicit non-enforcement rather than a guess (TODO item 2 owns
   that)." with:

> Matching is whole-word, case- and accent-folded, and only a term's listed forms are enforced; overlapping concepts produce explicit non-enforcement rather than a guess. A term may name the English senses it does not cover: `matching.excluded_english` lists regexes, case-sensitive unless they say `(?i)`, whose matches are blanked before the term's forms match, and `matching.names_only` enforces the term in name fields only. Neither applies to a name field, and a rule that excuses nothing is reported stale like an exception (TOOLING 328). Prefer a rule to a run of record exceptions when one English phrase or spelling names the other sense.

   In the exception-file paragraph, after "plus the `exceptions` arrays
   inside `terms/<layer>/collection.json` that `lint` reads", add "and
   the sense rules beside them".
