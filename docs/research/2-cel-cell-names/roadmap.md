# Roadmap: cell names in `.cel` files, one slice at a time

Provisional. A rough ordering of the slices that take the tree from
"renamed interiors are Spanish clones" to "every cell keeps its English id
and its Spanish name comes from a `.cel` row", each small enough to plan,
review and land alone. The task ledger in [README.md](README.md) is the
master list for research; nothing here is decided by being listed.

How to use this file:

- Check a slice off when its plan is promoted and its commits have landed.
  Add the plan citation next to it, and the measured result when the slice
  exists to move a number.
- Edit freely. Reorder, split, merge, add or delete slices as evidence
  arrives; note why in one line when the change is not obvious. Strike a
  dropped slice (`- [ ] ~~B3. ...~~ Dropped: reason.`) rather than deleting
  it. Keep numbering stable within a group so conversations can cite
  `roadmap B2`.
- A numbered slice goes through plan, review, revise, then impl. Letters
  group; the ordering principle below sets the order.
- Every slice names what is observable afterwards: a behavior, a test, or a
  measurement. A slice with no observable outcome is not a slice.
- Every slice cites the decision that scopes it and the finding that
  justifies it. A slice whose decision is still open says so
  (`Gated on D4.`) and is not planned until the decision is selected.

Ordering principle: nothing the player sees changes until C1. The table
and the `.cel` files come first, because rows keyed on English names
match nothing while the cells still carry Spanish names. The tools that
read Spanish place names from Cell records move to the table before the
records revert, or they go blind without failing. Core reverts before
the mod layers, which master it. The old checks and tools go last, once
nothing calls them. Gate G1 passed on 2026-11-12; the slices follow F4's
inventory, whose counts no second reader has checked.

## A. The table and the `.cel` files (D1; F4, F7)

- [x] A1. Core's cell-name table is a tracked file: F4's interior and
  named-exterior rows plus its two hand rows, with a check that every
  row's key is a master's cell name and no key repeats. Region rows join
  at C1 (D3 B; F8). Observable: the check passes, and within that scope the
  table equals what `checks/cell_parity.py#pair_cells` derives
  from today's records, spelled as the records spell the names.
  `plan/261112-1733`; the check `cell-names` reports 0 problems over
  1234 rows.
- [x] A2. The build writes each of core's plugins' `.cel` from the table
  by F7's rule, and the release ships it beside the `.top`. The mod
  layers get theirs at C2. Observable: `just build` leaves
  `out/core/Morrowind (es).cel`, the release folder holds it, and every
  screen reached by play reads as before; a console `coc` into an
  emptied English interior shows its row's Spanish name (F9).
  `plan/261112-1826`; three files of 1234 rows each. The owner saw
  the `coc` case in game on 2026-11-12.

## B. Readers and the replacement check (D1; F4)

