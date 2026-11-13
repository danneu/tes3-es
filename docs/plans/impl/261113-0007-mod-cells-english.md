# The mod layers' cells keep their mods' English names

Status: revision 2 (2026-11-13); both commits implemented 2026-11-13; the
owner's game look (PO10) passed (2026-11-13, OpenMW, current build) on
all four steps: `coc "Firemoth, Keep"` worked and showed the Spanish
name; `coc "Firemoth, Torreón"` failed; the island's region read "Región
de Firemoth"; the arrows shop read "Vivec, Aradraen: Flechera" inside
and on its door in the Foreign Quarter's Lower Waistworks, and the door
worked both ways. Slice C2 of
`docs/research/2-cel-cell-names/roadmap.md`. Follows C1
(`docs/plans/impl/261112-2155-core-cells-english.md`, DEC-0634).
TOOL-NNNN is the next free number (0635 on 2026-11-13). New files are
written as `layers/<layer>/tables/cell-names.tsv`.

## Problem, outcome, evidence

After C1, core holds no Cell, PathGrid or Region record, and its Spanish
cell names reach the player only through `.cel` rows
(`layers/core/tables/cell-names.tsv`, `tools/tree/cel_files.py`). The mod
layers still rename cells in records. The mods cells.py module reads each
layer's `cells.tsv` and writes Spanish clones of the mod's own interiors;
`tools/mods/renames.py#Maps` maps every cell value onto the parent's names;
`tools/mods/overlay.py#records` ships the English interiors with every
reference deleted. `esm-reverts` excuses the result as `cell-rename` under
DEV-CORE-19. The doubled-interior fault C1 fixed for core (research/2 F10)
holds for these interiors, and firemoth's own Region shows in English
since C1.

Outcome: every mod layer's records keep its English mod's cell names. The
Spanish names of the cells and the region a mod adds are rows of the
layer's own `layers/<layer>/tables/cell-names.tsv`; pack writes them to
`<overlay stem>.cel` beside the overlay. The mapping code, the `cell`
override kind, cell-parity's mod branch and the mod layers' cell excuse in
`esm-reverts` are gone.

Evidence: read-only runs on 2026-11-12/13 from e1dd6fdc. The scripts sit
in the session scratchpad (`c2/`). The first round (`tally.py`,
`proto.py`, `proto2.py`, `gate.py`, `speed.py`) ran modules in memory. The
second round applied the plan to scratch clones of the repo, one per end
state (`c1patch.py`, `c1docs.py`, `c2patch.py`, `c2docs.py`, `c2fix.py`),
committed there, and ran the full `just check` in each (Check runs).

- Inventory. Exactly 12 names are added by a mod and spelled by no
  master, over all ten sources (`gate.py`): firemoth's 10 interiors and
  "Firemoth Region", and areaeffectarrows' "Vivec, Aradraen: Fletcher".
  No mod respells a master cell and no mod renames a master exterior.
  Firemoth's Region lost its Spanish name at C1 ("Región de Firemoth",
  `git show e1dd6fdc~1:layers/firemoth/plugins/Region.json`).
- Baseline. `esm-reverts --layer <mod>` gives 0 findings in every layer.
  The cell category is `cell-rename 52` for firemoth (10 cells, 10 grids,
  32 door destinations) and `cell-rename 3` for areaeffectarrows; the
  other eight layers have none.
- The renames' cost: firemoth ships 10 English interiors with all
  references deleted (34 to 331 each) and 10 DELETED grids;
  areaeffectarrows ships 1 interior (111 references deleted) and 1 grid.
- The parent's side of the mapping is already the identity: 0 clones, 0
  exterior names changed, 0 parent writers, in every layer.
- End state of the records. Built records are identical for eight layers.
  Firemoth: 10 Cells and 10 PathGrids take their English keys and 10 door
  destinations change; shipped goes from 238 to 218 records.
  Areaeffectarrows: 1 cell, 1 grid and 1 door; shipped from 87 to 85.
  `esm-reverts`: 0 findings in all ten layers and no cell category.
