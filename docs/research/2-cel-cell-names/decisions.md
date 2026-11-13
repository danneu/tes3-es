# Decisions

### D1 -- where a Spanish cell name lives

- Status: direction selected and verified in game (F3, F6); implemented
  by roadmap A1 to D1 and verified in game on the migrated tree
  (`plan/261112-2155/PO14`, `plan/261113-0007/PO10`, both 2026-11-13).
- Evidence used: F1, F2, `1/F9`.
- Candidate solutions:
  - A. `.cel` rows. Cells keep their English ids; each plugin ships a
    `<plugin>.cel` that maps the English name to the Spanish one.
  - B. Spanish clones, as then (the clone rule DEC-0634 replaced).
- Tradeoffs and correctness risks:
  - A makes a wrong cell reference impossible to write: no cell argument,
    filter or door target differs from its master. An untranslated mod's
    interior edits land in the right cell. A player without the `.cel`
    file sees English names in a working game. Its worst case is a
    surface that skips the map and shows English (`%cell`, a console
    message, a Lua mod reading `cell.name`). It breaks saves made on the
    clone builds (H3, D2).
  - B keeps old saves. Its worst case is the one that opened this doc:
    any mod that edits a renamed interior gets doubled or half-empty
    rooms, in either load order. It also needs the stubs and checks F2
    lists.
- Recommendation: A.
- Direction review: pitched to the owner on 2026-11-12 with the save cost
  and the surfaces that skip the map.
- Selected direction: A, by the owner on 2026-11-12: the project is
  OpenMW-only already, so it should use OpenMW's own mechanism.
- Behavioral verification: the mechanism, on 2026-11-12. T1 showed a
  row's name on every screen of H1 (F3); T4 showed an English plugin's
  cells merging under their Spanish names (F6); gate G1 passed. The
  migrated tree itself is verified slice by slice (`roadmap.md`).
- Decision and rationale: A is selected as the direction. G1 passed, so
  the roadmap's slices may be planned.

### D2 -- what happens to saves made on a clone build

- Status: selected, A; re-selected on 2026-11-13 on measured evidence
  (F15), with no player note (roadmap E1 struck).
- Evidence used: `1/F9`; STATUS.md (release 0.0.7 public on 2026-11-12);
  F15.
- Candidate solutions:
  - A. Accept the break. Say so in the release notes and `LEEME.txt`, and
    land the change soon, while few players hold saves.
  - B. A converter that rewrites a save's cell names and references.
    Feasibility unknown.
  - C. Ship the English-id cells and keep the clones for one release.
    This keeps the mod conflict, so it defeats D1.
  - D. An in-game Lua repair: a script that, on loading an old save,
    points each saved door at its English cell. Raised after F15.
- Tradeoffs and correctness risks: A in the worst case costs a player the
  state of every renamed interior, or a save that does not load (H3,
  untested). B's cost is unknown until T3 shows what a save holds.
  - F15 measured the worst case. A 0.0.7 save loads with no warning, then
    loses every renamed interior's state, and in any visited exterior its
    doors fail and the HUD freezes, for good. No warning tells the
    player.
  - B and D are feasible now that F15 shows the fault is the saved door
    destinations and the dropped cell states. Each would map those back
    through the cell table. Neither brings back a dropped interior's
    state, and each is new code to keep for a few players' saves.
- Recommendation: A, provisional until T3. After F15: A.
- Direction review: asked on 2026-11-12 with recommendation A. Asked again
  on 2026-11-13 with F15's measurements.
- Selected direction: A, by the owner on 2026-11-12 ("don't worry about
  0.0.7"). No converter and no transition release. The owner ruled
  without T3, so what exactly a 0.0.7 save loses stays unmeasured (H3
  untested).
  - Re-selected by the owner on 2026-11-13, knowing F15: saves from 0.0.7
    or earlier are not supported on the new version and a new game is
    required. Rejected: B, a save converter, and D, an in-game Lua
    repair.
  - The same day the owner chose to write no note: rejected, a note in
    `LEEME.txt` and the release notes saying old saves break, because
    nobody uses the mod yet. This drops the "say so" half of A.
- Behavioral verification: none planned. F15 is the measurement.
- Decision and rationale: A, without a note. The break is real and
  permanent for an old save, but nobody uses the mod yet (0.0.7 is the
  first public release), a repair would not bring back the dropped
  interiors, and D1 needs the English cells.

### D3 -- region names and the default cell name

- Status: selected, B; implemented at roadmap C1 (DEC-0634, F13) and for
  firemoth's region at C2 (TOOL-0635). T1 showed the `[cel 5]` row
  (F3), so the condition on B was met.
- Evidence used: F1, F4.
- Candidate solutions:
  - A. Keep them translated in the Region records and the
    `sDefaultCellname` setting, as today. No `.cel` rows for them.
  - B. Put them back to English in the records and add a `.cel` row for
    each.
- Tradeoffs and correctness risks: the engine shows these for an unnamed
  exterior, and `GetPCCell` and the Cell filter match against them (F4),
  so they act as cell names. Under A the vanilla values that name them
  stay Spanish, the plugins keep values that differ from their masters,
  and a mod's script or filter that tests an English region name fails:
  the fault D1 removes for cells. Under B every cell value equals its
  master (H4). B's worst case is a screen that shows a region name without
  the cell tag, which would then read English; none is known, and T1
  checks the HUD path.
- Recommendation: B, if T1 shows `[cel 5]`.
- Direction review: asked on 2026-11-12 with recommendation B.
- Selected direction: B, by the owner on 2026-11-12: region names and the
  default cell name go back to English in the records and get `.cel`
  rows. Their rows come from the Region records and the setting, since
  `pair_cells` misses three regions (F8).
- Behavioral verification: pending, in roadmap C1.
  - Done on 2026-11-13: the owner saw "Región de la Costa Amarga" west of
    Seyda Neen (`plan/261112-2155/PO14` step 5) and "Región de Firemoth"
    on the island (`plan/261113-0007/PO10`).
