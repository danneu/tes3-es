# Core's cell-name table, tracked and checked

Status: reviewed twice and revised (2026-11-12); one commit. Slice A1 of
`docs/research/2-cel-cell-names/roadmap.md`.

## Problem, outcome, evidence

The owner chose to show Spanish cell names through OpenMW's `.cel` files
instead of Spanish clones of the cells (`research/2/D1`). A `.cel` row maps
a cell's English name, exactly as the master spells it, to the name the
player sees. Today no such table exists for core: the map lives only in the
records (a clone beside a DELETED English record, an exterior's name per
grid), and three tools derive it (`research/2/F4`).

Outcome: core's English -> Spanish cell-name table is a tracked file, and a
check keeps it honest. Nothing changes in game: no build step reads the
table yet (A2 does), and the records keep their Spanish names until C1.

Evidence, from a read-only run on 2026-11-12 at d42c99ac with the dumps in
`tmp/en/` (a scratch script that loads the masters and core's plugins into
`tools/checks/cell_parity.py#World`, calls `pair_cells`, and spells each
pair as the records spell it):

- `pair_cells` yields 1246 rows whose names differ: 1194 interiors, 38
  named exteriors, 13 region names and "Wilderness". The snapshot
  `experiments/f4-core-cel.tsv` has 1249. Each key gets one Spanish value.
  No Spanish name serves two keys, and no row fails Windows-1252 or holds
  a tab.
