# Core's `.cel` files, built and shipped

Status: implemented (2026-11-12); one commit. PO7 passed: the owner ran
step 2 on `just play` on 2026-11-12 and the map title read "Seyda Neen,
Taberna de Arrille". The room was not empty: it was the English cell
fully furnished, because OpenMW reads none of a DELETED cell's
deletions (`research/2/F10`). So read "emptied" below, in the evidence,
PO7 and AR1, as "unreached by play": I5 and the plan's conclusion stand,
and AR1's room is a furnished duplicate, not a bare one. PO9 ran without `just clean`, which also deletes fetched
mod sources: the three `.cel` files were removed from `out/core/` and
`just check` passed on its first run, every mod chain rebuilt. Slice A2 of
`docs/research/2-cel-cell-names/roadmap.md`.

## Problem, outcome, evidence

Slice A1 made core's cell-name table a tracked, checked part
(`plan/261112-1733`, TOOL-0630): `layers/core/tables/cell-names.tsv`, read
by `tools/tree/cell_names.py#parse`. Nothing turns it into the file OpenMW
reads. The engine loads `<content file stem>.cel` beside each content file,
from any `data=` folder, and shows a row's value wherever the interface
names the cell (`research/2/F1`, `F3`, `F7`).

Outcome: `just build` writes `out/core/Morrowind (es).cel`, `Tribunal
(es).cel` and `Bloodmoon (es).cel` from the table. `just play` loads them
from `out/core/`, and the release folder and the bundle ship them beside
the `.top` files. Nothing the player reaches by playing changes, because
every row keys on an English name that no reachable cell carries until C1.

Evidence, from reads and read-only runs on 2026-11-12 at a9c2e746:

- The engine's loader (`references/openmw` f4bec41,
  `references/openmw/components/translation/translation.cpp#Storage::loadDataFromStream`)
  reads `.cel`, `.top` and `.mrk` the same way: one line per row, a
  trailing CR dropped, the line decoded by the game's encoder, the key up
  to the first tab, the rest the value, the first row for a key kept. So a
  `.cel` takes the byte format `tools/links/phrase_forms.py#top_bytes`
  writes, and T1's file, which the game read, has that format
  (`docs/research/2-cel-cell-names/experiments/f3-smoke/build.py`).
- The `.top` step is one line of `justfile#build`, after the plugins are
  converted, for translation layers only: a mod layer's branch exits
  before it. It writes the whole inherited table to `<plugin>.top` for each
  entry of the layer's `plugins` (`phrase_forms.py#build`), and removes
  them when the table is empty. Core's errata gets no `.top`, and no mod
  layer has one: `python3 -c` over `tools.layout.tree().ordered()` shows
  every mod layer with an empty `plugins` list.
- The `.top` files reach the player three ways: `just play` points a
  `data=` line at `out/core/` (`tools/build/playtest.py#profile`), the
  release copies `<stem>.top` beside each shipped plugin
  (`tools/build/release.py#copy_translation`, which the bundle also uses),
  and with `OPENMW_DATA` set, `justfile#build` copies `*.top` there, which
  `tools/checks/runner.py#declared_outputs` declares. No check reads a
  built `.top`.
- `build` runs beside `align` (`tools/checks/runner.py#BESIDE_ALIGN`), so
  `tests/test_checks.py#test_the_checks_beside_align_read_nothing_it_writes`
  scans the source of each module the build runs for `.english(`,
  `.aligned(` or `tmp/en`. `tools/tree/cell_names.py` contains
  `.english(`: its `check` reads the dumps. So the build command A1 put in
  that module (`plan/261112-1733/D6`) cannot live there.
