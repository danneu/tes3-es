# Findings

### F1 -- OpenMW's cell-name map is display-only and sits behind one tag

- Status: source reading; not run in game.
- Date and investigator: 2026-11-12, orchestrator session.
- Commit and worktree state: tes3-es d6c3e8ff; `references/openmw` f4bec41.
- Commands, inputs, or reproduction:
  `rg -n "translateCellName|sCell=|getCellName\(" references/openmw --glob '*.cpp'`,
  then read each hit.
- Observation:
  - Loading. `apps/openmw/engine.cpp` calls
    `components/translation/translation.cpp#Storage::loadTranslationData`
    once per content file. It reads `<content file stem>.cel` beside the
    `.top` and `.mrk` files, through the game's encoder. Each line is
    `key<TAB>value`. The map is a `std::map` with `std::less`, filled with
    `emplace`, so keys are exact and case-sensitive and the first row for
    a key wins.
  - Lookup. `Storage::translateCellName` returns the value for a key, or
    the key itself when there is no row.
  - Callers. Only two:
    `apps/openmw/mwgui/windowmanagerimp.cpp#WindowManager::onRetrieveTag`,
    for the tag `#{sCell=<name>}`, and the Lua property `displayName` in
    `apps/openmw/mwlua/cellbindings.cpp`.
  - Where the tag is used: the door tooltip
    (`apps/openmw/mwclass/door.cpp#Door::getDestination`), the HUD cell
    name (`mwgui/hud.cpp`), the map title and world-map markers
    (`mwgui/mapwindow.cpp`), the travel window (`mwgui/travelwindow.cpp`)
    and the save dialog (`mwgui/savegamedialog.cpp`). A local-map door
    marker takes its name from `Door::getDestination`
    (`mwworld/worldimp.cpp`, the door marker visitor), so it carries the
    tag too.
  - What the tag receives: `mwworld/worldimp.cpp#World::getCellName`. For
    an interior or a named exterior that is the cell's name. For an
    unnamed exterior it is the region's name, then the default cell name.
  - What does not use the map: script cell arguments and `GetPCCell`
    (`mwscript/cellextensions.cpp`), the dialogue Cell filter
    (`mwdialogue/filter.cpp`), the `%cell` text define
    (`components/interpreter/defines.cpp`,
    `mwscript/interpretercontext.cpp#InterpreterContext::getCurrentCellName`)
    and a console message in `mwscript/miscextensions.cpp`. These all read
    the cell's own name.
  - `rg -c -i "[%^]cell\b" layers/core/plugins --glob '*.json'` finds no
    use of the `%cell` define in the core plugins.
- Inference: a cell can keep its English id while every interface surface
  shows a Spanish name from a `.cel` row. Scripts and filters keep working
  on the English name with no rewriting.
- Competing interpretations: a surface may build its caption some other
  way that this search missed; only a game run shows that (T1).
- Uncertainty: the search covered `apps/openmw`. It did not cover Lua
  scripts shipped in `files/data`, which may show `cell.name`.
- Next action: T1.

### F2 -- what the tree holds today because cells are renamed (first pass)

- Status: partial; T2 completes it with counts.
- Date and investigator: 2026-11-12, orchestrator session.
- Commit and worktree state: tes3-es d6c3e8ff.
- Commands, inputs, or reproduction:
  `rg -n -i "cell" docs/checks.md`,
  `rg -n "^## (DEC-0351|DEC-0014)" -A 12 docs/DECISIONS.md` and the
  same for the clone rule (gone at C1, DEC-0634),
  `rg -l -i "rename_cell|cell_refs|cell_parity|cell.stubs|cells\.tsv" tools --glob '*.py'`.
- Observation:
  - Rules: the clone rule (a renamed interior is a clone plus DELETED records by
    RefNum, with a stub per expansion) and DEC-0351(1) (how a clone is
    compared with the masters).
  - Checks in `docs/checks.md`: `cell-stubs`, `cell-refs`, `cell-parity`,
    with the keep files `cell-refs-keep.tsv` and `cell-parity-keep.tsv`.
    `esm-reverts` passes "mapped renames".
  - Tools: `tools/edit/rename_cell.py`, `tools/checks/check_cell_stubs.py`,
    `tools/checks/cell_refs.py`, `tools/checks/cell_parity.py`,
    `mods/cells.py` (deleted at C2), `tools/mods/renames.py`, and the mod layers'
    `cells.tsv`. Other files under `tools/` matched the search and are not
    yet read.
  - Size: `1/F9` counted 10,921 references that `Bloodmoon (es)` owns as
    clone copies, against 11,005 it takes from `Bloodmoon.esm`.
  - TOOL-0370 already names a plugin's `.cel` companion by its stem.
- Inference: `.cel` would delete the clones, the DELETED cells, the stubs
  and `cell-stubs`, and remove the reason for `cell-parity` and for the
  rewriting half of `cell-refs`. Which tools shrink and which go is not
  established.
- Uncertainty: no counts for Morrowind or Tribunal; the role of each
  matched tool is unread.
- Next action: T2.

### F4 -- inventory of what renamed cells cost today

- Status: complete for the core layer and the mod sources; read-only.
  Nothing ran in game.
- Date and investigator: 2026-11-12, subagent.
- Commit and worktree state: tes3-es d42c99ac; `layers/` clean; only
  `docs/research/` is dirty. HEAD moved from d6c3e8ff during the run;
  `git log d6c3e8ff..d42c99ac` touches no core plugin, mod cell table
  or `errata.tsv`. `references/openmw` f4bec41. English dumps
  in `tmp/en/` from `just align`.
