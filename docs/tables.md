# tables

Load-bearing data tables read by scripts (moved out of `scratch/`, which is
throwaway notes only). The tables live in a layer's `tables/` folder,
`layers/core/tables/` for the root layer.

- `proper-nouns.tsv` -- words and phrases that keep their capital; read by
  `tools/edit/sentence_case.py`.
- `case-exceptions.tsv` -- casing exceptions and whole-record skips; read by
  `tools/edit/sentence_case.py` (the `gmst` rows record the DEC-0184 keeps;
  their script, `gmst_case.py`, was retired 2026-09-23).
- `prose-plan.tsv` -- the pass-6 unit partition; read by
  `tools/runs/make_units.sh` and `tools/runs/make_book_units.sh`.
- `book-sections.tsv` -- the section-heading ruling table of the pass-6 book
  heading sweep (its script was retired 2026-09-11).
- `font-coverage.txt` -- the code points the default font's cmap maps, with
  the .ttf's sha256; written by `tools/build/font.py` (`just font`), read by
  `tools/checks/glyphs.py`. Do not edit it by hand.
- `corrections.tsv` -- the base-game corrections log (DEC-0431): one
  row per field of a vanilla record the game's own data shows is wrong.
  The corrections plugin is generated from core's records and the rows on
  records no mod layer defines, after the mod builds
  (`tools/build/corrections.py`, DEC-0530); the `corrections` check
  (`tools/checks/corrections.py`) proves each row against the English
  masters and core. A row whose was is null adds a filter in an empty slot,
  such as a cap on a ladder's mild rung
  (`tools/build/corrections.py#empty_slot_problem`).
- `corrections-duplicates.tsv` -- the records the corrections plugin carries
  although a mod layer defines them too, each with its reason (DEC-0530);
  empty until the owner rules what a duplicate may be.
- `releases.tsv` -- every clean release of every layer: layer, version,
  the content hash of its assembled folder and the commit it was built from;
  core keeps it for the whole tree. Written only by `just release`
  (`tools/build/release.py`, TOOL-0532); commit each new row.
