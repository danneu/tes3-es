# voice-ui rebuilds the mod layers only when the owner asks

Status: draft, 2026-11-06. Reviewed once, findings folded in. The owner asked for it during
voice review: since the auto rebuild (TOOLING entry 0577, deleted by this plan) a rebuild of the mod layers runs almost
without pause while they promote clips. They want to pay that debt when
they choose, with the debt in view.

## Problem

- E1. Each promote of a new core clip stales PfP. Its record lists every
  folder under core's audio part (`tools/mods/renames.py
  #Maps.spanish_clips`; `tmp/pfp/Patch for Purists.record.json`, part
  `dirs`, holds `layers/core/assets/Sound/Vo/*/*`). A new file changes
  the listing. A retake that replaces an existing clip does not.
- E2. Promoting a female twin's clip moves the twin in core's plugin JSON
  (`tools/voice/clips.py#move_twins`, DEC-0399(3)). Both mods read that
  JSON, so both go stale (plan/261105-0615/E1).
- E3. Every PUT, POST and DELETE runs inside `tools/voice/ui/server.py
  #State.write`, which ends in `State.request_check`. voice-ui's `main`
  sets `State.auto_rebuild` and asks a check at startup, so a layer stale
  at start rebuilds at once, and each write after starts or queues a
  pass of `tools/voice/rebuild.py#rebuild` (the auto rebuild). A pass takes
  about 30 to 70 s (owner's report; plan/261105-0615 gives 30.1 to 51.9 s
  wall for both mods before core's plugin build left the chain). Writes
  during a pass queue another, so in a review stretch the worker never
  rests.
- E4. While a layer is stale, a write to one of its lines waits for a
  pass (`State.writing`, `State.await_fresh`), up to a bound, then fails
  with "keeps going stale". The owner sees a wait bar on the card
  (`web/src/Review.jsx#RebuildWait`), not a choice.
- E5. Checking whether the mods are current is cheap: `rebuild.why_stale`
  over both mods took 0.17 s and 0.18 s on the real tree (scratchpad
  probe, 2026-11-06). Rebuilding is what costs.

Why the old complaint does not return. The auto rebuild was added because a
stale mod's lines refused writes until the owner clicked, and they
learned it from a toast after the click (plan/261104-1610/E3). The
refusal itself was not the problem; finding it out late was. Here the
lines show their state before any click: buttons off, the reason on the
line, and the debt with its button in the sidebar. Core review never
waits.

## Desired behavior

The owner reviews core lines with no rebuild running behind them. Once
a mod layer goes stale, its lines show read-only at once, everywhere
they appear, with why. The sidebar names each stale layer and how much
has piled up since it was last current, beside "Rebuild mods". One click
runs the rebuild; when it ends current, the lines are writable with no
restart.

## Decisions

- D1. No voice-ui write starts or queues a rebuild, and neither does
  startup. "Rebuild mods" is the only start inside voice-ui. The auto rebuild's
  automatic rebuild goes.
- D2. After each write request, voice-ui still checks which mod layers
  are stale (the cheap check, E5), and turns a newly stale layer's lines
  read-only in the catalog and the status the page follows. A layer
  found current again (rebuilt by hand, or by `just check`) turns
  writable by the same check. The page also asks for the check when it
  opens.
- D3. A write to a mod line whose layer is not verified current at that
  moment is refused at once with 409, naming the layer, the reason and
  "Rebuild mods". It never waits for a pass. The write checks the record
  itself, not only the catalog's last mark.
- D4. The page disables every write action of a read-only line: in the
  bank rows, the takes, and the review card. Playing, listening and
  Later stay on. The line shows the reason, and
  "rebuilding" while a rebuild over its layer runs.
- D5. The sidebar's "Rebuild mods" block shows whenever a mod layer is
  stale. It names each stale layer, the record's reason, and the number
  of clips voice-ui published or removed since that layer was last
  verified current: only those change core's clips and twin paths, which
  is what stales a mod. A retake, a direction or a mark does not count
  (the owner chose this, 2026-11-06, after a Retake raised the count). A
  layer already stale when voice-ui started says so instead of a count.
- D6. "Rebuild mods" starts exactly today's job: one pass of the sealed
  `tools/voice/rebuild.py#rebuild` over the stale mod layers, under the
  voice tools' lock, then a reload of what changed. A second click while
  one runs returns the running job.
- D7. A pass that ends with a layer still stale because a write landed
  during it is not a failure. The layer stays read-only and keeps its
  count, adding the writes made during the pass. No second pass
  starts by itself. A real build failure shows the build's error, as
  today.
- D8. A layer already stale at startup is shown stale and left alone
  until the owner clicks (D1). The owner asked to choose when to pay.
- D9. The review queue keeps its order: within a bank, core's lines come
  before a mod's. A bank's mod cards now come at the end of its core
  run, which is a natural point to click.
- D10. A TOOLING entry supersedes the auto rebuild entry: delete it and its cite on
  the voice line of `docs/DIGEST.md`, and reword that line ("rebuild
  stale mods" is now voice-fill's and the button's). It also amends
  TOOL-0570, whose Rejected clause names "checking staleness on every
  write" as the owner's earlier choice; the owner now chooses it.
- D11. A read-only mod line's review card carries its own "Rebuild mods"
  button, the same request as the sidebar's (D6), so paying is one click
  where the owner stands. Opening or acting on the card starts nothing
  (I1). The owner chose this (was Q1, 2026-11-06).

## Invariants

- I1. No write request and no startup ever starts a rebuild in voice-ui.
  Only a "Rebuild mods" request does.
- I2. A write to a mod line succeeds only if its layer's record checks
  current at the write. Otherwise it is refused at once; no write waits
  on a rebuild.
- I3. Core lines' reads and writes never wait on, and are never refused
  for, a mod layer's state, during a rebuild too.
- I4. Once a write request that staled a mod layer has returned, the
  status the page reads lists that layer read-only, with its reason and
  pending count.
- I5. A layer's lines turn writable only after its record is verified
  current (after a rebuild, or a build outside voice-ui), never on a
  pass's end alone.
- I6. A "Rebuild mods" click runs the same sealed rebuild as
  voice-fill's, one at a time across the voice tools, and installs
  nothing.
- I7. A layer's pending count counts the clips published or removed
  since its record was last verified current, and goes back to zero only then; a
  pass that leaves the layer stale, or a failed one, keeps it. The count
  never decides read-only: freshness does, so a layer staled outside
  voice-ui is read-only with a count of zero.

## Proof obligations

Behavioural tests through a running voice-ui on the small fixture layer,
as `tests/test_mod_clips.py#ModVoiceUiTests` does, with the build's
steps played by a stand-in.

- PO1. (I1, D8) A core write that stales the mod layer, a series of such
  writes, and a start with the layer already stale each leave no rebuild
  job and no build step run.
- PO2. (I2, D3) After a core write stales the layer, a write to its line
  is refused at once with the layer and reason, also before any catalog
  reload. After "Rebuild mods" succeeds, the same write is accepted.
- PO3. (I3) Core writes are accepted while the layer is stale and while a
  held rebuild step runs.
- PO4. (I4, I7, D5) After the staling write returns, `GET /api/rebuild`
  and the event stream list the layer read-only with its reason; the
  count rises by one per later write and is zero once a rebuild makes it
  current. A layer stale at start shows the startup mark, not a count. A
  layer staled outside voice-ui shows read-only with a count of zero.
- PO5. (I5, I7, D7) A write that lands during a held rebuild leaves the
  layer read-only, the job not failed, no second pass started, and the
  count the one from before the pass plus that write. A failed rebuild
  keeps the count too. A layer rebuilt outside voice-ui turns writable at
  the next check, its count zero.
- PO6. (I6) The existing tests of the click path hold: Rebuild mods makes
  the lines writable with no restart, a failed rebuild shows its error and
  keeps them read-only, a second click returns the running job.
- PO7. (D4, D11) The page's rule for which actions a line allows, given its
  entry and the rebuild status, is a plain module tested with node, as
  `tests/test_voice_web.py#FinishedJobsTests` tests `finished.js`: a
  read-only line allows play, Later and Rebuild mods only (rebuilding, with no button, while a rebuild over its layer runs); a core line
  allows all but Rebuild mods, a rebuild running or not.
- PO8. (D4, D11) The bank rows, the takes and the review card take every
  write control's enabled state from that one rule, never from a state of
  their own. A manual check in voice-ui shows it: with a mod line on
  screen on each surface, a core promote that stales its layer turns
  those controls off without a reload, and a Rebuild mods click turns
  them back on. The page has no component tests, and building that for
  one rule is not worth it.

The tests that pin the auto rebuild (a publish rebuilds by itself, a mod write
waits for the pass, writes during a pass queue another, a stale pass is
retried once) are replaced by PO1, PO2 and PO5.

## Out of scope

- OOS1. `just voice-fill` (`tools/voice/baseline.py`): it still rebuilds
  the stale mods it fills before it spends, and is unchanged.
- OOS2. `just check` and `just precommit`: they rebuild stale mods
  themselves (TOOL-0582), unchanged.
- OOS3. Making a rebuild faster or rarer: finer records
  (plan/261105-0543) and twin-blind reads (plan/261105-0615/C2) stay
  parked.
- OOS4. A time estimate for the rebuild in the sidebar.

## Accepted risks

- AR1. A long stretch of core review leaves a mod's lines read-only for
  that whole stretch. That is the owner's choice: the debt is shown and
  paid on one click.
- AR2. The pending count lives in voice-ui's memory and starts over at a
  restart; a layer stale at start shows only that it is stale (D5).
- AR3. A promote on a mod's own line may stale that mod: the generator
  can read the mod's own audio folder (`tools/mods/renames.py
  #Maps.own_clips`, read in `tools/mods/generate.py`'s twin split). The
  current PfP record holds no read of `layers/pfp/assets`, so it does not
  today. If it did, one promote would lock the rest of that layer's lines
  until a click. The lock is visible and correct, so it stays.

## Rejected ideas

- RI1. Narrowing the record's clip reads to the clips it looked up
  (plan/261105-0543). Its own study found it does not end the stales the
  owner sees: twin moves stale both mods through core JSON. It also adds
  soundness risk to the record.
- RI2. An automatic rebuild after a quiet period (debounce or idle
  timer). Its timing is invisible, it still churns during short pauses,
  and the owner asked for an explicit debt they pay. plan/261104-1610/RI3
  rejected it too, for its cost in safety machinery.
- RI3. Keeping the auto rebuild and only hiding its progress. The worker would
  still run nearly nonstop and mod writes would still wait.
- RI4. Starting the rebuild when the owner opens or acts on a stale mod
  line's card. It brings back an invisible trigger, and rebuilds while
  the owner only skims past mod cards before more core writes stale it
  again (D11).

## Implementation discretion

- How the post-write check is scheduled (on the request thread or the
  worker), and how a stale layer's catalog entries are marked read-only.
- Where the per-line action rule and the startup mark live in the page.

## Commit progress

- [x] C1. feat(voice-ui): rebuild the mod layers only on Rebuild mods; refuse a stale mod line's write at once
- [x] C2. feat(voice-ui): disable a read-only line's write controls and show the rebuild debt

## Implementation notes

- C1. D7's "a write landed during it" is read as a write request in
  flight when the pass began or begun during it. A pass that ends
  `StillStale` with no such write (an input changed outside voice-ui) is
  reported as the job's error, with no retry.
- C1. The post-write check runs on the request thread and the answer is
  held until it is done (`tools/voice/ui/server.py#Handler.write_request`),
  which makes I4 hold by construction. It adds about 0.17 s to each write
  (E5).
- C1. `superseded` now means "a write staled this pass; nothing follows".
  The page's `web/src/rebuild.js#finish` still skips its toast and reload
  for a superseded job, and `Review.jsx#RebuildWait` still says a write
  rebuilds first; both are C2's. `job.auto` stays in the snapshot as
  `false` until C2.
- C1. `POST /api/rebuild/check` runs the check with no write, for the
  page to ask on open (D2).
- C2. The rule is `tools/voice/ui/web/src/actions.js#lineActions`. It reads
  the line's layer against the status's `read_only`, not the entry's
  mark, so a staling write or a clearing check reaches every line on
  screen with no reload; the entry's mark serves only before the page has
  a status. The page asks `POST /api/rebuild/check` before it loads the
  groups, so no route shows a line before that.
- C2. With the card reading the status, `/api/file`'s `waiting_on`
  (`State.waiting_on`) had no reader left and went, with its asserts.
- C2. Not gated by the rule: the review history's Reopen (its rows carry
  no layer) and the bank's group-wide actions (the server skips read-only
  lines). A layer turned current by a check alone (rebuilt outside
  voice-ui) turns its lines writable at once, but the bank and card show
  its lines as last read until a reload.
