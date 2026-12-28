# Roadmap: Spanish for the top N mods, one slice at a time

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

Ordering principle: D1's order. Tamriel Rebuilt and Tamriel_Data go
first (owner, 2026-11-26), then Morrowind Rebirth; the rest wait for D1.

## B. Tamriel_Data and Tamriel Rebuilt (D1)

- [x] B1. Size both from their files, as F9 does for Rebirth (T10)
  (F16).
  Observable: a finding with the counts.
- [x] B2. A plan for the Tamriel_Data and Tamriel Rebuilt layers: which
  layers, their masters, the add-ons, the tools TODO.md names as needed
  first, and the done test. Observable: a plan under `docs/plans/`.
  Waits on B1. Done: `docs/plans/impl/261126-1044-tamriel-rebuilt-layers.md`.

## A. Morrowind Rebirth (D1, D5, F7, F9)

- [x] A1. A plan for the Rebirth layer or layers, covering the main
  plugin, the add-ons and the bundled patch plugin (D5). Observable: a
  plan under `docs/plans/` that says what each Rebirth file is for, which
  of our layers a Rebirth player loads and which not, and the done test.
  Done: `docs/plans/impl/261113-1846-rebirth-layers.md`.
- [ ] A2. The layer the plan describes. Observable: with the English
  Rebirth 7.2 loaded as its readme says and our files on top, a
  Rebirth-only NPC, book, cell and dialogue line show Spanish in game.

## Unscoped

- [ ] Places 4 to 12 of D1, until the Reddit pass (T6) and the owner's
  review.
