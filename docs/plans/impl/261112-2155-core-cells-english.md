# Core's cells go back to their English names

Status: draft (2026-11-12); reviewed once and revised (2026-11-12); in
progress (2026-11-12); both commits implemented (2026-11-12); the owner's
game look (PO14) passed (2026-11-13): the owner saw steps 1 to 5, the
world-map marker label, guild-guide travel and the save list by hand, and
a scripted OpenMW 0.52 run on e1dd6fdc showed Desele's house by its door
(Spanish name, the room once, PfP's and the arrows mod's edits present),
the cell-filtered "tareas" topic and save and load with no cell errors in
the log. Slice C1 of `docs/research/2-cel-cell-names/roadmap.md`.

## Problem, outcome, evidence

Core renames 1200 interiors by a Spanish clone beside a DELETED English
record (the clone rule, since replaced by DEC-0634; DEC-0351(1);
DEV-CORE-4). OpenMW reads none of a DELETED
cell's reference deletions, so each renamed interior exists twice, and an
English mod's interior edits land in the empty English copy (research/2
F10, F6). Every cell value in the plugins names the clone, not the
master's cell. The `.cel` files and the cell-name table exist
(`plan/261112-1826`, `plan/261112-1733`), and `esm-reverts` compares every
cell value with its master slot (`plan/261112-2029`, TOOL-0633).

Outcome: core's plugins hold no Cell, PathGrid or Region record and no
cell setting of their own; every cell value equals its master's; the
Spanish names reach the player only through the `.cel` rows.
`esm-reverts --layer core` reports no `cell-value` and no `cell-rename`.

