# esm-reverts compares every cell value with its master

Status: reviewed once and revised (2026-11-12); implemented, both
commits (2026-11-12). Slice B2 of
`docs/research/2-cel-cell-names/roadmap.md`.

## Problem, outcome, evidence

At roadmap C1 every Cell record and every cell value goes back to its
English master value. Nothing today can prove that C1 is complete:
`esm-reverts` skips most cell values, and the two checks that judge them,
`cell-parity` and `cell-refs`, judge a Spanish value, not equality with the
master. Roadmap D1 deletes those two and must name what replaces them.

Outcome: `esm-reverts` compares every cell name a plugin record holds with
the master's value in the same place. Until C1, a difference passes only
when it is today's rename of the master's value, and each one is counted.
On today's tree it reports 4684 renamed cell values and 3606 renamed cell
records, and no drift. C1 deletes the excuse for core, so from then on any
difference fails. C2 does the same for the mod layers.

Evidence, from reads and read-only scratch runs on 2026-11-12 at 99a3fc4e,
with the dumps in tmp/en from the last `align`, and a reviewer's
independent scans. Finding F12 records the same, with the scripts' logic
(deliverable 0).

- What `esm-reverts` compares today (`tools/checks/check_esm_reverts.py`):
  - Info `speaker_cell` is not in `INFO_IDS`, and `norm_filters` drops
    Cell and NotCell filters whole, so none of their fields is compared.
  - Script and result-script text: `logic` masks every quoted literal and
    every ShowMap argument. `line_ids` gives each quoted string after a
    cell function the role "cell", except GetPCCell's and ShowMap's, which
    TOOL-0478 leaves to `cell-parity`. A "cell" passes when
    `cell_pairs` holds the pair; a bare argument is compared only as logic.
  - Door destinations: `REF_SKIP` holds `.destination.cell`. Never
    compared.
  - Travel and AI cells: `cell_ok` passes the master's cell or its clone
    (`clone_map`).
  - Cell records: each DELETED Cell counts as `cell-rename`; a clone is
    compared with the English cell's references and path grid; a cell's
    `.name` is in `CELL_DATA_SKIP`. A live interior or path grid that no
    master defines and no clone pairs is not reported, nor is a reference
    the plugin owns in a cell that is not a clone.
  - Path grids: `vanilla_world` and `check_cells` key every grid whose
    `cell` holds text as an interior (`int:<name>`): the masters' 1316
    grid keys are all `int`, none `ext`. So the 28 plugin grids of
    exterior cells, whose `cell` holds a Spanish name, match no key and are
    never compared.
  - Region names, `sDefaultCellname` and `sStartCell` are text
    (`TEXT_FIELDS`, String GameSettings). Never compared.
  - Female copies and player-sex twins are matched to their original
    (`copy_of`) and never compared with a master.
  - `python3 -m tools.checks.check_esm_reverts --layer core` prints
    `excused: cell-rename 1354 (DEV-CORE-4)` and `0 drift`: 1200 DELETED
    cells and 154 values (23 travel and AI cells, 131 exact script
    arguments).
- `cell-refs` (`tools/checks/cell_refs.py`) checks that every cell value
  in a live plugin record, and in each English record the plugins leave
  running, names a live cell. `cell-parity`
  (`tools/checks/cell_parity.py`) checks that each Spanish prefix value
  covers the cells its English covers, by `pair_cells` and `Cover`; it
  ignores exact functions. Mod layers run their own `cell-parity`
  (`mod_check`), not `cell-refs`.