- [x] B1. The tools that read Spanish place names from Cell records read
  the table. F11 lists six (F4's eight was wrong);
  `tools/tree/reasons.py` is not one (it reads keep files only).
  Observable: commit 1 leaves each tool's output unchanged; commit 2 only
  adds to protect lists. `plan/261112-1915`, TOOL-0632; protect gains 57
  shown names and loses none.
- [x] B2. `esm-reverts` compares every cell value with its master:
  speaker cells, dialogue filters, script cell arguments, door, travel
  and AI targets, copies and twins included; and every cell record and
  name C1 reverts: Cell and path grid names (interior or exterior as
  OpenMW decides), Region names, `sDefaultCellname` and `sStartCell`.
  Observable: on today's tree it counts each rename and reports no drift,
  and a planted wrong value fails it. The values are F12's, by the
  check's own pairing, not F4's counts. `plan/261112-2029`, TOOL-0633;
  core counts `cell-value 4684` and `cell-rename 3606`; with the pairs
  emptied all 8290 are drift.

## C. The revert (D1; F3, F4, F6)

- [x] C1. Core's cells go back to their English names: no clone, no
  DELETED cell, no stub, every cell value restored from its master slot,
  the errata's Cell rows rekeyed. Region names and the default cell name
  go back to English too, and their rows join the table from the Region
  records and the setting (D3 B; F8). When those rows join, every
  consumer of aligned texts stops reading the reverted English values as
  Spanish, and `tools/build/bookart.py` reads region names from the table
  (`plan/261112-1915/D5`). `tools/build/errata.py#find_cells` moves with
  the rows it finds, whose cell name and RefNum change with the records
  (`plan/261112-1915/D7`). C1 restores each value from the slot
  `esm-reverts` pairs it with, by a one-shot script that reads the
  check's own partner choice (`plan/261112-2155/D2`, which replaces
  `plan/261112-2029`'s one-iterator pivot), reverts `sStartCell`, and
  deletes core's rename excuse (its pairs and its `cell-value` and
  `cell-rename` categories, `plan/261112-2029/D8`). Observable:
  `esm-reverts` reports no `cell-value` or `cell-rename`; in game the
  screens of F3 show today's Spanish names; an English plugin's interior
  edit shows as in F6. `plan/261112-2155`, DEC-0634, F13: 4684 cell
  values restored, 2823 files gone (1200 DELETED cells, 1200 clones and
  stubs, 1111 interior grids, and the Cell, PathGrid, Region and setting
  records left equal to their master), `esm-reverts` core 0 drift with no
  cell category, the table 1251 rows. The owner's game look
  (`plan/261112-2155/PO14`) passed on 2026-11-13: by hand, steps 1 to 5,
  a world-map marker, guild-guide travel and the save list; by a scripted
  OpenMW 0.52 run on e1dd6fdc, Desele's house by its door (Spanish name,
  the room once, both mods' edits in it), the cell-filtered "tareas"
  topic, and save and load with no cell errors.
- [x] C2. The mod layers drop their cell mapping, and each `cells.tsv`
  moves into the layer's own `cell-names` table, the source of its
  overlay's `.cel`. A row keys, exactly as the mod spells it, a cell or
  region the layer's mod adds and no master spells; a master's cell is
  core's row, which loads first and wins its key. Observable: every mod
  layer builds and passes `just check`; a Firemoth interior shows its
  Spanish name in game. Done by `plan/261113-0007`, TOOL-0635: firemoth
  11 rows and areaeffectarrows 1; 12 cells and 12 grids back to their
  English keys; `esm-reverts` 0 drift with no cell category in every
  layer; the mapping code gone. The owner's look
  (`plan/261113-0007/PO10`) passed on 2026-11-13: `coc "Firemoth, Keep"`
  showed the Spanish name, `coc "Firemoth, Torreón"` failed, the region
  read "Región de Firemoth", and the arrows shop read "Vivec, Aradraen:
  Flechera" inside and on its door, which worked both ways.

## D. Removal (D1; F4)

- [x] D1. Delete `rename_cell.py`, `cell-stubs`, `cell-refs` and
  `cell-parity` with their keep files and tests, after moving the helpers
  other tools import, and their rows in the shape table of
  `tools/tree/reasons.py`. `esm-reverts` replaces `cell-parity` and
  `cell-refs`: every cell value equals its master's with no excuse, and no
  cell or path grid of ours exists (`plan/261112-2029/I1`, D4). The clone rule and DEC-0351(1)
  went at C1 (DEC-0634 replaced them), so D1 deletes code only, with the lines of DIGEST and
  `docs/checks.md` that name it. C2 already deleted `cell-parity`'s mod
  branch and the clone half of `esm-reverts`. Observable:
  `just check` passes with those checks gone, and `just digest` passes.
  Done by `plan/261113-0252`; `esm-reverts` also fails any landscape in
  core.

## E. Release (D2)

- [ ] ~~E1. The release notes and `LEEME.txt` say what happens to saves
  from a clone build: they are not carried over (D2 A). Observable: the
  release's notes hold that line.~~ Dropped: the owner chose no note on
  2026-11-13 (D2), since nobody uses the mod yet; F15 stays the record.

## Unscoped

- [x] The six non-door references in exterior overrides that F4 flags
  (stronghold activators, an ebony shortsword, a belladonna): they equal
  vanilla, so C1 deleted them with their cells (F13).
