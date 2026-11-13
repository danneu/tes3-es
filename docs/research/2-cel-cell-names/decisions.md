# Decisions

### D1 -- where a Spanish cell name lives

- Status: direction selected and verified in game (F3, F6); not yet
  implemented.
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

- Status: selected, A, without T3.
- Evidence used: `1/F9`; STATUS.md (release 0.0.7 public on 2026-11-12).
- Candidate solutions:
  - A. Accept the break. Say so in the release notes and `LEEME.txt`, and
    land the change soon, while few players hold saves.
  - B. A converter that rewrites a save's cell names and references.
    Feasibility unknown.
  - C. Ship the English-id cells and keep the clones for one release.
    This keeps the mod conflict, so it defeats D1.
- Tradeoffs and correctness risks: A in the worst case costs a player the
  state of every renamed interior, or a save that does not load (H3,
  untested). B's cost is unknown until T3 shows what a save holds.
- Recommendation: A, provisional until T3.
- Direction review: asked on 2026-11-12 with recommendation A.
- Selected direction: A, by the owner on 2026-11-12 ("don't worry about
  0.0.7"). No converter and no transition release. The owner ruled
  without T3, so what exactly a 0.0.7 save loses stays unmeasured (H3
  untested).
- Behavioral verification: none planned.

### D3 -- region names and the default cell name

- Status: selected, B; not yet implemented. T1 showed the `[cel 5]` row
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
