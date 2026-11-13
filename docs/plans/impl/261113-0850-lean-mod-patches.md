# A mod layer's plugin ships only what it changes

Status: reviewed (2026-11-13). Owner decision of 2026-11-13: the `(es)`
mod plugins go lean before release 0.0.8. It amends DEC-0612's rule
"writes every record the English mod writes" and reverses
plan/261111-1152/RI5 for a new reason (F1). TOOL-NNNN is the next free
number (0636 on 2026-11-13).

The owner settled three calls on 2026-11-13, final:

- D10. Scope: world records and flat records before 0.0.8 (C3, C4);
  dialogue later (FU1). Rejected: world records only (RI1).
- D11. AR1 is accepted: the three shared interiors take the English load
  order's cell header, as in the English game.
- D12. DEC-0612's new Rule in "Owner texts" is approved as written, as
  the final text after C4; C3 lands the interim text.

Who writes what. The orchestrator writes `docs/DECISIONS.md`,
`docs/ROADMAP.md`, `docs/GUIDELINES.md`, `README.md`, the `justfile`, and
the DIGEST lines of new TOOLING entries. An implementer hands those texts
to the orchestrator and does not edit those files. Each commit slice
names the texts it needs.

## Problem, outcome, evidence

Each mod layer ships `<mod> (es).esp` on top of the English mod, which
the player keeps installed (DEC-0612). `tools/mods/overlay.py#records`
writes every record the English mod writes. Since DEC-0634 and TOOL-0635
no Cell, PathGrid, Landscape or Region carries Spanish text, so the
plugins restate world records unchanged. A restated record undoes what
any plugin loaded between the English mod and ours changed: a Cell
restates each of its references, a flat record replaces the earlier one
whole. That is the bug class of DEC-0626 (EBQ_Artifact restating the
Suran pen doors undid Patch for Purists' key), now made by our own
plugins against any third mod.

Outcome: each mod plugin holds only the records whose end state differs
from its English mod's, the records a core plugin also writes, and all of
its dialogue. It holds no Cell, PathGrid, Landscape, LandscapeTexture or
Region. A mod loaded between the English mod and ours keeps its changes
to everything else.

Evidence: read-only runs on 2026-11-13 at 13cef67d over the built
records in `tmp/<layer>/` (each layer's shipped JSON, core's built JSON)
and each layer's pinned English mod
(`tools/mods/overlay.py#english_file`). Two session-scratchpad scripts:
lean.py classifies every shipped record against the English mod's record
of the same store key (`tools/mods/merge.py#flat_key`, `#cell_key`,
`#grid_key`; a Cell's references compared by RefNum, `mast_index` aside);
proto.py writes the lean records into the scratchpad and converts them
with tes3conv for sizes. Nothing under `out/` or `layers/` was written.

Shipped records (each line counted twice, as shipped) and plugin bytes.
"World" drops only Cell, PathGrid, Landscape, LandscapeTexture and
Region; "lean" also drops flat records equal to the English mod's that no
core plugin writes (D2).

| Layer            | Records now | World  | Lean   | Bytes now | World     | Lean      |
| ---------------- | ----------- | ------ | ------ | --------- | --------- | --------- |
| pfp              | 19,326      | 18,980 | 18,803 | 9,242,532 | 9,098,145 | 8,941,853 |
| expansion-delay  | 20          | 20     | 19     | 13,712    | 13,712    | 13,239    |
| adamantiumarmor  | 22          | 18     | 8      | 6,621     | 4,141     | 3,009     |
| areaeffectarrows | 84          | 79     | 62     | 30,262    | 17,460    | 15,509    |
| bcsounds         | 95          | 22     | 9      | 30,786    | 2,650     | 1,164     |
| ebqartifact      | 138         | 133    | 124    | 52,322    | 51,037    | 38,023    |
| entertainers     | 413         | 410    | 396    | 254,641   | 254,057   | 249,622   |
| firemoth         | 217         | 107    | 84     | 848,890   | 32,978    | 23,198    |
| lefemmarmor      | 53          | 46     | 28     | 13,594    | 12,005    | 10,244    |
| masterindex      | 245         | 242    | 239    | 85,772    | 85,083    | 84,923    |

What the lean rule drops beyond world records: pfp 113 Scripts, 14
SoundGens, 12 LeveledItems, 10 Sounds, 9 GlobalVariables, 9 Enchantings,
8 Bodyparts, a Light and an Activator; the official plugins their stray
GameSettings, Bodyparts, Statics, Sounds, Scripts and a few NPCs.

## Findings

- F1. Every world record of every layer equals its English mod's: 0 of
  346 (pfp), 110 (firemoth: 39 Cells, 17 PathGrids, 23 Landscapes, 30
  LandscapeTextures, the Region) and the official plugins' 3 to 73
  differ. Core's three plugins hold none (`tmp/core/` JSON, and
  `tools/checks/check_esm_reverts.py#held` gates it); core's errata holds
  one Cell, the Suran slave market (DEC-0626).
- F2. A `.cel` row applies to every cell of its name, whichever plugin
  defines the cell. `references/openmw/apps/openmw/engine.cpp`
  (`OMW::Engine::prepareEngine`, OpenMW f4bec41) calls
  `loadTranslationData` for each entry of the content list;
  `references/openmw/components/translation/translation.cpp` loads
  `<stem>.cel` into one map with `emplace` and
  `Storage::translateCellName` looks a name up in that map alone;
  `references/openmw/apps/openmw/mwlua/cellbindings.cpp` and
  `references/openmw/apps/openmw/mwgui/windowmanagerimp.cpp` call it with
  the cell's name only. In play, core has defined no cell since DEC-0634
  and its `.cel` names show (plan/261112-2155, plan/261113-0007/PO10). So
  `Siege at Firemoth (es).cel` keeps naming the ten Firemoth interiors and
  the region after our plugin stops defining them, as long as the plugin
  stays in the content list. This was the decisive question; it holds.
- F3. Land textures are per plugin: `Store<ESM::LandTexture>::load` in
  `references/openmw/apps/openmw/mwworld/store.cpp` maps each texture by
  (plugin index, texture index), and a later Land replaces an earlier one
  whole. Leaving both Landscape and LandscapeTexture to the English mod
  keeps its land on its own textures (TOOL-0624's coupling holds).
- F4. A flat record equal to the English mod's can still need restating.
  Of pfp's 835 equal non-dialogue records, 312 are also written by core's
  plugins (DEC-0202 keeps no-op records in core). With the English mod
  loaded before core, core's copy wins unless our plugin restates the
  mod's; plan/261111-1152/E9 counted 852 such records then. The official
  plugins have 0 to 6 each (NPCs core restates).
- F5. No key is dropped by one layer and shipped by another (lean.py,
  every pair of the ten layers). Keys both drop: the GameSettings
  fDifficultyMult, fNPCHealthBarFade and fNPCHealthBarTime in six
  official plugins, with equal values; 22 cells written by two or more
  layers' English mods. Their headers are equal except in four interiors,
  each against pfp: "Caldera, Hodlismod: Armorer" (adamantiumarmor),
  "Sandas Ancestral Tomb" (ebqartifact), "Suran, Desele's House of
  Earthly Delights" (areaeffectarrows, lefemmarmor) and "Suran, Suran
  Slave Market" (ebqartifact), whose header the erratas write last.
- F6. The errata depends on the overlay holding the record.
  `tools/build/errata.py#mod_errata` carries a record of core's errata
  only where the layer's shipped overlay defines it
  (`tools/build/errata.py#overlay_records`); `#against_pfp` and
  `tools/checks/errata_base.py` read the same overlay. Today the
  ebqartifact and pfp overlays define the Suran slave market only by
  restating it. Lean, both mod erratas would lose its Cell row, and the
  English EBQ_Artifact loaded after core's errata would strip the pen
  doors' key again with nothing after it.
- F7. Dialogue is not worth thinning now. Equal INFOs: 4 in pfp, 0
  elsewhere. Equal DIALs: 509 in pfp, 508 of them written by core too;
  the rest carry the INFOs after them. A line our plugin does not restate
  stays where the English mod put it
  (`references/openmw/components/esm3/infoorder.hpp#InfoOrder::insertInfo`),
  which plan/261111-1152/E5 showed differs by the English mod's place;
  the doubled lines exist to fix that.
- F8. Saves are unaffected. The overlay owns no reference: it gives each
  reference the English mod's RefNum (`tools/mods/overlay.py#records`).
  A save names its content files by name only
  (`references/openmw/components/esm3/savedgame.hpp`, `mContentFiles`), and
  the plugin keeps its name.
- F9. The plugin still masters the English mod. It deletes the English
  topics core renames, places its lines after the English mod's, and
  replaces the records it translates; the engine must refuse it without
  the English mod or before it (plan/261111-1152/I4).
- F10. Readers that need no change. They read the built records (one copy
  of each line, kept whole), the pinned source, or only the header or
  dialogue: `esm-reverts` (`tools/checks/check_esm_reverts.py#mod_findings`
  reads the built records; `#world_diff` keeps comparing the build's
  cells), `mod-coverage`'s record and string parts, `cell-names`
  (`tools/tree/cell_names.py` reads the source), `pack` and `headers`
  (masters unchanged), the release and its companions
  (`tools/build/release.py`; a `.cel` still sits beside its plugin),
  `script-compile` (`tools/checks/script_compile.py` judges only the
  records our plugin wins; a dropped Script is the English mod's),
  `merge-order` and `audience` (dialogue only).
- F11. The record "in force" before our plugin, in the documented order
  (`layers/core/nexus/description.bbcode`: every English mod before core,
  official mods before `Patch for Purists.esm`), is core's last plugin's
  record when core writes the key, else an earlier overlay's when a layer
  it loads after (`[mod] after`, e.g. pfp) ships it, else the English
  mod's. A rule that drops a record equal to that alone is not sound: in
  the other places `load-order` replays (the English mod after core), the
  English mod's record wins. Measured on the lean records at 13cef67d
  (scratchpad inforce.py), records equal to core's but not to the English
  mod's: pfp 413, areaeffectarrows 15, firemoth 11, masterindex 11,
  lefemmarmor 10, entertainers 10, ebqartifact 9, bcsounds 9 (all it
  keeps). bcsounds' nine are GameSettings the English plugin restates in
  English (s3dHardware, s3dSoftware, sAuto_Run, sCreateClassMenuWarning,
  sDifficulty, sEasy, sHard, sMaximumSaveGameMessage, sSaveGameNoMemory):
  with the English bcsounds after core, only our plugin keeps the options
  and save menus in Spanish. A launcher that appends a newly ticked
  plugin puts it there.
- F12. The sound extension, equal to the English mod's record and to
  core's last record (whoever wins, the value is ours), drops 20 more
  records: pfp 16 NPCs and a creature, masterindex 2 NPCs, entertainers
  1, lefemmarmor 1. One of them, lefemmarmor's `dandera selaro`, is a
  record pfp ships changed, so dropping it would let pfp's copy win where
  lefemmarmor's wins today (AR2's case, which `load-order` fails). Under
  D2 or this extension no layer's plugin ends empty; bcsounds keeps 9.

## Decisions

- D1. One owner. `tools/mods/overlay.py#records` alone decides what
  ships. The build (`tools/mods/generate.py`) keeps writing every record,
  so every check that reads the built records, and DEC-0202's reason
  (absence read as untranslated), are untouched. The shipped JSON beside
  the records is the thinned set.
- D2. The rule. A built record is left out of the shipped plugin when the
  English mod writes the same store key with an equal record (a Cell's
  references compared by RefNum) and no core plugin writes that key.
  Dialogue is outside the rule: every DIAL and INFO ships as today, each
  line twice. A world record (Cell, PathGrid, Landscape,
  LandscapeTexture, Region) that differs from the English mod's is a
  build error: no layer may change one (DEC-0634, TOOL-0635), so the
  shipped plugin never holds one.
- D3. "Equal" means equal to the pinned English file the layer already
  reads, after the layer's overrides and renames: the build's record,
  not the source's. An `overrides.tsv` change or a core rename makes the
  record differ, so it ships. Today every override row is a dialogue
  change (`drop-filter`, `split`, `unsplit`, `own-text`, `say-sound`), and
  no DEVIATIONS entry of any layer touches a cell or reference. The
  errata plugins are separate and keep their own single references
  (TOOL-0627).
- D4. The errata reads a mod layer's records as the engine holds them on
  the English mod: the English mod and the shipped plugin merged in that
  order by the engine merge (`tools/mods/merge.py#load`), not a per-key
  union. So a topic the plugin deletes stays deleted with its lines: the
  overlay leaves those English lines out on purpose
  (`tools/mods/overlay.py#records`, `#uncovered`), and the view must not
  bring them back. `#mod_errata`, `#against_pfp` and `errata-base` then
  see what they see today (F6). Every errata JSON stays identical except
  the overlay's size in its header (`tools/build/errata.py#sized`,
  `#errata_header`): the plugins shrink, so the pfp, ebqartifact and
  entertainers errata headers change in C3 and C4.
- D5. `mod-coverage` keeps its D2 coverage of plan/261111-1152, restated:
  every key the English mod writes is either written by the shipped
  plugin, or left out under D2's rule (the build's record equal, no core
  plugin writing it). And the reverse: the shipped plugin holds no world
  record, and no record D2 would leave out. The check states the rule from
  the records, not by calling the overlay's own function. C3 checks the
  rule for world records only, since equal flat records still ship until
  C4; C4 adds flat records.
