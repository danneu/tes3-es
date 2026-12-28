# Spanish for Morrowind Rebirth 7.2

Status: done (2026-12-27): 0.2.0 ships its layers. PO8 and PO9 have no
recorded result. The Tamriel Rebuilt work (plan/261126-1044) has since built much of
the tooling below, so read these first:

- `rebirth` heads a set of its own by `[mod] bundle = false` (TOOL-0647)
  and names in `without` the bundle layers its players cannot load
  (TOOL-0896). Both replace D2's named install sets.
- The alternate main plugin is not supported (research/3/D7, owner,
  2026-12-22). D6, I6, PO5 and Q1 are void, and so is PO8's run with it.
- A name is one row per English name (TOOL-0649), new cells, topics and
  dialogue units are batches of their own (TOOL-0686, TOOL-0717,
  TOOL-0714). They replace the run sizes of "Delivery order".
- The first draft build (2026-12-22) counts 5,349 strings that need
  Spanish: 4,190 names, 845 dialogue strings, 244 books, 26 effect
  descriptions, 41 script literals, 2 settings and 1 rank; 183 cells and
  regions and 27 topics come beside them.

This is research/3 roadmap A1. It follows the
owner's directions research/3/D1 and D5 to D9, and rests on
research/3/F7, F9 and F10 and on the measurements below (E1 to E9).

Who writes what. The orchestrator writes `docs/DECISIONS.md`,
`docs/TOOLING.md`, `docs/GUIDELINES.md`, `docs/ROADMAP.md`, `README.md`,
the `justfile` and the DIGEST lines of new entries. An implementer hands
those texts to the orchestrator and does not edit those files.

## Problem, outcome, evidence

A Rebirth player sees English wherever Rebirth adds or rewrites text.
Worse, in our documented order every English mod loads before core, so
core's vanilla copy of a record Rebirth changes wins over Rebirth's
(research/3/F7, DEC-0612). Our Patch for Purists and Firemoth layers are
built for files a Rebirth player does not load.

Outcome: a player who installs English Rebirth 7.2 as its readme says
and loads our files on top sees Spanish for Rebirth's main plugin, its
bundled patch plugin, each add-on with text and Rebirth's Firemoth
plugin, with Rebirth's logic intact. No Rebirth file is redistributed
(DEC-0612). The roadmap's A2 is the in-game proof.

### What each Rebirth file is, and what loads with it

From research/3/F7, F10, the readme (sections 4.01, 4.1, 5.7, 5.7.3) and
`Compability Patches/Readme.txt`. Every file but the patch plugin masters
only the English masters (E1).

| File | What it is | Our layer |
| ---- | ---------- | --------- |
| `Morrowind Rebirth [Main].ESP` | the mod; the only required file | `rebirth` |
| `Alternate Version/Morrowind Rebirth [Main].ESP` | same name; replaces the main plugin; 50 records differ in values (F10) | none (research/3/D7) |
| `Morrowind Patch Project v1.6.6 [For Rebirth].esm` | the 2014 patch, edited for Rebirth; replaces Patch for Purists; optional; loads before the main plugin (readme 5.7) | `rebirth-patch` (research/3/D6) |
| `Morrowind Rebirth - Mercenaries [Addon].ESP` | hired followers: NPCs, lines, 13 topics and a journal; "a bit experimental" (readme 4.1) | `rebirth-mercenaries` |
| `Morrowind Rebirth - Tools [Addon].ESP` | renames 36 tools to sort by kind | `rebirth-tools` |
| `Morrowind Rebirth - Races [Addon].esp` | race powers: 31 new spells | `rebirth-races` |
| `Morrowind Rebirth - Birthsigns [Addon].ESP` | sign powers: 9 new spells | `rebirth-birthsigns` |
| `... Game Settings [Addon].ESP` | values only, no text | none (research/3/D8) |
| `... Skills [Addon].ESP` | 19 skills' rates; core restates the records | `rebirth-skills` (since 2026-12-28) |
| `Siege at Firemoth [For Rebirth].esp` | replaces the official plugin for Rebirth players | `rebirth-firemoth` (research/3/D9) |

