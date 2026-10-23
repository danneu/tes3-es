# Patch for Purists (es): a replacement mod layer

Status: draft, not reviewed (2026-10-23). Nothing in it is applied. The
owner chose the shape and the calls in section 2. It builds on the
Expansion Delay layer (DEC-0479, TOOL-0480,
`docs/plans/20261023-expansion-delay-layer.md`) and replaces the options
of `docs/plans/20261022-pfp-layer-research.md` (A, B, C). That doc keeps
the background counts.

## 1. Problem, outcome, evidence

Problem. Patch for Purists 5.0.7 (PfP) fixes thousands of vanilla
records. The English `Patch for Purists.esm` cannot be combined with
core. Loaded before core, core's renamed-topic stubs erase its lines and
core's records undo its fixes. Loaded after core, its English replaces
core's Spanish.

Outcome. A Spanish `Patch for Purists.esm` that a player loads after core
instead of the English one. It is generated from PfP's records, core's
Spanish and the layer's own Spanish, as the Expansion Delay plugin is.
The player keeps the English download for its meshes and textures.

Evidence (read at 212c4bd4, OpenMW f4bec41 in `references/openmw`; PfP
from `references/pfp`; scratch scripts and data in `tmp/pfp-replace/`):

- E1. PfP has 10,201 records. Run through the current generator
  (`tools/mods/generate.py`), 8,095 pass: 2,449 take all their text from
  core, 1,403 have no visible text, 4,244 need own Spanish. All 221
  scripts, 532 books and 242 NPCs pass.
- E2. 2,106 are refused, by first reason:

  | Reason | Records |
  |---|---|
  | Core splits the line by player or speaker sex | 838 |
  | New INFO (Voice 451, Topic 113, Greeting 79, Journal 44) | 687 |
  | Kind not supported (Cell 344, SoundGen 14, LeveledItem 12, Sound 10, Enchanting 10, GlobalVariable 9, Bodypart 8, PathGrid 2) | 409 |
  | prev_id differs (162 in all; 61 really move) | 126 |
  | Topic core renames differently per master (`business`, `hire guards`) | 20 |
  | Object core does not carry | 16 |
  | New topic (Cursed People, Bal Ur) | 5 |
  | DELETED INFO | 4 |
  | Cell filter with no Spanish value (NotCell "Holamayan") | 1 |

- E3. The pin cannot be written: `tools/mods/source.py#record_key` keys a
  cell by name, so 105 unnamed exteriors share `Cell:` (116 cell and
  path-grid records on 6 keys).
- E4. Translation. Format-only changes: 2,058 rows. Real word changes:
  2,407 rows, 4,987 changed words (Topic 876, Voice 477, Book 315,
  Journal 258, Greeting 105). New INFOs: 695 rows, 7,103 words. New
  topics and `business` lines: 43 rows, 1,325 words. Script and Choice
  literals: 527 rows, about 1,288 real words. Object names: 14. 401 split
  lines change text, so each also needs its female twin's text.
- E5. Engine (`references/openmw` f4bec41):
  - Content files load in `content=` order, unsorted
    (`apps/openmw/mwworld/worldimp.cpp#World::loadContentFiles`). A
    master must load earlier under the same name; its extension, type
    and size are never read
    (`components/esm3/esmreader.cpp#ESMReader::resolveParentFileIndices`).
    So an `.esm` that masters `.esp` files loads.
  - A later CELL merges into the earlier one: name and DATA replaced,
    references appended (`apps/openmw/mwworld/store.cpp#Store<ESM::Cell>::load`).
    A reference matches by RefNum within one cell
    (`components/esm3/loadcell.cpp#adjustRefNum`). A DELETED cell does
    nothing, which is why core deletes references one by one (DEC-0162).
    A path grid is replaced whole.
  - Saves map content files by name only and apply saved reference state
    only when RefNum and base id match
    (`apps/openmw/mwstate/statemanagerimp.cpp#StateManager::buildContentFileIndexMap`).
- E6. Voice. 76 PfP lines play a path with a Spanish clip: 20 keep core's
  text, 32 change words, 3 change format only, 21 are new lines reusing
  a vanilla clip.
- E7. Expansion Delay. Both layers emit 5 records: Npc `louis beauchamp`
  and Solstheim lines 2278720479126556737, 2798917491184915920,
  1169922125955110917, 3095424884419930413. ED's versions already hold
  PfP's change (NoLore), so ED must load after PfP. `tools/layout.py`
  orders mod layers by id, which puts ED first. PfP adds 12 lines to
  `latest rumors` and reorders 3.

## 2. Decisions

- D1. A same-named replacement plugin, as DEC-0479. The English PfP is
  not loaded. Core and DEC-0348 are unchanged, and the vanilla Spanish
  build stays. Rejected: PfP built into core (option C), which drops the
  vanilla build and needs the same engine; an override after the
  English PfP (option B), whose stubs and merges across files the
  replacement avoids.
- D2. The layer's own Spanish is sparse tes3conv records under
  `layers/pfp/plugins/`, in core's shape (ids, text fields, `_note`).
  `just ctx`, `batch-extract`, `batch-apply`, translate-batches and core's
  text gates run on them by layer. Expansion Delay's table moves to the
  same form. Rejected: a TSV text table, which needs its own ctx, batch
  and gate tooling.
