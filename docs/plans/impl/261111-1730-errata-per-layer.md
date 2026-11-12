# Each layer ships its own errata

Status: committed, 2026-11-11 (see Commit progress); PO8 is closed
(STATUS.md holds what the owner saw and what an OpenMW run showed in
place of playing, 2026-11-12). The owner ruled on 2026-11-11 that 0.0.7, the
first public release, waits for this work: a player gets the errata's
fixes with any set of mods, in a way that holds for many more mod layers.
It amends DEC-0534 (the errata is built on the whole set and ships only
in the bundle) and DEC-0431(4) (the errata loads last), and reverses OOS3
and RI4 of
`docs/plans/20261025-errata-plugin.md`.

## Problem, outcome, evidence

Problem. `Fe de erratas (es)` is one plugin built on the whole set. Its
masters are every plugin of the set (DEC-0534(3)), and OpenMW refuses a
plugin whose master is missing. So only a player with both English mods
and both overlays can load it, and only the `tes3-es-completo` bundle
ships it. A player of `tes3-es` alone, the common install, gets no fix.
Each new mod layer would add a master and shrink that group further.

Outcome. The fix log stays one table. Each layer that defines a record
the log fixes ships an errata of its own, loaded right after that layer's
plugin. A player gets every fix that applies to what they installed, and
no build depends on which other mods they have.

Evidence. Scratch scripts `errata-research/measure.py`, `counts.py` and
`dials.py` call `tools.build.errata` on the build of 2026-11-11 (tree at
b72dd974).

- E1. The log holds 846 rows on 862 records. The Patch for Purists
  overlay defines 821 of those records; core alone defines 41; the
  Expansion Delay overlay defines none.
- E2. Today's build applies 108 rows (78 on records the PfP overlay
  defines, 30 on core-only records), finds 556 already made by PfP
  ("no-op") and lets 182 yield to PfP's own fix. It carries 117 records
  and 21 DIALs.
- E3. Built on core alone, the errata carries all 846 rows with 0
  problems. The first design shipped 29 of 723 because it left out every
  record a mod defines (commit 1df39730; `docs/plans/20261025-errata-plugin.md`,
  RI5); here the mod's errata owns those records instead.
- E4. A simulated load of the per-layer builds ends with the same logged
  records, whole, as a whole-set build on the same plugins, for four
  installs: the full set, core alone, core with PfP, core with Expansion
  Delay. Only the full set is compared with a build that exists today.
  Where a line sits within its topic was not compared.
- E5. The build already judges against a list of mods it is given
  (`tools/build/errata.py#errata`), and the `pfp` column is judged on
  core plus PfP alone (`tools/build/errata.py#against_pfp`).
- E6. Masters are the only order OpenMW enforces. Core's errata cannot
  master an overlay, so the engine would let it load after one. There it
  would return about 745 PfP records to core's version: 244 with PfP
  changes outside the logged fields, and 11 that PfP deletes.
- E7. The English PfP defines 479 of the 862 records core's errata would
  carry, and the shipped overlay defines every one of them (review script
  `errata-review/cover.py`). So where the English mod loads after core
  and its record replaces the errata's, the overlay and then the mod's
  errata restore it. This rests on the overlay's coverage gate
  (plan/261111-1152/D2).
- E8. OpenMW places a line by comparing its new `prev_id` with the stored
  record's, not with where the line sits
  (`references/openmw/components/esm3/infoorder.hpp#InfoOrder::insertInfo`),
  and `tools/mods/merge.py` models that rule. Core's errata copies core's
  `prev_id`, so it replaces each line in place.
- E9. A plugin that masters core's errata is unticked in the launcher when
  core's errata is, but a `content=` line deleted by hand leaves it in
  the list, and OpenMW then refuses to start for the missing master
  (plan/261111-1152/E11).
- E10. The launcher lists a folder's files by name, moves each master
  ahead of the plugins that need it, and shows ticked files in
  `openmw.cfg` order
  (`references/openmw/components/contentselector/model/contentmodel.cpp#ContentSelectorModel::ContentModel::sortFiles`).
  The engine refuses a plugin loaded before its master
  (`references/openmw/apps/openmw/mwworld/esmloader.cpp`). So the masters
  of D2 and D3 already place each errata after its layer's plugins; the
  file name only has to read well. A master name is matched ignoring
  ASCII case only, so the name carries no accent.