- D6. `load-order` judges the end state, not which file wrote it. A key
  the build holds must be live with the build's values, from our plugin
  or, for a key D2 leaves out, from the English mod. The world rules
  (`tools/checks/load_order.py#world_problems`) read the English mod's
  cells, grids and references in place of the plugin's. The replay of
  every place (`#scope`, `#together`, `#combined`) compares only what a
  file of ours writes (core's plugins, the overlays, the erratas), at the
  engine's grain: a flat record, a topic and its lines, a cell header, a
  reference by RefNum, a path grid. A key only English files write ends
  as the English game leaves it in that order, and is not compared. This
  is what keeps D2's "no core plugin writes it" honest: in the declared
  order the English mod loads before core, so a dropped key core writes
  shows core's record live and fails.
- D7. `layer-clash` judges the keys both layers' shipped plugins write. A
  key neither ships is the English mods' interplay, not a clash between
  ours. The 26 Cell rows of the clash-keep files then excuse nothing and
  go (Deliverables).
- D9. In each pass of the replay, "a file of ours" is one that pass
  loads. Without the erratas, the slave market is written by no file of
  ours and is not compared; with them, each mod errata re-carries its
  header and the doors (D4), so it must end equal in every order.
- D8. Two code slices before 0.0.8, world records first (C3), then flat
  records (C4). C3 needs no rule beyond equality, since core writes no
  world record (F1); C4 adds the core-key condition. Dialogue stays as it
  is (F7, FU1). No release happens between C3 and C4; that is why C3 may
  land without an engine run (PO7 runs after C4).
- D13. Owner-selected (2026-11-13): "any spanish mod that ends up doing
  nothing should get dropped". A mod layer ships no plugin when its
  shipped records hold no record after the header and it has no
  cell-names rows and no errata (a `.cel` loads only beside a content
  file in the list, F2; a mod errata masters the overlay). Clips need no
  plugin of their own: a layer with no record has no line to play them.
  The rule is computed from the build, as the mod errata already is
  (`tools/layout.py#Tree.errata_files`): the pack writes no `.esp` for
  such a layer and removes a stale one; `tools/layout.py#Tree.content`
  then lists nothing for it, so `#shipped`, `#riders`, the paste block,
  the `@OPTIONAL@` list of LEEME, the bundle and
  `tools/build/release.py#example` (which then refuses a page that still
  lists it) all follow. A later pin that adds a real record ships the
  plugin again by itself. The layer stays in the tree with its checks:
  `mod-source`, the build, `esm-reverts`, `mod-coverage` (D5 holds for
  an empty set) and `load-order` (which then proves the English mod alone
  ends as the build in every place) run as now; `pack` writes nothing;
  `headers`, `script-compile`, `merge-order` and `layer-clash` print one
  line that the layer ships no plugin and pass. A plugin that does
  nothing cannot ship: the release, and `headers`, fail a mod plugin with
  no record unless the layer has cell-names rows or an errata. "Nothing"
  is judged by D2 only, never by the documented order (F11): under D2 an
  empty plugin is sound wherever the English mod sits. Today no layer
  qualifies (F12); bcsounds would only under owner call 4's option B.

## Invariants

- I1. No mod layer's shipped plugin holds a Cell, PathGrid, Landscape,
  LandscapeTexture or Region.
- I2. After C4, no shipped record equals its English mod's record unless
  a core plugin writes its key or it is dialogue.
- I3. In every order `load-order` replays, every key a file of ours
  writes ends as in the declared order, and every key the build holds is
  live with the build's values.
- I4. Every errata JSON is identical before and after each commit except
  the overlay's size in its header (D4); the `pfp` column judgment is
  byte-identical.
- I5. The built records (`tmp/<layer>/<stem>.json`) of every layer are
  byte-identical before and after.
- I6. The shipped records after C3 are today's minus the world records;
  after C4, minus D2's flat records too; nothing else changes, their order
  included.

## Proof obligations

- PO1. `tests/test_overlay.py`: an equal world record is left out; a
  world record that differs is refused; an equal flat record no parent
  plugin writes is left out; one a parent plugin writes ships; a
  differing one ships; an equal DIAL and INFO ship, the line twice.
- PO2. `mod-coverage` tests: a shipped plugin holding a world record
  fails; missing a key D2 does not leave out fails (C3). Holding a flat
  record D2 leaves out fails (C4).
- PO3. `load-order` tests (`tests/test_mod_places.py`): a plugin that
  drops a key core writes fails with the English mod before core; two
  English mods writing one cell header differently, with no file of ours
  writing it, pass in both orders; with a mod errata re-carrying a cell
  both English mods write, the cell ends equal in both orders (D9).
- PO4. I4, in C1, C3 and C4: the errata JSONs of every layer compared
  with 13cef67d's, equal except the overlay's size in the header. C1's
  run proves little (today's overlays restate everything); C3's and C4's
  are the real proof. `tests/test_errata_cells.py` gains a case where the
  overlay leaves a cell out and the mod errata still carries its row, and
  one where the plugin deletes a topic and the view holds none of its
  English lines.
- PO5. I5 and I6: every layer's built and shipped JSON compared with
  13cef67d's after each code commit; the shipped difference is exactly
  the dropped set of the Evidence table.
- PO6. `load-order` and `layer-clash` pass for all ten layers; the
  `load-order` time of pfp, firemoth and expansion-delay is measured
  before and after C2 and C3 (the narrower scope should model fewer cells).
- PO7. Engine, scripted (OpenMW 0.52), after C4: the three runs of
  2026-11-13 (none of the eight, all eight, all eight with Patch for
  Purists), profiles written as
  `docs/research/2-cel-cell-names/experiments/save-0.0.7/mkprof.py`
  writes them and dumped by the Lua driver
  (`docs/research/2-cel-cell-names/experiments/save-0.0.7/data/gt.omwscripts`),
  on the build before C3 and the lean build. Expect: start-up with no new
  log warning; every record, line, cell name (through the `.cel`), region
  name, placed object, door destination, lock and key equal between the
  two builds. Then one probe plugin, written in the scratchpad, loaded
  after the English mods and before their overlays, that moves one
  bcsounds sound marker and changes one leveled list Patch for Purists
  restates and no core plugin writes (else the lean build rightly still
  restates it): the build before C3 undoes both, the lean build keeps
  both. Then a save
  made on the build before C3 in "Firemoth, Keep" loads on the lean build
  with the player in place (`savedump.py` beside `mkprof.py`).
- PO8. Owner, in game (`just play`, every layer on, current build), five
  looks:
  1. `coc "Firemoth, Keep"`: the map title reads "Firemoth, Torreón";
     outside, the region reads "Región de Firemoth" and the island's land
     and walls stand.
  2. `coc "Vivec, Aradraen: Fletcher"`: the shop reads "Vivec, Aradraen:
     Flechera" and the stock is in Spanish.
  3. `coc "Seyda Neen"`: the swamp chorus and the dragonflies.
  4. `coc "Suran, Suran Slave Market"`: the pen doors are locked; after
     `player->additem key_suran_slave 1` they open.
  5. Load a save made before this change: it loads with no warning.
  6. With the bcsounds line of the paste block commented out and the
     English bcsounds on: in Seyda Neen the chorus still plays, and the
     options menu reads "Dificultad". Then move the English bcsounds
     after core's plugins in the launcher: with option A of owner call 4
     and our plugin on, the menu stays Spanish; without our plugin it
     shows "Difficulty".
- PO10. D13 tests (`tests/test_release.py`, `tests/test_overlay.py`): a
  mod layer whose shipped records are all left out writes no plugin,
  removes a stale one, has no `content=` line in its parent's block or
  the bundle's, no LEEME row, and `example` refuses a page that lists it;
  the same layer with one cell-names row, or with an errata, ships a
  header-only plugin; a header-only plugin with neither fails the release
  and `headers`; a pin change that adds a differing record ships it again.
- PO11. Scripted engine run (with PO7): the all-eight profile once with
  `bcsounds (es).esp` left out, the English bcsounds on: its sound
  records, activators and the sound markers of the nine shared exterior
  cells are present and equal to the run with our plugin; the nine
  GameSettings read Spanish in the documented order and English with the
  English bcsounds after core.
- PO9. `just precommit` passes after each commit.

## Deliverables beside the code

- C3: `layers/bcsounds/keep/clash-keep.tsv`,
  `layers/firemoth/keep/clash-keep.tsv`,
  `layers/adamantiumarmor/keep/clash-keep.tsv`,
  `layers/areaeffectarrows/keep/clash-keep.tsv`,
  `layers/ebqartifact/keep/clash-keep.tsv` and
  `layers/lefemmarmor/keep/clash-keep.tsv` lose their Cell rows (26; the
  bcsounds file keeps only its header). The Suran slave market row's fact
  lives on in DEC-0626 and the errata log.
- C3: `layers/core/DEVIATIONS.md`, DEV-CORE-19's Ours adds: "It leaves to
  the English file every record it would only restate, and every cell,
  path grid, land and region (TOOL-NNNN)." `layers/pfp/DEVIATIONS.md`,
  DEV-PFP-16's Ours: "writes every record of it the build changes" in
  place of "writes every record it writes".
- C3: `docs/TOOLING.md`: TOOL-NNNN (draft below); TOOL-0613's
  `mod-coverage` sentence follows D5; TOOL-0624's Rule reads "which the
  build copies too; the shipped plugin leaves both to the English file
  (TOOL-NNNN)" and its Rejected loses "Leaving land to the English file,
  against DEC-0612".
- C3: `docs/checks.md`: `mod-coverage` Guards (D5), `load-order` Guards
  and Fix (D6: "a problem that names an order is a record a file of ours
  writes that ends otherwise there"), `layer-clash` Guards (D7); each
  Rule adds TOOL-NNNN.
- C3: `docs/DIGEST.md`, the mod-plugin line (orchestrator text): "It
  writes no cell, path grid, land or region." in place of "Land is
  copied.", with TOOL-NNNN added to its cites.
- C4: TOOL-NNNN's Rule gains the flat records (C3 lands the draft below
  without them). The DIGEST mod-plugin line (orchestrator text) becomes:
  "It writes each record it changes and each a core plugin also writes,
  live or deleted, all its dialogue with each line twice, and no cell,
  path grid, land or region."
- Each commit: `STATUS.md`'s 0.0.8 item.
- `docs/DEVELOPMENT.md#the-release-folder` needs no change: the folder
  still holds each plugin with its `.cel`.

TOOL-NNNN draft:

> TOOL-NNNN. A mod layer's plugin leaves to its English mod what it would
> only restate (2026-11-13, plan/261113-0850, amends TOOL-0613, TOOL-0624)
>
> Rule: `tools/mods/overlay.py#records` leaves out every built record the
> English mod writes equal, under the same key, that no core plugin
> writes; dialogue always ships. A world record that differs is a build
> error. `mod-coverage` fails a shipped world record or a record the rule
> leaves out, and a missing one it keeps. `load-order` compares only what
> a file of ours writes; `layer-clash` only what both plugins ship. The
> errata reads a layer's records on its English mod.
>
> Why: a restated cell or record undoes what any plugin between the
> English mod and ours changed (DEC-0626's pen doors). Core may load after
> the English mod, so what core writes is restated.
>
> Rejected: thinning dialogue (a line not restated keeps the English
> mod's place, plan/261111-1152/E5); dropping records in the build (every
> built-record reader would meet gaps).

## Owner texts

The orchestrator writes these; each changes a recorded owner decision.

DEC-0612's Rule, interim, with C3 (world records only):

> Rule: A mod layer's plugin is the English mod's name plus " (es)"
> (TOOL-0370). It loads on top of the English mod, which stays installed,
> and masters it last at its pinned size. It writes every record the
> English mod writes, live or deleted, save the lines of a topic it
> deletes and every cell, path grid, land and region, which it leaves to
> the English mod; each line comes twice, first with a `prev_id` no
> plugin holds. No release folder holds a file named as an English mod's
> plugin.

DEC-0612's Rule, final, with C4 (approved, D12):

> Rule: A mod layer's plugin is the English mod's name plus " (es)"
> (TOOL-0370). It loads on top of the English mod, which stays installed,
> and masters it last at its pinned size. It writes every record it
> changes and every record a core plugin also writes, live or deleted,
> save the lines of a topic it deletes, and all its dialogue, each line
> twice, first with a `prev_id` no plugin holds. Any other record,
> and every cell, path grid, land and region, it leaves to the English
> mod. No release folder holds a file named as an English mod's plugin.

Why adds, with C3: "A restated record undoes what a plugin between the
two changed (plan/261113-0850)." Rejected keeps its list; with C4,
"restating every record" joins it.

DEC-0612's Rule adds, with C6 (D13): "A layer whose plugin would hold no
record, with no `.cel` rows and no errata, ships none."

Player texts, only if the owner picks option B of owner call 4 and
bcsounds ships nothing. `layers/core/nexus/description.bbcode` keeps
bcsounds in the list of eight, worded:

> [*]Bitter Coast Sounds (bcsounds.esp): no necesita archivo en español,
> porque no muestra texto. Basta con activar el plugin inglés.

and its example drops the commented `content=bcsounds (es).esp` line.
`README.md`'s "eight free plugins" row reads "seven Spanish plugins;
Bitter Coast Sounds needs none (it shows no text)". Core's `LEEME.txt`
section is filled from the layout (`@OPTIONAL@`), so it loses the line by
itself; its fixed text gains: "Bitter Coast Sounds no lleva archivo en
español: no muestra texto." With option A no player text changes.

## Out of scope

- OOS1. Thinning dialogue (FU1).
- OOS2. The build's own records: they stay the full Spanish end state
  (D1).
- OOS3. Core's no-op records (DEC-0202, STATUS "No-op records").
- OOS4. Fixing the English mods' own restatements (OOS3 of
  plan/261112-1236): EBQ_Artifact still strips the pen doors' key, and the
  errata still puts it back.

## Accepted risks

- AR1. Where two English mods write one cell header differently and
  neither of ours writes it, the English order decides, as in the English
  game: three of F5's four interiors, "Caldera, Hodlismod: Armorer",
  "Sandas Ancestral Tomb" and "Suran, Desele's House of Earthly Delights"
  (the slave market's header is the erratas'). The documented order
  (`layers/core/nexus/description.bbcode`, its `content=` lines) loads
  every official mod before `Patch for Purists.esm`, so every player who
  follows it sees Patch for Purists' header there (water, light, map
  color) instead of the official mod's they see today. That matches the
  English game. `tools/checks/load_order.py#combined` loads PfP's English
  plugin first (tree order), not the documented order; D6 does not
  compare these headers, so that order does not matter here. Accepted by
  the owner (D11).
- AR2. A future pin where one layer drops a key another ships changes
  which plugin wins. `load-order` compares that key (a file of ours writes
  it) and fails; F5 counts none today.
- AR3. An English mod the player updates (plan/261111-1152/AR7) now
  shows its new cell edits instead of our copy of the old ones. That is
  the better failure.

## Rejected ideas

- RI1. World records only, no flat slice. It leaves pfp's 177 restated
  Scripts, leveled lists and sounds, the same bug class. Kept as the stop
  point if C4 slips (D8).
- RI2. Thinning in the build (`tools/mods/generate.py`). Every reader of
  the built records (mod-coverage's record set, esm-reverts, the
  standalone replays) would meet absences it reads as missing, DEC-0202's
  trap for mod layers.
- RI3. Keeping a record another layer's English mod also writes. It ties
  one layer's plugin to another's pin (plan/261112-1236/I4) to fix a case
  that does not occur (F5); `load-order` catches it if it ever does.
- RI4. Thinning dialogue now: 4 equal lines to gain, and an order risk
  only the doubled lines remove (F7).
- RI5. A `.cel` workaround (rows in core's file, or a stub cell). Not
  needed: the `.cel` is global by name (F2).

## Owner calls

4. bcsounds under D13. The owner selected option A on 2026-11-13, so
   no player text changes and option B's texts are not used. Option A: keep `bcsounds (es).esp`;
   by D2 it does something, keeping nine menu strings Spanish when the
   English bcsounds loads after core (F11). Option B: judge "nothing"
   against the documented order for bcsounds and ship no plugin; a player
   whose launcher puts the English bcsounds after core reads those nine
   strings in English, and `load-order` must stop replaying that place
   for this layer. Rejected: a general documented-order rule (F11 counts
   488 records it would drop unsoundly).

## Could not establish

- By script (PO7), no path grid and no region name could be read:
  OpenMW's Lua API shows neither. The owner's look (PO8) covers both.
- The lean records were made by a scratch rule outside the tools and
  converted by tes3conv; no check ran on them, and the round trip of an
  unchanged shipped JSON was not byte-identical to `out/` (it differs
  from byte 398 on, sizes within 1 KB), so the byte column is an
  estimate.
- The `load-order` time after C2 and C3.

## Commit progress

- [x] C1. refactor(errata): read a mod layer's records on its English
  mod. D4; PO4 on today's overlays (no output changes, since the overlay
  restates everything). Orchestrator texts: none.
  `tools/mods/overlay.py#on_english` builds the view: the English records
  the plugin leaves standing, then the plugin's, under its header; a
  topic it deletes takes its English lines. Not `merge.load`'s store,
  which keeps no delete. PO4 (2026-11-13): `python3 -m tools.build.errata
  build` before and after; `shasum -a 256 -c` on the four errata plugins
  under `out/` and their JSON under `tmp/`: all eight OK, and the build's
  report (the `pfp` column's included) is identical. `errata-base` 0
  problems. Build user time 2.9 s to 3.3 s.
- [x] C2. refactor(checks): `load-order` and `layer-clash` judge what our
  files write. D6, D7, PO3, PO6's first timing; on today's overlays no
  result changes. Orchestrator texts: none.
  `tools/checks/load_order.py#scope` takes the files of ours a pass loads;
  `#left_to` lets a non-dialogue record the plugin leaves out be live from
  the English mod with the build's values, and `#world_problems` reads
  the cells the plugin leaves out from it.
  `tools/checks/layer_clash.py#shipped` limits clashes to keys both
  shipped plugins write. Results (2026-11-13), every mod layer, module
  runs before and after: `load-order: 0 problems, 8 files` and the same
  `layer-clash` lines (0 clashes, 0 stale; kept 0, 5, 4, 2, 9, 3, 4, 7,
  8, 0). Per layer, the replay's topics, flat records and watched cells
  are the old scope's, and every reference and path grid the English mod
  writes is still compared. masterindex `load-order`, three interleaved
  runs on a loaded machine: user 54.0, 54.0, 50.5 s before; 53.5, 51.4,
  46.9 s after.
- [x] C3. feat(mods): a mod plugin leaves world records to its English
  mod. D2's world half, D5's world half, I1; PO1, PO2's C3 part, PO4,
  PO5, PO6; the C3 deliverables, TOOL-NNNN, AR1 (D11). No engine run: no
  release before C4 (D8). Orchestrator texts: DEC-0612's interim Rule
  and Why line; the DIGEST mod-plugin line for TOOL-NNNN.
  TOOL-NNNN is TOOL-0636. `tools/mods/overlay.py#records` skips every
  type in `#WORLD` after `#same_world` proves the build writes each
  world key as the English mod does (a Cell's references by RefNum,
  `mast_index` aside). `#uncovered` takes the build's records: a world
  key left out passes only when the build holds it as the mod does, and a
  shipped world record fails; plan/261111-1152/PO3's reference-delete
  rule is gone, as no reference ships. The DEVIATIONS texts state C3's
  truth (world records only); C4 widens them to the deliverables' text.
  Results (2026-11-13), every mod layer rebuilt and the erratas built:
  I5, each built JSON byte-identical; I6, each shipped JSON is the old
  one minus its world records, order kept (pfp 346, firemoth 110,
  bcsounds 73, lefemmarmor 7, areaeffectarrows 5, ebqartifact 5,
  adamantiumarmor 4, entertainers 3, masterindex 3, expansion-delay 0),
  and each plugin's bytes equal the Evidence table's World column. PO4:
  every errata JSON's body and header equal, bar the overlay's size in
  the pfp, ebqartifact and entertainers headers; core's errata
  byte-identical. Module runs, all ten layers: `mod-coverage` 0 problems,
  `load-order` 0 problems, `layer-clash` 0 clashes and 0 stale, kept
  counts down by exactly the 26 Cell rows removed; `errata-base` 0
  problems. PO6 was not re-measured at the owner's request (timing slowed
  the work); one masterindex `load-order` run took user 36.5 s, against
  46.9 to 53.5 s after C2.
- [x] C4. feat(mods): a mod plugin leaves to its English mod the records
  it would only restate. D2's flat half, D5's flat half, I2; PO1, PO2's
  C4 part, PO4, PO5. Orchestrator texts: DEC-0612's final Rule (D12) and
  Rejected addition; the DIGEST mod-plugin line's final text.
  `tools/mods/overlay.py#core_keys` takes the flat keys core's plugins
  write, live or deleted (`tools/mods/renames.py#Maps.parent_files`);
  `#records` skips a non-dialogue record by `#restates`, and the build,
  `mod-coverage` and `load-order` pass it those keys. `#uncovered` states
  the rule over store keys on its own: an equal flat key left out passes
  unless core writes it, and a shipped one fails unless core writes it.
  Results (2026-11-13), every mod layer rebuilt and the erratas built,
  against a snapshot after C3: I5, each built JSON byte-identical; I6,
  each shipped JSON is the old one minus D2's flat records, computed
  apart from the tools from core's built JSON, order kept (pfp 177,
  firemoth 23, lefemmarmor 18, areaeffectarrows 17, entertainers 14,
  bcsounds 13, adamantiumarmor 10, ebqartifact 9, masterindex 3,
  expansion-delay 1); record counts and plugin bytes equal the Evidence
  table's Lean columns. No plugin ends empty (bcsounds keeps its 9
  GameSettings). PO4: every errata JSON's body and header equal, bar the
  overlay's size in the pfp, ebqartifact and entertainers headers; core's
  errata byte-identical. Module runs, all ten layers: `mod-coverage` 0
  problems, `load-order` 0 problems, `layer-clash` 0 clashes and 0 stale
  with C3's kept counts; `errata-base` 0 problems. No keep row went
  stale.