- Both layers with rows are riders (`in_parent`): their `.cel` ships in
  core's folder through `tools/build/release.py#copy_riders`, which today
  copies a companion only `if beside.is_file()`, so a missing file would
  ship silently.
- `tools/tree/cell_names.py#shown` reads the masters only, so for a mod
  layer it held 0 of firemoth's 11 Spanish names; protect lists and sign
  names never saw "Firemoth, Torreón", against TOOL-0632.
- Speed (`speed.py`, firemoth): the mapping costs 0.40 s for the cover and
  0.19 s for the clones in a 1.28 s generator run.

## Findings

- F-A. A rider's `.cel` is read only while its plugin is on. Source:
  `references/openmw/apps/openmw/engine.cpp` loads translation data in
  `OMW::Engine::prepareEngine` for each entry of the content-file list,
  as `<stem>.cel`, so a switched-off rider's file is never read, and the
  overlay's stem is the right name.
  `references/openmw/components/translation/translation.cpp` stores rows
  with `emplace` in a case-sensitive map, so the first file loaded wins a
  key; the mod keys are disjoint from core's (Inventory), so nothing
  shadows. This closes research/2 F7's open point for riders.
- F-B. B1 of the review: commit 1 alone fails `cell-parity` for both
  layers with a table (firemoth 23 problems, areaeffectarrows 3):
  `tools/checks/cell_parity.py#world_check` calls `Maps.exact_cell`, which
  raises for a mod-added interior with no row. Cell-parity's mod branch
  therefore leaves in commit 1 (D11).

## Decisions

- D1. Two commits (Commit progress). Commit 1 changes the data, adds the
  `.cel`, and removes every check that reads the mapping for a mod's own
  cells: the tables replace `cells.tsv`, and with no own rows the
  unchanged generator writes English records. Commit 2 deletes the
  mapping code; its proof is that every built, shipped and placed record
  is byte-identical to commit 1's.