- D3. A format-only change (the same words after normalizing spaces and
  punctuation) reuses core's Spanish once a tool confirms it. One Opus
  pass flags the few where PfP's punctuation changes the meaning; those
  become own rows. Rejected: no review (misses meaning fixes); full
  translation (about 2,000 rows of needless work).
- D4. A line with a Spanish clip keeps core's text, which the clip says
  (voice-text). Each gets a note; a fix that matters goes on the
  re-record list. A new PfP line that reuses a vanilla clip takes the
  text of the core line that owns the clip. Rejected: following PfP's
  text, which breaks voice-text until re-recorded.
- D5. PfP's English name fixes (for example "Fadile" to "Fadila") go
  into the layer's own Spanish. Core keeps vanilla's names.
- D6. `layer.toml` gains `draft = true`. A draft layer's checks run and
  print their counts but do not block a commit; `just release` refuses
  it. Removing the flag makes every check gate. Rejected: gating only
  the supported kinds (a partial plugin hides skipped records); a branch
  (core moves under it).
- D7. Mod layers declare their order in `layer.toml` (ED after pfp). No
  layer masters another. The release cfg blocks and LEEMEs give the
  order. Rejected: ED mastering PfP (ED would require PfP); two ED builds.
- D8. OpenMW only: an `.esm` that masters `.esp` files is fine there
  (E5) and the project targets nothing else.

## 3. Invariants

- I1. Every PfP record is emitted, copied through or refused with a
  named reason. Nothing is dropped silently.
- I2. A record's logic is PfP's. Its text is core's, the layer's own, or
  (for text-less records core does not carry) PfP's. esm-reverts proves
  the rest equals PfP after core's renames.
- I3. No English topic id or English name of a renamed cell is live after
  core and the plugin load. A renamed interior's references go onto
  core's Spanish cell, never under its English name.
- I4. A line core splits by sex stays split: both halves carry PfP's
  filters and order, each its own text.
- I5. Every layer text gate that core runs on records also runs on the
  layer's own records.
- I6. `load-order` proves both `core + ED` and `core + PfP + ED` end with
  each layer's records live and no topic order changed against the
  parent.

## 4. Generator extensions, in order

Each comes with its check, or a sharper existing one.

- G0. Pin keys for unnamed exterior cells (by grid) and path grids.
  Check: `mod-source` pins every record on a unique key.
- G1. Copy through text-less records core does not carry. The 16 new
  named objects are emitted once they have own Spanish (P1). Check:
  `mod-coverage` counts them. A string with no own row takes core's
  Spanish while the English matches (TOOL-0481).
- G2. The own-records store of D2, and the format-only rule of D3.
  Check: `mod-coverage` resolves each string to core, own or reused.
- G3. New and moved INFOs: prev_id mapped from the merged English order
  onto core's ids. Check: `load-order` topic order equals the English
  merged order mapped to core.
- G4. Topics core renames per master. Check: `load-order` per master.
- G5. DELETED INFOs and the 2 new topics. Check: `load-order`.
- G6. Sex splits: rebuild both halves from PfP, female text from the
  layer. Check: player-sex and speaker-sex on the layer.
- G7. Cells and path grids: references moved onto core's clones by
  object and position (`tools/checks/check_esm_reverts.py#clone_map`),
  new ones keep PfP's `refr_index`, door destinations renamed. Check:
  cell-parity and a cell model in `tools/mods/merge.py`.
- G8. Declared order between mod layers and the combined `load-order` of
  I6; `layer-clash` keep rows for the 5 shared records.

## 5. Phases

- P0. G0, the pin, the draft flag (D6), G1. The layer exists and builds.
- P1, the slice. Every flat record and script end to end through G2:
  own records, ctx and batches on the layer, one translate-batches run on
  the 14 object names and the script literals.
- P2. Dialogue: G3, G4, G5.
- P3. Sex splits: G6.
- P4. Cells: G7.
- P5. Translation of the rest (E4), the voice rules of D4, G8, the hand
  items, then draft off and the first release.

## 6. Done test

- `just check` gates the layer with every check at 0 and no draft flag.
- In game, with core, PfP (es) and ED (es): no master error; a sample of
  PfP fixes shows in Spanish (a fixed name, a new line, a moved
  reference in a renamed interior, a split line from each sex); no
  English topic in any list; Louis Beauchamp follows ED.

## 7. Hand items (owner, in their phase)

- The 4 split lines with six filters and no slot for PcSex (P3).
- NotCell "Holamayan" in `Morrowind lore` 250417798244615144 (P2).
- Spanish names of the 2 new topics (P2).
- The HR_Shurinbaal 10 Name flag (P2).
- The header author: PfP's author plus " (traducción: danneu)" is 50
  bytes, over the header's 32 (P5).
- The 2 asset collisions, BookArt `MagicStoneMap4.dds` and Textures
  `tx_menubook_next_over.dds` (P5).

## 8. Out of scope

- OOS1. Redistribution rights.
- OOS2. Other mods that master the English PfP; they keep their own
  text.
- OOS3. The corrections plugin (DEC-0477).

## 9. Accepted risks

- AR1. A player who loads ED before PfP loses ED's Louis Beauchamp delay
  without an error (D7). The LEEMEs and cfg blocks state the order.
- AR2. Not verified: whether one RefNum used by both a clone and its
  English stub collides in the engine's reference registry. G7 checks it
  in game before cells ship.
