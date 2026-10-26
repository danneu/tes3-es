# Correcciones (es): base-game fixes no mod layer makes

Status: reviewed twice and sliced (2026-10-26). The
owner chose the goal: keep a separate corrections plugin, generated on
core, for vanilla fixes Patch for Purists does not make, and log any case
where it deliberately repeats one. Packaging and the duplicate rule stay
open (section 9); the design must work for either answer.

## 1. Problem, outcome, evidence

Problem. DEC-0477(2) stopped shipping the corrections plugin, because it
and pfp-es would replace the same records. That held the whole log back,
including fixes PfP never makes. Players get none of those, with or
without pfp-es.

Outcome. A `Correcciones (es)` plugin that carries only the log's fixes
on records no shipped mod layer defines, plus any duplicate the owner
logs. Loaded with or without pfp-es and Expansion Delay, it neither
undoes a mod nor is undone by one.

Evidence (measured at bb231f10 against the built
`tmp/pfp/Patch for Purists.json` and `tmp/expansion-delay/Expansion
Delay.json`; OpenMW f4bec41 in `references/openmw`):

- E1. `layers/core/tables/corrections.tsv` holds 723 rows: 581 with
  lead `pfp`, 142 the project found itself.
- E2. 28 own rows sit on records neither built mod plugin defines. 114
  own rows sit on 106 records pfp-es defines; every pfp-lead row does.
  Expansion Delay defines none of the logged records. These counts
  matched by type and id only; D1's topic-qualified identity may shift
  them (PO5).
- E3. On at least 38 of those 106 records pfp-es already holds our value
  in every logged field. 59 rows add a filter (`was` null) and were not
  compared; one is a `script_text` row.