Which of our layers a Rebirth player loads: core; the layers above
beside their English files; the official plugins' layers except
`firemoth`. Not `pfp` (readme 5.7.3: use the bundled patch instead), not
`expansion-delay` (5.7.3: Rebirth delays the Dark Brotherhood itself),
not `firemoth` (the compatibility readme: use the [For Rebirth] file
instead). The engine already refuses most wrong pairs, since each of our
plugins masters its English file; what does not refuse is our own
generated text (paste blocks, the bundle, notes, checks), which D2 makes
set-aware.

### Measurements

Read-only, 2026-11-13, worktree at `15458cd4` with other sessions'
uncommitted edits. Dumps by tes3conv of the owner's copy, keyed by
`tools/mods/source.py#keyed`; strings by `tools/mods/store.py#record_strings`
(every visible text field and script literal); core's records from
`tmp/core/*.json`. Scratch scripts `measure.py`, `officials.py`,
`shadowed.py` in the session scratchpad's `planner/` folder.

- E1. Masters: the main plugin, the alternate, the patch plugin and every
  add-on master only the three English masters; `Siege at Firemoth [For
  Rebirth].esp` masters `Morrowind.esm`. No add-on masters the main
  plugin.
- E2. Main against alternate: 50 keys differ (F10). The 4 MagicEffects
  differ in their enchanting flags, the 2 Creatures (`scamp_creeper`,
  `mudcrab_unique`) in gold, the 21 NPCs only in `mesh`
  (`base_anim.nif` against empty), the 23 Landscapes in land. Core
  writes the 4 MagicEffects (their descriptions are text OpenMW shows,
  `apps/openmw/mwgui/tooltips.cpp`), both Creatures (Spanish names) and
  12 of the NPCs. OpenMW treats an NPC model of `base_anim.nif` as no
  model: `apps/openmw/mwrender/npcanimation.cpp#NpcAnimation::updateNpcBase`
  takes it for the default skeleton (`isDefaultActorSkeleton`), and
  `apps/openmw/mwclass/npc.cpp#Npc::getModel` returns the settings'
  base animation either way. So 6 records carry both Spanish text and a
  value the variants disagree on: the 4 MagicEffects and the 2
  Creatures.
- E3. Main plugin, by string: 6,623 equal a master's on the same record
  and field; 2,400 sit on master records with other text; 4,252 sit on
  new records. Of the changed ones, 332 equal Patch for Purists' text
  and 367 the patch plugin's, on the same record and field.
- E4. Patch plugin, by string: 6,610 equal a master's; 2,376 equal Patch
  for Purists'; 243 equal the main plugin's; 220 (831,072 characters,
  121 of them book texts) sit on records the main plugin also writes,
  with text found nowhere else; 2,363 (527,314 characters; 2,081 dialogue
  lines, 145 doors) are found nowhere and sit on records the main plugin
  does not write. This supersedes F10's record-level estimate of about
  2,240 texts.
- E5. Cells: none of the main plugin's 186 new interiors holds a
  reference from a master, so none is a renamed master interior (F9's
  open question). Two unnamed master exteriors gain names: "Dren
  Plantation" (core's table has the row) and "Druscashti". Two new
  regions: "Deadlands Region" and "MRFakeExteriorRegion".
- E6. Topics: the main plugin adds 27 topics; Mercenaries adds 13 topics
  and one journal.
- E7. Add-ons against the main plugin: Birthsigns shares 3 keys with it,
  Mercenaries 15, Tools 1, Races 0. No add-on record's name or text
  equals a main-plugin one that differs from the master's, so the
  add-ons need no donor (D4). Mercenaries edits 11 cells.
- E8. Overlaps with our other mods: the patch plugin and the main plugin
  share 1,128 keys (1,069 not world records, 609 of them written by
  core). Each official plugin shares 0 to 15 non-world keys with the
  main plugin and 0 to 9 with the patch plugin. `Siege at Firemoth [For
  Rebirth].esp` against the official plugin: 2 new records (an NPC and a
  line), 1 script with other text, 42 records gone; it names the same 11
  interiors and region as `layers/firemoth/tables/cell-names.tsv`.