- [x] C6. feat(release): a mod layer whose plugin would do nothing ships
  none. D13, PO10; lands after C4 and before C5. Orchestrator texts:
  DEC-0612's D13 sentence; with option B of owner call 4, the player
  texts of Owner texts. Owner call 4 before it.
  TOOL-0637. The release decides, not the pack:
  `tools/mods/release.py#shipped` lists nothing for a mod layer whose
  built plugin is a header alone (`#header_only`, read from the file's
  record heads) with no cell-names rows and no errata.
  `tools/build/release.py#copy_riders` and `#assemble_bundle` skip such a
  layer (no file, clip, `content=` line or `@OPTIONAL@` row), so
  `#example` refuses a page that lists it; `tools/mods/release.py#assemble`
  refuses a layer with a folder of its own. The pack still writes the
  plugin, so `headers`, `script-compile`, `merge-order`, `layer-clash` and
  `just play` read it unchanged, and neither `headers` nor the release
  needs a failure for a header-only plugin: it cannot ship. Deviation
  from D13: the pack cannot drop the plugin, since the errata, built
  after it, masters it and reads its size
  (`tools/build/errata.py#erratas`). Results (2026-11-13): PO10 in
  `tests/test_release.py` and `tests/test_overlay.py`; `header_only` is
  true for a tes3conv header alone and false for every plugin under
  `out/`; every release folder and the bundle, staged before and after,
  hold the same files with the same hashes.