Evidence: read-only runs on 2026-11-12 at e240e6b0 against an end-state
copy of core's plugins in the session scratchpad (`c1/end/plugins`): the
prototype revert with D3 and D4 applied, the 17 table rows and D4 patched
in memory (the reviewer's `run_c1.py` method). Deliverable 0 records the
scripts.

- Baseline: `python3 -m tools.checks.check_esm_reverts --layer core`
  prints `0 drift`, `cell-value 4684`, `cell-rename 3606`, 3 kept rows.
- The revert restores F12's values: speaker cells 1866, NotCell filters
  164, result-script cell arguments 182, Script cell arguments 200,
  travel 21, AI 2, door destinations 2249 (1113 in cells that stay, 1136
  in clones that go), exterior names 49, exterior grids 28, Region names
  16, the two settings. It drops 1200 DELETED cells, 1200 live interiors
  no master defines (1196 clones, 4 stubs) and 1111 interior grids.
- What is left equals the masters: 420 Cell records (383 exterior
  overrides, 37 English-named interiors kept for door retargets), 28
  exterior grids, 16 Region records and the two settings. With them
  deleted (D3) 2823 files go: 2820 cell files and the three Region files;
  `Morrowind (es)/01_GameSetting.json` loses 2 of 1517 records. The six
  non-door references of the roadmap's Unscoped item are among the
  deleted: they equal vanilla.
- Leaf diff of the end copy against today (reviewer's `diffcopy.py`):
  5430 files byte-identical, 373 changed, 2823 gone, none added; every
  changed leaf is a cell slot (speaker cell 1866, filter id 164, Npc
  travel 21 and AI 2) or a script line whose only change is a cell
  argument (182 result lines, 200 Script lines, all "line ok").
- The reviewer found no content lost in the 1196 clones and the no-op
  records exactly equal to the master.
- The first prototype missed 184 split male lines: `info_diff` hands
  `info_cells` a shallow copy, so the restore must capture the partner in
  `info_diff` and write to the original record.
- Core's check set on the end state, today's code (`c1/run_all.log`):
  - Fail, each fixed by a table or keep edit (D13): `player-sex` 184
    ("the male line changed alone": `tools/checks/player_sex.py#male_hash`
    covers speaker cell, filters and result script); `player-sex-scan` 3
    unreviewed (topic "acompañar", the verdict hash covers the quoted
    AiFollowCell argument); `cell-names` 1268 (1251 drift `extra`, 17
    `key`); `cell-refs` 1 stale; `errata` 4 ("no live interior").
  - After the edits on table copies: `player-sex sync` refuses 0, then
    `player-sex check` 0 problems over 3963 pairs; `player_sex_review
    none` replaces 3 rows, then `player-sex-scan` 0 unreviewed; the
    errata prototype (D8) gives `errata` 0 problems over 850 rows; with
    the drift half gone and the key rule taking Region names and
    `sDefaultCellname` (D5, D7; `c1/keyrule.py`), `cell-names` gives 0
    problems over 1251 rows.
  - Pass: `cell-parity`, `headers`, `script-lines`, `glyphs`, `bookart`,
    `typography`, `linkmap`, `linkmap-learnable`, `topics`, `esm-reverts`
    (0 drift, no cell category), `cell-stubs`, `dupes`, `twins`, `said`,
    `speaker-sex`, `voice-text`, `voice-pronunciations`, `unscripted`,
    `box-says`, `videos`, `characters`, `phrase-forms`, `pfp-leads`,
    `reasons`, `deviations`, `spell` (run directly, 0 unknown words).
  - Not judged read-only: those that read the aligned table or the built
    plugins on disk, which are today's (`align`, `coverage`, `lint`,
    `notes`, `typography`, `said`, `dupes`, `twins`, `linkmap`, `topics`
    read the table; `build`, `script-compile`, `merge-order`,
    `errata-build`, `errata-base`, `audience` read the build). `notes`
    reports 367 stale on the copy, 92 of the 115 it names in unchanged
    files, so the copy's paths break its pins; the real run is 0.
- Mod layers on the end state, generated in memory (pfp's `cell` override
  row dropped, D4 applied; `c1/mods/*.diff`): all ten generate. Changes
  are cell names going back to English and records that existed for a
  clone: pfp 296 speaker cells, 72 filter ids, 40 result scripts, 31
  Scripts, 18 doors, 8 exterior names, 169 cells rekeyed, shipped 19496
  to 19327; masterindex 11 result scripts, 10 Scripts, 1 speaker cell;
  bcsounds two exterior names; areaeffectarrows one door; interiors
  rekeyed in adamantiumarmor 3, areaeffectarrows 3, ebqartifact 4,
  entertainers 3, lefemmarmor 5, masterindex 2 (each shipped plugin drops
  the matching DELETED-header re-declarations); firemoth's header drops
  `Tribunal (es).esp` (4513 `mast_index` values shift), Sudanit Mine
  rekeys, its Region reads "Firemoth Region"; expansion-delay none.
- Mod checks on those records (`c1/modall.log`, 13 record checks per
  layer through `c1/modwrap.py`): `esm-reverts` 0 drift and 0 undeclared
  in every layer, with no `cell-value` or `clone-ref` and `cell-rename`
  only for a layer's own interiors (firemoth 52, areaeffectarrows 3);
  `player-sex`, `player-sex-scan` (0 unreviewed, pfp's 40 changed result
  scripts included), `speaker-sex`, `phrase-forms`, `twins`, `said`,
  `voice-text`, `linkmap-learnable` and `cell-parity` as today, save
  pfp's stale `cell-parity-keep` row (D9). Not judged read-only:
  `layer-clash` reads the other layers' builds on disk and flags the
  Spanish-keyed rows stale (an earlier full simulation, `c1/clash.py`,
  gives exactly the 6 rows of D9); `load-order` fails in every layer
  against today's built errata plugins, which still carry core's Spanish
  cell slots; firemoth's `mod-coverage` asks for a build, since its
  strings report still holds the Region string. These three are judged
  by PO11 after a build.
- Errata: the Morrowind.esm doors of "Suran, Suran Slave Market" are
  351918 to 351920 and 352003; paired by position with the clone's
  (`c1-review/suran.py`): 54811 to 351919, 54812 to 351920, 54894 to
  352003, 54895 to 351918. With the rows rekeyed and `find_cells` falling
  back to the master's interior, the errata plugin (`Morrowind -
  correcciones extra (es)`) carries the cell's head and the four doors
  with `key_Suran_slave` on `mast_index` 1 (Morrowind.esm), and masters
  the three ESMs and the three core plugins as today.
- Region names cannot stop being text in core alone: taking Region out of
  `align.FIELDS` fails firemoth's store ("name is no text field of a
  Region"); with firemoth's own Region record dropped it generates. No
  other layer holds a Region or cell setting record. Five core values
  name a region (two speaker cells "Región de la Costa Amarga", one
  "Tierra salvaje", two PositionCell arguments in ColonyReportTimer), so
  regions cannot wait for C2.
- `%cell` appears in no core record (`rg -c -i "%cell"` over core's
  plugins).

C1 and C2 are separate slices. On an English core every mapping the mod
layers derive (`tools/mods/renames.py#Maps`, `tools/mods/cells.py#World`,
`tools/checks/cell_parity.py#pair_cells`, `check_esm_reverts.clone_map`)
is the identity, so their code works unchanged. C1 still edits mod-layer
data that names core's Spanish cells: pfp's override and keep rows, six
clash pins, firemoth's Region and the DEV entries whose cell half becomes
false.