- E11. The real OpenMW 0.52 (2026-11-11), on the zips of
  `just release --dirty` at 0940a96a, each install set up as the zips'
  notes say: the English mods' data and content lines first, then each
  zip's block at the end. A global Lua script printed every dialogue
  line with each field a log row can name (its `conditions`, speaker,
  cell, rank, disposition and sex filters, quest flags, result script),
  each topic's line order, and the logged fields of every NPC, creature
  and spell (scripts, profiles and logs in the scratch `engine3/` folder
  of the session). Every one of 13 runs loaded its plugins and finished
  the dump, with no error in the log. PO2: the full set gives 0
  differences of 44,035 printed records and topics against the English
  mods plus the whole-set 0.0.6-dirty bundle of b72dd974; with the
  English PfP after core's block, or between `Morrowind (es).esp` and
  `Tribunal (es).esp`, it gives 0 too. With every errata line deleted, it
  differs from both in 117 lines, all of them records the erratas carry.
  PO3: `tes3-es` alone differs from its run without the errata in exactly
  the log's 862 records and nothing else, and the sampled ones read as
  the log's `now`: Brerama Selas female with a female head and hair, the
  Wandering Pilgrim's decline entry finished, `shockball` area 5 and
  magnitude 20, `corprus` with its appended disease resistance,
  `centurion_spider_tga1` soul 0 and blood 2. PO4: the core-alone,
  core-with-PfP, core-with-Expansion-Delay and full-set installs start,
  with and without the errata. The PfP install against its run without
  errata differs in the same 117 lines as the full set, and the
  Expansion Delay install in the same 862 as core alone. The headers
  name the masters of D2 and D3 (tes3conv). Not covered: the launcher's
  untick (E9), and anything a player must see or hear (PO8).

## Decision

- D1. One log, one errata per layer that needs one. A layer gets an
  errata when its plugins define a record the log fixes; a layer with
  nothing to carry ships none (Expansion Delay today, E1).
- D2. Core's errata masters only what core's plugins master, plus those
  plugins. It carries every row, applied to the record as core leaves it
  (E3). Its `content=` line sits in the `tes3-es` paste block, right
  after core's plugins. It is on by default. A player drops the errata
  by deleting every errata line, core's and each mod's, or by unticking
  core's errata in the launcher: a mod's errata cannot load without
  core's (D3, E9). The notes say so in those words (DEC-0431(4)).
- D3. A mod layer's errata masters its own chain and core's errata: the
  English masters, core's plugins, core's errata, the English mod and the
  layer's overlay. It masters no other mod layer's plugin. Its `content=`
  line sits in that layer's paste block, right after the overlay.
- D4. A mod layer's errata carries every record that core's errata
  carries and the layer's overlay defines, and with each split line its
  other half, whichever layer defines it (DEC-0534(2)): the group is the
  unit. Each record starts from the overlay's version, or from core's
  for a half the overlay lacks, and the group is judged together as
  today: it takes our fix, or it yields whole where the mod fixed the
  slip its own way, and then carries the overlay's records unchanged. A
  record the overlay deletes is carried as a delete. So wherever a mod's
  errata is loaded, the place of core's errata no longer matters for that
  mod's records (E6). The overlay's coverage of the English mod is the
  premise (E7).
- D5. Every zip ships its layer's errata. The bundle is every zip's
  content in one folder and nothing more; its block keeps the same order.
- D6. The player notes, the Nexus description and each errata's header
  description say what the errata is and where it loads, in the player's
  name for it (D8). The notes and the description also say how to drop
  it, and that many of its fixes are ones Patch for Purists also makes,
  with a link to the mod, which fixes far more. No text says an errata
  loads last.
- D7. The checks that prove the errata today prove each errata against
  its own chain: every row still holds on the English master, each errata
  differs from its base only in logged fields, and `load-order` replays
  each errata in its place.
- D8. The errata gets a new name for players (owner, 2026-11-11: "Fe de
  erratas" reads oddly; the name should say what the plugin does and
  which mod it goes with). A file is named
  `<English name> - <label> (es).esp`, where the English name is
  `Morrowind` for core and the mod's own for a mod layer, and the label
  is "correcciones extra" (owner, 2026-11-11):
  `Morrowind - correcciones extra (es).esp` and
  `Patch for Purists - correcciones extra (es).esp`. Next to a mod's
  name it reads as "fixes beyond the mod's own". The trailing ` (es)` stays, as on every file of
  ours (TOOL-0370(2)), and it makes each errata sort right after its
  overlay in a list by name. Player text calls the errata by its label.
  "Errata" stays the project's word in tools, checks, the log and docs.