- Every field that holds a cell name as an identity, counted against the
  master slot by scratch scripts that wrap the check's own pairing
  (`info_diff`, `cell_ok`, `ref_diff`), follow each copy to its
  original's partner, and read script arguments with
  `tools/checks/cell_refs.py#script_refs`. The reviewer's scan of every
  string leaf equal to a cell or region name found no other field. In
  brackets, the part on copies and twins (3963 twins, 101 Female copies):

  | Slot | Differs from master |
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

  The 91st script PositionCell is `ColonySeler`'s, whose vanilla line puts
  the cell first (`PositionCell "Raven Rock, Bar" 4480 ...`): `line_ids`
  calls it a cell, `script_refs` reads it as no argument. No compared info
  adds a speaker cell where its master has none. No cell filter differs
  from its master in index, type, function, comparison or value (the
  reviewer's scan: 107 infos, 0). No core plugin record holds a reference
  it owns outside a clone. No master script uses `coc`, which
  `cell_refs.FUNC_RE` lacks; a quoted `coc` argument is an id, compared
  strictly today. The 28 exterior grids differ from their master grid only
  in `cell` ((18,3) "Wolverine Hall" to "Pabellón del Carcayú").
- `sStartCell` is a cell identity by the project's own rule: DEC-0184 and
  its `case-exceptions.tsv` row keep it verbatim because "a cell name is
  an id the engine matches". OpenMW never reads it: the only hit in
  `references/openmw` is the editor's list,
  `references/openmw/apps/opencs/model/world/defaultgmsts.cpp`, as
  `research/2/F4` found. Its value "Caverna del Encarnado" is the table's
  row for "Cavern of the Incarnate", so it counts as a rename and reverts
  at C1. `sStartCellError` is a message that quotes it, so it stays text.
- Every one of the 4684 values and 3606 records is a rename. One predicate
  explains them all: some rename pair (English, Spanish), case folded, has
  the Spanish name equal to our value, and the English name equal to the
  master value (an exact slot) or starting with it (a prefix slot). The
  pairs are the rows of `layers/core/tables/cell-names.tsv`, each Region's
  master and Spanish names, and `sDefaultCellname`'s; they took 26 ms to
  build. They equal `cell_pairs` plus three: the two Vor Lair hand rows,
  which `clone_map` cannot pair, and Wilderness. Only seven values need
  the prefix half: ShowMap "Dren" (the engine's first word of bare
  `ShowMap Dren Plantation`, four infos) and "Solstheim, Gyldenhul"
  (three), each the start of the English name whose rename the Spanish
  value is. The table has no key with two values and no value with two
  keys (reviewer's scan).
- Two artifacts of a naive strict comparison, found by a prototype that
  patched the check: 25 infos whose master writes a bare ShowMap argument
  and ours a quoted one (`ShowMap Ghostgate`, `ShowMap "Puerta
  Espiritual"`) became logic drift; and with cell slots in `info_diff`, the
  partner choice among master infos that share an id flipped for five
  lines (info 100781054114564566), which became logic drift. Both vanish
  when a cell argument is masked out of the logic and compared once as a
  cell value, and when the partner choice ignores cell slots. The reviewer
  found 114 infos whose candidates tie on today's cell-blind count; in
  none do the tied candidates differ in a cell slot.
- F4's slot table paired infos by id only. The check's own pairing, with
  re-created infos, partners across topics and copies, gives 1866 speaker
  cells, 164 NotCell filters, 136 result ShowMaps and 20 result
  PositionCells, where F4 counted 1450, 150, 128 and 18.
- Mod layers (`mod_findings`, the built records from the last
  `just check`): with info cell slots compared, pfp's infos differ in 410
  values (296 speaker cells, 71 NotCell, 36 ShowMap, 6 PositionCell, 1
  AiFollowCell) and masterindex's in 12 (1 speaker cell, 10 PositionCell,
  1 ShowMap); the other eight layers in none. The predicate over
  `tools/mods/renames.py#Maps.cell_pairs` explains all 422. Their Script
  records and copies were not counted. Door destinations and cell names
  are already compared, by `world_diff`.
- Lua: core ships none. The scripts under `layers/core/nexus/lua` take
  screenshots, are not shipped, and reach cells by exterior grid. No mod
  layer has Lua.
- Speed, standalone, run once each: `esm-reverts --layer core` 10.1 s,
  `cell_parity` 5.9 s, `cell_refs` 2.7 s (`/usr/bin/time -p`). In the
  last full `just check` (receipt 20261113T020629): 25.4 s, 20.0 s and
  1.1 s; each mod layer's `esm-reverts` 1.5 to 5.9 s. Inside one process
  the check's comparison took 2.6 s after a 6 to 8 s load; the patched
  strict run took 3.6 to 6.2 s over two runs, while it built 4319
  findings. Estimate after: under +0.5 s standalone, since an excused
  value builds no finding.
- `docs/DIGEST.md` is 51197 bytes against a cap of 51200; the TOOLING
  entries cap at 150 words, and TOOL-0478 holds 125
  (`python3 -m tools.checks.sizes`). The next free number in the shared
  sequence is 0633.

The roadmap's B2 line needs a correction, made in the same commit: the
values are 4684 by the check's pairing, not F4's counts, and the check
also covers the cell records C1 reverts.

## Decisions

- D1. One comparison of cell slots, owned by `esm-reverts`. A plugin
  record's cell slots are compared with its master's, in order, by kind:
  - an info's `speaker_cell`, and each Cell or NotCell filter whole: its
    index, type, function, comparison and value strictly, its id as a
    cell value (a NotCell turned Cell is drift);
  - each cell argument of a script or result script: the argument in the
    engine's cell position, quoted or bare (read as the engine reads a
    bare one), and any other quoted string after a cell function on its
    line, as `line_ids` reads it today (ColonySeler);
  - each door's destination cell, travel destination cell and AI package
    cell;
  - a Cell's name (an exterior against the grid's last master name); a
    path grid's `cell` (D4 says whose); a Region's name; the values of
    `sDefaultCellname` and `sStartCell`.
  A different number of filters, script cell arguments, travel or AI
  entries is drift. A Female copy or player-sex twin is compared against
  its original's master partner, through the chain `copy_of` follows. It
  is one iterator of (record, slot, master value, our value), so the
  revert at C1 can use the same pairing (see the pivot below).