## Decisions

- D1. Two commits (see Commit progress). Commit 1 teaches the errata to
  find an interior core does not override; on today's tree it finds the
  same clones, so its output is unchanged. Commit 2 is the revert with
  everything that must move with it; it cannot split further, since the
  drift half of `cell-names`, core's excuse, the player-sex tables, the
  clash pins, pfp's override row and the errata keys each fail on the
  other side of the revert.
- D2. The revert is a one-shot script kept as a research experiment
  (`docs/research/2-cel-cell-names/experiments/c1-revert/`), not a tool.
  It takes each value from the master slot `esm-reverts` pairs it with,
  through the check's own partner choice, copies and split lines
  included. The proof is the strict check and the leaf diff afterwards
  (I1, I7). Supersedes `plan/261112-2029`'s one-iterator pivot.
- D3. Every record the revert leaves equal to its last master is deleted:
  Cell, PathGrid, Region and the two settings. They do nothing in game,
  `esm-reverts` proves them equal, and after D4 nothing reads them as
  text. This reverses the clone rule's (since replaced by DEC-0634) "deleting empty header overrides:
  unverifiable" and narrows DEC-0202's no-op rule (owner call 1's text).
- D4. A cell name is not text. Region leaves `align.FIELDS`, and
  `align.texts` yields nothing for `sDefaultCellname` and `sStartCell`,
  for every layer; `sStartCellError` stays text. Firemoth's own Region
  record leaves its layer's `plugins/Region.json`; its Spanish name
  becomes its first table row at C2.
- D5. Region and default-name rows join the table in commit 2 (17 rows:
  16 Regions, "Wilderness"). In commit 1 they would fail `cell-names`
  twice (17 `key`, 17 drift `extra`), and the drift half they would need
  to pass dies in commit 2. Their proof against today's records is a
  one-off compare in commit 2 before the revert runs. The key rule
  extends: a key is a master's cell name, a Region name of the last
  master that defines it, or the last master's `sDefaultCellname`; the
  `shown` collision test takes them too. The `.cel` writer takes them by
  its rule; `tools/build/bookart.py#place_names` reads region names from
  the table, not the Region files.
- D6. `esm-reverts` loses core's excuse: core's rename pairs, the table
  branch in `main`, core's `cell-rename` and `cell-value` in `DEVS`. The
  mod layers' excuse stays until C2; pfp's cell categories and
  `clone-ref` leave `DEVS` with the DEV entries they name (D10).
- D7. The drift half of `cell-names` (`tools/tree/cell_names.py#drift`
  and what only it uses) and its tests go (`plan/261112-1733/D7`).