- Inert today (`research/2/F9`). Two scratch scripts, the drafter's and
  the reviewer's, each replayed the playtest profile's load order: the
  masters, every mod layer's English plugin, core's plugins and errata,
  then every mod layer's shipped plugin and errata. For each Cell record
  and reference they kept the last record's state, as the engine does.
  Both found:
  - no exterior grid whose last name is a key, exactly or with case
    folded;
  - every interior key still exists as a cell, last declared DELETED (by
    core's plugins, or by a mod plugin that re-declares it), and none
    holds a live reference;
  - no live door and no travel destination that names a key.

  The reviewer also replayed the shipped default, where the official
  plugins' Spanish riders are switched off. There an English official
  plugin leaves live references in emptied English interiors, and one
  door between two of them. Each is reachable only from an emptied cell,
  so it is AR1's case and already broken today.

  The cells persist because OpenMW keeps a DELETED cell:
  `references/openmw/apps/openmw/mwworld/esmstore.cpp` calls `eraseStatic`
  for a deleted record, and `Store<ESM::Cell>` does not override the base
  method, which erases nothing
  (`references/openmw/apps/openmw/mwworld/store.hpp`). So the
  only way into a keyed cell is the console, or a door or script of an
  English plugin no layer translates (AR1). This is a 0.51 source reading,
  and the owner plays 0.52.
- `docs/DIGEST.md` is 51186 bytes against a cap of 51200, and TOOL-0630's
  body is 150 words, the cap (`python3 -m tools.checks.sizes`, and a word
  count as `tools/checks/sizes.py#entries` counts).

The roadmap's A2 wording needs two corrections, made in the same commit:

- "each plugin's `.cel`" is each of core's plugins'. The mod layers get
  theirs at C2 (D2).
- "the game reads as before" holds for every screen reached by play. A
  console `coc` into an emptied English interior now shows its row's
  Spanish name (AR1).

## Decisions

- D1. Core's three plugins each get a `.cel` holding the whole table,
  as the same plugins get a `.top`. One rule covers both companion kinds,
  and no two files can disagree. Equal rows in several files are
  harmless: the first file loaded wins a key. "Each plugin works alone"
  is not the reason, since Tribunal (es) and Bloodmoon (es) master
  Morrowind (es). The errata gets no `.cel`. It always loads after core's
  plugins, so its rows would never win.
- D2. No mod layer gets a `.cel` until C2. Its plugin loads after core's,
  so an inherited row could never win a key, and the mod layers have no
  rows of their own yet. At C2 a mod layer's `.cel` takes the stem of the
  plugin it ships (`tools/layout.py#Tree.shipped`), since its `plugins`
  list is empty.
- D3. The bytes are the `.top` format: Windows-1252, one
  `english<TAB>spanish` row per line, every line ending CRLF, in table
  order, comment lines left out, no field changed. One function writes
  both kinds, so the format cannot drift between them. The `cell-names`
  gate already guarantees what the engine needs, and the build does not
  check it again. I1 makes every key a master's own spelling, which
  Windows-1252 encodes. I2 gives one row per key. I3 forbids tabs, CR and
  LF, end spaces and unencodable characters in a value. I4 fixes the
  order.
- D4. The builder refuses a table with any format problem (I0). It writes
  nothing and fails `just build`, naming the line. It shares
  `tools/tree/cell_names.py#parse`, which reports a broken row instead of
  raising, so without the refusal a row could vanish from the game
  silently. It runs no other rule of the gate.
- D5. The builder lives in a module of its own that reads only the table.
  It never reads the English dumps or the aligned table, and it joins the
  BESIDE_ALIGN source sweep. This amends `plan/261112-1733/D6` ("one module
  owns the table"). `cell_names.py` still owns the table's format and
  rules. The writer imports its reader.
- D6. Each build writes every `.cel` from the table afresh, and removes
  them when the table has no rows, as the `.top` step does. Nothing skips
  the step. The check runner traces the table as an input of `build`
  (`tools/checks/trace.py`), so a table edit reruns the build even under
  `just check-quick`. So a stale `.cel` cannot outlive a table edit.
- D7. The step runs inside the mod build chain's trace, exactly as the
  `.top` step does. The chain then knows who wrote the files, so a chain
  that starts with no `.cel` in `out/core/` still seals a record that
  vouches (`tools/build/record.py#Sealer.own_changes`). The cost is a
  repack of each mod plugin on a table edit. Until C1 that costs nothing:
  a cell rename edits core's Cell records, which the chain reads anyway.
- D8. The `.cel` files join `tools/checks/check_esm_reverts.py#NOT_READ`
  now, under DEV-CORE-4, which gains one sentence saying core ships them.
  A release cut between A2 and C1 ships the files, and AR1 admits a
  visible change, so the list of what ships beside the records must name
  them. C1 rewrites the entry.
- D9. The builder refuses a layer that is not the root translation layer,
  as `tools/tree/cell_names.py#main` does. A loop over a mod layer's empty
  `plugins` list would write nothing and say nothing (D2).
- D10. One list of companion suffixes names `.top` and `.cel`. The
  release's copy and the `build` check's declared outputs both read it,
  so a companion cannot be built but not shipped or declared.

## Invariants

- I1. After `just build`, `out/core/` holds one `<plugin>.cel` per entry of
  core's `plugins`, and each holds exactly the table's rows in the bytes of
  D3. With an empty table it holds none.
- I2. A table with a format problem fails the build and writes no `.cel`
  (D4).
- I3. Every path that copies or declares a plugin's `.top` handles its
  `.cel` the same way. These are the release folder, the bundle, the
  `OPENMW_DATA` install and the declared outputs of the `build` check.
- I4. The build step reads nothing `align` writes (D5).
- I5. Nothing a player reaches by playing the shipped layers shows another
  name than today. Only cells the evidence lists as unreachable carry a
  key. The replay of `research/2/F9` is the proof, in both load orders.
- I6. A mod layer's build chain that starts with no `.cel` in `out/core/`
  seals a record that vouches (D7).

## Proof obligations

- PO1. The bytes. For rows that hold a comma, an accent in the value and
  an apostrophe in the key, the builder writes the bytes of D3. The rows
  of T1's file, the one the game read, give that file back byte for byte:
  `docs/research/2-cel-cell-names/experiments/f3-smoke/data/Morrowind (es).cel`.
  Comment lines are left out.
- PO2. I1 and D6 on a fixture tree with two plugins: a build writes both
  files; after a row edit a second build writes the new rows; after the
  last row goes, a build leaves no `.cel`. Model:
  `tests/test_phrase_forms.py#TopFileTest`.
- PO3. I2: a row of one field fails the build and names the line. No
  `.cel` is written or half-written. A file from an earlier build may stay,
  since a failed build stops `just play` and the release.
- PO4. I3: `tests/test_release.py#test_the_folder_holds_every_zips_content_in_their_blocks_order`
  ships a built `M (es).cel` and a built `M (es).top` beside
  `M (es).esp`, in the core folder and in the bundle; no test covers the
  `.top` copy today. `tests/test_check_cache.py#test_build_outputs_are_the_out_folder_the_staged_assets_and_the_copies`
  declares the `OPENMW_DATA` copy of a built `.cel`.
- PO5. I4: the sweep test lists the builder's module under `build`, and
  it passes.
- PO6. On today's tree, `just build` leaves the three files in `out/core/`
  with the table's row count each, and `just check` passes. The commit body
  gives the step's wall time.
- PO8. I5: the replay script is kept under
  `docs/research/2-cel-cell-names/experiments/` and run on the commit's
  tree in both load orders; `research/2/F9` records its output.
- PO9. I6 and D9: after `just clean`, `just check` passes on the first
  run, every mod layer's `pack` job included. The builder run on a mod
  layer exits with an error.
- PO7. The file loads and AR1 behaves as described, in game, run once by
  the owner on `just play` (a fresh build in its own profile, starting in
  Seyda Neen). It samples one cell and does not prove I5:
  1. Walk into Arrille's tradehouse. The door tooltip, the HUD and the map
     title read "Seyda Neen, Taberna de Arrille", as today.
  2. Open the console and type `coc "Seyda Neen, Arrille's Tradehouse"`.
     It lands in an empty room. The map title reads "Seyda Neen, Taberna
     de Arrille"; before this slice it read the English name. This shows
     that `out/core/Morrowind (es).cel` loads under its stem. `coc` does
     not fade in the HUD name (`research/2/F6`).
  If step 2 fails to find the cell, 0.52 drops DELETED cells, so AR1 is
  narrower than stated. The commit records that, and the proof that the
  file loads moves to C1's game test.

## Deliverables beside the code

The commit carries, by AGENTS.md:

- `justfile`, by the orchestrator (subagents do not edit it): the build
  step beside the `.top` step, traced like it (D7), and `.cel` in the
  `OPENMW_DATA` copy beside `.top`.
- TOOL-0630 amended in place, not a new entry. Its Rule already says the
  build will write each plugin's `.cel`. It now says the build writes
  core's plugins' `.cel` from the table and the release ships them. Its
  heading adds this plan. The entry sits at the 150-word cap, so the edit
  must keep its word count, trimming elsewhere in the entry. The existing
  cites need no new DIGEST bytes: DIGEST "Cells" cites TOOL-0630, and the
  "Release" line on companions cites TOOL-0370. A new entry only if the
  amendment cannot fit.
- DEV-CORE-4 gains its sentence and `NOT_READ` its item (D8).
- `docs/checks.md`: the `build` entry guards the `.cel` files beside the
  `.top`, and `cell-names` says the build writes them.
- `docs/DEVELOPMENT.md#the-release-folder`: the folder lists the plugins'
  `.top` and `.cel` files.
- `tools/layout.py#PARTS`: the comment on `cell-names` says the build
  writes the `.cel` files, no longer "will write". So does the docstring
  of `tools/tree/cell_names.py`.
- In the research doc: roadmap A2 checked off with this plan's cite and
  its wording corrected (see Evidence); the task ledger's A2 line DONE;
  the `Next` column of the doc's row in `docs/research/README.md` names
  B1.
- `STATUS.md`: the `.cel` section says the build writes and the release
  ships core's `.cel` files. Drop "nothing reads the table in a build".
- No `LEEME.txt` change: neither notes file names a `.top` or other
  companion. E1 adds the save line.
- No DECISIONS.md entry.

## Out of scope

- OOS1. The mod layers' `.cel` files and how a layer merges its inherited
  rows (C2; D2).
- OOS2. Region names and `sDefaultCellname` (C1; `research/2/D3`).
- OOS3. A check that reads the built `.cel`. None exists for `.top`. The
  writer is one function under PO1 and PO2, and the gate owns the rows.
- OOS4. Folding A2 into C1. Kept apart: A2 lets the owner see the file load
  in game before the revert, and C1 is large enough alone.

## Accepted risks

- AR1. Until C1, a cell reached only by console or by an untranslated
  English plugin shows its row's Spanish name. That is the emptied English
  interior of a renamed cell, or an exterior an English plugin loaded after
  ours re-declares under its English name. Such an interior then shows the
  same name as its clone, so two places show one name, and I5 of
  `plan/261112-1733` does not see the clone. The exterior case is wanted
  and shown in `research/2/F6`. The interior case is already broken
  today: the room is empty either way.
- AR2. The replay covers two load orders: the playtest's with every
  layer, and the shipped default with the official plugins' riders off.
  In the second, AR1's case arises with no plugin of the player's own:
  an English official plugin's objects sit in emptied English interiors.
  A player's own extra plugins are not covered. The replay does not
  follow script `PositionCell` targets, and it models 0.51's source.
- AR3. At C2 a mod layer's `.cel` needs copy paths `.top` never had (the
  riders, the bundle's mod loop, the mod release). D10's list does not
  cover them; C2 plans them.

## Rejected ideas

- RI1. The build command inside `tools/tree/cell_names.py`, as
  `plan/261112-1733/D6` planned. The sweep reads module sources, and the
  module reads the dumps for its check. Splitting the check's dump
  reading out of the module instead would scatter the gate to keep the
  writer beside it.
- RI2. Only `Morrowind (es).cel`. It always loads first, so one file
  would do. But it breaks the one rule shared with `.top` (D1) for two
  small files.
- RI3. A `.cel` for the errata or for each mod plugin now. Neither can
  win a key (D1, D2).
- RI5. Running the step with the build trace off, as the video step runs,
  to spare the mod plugins a repack on a table edit. An untraced write
  into `out/core/` after the chain lists the folder fails the first
  chain on a clean tree, and the saving is nil until C1 (D7).
- RI4. The build checking the rows again. The gate owns them (D3), and
  the build only refuses what its reader cannot read (D4).

## Implementation discretion

- The builder module's name and place, and whether `top_bytes` moves to a
  shared home or the writer imports it from `phrase_forms`.
