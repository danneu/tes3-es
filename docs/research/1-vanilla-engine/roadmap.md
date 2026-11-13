# Roadmap: the core plugins load and play in vanilla, one slice at a time

Provisional. A rough ordering of the slices that take the tree from "today's
state" to "the outcome this doc's decisions select", each small enough to
plan, review and land alone. The task ledger in [README.md](README.md) is the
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

Ordering principle: header fixes first, because they are cheap and T5's
clean load needs them. Then the script fixes, then names, which wait on
the owner. Dialogue links and the vanilla setup wait on their audits.

## A. Headers and script lines (D1, D2; F2, F3)

- [x] A1. `Bloodmoon (es)` lists `Tribunal.esm` second, and its references
  to master 2 move to 3. Observable: a `headers.py` gate that requires
  every English master in load order; the built header lists five masters.
  Commit 68af12cc, TOOL-0559 (F11).
- [x] A2. The core build writes each Spanish master's built size, masters
  first; the mod and errata builds already do (F8). Observable: no master
  in a built header has size 0, read back from the `.esp` with tes3conv.
  Commit 68af12cc, TOOL-0559 (F11).
- [x] A3. The two long script lines fit in 512 bytes, and a check stops
  new ones. Observable: the check passes on the tree and fails on a
  523-byte line. Commit 4790a0b8, TOOL-0560 (F11).

## B. Compiled scripts (D3; F1, F7)

- [x] B1. In `danmw`, a command-line tool around `vanilla_bytecode`:
  given a load order and a plugin, it rewrites the plugin's compiled
  script data, or with a check flag reports the scripts whose bytes
  differ. It fails on a compile error and prints the compiler's warnings.
  Observable: on the GOTY masters it reports no difference; on release
  0.0.6's `Morrowind (es).esp` it reports the 187 scripts of F1 item 1.
  Built as `danmw-vanilla` (F13); B2 waits on `danmw` being pushed.
- [ ] B2. This repo's flake builds the tool at a pinned `danmw` revision,
  and `just build` runs it on each core, mod and errata plugin after
  tes3conv writes it (F6). Observable: the tool's check flag reports no
  difference on every built plugin, for all 326 core scripts and the mod
  scripts; README's "OpenMW is required" note and the
  `--no-scripts` notice in `tools/edit/rename_cell.py` are gone.
  The recompile changes a file's size, so each plugin is recompiled
  before the next one records its masters' sizes (A2): in the build
  loop, right after its own tes3conv, with the plugins built before it
  as `--load` files. Observable as well: every built header's master
  sizes still match the files, read back with tes3conv.

## C. Names (D4; F4)

- [ ] C1. No name over 31 cp1252 bytes, and a check holds the limit.
  Gated on D4, deferred.

## Unscoped

- [ ] Renamed cells in vanilla. T5 found the risk real but untested in
  play (H4, F9, F14). `2/D1` selects removing the clones; recheck this
  line against research 2's outcome on resuming.
- [x] PfP's references into the Spanish plugins resolve: the three
  Spanish plugins carry the master flag (D6, F18). TOOL-0561.
- [ ] No info text over 512 bytes, and a check holds the limit. Gated
  on D5, deferred; a known vanilla limit until then.
- [ ] ~~The two Voice infos' cells.~~ Dropped: the load order causes
  them, which T9 covers (F15).
- [x] The 558 links that name no info point where the English links,
  and a check fails any new one; `esm-reverts` unchanged (D7, F19).
  TOOL-0562.
- [ ] Count the CS's remaining Previous/Following boxes on the fixed
  build; derive `next_id` at build only if they come from it (D7 B).
- [x] A vanilla bitmap font drawn from TES3ES Cards, so vanilla shows
  ¿ ¡ Ñ ª º. Á Í Ó Ú stay plain: Morrowind.exe sends them to the plain
  capitals' slots (D8, F21). TOOL-0563.
- [ ] Á Í Ó Ú in vanilla, by D8's follow-up: a vanilla-only build or an
  exe patch. Not decided.
- [ ] Vanilla install: the ini text and a `[Fonts]` line for the
  player's own `Morrowind.ini`, without overwriting it, and LEEME steps.
  No `l10n` step (F20). Waits on the font slice.
