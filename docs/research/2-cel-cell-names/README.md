# Cell names through `.cel` files

Research started: 2026-11-12.

- [findings.md](findings.md) -- the append-only evidence chain.
- [decisions.md](decisions.md) -- the auditable decision log.
- [roadmap.md](roadmap.md) -- the provisional order of implementation slices.

## Purpose

This doc owns one question: how to move every Spanish cell name out of the
plugins' cell records and into OpenMW's `<plugin>.cel` files, so that each
cell keeps its English id and only the shown name is Spanish.

Until roadmap C1 a renamed interior was a Spanish clone beside DELETED
records for every vanilla reference of the English cell. The owner chose
to replace that with `.cel` (D1); since C1 core's cells keep their
English names (DEC-0634), and since C2 the mod layers' cells keep their
mods' names (TOOL-0635). This doc finds what must be
true in game before the change, what the change deletes, and in what
order it lands.

The boundary:

- The player reads the same Spanish place names as today, wherever a place
  name shows.
- OpenMW is the only engine in scope. Vanilla support is parked
  (`1/README.md`); what `.cel` means for it is an open question here, not a
  constraint.
- Topic ids are out of scope. They are renamed by another mechanism and
  need their own research if they are to change.

## Investigation rules

- A claim about what OpenMW does names the file and symbol in
  `references/openmw` at its pinned commit. A claim about what the player
  sees names a game run: the build, the steps and what showed.
- A smoke build lives under `experiments/` in this folder and never writes
  `layers/core/plugins/`.
- A slice that retires a cell rule (C1 retired the clone rule for
  DEC-0634; DEC-0351 is left) adds the DECISIONS entry that
  replaces it and fixes the DIGEST lines in the same commit (AGENTS.md).
- Each check a slice deletes names what now makes its error impossible, or
  the check that replaces it.

## Trigger and current evidence

On 2026-11-12 a Nexus Mods user asked whether the translation works with
Morrowind Rebirth. It does not, and the cause is structural: Rebirth edits
interiors under their English names, while the translation moves each
renamed interior to a Spanish-named clone and empties the English one. The
same holds for any untranslated mod that edits a renamed interior.

OpenMW already has a display-only map for cell names, loaded like the
`.top` files the release ships (F1). The source reading says it covers
every place the interface shows a cell name. Nothing has run in game yet.

Release 0.0.7, the first public release, went out the same day
(STATUS.md), so few players hold saves yet.

## Current hypotheses

### H1 -- a `.cel` row shows the Spanish name everywhere the player reads a cell name

F1 found every interface use behind the `#{sCell=...}` tag. Confirmed if
the smoke build (T1) shows the Spanish name on the door tooltip, the HUD,
the map title, a world-map marker, a local-map door marker, the travel
window and the save dialog, with the cell id still English. Rejected if
any of those shows English and no row can fix it.

Answered by F3, 2026-11-12: confirmed on every screen listed. The
migrated tree showed it again at C1 and C2 (`plan/261112-2155/PO14`,
`plan/261113-0007/PO10`).

### H2 -- an untranslated mod's edit to an interior lands in the cell the player enters

With no clone, the mod's record and ours merge under one English id.
Confirmed if an English plugin that adds an object to an un-renamed
interior shows that object once, in the cell with the Spanish name (T4).
Rejected if the object is missing or doubled.

Answered by F6, 2026-11-12: confirmed. On the C1 tree, Desele's house
showed PfP's and the arrows mod's edits once each
(`plan/261112-2155/PO14`).

### H3 -- saves made on the clone build lose interior state on the `.cel` build

A clone's references are the plugin's own copies (`1/F9`), and a save
names an interior by its name. So a 0.0.7 save should lose what the player
changed inside renamed interiors, and a save made inside one may not load.
Confirmed or rejected by loading such a save on the smoke build (T3).

Answered by F15, 2026-11-13: confirmed, and worse. Every 0.0.7 save loads
with no warning and loses each renamed interior's state; a save made
inside one puts the player in the wilderness; in a visited exterior the
saved doors still lead to the deleted Spanish cells, so they fail and the
HUD freezes, and saving again keeps the fault.

### H4 -- scripts and dialogue filters need no cell rewriting

With English ids, every cell argument and Cell filter equals its master.
Confirmed if, on a tree with the renames reversed, `esm-reverts` passes
with no mapped cell renames and `cell-parity` has nothing to compare (T2
sizes this; the slice proves it).

Answered by F13 and C2, 2026-11-13: confirmed. `esm-reverts` reports 0
drift with no cell category in core and in every mod layer, and
`cell-parity` is deleted (roadmap C1, C2, D1).

### H5 -- exterior names and the fallbacks work through `.cel` too

