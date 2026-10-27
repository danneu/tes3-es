# Fe de erratas (es): judge each record whole, not each row

Status: draft, 2026-10-27. Follows `docs/plans/20261025-errata-plugin.md`
(C5, C6) after an independent review and a Codex second opinion found the
per-row judgment ships half fixes. Needs the owner's OC1 and OC2 before
the build gate lands.

## 1. Problem, outcome, evidence

Problem. DEC-0534(2) judges each row on its own, on the field its path
names. A fix is often several rows on one record, and a mod can change
one part of it, so the errata ships part of our fix on top of part of
the mod's. The `errata-base` check, which should catch a write beyond
the rows, passes these records.

Outcome. The errata applies a record's fix whole or not at all. Where a
mod changed any part of it its own way, the record (and its sex twin)
keeps the mod's version, listed. The check proves each carried record
started in core's state or the fixed state in every part a row touches,
ended in the fixed state, and changed nothing else.

Evidence (HEAD 3acad683, built `tmp/core/Fe de erratas (es).json`):

- E1. INFO 158212426355315409 (TG_BitterBribe, rows 430-431). Core
  `Journal == 30`; the rows make it `>= 25`. PfP holds `<= 30` and an
  added `>= 25`. The comparison row yields, the value row applies: the
  errata ships `<= 25` and `>= 25`, so the line fires only at 25.
  `errata-base` passes it.
- E2. INFO 589526253142388710 (MT_WritNavil, rows 515-518). PfP added
  row 517's Dead Ranes Ienith filter before `Journal == 90` and kept the
  `== 90`. `judge` reads `filters[0]` by list position, so rows 515-516
  (`>= 85`) yield while row 518 (Dead Navil Ienith) applies: the errata
  ships `== 90` with both Dead filters. Rows 517-518 say the widening
  needs both brothers dead, so the rows are one fix across three
  variables.
- E3. Lines 240, 348, 520, 522: a mod holds every added filter of a
  group; the first is judged against core plus that row only and reports
  yielded, not no-op. Nothing wrong ships; the counts are wrong.