- E4. An INFO of a later plugin keeps its place when its `prev_id`
  equals the one stored for it, and moves otherwise
  (`components/esm3/infoorder.hpp#InfoOrder::insertInfo`). A record no
  mod defines is stored from core, so ours (core's `prev_id`) keeps its
  place even where a mod inserts lines around it.
- E5. An INFO, Npc, Creature or Spell of a later plugin replaces the
  whole record (tools/build/corrections.py). A record both plugins carry
  is whichever loads last, whole.
- E6. pfp-es defines 1262 Dialogue records. The corrections plugin copies
  each corrected line's DIAL before it (tools/build/corrections.py), so
  the two can share DIALs even when they share no INFO.

## 2. Decision

- D1. The shipped set is computed, never stored. A log row ships unless
  a mod layer descended from core defines its record, or the row is on a
  logged duplicate. A record's identity is DEC-0045's: type and id, and
  for a DialogueInfo its topic too (the DIAL it sits under in the mod's
  generated plugin, which carries core's topic names). A split line's
  twin `<id>F` counts as its male line, so a mod defining either one
  holds the row. Rows stay in the log: if a new
  PfP version drops a fix, its row ships again with no edit, and the
  leads table (DEC-0477(4)) already flags the changed lead for review.
- D2. Duplicates are a new keep table beside the log, a `corrections`
  sibling part of the layout (type, id, topic for a DialogueInfo, mod
  layer, reason), matched by D1's identity. It is the only way a shared record ships. It starts empty, so
  until the owner rules (OC2) no shared record ships.
- D3. The plugin is built after the mod layers it must avoid, from the
  mod plugins that same build wrote, and its build fails, rather than
  ships, when a mod layer's generated plugin is missing (a fresh clone
  without `just mod-fetch`). Today core's build generates it before any
  mod builds, so its generation moves out of core's build into a step of
  its own; core's build stays first, since the mod builds wait on it. The
  order is the guarantee: mod builds, then the corrections build, then
  the D4 check, as declared dependencies in the check runner and in the
  same sequence wherever the plugin is built. D4 alone cannot catch a
  stale input: a mod output that still defines a record the fresh mod
  dropped holds back a row, and no overlap is left to fail.
- D6. Building the plugin and listing it in a release are separate.
  The plugin is built whenever core keeps a log. `CORRECTIONS_SHIPPED`
  keeps only the second job: whether `Tree.content` lists the plugin, so
  whether core's release ships it. It stays off until OC1. The `just
  play` profile loads the plugin whatever the switch says: that profile
  is for development, so loading it decides no packaging.
- D7. The existing `corrections` check keeps proving every log row
  against the English masters and core, held rows included: a row a mod
  holds back is selected out, not unused. What ships is chosen after
  that whole-log proof, from its result.
- D4. A check proves, on every `just check`: the plugin's INFO, Npc,
  Creature and Spell records meet each mod plugin's only in the
  duplicates table; each listed duplicate is on a record a mod defines
  and is used; every shared DIAL is equal in both plugins; and what
  OC2 requires of a duplicate holds.
- D5. A new DECISIONS entry amends DEC-0477(2) and DEC-0431(4) in the
  first commit, with its DIGEST line.

## 3. Invariants

- I1. No record the corrections plugin carries is defined by a mod layer,
  unless the duplicates table lists it (D4 checks it).
- I2. The log is the only source of a correction (DEC-0431(3), kept);
  the shipped set is a function of the log and the built mod plugins.
- I3. With disjoint records and equal DIALs, the plugin's place relative
  to a mod layer does not change the game (E4, E5). A duplicate rule
  that breaks this (OC2, second answer) must add a load-order rule and
  its check in the same commit.

## 4. Proof obligations

- PO1. A test: a log row on a record a fixture mod plugin defines is left
  out of the built plugin, and ships once the mod stops defining it. The
  same id under two topics, the mod defining it under one, holds back
  only that topic's row. A mod defining only a split line's twin holds
  back its male line's row.
- PO2. A test: a listed duplicate ships; an unlisted shared record fails
  the check; a listed duplicate no mod defines fails it as stale; a
  listed duplicate that breaks OC2's rule fails it, including a record
  equal in the logged fields but different in another.
- PO3. A test: a shared DIAL that differs fails the check.
- PO4. A test: the build fails when a mod layer's generated plugin is
  missing. A runner test: the mod builds run before the corrections
  build, and the corrections build before the corrections check.
- PO6. A test: a row a mod holds back passes the `corrections` check
  and is not reported unused; a malformed held row still fails it.
- PO5. The counts of E2 are reproduced by the build's report (28 own
  rows shipping at PfP 5.0.7 before any duplicate), or the difference is
  explained.

## 5. Done test

1. `just check` passes and reports the shipped and held rows.
2. In game, with `just play`: one shipped fix plays as corrected with
   core alone, and again with core, pfp-es and Expansion Delay loaded
   (e.g. the High Elf "snowman" Attack line no longer fires for an Orc).
3. A PfP-fixed line plays PfP's way with pfp-es and the corrections
   plugin both loaded, in either order.

## 6. Non-goals, accepted risks, rejected ideas

- OOS1. New corrections. The open leads (STATUS "Base-game corrections")
  feed the log as before; this plan only changes what ships.
- OOS2. Reporting our fixes to the PfP authors. Worth doing; separate.
- AR1. A record a mod adds later, between a PfP release and our rebuild,
  is caught only when the mod's new version is fetched and built.
- RI1. Deleting the log rows PfP covers: a PfP version that drops a fix
  would then lose it silently (D1 keeps them).
- RI2. A stored list of PfP's record ids: a copy of what the built
  plugin already says, which drifts.
- RI3. Putting the fixes in pfp-es: it would change PfP's logic beyond
  PfP, each change a deviation, and players without pfp-es get nothing.

## 7. Implementation discretion

The report format, the duplicates table's column names, and whether the
filtering lives in tools/build/corrections.py or a helper it calls.

## 8. Order

1. The DECISIONS entry, the duplicates table (empty), D6, D7 and the
   filtered build after the mod builds, with PO1, PO4, PO5 and PO6.
2. The check of D4 but OC2's rule, with PO2 but its OC2 case, and PO3.
3. Packaging per OC1, the done test. `just release` runs `check` and
   then `build`, and core's build clears its out folder's plugins, so
   packaging builds the corrections plugin again after that build.
4. OC2's rule in the D4 check, and PO2's OC2 case.

## 9. Owner calls

- OC1. Packaging. Its own zip and version (like pfp-es), or inside the
  tes3-es zip as its last content line. Undecided; step 3 waits on it.
- OC2. What a duplicate may be. Only a record identical to the mod's
  (order stays free, nothing of PfP's is undone; at least 38 of the 106
  shared records may qualify, E3), or a record that differs (needs a
  fixed load order, and whichever loads last wins the whole record).
  Undecided; step 4 waits on it, and until then the duplicates table
  stays empty.

## Commit progress

- [x] C1. feat(corrections): build the plugin from the rows no mod layer defines, after the mod builds
- [ ] C2. feat(checks): prove the corrections plugin shares only listed duplicates with the mod plugins
- [ ] C3. feat(release): package the corrections plugin
  - Blocked on OC1.
- [ ] C4. feat(checks): enforce the owner's rule for a corrections duplicate
  - Blocked on OC2.