A named exterior, a region name and `sDefaultCellname` all reach the
interface through the same tag (F1). Confirmed if the smoke build shows a
Spanish name for a named exterior cell whose record keeps its English
name, even with an English plugin loaded after ours that overrides the
cell (T1, T4).

Answered by F3 and F6, 2026-11-12: confirmed for a named exterior and a
region name. Region rows showed on the migrated tree too
(`plan/261112-2155/PO14` step 5, `plan/261113-0007/PO10`).

## Candidate direction, pending evidence

Each layer builds `<plugin>.cel` from one tracked table of
`English name<TAB>Spanish name` rows, as `tools/links/phrase_forms.py`
builds the `.top` files. The plugins stop carrying clones, DELETED cells,
stubs and rewritten cell arguments. A rename becomes a row edit. D1 holds
the selection; the smoke test (T1) and the gate below verify it.
Selected and shipped; see Outcome.

## Task ledger

### Phase 1 -- establish evidence

- DONE: Read the pinned OpenMW source for every use of the cell-name map.
  F1.
- DONE: List what the tree holds today for renamed cells. F2 (first pass;
  T2 completes it).
- DONE: T1. Smoke test under `experiments/f3-smoke/`: one
  `Morrowind (es).cel` whose rows key on cell names as the current build
  holds them, so it needs no plugin. The owner walked `STEPS.md` in game
  on 2026-11-12 and all twelve checks passed, among them `Addamasartus`,
  a cell only `Morrowind.esm` defines, and a region name. H1 confirmed.
  F3.
- DONE: T2. Inventory: 1196 renamed interiors; a collision-free table
  derives mechanically; nothing needs a Spanish id. F4,
  [f4-inventory.md](f4-inventory.md). The derived table, as a snapshot:
  [experiments/f4-core-cel.tsv](experiments/f4-core-cel.tsv). D3 holds
  the region-name choice it raised.
- DONE: T3, late. Rejected at first: the owner selected D2 A on
  2026-11-12 without it. The task was: Save test. Make a save on release
  0.0.7 inside a renamed interior after moving an object there, and one
  outside. Load both on the smoke build. Record what loads and what state
  survives as F5. Feeds D2. It ran on 2026-11-13 as a scripted OpenMW
  0.52 run against the current build, three saves, and is F15 (F5 stays
  unused). H3 confirmed; the owner re-selected D2 A on it.
- DONE: T4. Mod test under `experiments/f6-mod/`: an English test plugin
  that loads last, adds a crate to `Addamasartus` and re-declares the
  exterior `Ahemmusa Camp` under its English name, plus two `.cel` rows.
  The owner ran it on 2026-11-12: the crate shows once in the cave, and
  both cells keep their marked Spanish names. H2 and H5 confirmed. F6.
- DONE: T5. Row rules, from the source: rows from every plugin's file
  combine and the first-loaded plugin wins a shared key; a same-named
  file in a later `data=` folder replaces the earlier one; a missing file
  is silent. The `.top` build rule fits. F7.
- DONE: Gate G1, passed on 2026-11-12. T1 showed the row's name on every
  screen in H1 (F3), T4 confirmed H2 and H5 (F6), and T2 found nothing
  that needs a Spanish cell id (F4). `roadmap.md` now holds the slices.
  Its criteria were: go on to slicing when T1 shows Spanish on every
  screen in H1, T4 confirms H2, and T2 finds no surface that needs the
  cell id itself to be Spanish.

### Phase 2 -- the owner's calls, then plans

- DONE: D3, region names. The owner selected B on 2026-11-12: English in
  the records, `.cel` rows for the names.
- DONE: D2, saves. The owner selected A on 2026-11-12: accept the break.
  Re-selected on 2026-11-13 knowing F15: a new game is required, and a
  save converter and an in-game Lua repair are rejected. The owner also
  chose no player note, since nobody uses the mod yet.
- DONE: Check whether `tools/tree/reasons.py` reads place names from Cell
  records (F4 left it unchecked). It does not: it reads keep files and
  the logs. It names the keep files of `cell-refs` and `cell-parity` in
  its shape table, so roadmap D1 removes those rows; B1 does not touch
  it.
- DONE: Roadmap A1, by `plan/261112-1733`
  (`docs/plans/impl/261112-1733-core-cell-table.md`), written on
  2026-11-12; its grounding run is F8. The owner answered its open calls
  on 2026-11-12 (keep the distinct-name rule; no `docs/ROADMAP.md` item;
  leave the `rename_cell.py` instructions until C1). Two reviews ran and
  the plan was revised (the table is its own inherited part,
  `cell-names`). A subagent implemented it on 2026-11-12:
  `tools/tree/cell_names.py`, `layers/core/tables/cell-names.tsv`,
  `tests/test_cell_names.py`, TOOL-0630. The table was derived again
  after the cell renames of DEC-0631 landed, so
  `experiments/f4-core-cel.tsv` is a snapshot from before them and
  differs in about a hundred Spanish names.