- D2. A cell argument is compared only as a cell value. The logic
  comparison masks it, quoted or bare, and the ids pass no longer gives a
  "cell" role. A bare value that becomes quoted is then a cell value, not
  logic. `tools/mods/generate.py#hidden_ids` reads only the topic role of
  `line_ids`, so it does not change.
- D3. The choice of an info's master partner ignores cell slots. Until C1
  every renamed cell slot differs from every candidate, and after C1 they
  are equal, so cells must not vote. A Female copy is still matched to its
  original in every field, cells included.
- D4. A path grid is an interior's when its grid is (0,0) and its `cell`
  names an interior Cell of the load order, else the exterior grid's at
  its coordinates: OpenMW's own rule
  (`references/openmw/apps/openmw/mwworld/store.cpp#Store<ESM::Pathgrid>::load`),
  since `cell` text alone cannot tell (an exterior grid holds the cell's
  or region's name). An exterior grid is compared with the master grid
  at the same coordinates, `cell` included. A live interior Cell or an
  interior path grid that no master defines is a finding, and so is a
  DELETED Cell. This closes the gap that lets a leftover clone pass
  silently, and it makes D1 enough at C1: with no cell of our own, an
  equal value names and covers exactly the cells its master does.
- D5. The transitional excuse. A difference in a cell slot passes when
  the master value is not empty and some rename pair (English, Spanish),
  case folded, has the Spanish name equal to our value and the English
  name equal to the master value (an exact slot) or starting with it (a
  prefix slot: speaker cell, filters, GetPCCell, ShowMap). An empty master
  value must stay empty: every key starts with "", so without that rule a
  speaker cell added to an info that has none would pass. A live interior
  or interior path grid passes when its name is the Spanish side of an
  interior's pair; a DELETED Cell when its name is an English interior's
  key. Everything else is drift.
- D6. Core's rename pairs are the `cell-names` table's rows, each Region's
  master and Spanish name, and `sDefaultCellname`'s; `cell_pairs` goes.
  The table is the owner of the renames, `cell-names` gates it against the
  records until C1, and it carries the two Vor Lair rows `clone_map`
  cannot pair. The Region and default pairs come from the plugin's own
  records, so until C1 any value there passes as a rename; no other source
  holds those names before their rows join the table at C1 (AR6).
  `clone_map` stays for the clone comparison, which C1 deletes. A mod
  layer's pairs stay `Maps.cell_pairs`, computed lazily. `LazyPairs`
  answers only membership, which cannot serve the prefix test, so it
  becomes a lazy index of the same pairs (English keys sorted, each with
  its Spanish names), built on the first difference; a layer with no
  differing value never builds it.
- D7. Two categories, both in `DEVS`: `cell-value` for slots that name a
  cell, `cell-rename` for the records of D4 and the names of D1's last
  item. Core's name DEV-CORE-4. A mod layer's fall back to DEV-CORE-19
  through `MOD_DEVS`; PfP's `cell-value` names DEV-PFP-6, as its
  `cell-rename` does. The survey prints each count, which is the
  observable: `cell-value 4684`, `cell-rename 3606` on today's core.
- D8. How C1 flips it: C1 deletes core's excuse (the pairs, the branch
  that applies them for core, and core's two categories in `DEVS`) with
  the clones, and rewords the TOOLING entry's until-clause. Then no code
  passes a differing cell value of core, and `undeclared` fails any
  category that excuses with no live entry. C2 does the same for the mod
  layers. Nothing in D1 to D4 changes at C1.
- D9. No ratchet and no runner change. The predicate already fails a
  planted value that is not a rename, the counts are in the log, and the
  gate stays `drift`, `stale` and `undeclared` at 0.
- D10. Mod layers take the same comparison and excuse now. Their info
  cell slots, copies and script arguments become `cell-value`;
  `world_diff`, which already compares their cell names and doors, is
  unchanged.

## Invariants

- I1. Every cell slot of D1 in every live plugin record, copies and twins
  included, is compared with its master's. A difference is drift unless
  D5 passes it.
- I2. Each passed difference counts once, in `cell-value` or
  `cell-rename`.
- I3. A cell argument counts once, as a cell value; logic never sees it
  (D2).
- I4. The partner of every info is the one it has today (D3).
- I5. On today's tree, core: `0 drift`, `cell-value 4684`,
  `cell-rename 3606`; each mod layer passes.
- I6. With no rename pairs, every difference of I5 is drift: 8290 on
  today's core. This is C1's gate in waiting.
- I7. The excuse is one function of (master value, our value, exact or
  prefix, pairs); nothing else passes a cell difference.

## Proof obligations

- PO1 (commit 1). Unit tests in `tests/test_check_esm_reverts.py`, on synthetic
  records: for each slot kind of D1's first three items, a planted wrong
  value is drift; its rename passes and counts `cell-value`; with no
  pairs it is drift. A prefix value that renames a cell the master value
  starts ("Dren" to "Plantación Dren") passes. A speaker cell added to an
  info whose master has none is drift. A NotCell filter turned Cell, and
  a filter or script argument added or dropped, is drift. A twin and a
  Female copy whose speaker cell is wrong are drift; renamed, they count.
  A bare `ShowMap Ghostgate` against `ShowMap "Puerta Espiritual"` is one
  cell value and no logic finding. Two master infos that share an id and
  differ only in a cell slot leave the partner where the cell-blind choice
  puts it. ColonySeler's misplaced PositionCell argument is a cell value.
  Replaces `DialogueTests.test_info_cell_filter_is_left_to_cell_parity`
  and `ScriptIdTests.test_cell_pairs_reads_clones_exteriors_and_regions`.
- PO2 (commit 1). `python3 -m tools.checks.check_esm_reverts --layer core`
  prints `0 drift` and `excused: cell-value 4684 (DEV-CORE-4)`; the body
  gives the split by slot from a one-off script, and it equals F12's.
- PO3 (commit 2). Unit tests: a live interior, an interior path grid and a
  DELETED Cell with no pair are drift; an exterior grid's `cell` and a
  named exterior's name changed to a non-rename are drift, and an exterior
  grid at (0,0) whose `cell` names no interior is compared as an exterior;
  each renamed one passes and counts `cell-rename`. A Region,
  `sDefaultCellname` or `sStartCell` value that is no rename is drift
  only with pairs the test injects, since D6 takes Region and default
  pairs from the plugin itself.
- PO4 (commit 2). The same command prints `0 drift`, `cell-rename 3606`,
  `cell-value 4684`. A one-off run with the pairs emptied reports each of
  the 8290 differences as drift (I6); the body records it.
- PO5 (each commit). Every mod layer's `esm-reverts` passes in
  `just check`; the body lists each layer's `cell-value` and
  `cell-rename` counts.
- PO6 (each commit). Speed: `/usr/bin/time -p python3 -m
  tools.checks.check_esm_reverts --layer core`, median of three, before
  and after, and the receipt's seconds for `esm-reverts`. At most 1 s more
  standalone; the body gives both.
- PO7 (each commit). `just precommit` passes, with
  `tests/test_checks.py#ChecksDocTests`, `just digest`,
  `python3 -m tools.checks.sizes` and `python3 -m tools.checks.doc_paths`.

## Deliverables beside the code

Each log entry is true at every commit it lands in, so the TOOLING and
DIGEST edits land in commit 1, where the values change, and commit 2
extends the entry. "C1" and "C2" alone in this plan name the research
roadmap's slices.

- 0 (commit 1, written first). Finding F12 in
  `docs/research/2-cel-cell-names/findings.md`: the slot inventory and
  counts above, the predicate result, the prototype's two artifacts, the
  exterior path grids, `sStartCell`, the mod-layer counts, and the
  correction of F4's slot table, with each scratch script's logic.
- TOOLING (commit 1): a new entry, the next free number (0633 today),
  "esm-reverts compares every cell value (amends TOOL-0478)". Draft, 106
  words with its heading:
  - Rule: `esm-reverts` compares every cell value with the master's in the
    same place: speaker cells, Cell and NotCell filters (every field),
    script cell arguments (quoted or bare, as the engine reads them),
    door, travel and AI cells; copies and twins against their original's
    master. Until research/2 roadmap C1 (C2 for a mod layer), a difference
    passes as `cell-value` only when it renames a cell the master value
    names, or starts if a prefix.
  - Why: with English cell ids, equality is the whole rule, and C1 needs
    its proof.
  - Rejected: a ratchet; cell-parity's cover; a new check.
  In the same commit TOOL-0478's Rule drops "exact-cell arguments", the
  "or a mapped cell rename (interior clone, named exterior grid, region
  name)" clause and its GetPCCell and ShowMap sentence, and says cell
  arguments are the new entry's; it gets shorter, and it stays true after
  C1 and C2, since it no longer speaks of cells.
