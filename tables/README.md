# tables

Load-bearing data tables read by scripts (moved out of `scratch/`, which is
throwaway notes only).

- `proper-nouns.tsv` -- words and phrases that keep their capital; read by
  `scripts/sentence_case.py`.
- `case-exceptions.tsv` -- casing exceptions and whole-record skips; read by
  `scripts/sentence_case.py` (the `gmst` rows record the DECISIONS 184 keeps;
  their script, `gmst_case.py`, was retired 2026-09-23).
- `prose-plan.tsv` -- the pass-6 unit partition; read by
  `scripts/pass6/make_units.sh` and `scripts/pass6/make_book_units.sh`.
- `book-sections.tsv` -- the section-heading ruling table of the pass-6 book
  heading sweep (its script was retired, TOOLING 213).