- D8. Errata. A Cell row names the interior as its last definition on
  core's chain spells it: core's record, else the last master's.
  `tools/build/errata.py#find_cells` falls back to the interior in the
  English dump of the last master that defines it; the hit's `plugin`
  and `directory` are the core plugin that masters that file, so `header`
  and `Plan.sources` keep meaning "the core plugin this record overrides
  through", and every reference's owner is that master. `plan_ref`
  needs no other change. The four rows take the English name and the
  master's RefNums (Evidence); their evidence text names the new
  indices; the `errata.tsv` header ("as core spells it", "core's cell
  holds") says the same. `tools/checks/errata.py` needs no change: the
  prototype patched only `read` and `find_cells`, and the check passed.
- D9. Keep rows follow the revert: the 6 `clash-keep` rows keyed on a
  Spanish interior take the English key and a new pin (adamantiumarmor
  pfp "Cell:int:caldera, hodlismod: armorer" 2f7489176e9b8929;
  areaeffectarrows pfp "Cell:int:suran, desele's house of earthly
  delights" 9faaac0b8d1a7e4c; ebqartifact pfp "Cell:int:sandas ancestral
  tomb" 0cc50e7a28090c3c and "Cell:int:suran, suran slave market"
  232c3a31555dd1b7; lefemmarmor pfp and areaeffectarrows on Desele's
  house, 26bf880e2d3a6899 and cbccda0848db8acb); the `cell-refs-keep` row
  `dbattackScriptOLD` goes; pfp's `cell-parity-keep` row, its
  `overrides.tsv` `cell` row and pfp's cell-override deviation (since
  deleted) go.
- D10. DEV entries say what is true after C1. DEV-CORE-4: cell names show
  through `.cel` rows; Records: none; Cost: a surface that skips the
  `.cel` shows English, console `coc` takes English names, a save from a
  clone build loses its renamed interiors' state or fails to load (H3
  untested). DEV-CORE-2 drops cells. DEV-CORE-19, DEV-PFP-6 and
  DEV-PFP-16 drop their cell halves (DEV-CORE-19 keeps a layer's own
  interiors from `cells.tsv` until C2). Pfp's clone-reference deviation
  goes (since deleted).
- D11. `rename_cell.py`, `cell-stubs`, `cell-refs` and `cell-parity` stay
  until roadmap D1; each passes on the end state. No doc sends anyone to
  `rename_cell.py`: a rename is a table row edit. A clone it writes fails
  `esm-reverts` (`plan/261112-2029/D4`).
- D12. Justfile: one comment. The `cell-stubs` recipe's cite of the clone
  rule becomes "(DEC-0634; empty until roadmap D1 deletes it)"; the
  `tools/checks/runner.py` comment and `check_cell_stubs.py` docstring
  that cite the clone rule take the same words. No recipe changes.