- It leaves exactly two English interiors unpaired: "Vor Lair, Interior"
  and "Vor Lair, Chambers of Alta Vor" ("no renamed Spanish cell shares a
  reference with it"). The Spanish load order holds 1196 renamed
  interiors, and the two that no pair claims are "Guarida Vor, Interior"
  and "Guarida Vor, Cámaras de Alta Vor". A one-off `python3 -c` listed
  them from the tree: the live Spanish interiors that no master interior
  names and no pair claims.
- On interiors and named exteriors, the derivation equals the snapshot
  row for row (1232 rows). The snapshot's other 17 rows are 16 region
  names and "Wilderness". `pair_cells` misses "Mournhold Region",
  "Solstheim, Brodir Grove Region" and "Thirsk Region", which no paired
  unnamed grid shows. F4's script read those from the Region records.
- No core plugin empties the name of a named exterior grid (same
  `python3 -c`).
- Every master interior and named-exterior name, each shown through the
  derived rows plus the two hand rows, gives a distinct shown name (case
  folded). The masters hold 1328 interior and 95 named-exterior names, and
  no name is both.
- Loading took 5.2 s and pairing 0.6 s, run alone. Under `just check`,
  the loader shares the parsed plugins and dumps
  (`tools/checks/zygote.py`).

The roadmap's A1 wording needs two corrections, made in the same commit:

- The rows are F4's interior and named-exterior rows plus the two hand
  rows: 1234 today, not F4's 1249.
- "Equals what `pair_cells` derives" holds only within that scope, with
  names spelled as the records spell them. `pair_cells` itself returns
  lower-cased names.

## Decisions

- D1. The table is a new layer part, `cell-names`, at
  `layers/core/tables/cell-names.tsv`, beside `phrase-forms`
  (`tools/layout.py#PARTS`). It is an inherited part from the start, as
  `research/2/F7` needs: a mod layer's `.cel` will hold its ancestors'
  rows too. Format: UTF-8, LF line ends, no BOM, one
  `english<TAB>spanish` row per cell, `#` starts a comment line, no
  header. Rows are sorted by the English name in code point order. A2
  will write `.cel` from this part. At C2 the mod layers' `cells.tsv`
  rows move into their own `cell-names.tsv`, and the `cells` part and
  `tools/mods/cells.py#read_own` go.
- D2. The part has its own reader, which keeps each name exactly as
  written. `read_own` stays as it is until C2: it folds the English
  name, which loses the spelling a `.cel` key needs, and its rows answer
  to the opposite rule (`tools/mods/cells.py#World.own_problems`).
- D3. One table for the whole layer, not one per plugin. The engine merges
  every plugin's `.cel` into one map (`research/2/F7`). A2 will write the
  whole table into each plugin's file, as `tools/links/phrase_forms.py`
  does for `.top`, so each plugin works alone and no two disagree.
- D4. The table holds interiors and named exteriors of all three masters,
  and only the cells whose shown name differs from the English. A cell that
  keeps its English name has no row. Region names and `sDefaultCellname`
  stay out, because they wait on `research/2/D3`. Under D3's option B they
  join at C1, when the Region records and the setting go back to English.
  Their rows come from the masters' Region records and the setting, not
  from `pair_cells`, which misses three regions. The key rule of I1 then
  grows to cover those names. Under option A they never join.
- D5. The two hand rows carry no marker. The check accepts a row that the
  derivation lacks only under two conditions. Its key must be an English
  interior that `pair_cells` leaves unpaired. Its value must be a renamed
  Spanish interior that no other row names. A `#` comment above each hand
  row says why it is there. This tests the hand rows' values against the
  tree, which a marker column would not, and it leaves nothing to remove
  at C1.
- D6. A new check, `cell-names`, owns the table's rules. One module owns
  the table: reading it and checking it now, and building `.cel` from it
  at A2, after the model of `tools/links/phrase_forms.py`. The check is
  registered for the root translation layer in
  `tools/checks/runner.py#layer_commands`. It is a gate: every count must
  be zero, and it prints a summary line that `runner.metrics` parses. It
  waits for `align`, whose dumps it reads, so it is not in `BESIDE_ALIGN`.
  It has no keep file, because a finding is fixed by editing the table.
- D7. The check has two halves (I1 to I5 and I6). The lasting half reads
  only the table and the English dumps. The transitional half, the drift
  test, also reads core's plugins. It is self-contained so that C1
  deletes it whole. After C1 the records carry English names, so
  `pair_cells` derives no row, and the drift test would fail every row.
  C1 deletes that half and its tests. Nothing else in the check changes.
  At D1, `cell_parity.py` and `rename_cell.py` are deleted. The lasting
  half imports neither.

## Invariants

What `cell-names` holds on core's table:

- I0. The file is UTF-8 with LF line ends and no BOM, and every row that
  is not a comment is exactly two non-empty fields split by one tab.
  Each break is a finding, never a crash or a silent skip.
- I1. Every key is exactly, with its capitals, the name the last record
  in the English masters' load order gives an interior or a named
  exterior (dumps under `tmp/en/`). That is the engine's key: a
  re-declared cell takes the later record's spelling
  (`references/openmw/apps/openmw/mwworld/store.cpp#Store<ESM::Cell>::load`),
  and the lookup is exact (`research/2/F1`). The travel window keys an
  interior destination on the NPC record's own spelling
  (`references/openmw/apps/openmw/mwgui/travelwindow.cpp`). So the
  lasting half also reports a cell name, or a named travel destination,
  that the masters spell two ways. None exists today. C1 extends the
  rule to core's own records, which are then the last loaded.
- I2. No key repeats, compared with case folded.
- I3. Every value is non-empty, differs from its key, holds no tab, CR or
  LF, has no space at either end, and encodes in Windows-1252. These are
  the `.cel` rules of `research/2/F1` and `F7`.
- I4. Rows are in the sort order of D1.
- I5. No two cells show the same name: across every master interior and
  named-exterior name, the shown name (the row's value, else the name
  itself) is distinct with case folded. The clones gave this for free, as
  each name was a cell's identity. A row does not.
- I6. Transitional, until C1. The table equals the derivation from today's
  tree, plus the hand rows of D5. The derivation covers every interior
  and named exterior whose English and Spanish names differ, compared
  exactly as spelled, so a change of capitals alone is a row. Names come
  from the records, since `pair_cells` folds them and carries no grid: a
  named exterior pairs by grid, an interior kept under its name pairs by
  that name, and a renamed interior pairs as `pair_cells` pairs it. A
  named exterior's Spanish side is the Spanish record's own name, never
  the region name the engine falls back to. A Spanish override that empties
  that name is a finding. A derived key with two Spanish values is a
  finding, and an unchanged name counts as a value: a named exterior
  renamed on some grids only would get one row that renames them all. Every renamed Spanish interior is the value of exactly one row.
- I7. A drift finding names the key and both values, the table's and the
  derived one. After a cell rename the fix is to copy the derived value.

## Proof obligations

- PO1. The check passes on today's tree inside `just check`, and the table
  holds 1234 rows. The commit body records the check's wall time from the
  run's receipt and its time run alone.
- PO2. Unit tests on small synthetic masters and plugins. A planted break
  of each of I0 to I6 fails the check with its finding; for I0 that is a
  row of one field, a row of three, an empty key, a BOM and a CRLF line
  end. For I1 it is a key in the wrong case. For I6 the cases are: a
  drifted value (asserting I7's message), a missing row, an extra row,
  an emptied exterior name, a key with two values (one of them the
  unchanged name), a renamed Spanish interior no row names, and a rename
  that changes capitals only. The tests call the check as a function of
  the rows, the English records and the Spanish records, with no layout
  fixture and no subprocess. The clean fixture
  passes, with one renamed interior that no reference pairs and its hand
  row.
- PO3. Removing a hand row's justification fails I6. One case: a
  hand-style row whose key `pair_cells` does pair. Another: a hand row
  whose value is a clone another row already names. A third: a hand row
  whose value names no live Spanish interior (a typo).
- PO4. `tests/test_checks.py#ChecksDocTests` passes with the new
  `docs/checks.md` entry.
- PO5. Existing behavior stays as it is: no existing reader names the new
  part, so the mod layers' builds and every other check pass unchanged.
  The new file joins each layer's receipt basis
  (`tools/layout.py#Tree`), so an edit to it reruns their checks; that
  is wanted.
- PO6. `cell-names` is a real gate, tested as
  `tests/test_checks.py#test_phrase_forms_is_a_gate_in_the_check_set`
  tests `phrase-forms`: it is in the root layer's commands and waits for
  `align`, a zero summary passes, each non-zero count fails, and a
  missing summary raises.

## Deliverables beside the code

The commit carries, by AGENTS.md:

- A TOOLING entry for the table and the check. Take the next free number
  in the shared DEC/TOOL sequence at commit time, from both
  `docs/DECISIONS.md` and `docs/TOOLING.md` (0630 today). Add its line to
  `docs/DIGEST.md` under "Cells".
- A `docs/checks.md` entry `### cell-names`, with Guards, Report, Fix,
  Keep: none, and Rule.
- Corrected text that would otherwise go wrong. A line for the new part
  where `docs/DEVELOPMENT.md` lists a layer's tables. The "Not done" line
  of `tools/checks/cell_parity.py` that rejects a committed table because
  "a table would drift": the table now exists, and `cell-names` checks the
  drift.
- In the research doc: roadmap A1 checked off with this plan's cite and
  its wording corrected (see Evidence). The task ledger's ACTIVE A1 line
  closed, and the next step named as A2. The `Next` column of the doc's
  row in `docs/research/README.md`.
- `STATUS.md`: the `.cel` section says the table is tracked and checked.
- No DECISIONS.md entry. The clone rule (since replaced by DEC-0634) and
  DEC-0351 still hold until C1, and
  subagents do not edit that file.

## Out of scope

- OOS1. Writing or shipping `.cel` files (A2).
- OOS2. Tools reading the table instead of Cell records (B1).
- OOS3. Region names and `sDefaultCellname` (D4; gated on `research/2/D3`).
- OOS4. Mod layers. Their `cells.tsv`, their reader and a `cell-names`
  run per mod layer join at C2, when their keys become "a cell name of
  the layer's English sources". Until then their build checks their rows
  (`tools/mods/cells.py#World.own_problems`), and the `cells` part is
  untouched.
- OOS5. Teaching `rename_cell.py` to update the table. The tool is
  deleted at D1, and I7's message makes the hand edit a copy.

## Accepted risks

- AR1. Until C1, a cell rename needs a second edit, in the table. The
  check fails until it is made, and names the row.
- AR2. Until C2, two parts hold cell names: `cell-names` for core and
  `cells` for the mod layers, each with its reader.
- AR3. No check can tell whether the two hand rows pair the right way
  round: D5 accepts either assignment of the two Vor Lair keys to the
  two Guarida Vor values. The `#` comments and review carry it.
- AR4. After C1, an English mod that re-declares a cell with other
  capitals shows that cell's English name, and no core row can fix it;
  a mod layer needs a row of its own for the respelled name. Roadmap C1
  and C2 carry this.

## Rejected ideas

- RI1. Folding the drift test into `cell-parity`, which already computes
  `pair_cells`. The lasting half must outlive `cell-parity`, which D1
  deletes, so the table would be split across two checks.
- RI2. A marker column for the hand rows. It would be a column every row
  carries for two rows' sake. It would check nothing about their values,
  and C1 would have to remove it.
- RI3. Keeping the table untracked until C1 and deriving it in A2's build.
  B1's readers need the names somewhere before C1. Reading the table is
  cheaper than reading a derivation, and B1 can show their output is
  unchanged. The table's names get reviewed once, alone, not inside C1's
  revert.
- RI4. One table per plugin. The engine merges them anyway (F7). A split
  only adds a way for two plugins to disagree.
- RI6. Core's table as a `cells.tsv` at the layer's top, the `cells`
  part the mod layers use. That part's rule is the opposite one (a row may only name
  a cell the mod adds), so one name would mean two things until C2, and
  only each caller passing its own layer id would keep core's rows out
  of the mod check. It is also an own part, and F7 needs an inherited
  one. Cost of the new part: C2 moves two small files.
- RI5. Regions taken from `pair_cells`. It reaches only the regions shown
  on a paired unnamed grid (13 of 16).

## Owner calls, answered 2026-11-12

- No `docs/ROADMAP.md` item for the `.cel` work; the research roadmap
  tracks it.
- I5 stays. It is a new rule: once C1 removes the clones, nothing else
  stops two places showing one name.
- `docs/GUIDELINES.md` and DEC-0014 keep their `rename_cell.py`
  instructions until C1 rewrites them (AR1 covers the gap).
- `research/2/D3` is selected, B: region names and `sDefaultCellname`
  join the table at C1, as D4 describes.

## Implementation discretion

The module's place and name, and whether it has a `just` recipe of its
own. Whether it can rewrite the table from the derivation as a one-off
helper.
