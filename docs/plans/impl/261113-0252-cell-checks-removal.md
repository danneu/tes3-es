# Delete the clone-era cell checks and the cell renamer

Status: revision 2 (2026-11-13), after one review; rebased on E1
(6fc34702). Slice D1 of `docs/research/2-cel-cell-names/roadmap.md`.
Follows C1 (`docs/plans/impl/261112-2155-core-cells-english.md`,
DEC-0634) and C2 (`docs/plans/impl/261113-0007-mod-cells-english.md`,
TOOL-0635). No new DEC or TOOL entry: commit 2 amends TOOL-0633's Rule
and Why. Deleted files are named without their root folder
(`edit/rename_cell.py`), as C2 named `mods/cells.py`, so the doc checks
do not read them as live paths.

## Problem, outcome, evidence

Since C1 and C2 no layer renames a cell in a record. Four tools served
that renaming and now check or do nothing a live rule needs:
`edit/rename_cell.py` (the renamer), `checks/cell_refs.py` (`cell-refs`:
every cell argument names a live cell), `checks/cell_parity.py`
(`cell-parity`: each Spanish cell value matches its English per role) and
`checks/check_cell_stubs.py` (`cell-stubs`: a DELETED interior deletes
every vanilla reference). `esm-reverts` (TOOL-0633) compares every cell
value with the masters, and core's cell names live in
`layers/core/tables/cell-names.tsv`, checked by `cell-names`.

Outcome: the four modules, their four test files, the two keep files
(core's `keep/cell-refs-keep.tsv`, 1 row, and `keep/cell-parity-keep.tsv`,
0 rows), their runner entries, layout parts, reason rows and recipes are
gone. The helpers other tools import move to their callers. Every doc
line naming them is cut or unrooted. Then `esm-reverts` fails any cell,
path grid, landscape, region or cell setting in core's plugins (D7).

Evidence: read-only runs on 2026-11-13 from b367a348, docs rebased on
6fc34702. The scripts sit in the session scratchpad: `d1/patch.py`,
`d1/docpatch.py` and `d1/docpatch2.py` apply commit 1 and commit 2's docs
to a scratch clone; `d1/run.py` runs a module there; `d1/plant.py` and
`d1/plant_stubs.py` plant faults in memory. The review's runs sit in
`d1-review/` (`plant2.py`, `plant2.log`, `unit-mutant.log`).

- Baseline on core: `esm-reverts` 0 drift, 0 stale (3 kept); `cell-refs`
  0 problems (1 kept); `cell-parity` 0 problems; `cell-stubs` 0 missing,
  0 orphan.
- End state of commit 1's code: `esm-reverts --layer core` prints the
  same lines as the baseline but its timing line. Unit tests: 2349 tests,
  exit 0, without D3's tests.
- Core's plugins hold no Cell, PathGrid, Landscape or Region record and
  no `sStartCell` or `sDefaultCellname` setting: a scan of the loaded
  records of all three plugin folders counts 0 of each. Only
  `sStartCellError`, a text setting, exists.
- End state of the docs, both commits: `doc_paths` 0, `cites` 0,
  `digest_check` 0/0/0, `sizes` pass. DIGEST 50833 bytes (cap 51200);
  STATUS 12809 (12278 at HEAD); TOOL-0633 135 words (cap 150).
- Speed: the latest core receipt
  (`tmp/core/checks/20261113T082820.048295Z/receipt.json`) spends
  `cell-parity` 9.37 s, `cell-refs` 1.00 s and `cell-stubs` 0.32 s, about
  10.7 s of a 134 s run. These checks run in parallel, so the wall-clock
  gain is smaller; it is not measured.

## What the deleted checks caught

Faults planted one at a time in core's records, run through the end-state
`esm-reverts` (`plant.py`; F13 and the last two rows from the review's
`plant2.log`, rows R16, R16b, R13b, R14b, R13c and R17b):