- D13. Core's tables follow the records in commit 2, each by its tool,
  never by hand:
  - `python3 -m tools.checks.player_sex sync --layer core` (all rows;
    `--dry-run` first must refuse 0): 184 rows of
    `layers/core/tables/player-sex-pairs.tsv` take new hashes. Each pair's
    two halves changed together and only in cell slots, so accepting
    them is sound.
  - `python3 -m tools.checks.player_sex_review none --ids
    '26949321972009317085@acompañar' '14406136233904608@acompañar'
    '2682512249265228814@acompañar' --source c1-revert --note "only the
    AiFollowCell cell argument went back to the master's English name;
    the spoken text is unchanged" --layer core`: replaces three `none`
    rows of `player-sex-reviewed.tsv`. The verdict stands: the lines'
    spoken text is unchanged, and a cell argument cannot gender the
    player.
  - No mod-layer table needs a resync: pfp's `player-sex` and
    `player-sex-scan` pass on the end state with its 40 changed result
    scripts (the scan takes the parent's verdict while the text holds).

## Invariants

- I1. After commit 2, `esm-reverts --layer core` passes with no cell
  excuse: every cell value, Cell, path grid, Region name and the two
  settings equal the master's; no DELETED Cell and no live interior or
  interior grid no master defines.
- I2. Every info keeps today's master partner (`plan/261112-2029/D3`),
  and every split line and copy reverts with its original.
- I3. The aligned table changes only by the 18 Region and setting rows,
  which leave it; ids, sources, candidates and coverage are unchanged.
- I4. Each mod layer's records change only as Evidence lists.
- I5. Each `.cel` row is a master's cell, Region or default name; every
  row of today stays with its value.
- I6. Nothing in core names a Spanish cell but the table and text.
- I7. Every plugin file is byte-identical, changed only in cell slots, or
  gone; no file is added.

## Proof obligations

Every PO names the command; the orchestrator runs the `just check` ones.

- PO1 (commit 1). `tests/test_errata_cells.py`: a Cell row on an interior
  core does not define applies to the master's interior, its reference
  owned by the master, and the header masters the core plugin of that
  master. `just build` then `python3 -m tools.build.errata build` write
  errata plugins byte-identical to before (sha256 of each), and
  `python3 -m tools.checks.errata --layer core` reports 0 problems.
- PO2 (commit 2, before the revert). A one-off compare: each of the 17 new
  rows' value equals today's Region record name or `sDefaultCellname`.
- PO3 (commit 2). The revert's log equals the counts under Evidence; the
  body carries it.
- PO4 (commit 2). Leaf diff (`diffcopy.py` of deliverable 0, run against
  `git show HEAD:` files) shows I7 with the Evidence counts and no
  "SUSPECT" line.
- PO5 (commit 2). `python3 -m tools.checks.check_esm_reverts --layer
  core` prints `0 drift`, no `cell-value` or `cell-rename`, the 3 kept
  rows, `player-sex 3963`, `speaker-sex 101`.
- PO6 (commit 2). D13's commands print what Evidence shows, then
  `player-sex` and `player-sex-scan` report 0.
- PO7 (commit 2). `python3 -m tools.tree.cell_names check --layer core`:
  0 problems, 1251 rows. `just build` writes three `.cel` files of 1251
  rows. `bookart --check` 0 problems.
- PO8 (commit 2). Run first, in this order, and stop on any change not
  predicted here: `just align` (I3, by an in-memory compare as
  deliverable 0's `align_cmp`), then `coverage`, `lint`, `notes`,
  `linkmap`, `dupes`, `twins`, `typography`, `said`, `topics`. Each must
  pass with no table edit; a surprise goes to the orchestrator.
- PO9 (commit 2). The errata: `python3 -m tools.checks.errata --layer
  core` 0 problems; the built errata plugin `Morrowind - correcciones
  extra (es)` holds "Suran, Suran Slave Market" with the four doors'
  `key` on Morrowind.esm's RefNums; `errata-base` passes.
- PO10 (commit 2). Unit tests: a Spanish speaker cell in a core record is
  drift (no pairs); `align.texts` yields nothing for a Region or the two
  settings and yields `sStartCellError`; the key rule takes a Region and
  the default name and refuses a non-master region. The drift tests of
  `tests/test_cell_names.py` and the core-pairs tests of
  `tests/test_check_esm_reverts.py` go.
- PO11 (each commit). `just check <layer>` passes for each of the ten
  mod layers (pfp, adamantiumarmor, areaeffectarrows, bcsounds,
  ebqartifact, entertainers, expansion-delay, firemoth, lefemmarmor,
  masterindex); `just precommit` covers only the root layer. Commit 2
  needs the D9 keep rows; `layer-clash`, `load-order` and firemoth's
  `mod-coverage` are first judged here, after the builds.
- PO12 (each commit). `just precommit` passes, with `just digest`,
  `python3 -m tools.checks.doc_paths` and `python3 -m tools.checks.cites`.
- PO13 (each commit). Speed, median of three, before and after, in the
  body: `/usr/bin/time -p python3 -m tools.checks.check_esm_reverts
  --layer core`, `just align`, and `just check`'s receipt total. No
  growth over 1 s; esm-reverts and align should shrink.
- PO14 (commit 2, owner, in game). `just play`, then:
  1. `coc "Seyda Neen, Census and Excise Office"`: the name reads "Seyda
     Neen, Oficina del Censo e Impuestos"; furniture and people once each.
  2. Leave by the door and look back: its tooltip names the Spanish cell.
  3. `coc "Suran, Suran Slave Market"`: "Suran, Mercado de Esclavos de
     Suran", nothing doubled; take the Holding Cell Key from Dranas
     Sarathram (or `player->additem key_Suran_slave 1`) and open a pen
     door with it.
  4. `coc "Monasterio Holamayan"` fails; `coc "Holamayan Monastery"` lands
     in "Monasterio Holamayan".
  5. Walk into the wilderness west of Seyda Neen: the map title reads
     "Región de la Costa Amarga".
  6. World map, hover Ahemmusa Camp: "Campamento Ahemmusa".
  7. A door from an English mod into a formerly renamed interior (F10):
     in Suran, enter "Desele's House of Earthly Delights" by its door
     (PfP and two mod layers edit it). Expect "Suran, Casa de las
     Delicias Terrenales de Desele", the room once, the mods' changes in
     it.
  8. Guild guide: in Balmora's Mages Guild, travel with Masalinie Merian
     to Vivec; the list and the arrival read "Vivec, Gremio de Magos".
  9. A cell-filtered line: in "Balmora, Gremio de Magos", ask a guild
     member about "tareas". The answer is one of the two lines filtered
     on that cell (`Morrowind (es)/31_Dialogue/3532_tareas.json`), not a
     generic one.
  10. Save, quit to menu, load the save: the cell name and position hold.
  A name in English, anything doubled or a broken step fails the slice.

## Deliverables beside the code

Who writes: the orchestrator writes DECISIONS.md, GUIDELINES.md,
ROADMAP.md, README.md and the justfile. The implementer writes the rest,
the research folder and `docs/research/README.md` included.

- 0 (commit 2, implementer). Finding F13 in
  `docs/research/2-cel-cell-names/findings.md`: the revert's counts, the
  shallow-copy trap, the leaf diff, the check-set run, the mod-layer,
  clash, errata and align results, the region coupling with firemoth; the
  folder `experiments/c1-revert/` with `revert.py`, `diffcopy.py`,
  `align_cmp.py` and the generation compare.
- DECISIONS, GUIDELINES (commit 2, orchestrator): the texts under "Owner
  texts" below, once the owner approves.
- DIGEST (commit 2, implementer), from a scratch script over today's
  51183 bytes:
  - The clone rule's line becomes "- A cell keeps its master's name in every
    record and cell value; its Spanish name is a `cell-names.tsv` row the
    `.cel` shows. No clone, DELETED cell or stub. (DEC-0634)": 204 to 168
    bytes.
  - The DEC-0014 line reads "fix a wrong label by its `cell-names.tsv`
    row": 273 to 229.
  - The DEC-0236 line drops "; a Spanish filter covers exactly its
    English's cells": 224 to 171.
  - The DEC-0184 line's "`sDefaultCellname` is" becomes "shows as": 184
    to 190.
  - The `esm-reverts` line's "(renames pass, counted)" becomes "(topic
    renames and a mod layer's cell renames pass, counted)": 252 to 289.
  - The mod-plugin line drops "clones, ": 396 to 388.
  - Net -98: 51085 bytes, 115 free; every line under 400 characters.
- TOOLING (commit 2, implementer): TOOL-0633's until-clause names C2 for
  the mod layers only; TOOL-0630 drops its drift clause; TOOL-0623's Why
  cites DEC-0634, not the clone rule; TOOL-0502's last sentence says
  `rename_cell.py` is retired by DEC-0634 and goes at roadmap D1.
- `docs/checks.md` (commit 2): `cell-stubs` Rule DEC-0634, empty until
  roadmap D1; `cell-refs` Fix and the "Common record edits" line name a
  table row; `cell-parity` Rule drops DEC-0236's filter clause;
  `cell-names` loses its drift half; `esm-reverts` Guards say core's
  renames are gone; `errata` notes D8.
- Other stale text (commit 2): `docs/DEVELOPMENT.md`'s rename line;
  `tools/checks/coverage.py`'s docstring ("cell names by
  rename_cell.py"); the `tools/tree/align.py#PAIR_FIELDS` comment
  ("cell names are translated"); `tools/edit/batch.py`'s comment that
  cell renames go through `rename_cell.py`; `tools/mods/cells.py`'s head
  comment (the parent renames no interior after C1; the mapping stays
  until C2 and is the identity); `layers/core/tables/case-exceptions.tsv`:
  the `policy Cell names` row's note (a row edit, not `rename_cell.py`),
  the `type Region` row goes (no Region is text after D4, and
  `tools/terms/glossary.py#stale_case_rows` reads only `name` rows, so
  nothing flags it), the `gmst` row narrows to `^sStartCellError$` and
  its note drops `rename_cell.py`; the `errata.tsv` header (D8); the DEV
  entries of D10; `STATUS.md`.
- Research doc (commit 2, implementer): roadmap C1 checked with this
  plan's cite and counts; "one iterator" replaced by D2; D1's line no
  longer replaces the clone rule; the Unscoped item closed; the ledger and
  `docs/research/README.md`'s Next.
- `STATUS.md` (each commit): the `.cel` section; the "No-op records" item
  says cell, path grid, Region and cell-setting records are excepted
  (DEC-0634), its count unchanged (none of them is a no-op today); firemoth's Region shows
  English until C2; no release before C2 and E1 (owner call 2); the
  "Solstheim, Domo" note may now be a row edit.
- E1's release-note line, drafted for that slice: "Esta versión devuelve
  a cada celda su nombre original y muestra el nombre en español con
  archivos .cel. Las partidas guardadas con la 0.0.7 o anteriores pueden
  perder el estado de los interiores renombrados o no cargar: empieza
  una partida nueva."

## Owner texts

The new and reworded entries, for the owner in one place. DEC-0634 is
the next free number (0634 today).

New entry, replacing the clone rule:

> ## DEC-0634. A cell keeps its English name; the `.cel` shows the Spanish (2026-11-12)
>
> Rule: Every Cell, path grid and Region, `sDefaultCellname`,
> `sStartCell` and every cell value (speaker cells, cell filters, script
> cell arguments, door, travel and AI targets) keeps its master's name.
> A cell's Spanish name is its row in the layer's `cell-names.tsv`, keyed
> on the last master's spelling; the build writes it to the plugin's
> `.cel`. A rename edits the row. No clone, DELETED cell or stub, and no
> record that only restates its master.
>
> Why: OpenMW shows a `.cel` row wherever it shows a cell name, and
> merges an English plugin's interior edits into the cell (research/2
> F3, F6). A clone doubled every renamed interior under a mod that edits
> it (F10) and needed stubs and checks to hold.
>
> Rejected:
> - Spanish clones beside DELETED records (the old clone rule): doubled interiors.
> - Region names kept Spanish in the records: a mod's English region
>   filter stops matching (research/2 D3).
> - A converter for saves made on a clone build (research/2 D2).

DEC-0351: Rule (1) goes; (2) and (3) become (1) and (2) (no live cite
names them by number); Why: "this is DEC-0348(3) applied to info order
and the two expansions, neither of which masters the other."

DEC-0202, Rule's last sentence: "Records byte-identical to their last
English master stay until coverage is settled (STATUS "No-op records"),
save cell, path grid, Region and cell-setting records (DEC-0634)."

DEC-0014, Rule's second sentence: "One place, one name: when the label is
wrong, edit its `cell-names.tsv` row and the rest follows."

DEC-0184, Rule's third and fourth sentences: "Two families keep their
case (the `gmst` rows of `layers/core/tables/case-exceptions.tsv`): the
`sKeyName_` key caps, and `sStartCellError`, which quotes the start
cell's shown name verbatim. `sStartCell` and `sDefaultCellname` are cell
names (DEC-0634); "Tierra salvaje", the default's shown name, is a common
noun phrase." Why's last clause: "a cell name is shown verbatim."

DEC-0236, Rule: drop "A Spanish filter covers exactly what its English
covers (`just cell-parity`);". Why: "Siblings share the prefix on the
map and in prose, so a family of rooms reads as one place. Until C1 the
prefix also kept the filters, GetPCCell and ShowMap covering the right
cells (openmw f4bec414, apps/openmw/mwdialogue/filter.cpp)." Rejected
drops "Widening the filters: a filter names one prefix."

DEC-0626, Rule (1): "A Cell row names an interior as its last definition
on core's chain spells it (core's record, else the last master's) and
one of its references by `refr_index`, and sets that reference's `key`."

GUIDELINES "What never changes", the cell item: "Cell names are ids too:
doors, path grids, AI packages, dialogue filters and scripts name a cell
by its English name, as the masters do. A cell's Spanish name is its row
in `layers/core/tables/cell-names.tsv`, which the `.cel` files show;
edit the row, never a record (DEC-0634)."

## Out of scope

- OOS1. The mod layers' mapping code, `cells.tsv` and their `.cel` files
  (C2). Their mapping is the identity after C1.
- OOS2. Deleting `rename_cell.py`, `cell-stubs`, `cell-refs`,
  `cell-parity` and their keep files (roadmap D1).
- OOS3. The release note and `LEEME.txt` (E1); drafted above.
- OOS4. Script bytecode (DEV-CORE-2); OpenMW compiles the source.
- OOS5. `speaker_cell` in align's pairing fields (FU1).

## Accepted risks

- AR1. Between commit 2 and C2, firemoth's Region shows "Firemoth
  Region". No release falls between (owner call 2).
- AR2. A surface that skips the `.cel` shows English: a Lua mod reading
  `cell.name`, a console message (research/2 D1).
- AR3. Saves from 0.0.7 lose the renamed interiors' state or fail to load
  (research/2 D2 A; H3 untested).
- AR4. `rename_cell.py` still runs until roadmap D1; anything it writes
  fails `esm-reverts`.
- AR5. The revert script patches the check's partner choice to read it;
  it runs once, and I1 and I7 prove its output.

## Rejected ideas

- RI1. An iterator refactor of `esm-reverts` before the revert: the
  restore runs once and the strict check proves it; the prototype reached
  0 drift without it.
- RI2. Leaving regions and the two settings for C2: five core values name
  a region, and a value cannot revert apart from its record.
- RI3. Taking Region out of the text fields for core only: `align.texts`
  has no layer.
- RI4. Coverage-keep rows for the 18 Region and setting records: an
  exception file for the end state.
- RI5. The 17 rows in their own first commit: the drift half fails them
  twice, and teaching it region rows is code commit 2 deletes.
- RI6. Keeping the no-op records (the clone rule's rejected idea, DEC-0202):
  nothing reads them after D4, and the check proves them equal.
- RI7. Keeping the Suran pen keys as a record of core instead of the
  errata: core keeps the master's values (DEC-0348(3)).

## Pivots worth pitching

- P1. D2 replaces the roadmap's "one iterator".
- P2. The clone rule and DEC-0351(1) go at C1, not roadmap D1: from commit 2
  their Rule is false. Roadmap D1 then only deletes code.
- P3. Region names leave the text fields at C1 for every layer, pulling
  firemoth's Region out one slice before its `.cel` exists (AR1).

## Owner calls

1. Approve the texts under "Owner texts": DEC-0634 and the DEC-0351,
   DEC-0202, DEC-0014, DEC-0184, DEC-0236, DEC-0626 and GUIDELINES
   rewordings. For DEC-0236, recommend keeping the "<Prefix>, <Parte>"
   naming shape as a style rule. Rejected: deleting DEC-0236, which lets
   new names drift from their siblings on the map.
2. No release between commit 2 and C2 plus E1. Recommend holding.
   Rejected: releasing after C1 alone, with firemoth's Region in English
   and no save note.

## Could not establish

- What a 0.0.7 save loses (H3 untested).
- Whether a screen outside F3's list shows a raw cell name (the
  saved-game list is the likeliest).
- The checks of PO8 on the end state: they read the aligned table or the
  build on disk. Their inputs change only in cell slots and the 18 rows,
  so none is expected to move. The same holds for the mod layers'
  `layer-clash`, `load-order` and firemoth's `mod-coverage` (PO11).
- Speed of `just check` as a whole.

## Commit progress

- [x] Commit 1. feat(errata): a Cell row may name an interior core does
  not override. D8's `find_cells` fallback only (the rows still name the
  clone); PO1, PO11 to PO13.
- [x] Commit 2. feat(cells): core's cells go back to their English names.
  D2 to D7, D8's rows and header, D9 to D13; PO2 to PO14; every
  deliverable.

## Follow-ups

- FU1. `speaker_cell` can join `align.PAIR_FIELDS`; measure the pairing
  change first.

## Implementation discretion

How the revert script reads the check's partner choice; the experiment
folder's layout; whether `CellPairs` keeps an empty core branch.
