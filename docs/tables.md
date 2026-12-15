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
- `errata.tsv` -- the errata log (DEC-0431): one
  row per field of a vanilla record the game's own data shows is wrong.
  Each layer's errata is generated after the mod builds, each record's
  rows judged together on its last definition in that layer's chain
  (`tools/build/errata.py`, DEC-0534); the `errata` check (`tools/checks/errata.py`)
  proves each row against the English masters and core. A row whose was
  is null adds a filter in an empty slot, such as a cap on a ladder's mild
  rung (`tools/build/errata.py#empty_slot_problem`).
- `split-topics.tsv` -- a mod layer's destination for each use of a topic
  its parent renames per master, with the English evidence; read by
  `tools/mods/split_topics.py` (TOOL-0646). `rename_topic.py` moves its
  rows.
- `names.tsv` -- a mod layer's Spanish for an object name, once per
  English name and kind (an Npc's by sex), for the names its own entries
  and parent partners leave; read by `tools/mods/names.py` (TOOL-0649).
  `batch apply` writes its rows from `names` items (TOOL-0659). A row whose
  note starts `unseen:` keeps a developer's name no player sees in English
  (TOOL-0661), and the rest of its records' text with it; a script that
  names such a record is pinned in
  `layers/<layer>/keep/unseen-keep.tsv` (TOOL-0663).
- `held-topic-ids.tsv` -- topic ids a release shipped that stay while their
  lines show a new word: shipped id, wanted id, release, note; read by
  `just topics` (`tools/links/topics.py#held_problems`, TOOL-0880).
- `releases.tsv` -- every clean release of every layer: layer, version,
  the content hash of its assembled folder and the commit it was built from;
  core keeps it for the whole tree. Written only by `just release`
  (`tools/build/release.py`, TOOL-0532); commit each new row.