- Commands, inputs, or reproduction: six read-only Python scripts whose
  logic [f4-inventory.md](f4-inventory.md#reproduction) records
  (`f4_counts.py`, `f4_map.py`, `f4_crosscheck.py`, `f4_slots.py`,
  `f4_refs.py`, `f4_mods.py`); `python3 -m tools.checks.check_cell_stubs`;
  `python3 -m tools.checks.check_esm_reverts`;
  `rg -l -i "rename_cell|cell_refs|cell_parity|cell.stubs|cells\.tsv|clone" tools tests justfile`;
  `rg -n -i "cell" docs/checks.md docs/DIGEST.md`; reads of the OpenMW
  files named below.
- Result or artifact paths: [f4-inventory.md](f4-inventory.md) holds
  every table: counts, the name table, collisions, surfaces, the tool
  inventory with verdicts, the cell values, and suggested slices.
- Measurements or examples (core layer, Morrowind / Tribunal /
  Bloodmoon):
  - Renamed interiors: 1196 distinct (1021 / 92 / 83), plus 4 stub
    records for 3 cells. 132 of the 1328 English interiors keep their
    name.
  - DELETED Cell records: 1200 (1021 / 94 / 85), deleting 172,775
    references; the clones own the same 172,775 references
    (147,198 / 14,656 / 10,921). `cell-stubs: 0 missing, 0 orphan`.
  - Named exteriors: 38 distinct English names translated over 49
    records (26 names in 30 records / 0 / 12 in 19); 57 named-exterior
    names kept.
  - Exterior overrides: 383 records, of which 355 carry 1079 door
    references. Live English-named interiors: 37; 20 are door retargets,
    17 carry nothing.
  - Clone path grids: 1111. Door destinations naming a clone: 2249.
    Travel and AI cells naming a clone: 23.
  - Regions: all 16 names translated in Region records (9 / 1 / 6), and
    Firemoth's in its layer; `sDefaultCellname` "Tierra salvaje" in
    `Morrowind (es)/01_GameSetting.json`.
  - esm-reverts: `excused: cell-rename 1354 (DEV-CORE-4)`, 1200 of them
    the DELETED records.
  - Superseded by F12, which pairs infos as `esm-reverts` does. Cell
    values that differ from their master slot: 1965 (1450
    `speaker_cell`, 150 NotCell, 105 GetPCCell, 131 ShowMap, 108
    PositionCell, 20 AiFollowCell, 1 PlaceItemCell); 2898 equal; 1050
    more in twins and re-created infos that no master holds by id.
  - Mod sources: PfP edits 202 vanilla interiors and holds 825
    `speaker_cell` and 81 Cell/NotCell values; Firemoth adds 10
    interiors and AreaEffectArrows 1, named in their `cells.tsv`.
- Observation:
  - No English -> Spanish cell table is tracked for core. The map lives
    in the records, and three code paths derive it:
    `tools/checks/cell_parity.py#pair_cells`,
    `tools/checks/check_esm_reverts.py#clone_map` (reused by
    `mods/cells.py`, `World.clones`) and `tools/mods/renames.py#Maps`.
    The `cell_parity.py` docstring rejects a committed table because
    "a table would drift". The only tracked rows are the mod layers'
    `cells.tsv` (10 and 1 rows).
  - `pair_cells` yields 1249 rows that differ from their key: 1194
    interiors, 38 exteriors, 16 regions, the default name. `clone_map`
    agrees on all 1194 interiors, and the 843 doors the plugins override
    by vanilla RefNum agree too. Two Bloodmoon interiors pair by no
    method ("Vor Lair, Interior", "Vor Lair, Chambers of Alta Vor"):
    their English records are empty and no door leads to them.
  - Collisions: no English key needs two Spanish names, no two keys
    differ only by case, and no Spanish name serves two keys. 189 keys
    need no row. No core record and no pinned mod source writes a
    master's cell name with other capitals, and no table row differs
    from its key only by case.
  - Region names and `sDefaultCellname` are cell values too:
    `World::getCellName` returns them for unnamed exteriors
    (`apps/openmw/mwworld/worldimp.cpp`), and both the GetPCCell and Cell
    filter paths and `WorldModel::findCell` (`PositionCell`) read them
    (`apps/openmw/mwworld/worldmodel.cpp`). Five vanilla values name a
    Spanish region or the default today (3 `speaker_cell`, 2
    `PositionCell`).
  - `sStartCell` holds "Caverna del Encarnado", and OpenMW never reads
    it: `rg` finds it only in `apps/opencs`.
  - esm-reverts skips exactly what cell-parity guards: `speaker_cell` is
    not in `INFO_IDS`, `norm_filters` drops Cell/NotCell filters, and
    GetPCCell/ShowMap literals are left to cell-parity (TOOL-0478).
  - Superseded by F11, whose second reading corrects this list. Eight
    tools read Spanish place names from Cell records for text
    work. The hub is `tools/checks/spell.py#record_texts`, which feeds
    spell, variety, typography, replace and batch. The others are
    `sentence_case.py#sign_names`, `protect.py`, `name_forms.py`,
    `glossary.py`, `changed.py`, `bookart.py#place_names` and
    `errata.py#find_cells`. The 4 errata Cell rows key the clone's own
    `refr_index` (54811 and up), not Morrowind.esm's (351918 and up).
  - `tools/voice/*` holds no cell name or key. Its "clone" hits mean
    voice cloning. No `%cell` define appears in the masters or in any
    pinned mod (`rg -a`).
  - No mod layer renames a cell core maps, which answers F7's question.
    The `cells.tsv` rows name only interiors the mod adds:
    `mods/cells.py` (`World.own_problems`) refused a row for a cell the
    masters or core hold, and `World.exterior_name` refuses a mod that
    renames a master's exterior.
- Inference:
  - No surface needs the cell id itself to be Spanish, so gate G1's T2
    condition holds. The text tools are not blockers, but they must read
    the table before the records revert. Otherwise, with the clones
    gone, they silently stop seeing the Spanish names: spell loses them,
    `sign_names` returns almost nothing (so `sentence_case` would recase
    the banners), and protect lists no place names.
  - A complete table can be produced mechanically today, plus two hand
    rows. Under `.cel` the table is the source, so the "would drift"
    reason inverts: the records stop holding the names.
  - Cell values revert from their master slots, not through the table: a
    prefix value has no row.
  - cell-parity and cell-refs can go once esm-reverts compares every
    cell value with the master. cell-stubs, `rename_cell.py` and the
    clone half of esm-reverts, `cells.py` and `overlay.py` go with the
    clones. PfP's Holamayan NotCell deviation, its override row and its keep row lose their
    reason.
  - Regions and the default name need an owner choice between keeping
    them translated in the records (no rows, 5 values stay Spanish) and
    reverting them with 17 rows (every value equals its master, as H4
    wants). Neither blocks.
- Competing interpretations: the 154 non-DELETED `cell-rename` excuses
  come from subtraction, not from a count by kind. The 17 empty
  English-named interiors and Tribunal's 14 empty exteriors may exist
  for something other than renames; the clone rule kept them as
  unverifiable.
- Uncertainty: whether any interface shows a region name outside the
  `#{sCell=...}` tag (T1). The mod layers' generated plugins were not
  built; their counts come from the pinned sources. TOOL-0584's mention
  of a DELETED cell was not reread.
- Next action: ask the owner for the region option; T1. F7 settles how
  rows combine. A draft slice order is in
  [f4-inventory.md](f4-inventory.md#7-slices-the-inventory-suggests).

### F7 -- how `.cel` files and their rows combine

- Status: source reading; not run in game. Numbered ahead of F3 to F6,
  which the task ledger reserves for T1 to T4.
- Date and investigator: 2026-11-12, orchestrator session.
- Commit and worktree state: tes3-es d6c3e8ff; `references/openmw` f4bec41.
- Commands, inputs, or reproduction: read
  `references/openmw/apps/openmw/engine.cpp` (the "Load translation data"
  loop), `components/translation/translation.cpp` and
  `components/files/multidircollection.cpp#MultiDirCollection::MultiDirCollection`;
  read the docstring of `tools/links/phrase_forms.py`.
- Observation:
  - Rows. The engine loads one `.cel` per content file, in content order,
    into one shared map with `emplace`. So rows from every plugin's file
    combine, and for a key that two files hold, the file of the plugin
    that loads first wins.
  - Files. A `.cel` is found by name among the top level of every `data=`
    folder, not inside a BSA. When two folders hold the same file name,
    the later folder's file replaces the earlier one whole.
  - Missing file. `Storage::loadData` does nothing when the file does not
    exist, and logs nothing. It throws only when the file exists and
    cannot be opened. A line with no tab, an empty key or an empty value
    is skipped.
  - The `.top` files already work this way, and
    `tools/links/phrase_forms.py` writes the whole table into every
    plugin's file so that each plugin works alone and no two can
    disagree.
- Inference:
  - The same build rule fits `.cel`: one table per layer, inherited down
    the ancestry, written whole to each of the layer's plugins.
  - A mod layer can add rows for its own cells but cannot change the
    shown name of a cell its parent already maps, since core loads first.
    If a mod must rename a core cell, that needs a rule (T2 says whether
    any does).
  - A player who drops a `.cel` loses only shown names. Nothing else
    reads the map (F1).
- Uncertainty: whether a `.cel` whose content file is not in the load
  order is ever read was not traced; the loop suggests not.
- Next action: T1 confirms the file loads at all; fold these rules into
  the build slice once G1 passes.

### F3 -- T1: a `.cel` row shows on every screen checked

- Status: run in game by the owner; all twelve checks passed.
- Date and investigator: 2026-11-12, the owner in game, walked one check at
  a time with the orchestrator session, which recorded the answers.
- Commit and worktree state: tes3-es d42c99ac with other sessions'
  uncommitted edits; the playtest profile in `tmp/playtest/` and the
  `out/` build of 2026-11-12, not rebuilt for the test. OpenMW 0.52.0,
  revision a042cd34d8 (`openmw --version`). The source reading in F1 and
  F7 is of 0.51.0, f4bec41.
- Commands, inputs, or reproduction:
  [experiments/f3-smoke/STEPS.md](experiments/f3-smoke/STEPS.md), with
  the file `experiments/f3-smoke/build.py` writes.
- Measurements or examples: what the owner reported per check.
  - 1, HUD in the exterior: `Seyda Neén [cel 1]`.
  - 2, world-map marker: `Seyda Neén [cel 1]`.
  - 3, door tooltip going in: `Seyda Neen, Taberna [cel 2]`.
  - 4, local-map door marker: `Seyda Neen, Taberna [cel 2]`.
  - 5, HUD and map title inside: `Seyda Neen, Taberna [cel 2]`.
  - 6, door tooltip going out: `Seyda Neén [cel 1]`.
  - 7, save dialog: `Seyda Neen, Taberna [cel 2]`.
  - 8, control: the lighthouse door reads plain `Seyda Neen, Faro`.
  - 9, travel window, from a screenshot: `Balmora [cel 4]`, then Vivec,
    Suran, Gnisis, plain. The order is not alphabetical.
  - 10, `Addamasartus`, a cell no plugin of ours holds: `Cueva
    Addamasartus [cel 3]` on the door, the HUD and the map title.
  - 11, region name north of town: `Costa Amarga [cel 5]`.
  - 12, console: `coc "Addamasartus"` moves the player into the cave;
    `coc "Cueva Addamasartus [cel 3]"` fails.
  - `--start "Seyda Neen"` placed the player in the exterior.
- Observation: every screen in H1's list showed the row's name. A key
  with a comma, a key with an accent and a value with an accent all
  matched and displayed. A key in the wrong case matched nothing. The
  engine still finds a cell only by its own name.
- Inference:
  - H1 is confirmed on these screens. `Morrowind (es).cel` loads from a
    `data=` folder other than the plugin's, under that name.
  - A cell that only a master defines takes its shown name from a row
    alone, so the migration needs no cell record to carry a name.
  - A region name passes through the map (H5, first half; D3's
    condition for B).
  - The travel list follows the record's order, not the shown names, so
    a Spanish name does not reorder it.
- Competing interpretations: none for the marks; no record holds them.
- Uncertainty: checks 1 to 8 and 10 to 12 are the owner's word that the
  screen matched the expected text, not screenshots. Check 11's answer
  was a bare "that" after a message that named both outcomes; the owner
  did not correct the reading when asked. Not checked: the rest and
  wait dialog, the loading screen, a Lua mod, a journal or dialogue
  text that names a cell.
- Next action: T4, then gate G1.

### F6 -- T4: an English plugin's cells merge and keep their Spanish names

- Status: run in game by the owner; all four checks passed.
- Date and investigator: 2026-11-12, the owner in game, walked with the
  orchestrator session, which recorded the answers.
- Commit and worktree state: as F3; OpenMW 0.52.0, revision a042cd34d8.
  Another session rebuilt `out/core` at 17:19 and the first launch failed
  on the missing errata plugin; `python3 -m tools.build.errata build`
  restored it before the run.
- Commands, inputs, or reproduction:
  [experiments/f6-mod/STEPS.md](experiments/f6-mod/STEPS.md), with the
  plugin and rows `experiments/f6-mod/build.py` writes. The plugin
  masters only `Morrowind.esm` and loads after every plugin of ours.
- Measurements or examples: what the owner reported.
  - `coc "Addamasartus"`: lands in the cave; the added crate is there;
    the map title reads `Cueva Addamasartus [cel 3]`; "one of each thing"
    near the entrance, nothing doubled.
  - `coc "Ahemmusa Camp"`: lands in the camp; the map title reads
    `Campamento Ahemmusa [cel 7]`.
  - World-map marker of the camp: `Campamento Ahemmusa [cel 7]`.
  - `coc "Campamento Ahemmusa"`: fails.
  - `coc` does not trigger the HUD's name fade-in, so the map title
    stood in for it.
- Observation: a plugin that edits an interior under its English name
  adds to the cell the player enters under the row's Spanish name. A
  plugin that re-declares a named exterior takes the cell's own name back
  to English, core's Spanish record name stops working as a cell name,
  and the row still shows Spanish.
- Inference: H2 is confirmed for a cell with no clone, which is every
  cell after the migration. H5 is confirmed: with rows keyed on English
  names, a later plugin cannot turn a shown exterior name back to English,
  as it does today.
- Uncertainty: the owner did not mention the lantern. The doubling check
  covered the entrance only, by eye. The test plugin is ours, not a real
  mod.
- Next action: gate G1.

### F8 -- what `pair_cells` derives against F4's snapshot

- Status: observed once, by the subagent that drafted `plan/261112-1733`;
  no second reader.
- Date and investigator: 2026-11-12, a drafting subagent.
- Commit and worktree state: d42c99ac, with other sessions' uncommitted
  work in the tree.
- Commands, inputs, or reproduction: a scratch script (not kept) that
  loads the masters' dumps in `tmp/en/` and core's plugins into
  `tools/checks/cell_parity.py#World`, calls `pair_cells`, and spells
  each pair as the records spell it.
- Measurements or examples: 1246 pairs whose names differ: 1194
  interiors, 38 named exteriors, 13 region names and "Wilderness". On
  interiors and named exteriors it equals
  [experiments/f4-core-cel.tsv](experiments/f4-core-cel.tsv) row for row
  (1232 rows). With F4's two hand rows that is 1234.
- Observation: `pair_cells` returns lower-cased names, so a `.cel` key
  must take its spelling from the records. It does not reach "Mournhold
  Region", "Solstheim, Brodir Grove Region" or "Thirsk Region"; F4 read
  region names from the Region records. The two unpaired English
  interiors are the Vor Lair cells F4 names, and the two Spanish
  interiors no pair claims are "Guarida Vor, Interior" and "Guarida Vor,
  Cámaras de Alta Vor". No two cells would show the same name.
- Inference: F4's interior and exterior rows hold up under a second
  derivation. Region rows, if D3 selects B, come from the Region records
  and the setting, not from `pair_cells`. Roadmap A1's table is the 1234
  rows.
- Uncertainty: the script was not kept; the plan's PO1 repeats the count
  inside the check.
- Next action: the owner's calls on `plan/261112-1733`.

### F9 -- no reachable cell carries a table key today

- Status: observed twice by scratch replays that agree, then a third
  time by the kept script (see the rerun below).
- Date and investigator: 2026-11-12; the subagent that drafted
  `plan/261112-1826`, then its reviewer, independently.
- Commit and worktree state: a9c2e746; the reviewer read the built JSON
  under `tmp/` from that evening's build, not HEAD exactly.
- Commands, inputs, or reproduction: each script replays a load order
  over the built plugins, keeps each Cell record's and reference's last
  state as the engine does, and asks which cells whose own name is a key
  of `layers/core/tables/cell-names.tsv` a player can reach.
- Measurements or examples:
  - Playtest order, every layer on: no exterior grid's last name is a
    key, exactly or case-folded. All 1196 interior keys are cells last
    declared DELETED. None holds a live reference; no live door and no
    travel destination names one.
  - Shipped default, the official plugins' Spanish riders off: 24 live
    references sit in emptied English interiors (the adamantium pieces
    in `Vivec, Ralen Tilvur: Smith`, for one), and one live door leads
    from the plugin-added `Vivec, Aradraen: Fletcher` to `Vivec, Foreign
    Quarter Lower Waistworks`. Both ends are reachable only from an
    emptied cell.
- Observation: OpenMW 0.51 keeps a DELETED cell in its store
  (`references/openmw/apps/openmw/mwworld/esmstore.cpp` calls
  `eraseStatic`, which `Store<ESM::Cell>` does not override). So the
  emptied English interiors exist, and a `.cel` row would name them.
- Inference: shipping core's `.cel` files before the revert changes no
  name a player reaches by play. It changes the name shown in an emptied
  English interior, reached by console or through an untranslated
  plugin; that room is already broken. The riders-off case also shows
  the fault this doc removes arising in the shipped default, with an
  official plugin on and its Spanish layer off.
- Uncertainty: a source reading of 0.51, and the owner plays 0.52.
  Script `PositionCell` targets, region names and the default name were
  not replayed. A player's own plugins are outside it.
- Next action: `plan/261112-1826`, on the owner's go-ahead.
- Rerun, 2026-11-12, on the tree of `plan/261112-1826`'s commit after
  `just check` rebuilt every layer (the table at f3547683, 1234 rows).
  The reviewer's script is kept as
  [experiments/f9-replay/replay.py](experiments/f9-replay/replay.py);
  its docstring gives the command. Both orders gave the counts above:
  no exterior grid, no live interior key, 1196 interior keys present
  and DELETED, none respelled; with every layer on, no live reference,
  door or travel destination; with the riders off, 24 live references
  and the one door. The 24 come from adamantiumarmor (9),
  AreaEffectArrows (5), LeFemmArmor (4), entertainers (3), bcsounds (2)
  and EBQ_Artifact (1).
- Superseded in part by F10: in OpenMW the English interiors are not
  emptied. The replay models the records, not what OpenMW reads of
  them.

### F10 -- OpenMW reads none of a DELETED cell's reference deletions

- Status: observed in game once, and explained by a byte reading of the
  built plugin against the pinned source. The source step is a reading,
  not a run.
- Date and investigator: 2026-11-12; the owner in game (OpenMW 0.52,
  `just play`), then the orchestrator.
- Commit and worktree state: the tree of `plan/261112-1826`'s commit,
  before it was committed.
- Commands, inputs, or reproduction: in game, `coc "Seyda Neen,
  Arrille's Tradehouse"`, then `tcl` to fly. On the built plugin,
  `python3 docs/research/2-cel-cell-names/experiments/f9-replay/subs.py
  "out/core/Morrowind (es).esp" "Seyda Neen, Arrille's Tradehouse"`.
- Observation:
  - The owner landed under the staircase of a fully furnished Arrille's
    Tradehouse, with its NPCs, and fell through the floor. The map
    title read "Seyda Neen, Taberna de Arrille".
  - The DELETED cell's record is written as `NAME DATA WHGT AMBI DELE`,
    then `FRMR NAME DELE` for each reference.
  - `references/openmw/components/esm3/loadcell.cpp#Cell::loadNameAndData`
    accepts `DELE` only among `NAME` and `DATA`; it stops at `WHGT`.
    `#Cell::loadCell` then stops at the `DELE` and saves the reading
    position there. `#Cell::getNextRef` returns at once when the next
    subrecord is not `FRMR`.
  - The owner then ran `coc "Seyda Neen, Taberna de Arrille"` and
    landed inside the front door, facing Arrille, as after walking in.
    So the clone and the English cell are two cells, and only the
    clone's doors have doors that lead back to it.
  - The English cell looked darker than the clone. Its DELETED record
    carries an all-zero `AMBI` (ambient, sunlight and fog), which
    `#Cell::loadCell` reads before it stops, so the record blacks out
    the master's lighting; only the room's own lights show.
- Inference: OpenMW does not see the cell as deleted and reads none of
  the record's references, so no reference of the English master is
  deleted. Every renamed interior exists twice in OpenMW: the Spanish
  clone, and the English original in full. This has held since the
  clones began; play never reaches the English one, so nobody saw it.
  The `coc` landing spot is the first static's position
  (`references/openmw/apps/openmw/mwworld/worldimp.cpp#World::findInteriorPosition`),
  since the room's doors lead to cells whose doors lead back to the
  clone.
- What it changes:
  - F9's "emptied" and "no live reference" hold for the records, not
    for OpenMW. Its conclusion stands: no door, travel row or exterior
    cell that play reaches leads to a keyed cell.
  - The `.cel` proof stands: the console finds a cell by its English
    id, and the title showed the row's value.
  - An untranslated plugin's door into a renamed interior leads to a
    furnished English room under its Spanish name, not to an empty one.
    Its objects show there. The room's own text is English, and its
    state is apart from the clone's.
  - F9's remark on `eraseStatic` is moot: the store is never told the
    cell is deleted.
- Uncertainty: whether the vanilla engine honours the record is not
  known here (`1/F9` is the nearest evidence). One cell was seen; the
  byte order is the writer's, so every DELETED cell should match, but
  only this one was printed.
- Next action: none before C1, which removes both the clones and the
  DELETED records. Do not fix the subrecord order meanwhile: that would
  empty rooms that untranslated plugins now reach furnished.

### F11 -- who reads Spanish place names from Cell records (second reading of F4)

- Status: observed by reads and read-only scratch runs; a reviewer added
  glyphs. Supersedes F4's reader list.
- Date and investigator: 2026-11-12; the subagent that drafted
  `plan/261112-1915`, then its reviewer.
- Commit and worktree state: f3547683 for the inventory and measurements,
  rechecked at 97b4c207 for PO2 of the plan's first commit; dumps in
  tmp/en from the last `align`.
- Commands, inputs, or reproduction:
  `rg -n -l "== ?['\"]Cell['\"]|'Cell'|\"Cell\"" tools --glob '*.py'`,
  `rg -n -l "_Cell|speaker_cell|travel_destinations|Region" tools --glob '*.py'`,
  `rg -n "record_texts" tools tests`,
  `rg -n "Vocabulary\(|add_all\(|\.add\(rec" tools`,
  `rg -n "Region|sDefaultCellname|sCell" tools --glob '*.py'`; each hit
  read. Scratch scripts (not kept) loaded core's plugins with
  `tools/tree/align.py#load_src_dirs`, the table, and the dumps with
  `tools/tree/english.py#load`, and compared the names each source gives.
- Observation, the readers. Six places take a place name from Cell
  records for text work:
  - `tools/checks/spell.py#record_texts`, its Cell branch: the words of
    spell, variety and typography, and through typography the known
    names of `tools/checks/name_forms.py#labels`.
  - `tools/build/bookart.py#place_names`: the first name of every
    `*_Cell` file, DELETED ones included, split at ", ".
  - `tools/tree/protect.py#Vocabulary.add`, its Cell branch, DELETED
    cells included: the protect lists of ctx and batch.
  - `tools/edit/sentence_case.py#sign_names`: the Activator names sentence
    case leaves alone.
  - `tools/edit/changed.py#visible`, its Cell branch: `just changed`.
  - `tools/checks/glyphs.py#texts`, which reads every string of every
    plugin file with no regard to type.
  Every other hit needs a cell's identity, which equals the master's after
  C1: `tools/build/errata.py#find_cells` (it moves at C1 with the rows it
  finds), the filter and condition readers (`speaker_sex.py#place`,
  `layer_clash.py#split_logic`, `linkmap.py#SPEAKER`, topic_collisions,
  topic_graph, link_marks, pfp leads, `align.py#cell_blind`, dupes, the
  condition lines of ctx and batch), `glossary.py#master_texts` (English
  names from the dumps), and the clone machinery C1, C2 and D1 remove.
  Region names and `sDefaultCellname` reach spell, variety and typography
  as aligned texts (`tools/tree/align.py#FIELDS`), and bookart reads the
  Region records.
- Observation, F4's list. `glossary.py` is no reader; `find_cells` needs
  an identity; `record_texts` feeds no replace, batch or spell-batch tool;
  `name_forms.py` reads typography's texts, not records; F4 missed glyphs
  and the DELETED English names protect and bookart read.
- Measurements (core, at f3547683):
  - 2820 Cell records: 1620 live, 1200 DELETED. No live record is named
    by a table key, exactly or folded; every DELETED one is (1196 names).
    Every table value is a live record's name. The 92 other live names
    keep their English name ("Balmora", "Vivec, Hlaalu").
  - The masters' 1423 interiors and named exteriors give 1423 distinct
    shown names through the table; no core record carries 97 of them.
  - From the table's values instead of the records: the spell and variety
    reports stay empty, typography and the name rules give the same
    findings, all 43 bookart labels pass (26 of them only as the town
    part of a value), and sentence case converts the same names. From
    every shown name: spell meets 42 words no allow list holds, and the
    name rules gain two "Arvs-Drelen" findings.
  - Protect from every shown name only gains: 57 of the 97 occur, in about
    389 texts (a whole-word count, not the `guarded` lists), among them
    the short "Shara" (6), "Nammu" (9), "Shal" (3), "Sud" (1), "Mat" (0),
    "Ansi" (0). It drops only DELETED English names, which no Spanish
    text holds. From the table's values it would drop 67 kept names that
    occur in 6171 texts.
  - The name rules lose 40 labels (whole kept names and their comma
    parts) when the kept names go; no finding changes.
  - Loading the three dumps from the cache took 1.5 s.
- Inference: tools that check text we wrote need the table's values; tools
  that need every name a player reads need every shown name, which the
  table and the masters give. Neither depends on a Spanish Cell record, so
  neither changes at C1 except by the region rows.
- Rerun at 97b4c207 (PO2 of the plan's first commit): the readers took
  1326 distinct names from 1358 live records and now take the table's
  1234 values, all among them; the 92 left out are the kept names, and
  their words no allow list holds (Caldera, Mar, Mora, Plaza, Redoran,
  Sil, Tel, Test, Vas, Vos) are words the dictionary knows, since both
  spell reports are empty.
- Rerun at f868aaf9 (PO8 of the plan's second commit): the exact
  `guarded` list of each of core's 49635 texts, in both modes, before and
  after. The vocabulary's cell names went from 2522 to 1423. No list lost
  a name or changed a kept one. The spoken mode gained 57 names in 325
  texts and the other mode 45 in 138 (a name that is also a topic was
  there already); the short ones match the counts above. Sentence case
  and `just ctx` on one line print the same; ctx took about 0.3 s more.
- Next action: plan roadmap B2.

### F12 -- every cell value against its master slot (B2's inventory)

- Status: observed by read-only scratch runs and a reviewer's independent
  scans; supersedes F4's count of differing cell values.
- Date and investigator: 2026-11-12; the subagent that drafted
  `plan/261112-2029`, then its reviewer.
- Commit and worktree state: 99a3fc4e; dumps in tmp/en from the last
  `align`; the mod layers' built records from the last `just check`.
- Commands, inputs, or reproduction: scratch scripts (not kept) that
  wrapped the check's own pairing in
  `tools/checks/check_esm_reverts.py`: `info_diff` (each info and its
  chosen master partner), `cell_ok` (travel and AI cells) and `ref_diff`
  (each door against its vanilla reference), plus every plugin Script
  against the last master's. Each read script cell arguments with
  `tools/checks/cell_refs.py#script_refs` and judged each differing value
  with the predicate below. A second pass followed each Female copy and
  player-sex twin through `copy_of` to its original's partner. The
  reviewer scanned every string leaf equal to a cell or region name, the
  path grids by OpenMW's interior rule, the cell filter shapes and the
  partner ties.
- Measurements, core. A value differs from its master slot in:

  | Slot | Differs (on copies and twins) |
  | --- | ---: |
  | Info `speaker_cell` | 1866 (178) |
  | Info NotCell filter (no core info has a Cell filter) | 164 (9) |
  | Result script ShowMap / PositionCell / AiFollowCell | 136 (5) / 20 (1) / 26 (6) |
  | Script GetPCCell / PositionCell / ShowMap / PlaceItemCell | 105 / 91 / 3 / 1 |
  | Door destination | 2249 |
  | Npc travel destination / AI package | 21 / 2 |
  | Values, total | 4684 |
  | DELETED Cell (an English interior name) | 1200 |
  | Live interior no master defines (1196 clones, 4 stubs) | 1200 |
  | Interior path grid no master defines | 1111 |
  | Exterior path grid whose `cell` differs | 28 |
  | Named exterior whose name differs | 49 |
  | Region name / `sDefaultCellname` / `sStartCell` | 16 / 1 / 1 |
  | Records, total | 3606 |

  The copies and twins are 3963 twins and 101 Female copies. The 91st
  script PositionCell is `ColonySeler`'s, whose vanilla line puts the
  cell first (`PositionCell "Raven Rock, Bar" 4480 ...`). No info adds a
  speaker cell its master lacks; no cell filter differs from its master
  in index, type, function, comparison or value (107 infos); no other
  record field holds a cell name. The 28 exterior grids differ from their
  master grid only in `cell` ((18,3) "Wolverine Hall" to "Pabellón del
  Carcayú"); the check keyed every grid with `cell` text as an interior,
  so it never compared them.
- Measurements, mod layers: with info cell slots compared, pfp's infos
  differ in 410 values (296 speaker cells, 71 NotCell, 36 ShowMap, 6
  PositionCell, 1 AiFollowCell), masterindex's in 12 (1 speaker cell, 10
  PositionCell, 1 ShowMap), the other eight layers' in none.
- Observation, one predicate explains every difference: some rename pair
  (English, Spanish), case folded, has the Spanish name equal to our
  value and the English name equal to the master value (an exact slot)
  or starting with it (a prefix slot). Core's pairs are the rows of
  `layers/core/tables/cell-names.tsv`, each Region's master and Spanish
  names, and `sDefaultCellname`'s (26 ms to build); they are the check's
  old `cell_pairs` plus the two Vor Lair rows and Wilderness. A mod
  layer's are `tools/mods/renames.py#Maps.cell_pairs`. Seven values need
  the prefix half: ShowMap "Dren" (the engine's first word of bare
  `ShowMap Dren Plantation`) and "Solstheim, Gyldenhul". The table has no
  key with two values and no value with two keys.
- Observation, a naive strict comparison makes two artifacts. A master's
  bare ShowMap argument against our quoted one (`ShowMap Ghostgate`,
  `ShowMap "Puerta Espiritual"`, 25 infos) reads as logic drift, and cell
  slots in the partner choice flip it among master infos that share an
  id (five lines, info 100781054114564566). Masking a cell argument out of
  the logic and leaving cells out of the partner choice removes both; 114
  infos tie on the cell-blind count, and in none do the tied candidates
  differ in a cell slot.
- Observation, `sStartCell`: DEC-0184 keeps it verbatim as a cell name;
  OpenMW reads it only in the editor
  (`references/openmw/apps/opencs/model/world/defaultgmsts.cpp`); its
  value is the table's row for "Cavern of the Incarnate".
- Inference: F4's slot counts (1450 speaker cells, 150 NotCell, 128
  ShowMap, 18 result PositionCell) paired infos by id only and missed
  re-created infos, partners across topics and copies. A cell value
  reverts from the slot the check pairs it with, so one iterator should
  serve the check and the revert.
- Next action: `plan/261112-2029`.

### F13 -- C1: core's cells back to English, and what that changed

- Status: observed on the working tree of `plan/261112-2155` commit 2;
  confirms H4 for core.
- Date and investigator: 2026-11-12; that commit's implementer.
- Commit and worktree state: cb540b27 plus the revert; a copy of
  cb540b27's tree served as "before" for every compare.
- Commands, inputs, or reproduction: `experiments/c1-revert/revert.py`
  (the one-shot revert, run once at cb540b27's code),
  `experiments/c1-revert/diffcopy.py` (leaf diff of the plugins against
  cb540b27), `experiments/c1-revert/modcmp.py` (each mod layer's built
  and shipped records against cb540b27's build, by
  `tools/mods/generate.py#emitted_key`) and
  `experiments/c1-revert/align_cmp.py` (core's aligned outputs as line
  multisets), `experiments/c1-revert/topic_stages.py` (below); then each check of `tools/checks/runner.py#layer_commands`
  and `tools/checks/runner.py#mod_commands` singly.
- Measurements, the revert: it started from esm-reverts' 3606
  `cell-rename` records and 4684 `cell-value` findings and captured 36355
  info partners with no conflict. Restored: speaker cell 1866, cell
  filters 164, result-script cell arguments 182, Script cell arguments
  200, Npc travel 21, AI packages 2, doors 1113, exterior names 49,
  exterior grid `cell` 28, Region names 16, settings 2. Dropped: DELETED
  cells 1200, live interiors no master defines 1200, interior grids 1111,
  cells left equal to their master 420, exterior grids 28, Regions 16,
  the two settings. It kept nothing it could not explain.
- Measurements, the leaf diff: 5430 files byte-identical, 373 changed,
  2823 gone (2820 cell files and 3 Region files), none added, no leaf
  outside a cell slot.
- Observation, the shallow-copy trap: `info_diff` hands `info_cells` a
  shallow copy, so a restore written there misses 184 split male lines.
  `revert.py` captures each partner in `info_diff` and writes to the
  original record.
- Measurements, core's checks: `esm-reverts` 0 drift, 0 stale (3 kept),
  0 undeclared, no cell category. The table and keep edits of D13:
  `player-sex sync` rehashed 184 rows (0 refused), the review replaced 3
  "acompañar" rows, `cell-names` 0 problems over 1251 rows (17 new rows:
  16 Regions and "Wilderness"), `cell-refs` lost one stale keep row. The
  aligned table lost exactly 18 rows (16 Regions, two settings); its ids,
  sources, candidates and coverage are unchanged. Every other core check
  passes.
- Measurements, `topics` heuristic warnings
  (`experiments/c1-revert/topic_stages.py`, run on cb540b27's copy and on
  the commit). All 18 old warnings were stage 3 (signature overlap)
  guesses against the registry. With English cells on both sides, stage 3
  gained 6 right pairings and 5 wrong ones, all five Bloodmoon topics
  voting for "little advice"; "peregrinaje" moved from "pligrimage" to
  "pilgrimage", two vanilla topics with one identical Ghostgate line
  each. 24 warnings in all. Every stage-3 wrong guess, old and new, was an
  English topic several Spanish topics claimed at once (town-wide lines
  share their signature), and no registry row pairs one English topic
  with two Spanish ones. Stage 3 now claims an English topic once, for
  the strictly best share, else refuses (`claimed`): 2 warnings left,
  21 wrong guesses and 3 right ones gone, the aligned table byte-identical.
- Measurements, errata: four Suran rows rekey to "Suran, Suran Slave
  Market" (refs 351918, 351919, 351920, 352003); `errata` 0 problems over
  850 rows. Three `speaker_cell` rows held a Spanish `now` the old
  speaker cells matched ("Vivec, Club de las Naciones Élficas", "Fuerte
  de la Legión Moonmoth", "Fuerte de la Legión Buckmoth"); with English
  cells they read stale against pfp until set to the English names. No
  check ties an errata cell value to a live cell name.
- Measurements, mod layers: generation changed exactly what the plan's
  dry run predicted (pfp 296 speaker cells, 72 filters, 40 result
  scripts, 31 Scripts, 18 doors, 8 exterior names, 169 cells rekeyed,
  shipped 19496 to 19327; the small layers' rekeys). Six `clash-keep`
  rows rekeyed to the English interiors; then `layer-clash` gives 0
  clashes in every layer.
- Observation, the region coupling: firemoth's own Region record
  translated "Firemoth Region"; it shadowed the master region, so with
  core's Regions gone it stayed the only Spanish region name in a record.
  Deleting it lets the `.cel` row show the name.
- Measurements, speed (median of 3, cb540b27 copy against the commit):
  `esm-reverts` for core 8.37 s to 5.04 s; `just align` cached 2.18 s to
  1.67 s; cold align one sample each, 10.40 s to 6.58 s.
- Next action: roadmap C2 (the mod layers' own cell renames).

### F14 -- a rider's `.cel` loads only while its plugin is on

- Status: source reading; not run in game. Closes F7's open point for
  the plugins that ship switched off in core's folder.
- Date and investigator: 2026-11-13, the implementer of
  `plan/261113-0007` commit 1 (the plan's F-A).
- Commit and worktree state: tes3-es e1dd6fdc; `references/openmw`
  f4bec41.
- Commands, inputs, or reproduction: read the "Load translation data"
  loop of `references/openmw/apps/openmw/engine.cpp#OMW::Engine::prepareEngine`
  and `references/openmw/components/translation/translation.cpp#Storage::loadDataFromStream`.
- Observation:
  - The loop calls `loadTranslationData` once per entry of the content
    list, so the engine looks for `<content file stem>.cel` only for a
    plugin the player has on. A `.cel` beside a switched-off plugin is
    never read.
  - Rows go into one case-sensitive map with `emplace`, so the file loaded
    first keeps a key.
- Inference:
  - A mod layer's file is named for its overlay, `<overlay stem>.cel`, and
    holds only its own rows; core's rows reach the player from core's
    files. A rider (`in_parent`) can ship its file in core's folder with
    no effect until the player uncomments its `content=` line.
  - A mod row on a master's spelling would never show, since core's
    plugins load first and win the key. The mod keys are the 12 names no
    master spells (firemoth 11, areaeffectarrows 1), so nothing shadows.
- Uncertainty: none beyond F7's; the in-game look is
  `plan/261113-0007/PO10`.
- Next action: C2's commit 2 deletes the mod cell mapping.

### F15 -- a 0.0.7 save on the `.cel` build: loads, then breaks (H3, T3)

- Status: run in game once by a script; answers H3. This is the run T3
  described, made after the owner had ruled D2 without it, so it is F15,
  not the F5 the ledger had reserved.
- Date and investigator: 2026-11-13, the orchestrator session, by a
  scripted run with no hand at the keyboard.
- Commit and worktree state: tes3-es b367a348 (C2 commit 2), with `out/`
  from the last build, which C2's commit 2 left byte-identical. OpenMW
  0.52.0; the source reading is of 0.51.0 in `references/openmw`
  (f4bec41, as F1).
- Commands, inputs, or reproduction: everything under
  [experiments/save-0.0.7/](experiments/save-0.0.7/).
  [mkprof.py](experiments/save-0.0.7/mkprof.py) writes two profiles that
  share one user-data folder and load the same content names (the
  masters, Patch for Purists, Expansion Delay, our plugins and the Lua
  driver [gt.omwscripts](experiments/save-0.0.7/data/gt.omwscripts)):
  `p007` from `release/tes3-es-completo-0.0.7.zip` unzipped, `phead`
  from `out/`. The [driver](experiments/save-0.0.7/data/scripts/gt/player.lua)
  polls a command file; [gt.py](experiments/save-0.0.7/gt.py) appends a
  command, prints the log lines it caused, or takes a screenshot.
  [cmd.txt](experiments/save-0.0.7/data/gt/cmd.txt) is the run's whole
  command list. [savedump.py](experiments/save-0.0.7/savedump.py) prints
  a save's player cell, cell states, journal and topics;
  [dnam.py](experiments/save-0.0.7/dnam.py) prints every door
  destination a save holds. The saves, logs and screenshots stayed in
  the session's scratch folder and are not kept.
- Steps: on 0.0.7, three saves. A: inside "Seyda Neen, Oficina del Censo
  e Impuestos" (English "Seyda Neen, Census and Excise Office") after
  taking gold from the chest, picking up `bk_firmament`, picking up and
  dropping `misc_inkwell`, setting quest `A1_1_FindSpymaster` to 1 and
  adding the topic "tareas". B: then outdoors in Seyda Neen. C: then
  inside `Addamasartus`, a cave no plugin of ours renamed, after taking
  from a crate and dropping the book. Then each save loaded on the
  current build.
- Observation, every save: it loads with no warning dialog. The log
  drops the state of every renamed interior the save holds: "Dropping
  state for cell "Seyda Neen, Oficina del Censo e Impuestos" (cell no
  longer exists)", and the same for "Barco Prisión Imperial". Inventory,
  journal, quest stages and topics survive. A Mark placed in a renamed
  cell is dropped.
- Observation, save A (inside a renamed building): the log adds "Player
  character's cell no longer exists, changing to the default cell", and
  the player lands in the wilderness at the map's centre (Ashlands, grid
  0,0). Teleporting back into the office by its English name: the dropped inkwell
  is back on its table, the emptied chest is full again, and the book
  taken earlier is both in the inventory and on its shelf.
- Observation, save B (outdoors): the player stays where they saved.
  Every door in each exterior cell the save had visited still leads to
  the Spanish cell 0.0.7 named. `dnam.py` on that save lists 23 doors in
  four Seyda Neen cells, each with its 0.0.7 destination ("Seyda Neen,
  Taberna de Arrille", "Seyda Neen, Faro", "Addamasartus"). Activating
  one fails with "Cell does not exist"; the log writes "Error in frame:
  Cell does not exist: ..." every frame (save B's log holds 54930 such
  lines); the HUD bars and the minimap stop updating. A new save made
  there keeps the fault. Dialogue and travel windows open and work.
- Observation, save C (a never-renamed interior): the cave is as left,
  until the player walks out into a visited exterior cell; then it is
  save B.
- Observation, the cause in source:
  - Every door carries a Lua script, and attaching one marks the
    reference changed
    (`references/openmw/apps/openmw/mwworld/refdata.cpp#RefData::setLuaScripts`),
    so the save writes every door of a visited cell whole, destination
    included
    (`references/openmw/apps/openmw/mwworld/cellstore.cpp#writeReferenceCollection`
    skips only unchanged references).
  - On load,
    `references/openmw/apps/openmw/mwworld/livecellref.cpp#LiveCellRefBase::loadImp`
    replaces the plugin's reference with the saved one, so the 0.0.7
    destination wins over the reverted plugin.
  - `references/openmw/apps/openmw/mwworld/worldmodel.cpp#WorldModel::readRecord`
    drops the state of a cell that no longer exists, and
    `references/openmw/apps/openmw/mwstate/statemanagerimp.cpp#StateManager::loadGame`
    moves a player whose cell is gone to the default cell.
  - The minimap's door markers ask each door for its destination every
    frame and throw on the missing cell
    (`references/openmw/apps/openmw/mwgui/mapwindow.cpp#LocalMapBase::onFrame`); the frozen
    HUD fits an interface update cut short each frame, which the run
    showed but the source reading did not trace.
- Inference:
  - H3 is confirmed, and worse than it guessed: a 0.0.7 save loads, but
    it loses every renamed interior's state, and once the player stands
    in a visited exterior it is broken for good: its doors lead nowhere
    and the HUD freezes. No warning tells the player.
  - The break is not in our records: the save holds the old door
    destinations itself. No change to the plugins can repair a save; only
    a save converter or a script run inside the game could.
  - So an old save cannot be carried over: a new game is required (D2 A,
    re-selected on this evidence). The owner chose to write no player
    note (D2).
- Uncertainty: one short game per save, in Seyda Neen only. Not tested:
  custom map markers, and long saves with many visited cells, quests in
  renamed interiors, or followers. That every door carries a Lua script is
  a reading of the logs and the source, not checked against a profile
  with no Lua mods; the run had only the driver and OpenMW's built-in
  scripts.
- Next action: D2.