- D2. Which layers get a table: firemoth (11 rows, sorted, "Firemoth
  Region" first) and areaeffectarrows (1 row). The other eight get none and
  ship no `.cel`. Each table is `layers/<layer>/tables/cell-names.tsv`
  (areaeffectarrows gains the folder) in core's format: the header lines,
  then `english<TAB>spanish` sorted by key.
- D3. The key rule for a mod layer's row
  (`tools/tree/cell_names.py`, a new `mod_lasting` beside `lasting`): the
  key is exactly a name the layer's English mod gives an interior, a named
  exterior or a Region (its last record of it), and no master spells it
  (folded). A row on a master's spelling could never show, since core's
  plugins load first and win the key (F-A); it is a `key` problem. A key
  another layer's table holds is a `key` problem too. A mod that respells a
  master cell is refused; none does today (Inventory).
- D4. The `shown` rule for a mod row: no value equals (folded) a name the
  game shows for a master cell with the ancestry's rows applied, another
  row's value, or a key of the layer. `value` and `order` are core's
  (`tools/tree/cell_names.py#value_problems`).
- D5. The table is inherited data read through `tools/tree/cell_table.py`.
  `cell_table.rows_of` drops its "not the root layer" refusal: the root
  layer must have a table, a mod layer may have none.
- D6. Pack writes the `.cel`. `tools/tree/cel_files.py#write` loops over
  `Tree.content(layer)` stems instead of `plugins`, so a mod layer's file is
  `out/<layer>/<overlay stem>.cel` (for example `Siege at Firemoth
  (es).cel`), holding the layer's own rows only. With no rows there is no
  file, and pack removes a stale one. `tools/mods/pack.py` reads
  `cell_table.rows_of` (a Refused table is a pack error) and writes after
  publishing the overlay; the build traces the table read, so a table edit
  reruns pack. The justfile does not change.
- D7. Every release path copies companions through one helper,
  `copy_companions(layout, layer, plugin, folder)` in
  `tools/build/release.py`, over `tools/build/companions.py#SUFFIXES`:
  `copy_translation`, `copy_riders`, the mod loop of `assemble_bundle`
  and `tools/mods/release.py#assemble`. It raises when the plugin is in
  `layout.content(layer)`, the layer's own table part exists and has rows,
  and the `.cel` is missing. It reads the table through the layout it was
  given (`layout.has`, `layout.path`, `cell_table.read`), not
  `cell_table.rows_of`, whose global `tree()` broke 14 release tests on a
  fixture tree in the first prototype.
- D8. Runner: `tools/checks/runner.py#mod_commands` gains `cell-names`
  and loses `cell-parity` (commit 1). `tools/tree/cell_names.py#main`
  routes a mod layer to `mod_main` (it exits 2 today).
- D9. `esm-reverts`' unread list gains, for a mod layer, "the .cel file"
  under DEV-CORE-4 (`MOD_NOT_READ`, used where `NOT_READ` has no entry for
  the tag). DEV-CORE-4 is reworded for every layer.
- D10. Readers: `tools/checks/typography.py#mod_texts` and the mod branch
  of `tools/checks/glyphs.py` add `cell_table.texts(layer)`, as spell and
  variety already do.
- D11. Commit 1 also removes cell-parity's mod branch (F-B):
  `tools/checks/cell_parity.py#mod_check` and `#world_check`, the
  TYPE_CHECKING `Maps` import, the mod branch of `main` (now: print that
  `esm-reverts` compares a mod layer's cells, exit 2), the runner entry,
  pfp's cell-parity keep file, deleted in commit 1 (header and one row), the module
  docstring's mod sentence, and in `tests/test_mod_cells.py`
  `test_cell_parity_fails_an_english_name_or_door`,
  `CheckTests.test_the_generated_cells_pass` and its `parity` helper.
  `tests/test_check_esm_reverts.py`'s fallback test adds DEV-CORE-4 to its
  live set (D9).
- D12. `tools/tree/cell_names.py#shown(layer)` adds, for a mod layer and
  no explicit `english`, the records of the layer's pinned source
  (`tools/mods/source.py#load`), so the layer's own rows join its
  ancestry's in every shown-name reader (protect, sign names). Regions
  stay out, as for core.
- D13. `tools/tree/align.py#cell_blind` stays. Its docstring's reason (a
  rename hides behind the blank) dies at C2; the new reason is that
  comparing the name moves the whole alignment, which must be measured
  first (`plan/261112-2155/FU1`). The docstring says so.
- D14. Commit 2 deletes (each named by symbol):
  - The mods cells.py module, whole.
  - `tools/mods/renames.py`: the `# --- cells` section of `Maps` (`cover`,
    `parent_world`, `world`, `cell_pairs`, `cell`, `cell_within`,
    `exact_cell`), the PARENT_ONLY cell caches, CELL_VALUE, the import of
    `cell_parity` and the TYPE_CHECKING `World` import.
  - `tools/mods/generate.py`: the cell half of `hidden_ids`,
    `Generator.mapped_fields` (callers take `copy.deepcopy(rec)`),
    `Generator.world`, the `own_problems`, `resolve_masters` and
    `own_keys` calls, `Generated.renamed`, and the cell and grid keys of
    `mapped_key` (now `merge.cell_key` and `merge.grid_key`). Cell and
    PathGrid records are copied as the source has them.
  - `tools/mods/overrides.py`: the `cell <slot> <value>` change kind
    (CELL, CELL_ENGLISH, the `cell` property, its filter branch); no
    `overrides.tsv` row uses it.
  - `tools/mods/overlay.py#records`: the `renamed` parameter; a lost cell
    or grid always raises.
  - `tools/checks/load_order.py`: `world_problems`' `renamed` parameter and
    its callers' argument.
  - `tools/checks/mod_coverage.py`: the `own_keys` argument.
  - `tools/checks/check_esm_reverts.py`: the MOD_DEVS entries
    `cell-rename`, `cell-value` and `clone-ref`; the TYPE_CHECKING `World`
    import; `world_diff`, which took a `tools.mods.cells.World`, now takes
    `(ours, source, our_masters, source_masters)` and compares every
    field, the name and each destination included, with no clone path;
    `mod_findings` builds `Renames(maps.es_to_en)`. Also CellPairs,
    NO_CELLS, the rename branch of `cell_value`, `Renames.cells`, the
    `cells` parameters of `check_cells`, `check_dialogue`, `info_cells`,
    `cells_diff` and `door_diff`, and the clone half (`clone_map`,
    `clone_own`, `pair_clone_refs`, `CloneRef`, `clone_refs`, the clone
    loop of `check_cells`, `renamed_interior`): after C1 and this slice no
    layer can hold a clone. The prototype did not delete this second list;
    the implementer deletes it and reruns the commit-2 checks.
  - `tools/layout.py`: the `cells` part.
  - Tests: `tests/test_mod_cells.py` keeps its helpers and MergeCellTests
    only; `tests/test_overlay.py` loses OwnCellTests and the lost-cell
    and lost-grid tests and gains a test that a cell or grid the build
    does not write is refused; `tests/test_mod_layer.py` loses its two
    cell-value tests; `tests/mod_fixture.py` drops `own_keys` and core's
    four Cell files (core writes no cell since DEC-0634);
    `tests/test_mod_layer.py`, `tests/test_mod_voice.py` and
    `tests/test_mod_places.py` expect the English cell (`Hallway`, `Hall`,
    `Gone`); `tests/test_check_esm_reverts.py`'s fallback test counts a
    `topic-rename` instead of a `cell-rename`, and loses CellPairs and
    `clone_map` tests.
- D15. Roadmap D1 stays its own plan, right after C2. D1 keeps core's
  `cell-parity`, `cell-refs`, `cell-stubs` and `tools/edit/rename_cell.py`,
  whose deletion first moves helpers others import (RI1).

## Check runs

Each end state was built in a clone of e1dd6fdc (the ignored inputs
copied in: English dumps, mod sources, `tmp/spell-shell.json`,
`references/openmw/files/data/l10n`) and checked with the clone's own
`just check`, all layers and core, unit tests included.

Each run was stopped after 40 minutes: a fresh clone has no `out/`, so
the core build re-encodes every dubbed video with ffmpeg before core's
plugins exist. Everything that does not wait on core's plugins ran.

- Commit 1 (first run, before this revision's fixes): `sizes` failed
  (DEC-0634 at 170 words; fixed by the shorter Rule in Owner texts); unit
  tests failed 14 release tests (D7's global `tree()`, fixed) and the
  `esm-reverts` fallback test (its live set lacks DEV-CORE-4; add it).
- Commit 1 (second run): 232 checks passed, unit tests aside: every core
  check (`sizes` 51086 digest bytes, `digest`, `cites`, `doc-paths`,
  `esm-reverts`, `cell-names`, `cell-parity`, `lint`, `typecheck`, `spell`,
  `typography`, `glyphs` among them) and, for all ten mod layers,
  `mod-source`, `build`, `esm-reverts`, `mod-coverage`, `cell-names`,
  `headers`, `layer-clash`, `linkmap-learnable` and the text checks. Unit
  tests: 2419 run, 1 error, `tests/test_mod_cells.py`'s
  `CheckTests.test_the_generated_cells_pass`, which calls the deleted
  `cell_parity.mod_check`. Commit 1 deletes that test and its `parity`
  helper too (D11).
- Commit 2: the same 232 checks passed (`sizes` 51044 digest bytes). Run
  module by module before the full run, the unit tests showed fixture
  debts commit 2 pays (D14): `tests/mod_fixture.py`'s core still wrote
  Spanish cells, and `test_mod_places`, `test_mod_layer`, `test_mod_voice`
  and the `esm-reverts` fallback test expected them. After the fix,
  `test_mod_*`, `test_check_esm_reverts`, `test_release`, `test_overlay`,
  `test_cel_files` and `test_cell_parity` pass; the full unit run did not
  finish.
- `cell_names.shown` on commit 1's tree holds "Firemoth, Torreón" (1433
  names) and "Vivec, Aradraen: Flechera" (1424).

Could not run read-only; the implementer runs these first and stops on a
surprise:

- the core plugin build and every check after it: each layer's `pack`
  and `load-order`, and the checks that read the packed plugins;
- the full unit-test run on commit 2's tree;
- PO6 (staging a real release) and PO8 (byte identity of commit 2's
  built, shipped and placed records against commit 1's);
- `just precommit` on either commit.

## Cites and paths each commit retires

Every live cite of a deleted entry or path, found with `rg` over `docs/`,
`layers/`, `tools/`, `tests/`, `STATUS.md` and the justfile. Closed plans
under `docs/plans/impl/` keep theirs as history; `just cites` and
`doc-paths` pass with them (Check runs).

- Commit 1, the cells.tsv tooling entry (deleted in commit 1):
  `docs/DIGEST.md` mod-layer line; DEV-CORE-19 (reworded, below);
  `docs/research/2-cel-cell-names/f4-inventory.md` lines on `cells.tsv`
  and that entry's row ("The `cells.tsv` entry ... REPLACED by TOOL-NNNN
  at C2", without its number); `docs/plans/impl/261112-1236-official-plugins.md`
  (its cells.tsv aside becomes "its cell-names row, TOOL-NNNN");
  TOOL-0630 (drops its `cells.tsv` Rejected clause).
- Commit 1, firemoth's and areaeffectarrows' cells.tsv, deleted in commit
  1: the f4 inventory rows ("KEEP, repurposed (done at C2, TOOL-NNNN)")
  and the `docs/DEVELOPMENT.md` layout line.
- Commit 1, pfp's cell-parity keep file, deleted in commit 1: the f4
  inventory row, as "PfP's `cell-parity-keep.tsv` ... DELETE (done at C2)".
- Commit 1, DEV-CORE-19: cites the cells.tsv tooling entry and the mods cells.py module; it is
  reworded to topics only (Deliverables), citing DEC-0634 and DEV-CORE-4.
- Commit 2, the mod-cells tooling entry (deleted): `docs/checks.md` (the `load-order` Rule),
  `docs/DIGEST.md` (the mod build line), the f4 inventory row ("The entry
  for mod cells on the parent's renamed cells | DELETE (done at C2)").
- Commit 2, the mods cells.py module (deleted): that entry's body (deleted
  with it); `docs/plans/impl/261112-1733-core-cell-table.md`,
  `docs/plans/impl/261112-1236-official-plugins.md`, the f4 inventory and
  `docs/research/2-cel-cell-names/findings.md` name it `mods/cells.py`
  (no longer a path); the docstrings of `tools/mods/overlay.py`,
  `tools/mods/generate.py`, `tools/mods/renames.py`, `tools/layout.py` and
  `tools/checks/check_esm_reverts.py`, and the tests, lose it with the
  code (D14).

## Invariants

- I1. Every Cell, PathGrid and Region a mod layer ships carries its
  English mod's key; every cell value equals the English mod's
  (`esm-reverts --layer <mod>`, no cell category).
- I2. A mod layer's `.cel` holds exactly its own table's rows, in cp1252
  with CRLF, named for its overlay; a layer with no rows ships none.
- I3. No mod row's key is a master spelling or another layer's key (D3).
- I4. Commit 2 changes no built, shipped or placed record of any layer
  and no check tally.
- I5. Every release folder that holds a mod plugin whose layer has rows
  holds its `.cel`, or the release stops (D7).
- I6. `cell_names.shown(<mod layer>)` holds the layer's own Spanish names.

## Proof obligations

- PO1. Commit 1: `esm-reverts --layer firemoth` and `--layer
  areaeffectarrows` report 0 drift and no cell category; the other eight
  tallies are unchanged.
- PO2. Commit 1: the built-record diff against the baseline is the one in
  Evidence and nothing else; shipped overlay 238 to 218 (firemoth) and 87
  to 85 (areaeffectarrows); no lost cell or grid.
- PO3. `cell-names --layer <mod>` passes for all ten layers; tests in
  `tests/test_cell_names.py` plant a master key, a key another layer
  holds, a shown value and an unsorted row, and each is refused.
- PO4. `tests/test_cel_files.py`: a mod layer writes its own rows beside
  its overlay (`M (es).cel`), and a mod layer with no table writes
  nothing; pack removes a stale file.
- PO5. `tests/test_release.py`: a rider and a standalone mod layer with
  rows but no `.cel` stop the release with "is missing; build it first";
  with the file, each folder holds it beside its plugin.
- PO6. A real build's release: after `just build`, stage `core` and
  `core-completo` (`tools/build/release.py#stage`, `#stage_bundle`) and
  list each `.cel` (Check runs).
- PO7. `tests/test_cell_table.py`, beside the existing `shown` tests: with a
  mod layer's source holding a cell its row names, `shown(layer)` holds the
  row's value; on the real tree `shown('firemoth')` holds "Firemoth,
  Torreón".
- PO8. Commit 2: built, shipped and placed records of all ten layers are
  byte-identical to commit 1's; every `esm-reverts` tally is equal; a
  planted renamed interior in a mod's plugins is drift.
- PO9. `just precommit` passes after each commit; `just digest` and the
  sizes check pass.
- PO10. Owner, in game. `just play` writes one profile with every layer
  on (`tools/build/playtest.py#profile`). In the console:
  `coc "Firemoth, Keep"`, then open the map: its title reads "Firemoth,
  Torreón". `coc "Firemoth, Torreón"` must fail (no such cell). Leave the
  Keep for the island: the region line reads "Región de Firemoth". In
  Vivec, find the Aradraen shop door: its tooltip reads "Vivec, Aradraen:
  Flechera".

## Deliverables beside the code

Commit 1:

- firemoth's and areaeffectarrows' cells.tsv deleted; pfp's cell-parity
  keep file deleted.
- `layers/core/DEVIATIONS.md`: DEV-CORE-4's Ours reads "every record and
  cell value keeps the master's English name, or a mod layer's English
  mod's. Each plugin of every layer ships a `<plugin>.cel` ...".
  DEV-CORE-19's title becomes "A mod layer's records take core's topic
  renames"; it keeps every cell name of its English file (DEC-0634,
  DEV-CORE-4) and loses its cell counts and its cites of the cells.tsv
  tooling entry (deleted in commit 1) and
  cites of the mods cells.py module.
- `docs/DEVELOPMENT.md`: the `cells.tsv` layout line goes; the
  `cell-names.tsv` line cites TOOL-0630 and TOOL-NNNN; the rename sentence
  names "its layer's `layers/<layer>/tables/cell-names.tsv`";
  `docs/DEVELOPMENT.md#the-release-folder` says a mod folder and each rider
  carry their `.cel` beside the plugin.
- `docs/checks.md`: the `cell-parity` Rule reads "core's values equal the
  masters' (DEC-0634); research/2 roadmap D1 deletes the check"; the
  `cell-names` Guards add the mod rule (D3, D4) and its Rule cites
  TOOL-0630 and TOOL-NNNN; the mod-layer list swaps `cell-parity` for
  `cell-names`.
- `docs/TOOLING.md`: delete the cells.tsv tooling entry; add TOOL-NNNN (below); TOOL-0480's
  mod set reads "`esm-reverts` against masters plus the mod,
  `cell-names`,"; the mod-cells tooling entry drops "`cell-parity` checks exact cell names";
  TOOL-0630 reads "the build writes core's plugins' `.cel` from it ...; a
  mod layer has its own (TOOL-NNNN)" and drops its `cells.tsv` Rejected
  clause; TOOL-0632's "every shown name" names the masters' cells and, for
  a mod layer, its mod's (D12).
- `tools/tree/align.py#cell_blind` docstring (D13).
- `docs/DIGEST.md`: the DEC-0634 line reads "- A cell keeps its master's
  name in every record and cell value, a mod's own cell its mod's; its
  Spanish name is its layer's `cell-names.tsv` row the `.cel` shows. No
  clone, DELETED cell or stub. (DEC-0634, TOOL-NNNN)". The mod-layer line
  drops "`cells.tsv` names its new interiors;" and its cite of the
  cells.tsv tooling entry, deleted in commit 1.
- `docs/research/2-cel-cell-names/f4-inventory.md`: the commit-1 rows
  (Cites).
- `STATUS.md`: the `.cel` paragraph says the mod layers keep their mods'
  names and two mod tables feed their overlays' `.cel` (TOOL-NNNN); left:
  commit 2, then roadmap D1.
- TOOL-NNNN draft:

  > TOOL-NNNN. A mod layer's cells keep its mod's names; its `.cel` shows
  > the Spanish (2026-11-13, plan/261113-0007)
  >
  > Rule: a mod layer's records keep its English mod's cell names. Its
  > `layers/<layer>/tables/cell-names.tsv` holds a row for each interior,
  > named exterior or region the mod adds that no master spells
  > (`tools/tree/cell_names.py#mod_lasting`); a master's spelling is a
  > `key` problem, since core's `.cel` loads first and wins. Pack writes
  > the rows to `<overlay stem>.cel` beside the overlay
  > (`tools/tree/cel_files.py#write`); every release path copies it, and a
  > layer with rows whose file is missing stops the release. A layer with
  > no rows ships none.
  >
  > Why: a renamed interior doubled the English one under OpenMW
  > (research/2 F10); the `.cel` shows a name with no record (F3).
  >
  > Rejected: keeping `cells.tsv` beside the table (two lists of one
  > name).

Commit 2:

- `docs/TOOLING.md`: delete the mod-cells tooling entry; TOOL-0490 loses "cell values" from
  its title, its `cell` override sentence, its Holamayan Why clause and
  "dropping the cell filter"; TOOL-0633's last sentences become "a cell or
  grid no master defines, or a DELETED cell, fails. No layer renames a
  cell (DEC-0634, TOOL-NNNN)."
- `docs/DIGEST.md`: the `esm-reverts` line reads "(topic renames pass,
  counted)"; the mod build line drops its cite of
  the mod-cells tooling entry.
- `docs/checks.md`: the `esm-reverts` text reads "No layer renames a cell
  (DEC-0634, TOOL-NNNN)."; the `load-order` Rule drops its cite of
  the mod-cells tooling entry.
- The `mods/cells.py` renames in the history docs (Cites).
- `STATUS.md`: the mod cell mapping is gone; next is roadmap D1.
- `docs/research/2-cel-cell-names/README.md` ledger and
  `docs/research/README.md` row 2: the C2 entry, "next D1".

## Owner texts

The orchestrator writes these; a subagent does not edit DECISIONS,
GUIDELINES or ROADMAP. They state a fact (a mod-added cell keeps its mod's
name), so they are sign-off on wording, not a trade-off.

DEC-0634, full entry after commit 1 (body 150 words, the cap; the sizes
check counts it):

> ## DEC-0634. A cell keeps its English name; the `.cel` shows the Spanish (2026-11-12)
>
> Rule: Every Cell, path grid and Region, `sDefaultCellname`,
> `sStartCell` and every cell value (speaker cells, cell filters, script
> cell arguments, door, travel and AI targets) keeps the name the last
> English plugin gives it. Its Spanish name is a row in the
> `cell-names.tsv` of the layer translating that plugin; the build writes
> the layer's `.cel`. A rename edits the row. No clone, DELETED cell or
> stub, and no record that only restates its master.
>
> Why: OpenMW shows a `.cel` row wherever it shows a cell name, and merges
> an English plugin's interior edits into the cell (research/2 F3, F6). A
> clone doubled every renamed interior under a mod that edits it (F10).
>
> Rejected:
> - Spanish clones beside DELETED records, the rule this replaces:
>   doubled interiors.
> - Region names kept Spanish in the records: a mod's English region
>   filter stops matching (research/2 D3).
> - A converter for clone-build saves (research/2 D2).

The Rule replaces two false claims: "keeps its master's name" (a
mod-added cell has no master) and "keyed on the last master's spelling".
Why and Rejected are unchanged.

`docs/GUIDELINES.md`, the "Cell names are ids too" item, full text after
commit 1 (55 words):

> - Cell names are ids too: doors, path grids, AI packages, dialogue
>   filters and scripts name a cell by its English name, as the masters
>   and mods do. A cell's Spanish name is its row in its layer's
>   `layers/<layer>/tables/cell-names.tsv` (core's for the masters'
>   cells), which the `.cel` files show; edit the row, never a record
>   (DEC-0634).

Roadmap C2, for the orchestrator. Its second sentence ("a layer whose
source respells a core cell needs its own row") contradicts D3: a row on
a master's spelling never shows. Reworded line, unchecked:

> - [ ] C2. The mod layers drop their cell mapping, and each `cells.tsv`
>   moves into the layer's own `cell-names` table, the source of its
>   overlay's `.cel`. A row keys, exactly as the mod spells it, a cell or
>   region the layer's mod adds and no master spells; a master's cell is
>   core's row, which loads first and wins its key. Observable: every mod
>   layer builds and passes `just check`; a Firemoth interior shows its
>   Spanish name in game.

At commit 2 it is checked with: "`plan/261113-0007`, TOOL-NNNN: firemoth
11 rows and areaeffectarrows 1; 12 cells and 12 grids back to their
English keys; `esm-reverts` 0 drift with no cell category in every
layer; the mapping code gone. The owner's look (`plan/261113-0007/PO10`)
is open." Roadmap D1 gains: "C2 already deleted cell-parity's mod branch
and the clone half of `esm-reverts`."

## Out of scope

- OOS1. Roadmap D1 (D15).
- OOS2. Roadmap E1, the save note: C1 already holds the release.
- OOS3. Bookart for mod layers: it reads core only, and no mod adds a
  book naming its cells.
- OOS4. A rule for a mod that respells a master cell (D3).

## Accepted risks

- AR1. Saves made inside the 11 interiors on a clone build lose the
  player's place (research/2 D2); E1 was struck, since the owner chose
  no player note (D2).
- AR2. An English mod's own later edits to those interiors now merge into
  them. That is the point of the slice, but it changes play for anyone who
  layers another Firemoth mod.

## Rejected ideas

- RI1. Merging roadmap D1. It is a different contract (core's checks and
  a helper move across unrelated modules), it would double the doc churn,
  and C2's proof (byte-identical records) is clean only if commit 2
  deletes the mod mapping alone.
- RI2. Keeping `cells.tsv` and generating the table from it: two lists of
  one name.
- RI3. One `.cel` per layer folder rather than per plugin: OpenMW reads
  `<content file stem>.cel` only (F-A).
- RI4. A mod row on a master spelling as an override of core's row: the
  first-loaded file wins, so it would never show.
- RI5. Moving cell-parity's mod branch in commit 2: commit 1 would fail
  its own `just check` (F-B).

## Pivots worth pitching

- P1. `cel_files.write` over `Tree.content(layer)` serves every layer
  with one loop; core's output is unchanged.
- P2. The clone half of `esm-reverts` goes here, not at D1: after commit 1
  no layer has a clone, so it is dead code with tests.

## Owner calls

1. Approve the DEC-0634 and GUIDELINES texts (Owner texts). Recommend
   them. Rejected: leaving DEC-0634 as it is, which says every cell keeps
   "its master's name", false for the 12 names a mod adds.

## Could not establish

- Everything under Check runs that did not run: pack, load-order and the
  plugin readers on either end state, commit 2's full unit run, PO6, PO8,
  `just precommit`.
- The new tests of PO3, PO5 and PO7 are specified, not prototyped.
- D14's second list (CellPairs, the clone half) was not deleted in the
  prototype.
- PO10, the in-game look (passed later, by the owner; see Status).
- The speed of `just check` as a whole.

## Commit progress

- [x] Commit 1. feat(cells): a mod layer's cells keep its mod's names; the
  `.cel` shows Spanish (TOOL-NNNN). D2 to D13; PO1 to PO7, PO9, PO10; the
  commit-1 deliverables.
- [x] Commit 2. refactor(mods): delete the mod layers' cell mapping. D14;
  PO8, PO9; the commit-2 deliverables and the roadmap check.

## Follow-ups

- FU1. Roadmap D1, its own plan.

## Implementation discretion

The helper's name for copying companions; whether `cell_names` keeps one
`main` with a layer branch; the order of rows' header lines.