| Fault | Today | After D7 |
| --- | --- | --- |
| F1 PositionCell in Script CharGen names a cell that exists nowhere | `.text(cells)` | same |
| F2 a quoted multi-word cell argument written bare | `.text(logic)`, `.text(cells)` | same |
| F3 a NotCell filter id names a cell that exists nowhere | `.filters(cells)` | same |
| F4 a speaker cell cut to its prefix | `.speaker_cell` | same |
| F5 a new Script no master defines | `<record>` | same |
| F6 a DELETED interior | `<deleted>` | `<held>` |
| F7 a live interior equal to its master | nothing | `<held>` |
| F8 F7 deleting one vanilla reference | nothing | `<held>` |
| F9 F7 adding a reference | nothing | `<held>` |
| F10 an exterior at a grid no master has | nothing | `<held>` |
| F11 an exterior equal to its master | nothing | `<held>` |
| F12 a path grid equal to its master | nothing | `<held>` |
| F13 a Landscape copy, or at a new grid | nothing | `<held>` |
| a Region or cell setting equal to its master | nothing | `<held>` |
| an interior or Region respelled in another case | nothing | `<held>` |

- A cell argument or filter that names no cell: every value must equal the
  master's (F1 to F4), so a value names a cell exactly when the master's
  does. A value the master itself leaves dead (the kept "Todd's Interior
  Wonderland" of Script GnisisEggmineDoor) is vanilla, not ours.
- A prefix filter: equality to the master covers it too, as no cell of
  ours exists to widen the match.
- A `cell-names` row key that names no cell: covered. A planted row
  "Abacus Nowhere" gives one `key` problem ("names no interior, named
  exterior, region or default name of the masters").
- F7 to F13 are gaps that D1 does not open. None of the deleted checks
  caught them either: `cell-stubs` reads DELETED interiors only and gives
  0 missing, 0 orphan on F8 (`plant_stubs.py`, HEAD's copy). D7 closes
  them.
- A case-only respelling passes because `esm-reverts` folds case
  (`tools/checks/check_esm_reverts.py#same`, `#cell_value`), while OpenMW
  keys `.cel` rows exactly (`plan/261113-0007` F-A). D7 closes it for
  core; for the mod layers it is a STATUS open item (D6).
- One test gap opens. `check_esm_reverts.py#refit_pairs` pairs
  re-created infos through `refit_keys`, and only the cell-parity tests
  cover that pairing: with `refit_keys` returning `{}`, the unit suite
  still passes (`unit-mutant.log`), while core's real run gains 3081
  findings (`plant2.log` R12c). D3 closes it.

## Decisions

- D1. Move each helper to the module that uses it, not to a new shared
  module.
  - From cell_refs: `PREFIX_FUNCS`, `EXACT_FUNCS`, `FUNC_RE`, `CELL_ARG`,
    `ARG_RE`, `NUMBER_RE`, `WORD_RE` and `code_part` go into
    `tools/checks/check_esm_reverts.py` as a "script cell arguments"
    section (`CELL_EXACT` reads `EXACT_FUNCS` there).
    `tools/mods/generate.py#hidden_ids` imports `ARG_RE` and `code_part`
    from there, beside the `ADDTOPIC` and `line_ids` it already imports.
  - From cell_parity: `refit_keys` and `RecKey` go into
    `check_esm_reverts.py`, which imports them lazily today. The topics
    registry type is a `TYPE_CHECKING` import. `master_of` does not move:
    `refit_pairs` declares a master for every path it passes, so its raise
    is unreachable (its one live caller, `check_masters`, dies with
    cell_parity). `refit_keys` takes `file_master: dict[str, str]` and
    reads `file_master[path]`.
  - From rename_cell: `dump`, `move_file` and `git_tracked` go into
    `tools/edit/rename_topic.py`, their only caller. A case-only move
    stays covered by `tests/test_rename_topic.py#CaseOnlyTests`.
- D2. Delete the four modules, the four test files and the two keep
  files. No mod layer has either keep file; `ratchet.tsv` has no rows for
  them.
- D3. Tests of the refit in `tests/test_check_esm_reverts.py`, through
  `check` with `refit_pairs` (its `tree` patched to declare each plugin
  folder's master). Each fails if the refit returns nothing.
  - A plugin folder named unlike its master ("Traducción", declared
    Morrowind) pairs a re-created info under a renamed topic (registry
    row `Morrowind Topic roots raíces`) with the English its shape pairs:
    unchanged, 0 findings; with an empty refit, a "no English partner"
    finding. This is the live half of the old
    `test_the_master_comes_from_the_layer_declaration`.
  - The same info with its speaker cell changed is `.speaker_cell` drift
    against the English it pairs with.
  - Two re-created infos that swap their cells are drift, one finding
    each; unswapped, 0.
  Delete the three runner tests of the dead checks in
  `tests/test_checks.py` (`test_cell_parity_problems_and_stale_rows_block`,
  `test_cell_stubs_metric_parses_json_receipt`,
  `test_cell_stubs_is_a_structural_gate`).
- D4. Code that names the dead checks: `tools/checks/runner.py` (three
  `layer_commands` entries with comments, two metrics branches,
  `cell-parity` in one tuple), `tools/layout.py#PARTS` (two keep parts),
  `tools/tree/reasons.py#KEEPS` (two rows), docstrings or comments in
  `tools/tree/keeps.py`, `tools/checks/deviations.py`,
  `tools/checks/speaker_sex.py` (cite the engine's
  `references/openmw/apps/openmw/mwdialogue/filter.cpp` directly),
  `tools/tree/align.py#dialogue_fallback`, `check_esm_reverts.py` and
  `rename_topic.py`.
- D5. History docs keep their names, unrooted: research/2 `findings.md`
  (7 paths), `f4-inventory.md` (14) and `roadmap.md` (1), research/1
  `findings.md` and `roadmap.md`, and
  `docs/plans/impl/261112-1733-core-cell-table.md` (live: it has no
  Commit progress). The F2 line of research/2 findings reads "(deleted at
  C2; the four before it at D1)". Each f4-inventory row for the four
  files gets the verdict "(done at D1)".
- D6. Live docs, commit 1:
  - `docs/checks.md`: cut the `cell-refs`, `cell-parity` and `cell-stubs`
    sections and `cell-parity-keep` from the keep-file list.
    `tests/test_checks.py#ChecksDocTests` holds the sections to the
    runner.
  - `docs/DIGEST.md`: cut "; `cell-stubs` needs 0 missing and 0 orphan
    deleted RefNums" from the `esm-reverts` line and delete the
    `cell_refs.py` line (277 bytes). No DIGEST cite dies.
  - `docs/TOOLING.md`: no entry dies whole. TOOL-0358 drops the stubs
    module from its parity list. TOOL-0478 drops the `pair_cells`
    rejection. TOOL-0486 names only `esm-drift-keep`. TOOL-0502 drops the
    `rename_cell` half of its title, the "retired by DEC-0634" sentence and
    the hand-edit sentence of its Why. TOOL-0630 drops the `cell-parity`
    rejection. TOOL-0633 keeps "cell-parity's cover", which is history.
  - `layers/core/keep/esm-drift-keep.tsv` header: "renamed topics with
    their stubs".
  - `STATUS.md`, "Cell names through `.cel` files": "Left: the owner's
    look ... is open; next D1 deletes ... E1, the save note, is struck
    ..." becomes "D1 (`plan/261113-0252`) deleted `rename_cell.py`,
    `cell-stubs`, `cell-refs` and `cell-parity`. E1, the save note, is
    struck (research/2 D2): see "Saves from 0.0.7" below. Left: the
    owner's look (`plan/261113-0007/PO10`), then research/2 closes." The
    "Cell names" item drops "made with `rename_cell.py`".
  - `STATUS.md`, "Open for the orchestrator", a new item before "Errata
    cell values go unchecked": "Case-only cell names in mod layers": OpenMW
    keys `.cel` rows case-sensitively, but `esm-reverts` folds case, so a
    mod layer's Cell, PathGrid, Region or cell setting respelled in
    another case passes and loses its row; compare a mod layer's names
    exactly in `world_diff` and `name_slots`. (Text in
    `d1/docpatch2.py`.)
  - `docs/DEVELOPMENT.md` and `DEVIATIONS.md`: nothing names the four.
- D7. Commit 2: the root layer's plugins hold no world record. Under
  DEC-0634 and DEC-0348(3) core ships no cell record, and a record that
  only restates its master is not translation.
  - Code: `check_esm_reverts.py` gains `ROOT_HELD = WORLD | {"Region"}`
    and a `held` function: each record of those types in `plugins`
    (live or DELETED), and each GameSetting whose id is in `CELL_GMSTS`,
    is `Finding(type, id or cell key, "<held>", show(name), "core holds
    no world record (DEC-0634)")`. `check` returns `held(plugins)` in
    place of `check_cells(...)`. `check_records` still compares a held
    Region's or setting's name, so a changed one gives two findings.
  - Delete the root-only cell code: `check_cells`, `vanilla_world`,
    `ref_diff`, `door_diff`, `interiors`, `grid_key`, `cell_key`,
    `owner`, `REF_SKIP`, `REF_TOP_SKIP`, `CELL_DATA_SKIP` and `RefNum`.
    `is_interior` stays if `world_diff` or `mod_findings` still reads it,
    else goes. The mod layers' `world_diff`, `name_slots` and
    `mod_findings` do not change.
  - The module docstring: the `cells` paragraph becomes "the root
    layer's plugins hold no Cell, PathGrid, Landscape or Region record
    and no CELL_GMSTS setting, live, DELETED or equal to its master
    (DEC-0634)"; the cell-value paragraph keeps its rule.
  - Tests in `tests/test_check_esm_reverts.py`: delete `CellTests` (four
    tests), `CellValueTests.test_a_door_destination_is_compared` and
    `CellNameTests`' four `check_cells` tests;
    `test_a_region_and_a_cell_setting_keep_the_masters_name` stays (it
    runs `check_records`, the mod path). Rewrite
    `RootRenamesNoCellTests.test_a_spanish_cell_value_or_name_is_drift`:
    the Cell, Region and setting rows become `<held>`. Add one test: an
    interior, an exterior, a path grid, a Landscape, a Region and both
    settings, each equal to its master, are each one `<held>` finding
    through `check`, and the same Region and settings pass
    `check_records` alone.
  - Docs: TOOL-0633's Rule replaces "So do cell, path grid ... a cell or
    grid no master defines, or a DELETED cell, fails." with "A mod
    layer's cell, path grid, Region, `sDefaultCellname` and `sStartCell`
    names equal its source's. The root layer's plugins hold no Cell,
    PathGrid, Landscape or Region record and no `sDefaultCellname` or
    `sStartCell` setting: each fails, even equal to its master." Its Why
    adds "A record that restates its master passes equality, and a
    case-only name passes the fold while `.cel` keys match exactly
    (plan/261113-0252)." `docs/checks.md` `esm-reverts`: Guards' "So does
    every cell record's name ... fail." becomes "Core's plugins hold no
    Cell, PathGrid, Landscape or Region record and no `sDefaultCellname`
    or `sStartCell` setting, even one equal to its master; a mod layer's
    equal its source's."; Fix lists "a mod layer's cell or grid `.name`
    or `.cell`" in place of "a cell's or grid's `.name`, `.cell`,
    `<record>` or `<deleted>`" and adds "a `<held>` record leaves core's
    plugins". DIGEST's `esm-reverts` line adds "; core holds no cell,
    path grid, landscape, region or cell setting" (66 bytes). STATUS's
    D1 sentence adds "; `esm-reverts` fails any cell, path grid,
    landscape, region or cell setting in core". Exact texts:
    `d1/docpatch2.py`.

## Invariants

- I1. Built, shipped and placed records of every layer are byte-identical
  before and after both commits. No layer data changes; `generate.py`
  changes an import only.
- I2. `esm-reverts` findings, stale rows and kept counts are unchanged in
  every layer after both commits: core holds no held record, and the mod
  layers' path does not change.
- I3. No live doc names a deleted path as a path.

## Proof obligations

- PO1. `just build` and the shipped records hash the same before and
  after (I1). Not run here.
- PO2. `esm-reverts --layer <id>` for core and the ten mod layers prints
  the same lines before and after but timing (I2). Run here for core,
  commit 1 only.
- PO3. Unit tests pass. D3's tests fail with `refit_keys` returning `{}`
  (run the mutant once). D7's new test fails with `held` returning `[]`.
- PO4. `just check` passes for core and the ten mod layers; `just
  precommit` passes and lists the commit's files, for each commit.
- PO5. `rg -n 'rename_cell|cell_refs|cell_parity|check_cell_stubs|cell-refs|cell-parity|cell-stubs'`
  finds only history (research docs, impl plans, TOOL-0633,
  `docs/ROADMAP.md`'s history line) and this plan.
- PO6. After commit 2, `rg -n 'check_cells|vanilla_world|door_diff|ref_diff' tools tests`
  finds nothing.

## Orchestrator's edits

- `justfile` (commit 1): delete the recipes `cell-refs` (with its 3-line
  comment), `cell-parity` (3-line comment), and `cell-stubs` with
  `_cell-stubs` (4-line comment ending "empty until roadmap D1 deletes
  it"); 22 lines. No `rename-cell` recipe exists.
- `docs/DECISIONS.md` DEC-0348 (3), commit 1: "except renamed topics and
  cells with their DELETED stubs" becomes "except renamed topics with
  their DELETED stubs". DEC-0236 needs no edit: its Why already says
  "Until C1" and names no check.
- `docs/ROADMAP.md` and `docs/GUIDELINES.md`: no edit.
- `docs/research/2-cel-cell-names/roadmap.md`, commit 2: check off D1.
- `docs/research/2-cel-cell-names/README.md`, commit 2: the NEXT task
  becomes a DONE task, "Roadmap D1, by `plan/261113-0252`: deleted
  `rename_cell.py`, `cell-stubs`, `cell-refs` and `cell-parity`;
  `esm-reverts` fails any cell, path grid, landscape, region or cell
  setting in core." A new NEXT: "the owner's look of C2
  (`plan/261113-0007/PO10`). With it, the doc can close."
- `docs/research/README.md` row 2, commit 2: "next D1 and C2's game look"
  becomes "D1 landed; next C2's game look".

## Out of scope

- OOS1. `tools/mods/merge.py#load_cells` serves only
  `tests/test_mod_cells.py`; it is a thin wrapper, not clone-era.
- OOS2. `tools/tree/align.py#cell_blind` was re-justified at C2 (its FU1
  measurement); keep it.
- OOS3. `docs/research/2-cel-cell-names/experiments/c1-revert/revert.py`
  imports cell_refs. It is a finished one-shot and no check runs it.
- OOS4. Case-only names in the mod layers (STATUS item, D6).
- OOS5. Errata rows that write a Cell (DEC-0626) are build input, not
  core's plugins; `held` does not read them.

## Accepted risks

- AR1. A held Region or setting whose name also differs gives two
  findings. Both point at the same fix: remove the record.

## Rejected ideas

- RI1. A shared module for the script parsing helpers. Two callers, one
  of which already imports from `check_esm_reverts.py`.
- RI2. Keep `cell-refs` as a cheap guard. Equality to the master covers
  every cell value (F1 to F4); its one kept row is vanilla's own dead
  value.
- RI3. Patch each world case on its own (restated cell, deleted and added
  references, new exterior, Landscape, exact-case names). It keeps code
  for records core must never hold.
- RI4. Moving `master_of` with its raise. No caller can reach it.

## Owner calls

None. D7 is a tooling call under DEC-0634 and DEC-0348(3).

## Could not establish

- PO1, PO4, and PO2 for the mod layers and for commit 2: the brief forbade
  `just build` and `just check`, and D7's code was not prototyped. I1 and
  I2 rest on the argument that no data or generator logic changes and
  that core holds no held record.
- The wall-clock gain of `just check`.

## Commit progress

- [x] Commit 1. refactor(checks): delete the clone-era cell checks and
  the cell renamer. D1 to D6; PO1 to PO5.
- [ ] Commit 2. feat(esm-reverts): core holds no cell, path grid,
  landscape, region or cell setting. D7; PO1 to PO4, PO6.

## Follow-ups

- FU1. `tools/checks/errata.py#place_of` and `english_refs` still match a
  reference by object and position across all interiors, a clone-era
  reason. They could match by cell and RefNum.
- FU2. Four JSON record writers do the same job: `rename_topic.py#dump`
  (after D1), `notes.write_records`, `player_sex.write_json` and
  `batch.write_json`.