## Invariants

- I1. Full set, same game: with every layer installed as the notes say,
  each logged record ends as today's whole-set errata leaves it.
- I2. Any subset, right fixes: for every set of installed layers loaded
  in the notes' order, each logged record ends as a whole-set build on
  exactly those plugins would leave it.
- I3. No errata names a plugin outside its layer's chain and core's
  errata, so no install is refused for a mod the player does not use.
- I4. A mod's work survives a misplaced core errata: with a mod's errata
  loaded, moving core's errata anywhere after core's plugins changes no
  record that mod's overlay defines, no line's place in its topic, and
  brings back no record the mod deletes.
- I5. A split line's halves are judged together in each errata, so no
  errata ships half a fix (DEC-0534(2)).
- I6. Core's three plugins stay a translation: no fix enters them
  (DEC-0431(2)).
- I7. A layer's errata is rebuilt from its own chain alone. Adding a mod
  layer changes no other layer's errata.

## Proof obligations

- PO1 (I1, I2). `load-order` replays each errata in its place for core
  alone, core with each mod layer, and the full set, with the English mod
  before, between and after core's plugins, and finds each logged record
  and each line's place as a whole-set build on those plugins leaves
  them. I7 and D3 make the other subsets redundant, so the replays grow
  with the layers, not with their combinations.
- PO2 (I1). In OpenMW, a dump that prints every field a log row names is
  equal for the full set with the per-layer erratas and with today's
  errata, and a control run without any errata differs from both.
- PO3 (I2). In OpenMW, `tes3-es` alone with core's errata starts, and a
  sample of fixed records reads fixed in the dump (Brerama Selas's sex
  among them).
- PO4 (I3). Each errata's header lists exactly the masters of D2 or D3,
  and OpenMW starts each install of PO1 from the release zips as their
  notes say, and again with the errata dropped as the notes say, Patch
  for Purists installed.
- PO5 (I4). `load-order` replays core's errata placed after each overlay,
  with that mod's errata last, and finds the end state of the right
  order. Its fixture holds two linked lines whose core `prev_id` differs
  from the overlay's, and a record the overlay deletes.
- PO6 (I5). A test splits a line's halves across core and a mod, and has
  a mod split off a twin core keeps whole, and finds both halves fixed
  or both yielded once every errata is loaded.
- PO7 (I7). A test adds a mod layer to a fixture tree and finds the other
  layers' erratas byte-identical.
