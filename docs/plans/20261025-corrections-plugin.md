# Fe de erratas (es): base-game fixes built on the whole set

Status: redesigned 2026-10-27, after C1 and C2 shipped the first design
(rows held off every record a mod layer defines). The owner
chose: the errata plugin is built on top of the whole set it corrects,
requires every plugin of that set as a master, and ships only in a bundle
zip with all the layers. Reviewed; the owner chose yielding (D9) on
2026-10-27.

## 1. Problem, outcome, evidence

Problem. The first design holds back every log row on a record a mod layer
defines. That keeps the plugin safe to load in any order, but at the last
`just check` it ships 29 of 723 rows. 694 held rows reach no player: 580
are fixes PfP itself makes, and 114 are slips we found on records PfP
also carries, which may or may not be fixed there.

Outcome. A `Fe de erratas (es).esp` built for one load order: core's
plugins, then each mod layer's plugin, then the errata last. Each record
it carries is the last earlier plugin's version of that record with the
logged fields changed, so it undoes nothing of a mod. It ships in a
`tes3-es-completo` zip that holds every layer and the errata in one
folder with one paste block. The other zips stay as they are; none of
them carries the errata.

Evidence (measured at bb231f10 against the built
`tmp/pfp/Patch for Purists.json` and `tmp/expansion-delay/Expansion
Delay.json`; OpenMW f4bec41 in `references/openmw`):

- E1. `layers/core/tables/corrections.tsv` holds 723 rows: 581 with
  lead `pfp`, 142 the project found itself. The build ships 29 and holds
  694 (the `corrections-build` report).
- E2. 114 own rows sit on 106 records pfp-es defines; every pfp-lead row
  does. Expansion Delay defines none of the logged records.
- E3. On at least 38 of those 106 records pfp-es already holds our value
  in every logged field. 59 rows add a filter (`was` null) and were not
  compared; one is a `script_text` row.
- E4. An INFO of a later plugin keeps its place when its `prev_id`
  equals the one stored for it, and moves otherwise
  (`components/esm3/infoorder.hpp#InfoOrder::insertInfo`).
- E5. An INFO, Npc, Creature or Spell of a later plugin replaces the
  whole record. A record two plugins carry is whichever loads last, whole.
- E6. The plugin copies each corrected line's DIAL before it
  (tools/build/corrections.py), and pfp-es defines 1262 DIALs.

## 2. Decision

- D8. Base record. For each row, the errata starts from the record as
  the last plugin before it in the set's order defines it: a mod layer's
  generated plugin when one defines it, else core's. Identity is
  DEC-0045's (type, id, and topic for a DialogueInfo); a split line's
  twin follows its male line's row. A DIAL the errata copies is resolved
  the same way on its own: its last-loaded definition, whichever plugin
  its INFO came from. Starting from the last version keeps a mod's other
  changes and its `prev_id` (E4, E5).
- D9. Each row is judged on its base record's field (owner, 2026-10-27,
  after PO12 found 192 rows a mod fixed its own way):
  - `was`: the slip is there, and the errata applies `now`;
  - `now`: an earlier plugin already fixes it, and the row is a no-op;
  - anything else, or a record the base deleted: the row yields. The mod
    changed that field its own way, so its version stands; the build
    lists the record and what its base holds.
  A row on a filter field counts only when the base's filter in that
  slot tests the same thing as core's (`slot_key`), before or after the
  record's logged rows; otherwise it yields. So row 41 (INFO
  2353436633063728922, `PCRace` to `Random100`) is a no-op on PfP's
  record, which already tests `Random100`, and row 272 (INFO
  936319538248841994) yields: core's slot tests `TG_BitterBribe`, PfP's
  `FG_ElithPalSupply`. An empty-slot row (`was` null) compares how the
  base and core test its filter's variable, whatever the slot: the base
  testing it as core plus the row's filter is a no-op, as core does
  applies (in the row's slot, or the lowest free one when a mod filled
  it), and otherwise the row yields; with no free slot it yields too. A
  `script_text` row replays its delimiter fix on the base's script. A row
  the build cannot judge fails it. The errata carries only records with
  at least one applied row.
- D10. Masters. The errata names as masters every plugin of the set it
  is built on: the English masters, core's plugins and each mod layer's
  plugin, in load order, whether or not it changes a record of each. The
  set is fixed, so its place in the load order is too.
- D11. Packaging. `just release` writes a bundle `tes3-es-completo`:
  one folder holding every layer's release content and the errata, one
  `LEEME.txt`, and one `pegar-en-openmw.cfg` whose `content=` lines are
  the set's order with the errata last. It shares core's version and gets
  its own `releases.tsv` row (TOOL-0532), and `just publish` uploads it.
  No other zip lists the errata.
- D12. The plugin is renamed `Fe de erratas (es)`, the bundle's name for
  it in `LEEME.txt` and the README's "What's translated".
- D13. A new DECISIONS entry replaces the first design's (deleting it and its
  DIGEST cite) and amends DEC-0431(4) in the first commit.

Kept from the first design: the build runs after the mod builds, from
the plugins that same run wrote, and fails when a mod's generated plugin
is missing (the C1 runner order and its test). The `corrections` check
keeps proving every row against the English masters and core. `just
play` loads the errata after every layer.

## 3. Invariants

- I2. The log is the only source of a correction (DEC-0431(3), kept);
  the errata is a function of the log and the built plugins of the set.
- I4. Every record the errata carries equals its base record (D8) except
  in the fields of its applied rows. A check proves it on every `just
  check`, DIALs included.
- I5. No row is silently dropped: every row is applied, a proved no-op,
  or yielded and listed in the build's report (D9).

## 4. Proof obligations