- [x] C5. docs: record PO7, PO8 and PO11 in this plan and STATUS.
  Orchestrator texts: none.
  PO7 and PO11 (2026-11-13, OpenMW 0.52, a throwaway config, the
  documented order; ten runs, each exit 0, no missing-master or ESM
  warning, no warning new against plan/261112-1236's runs). "Before" is
  the mod plugins saved after C2, on the same core files. A Lua driver
  dumped every record's fields and one row per placed object (position,
  rotation, scale, count, lock, key, door destination); two dumps were
  compared as sets of rows.
  - All eight official plugins, and those plus Patch for Purists and
    Expansion Delay: before and lean differ in no row (the larger run
    has 95,517 rows for Patch for Purists alone), bar the positions of
    NPCs walking in the player's cell. Every layer's Spanish text is in
    force (0 problems, 0 English-only).
  - "Firemoth, Keep" shows "Firemoth, Torreón" from the `.cel`;
    Firemoth's 22 cells load 2584 references and 31 doors.
  - The Suran pen door holds `key_suran_slave` at lock 75; it is locked
    without the key and opens with it (DEC-0626).
  - A probe plugin between the English mods and core moved one bcsounds
    reference and changed one leveled list of Patch for Purists that
    core does not write. Before, our plugins undid both; lean, both
    stay. No other row differs.
  - A save made on the before build inside "Firemoth, Keep" loads on the
    lean build in the same cell, with no warning.
  - PO11: with no `bcsounds (es).esp`, no bcsounds row differs (15,652
    rows, the nine cells Patch for Purists shares among them) and the
    nine menu settings are Spanish. With the English bcsounds after
    core they turn English; our plugin after it turns them back, which
    is owner call 4's option A.
  PO8 (owner, 2026-11-13, in game, every layer on): all five good.
  "Firemoth, Keep" reads "Firemoth, Torreón", its NPCs walk, and outside
  the region reads "Región de Firemoth" with land and walls standing;
  "Vivec, Aradraen: Fletcher" reads "Vivec, Aradraen: Flechera" with
  Spanish stock; Seyda Neen has its swamp chorus and dragonflies; the
  Suran pen doors are locked and open with their key; a save from
  before the change loads with no warning.

## Follow-ups

- FU1. Dialogue: drop an equal DIAL with no shipped line after it and no
  core copy; an equal INFO only with a replay that proves its place in
  every order.
- FU2. `esm-reverts`' `#world_diff` compares built cells that C3 never
  ships; it could move to the overlay's refusal alone.

## Implementation discretion

How the overlay learns the core plugins' keys; how the errata assembles
the English-plus-plugin view; whether the world refusal and I1's check
share a list of record types.
