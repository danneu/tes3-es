# A mod layer ships an overlay on the English mod, under its own name

Status: committed, 2026-11-11 (see Commit progress); PO5 and PO6 are
closed (STATUS.md lists what the owner saw, what OpenMW runs showed in
place of playing and the check the owner accepted for the part no one
ran in the engine, 2026-11-12). The owner ruled
on 2026-11-11 that 0.0.7, the first public release, waits for this work
and its in-game pass. It reverses the same-name rule of DEC-0479, which rejected "`(es)` names" and "overlay
plugins after the English mod", and D1 of
`docs/plans/20261023-pfp-replacement-layer.md`.

## Problem, outcome, evidence

Problem. A mod layer ships a plugin under the English mod's file name,
which takes the English plugin's place (DEC-0479). That leaves the player
three ways to go wrong, two of them silent.

- E1. The launcher's content list shows one `Patch for Purists.esm` row,
  whichever data folder holds it last
  (`references/openmw/components/contentselector/model/contentmodel.cpp#ContentModel::addFiles`).
  If the English folder comes later, the English plugin loads, the game
  starts, and nothing on screen says so. Both notes warn of it in prose
  only (`layers/pfp/dist/LEEME.txt`,
  `layers/expansion-delay/dist/LEEME.txt`).
- E2. The install has steps no other mod asks for: remove the English
  `content=` line, put the English data folder first, delete the English
  `Expansion Delay.ESP`.
- E3. The names are fixed at the first public release. A save maps its
  content files by name
  (`docs/plans/20261023-pfp-replacement-layer.md`, E5), so a rename after
  it cuts every player's save from the mod.

Outcome. `Patch for Purists (es).esp` and `Expansion Delay (es).esp`.
Each loads on top of its English mod, as `Morrowind (es).esp` loads on
`Morrowind.esm`. The player installs the English mod as its author says,
leaves it ticked, and pastes our block. There is nothing to remove.
Every player of a Spanish mod then downloads and loads the author's own
file. A mod layer can then go on a Nexus page of its own, listed as a
translation of its mod; at first it is an optional file of the `tes3-es`
page (D9; owner, 2026-11-11).

Evidence. `tmp/overlay/overlay.py` (scratch, read at 89c7a6e0) replays
content orders through `tools/mods/merge.py` and compares each end state
with today's (masters, core, the Spanish mod). The Spanish plugin is
today's build, unchanged but for mastering the English mod and taking its
RefNums for the references the mod adds. A review reran it and got the
same numbers.

- E4. What differs from today's end state:

  | | ED, English before core | ED, English after core | PfP, English before core | PfP, English after core |
  |---|---|---|---|---|
  | Flat records (objects, scripts, books) | 0 | 0 | 0 | 0 |
  | Lines whose record differs | 0 | 0 | 0 | 0 |
  | English topics live | 0 | 1 (3 lines) | 1 (2 lines) | 749 (2,824 lines) |
  | Topics with the same lines in another order | 0 | 0 | 7 | 9 |
  | Stray references in English interiors core renames | 0 | 0 | 35 | 657 |
  | RefNums live in two cells | 0 | 0 | 35 | 35 |

  With the English PfP between core's plugins: 586 English topics live
  after `Morrowind (es)`, 659 after `Tribunal (es)`, and 10 reordered
  topics in each.
- E5. With PfP before core, the one English topic is `Cursed People`,
  which PfP adds, and the 35 references are those PfP adds to renamed
  interiors. The reordered topics differ by position: `ms_umbra` only
  with PfP before or between core's plugins; `adraria vandacia`, `beden
  giladren` and `greeting 7` only with it between or after. They hold
  the same lines in every case.
- E6. Core already deletes English topics and, by RefNum, the references
  of renamed interiors (the clone rule, since replaced by
  DEC-0634). A delete of a topic no plugin holds is
  harmless
  (`references/openmw/apps/openmw/mwworld/store.cpp#Store<ESM::Dialogue>::load`).