- DONE: Roadmap A2, by `plan/261112-1826`
  (`docs/plans/impl/261112-1826-core-cel-files.md`), drafted, reviewed
  once and revised on 2026-11-12; F9 is its evidence that the files are
  inert today. A subagent implemented it on the owner's go-ahead:
  `tools/tree/cel_files.py` writes the files and
  `tools/build/companions.py` holds the shared format and suffix list.
  `just check` passed from a tree with no `.cel` in `out/core/`.
- DONE: The owner's game look of `plan/261112-1826/PO7`, on 2026-11-12
  on `just play`: `coc "Seyda Neen, Arrille's Tradehouse"` landed in
  the English cell, titled "Seyda Neen, Taberna de Arrille". So the
  built `Morrowind (es).cel` loads. The room was fully furnished: OpenMW
  reads none of a DELETED cell's deletions, so every renamed interior
  exists twice. F10.
- DONE: Roadmap B1, by `plan/261112-1915`
  (`docs/plans/impl/261112-1915-cell-name-readers.md`), drafted, reviewed
  once and revised on 2026-11-12; F11 is its reader inventory. Two
  commits: spell, variety, typography, bookart, glyphs and `just changed`
  read the table's rows with their output unchanged; protect and the sign
  rule of sentence case take every shown name, and protect lists only
  gained (57 names, no removal). TOOL-0632.
- DONE: Roadmap B2, by `plan/261112-2029`
  (`docs/plans/impl/261112-2029-esm-reverts-cell-values.md`), reviewed
  once and revised on 2026-11-12; F12 is its inventory. Two commits:
  `esm-reverts` compares every cell value with its master slot (4684
  renames counted as `cell-value`), then every cell, path grid, Region and
  cell setting name (3606 as `cell-rename`). With the pairs emptied all
  8290 are drift, which is C1's gate. TOOL-0633.
- DONE: Roadmap C1, by `plan/261112-2155`
  (`docs/plans/impl/261112-2155-core-cells-english.md`), drafted,
  reviewed once and revised on 2026-11-12; the owner approved DEC-0634.
  Two commits: the errata finds an interior core does not override, then
  a one-shot script (`experiments/c1-revert/`) reverts every cell value
  of core to its master slot and deletes what is left equal to its
  master. F13 holds the counts and checks; H4 confirmed on core.
- DONE: The owner's game look of `plan/261112-2155/PO14`, on 2026-11-13.
  By hand: steps 1 to 5, the world-map marker label, guild-guide travel
  and the save list. A scripted OpenMW 0.52 run on e1dd6fdc: Desele's
  house by its door showed the Spanish name, the room once, and PfP's and
  the arrows mod's edits; the cell-filtered "tareas" topic answered; a
  save and load logged no cell error.
- DONE: Roadmap C2, by `plan/261113-0007`
  (`docs/plans/impl/261113-0007-mod-cells-english.md`), drafted, reviewed
  and revised on 2026-11-13. Commit 1: Firemoth and
  AreaEffectArrows keep their mods' English cells and ship a `.cel` from
  their own `cell-names` table; `cell-parity` leaves the mod layers
  (TOOL-0635). F14 is the rider evidence. Commit 2 deleted the mapping
  code (the mods cells module, the cell half of the renames, the
  `cell` override and the clone half of `esm-reverts`) with every built
  file byte-identical.
- DONE: The owner's game look of `plan/261113-0007/PO10`, on 2026-11-13
  on OpenMW and the current build, all four steps passed:
  `coc "Firemoth, Keep"` worked and showed the Spanish name;
  `coc "Firemoth, Torreón"` failed; the island's region read "Región de
  Firemoth"; the arrows shop read "Vivec, Aradraen: Flechera" inside and
  on its door in the Foreign Quarter's Lower Waistworks, and the door
  worked both ways.
- REJECTED: Roadmap E1, the save note. The owner chose on 2026-11-13 to
  write no note in `LEEME.txt` or the release notes, since nobody uses
  the mod yet (D2). F15 records what an old save does.
- DONE: Roadmap D1, by `plan/261113-0252`: deleted `rename_cell.py`,
  `cell-stubs`, `cell-refs` and `cell-parity`; `esm-reverts` fails any
  cell, path grid, landscape, region or cell setting in core.
- DONE: Close, 2026-11-13. Every roadmap slice is checked off or struck,
  every hypothesis is answered, and nothing waits on anyone.

## Rejected

### Keep the Spanish clones

The state before this doc. It keeps old saves working. The owner rejected
it on 2026-11-12 (D1): every mod that edits a renamed interior breaks, and
the clones need the stubs and checks F2 lists. Reopen if G1 fails.