- PO8. The owner plays the installed zips: a fixed record reads fixed
  with core alone and with Patch for Purists (owner's pass).

## Non-goals, accepted risks, rejected ideas

- OOS1. Renaming the errata's tools, checks and tables. Only what a
  player reads changes (D8).
- OOS2. Sending the log's rows to Patch for Purists' author.
- AR1. A player who drops a mod's errata and also moves core's errata
  after that mod's overlay loses the mod's changes on the logged records
  (E6). It takes two hand edits against the notes.
- AR2. Two mod layers that define the same logged record rely on the
  notes' order between their blocks, as their overlays already do. No
  such record exists today (E1).
- AR3. A player without Patch for Purists gets the fixes the mod also
  makes (580 of the first 723 rows came from its leads). Each is a slip
  the game's own data shows, proved on the English master (DEC-0433);
  the notes credit the mod (D6).
- RI1. One errata per combination of mods: the player must pick, a wrong
  pick undoes a mod's records, and the count grows with every layer
  (`docs/plans/20261025-errata-plugin.md`, RI4).
- RI2. Core's errata alone, loaded last: it replaces whole records a mod
  defines (E6).
- RI3. Putting each fix into the layer's own plugin: core stops being a
  translation, and the fix can no longer be dropped (DEC-0431).
- RI4. Only our own rows in core's errata, leaving the shared ones to
  Patch for Purists: about a third of the fixes for the common install,
  to avoid an overlap the credit already answers.
- RI6. `<mod> (es) - <label>.esp`, the overlay's name with a tail: it
  sorts before its overlay (a space sorts before a dot), and it drops
  the trailing ` (es)`. The masters already tie the errata to its
  overlay (E10).
- RI7. "finales" in the label: core's errata loads before every mod
  block (D2), and a player reads the word as "definitive".
- RI5. A mod errata that carries only the records it fixes, without D4's
  re-carried records: the engine then lets a misplaced core errata undo
  the mod (E6).

## Implementation discretion

- Where a keep row of `errata-keep.tsv` lives once a mod layer's errata
  uses it, as long as an unused row still fails its check.
- Whether the `pfp` column and `just errata-pfp` stay, now that the PfP
  errata is that same judgment (E5).

## Open questions

None. Q1, the label, is settled in D8. Labels rejected there:
"correcciones" alone (reads as fixes to the mod or to our translation),
"erratas" (typos only; a wrong sex is not one), "correcciones del
original" (the original game or the original mod?).

## Commit progress

- [x] C1. feat(errata): judge an errata on one layer's chain, a mod layer's re-carrying its overlay's records
- [x] C2. feat(errata): each layer ships its errata, named "correcciones extra"
- [x] C3. docs(errata): record the OpenMW runs of the per-layer erratas

## Implementation notes

- C1. `tools/build/errata.py#erratas` builds each layer's errata, header
  included, beside today's `ship`, which still builds the one errata;
  C2 wires it into the build. A mod layer's errata reads its shipped
  overlay (`tools/mods/generate.py#shipped_json`), the file the player
  loads, not the built JSON the whole-set build reads. On the build of
  2026-11-11 the two agree on every record core's errata carries
  (review script `errata-review/chain.py`).
- C1. A group joins a mod layer's errata when the overlay defines one of
  its halves that core's errata carries; its other half comes along
  whichever layer defines it. Its lines sort by the overlay's index of
  the group's first overlay half, male before twin, so a half the overlay
  lacks sits next to its partner.
- C1. The keep is passed to every errata's judgment, and a keep row is
  stale only when no layer's errata yields by it (`erratas` returns those
  problems); `errata-keep.tsv` stays where it is.
- C1. On the build of 2026-11-11, `erratas` gives core's errata 846
  applied rows and 1042 records; Patch for Purists' errata 78 applied,
  556 no-op and 182 yielded rows on 1003 records (E2's counts), no
  problems and no stale keep row; Expansion Delay none (D1).
- C1. No TOOLING entry yet: C1 changes nothing the build writes. C2,
  which ships the erratas, adds it with the DEC-0534 amendment.
- C2. A mod layer's errata sorts each line by its own overlay index,
  not by its group's first half: the overlay may write a female twin
  before its male line, and the twin then kept the male's `prev_id`
  slot and broke the replay of core's errata after the overlay (PO5).
  A half the overlay lacks still sorts by its partner's index.
- C2. The `pfp` column and `just errata-pfp` stay; they read the same
  per-layer judgment (`tools/build/errata.py#erratas`).
- C2. `load-order` replays each mod layer alone and, from the last mod
  layer, the full set; core alone is not replayed, since its errata is
  the oracle's own build. The old `top` argument of `replay` is gone.
- C2. A mod layer ships an errata when its built file exists
  (`tools/layout.py#Tree.errata_files`): Expansion Delay's build writes
  none. The bundle is still made only when core keeps an errata log.
- C2. DEC-0534 and DEC-0431(4) now state D1 to D5 within the 150-word
  cap. To fit, DEC-0534 drops the player name (TOOL-0370(2) and DIGEST
  hold it), the 2026-10-27 Rejected item "builds with and without PfP"
  (the per-layer builds are those builds now) and "silent yields for
  want of slots" (Rule (2) already fails them). D6 to D8 live in the
  notes, the headers and TOOL-0370(2). The new TOOLING entry is
  TOOL-0617.
- C2. Core's header description says only "corrige errores del juego
  original": "en la traducción" read as fixes to the translation, the
  misreading Open questions cites against "correcciones" alone.
- C3. The engine runs are E11. They use OpenMW 0.52, whose Lua API
  reads a line's `conditions`, so the dump covers every field the log
  names; a creature's `sound` row is its `baseCreature`. The dump stays
  a scratch script, as in plan/261111-1152/E16: no check reruns it. The
  full set also ran with the English PfP after core's block and between
  core's plugins, the two other places PO1 replays.

## Follow Up

- [ ] FU1. DEC-0609's Why and Rejected (`docs/DECISIONS.md#dec-0609`)
  still say the errata ships only in the bundle, so an errata row
  reached bundle players only. Every zip now ships core's errata; the
  owner may want to revisit whether Deval's clip fix belongs in the log.