- E7. Restating a line does not move it. OpenMW replaces a known line in
  place when its `prev_id` is unchanged
  (`references/openmw/components/esm3/infoorder.hpp#InfoOrder::insertInfo`).
  In the Python model, a plugin that holds each line twice, first with a
  `prev_id` no plugin holds, gives 0 reordered topics at all four
  positions. An empty `prev_id` is not enough: it leaves `beden giladren`
  wrong. A real overlay built that way keeps both copies through a
  tes3conv round trip, and `danmw-inspect order` gives today's order at
  all four positions for both layers; with each line once it gives E5's
  reordered topics again. The engine sends every line to `insertInfo`
  and drops no repeat within a file
  (`references/openmw/apps/openmw/mwworld/esmstore.cpp#ESMStore::load`).
- E8. With PfP after core, 169 English interiors that core marks deleted
  get their header back (133 with PfP between core's plugins): the
  deleted flag cleared, water restored. `Store<ESM::Cell>::load` takes
  the new header.
- E9. A plugin thinned to the records the English mod already gives
  would drop 284 of PfP's 11,105 built records and 1 of Expansion
  Delay's 12. A further 852 equal the English mod's but core defines
  them too, so core would undo them when the English mod loads first.
- E10. OpenMW accepts `Expansion Delay (es)` before `Patch for Purists
  (es)`, since neither masters the other. That order differs from the
  declared one by one NPC (`louis beauchamp`) and 4 lines. Today's build
  has the same gap.
- E11. The launcher ticks a plugin's masters with it, flags a master
  that loads later, and unticks a plugin when its master is unticked
  (`contentmodel.cpp#ContentModel::setCheckState`, `#isLoadOrderError`).
  The engine refuses a missing or later master
  (`references/openmw/apps/openmw/mwworld/esmloader.cpp#EsmLoader::load`).
- E12. Not measured: the errata on top in the engine, and anything in
  game but E15's dialogue order. The reference deletes are read from the
  engine's source, not run in it.
- E13. In the model, a plugin built by D2 from the English mod's records
  alone gives today's end state at all four positions for each layer,
  and in 24 orders of the two mods together: each English mod before
  core, between core's plugins or after it, the English Expansion Delay
  also after `Patch for Purists (es)`, and both ways round where they
  share a place. `Cursed People` is renamed by the layer
  (`layers/pfp/topics.tsv`), not by core.
- E14. A delete of a reference that is already gone leaves an entry no
  code reaches, and the engine drops a delete whose object id it cannot
  find, leaving an earlier copy live
  (`references/openmw/apps/openmw/mwworld/cellstore.cpp#CellStore::loadRef`).
  An interior reads no moved references, so a delete there cannot meet
  one.
- E15. The real OpenMW 0.51 (2026-11-11), with a global Lua script that
  printed each dialogue record's lines in order
  (`core.dialogue.<kind>.records[...].infos`; scripts and logs in the
  scratch `engine/` folder of the session that ran it), against today's
  same-name build (the masters, core, the Spanish PfP). A hand-built PfP
  overlay that holds each line twice gave 0 differing records of 2,885
  with the English PfP before core, and 0 with it after core. A control
  overlay that holds each line once differed in the seven topics E5
  names for PfP before core. Not covered: cells and references,
  Expansion Delay, the English mod between core's plugins, and the
  errata on top.
- E16. The real OpenMW 0.51 again (2026-11-11), on the built plugins: the
  playtest profile (`tools/build/playtest.py`: both English mods, core,
  both overlays, the errata) against the 0.0.6 zips of 2026-11-09 (core,
  the same-name Spanish mods after it, the errata), and against the
  English mods alone. The Lua script also printed each line's text, the
  id and name of every object, spell, faction and script record, and
  every placed object of every cell (`world.cells`, `cell:getAll()`;
  scratch `engine2/` folder of the session). Overlays against the old
  zips: 0 of 2,885 dialogue records, 36,646 lines and 15,758 records
  differ, and every cell with a Spanish id holds the same objects. The
  cells that keep an English id differ in 141 cells, and there the
  overlay run holds exactly what the English mods alone give: the English
  mod now fixes those cells itself, where the same-name build fixed only
  their Spanish twins. A fourth run installed the three test zips of
  `just release --dirty` as their `LEEME.txt` files say (the English
  mods, then each pasted block with its `data=` path set, no errata): it
  started and printed the same as the playtest profile, so the errata
  changes none of the printed fields. Not covered: the English mod
  between core's plugins, what the errata changes, and anything a player
  must see or hear (PO5).

## Decisions

- D1. A mod layer's plugin is an overlay named as core's plugins are
  (TOOL-0370): the English mod's stem, ` (es)`, `.esp`. Its masters are
  the English masters, core's plugins, then the English mod. The English
  mod stays in the load order.
- D2. The plugin is right wherever the English mod sits after its own
  masters and before the plugin. The rule needs only the two plugins'
  own records, never a replayed order: the plugin writes every record
  the English mod writes, live or as a delete, save the lines of a topic
  it deletes. What the rule gives:
  - a delete for each topic the mod writes whose id the plugin does not
    write, whether core or the layer renamed it;
  - a delete, under the English record's object id, for each reference
    the mod writes into an interior core renames;
  - the deleted header again for each English interior core deletes
    that the mod writes.

  The one case it does not cover is a line already in place (E7), so
  the plugin holds each line twice: first with a `prev_id` no plugin
  holds, then as built.
- D3. A reference the English mod adds keeps the English mod's RefNum.
  In a cell core does not rename, the plugin changes it in place or
  leaves it. In an interior core renames, the plugin deletes it from the
  English cell and places it in core's clone.
- D4. Mod layers keep their declared order (`[mod] after`), and no
  Spanish mod plugin masters another layer's. The declared order is the
  one the player notes give.
- D5. The bundle ships the same overlays and needs both English mods
  installed. Each mod's release name spells out its mod
  (`patch-for-purists-es`, `expansion-delay-es`), so the folder means
  something to a player.
- D6. The player notes, the README and the Nexus pages give one rule:
  install the English mod, then ours on top. The removal steps of E2 go.
- D7. A DECISIONS entry supersedes DEC-0479's naming rule, and each
  layer's `DEVIATIONS.md` says what the plugin deletes and why.
- D8. The doubled line is proved for tes3conv and `danmw-inspect` (E7),
  and its dialogue order in the engine itself (E15). The rest is proved
  in game (PO5); if that fails, the plan goes back to the owner.
- D9. The `tes3-es` Nexus page ships `tes3-es` and each mod zip as an
  optional file, so a Patch for Purists player has a download on the day
  `tes3-es` goes public: its notes call the English mod alone
  incompatible. A mod zip may move to a page of its own later. The bundle,
  and with it the errata, goes only on GitHub releases. No release goes
  public until PO5 passes (owner, 2026-11-11).

## Invariants

- I1. The merged end state is the same wherever each English mod sits:
  for each mod layer alone, and for the set in its declared Spanish
  order, with and without the errata. End state means records, topics,
  each topic's live lines and their order, each cell's header and live
  references, path grids.
- I2. That end state meets the targets `load-order` proves today for one
  order: the live records, each topic's target order, the cell rules.
- I3. After the plugin loads, no English topic core erases is live, no
  English topic the layer renames is live, no English interior core
  renames holds a reference core leaves out of it or a header core
  deleted, and no RefNum is live in two cells.
- I4. OpenMW refuses to start when `openmw.cfg` loads the plugin without
  the English mod, or before it.
- I5. No plugin a release folder ships shares a file name with a plugin
  of the English mod.

## Proof obligations

- PO1. (D2, I1, I2, I3) Two gates at 0. A coverage check: the plugin
  writes every record its English mod writes, by D2's rule, whatever the
  record's kind. And `load-order` replays E13's orders, each layer alone
  and the set in declared order with the errata on top, and requires the
  whole merged state to be equal across them, not only its targets. A
  test shows the gates fail for a plugin that lacks one topic delete,
  one reference delete, one cell header, or the first copy of a line in
  a topic E5 names. The run time is measured before and after.
- PO2. (I1) `merge-order` holds on one overlay order: the Python merge
  and `danmw-inspect order` agree on the dialogue of a plugin that holds
  each line twice.
- PO3. (E14, premise) A reference delete works at every position: a
  test fails a plugin whose delete names another object id than the
  English reference's.
- PO4. (I4, I5) `headers` checks a mod layer's masters in D1's order; a
  check fails a release folder that holds an English mod's plugin name.
- PO5. (I1, I4, D8, in game; owner) From the release zips on a fresh
  profile, once with each English mod before core and once after: the
  game starts; `Cursed People` shows once, in Spanish; a renamed
  interior holds each PfP-added object once; a greeting from each
  reordered topic of E5 is the one today's build gives. Then with an
  English mod's `content=` line removed by hand: OpenMW refuses to
  start. Then with it unticked in the launcher: ours is unticked too.
- PO6. (D6) Each LEEME's steps, followed literally on a fresh profile,
  give a game that starts in Spanish.

## Out of scope

- OOS3. The vanilla engine (`docs/research/1-vanilla-engine/`).
- OOS4. The text of the Nexus pages, the mod pages themselves, and a new
  name for the errata (owner, deferred 2026-11-11).

## Accepted risks

- AR1. The English mod's text now sits under ours, so a record the
  plugin fails to restate shows English. Today that cannot happen;
  after this, `mod-coverage` is what guards it.
- AR2. `expansion-delay-es` and the bundle need the English Expansion
  Delay download, which they do not need today (owner, 2026-11-11).
- AR4. English mods that master `Patch for Purists.esm` load again, with
  their own English text. That is the player's choice.
- AR5. The Spanish mod plugins in another order than the declared one
  give E10's difference. OpenMW cannot refuse it without one layer
  mastering another (D4), and today's build has the same gap.
- AR6. Each mod plugin holds its lines twice (D2): 7,472 more records
  in PfP's at 5.0.7.
- AR7. Version drift (owner, 2026-11-11). An overlay is built on one
  exact version of its English mod, the one its pin names by sha256, and
  OpenMW finds a master by file name only. A newer English file loads
  under our overlay with no warning: records its author changes keep our
  older Spanish copy, lines and records its author adds show in English,
  and a reference its author re-places or renumbers can appear twice or
  stay where the old version had it. Accepted because the failure is
  visible and rare; the same-name replacement only hid it, since the
  player's meshes and textures already came from whatever version they
  downloaded; and the build pins the file by hash, and `pfp-leads.tsv`
  diffs a new version. So every player-facing text for a mod layer names
  the exact English version it is built for.

## Rejected ideas

- RI1. Keeping the same-name replacement (DEC-0479). It stops two copies
  loading at once, but E1's failure is silent and invisible in the
  launcher, and E2's steps stay.
- RI2. A replacement under an `(es)` name. The English plugin must still
  be unticked, and forgetting it loads both in silence; a Lua warning
  would only report it.
- RI3. Supporting only the English mod before core. The launcher lets a
  player drag it after, which E4 shows is wrong in 749 topics.
- RI4. Deriving the fixes from replayed orders. They would cover only
  the orders replayed, and E5 shows the set changes with position.
- RI5. Thinning the plugin to the records whose text differs. E9: it
  saves about 3% and adds a rule about which records are safe to leave.

## Implementation discretion

- How `layer.toml` names the English plugin and the generated one.
- How `load-order` shares work between the positions it replays.

## Commit progress

- [x] C1. feat(mods): a mod layer ships an `(es)` overlay that loads on its English mod
  - D1-D3 and D5 at one order (the English mod right after its masters,
    as a player who installed it first has it), with
    D2's coverage gate, PO2-PO4, D7 (the DECISIONS entry and each
    DEVIATIONS.md) and a TOOLING entry. The player notes stay as they
    are until C3.
