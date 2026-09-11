# tables

Load-bearing data tables read by scripts (moved out of `scratch/`, which is
throwaway notes only).

- `proper-nouns.tsv` -- words and phrases that keep their capital; read by
  `scripts/sentence_case.py`, `scripts/gmst_case.py`, `scripts/ranks.py`,
  `scripts/demonyms.py`, `scripts/dialogue_case.py`, `scripts/book_headings.py`.
- `case-exceptions.tsv` -- casing exceptions and whole-record skips; read by
  `scripts/sentence_case.py`, `scripts/gmst_case.py`, `scripts/ranks.py`.
- `prose-plan.tsv` -- the pass-6 unit partition; read by
  `scripts/pass6/make_units.sh` and `scripts/pass6/make_book_units.sh`.
- `book-sections.tsv` -- the section-heading ruling table; read by
  `scripts/book_sections.py`.