- PO7. A test: a row on a record a fixture mod defines is built from the
  mod's record, keeping the mod's other fields and `prev_id`; a row on a
  record no mod defines is built from core's.
- PO8. A test for each D9 case: `was` applies, `now` is a no-op and
  leaves the record out, another value yields, a deleted base yields; an
  empty-slot row whose filter the base holds in another slot is a no-op,
  whose variable the base tests otherwise yields, and whose slot a mod
  filled takes a free one; a filter row whose base slot tests another
  variable yields even when its value equals `was`, and a filter-id row
  whose base slot already tests the logged `now` is a no-op.
- PO9. A test: the errata's header lists every plugin of the set as a
  master, in order, a mod it changes no record of included.
- PO10. A test of I4: an errata record that differs from its base in a
  field no applied row names fails the check; so does a DIAL that
  differs from its own last-loaded definition, including a later
  plugin's DIAL over a topic whose corrected INFO an earlier plugin
  defines.
- PO11. A test: the bundle folder holds every layer's plugins and the
  errata, and its paste block's `content=` lines are in the set's order
  with the errata last; a bundle with other content than its row is
  refused like any layer. The publishing tests prove `just publish`
  uploads the bundle and checks its release row with the layers'.
- PO12. Before the D9 gate lands, the build's report gives the applied,
  no-op, yielded and failing counts at the current pins, and the owner
  has ruled on what the failing rows show.

## 5. Done test

1. `just check` passes and reports applied, no-op, yielded and failing
   rows (0 failing).
2. `just release` writes `tes3-es-completo-<version>.zip` with a clean
   row.
3. In game, from that bundle installed as its `LEEME.txt` says: a fix
   on a record no mod defines plays as corrected (the High Elf "snowman"
   Attack line no longer fires for an Orc), and one of the own rows on a
   PfP record plays as corrected with PfP's other change to that line
   intact.

## 6. Non-goals, accepted risks, rejected ideas

- OOS1. New corrections. The open leads (STATUS "Base-game corrections")
  feed the log as before.
- OOS2. Reporting our fixes to the PfP authors. Worth doing; separate.
- OOS3. A player without PfP gets no errata. The plain tes3-es zip stays
  a pure translation; the bundle is the fixed game.
- AR1. A record a mod adds later, between a PfP release and our rebuild,
  is caught only when the mod's new version is fetched and built.
- RI1. Deleting the log rows PfP covers: a PfP version that drops a fix
  would lose it silently. Under D9 such a row turns from no-op to applied
  with no edit.
- RI2. A stored list of PfP's record ids: a copy of what the built
  plugin already says, which drifts.
- RI3. Putting the fixes in pfp-es: each would be a PfP deviation, and
  the log would split in two.
- RI4. Two errata builds, one for players with PfP and one without: a
  partial copy of PfP's own fixes, and a player with the wrong one loaded
  after pfp-es would undo PfP's records.
- RI5. Holding rows off mod records (the first design): safe in any order, but it
  ships 29 of 723 rows.
- RI6. Failing each row a mod fixed its own way for the owner: a ruling
  per row, each between two fixes of one bug.

## 7. Implementation discretion

The report format; whether D8's lookup reuses the C1 identity code; how
the bundle folder is assembled from the layers' folders; the bundle's
`LEEME.txt` wording.

## 8. Order

1. D8, D9, D10, D12 and D13 in the build and the I4 check, which
   replaces the overlap check and deletes `corrections-duplicates.tsv`
   and `CORRECTIONS_SHIPPED`; PO7 to PO10. PO12 runs first and its
   failing rows reach the owner before the gate.
2. D11, the bundle, with PO11 and the done test.

## 9. Owner calls

- OC3. Patch for Purists' assets. Resolved (owner, 2026-10-27): its
  meshes and textures may not be redistributed, so the bundle carries
  none. Its `LEEME.txt` asks for the English PfP, its `data=` line before
  the bundle's and no `content=` line of its own, as `pfp-es` does.

## Commit progress

- [x] C1. feat(corrections): build the plugin from the rows no mod layer defines, after the mod builds
- [x] C2. feat(checks): prove the corrections plugin shares only listed duplicates with the mod plugins
- [x] C5. feat(corrections): build the errata on the whole set, each row on its last-loaded record
- [x] C6. feat(release): ship the errata in a tes3-es-completo bundle

## Implementation notes

- C5: the empty-slot rule compares how the base and core test the
  filter's variable, whatever the slot (`tools/build/corrections.py#tests_of`).
  The first reading, "an equal filter in the base", added a second bound
  beside a mod's own (row 185: PfP's `MV_BountyHunter < 110`, ours `< 120`)
  and doubled a filter a mod had added in another slot.
- C5: `slot_key` moved from the `corrections` check to the build, which
  both now use.
- C5 at bb231f10's pins plus this commit: 74 applied, 465 no-op, 184
  yielded, 0 failing of 723 rows.
- C6: the bundle's name is the root layer's release name plus
  `-completo` (`tools/layout.py#Tree.bundle`), and it exists whenever the
  root layer keeps a corrections log. Its `releases.tsv` row is keyed by
  that name in the `layer` column. Only the bare `just release` stages it:
  naming a layer releases that layer alone.
- C6: done test 2 (a clean `just release`) waits for the next release,
  which bumps the version; done test 3 is the owner's, in game.
- After C6, a review found three gaps, fixed together. An empty-slot row
  was compared with core before the earlier rows on its record, so a cap
  after a row on the same variable yielded (rows 269 and 270). A line
  only a mod splits by player sex got its rows on the male half alone
  (`tools/build/corrections.py#mod_twin`). And `corrections-base` did not
  check the value of a `quest_state` or `script_text` row, nor an added
  filter's slot.