### Repair old saves (a converter or an in-game Lua script)

Raised after F15 showed what breaks: the saved door destinations and the
dropped interior states, both mappable through the cell table. The owner
rejected both on 2026-11-13 (D2): neither brings back a dropped
interior's state, each is code to keep for few saves, and a new game is
the plain answer. Reopen if many players report old saves they cannot
give up.

### A player note on old saves

Roadmap E1: a paragraph in `LEEME.txt` and the release notes saying 0.0.7
saves break and naming the symptom. The owner rejected it on 2026-11-13
(D2): nobody uses the mod yet. Reopen if a player reports a broken old
save.

## Open questions and caveats

At closing, each line below is either answered or a standing caveat that
no work of this doc can remove.

- Nothing in F1 has run in game. It is a source reading at one commit.
  Answered: F3, F6 and the owner's looks at C1 and C2 ran it in game.
- `%cell` in text and console output show the cell's own name, not the
  mapped one (F1). No core record uses `%cell` today; a mod's might.
  Standing caveat.
- A Lua mod that prints `cell.name` instead of `cell.displayName` shows
  English. Standing caveat.
- Map keys are case-sensitive and exact (F1). Whether two cells can need
  the same key with different Spanish names is unchecked; T2 looks.
  Answered by F4: no key needs two names and no two keys differ only by
  case. A mod layer's record respelled in another case is not caught by
  `esm-reverts`; STATUS.md holds that gap ("Case-only cell names in mod
  layers").
- The travel window's order and any other list sorted by cell name may
  follow the English name. T1 looks. Answered by F3: the travel list
  follows the record's order, not the shown name.
- Rebirth stays untranslated either way: its topics, item names and NPC
  names are separate from cell names. This doc removes the broken
  interiors, not the mixed language.
- Vanilla reads `.cel` files too, for its localized releases, but what it
  does with one beside an English master is unknown. `1/H4` and the
  "Renamed cells in vanilla" line of `1/roadmap.md` assume the clones;
  they need a second look if research 1 resumes after this lands. Handed
  to research 1: that roadmap line already says to recheck it against
  this outcome on resuming.

## Outcome

Closed on 2026-11-13. Shipped: every cell keeps its English id, and its
Spanish name reaches the player only through a `.cel` row.

What was learned:

- OpenMW shows a `.cel` row wherever the interface shows a cell, region
  or default cell name, and an English plugin's interior edits merge
  into the cell under its Spanish name (F1, F3, F6). The travel list
  keeps the record's order (F3).
- OpenMW reads none of a DELETED cell's reference deletions, so every
  clone-renamed interior existed twice (F10).
- Rows combine across plugins and the first-loaded file wins a key (F7);
  a rider's file is read only while its plugin is on (F14).
- A save from 0.0.7 loads with no warning, then loses every renamed
  interior's state, and its visited exteriors' doors fail for good
  (F15). No change to the plugins can repair it.

What graduated where:

- DEC-0634: a cell, path grid, region, `sDefaultCellname`, `sStartCell`
  and every cell value keep the English plugin's name; the Spanish name
  is a row; no clone, DELETED cell or stub.
- TOOL-0630 and TOOL-0632: core's table, `layers/core/tables/cell-names.tsv`,
  checked by `cell-names`, and the tools that read Spanish place names
  from it.
- The `.cel` build: `tools/tree/cel_files.py` writes each plugin's file
  from its layer's table, and the release ships it.
- TOOL-0633: `esm-reverts` compares every cell value with its master,
  and core holds no cell, path grid, landscape, region or cell setting.
- TOOL-0635: a mod layer's cells keep its mod's names; firemoth's and
  areaeffectarrows' `cell-names.tsv` feed their overlays' `.cel`.
- Deleted (roadmap D1): `rename_cell.py`, `cell-stubs`, `cell-refs` and
  `cell-parity`.

What was rejected (see Rejected and D2, D3):

- Region names kept Spanish in the records (D3 A): a mod's English
  region filter would stop matching.
- A save converter and an in-game Lua repair (D2 B, D): neither brings
  back a dropped interior's state.
- A player note on old saves (roadmap E1): nobody uses the mod yet.
- Keeping the Spanish clones (D1 B).

What would justify follow-up research:

- A player reporting a broken 0.0.7 save (STATUS.md "Saves from
  0.0.7"): reopen the converter or Lua repair under a new doc.
- The case-only cell name gap in mod layers (STATUS.md "Case-only cell
  names in mod layers"): `esm-reverts` folds case, so a mod layer's cell
  respelled in another case would pass and lose its row. The fix is a
  check, tracked there; a mod that ships such a respelling would be the
  evidence to look further.
- The errata's cell values (F13) are checked now: `errata` fails a
  row's cell value that starts no master or chain cell name (TOOL-0633).