- [x] C2. feat(checks): load-order replays every place of the English mods
  - PO1's replay of E13's orders, its failure tests and the run time
    before and after.
- [x] C3. docs: one install rule for the mod layers (D6)
  - The LEEMEs, LEEME-completo, the README and the Nexus install text.

## Implementation notes

- C1: the build's records (`tmp/<layer>/<stem>.json`) stay one copy of
  each line with no English master, since many tools read them. The
  build writes the shipped records beside them (`<stem>.shipped.json`,
  `tools/mods/overlay.py#records`), and the pack packs those.
- C1: checks that replay the build's records alone (speaker-sex's
  standalone order, `live_dialogue`) keep the English mod's name, in its
  place. So the player-sex-reviewed rows keyed on that name need no
  migration.
- C1: the errata masters the overlays, not the English mods; the order
  that builds it loads each English mod right after its masters
  (`tools/checks/inspector.py#with_mods`).
- C1: the pack deletes a plugin left in `out/<layer>/` under the English
  name by a build before this plan.
- C1: in a draft, the overlay order puts a line whose `prev_id` names a
  refused line elsewhere than the standalone replay did;
  `tests/test_merge_order.py` expects the overlay's order.
- C1: the overlay also restores each path grid the English mod writes
  under a key the build does not write: the parent's grid there, else a
  delete. D2's rule covers it; the plan's list did not name it.