- TOOLING (commit 2): the entry's Rule adds "So do cell, path grid (interior as
  OpenMW decides), Region, `sDefaultCellname` and `sStartCell` names; a
  cell or grid no master defines, or a DELETED cell, fails unless a rename
  (`cell-rename`)." 136 words in all. Roadmap C1 rewords the until-clause
  for core and C2 drops it; their plans carry that.
- DIGEST (commit 1), byte arithmetic from a scratch script over today's file:
  - The `esm-reverts` line under "Build and tooling" becomes
    "- `esm-reverts` checks each non-text value, script ids and cell values
    too, against the masters (renames pass, counted), and that each info
    link names an info; `cell-stubs` needs 0 missing and 0 orphan deleted
    RefNums." with the cites TOOL-0478, TOOL-0562 and the new one: 223 to
    252 bytes (+29, the cite's 11 included). It stays true at commit 2 and,
    with "renames pass, counted" read as topic renames too, after C1.
  - The uncited `cell_refs.py` line drops its middle sentence,
    "`rename_cell.py --repair` fixes dead ones.": 260 to 217 bytes (-43).
    The line stays true, and `docs/checks.md#cell-refs` keeps the fix.
  - Net -14: 51197 to 51183 bytes, 17 free. Both lines stay under the
    400-character line cap. Commit 2 adds no DIGEST byte.
- `docs/checks.md#esm-reverts` (commit 1, then commit 2): Guards add that
  every cell value (commit 1) and cell record (commit 2) equals the master's, save today's
  renames counted until roadmap C1; Fix says a cell finding takes the
  master's value or a `cell-names` row; Rule adds the new entry.
- `layers/core/DEVIATIONS.md` (commits 1 and 2): DEV-CORE-4's Records line names
  the `cell-value` and `cell-rename` counts instead of `cell_pairs`;
  DEV-CORE-19 and DEV-PFP-6 name `cell-value` where they name their other
  counts.
- Research doc (commit 2): roadmap B2 checked off with this plan's cite and its
  counts, and its observable corrected (see Evidence); C1's line says it
  deletes core's excuse (D8), reverts `sStartCell`, and that
  `esm-reverts` then reports no `cell-value` or `cell-rename`; D1's line
  says `cell-parity` and `cell-refs` are replaced by I1 with no excuse
  plus D4. The ledger's B2 line DONE and C1 named; the `Next` column of the
  doc's row in `docs/research/README.md`.
- `STATUS.md` (each commit): the `.cel` section says what the check now
  counts.
- No DECISIONS.md entry: the clone rule (since replaced by DEC-0634) and
  DEC-0236 still hold until C1, and
  DEC-0184 already calls `sStartCell` a cell name.

## Out of scope

- OOS1. The revert itself (C1), the mod layers' mapping (C2), and
  deleting `cell-parity`, `cell-refs` and `cell-stubs` (D1).
- OOS2. Script bytecode. It holds the Spanish names, and DEV-CORE-2
  excuses it whole; OpenMW compiles from the source.
- OOS3. English records the plugins leave running. They name English
  cells, which `cell-refs` checks until D1; after C1 they meet the
  masters' own names.
- OOS4. A reference a plugin owns in a cell that is not a clone, which
  `check_cells` skips: none in core today, and not a cell name. A
  follow-up for the check's record rule.
- OOS5. `sStartCellError`, a message that quotes the start cell (text),
  and the errata's Cell rows, which C1 rekeys.
- OOS6. A `--list` of the passed differences for C1 to restore from; C1's
  plan decides (see the pivot).

## Accepted risks

- AR1. Until C1 a prefix value swapped for another rename the master
  value also starts passes `esm-reverts`. `cell-parity` fails it until D1,
  which comes after C1.
- AR2. A quoted string after a cell function that is no cell
  (PlaceItemCell's item id) is compared as a cell value. Equality is the
  same, and the excuse passes it only if it is a rename pair, which an id
  is not.
- AR3. A mod layer's pairs do not hold its own new interiors
  (`cells.tsv`). No info or script value names one today; one that did
  would fail loudly, and C2 removes the case.
- AR4. The counts are log lines, not receipt metrics. C1 reads them there.
- AR5. Mod layers' Script records and copies were not counted by the
  scratch run; PO5 counts them inside the check.
- AR6. Until C1, a Region name or `sDefaultCellname` changed to any value
  passes as a rename (D6). Their reversal at C1 removes the case.
- AR7. `tools/mods/renames.py#Maps.cell` may write a common Spanish start
  of the covered cells' names, not a full name. The predicate needs our
  value to be a pair's full Spanish name, so such a value would fail
  loudly. None does today (the 422 mod values all pass).

## Rejected ideas

- RI1. A ratchet row on the count. The predicate fails a planted value
  already, every cell rename until C1 would need `just ratchet`, and C1
  deletes the excuse rather than lowering a number.
- RI2. Judging prefix values by `cell_parity.Cover` inside `esm-reverts`:
  it duplicates `cell-parity` for one slice and costs its pairing.
- RI3. Passing every prefix difference unjudged: a planted prefix value
  would pass `esm-reverts`; the predicate costs a bisect.
- RI4. `cell_pairs` (`clone_map`) as the pairs: it misses the Vor Lair
  cells and Wilderness, and derives what the gated table already holds.
- RI5. One category for values and records: the observable needs the
  value count apart.
- RI6. A new check beside `esm-reverts`: it would repeat the pairing of
  re-created infos, TOOL-0478's own reason.
- RI7. Folding B2 into C1, so no excuse is ever written. The prototype's
  two artifacts showed only because today every difference must be
  explained; inside C1's revert of thousands of records a pairing fault
  would hide among intended changes.
- RI8. Leaving copies and twins to `copy_of` and `align._shared_with_twin`.
  They tie a copy to its original but never to the master, so 199 values
  would sit outside I1 and the restore at C1 would need a second path.
  Comparing a copy with its original's partner is sound: a copy shares
  every field that decides when it fires with its original, so its master
  slot is the original's.

## Pivot worth pitching (for C1)

F4's slot table paired infos by id and missed 416 speaker cells the
check's pairing finds (1866 against 1450): re-created infos and copies. If
C1 restores each value with its own script, the restore and the check can
disagree on which master slot a value has. D1 makes the comparison one
iterator of (record, slot, master value, our value), copies included; C1
can restore from that iterator, so the values it writes are the ones the
check compares, by construction. This costs B2 nothing beyond D1's shape.
Recommendation: C1's plan adopts it. Rejected: a separate restore script,
which repeats the pairing.

## Owner calls

None. The evidence settles each question this slice raised: regions and
the default name are cell identities by `research/2/D3`; `sStartCell` is
one by DEC-0184 and is a table row, and OpenMW never reads it, so its
reversal changes nothing a player sees; the predicate explains every
difference on today's tree; the observable's wording is the research
roadmap's, which slices edit.

## Could not establish

- The mod layers' Script-record and copy cell values (AR5).
- Whether OpenMW compiles ColonySeler's misplaced PositionCell; the value
  reverts at C1 either way.

## Commit progress

- [x] Commit 1. feat(esm-reverts): compare every cell value with its master.
  F12; D1's first three items, D2, D3, D5 to D7, D9, D10; PO1, PO2, PO5
  to PO7; the TOOLING entry, TOOL-0478 and DIGEST. Done: core
  `cell-value 4684` (speaker 1866, NotCell 164, result scripts 182,
  Scripts 200, doors 2249, travel and AI 23), `cell-rename 1200`, 0
  drift; with no pairs all 4684 are drift; 309 of 309 partner choices
  equal HEAD's (I4). Deviations: `CellPairs` indexes the pairs by Spanish
  name, not by sorted English keys (one lookup, same predicate);
  `check_records` lost its `clone` argument with `cell_ok`; DEV-PFP-6
  named no counts, so its Records line gained them. pfp counts 474
  (the 410 info values plus 64 in Script records, AR5) and masterindex 32
  (12 plus 20); their `cell-rename` fell by the exact script arguments
  that moved to `cell-value` (pfp 231 to 199, masterindex 32 to 2).
- [x] Commit 2. feat(esm-reverts): compare cell, path grid and region names.
  D1's last item, D4; PO3 to PO7; the entry's added sentence, the
  research doc. Done: core `cell-rename 3606` (DELETED 1200, live
  interiors 1200, interior grids 1111, exterior grids 28, exterior names
  49, Regions and the two settings 18), `cell-value 4684`, 0 drift; with
  the pairs emptied all 8290 differences are drift (8117 findings, one per
  record field). Standalone median 7.69 s before, 7.64 s after.
  Deviation: Firemoth's layer translates its mod's own Region, which no
  parent pair holds, so a mod layer's pairs also take its own Region and
  default-name pairs from its plugin, as core's do (D6, AR6);
  firemoth's `cell-rename` goes from 53 to 54. A plugin's exterior path
  grid at a grid no master has a grid for is a finding too (none today).

## Implementation discretion

The iterator's name and home inside the module; how core's and a mod
layer's pairs reach the excuse; whether `logic` masks cell arguments by
reusing `script_refs` positions.
