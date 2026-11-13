# F4 inventory: what renamed cells cost today

Support file for [findings.md](findings.md) F4. Taken on 2026-11-12 at
tes3-es d42c99ac, with `layers/core/plugins/` clean and the English dumps
in `tmp/en/` (from `just align`). Every number names the script or
command that produced it; the scripts are described in "Reproduction"
at the end, since they ran from the session's scratchpad.

## 1. Counts per plugin (core layer)

From `f4_counts.py` unless the row says otherwise.

| | Morrowind (es) | Tribunal (es) | Bloodmoon (es) | Total |
| --- | ---: | ---: | ---: | ---: |
| Cell records | 2382 | 206 | 232 | 2820 |
| Interior records, live | 1039 | 98 | 100 | 1237 |
| Interior records, DELETED (English name) | 1021 | 94 | 85 | 1200 |
| Spanish clones, first declaration | 1021 | 92 | 83 | 1196 |
| Stubs (a clone an earlier core plugin declares, the clone rule) | 0 | 2 | 2 | 4 |
| Live interiors with an English name | 18 | 4 | 15 | 37 |
| References in the clones (all `mast_index` 0, the plugin's own) | 147,198 | 14,656 | 10,921 | 172,775 |
| Deleted references in the DELETED records | 147,198 | 14,656 | 10,921 | 172,775 |
| Exterior records (overrides) | 322 | 14 | 47 | 383 |
| Exterior overrides that carry a door reference | 317 | 0 | 38 | 355 |
| Door references in exterior overrides (of all refs) | 996 of 1001 | 0 of 0 | 83 of 84 | 1079 of 1085 |
| Exterior records whose name is translated | 30 | 0 | 19 | 49 |
| Distinct English exterior names translated | 26 | 0 | 12 | 38 |
| Exterior records whose name is kept (explicit override) | 72 | 0 | 0 | 72 |
| Interior path grids under a Spanish name | 948 | 87 | 76 | 1111 |
| Region records, name translated | 9 | 1 | 6 | 16 |
| `sDefaultCellname` | "Tierra salvaje" | - | - | 1 |

Notes:

- The 1200 DELETED records cover 1196 distinct names. Three names are
  DELETED in more than one plugin: "Dagoth Ur, Facility Cavern",
  "Ebonheart, Grand Council Chambers" and "toddtest"; their clones are
  the four stubs (one-off `python3 -c` count over every `*_Cell/*.json`).
- `python3 -m tools.checks.check_cell_stubs` prints
  `cell-stubs: 0 missing, 0 orphan`.
- The English-named live interiors: in Morrowind (es), 18 door retargets
  (27 references, all doors: Ainab, Ashinabi, Corprusarium and so on);
  in Tribunal (es), 2 door retargets ("Mournhold, Plaza Brindisi Dorom",
  "Norenen-dur") and 2 records with no reference ("Sotha Sil,",
  "Mournhold"); in Bloodmoon (es), 15 records with no reference
  ("Solstheim, Fjell", "Draugr Test" and so on). Tribunal's 14 exterior
  overrides carry no name and no reference. The clone rule kept these "empty
  header overrides" as unverifiable; nothing shows they exist for the
  renames.
- No cell file carries a `"_note"` key (`rg -c '"_note"'` over the three
  `*_Cell` folders finds none), so deleting cell files loses no note.
- The English masters hold 1328 interior names (folded), 1559 exterior
  grids, 126 named grids and 95 distinct named-exterior names; 16
  regions; `sDefaultCellname` "Wilderness".
- `python3 -m tools.checks.check_esm_reverts` (core) reports
  `excused: cell-rename 1354 (DEV-CORE-4)`. 1200 of these are the DELETED
  Cell records (`check_cells` counts each); the other 154 are mapped
  renames of travel, AI and exact-cell script arguments (inferred by
  subtraction, not counted apart).

### Interiors that keep their English name

132 of the 1328 English interiors have no DELETED record and no clone.
They are bare proper nouns (DEC-0187): Abanabi, Ashmelech, Corprusarium,
"Gnisis, Arvs-Drelen" and so on, plus test cells ("Draugr Test").

### Mod layers

No mod layer tracks Cell records: `find layers -maxdepth 3` lists no Cell
file under any mod layer's `plugins/`. The build generates a mod's cells
from its pinned source (`mods/cells.py`, `World.cell`; deleted at C2). The sources
(`f4_mods.py`, through `tools/mods/source.py#load`):

| Layer | Vanilla interiors edited | New interiors | Named exteriors | Unnamed exteriors | Path grids | Info speaker_cell | Info Cell/NotCell |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| pfp | 202 | 0 | 37 | 105 | 2 | 825 | 81 |
| firemoth | 1 | 10 | 2 (grids the masters lack) | 26 | 17 | 0 | 0 |
| bcsounds | 2 | 0 | 10 | 61 | 0 | 0 | 0 |
| lefemmarmor | 5 | 0 | 2 | 0 | 0 | 0 | 0 |
| ebqartifact | 4 | 0 | 0 | 1 | 0 | 3 | 0 |
| adamantiumarmor | 3 | 0 | 1 | 0 | 0 | 0 | 0 |
| areaeffectarrows | 3 | 1 | 0 | 0 | 1 | 0 | 0 |
| entertainers | 3 | 0 | 0 | 0 | 0 | 4 | 0 |
| masterindex | 3 | 0 | 0 | 0 | 0 | 1 | 0 |
| expansion-delay | 0 | 0 | 0 | 0 | 0 | 0 | 7 |

- Firemoth's cells.tsv named the 10 new Firemoth interiors and
  AreaEffectArrows' the one new Vivec shop. They were the only tracked
  English -> Spanish cell rows in the tree; at roadmap C2 they became
  each layer's `cell-names` table (TOOL-0635).
- Firemoth's store translated the mod's region "firemoth region" to
  "Región de Firemoth" in its `Region.json`, deleted at roadmap C1
  (DEC-0634); git keeps it.
- DEV-PFP-16 states what PfP's overlay writes because of the renames: 169
  English interiors core deletes, each with its header again, and 695
  reference deletes.

## 2. The English -> Spanish name table

Where it lives today: nowhere as a table. Core's map is implicit in the
records: a clone's name beside a DELETED English record, an exterior's
name per grid, a Region's `name`, and the `sDefaultCellname` GameSetting.
Three tools derive it, each its own way:

- `checks/cell_parity.py#pair_cells`: exteriors by grid, interiors
  by shared references (object id and rounded position).
- `tools/checks/check_esm_reverts.py#clone_map`: interiors by the clone
  with the most shared (object, position) pairs.
- `tools/mods/renames.py#Maps` reads `pair_cells` (`cover`,
  `cell_pairs`, `exact_cell`) and `mods/cells.py` (`World.clones`)
  reads `clone_map`.

`edit/rename_cell.py --map` reads a `old<TAB>new` file, but no such
file is tracked. The `cell_parity.py` docstring rejects a committed table
on purpose: "the doors and references already say it, and a table would
drift".

Can a complete table be produced mechanically today? Yes, but for two
rows:

- `f4_map.py` runs `pair_cells` over the three English dumps and the
  three core plugins and writes 1249 rows that differ from their key:
  1194 interiors, 38 named exteriors, 16 regions and the default name.
  189 keys keep their English form and need no row (132 interiors, 57
  named-exterior names).
- `f4_crosscheck.py`: `clone_map` gives the same 1194 interior pairs,
  all 1194 equal. Pairing by door: 843 English interiors have a door the
  plugins override under its vanilla RefNum, and all 843 agree. No
  English name's doors point to two Spanish names.
- Two renamed interiors pair by no method: "Vor Lair, Interior" and "Vor
  Lair, Chambers of Alta Vor" (Bloodmoon). Their English records hold no
  reference and no door anywhere leads to them (`rg -c "Vor Lair"
  tmp/en/Bloodmoon.json` finds only the two cell records; `rg -c
  "Guarida Vor"` finds only the two clones). Their clones are "Guarida
  Vor, Interior" and "Guarida Vor, Cámaras de Alta Vor". They need two
  rows written by hand.
- The keys are exact: `f4_map.py` takes the English spelling from the
  masters. No core record spells an English interior name with other
  capitals than its master (one-off `python3 -c` over every `*_Cell`
  file: 0), and no row of the derived table differs from its key only
  by case (0), so no exterior override changes only the capitals.

## 3. Key collisions for a `.cel` file

From `f4_map.py` (core) and two one-off `python3 -c` checks (mod sources):

- No English key needs two Spanish names: every grid of a named exterior
  that a core plugin translates gets the same Spanish name, and no
  interior name, exterior name, region name or default name is used by
  two kinds.
- No two keys differ only by case, among the masters and across them
  (0 English interior names with more than one spelling).
- No Spanish name is shown for two English keys.
- 189 keys map to themselves (no row needed).
- Mod sources: no mod cell spells a master's interior or named exterior
  with other capitals, and no mod empties the name of a master's named
  grid. OpenMW keeps the last loaded record's `mName`
  (`references/openmw` f4bec41,
  `apps/openmw/mwworld/store.cpp#Store<ESM::Cell>::load`), so a later
  file that changed only the capitals would change the key and miss the
  row; none of the pinned mods does.
- Firemoth's two named exteriors sit on grids the masters lack; their
  names are the mod's and need a row only if the owner translates them.

## 4. What needs the cell id itself to be Spanish

Nothing found blocks the migration. Each surface, with its evidence:

| Surface | What reads the Spanish id today | Under `.cel` |
| --- | --- | --- |
| `%cell` text define | `rg -a -i -c "[%^]cell\b"` over `references/mods` and `tmp/en` finds none; F1 found none in core | Not used |
| Console (`coc`), console messages | Take the record name (F1) | Take English; DEV-CORE-4's cost line ("console commands take the Spanish names") flips |
| Region names as cell values | `World::getCellName` returns the region name for an unnamed exterior (`apps/openmw/mwworld/worldimp.cpp`); `GetPCCell` and the dialogue Cell filter read it (`mwscript/cellextensions.cpp`, `mwdialogue/filter.cpp`); `WorldModel::findCell` resolves `PositionCell` by it (`mwworld/worldmodel.cpp`) | Two working options, below |
| `sDefaultCellname` | Same three paths, for an unnamed exterior with no region | Same two options |
| `sStartCell` GameSetting | Holds "Caverna del Encarnado" (`case-exceptions.tsv` row `^sStartCell(Error)?$`) | `rg -n sStartCell references/openmw/apps references/openmw/components` finds it only in `apps/opencs/model/world/defaultgmsts.cpp`: OpenMW never reads it |
| Shop signs | `tools/edit/sentence_case.py#sign_names` derives sign names from live Cell records (DEC-0333) | Can read the table's Spanish names instead |
| Prose, topic ids, book titles naming a place (DEC-0014) | Text, not ids | Unchanged; the tools that compare them with cell names read the table (section 5, "readers") |
| Errata Cell rows | 4 rows of `layers/core/tables/errata.tsv` name "Suran, Mercado de Esclavos de Suran" and `references[54811]` etc., the clone's own `refr_index` (`mast_index` 0); Morrowind.esm's doors there are 351918-351920 and 352003 | Rows rekey to the English name and the master's RefNum; `tools/build/errata.py#find_cells` must find the master's reference, not core's |
| Lua mods reading `cell.name` | Unknown mods | Show English (README open question) |

The two options for regions and the default name:

- A. Keep them translated in the records. Display needs no row. The five
  vanilla cell values that name them stay Spanish (3 `speaker_cell`,
  among them "Tierra salvaje" and "Región de la Costa Amarga"; 2
  `PositionCell` in `ColonyReportTimer`, "Solstheim, Bosque Hirstaang"
  and "Solstheim, Planicies Isinfier"), and an English mod that names a
  region or "Wilderness" in a filter or `PositionCell` misses it.
- B. Revert them to English and add 17 rows (16 regions, the default),
  plus Firemoth's region in its layer. Every cell value then equals its
  master, as H4 wants. Whether any interface shows a region name outside
  the `#{sCell=...}` tag is not checked; T1 can show it.

## 5. Inventory of what exists because cells are renamed

Verdicts: DELETE, SHRINK (what remains), KEEP (why), REWIRE (keeps its
job but must read the name from the table before the records revert).
"Used by" names the importers a DELETE must leave working (`rg` over
`tools` and `tests` for each module's attributes).

### Tools and checks

| Path | What it does | Verdict | Used by |
| --- | --- | --- | --- |
| `edit/rename_cell.py` | Renames a cell and every reference to it; `--repair`; moves keep rows (`KEEP_CELLS`) | DELETE (done at D1); a rename becomes a table row edit | `rename_topic.py` (`dump`, `move_file`), `cell_refs.py` (`load_corpus`): move those helpers first |
| `checks/check_cell_stubs.py` (`just cell-stubs`) | Gate: DELETED interiors delete every vanilla RefNum (the clone rule) | DELETE (done at D1): no DELETED cell is left | runner, justfile |
| `checks/cell_refs.py` (`just cell-refs`) | Every filter or script cell value names a live cell, English records left running included | DELETE (done at D1), replaced by esm-reverts comparing every cell value with its master (below) | `check_esm_reverts` (`FUNC_RE`, `code_part`, `PREFIX_FUNCS`), `cell_parity` (`Names`, `refs`, `interior`), `generate.py` (`FUNC_RE`, `code_part`, `script_refs`, `ARG_RE`): move the script parsing first |
| `checks/cell_parity.py` (`just cell-parity`, core and each mod layer) | A Spanish cell value covers the cells its English covers | DELETE (done at D1), replaced by esm-reverts as above | `check_esm_reverts` (`refit_keys`), `renames.py` (`World`, `pair_cells`, `Cover`), `rename_topic.py` (`check_masters`): move `refit_keys` and `check_masters` first |
| `tools/checks/check_esm_reverts.py` | Non-text values equal the masters | SHRINK and GROW. Goes: `clone_map`, `clone_refs`, `pair_clone_refs`, `cell_pairs`, the clone comparison in `check_cells`, the travel/AI clone excuse, the `cell-rename` and `clone-ref` categories in `DEVS`. Grows: today it skips `speaker_cell` (not in `INFO_IDS`), drops Cell/NotCell filters (`norm_filters`) and leaves GetPCCell/ShowMap literals to cell-parity (TOOL-0478); comparing those with the master is what replaces cell-parity and cell-refs | `cells.py` (`clone_map`, `clone_refs`) |
| `mods/cells.py` | Writes a mod's cells onto core's clones; reads `cells.tsv` (`read_own`) | DELETE but `read_own`, which moves to the `.cel` builder (done at C2) | `generate.py`, `renames.py`, `overlay.py` (`own_keys`), `load_order.py`, `check_esm_reverts.py` |
| `tools/mods/renames.py#Maps` cell part | `cover`, `parent_world`, `world`, `cell_pairs`, `cell`, `cell_within`, `exact_cell` | SHRINK: the cell part goes; topics, infos and literals stay | `generate.py`, `load_order.py`, `check_esm_reverts.py` |
| `tools/mods/generate.py` | Maps cell filters, cell arguments (`hidden_ids`), cell and path grid keys and records through core's renames | SHRINK: the cell mapping goes; mod cell records ship as the mod writes them | - |
| `tools/mods/overlay.py` | Empties English interiors core renames and the mod's own renamed interiors | SHRINK: the cell deletes go (DEV-PFP-16's 169 cells and 695 reference deletes) | - |
| `tools/mods/overrides.py` `cell <slot> <value>` change | Writes a Spanish cell value narrower than the English (TOOL-0490) | DELETE: its one row (PfP's Holamayan deviation) exists because no Spanish value covered both Holamayan cells | - |
| `tools/checks/load_order.py#world_problems` | Mod cells live under the parent's name; no renamed English interior holds a reference | SHRINK: the renamed-interior half goes; the RefNum-in-two-cells test stays | - |
| `tools/build/errata.py#find_cells`, `#plan_ref` | A Cell row's reference is read from core's interior | REWIRE: read the master's reference under the English name | - |
| `tools/checks/spell.py#record_texts` | Yields Cell names as visible text; feeds spell, `variety.py`, `typography.py`, `edit/replace.py`, `edit/batch.py`, `runs/spell_batch.py` | REWIRE: yield the table's Spanish names, or these checks silently stop seeing them | - |
| `tools/edit/sentence_case.py#sign_names` | Sign names from live Cell names (DEC-0333) | REWIRE | - |
| `tools/tree/protect.py` (batch and `just ctx` protect lists) | Place names a writer must keep verbatim, from Cell records | REWIRE | `batch.py`, `ctx.py` |
| `tools/checks/name_forms.py` | Spellings of names, cell names whole and by word | REWIRE | - |
| `tools/terms/glossary.py` | Cell names among the master texts | REWIRE | - |
| `tools/edit/changed.py` (TOOL-0549) | Lists changed interior cell names | REWIRE: diff the table | - |
| `tools/build/bookart.py#place_names` | Place names from cell file heads and Region names | REWIRE | - |
| `tools/tree/reasons.py` (`SPACE_TYPES` lists `Cell`) | Not read further | Unverified: may be a ninth reader |
| `tools/checks/speaker_sex.py#place` | Places NPCs by the Spanish cells, else the masters' (`place_from_masters`) | KEEP: with no clones, NPCs fall back to the masters' English cells, which the English filters match; confirm by running the check on the slice | - |
| `tools/tree/align.py#entry_shape`, `#cell_blind`; `tools/checks/dupes.py`; `tools/checks/layer_clash.py#split_logic`; `tools/links/topic_collisions.py`, `topic_graph.py` | Ignore cell names because they are translated | KEEP: still correct; could compare cells later, but changing `align` moves the whole alignment (its own comment) | - |
| `tools/links/linkmap.py` (`SPEAKER`) | Compares a mod line's speaker filters with the parent's, both Spanish | KEEP: both sides turn English together | - |
| `tools/checks/coverage.py` | Says cell names are paired by `rename_cell.py` (comment only) | KEEP, fix the comment | - |
| `tools/voice/*` | `rg -n -i "\bcells?\b|rename_cell|cell_name|speaker_cell" tools/voice` finds only TSV table cells; "clone" there means voice cloning (TOOL-0509) | KEEP: no voice path or key holds a cell name; a clip key is the sound path (`tools/mods/renames.py#clip_key`) | - |
| `tools/build/release.py`, `tools/mods/release.py`, `tools/build/publish.py` | No cell logic; publish's "clone" is a git clone | KEEP; release grows to ship `.cel` beside `.top` (`release.py` copies `<plugin>.top`) | - |
| `tools/links/phrase_forms.py` | Builds `.top` files from one table | KEEP: the model for the `.cel` builder | - |
| `tools/checks/runner.py` | Registers `cell-refs`, `cell-parity`, `cell-stubs` (core) and `cell-parity` (mod layers) | SHRINK: drop the three | - |
| `justfile` targets `cell-refs`, `cell-parity`, `cell-stubs`, `_cell-stubs` | Run the checks above | DELETE; `build` grows a `.cel` step beside phrase-forms | - |

### Keep files and tables

| Path | Rows | Verdict |
| --- | ---: | --- |
| `keep/cell-refs-keep.tsv` | 2 (`Todd's Interior Wonderland`, dead in English too; `dbattackScriptOLD`, an English Tribunal script no plugin overrides) | DELETE (done at D1) with the check: the first is vanilla's own dead value, and the second names "Seyda Neen, Census and Excise Office", which exists again once the English cell stays live |
| `keep/cell-parity-keep.tsv` | 0 | DELETE (done at D1) |
| PfP's `cell-parity-keep.tsv` | 1 (PfP's Holamayan deviation) | DELETE (done at C2) |
| `layers/pfp/overrides.tsv` row `cell 5 Monasterio Holamayan` | 1 | DELETE: the English NotCell "Holamayan" covers what it covers in English |
| `layers/core/keep/esm-drift-keep.tsv` header | mentions renamed cells | SHRINK the comment |
| `layers/core/tables/errata.tsv` Cell rows | 4 | KEEP, rekeyed (section 4) |
| `layers/core/tables/case-exceptions.tsv` | policy "Cell names ... only through rename_cell.py", policy "Shop and tavern signs", `gmst ^sStartCell(Error)?$`, `name` rows for signs | SHRINK the cell-name policy wording; KEEP the sign rows; `sStartCell` is the owner's call (OpenMW never reads it) |
| Firemoth's and AreaEffectArrows' `cells.tsv` | 10, 1 | KEEP, repurposed (done at C2, TOOL-0635): each is its layer's `cell-names` table, the source of its overlay's `.cel` |
| Core's `.cel` source table | does not exist | NEW: 1249 rows from `f4_map.py` plus the 2 Vor Lair rows (fewer under region option A) |

### Tests

| Path | Verdict |
| --- | --- |
| `test_rename_cell.py` | DELETE (done at D1; keep tests of `dump`/`move_file` wherever they move) |
| `test_check_cell_stubs.py` | DELETE (done at D1) |
| `test_cell_refs.py` | DELETE (done at D1; move script-parsing tests with the helpers) |
| `test_cell_parity.py` (26 tests) | DELETE (done at D1; move `refit_keys` tests) |
| `tests/test_mod_cells.py` (28 tests) | SHRINK: the clone and rename cases go; merge and load-order cases stay |
| `tests/test_check_esm_reverts.py` | SHRINK: `clone_map` and `cell_pairs` cases go; add cases for the new cell-value comparison |
| `tests/test_checks.py` | SHRINK: `test_cell_parity_problems_and_stale_rows_block`, `test_cell_stubs_metric_parses_json_receipt`, `test_cell_stubs_is_a_structural_gate` go |
| `tests/test_mod_clips.py`, `tests/test_publish.py`, `tests/test_voice_*` | KEEP: their "clone" hits are voice cloning and git clones |

### Decision, tooling and deviation entries

| Entry | Verdict |
| --- | --- |
| The clone rule (renamed interior = clone + DELETED by RefNum) | DELETE; a new entry states the `.cel` rule (done at C1, DEC-0634) |
| DEC-0351(1) (clone compared as the union of every plugin's record) | SHRINK: (1) goes, (2) and (3) stay |
| DEC-0236 (a cell id keeps the English prefix coverage) | SHRINK: the coverage reason and `cell-parity` go, since filters stay English; the naming pattern (", <Parte>", colons) is the owner's call |
| DEC-0014 (a place is named by its cell label; fix a label with `rename_cell.py`) | SHRINK: the fix becomes a table row edit |
| DEC-0333, DEC-0187, DEC-0129, DEC-0073, DEC-0384 | KEEP: naming rules that apply to the table's Spanish names |
| DEC-0184 (`sStartCell` verbatim, `sDefaultCellname` "Tierra salvaje") | KEEP or SHRINK by the region option and the `sStartCell` call |
| DEC-0479 (ids, topics and cells mapped through core's renames) | SHRINK: cells drop out |
| DEC-0626 (errata Cell row names the interior as core spells it) | SHRINK: as the master spells it, by the master's RefNum |
| TOOL-0358 (parity via `check_cell_stubs.py`) | SHRINK |
| TOOL-0370 (names a `.cel` companion by the plugin stem) | KEEP |
| TOOL-0478 (mapped cell renames pass esm-reverts; GetPCCell/ShowMap are cell-parity's) | SHRINK and amend: esm-reverts compares every cell value |
| TOOL-0480, TOOL-0486 (cell-parity in the mod set and keep notes) | SHRINK |
| The entry for mod cells on the parent's renamed cells | DELETE (done at C2) |
| TOOL-0490 (the `cell` override change) | SHRINK: that part goes |
| TOOL-0498(1) (bare renamed cell in a mod script) | SHRINK: topics only |
| TOOL-0502 (`rename_cell` keep rows and case-only change) | SHRINK: the `rename_cell` half goes |
| TOOL-0549 (`just changed` lists interior cell names) | SHRINK: list table row changes |
| TOOL-0584 (mentions a DELETED cell) | KEEP; reread when slicing |
| TOOL-0614 | KEEP |
| The `cells.tsv` entry (a mod's new interiors named as a second cell) | REPLACED by TOOL-0635 at C2 |
| TOOL-0627 (errata judges a cell reference) | SHRINK: English name, master RefNum |
| DEV-CORE-4 | DELETE; what ships beside the records (`.cel`) is listed as `.top` is under DEV-CORE-14 and esm-reverts' `NOT_READ` |
| DEV-CORE-2 (bytecode; "renamed cell and topic ids") | SHRINK: topics only |
| DEV-CORE-19 (a mod layer takes core's renames) | SHRINK: topics only (done at C2) |
| DEV-PFP-6 | SHRINK: topics only |
| PfP's references on core's clone | DELETE (done at C1) |
| PfP's one NotCell naming the monastery alone | DELETE (done at C1) |
| DEV-PFP-16 (overlay deletes) | SHRINK: the 169 cells and 695 reference deletes go |

DIGEST.md lines (section `## Cells` and others): the `rename_cell.py`
clause of the place-name line, the DEC-0236 line and the "Never delete an
English-named cell file" line (DELETE); the `cell-stubs` clause of the
esm-reverts line and the `cell_refs.py`/`cell_parity.py` line (DELETE);
"clones" in the mod plugin line (SHRINK); the `cells.tsv` clause (KEEP);
the `sDefaultCellname` clause (by the region option).

Other docs: `docs/checks.md` sections `cell-refs`, `cell-parity`,
`cell-stubs` and the `rename_cell` tool entry (DELETE), its
`cell-parity-keep` mention (SHRINK); `docs/GUIDELINES.md` "Cell names are
ids too ... `rename_cell.py`" (SHRINK, owner's file);
`docs/DEVELOPMENT.md` "cell names only with `rename_cell.py`" (SHRINK);
`docs/links.md` remarks that cell names are translated (KEEP, still
true of the shown name).

## 6. Cell values that would revert to English (item 5)

### By slot against the master record (`f4_slots.py`)

Each live core DialogueInfo is compared with the master info of the same
id, and each Script with the master script of the same id, value by
value in order (`checks/cell_refs.py#script_refs` for scripts).
No record had a different number of values than its master.

| Value | Differs from master | Equal |
| --- | ---: | ---: |
| Info `speaker_cell` | 1450 | 2471 |
| Info NotCell filter | 150 | 21 |
| Result script ShowMap | 128 | 390 |
| Result script AiFollowCell | 20 | 0 |
| Result script PositionCell | 18 | 0 |
| Script GetPCCell | 105 | 10 |
| Script PositionCell | 90 | 4 |
| Script ShowMap | 3 | 2 |
| Script PlaceItemCell | 1 | 0 |
| Total | 1965 | 2898 |

A further 1050 values (1029 filter values, 21 result-script values) sit
in infos no master holds under that id: the sex twins and re-created
infos. They follow the line they copy. No core info carries a `Cell`
filter in `filters[]`; the Cell filter is the `speaker_cell` field.

### By what the value covers (`f4_refs.py`)

Classifying every value by whether it prefix-matches (or, for exact
functions, names) an English cell, a Spanish cell or both: 2406 match
only Spanish cells, 3501 match both, 1 matches nothing (vanilla
`Todd's Interior Wonderland`), and 5 name a Spanish region or the
default name (section 4). "Both" includes Spanish values that happen to
prefix an English name, so the slot table above is the measure to use.

### Structural values in live core records (`f4_refs.py`)

| Field | Spanish interior name | English interior name |
| --- | ---: | ---: |
| Door destinations | 2249 (1881 / 244 / 124) | 34 |
| Interior path grids | 1111 | 0 |
| Npc travel destinations | 21 | 0 |
| Npc AI packages | 2 | 1 |

Inference for the slices: restore each value from its master record (or
drop the override), never by mapping the Spanish value back through the
table: a prefix value such as "Vivec, Hlaalu" is not a cell name and
has no row.

## 7. Slices the inventory suggests

Rough order; nothing here is decided (roadmap rules apply):

1. Commit core's table (1249 derived rows plus 2 hand rows; fewer under
   region option A), with a transitional check that it equals what
   `pair_cells` derives from the tree.
2. Build and ship `<plugin>.cel` per layer (a `phrase_forms`-like
   builder, `release.py` copying it beside `.top`). F7's rule: the
   layer's whole table, inherited down the ancestry, in each plugin's
   file.
3. Rewire the name readers (`spell.py#record_texts`, `sign_names`,
   `protect.py`, `name_forms.py`, `glossary.py`, `changed.py`,
   `bookart.py#place_names`, `errata.py#find_cells`) to the table. Must
   land before the records revert: with the clones gone these tools
   silently stop seeing the Spanish names (spell loses them,
   `sign_names` returns almost nothing so `sentence_case` would recase
   the banners, protect lists no place names).
4. Grow esm-reverts to compare `speaker_cell`, Cell/NotCell filters and
   GetPCCell/ShowMap literals with the master.
5. Revert core: delete the 1196 clones and 4 stubs, the 1200 DELETED
   records with their 172,775 reference deletes, the 1111 clone path
   grids and the door-retarget interiors (20); revert the exterior
   overrides (383 records; the 355 with doors, the 49 renamed and the
   72 kept-name ones overlap, so do not add them). Six non-door
   references sit in exterior overrides and need a look before their
   records go: Hlormaren and Marandus `ex_stronghold_enter00` and
   `ex_stronghold_dome00`, an `ebony shortsword` at "Meseta Odai" and
   a `Flora_BM_belladonna_03` at the Gyldenhul barrow entrance. Restore
   the 1965 values that differ from their master slot, those of the
   1050 twin and re-created-info values that differ from the line they
   copy (not counted), and the 23 travel and AI values; rekey the 4
   errata rows; apply the region option. Write the DECISIONS entry that replaces
   the clone rule and fix the DIGEST lines (README rule).
6. Delete `cell-stubs`, `cell-refs`, `cell-parity`, `rename_cell.py`,
   their keep files, tests, just targets and runner rows, after moving
   the shared helpers.
7. Mod layers: stop mapping cells in the generator, overlay, overrides
   and load-order; feed `cells.tsv` to each mod's `.cel`; shrink
   DEV-CORE-19, DEV-PFP-6/7/9/16.

## Reproduction

The scripts ran with `python3 <script>` from the repository root, with
`sys.path` set to it. Their logic, so they can be rewritten:

- `f4_counts.py`: loads every `*.json` under each core plugin directory
  and the three dumps with `tools/tree/english.py#load`. An interior is
  `IS_INTERIOR` in `data.flags`; DELETED is in `flags`. A live interior
  whose folded name is an English interior name is "English-named"; any
  other live interior is a clone, and a stub when an earlier core plugin
  already declared that name. Exteriors are compared with the last
  master's name for the same `data.grid`. Path grids at grid 0,0 whose
  `cell` is no English interior are clone grids.
- `f4_map.py`: `checks/cell_parity.py#World` loaded with the
  masters (English) and with the masters then the plugins (Spanish);
  `cell_parity.pair_cells(en, es)`; rows: interiors through
  `World.interiors` for both spellings, exteriors per grid through
  `World.exterior(grid)` (own name, else region name, else default),
  regions and the default from `World.names`. Collision tests group
  the rows by key, by folded key, and by Spanish value.
- `f4_crosscheck.py`: `check_esm_reverts.load_masters`,
  `load_plugin` per core directory, `clone_map(masters, plugins)`
  against `pair_cells`; doors: every master door reference keyed by
  (owner file, `refr_index`) against the core reference with the same
  key whose destination differs.
- `f4_slots.py`: master infos and scripts by folded id; values are
  `speaker_cell`, Cell/NotCell filter ids, and
  `cell_refs.script_refs` over `script_text` or `text`.
- `f4_refs.py`: `cell_refs.Names` for both load orders,
  `cell_refs.Matcher` exact or prefix per `cell_refs.refs`, plus door
  destinations, interior path grids, `travel_destinations` and
  `ai_packages`.
- `f4_mods.py`: `tools/mods/source.py#load(layout, layer)` per mod
  layer, counting Cell records by kind against the masters' interior
  names, path grids and info cell values.