- E9. Errata: of the 850 rows of `layers/core/tables/errata.tsv`, about
  550 name a record the patch plugin writes and about 114 one the main
  plugin writes (matched by type and id; a twin by its male line). How
  each is judged is not measured (D10).
- No Rebirth asset path or stem equals one of core's assets, so
  Rebirth's textures do not shadow core's translated ones. Rebirth ships
  no voice files (`Sound/` holds `AM` and `AnCr`).

## Decisions

- D1. The layer set, all children of core. `rebirth`, `rebirth-patch`,
  `rebirth-mercenaries`, `rebirth-tools`, `rebirth-races`,
  `rebirth-birthsigns` and `rebirth-firemoth` are mod layers whose parent
  is core, each pinning its one English file. Naming rule (owner,
  2026-11-13): a group's main layer takes the bare name, and each related
  layer takes that name as a prefix. The folders stay flat under
  `layers/`; the prefix marks the group, not a parent. This mirrors the English
  files, which master only the masters (E1): each Spanish plugin masters
  its own English file, so the engine refuses it without that file
  (research/3/D8's "loads only beside its English add-on"). Order comes
  from `[mod] after`: `rebirth` after `rebirth-patch`; each add-on and
  `rebirth-firemoth` after `rebirth`. `rebirth` has the release folder;
  the other six ride in it (D3).
- D2. Install sets. A mod layer may name the install set it belongs to;
  one that names none belongs to every set. `pfp`, `expansion-delay` and
  `firemoth` name the default set; the seven Rebirth layers name the
  Rebirth set; the other official layers name none. `tools/layout.py`
  owns the relation and derives each set. Every reader that loads
  several mod layers together loads one set at a time: `load-order`'s
  combined replays and errata replays, the errata's whole-set judgment
  (`tools/build/errata.py#errata`), `layer-clash` pairs, `merge-order`,
  `script-compile`, `audience`, the cross-layer keys of `cell-names`,
  `just play`, every paste block, the bundle and the Nexus example
  (`tools/build/release.py#example`). `after` may name only layers that
  share a set with it. This is research/3/D9's check made by
  construction: no generated block or replay can pair two sets.
- D3. A mod layer may ride in a sibling mod layer's folder, not only its
  parent's (`[mod] in_parent`, TOOL-0620): the six other Rebirth layers
  ship in `rebirth`'s folder, switched off. Every paste block and bundle
  lists its files in tree load order, commented lines in their place,
  not after every live line. So `rebirth-patch`'s commented line sits
  before `rebirth`'s live one, and uncommenting it gives the right order.
- D4. Donors: reuse by identical English. A mod layer may name donor
  layers. A string with no own entry, whose parent partner's English
  differs from the mod's, takes a donor's own Spanish for the same
  record key and field when that entry's English fingerprint equals the
  mod's. The order is: own, parent, donor, refusal. A donor gives only
  its own entries, never what it took from its donors, so two layers may
  donate to each other. A donor's own entry on a line the donor splits by
  player sex (a `split` row of its `overrides.tsv`) is taken only where
  the taker splits the line too. A donor also gives its `cell-names` rows for cells the
  taker's English mod names alike. `prune` deletes an own entry that a
  donor gives with the same Spanish. Donors: `rebirth-patch` takes from
  `pfp` and `rebirth`; `rebirth` from `pfp` and `rebirth-patch`;
  `rebirth-firemoth` from `firemoth` (E3, E4, E8). This
  is research/3/D6's reuse done by a tool, with one owner per Spanish
  string.
- D5. `rebirth-patch` leaves to `rebirth` every key the English main
  plugin writes. Its build needs no Spanish for those strings and its
  shipped plugin holds none of those keys. Why: in every supported order
  the main plugin loads after the patch plugin (readme 5.7) and our
  `rebirth` plugin after ours, so those records are never seen from the
  patch plugin (E4: 220 strings, 831,072 characters). Restating them
  would also undo the main plugin's values for a player who has it but
  not our `rebirth` plugin. The relation is declared on `rebirth-patch`,
  is valid only between layers of the same sets where the shadowing one
  loads after, and `load-order` replays the shadowed layer only with the
  shadowing one.
- D6. Void (research/3/D7). The two main plugins. The pin records the alternate as an accepted
  variant: its sha256, size and the fingerprints of the records it
  writes otherwise. `fetch` accepts either file (today the whole download
  fails, as it holds two files of that name,
  `tools/mods/source.py#find`). The build reads the main plugin. A check
  fails when the shipped plugin holds a record the variants write
  otherwise, unless the difference is only one OpenMW reads alike (an
  NPC model of `base_anim.nif` against none, E2) or the record is one of
  the six of owner question Q1. That outcome decides how the six ship.
- D7. A master record Rebirth rewrites is re-read, not translated anew.
  Its batch item starts from core's Spanish (`es`), and carries core's
  English and Spanish (`meta.core_en`, `meta.core_es`, as
  `tools/mods/batch.py` writes today) and, new, the word diff from core's
  English to the mod's. The writer changes only what the English
  changed; an edit beyond the diff needs a `note`. A text that differs
  only in format takes core's Spanish through a format-reviewed row, as
  today.
- D8. How a patch-plugin line is judged where it meets a Patch for
  Purists ruling (DEC-0477). The patch plugin's English is the source
  for its own records, as any mod's is (DEC-0612). The rules that bind
  every mod layer apply to it through the same checks: `said` (a line on
  a voiced clip, DEC-0538), `player-sex` and `speaker-sex` (DEC-0388),
  the errata's yield rule (DEC-0534), `merge-order`. A `pfp` verdict
  (a Patch for Purists `DEVIATIONS.md` entry, a `said-keep` row, an override row) is a precedent,
  never copied: where a check names the same finding on a patch-plugin
  record, the layer writes its own row or DEV entry and cites the pfp
  one. Where no rule settles a line, it goes to the owner, one at a time.
  The patch plugin's fixes are not errata leads (OOS6).
- D9. Cells, regions and topics. Spanish cell and region names go only in
  each layer's `cell-names.tsv` (DEC-0634, TOOL-0635): the main plugin's
  186 new interiors and its new regions where the Spanish differs; no
  master interior is renamed (E5). `rebirth-firemoth` takes `firemoth`'s
  rows (D4). New topics take rows in each layer's own `topics.tsv`
  (`tools/mods/renames.py#Maps.own_rows`) under DEC-0052 and DEC-0639,
  and their links go through the layer's `links.tsv` as for any mod
  layer.
- D10. Errata. Each new layer whose shipped plugin defines a record
  core's errata carries gets its own errata, judged on its English mod
  (DEC-0534(3), `tools/build/errata.py#mod_errata`); a row yields, listed,
  where the mod changed the record its own way. So nothing new is
  decided here: the counts are measured on the draft layers (PO7), every
  yield is read, and a slot failure is the owner's (errata-keep). The
  whole-set judgment runs per install set (D2).
- D11. The official layers in the Rebirth set. All but `firemoth` stay
  usable with Rebirth (its readme names none of them) and name
  `rebirth` in `after`, since the readme loads other mods after the main
  plugin. Each record one of them shares with a Rebirth layer is judged
  in a `clash-keep.tsv` row, as with Patch for Purists (E8 counts them).
- D12. Each run is a batch run (docs/DEVELOPMENT.md#a-batch-run): Opus
  writes and verifies (DEC-0051), and nothing inside a workflow writes
  `layers/core/plugins/`. Names come before prose, so prose cites the
  names the player sees (DEC-0052). The order and sizes are under
  Delivery order.
- D13. Every new layer starts `draft = true` and leaves draft when its
  checks are at 0. Nothing is released until the owner asks
  (docs/DEVELOPMENT.md#releasing); the Rebirth zip then goes up as an
  optional file of the tes3-es page, as every mod zip does.

## Invariants

- I1. No paste block, bundle, Nexus example, check replay or errata
  judgment holds layers of two install sets.
- I2. Each Rebirth Spanish plugin masters its own English file and no
  other mod's English file.
- I3. Every record's logic is its English plugin's; only text and core's
  renames differ (DEC-0612), save what Q1 rules.
- I4. Spanish reused across layers is reused only for identical English
  on the same record and field, by D4; no string is copied by hand.
- I5. `rebirth-patch`'s shipped plugin holds no key the English main
  plugin writes.
- I6. Void (research/3/D7). Of the records the two main plugins write otherwise, the shipped
  plugin holds only those Q1 rules on and those whose difference OpenMW
  reads alike.
- I7. Every paste block and bundle lists its files in tree load order,
  commented or not.
- I8. A cell name keyed by two layers of different sets shows the same
  Spanish in both.
- I9. The default set's outputs do not change: every existing layer's
  built and shipped records, errata, release folders and the bundle,
  less the new declarations' own lines.

## Proof obligations

- PO1. Layout tests: a layer of one set and a layer of another never
  share a derived set; a layer naming no set is in every set; `after`
  naming a layer it shares no set with is refused; a rider whose host is
  no released sibling it loads after is refused. (I1)
- PO2. Release tests: a folder's paste block lists files in tree order
  with commented lines in place; the default bundle holds no Rebirth
  file; `example` refuses a page that lists two sets; a LEEME that names
  a plugin of another set outside its generated warning fails. (I1, I7)
- PO3. Generator tests: a string with no own entry and a donor entry of
  equal English on the same key and field takes the donor's Spanish; one
  whose English differs refuses as today; own wins over donor; a donor
  line the donor splits is not taken unless the taker splits it; a
  donor's donated string is not passed on; `prune` deletes an own entry
  equal to its donor's; a donor edit rebuilds the taker; a donor's
  `cell-names` row reaches the taker's `.cel`. (I4, I8)
- PO4. Shadowing: `rebirth-patch`'s shipped plugin holds no key the main
  plugin writes, its build refuses no string on them, and `mod-coverage`
  and `load-order` pass with it replayed before `rebirth`. (I5)
- PO5. Void (research/3/D7). Variant: `fetch` places either main plugin and refuses a third
  file; the variant check fails a shipped record of the differing set
  outside I6, and passes the layer as built. (I6)
- PO6. `just check <layer>` passes for each new layer; `just check`
  passes at release, with `load-order`, `layer-clash`, `cell-names`,
  `errata-build` and `errata-base` run per set.
- PO7. On the draft layers, before any run: each layer's errata counts
  (carried, applied, yielded, slot failures) are recorded in this plan,
  and every yielded row is read against D8. The refusal reports give
  each run's real size, recorded here.
- PO8. Scripted engine run (OpenMW 0.52), as plan/261113-0850/PO7: the
  Rebirth set in readme order (masters, patch plugin, main plugin, the
  six add-ons, `Siege at Firemoth [For Rebirth].esp`, the official
  plugins) with our files: no log warning names a file of ours; each
  Rebirth layer's text is in force (0 English-only). Again without the
  patch plugin, without each add-on, and with the alternate main plugin
  (with its rider if Q1 picks it): the six records hold that variant's
  values. The default set's profiles of plan/261113-0850 give the same
  dump before and after the tooling. (I3, I6, I9)
- PO9. Owner, in game (`just play`, Rebirth set): roadmap A2's looks. The
  title of `coc "Arvel Plantation, Slavemaster's Shack"`; the book "The
  Agony of a Scamp"; a line of the new topic "Petrocca bank"; a new NPC's
  name; hiring a mercenary and the follower topics; a Tools name; a
  Races power; "Firemoth, Keep" reading "Firemoth, Torreón". The commit
  of each layer lists its `coc` lines.
- PO10. I9 after each tooling change: every existing layer's built and
  shipped JSON, its errata and the staged release folders and bundle
  compared with the commit before, equal but for the declarations.
- PO11. `just check` wall time measured before `rebirth` lands and after
  it leaves draft (a 57 MB plugin with 20,614 records); the numbers go in
  the commit.

## Out of scope

- OOS1. The "[For Rebirth]" replacements of Project Cyrodiil, Skyrim Home
  of the Nords, Uvirith's Legacy and both Julan versions.
- OOS2. Tamriel Rebuilt and Tamriel_Data (roadmap B).
- OOS3. The Game Settings add-on: no text (research/3/D8).
- OOS4. Rebirth's optional archive (music, icons; readme 4.03).
- OOS5. Spanish voice for Rebirth's lines: it ships no voice file. A
  line on a vanilla clip takes the clip's Spanish, as today
  (`tools/mods/generate.py#clip_donors`).
- OOS6. The patch plugin's fixes as leads for core's errata log (no
  column like `pfp`, TOOL-0556).
- OOS7. The Spanish Rebirth on Nexus Mods (research/3 README, Rejected).
- OOS8. The vanilla engine.
- OOS9. A bundle for the Rebirth set, unless Q2 picks one.

## Accepted risks

- AR1. A player who loads the patch plugin without the main plugin sees
  English on the records D5 leaves to `rebirth`. Rebirth's readme never
  pairs them that way.
- AR2. The launcher, or a manual paste of core's block before ours,
  puts an official layer's line above `rebirth`'s. The few records they
  share (E8) then lose the official plugin's change. This is the case
  the owner left as won't fix for Patch for Purists (STATUS,
  "Launcher-first install"); the Rebirth LEEME tells that player to drag
  them down.
- AR3. Our plugin masters the main plugin at the main plugin's size; the
  alternate's differs. OpenMW matches masters by name only
  (`components/esm3/esmreader.cpp#ESMReader::resolveParentFileIndices`);
  the vanilla engine would warn (OOS8).
- AR4. A Rebirth update re-pins seven layers; `mod-coverage` names the
  strings each new version makes stale.

## Rejected ideas

- RI1. A chain core -> `rebirth-patch` -> `rebirth` -> add-ons. The patch
  plugin is optional, so `rebirth` cannot master its Spanish; the
  English add-ons master only the masters; and `tools/mods/renames.py#Maps`
  refuses a mod layer as a parent (plan/261104-1048/D10). Donors give
  the text reuse a chain would.
- RI2. Lifting that refusal so the add-ons build on `rebirth`. It costs a
  second merged view in every reader of `Maps` and buys nothing D4 does
  not.
- RI3. A script that copies pfp's Spanish into the new stores. Two owners
  of one string drift; a donor is read at build time.
- RI4. Matching donor Spanish by English text alone, across records. The
  same words can need other Spanish in another record (a name, a sex
  split, a link).
- RI5. Translating the patch plugin's strings the main plugin always
  overrides (E4).
- RI6. Pairwise exclusion lists between layers. Sets would be derived as
  cliques; a named set states the fact once.
- RI7. Notes alone to keep the sets apart (research/3/D9).
- RI8. Two layers for the two main plugins.
- RI9. Folding the add-ons into `rebirth` (research/3/D8).

## Owner questions

- Q1. Answered 2026-12-22: the main plugin alone (research/3/D7).
  The six records the two main plugins disagree on and that carry
  Spanish text (E2): the enchanting flags of Drain Health, Invisibility,
  Fortify Attribute and Fortify Skill, and the gold of Creeper and the
  Mudcrab Merchant. A record ships whole, so research/3/D7's "restates
  none of the differing values" cannot hold for them: our plugin must
  restate them (core writes them, and loads after the English plugin),
  and whatever values it carries win for both variants.
  Recommendation: B. The `rebirth` plugin carries the main plugin's
  values, and the layer ships a second, commented plugin with the six
  records as the alternate has them and the same Spanish, which an
  alternate player uncomments; the variant check proves each plugin
  equals its variant on those six. Worst case: an alternate player who
  skips the note gets the main plugin's values, as under A; a main-plugin
  player who uncomments it by mistake gets the alternate's.
  Rejected: A, the main plugin's values for everyone, with a LEEME line
  saying so. Simpler (no second plugin), but the alternate player always
  loses the reason they chose that file.
- Q2. A bundle for the Rebirth set. Recommendation: none for now; the
  Rebirth zip is pasted after core's, as `patch-for-purists-es` was
  before the bundle, and the launcher route needs none. Rejected: a
  second bundle per release, which repeats core's whole folder (videos
  included) on the GitHub release for a route few players take; it would
  fix AR2 for the paste route only.

## Could not establish

- The errata's judgment on the new layers (D10): it needs the draft
  layers' shipped plugins. PO7 measures it.
- Whether "MRFakeExteriorRegion" is ever shown; the names run reads
  where Rebirth uses it.
- Whether Rebirth's six book-art images carry English words
  (`Data Files/BookArt/`); not opened (FU1).
- How the Mercenaries add-on's 11 cell edits interact with our other
  layers beyond `load-order`'s replay; that replay is the proof.
- Exact run sizes: E3 and E4 count strings before donors overlap and
  before core's partners resolve format-only text; the drafts' refusal
  reports give the real counts (PO7).

## Delivery order

Ordering constraints, not commit slices (slice-plan sets those).

1. Tooling, each change proving PO10: install sets (D2, with the set
   declarations of `pfp`, `expansion-delay` and `firemoth`); riders in a
   sibling's folder and blocks in load order (D3); donors (D4); the
   variant pin and check (D6); shadowing (D5); the diff in batch items
   (D7). Each lands with its TOOLING entry and DIGEST line.
2. The seven layers as drafts: pins from the owner's copy, `layer.toml`,
   no Spanish yet. Record PO7. Q1 is answered before `rebirth` leaves
   draft.
3. New terms go to the owner one at a time before their names are
   written, as plan/261112-1236/D7 did.
4. The runs, each Opus-written and verified (DEC-0051), sizes from E3,
   E4, E7 and F9 until PO7 replaces them:
   - R1, `rebirth` names: about 3,700 new named records (F9), the
     changed names among the 2,400 changed strings, 186 interior and 2
     region rows, 27 topic ids. Brief: a names brief modeled on
     `docs/briefs/20261024-pfp-p1-brief.md`, with DEC-0631 for cell
     heads and DEC-0639 for topic ids.
   - R2, `rebirth` re-read of changed strings (D7): the 2,400 changed
     strings less what donors give; 141 books (402,388 characters, F9)
     and 529 lines among them. Brief: a Rebirth prose brief modeled on
     `docs/briefs/20261024-pfp-p5-brief.md`, whose `changed` section
     states D7.
   - R3, `rebirth` new prose: 499 lines (50,550 characters), 164 books
     (100,767 characters) and the new scripts' messages (F9). Same brief,
     with the books brief for books.
   - R4, `rebirth-patch`: about 2,363 strings, 2,081 of them lines (E4),
     after donors and D5. The prose brief plus an addendum stating D8.
   - R5, the add-ons: Mercenaries' 283 strings (250 lines, 13 topics, a
     journal); Races' 31 and Birthsigns' 9 spells; Tools' 36 names. The
     names brief, then the prose brief with a Mercenaries addendum.
   - R6, `rebirth-firemoth`: its 2 new records and its script's changed
     messages; the rest comes from `firemoth` (D4).
   Each prose run is followed by the player-sex sweep of its layer.
5. The official layers' `after` and `clash-keep.tsv` rows (D11).
6. The Rebirth LEEME and paste block, README, STATUS; the Nexus
   description's Rebirth section as an owner text.
7. PO8 and PO9; the drafts leave draft.

## Follow-ups

- FU1. Done (TOOL-0921). Read Rebirth's book-art images; any with English words goes
  through `layers/<layer>/tables/bookart.tsv` as core's do.

## Implementation discretion

The keys that declare a set, a rider's host, donors and the shadowing
relation in `layer.toml` and the pin; where the variant check lives
(a new check or `mod-coverage`). Layer ids and the release folder name
(`morrowind-rebirth-es` proposed) may change before the first draft.