- E4. `apply` writes `row.path`, a list position, so a mod's reordered
  filters would take the fix on the wrong filter even when the judgment
  is right (tools/build/errata.py#apply).
- E5. `errata-base` lets a one-bit row change the whole flags field
  (tools/checks/errata_base.py#allowed): Codex reproduced a cleared
  unlogged bit passing. It reads only the records the plugin holds
  (tools/checks/errata_base.py#check), so a missing record or twin passes.
  An added filter's slot is not range-checked.
- E6. Records 572829185274464241, 322422437341418749 and
  1291253561123713562 get some of their added NotId filters and not
  others when the base's slots run out.
- E7. A line a mod splits by sex can apply on one half and yield on the
  other (`mod_twin`), so the fix reaches one sex.
- E8. The duplicate-row guard keys on the topic column as written, so one
  field logged with a blank topic and with its topic is two rows, the
  second write winning. No live row does this.

## 2. Decision

- D1. Units. A record's rows fall into units, each judged as one:
  - a filter unit: every filter whose tested variable (`filter_key`) a
    filter row on the record names, before or after its rows, joined
    when one row moves a filter between variables. Its state is the
    multiset of those filters' (variable, comparison, value), slot and
    list position ignored, as the engine ignores them;
  - each other field a row names (a leaf, a `KEYS` field, an object
    field or bit, the script).
- D2. Each unit of a base is in core's state (as core's record before
  its rows), the fixed state (core's record with every row), or another
  state. A deleted base is another state. A script unit keeps its
  replay rule (delimiter fix replays: core's state; code already reads
  as the fix: fixed).
- D3. Record verdict, over the record and every twin its rows are judged
  on (a core twin or `mod_twin`'s):
  - any unit in another state: every row yields on every half, listed
    with the unit and what the base holds;
  - else each half takes the fixed state in each unit it holds in core's
    state; a row whose units are all fixed on every half is a no-op;
  - a half with nothing to apply is not carried.
  This amends DEC-0534(2) (OC1).
- D4. Applying a filter unit edits the base's own filters of that unit,
  matched by what they test, keeping their slots, and adds the fixed
  state's extra filters in free slots. No filter is found by list
  position.
- D5. Too few free slots for a unit's added filters fails the build: a
  lack of room is no sign a mod fixed the slip (OC2).
- D6. The duplicate-row guard keys on the resolved record and the
  normalized field, so two spellings of one record are one.
- D7. `errata-base` is rewritten to the I-invariants below, deciding
  from the log, the bases and the plugin, without calling the build's
  judge (TOOL-0535). It replaces the per-row now-or-base test.

## 3. Invariants

- I1. A carried record differs from its base only in units its rows
  touch; a flags field differs only in logged bits.
- I2. Each unit of a carried record is in the fixed state, and each unit
  of its base was in core's state or the fixed state.
- I3. A record (with its twins) whose every base holds each unit in
  core's or the fixed state, and one unit in core's state, is carried;
  no other record is. A carried half's twin is carried or holds every
  unit fixed.
- I4. Every added filter has a slot in `0..SLOTS-1` no other filter of
  the record uses.
- I5. Kept: no row is silently dropped (applied, no-op, or yielded and
  listed); every row stays proved on core (DEC-0534(5)).

## 4. Proof obligations

- PO1. A build test per case, each asserting the built record and the
  row outcomes: E1 and E2 as fixtures; several added filters a mod
  already holds (no-op, E3); a reordered base taking the fix on the
  right filter (E4); a row moving a filter between variables with a mod
  changing the destination (yields); a two-variable fix where a mod
  changed one variable (the record yields); a twin where one half
  conflicts (both yield) and where one half is already fixed (only the
  other is carried); too few slots (the build fails); a script row on a
  mod base whose script replays the fix (applied, the mod's other script
  lines kept), already reads as fixed (no-op), or conflicts (the record
  yields), each beside a filter unit that needs applying.
- PO2. A check test per invariant, each on hand-corrupted output: the
  E1 output; an unlogged bit cleared beside a logged one; an added
  filter in slot 9 and in a used slot; a carried record dropped; one
  twin dropped.
- PO3. A test of D6: a blank-topic row and a topic row on one field
  fail as a duplicate.
- PO4. Before the gate, the build's report at the current pins gives the
  new applied, no-op, yielded and failing counts, and the records whose
  outcome changed reach the owner with the D5 failures (OC2).

## 5. Done test

`just check` passes with 0 failing rows. The errata carries no E1
record (PfP's `<= 30`, `>= 25` stands, listed as yielded), and E2's
record tests `>= 85` with PfP's Dead Ranes Ienith filter and our Dead
Navil Ienith one (row 517 a no-op, the others applied).

## 6. Non-goals, accepted risks, rejected ideas

- OOS1. New errata rows, and changing what DEC-0534 ships or where.
- AR1. Record-whole judgment yields some fixes a per-unit rule would
  apply: two unrelated slips logged on one record go together. Yielding
  keeps a mod's version, which DEC-0534 already accepts.
- AR2. Two filter states that test the same range differently (`> 24`
  and `>= 25`) count as different; no inequality solver.
- RI1. Judging each variable alone: E2's rows span three variables and
  are one fix.
- RI2. Adding only `base == was` to the check: E1's value leaf did hold
  its was, so the check still passes it.
- RI3. Fix dependencies written into the log: a new column for what
  record-whole judgment gives for free.

## 7. Implementation discretion

How units are computed and joined; the report's wording; whether the
check and the build share pure helpers such as `filter_key` (not the
judgment); the order of yield lines.

## 8. Order

1. D1-D6 in the build with PO1, PO3 and PO4; the DEC-0534(2) amendment
   and its DIGEST line once OC1 is ruled.
2. D7, the check, with PO2.

## 9. Owner calls

- OC1. Approve D3: a record's fix applies whole or yields whole, with
  its twins. Recommended; rejected: per-variable judgment (RI1).
- OC2. Approve D5, and rule each record PO4 shows failing for lack of
  slots: drop a row, or accept yielding it. Recommended: fail; rejected:
  yield silently (a capacity limit is no mod fix).

## Commit progress

- [x] C1. fix(errata): judge each record whole and check the errata against its invariants

## Implementation notes

- The owner ruled at PO4 (2026-10-27):
  - A filter unit that a base holds as core's state with some of its rows
    applied is partly fixed, and the build applies the rest. This amends D2
    and I2: such a base is on the way to the fix, not in another state. It
    keeps four records that the old build had brought to the fixed state:
    132083801696631084, 2936023460901127956, 2928220985176186827 and
    1304566282361512892.
  - Ald-ruhn 572829185274464241: the rows for Dandera Selaro and Tuveso
    Beleth were dropped, because PfP's NotClass Smith already keeps both off
    the line. Daynes Redothril's row became `filters[3]` and fits.
  - Tel Mora 1291253561123713562 and Suran 322422437341418749 yield through a
    new keep, `layers/core/keep/errata-keep.tsv`. Both the build and the check
    read it, and a keep row whose record has room fails the build. This
    gives OC2's "accept yielding it" a mechanism.
- Counts at the current pins: 72 applied, 474 no-op, 175 yielded, 0
  failing, 721 rows. Before: 79 applied, 470 no-op, 174 yielded, 723 rows.
- The check shares the build's pure helpers for record identity, scripts and
  the keep (`own_key`, `mod_twin`, `mod_records`, `read_keep`, `filter_key`
  and the script delimiter helpers). It does not share units or judgment. It
  pairs core's split halves by their shared rows.
- The build lists each yielded record once, with every part a base holds
  another way. It no longer lists one line per row.
- `errata-base` took about 1.5s per run, both before and after the change.

## Follow Up

- [ ] FU1. A fix that spans records, such as the reputation-ladder rows,
  can apply on one record while its other half yields on a sibling. The
  build report could list the records that took the rest of a partial fix,
  so they can be reviewed (tools/build/errata.py#report).