- C1: `load-order` for PfP went from 8.0 s to 11.6 s and `mod-coverage`
  from 14.8 s to 11.3 s (one wall-clock run each). C2 owns the timing.
- C2: each order is compared with the declared one, not with today's
  same-name build: `check` already proves the declared order's targets,
  and all orders hold the same files, so RefNums match.
- C2: the comparison covers only what an English mod's place can change
  (`tools/checks/load_order.py#Scope`): the topics, flat records and cells
  an English mod writes, every cell that can place one of its RefNums,
  and every path grid. Any other key meets the same records in the same
  order in every order. Each order loads only those records
  (`#trimmed`), and orders share the files they start with (`#walk`).
- C2: the set replay runs in the last mod layer's `load-order` (ED's), as
  it alone loads every overlay the errata masters. It compares each order
  twice, without and with the errata on top, and reports the errata's own
  refusal so the second pass cannot pass empty.
- C2: the replay found that the fixture of
  `tests/test_mod_layer.py#DialogueOrderTests.test_a_new_line_goes_after_the_sex_twin_core_added`
  gave another order with the English mod after core: a built line came
  before the line its prev_id names, so its second copy placed it after a
  line not yet in place. The overlay now writes each topic's lines in
  their prev_id chain order (`tools/mods/overlay.py#chained`). The shipped
  records of PfP and Expansion Delay are unchanged by it (compared
  in process, `placed` and `built`, against C1's `overlay.records`), so
  E15's run still holds.
- C2: CPU time of `load_order.problems` (user and system, two runs each,
  C1 and C2 alternating on a loaded machine): PfP 7.2 and 7.4 s before,
  7.2 and 8.0 s after (4 orders); Expansion Delay 5.7 and 5.9 s before,
  9.7 and 10.2 s after (its own 4 orders, then the set's 24, each
  twice). Wall-clock times swung by 3x under the load, so they are not
  given.
- C2: a missing delete of a reference the English mod adds to a renamed
  interior leaves it live in every order, so the replay cannot see it;
  `mod-coverage` and the declared order's `check` fail it.
- C3: the notes name each English version from the layer's pin, not
  typed (AR7): `@MOD_VERSION:<layer>@` in any player notes, filled by
  `tools/mods/release.py#fill`, which also refuses a placeholder it cannot
  fill (TOOL-0615). A mod layer's paste block names the English mod and
  its version.
  The release does not require the placeholder in a mod layer's notes;
  the README's table stays typed, since no build writes it.
- C3: `layers/core/nexus/description.bbcode` needed no change: it
  describes only `tes3-es`, names no mod zip and promises no mod page
  (D9). No text covers an errata-only optional file yet (FU2).
- C3: the tes3-es LEEME no longer points to `tes3-es-completo`: by D9
  the bundle ships only with GitHub releases, which a Nexus player of
  `tes3-es` does not reach.
- After C3 (owner, 2026-11-11): D9 changed. The mod zips are optional
  files of the `tes3-es` page from its first release, and the errata
  stays in the bundle. The description gained a section on the two files,
  with each mod's version typed as the README's table types it, and the
  tes3-es LEEME says where the files are.

## Follow Up

- [ ] FU1. A startup warning when the English mod is not the version an
  overlay is built for (AR7). OpenMW's Lua cannot read a file's version,
  and once the overlay loads every record of the pinned version shows our
  copy, so a check would have to find a record the pinned version lacks.
- [ ] FU2. The errata as an optional file on the `tes3-es` page, which D9
  leaves out of the first release: it masters both overlays, so it needs
  install text and its own notes once the errata's shape settles (STATUS
  "The errata's shape").
- [x] FU3. The header comments of `layers/pfp/layer.toml` and
  `layers/expansion-delay/layer.toml` still describe the plugin as a
  same-name replacement ("the English mod's own file name").
