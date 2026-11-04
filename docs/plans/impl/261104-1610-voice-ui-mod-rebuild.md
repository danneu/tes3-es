# The voice tools rebuild stale mod layers on request

Status: draft, 2026-11-04. The owner asked for it after the Orc and
Redguard female sessions, where every review stretch ended with PfP's
lines read-only. A first draft rebuilt automatically in the background;
a Codex review found it could not keep its own invariants without a
cross-process build owner, staged generations and input receipts, so
the owner chose this smaller version (Rejected ideas RI3).

## Problem

A mod layer's built records are stale once any input is newer than them
(`tools/voice/lines.py#fresh`). The inputs include every core plugin file
and every file under core's audio folder, so each clip the owner
publishes in voice-ui, and each female twin it moves to its own `F` path
in a core Hello, Attack, Thief or Flee file, makes PfP and Expansion
Delay stale. voice-ui then lists their lines read-only with "run `just
build pfp`" when its catalog next loads (TOOL-0570,
plan/261103-1304/D10), and `just voice-fill` skips them ("skipped 2
read-only lines of pfp").

Evidence from today's session (commits 51594e66, c0238575, 553ff594,
66c8f816):

- E1. Every fill after a review stretch printed both layers stale; the
  orchestrator ran `just build pfp` and `just build expansion-delay` by
  hand eight times.
- E2. Fills taken while PfP was stale voiced only core's lines; PfP's
  Redguard female lines waited for a second fill after a manual rebuild.
- E3. The owner hit the read-only toast on a PfP line in voice-ui
  (r/f/CrAtk_RF002.mp3) mid-review.

The staleness is right: a core clip or twin path can change which
Spanish a mod line takes (`tools/mods/renames.py#Maps.spanish_clips`,
`Maps.own_clips`). What is wrong is that the owner has to leave the tool
and run two builds by hand.

Two flaws in the build itself, found by the review, also make a hand
rebuild unsafe today:

- E4. `fresh` trusts a build whose output is newer than its inputs, but
  a build reads its inputs before it writes its output: a publish landing
  in between is missed, and the build still counts as current.
- E5. `tools/mods/generate.py#build` writes the new JSON, deletes the old
  ESP, then converts; a failed conversion leaves new JSON, no ESP, and a
  fresh-looking mtime.

## Decisions

- D1. `just voice-fill` rebuilds every stale mod layer whose lines it is
  about to fill, before it reads the catalog or spends a credit, instead
  of skipping their lines. A rebuild that fails stops the fill with the
  build's error and spends nothing. If a layer it fills is still stale
  after the rebuild (a publish landed meanwhile), the fill stops before
  spending, naming the layer. `--layer core` fills only core and
  rebuilds nothing.
- D2. voice-ui offers a "Rebuild mods" action whenever a mod layer is
  read-only for staleness. It rebuilds each stale mod layer, then reloads
  the catalog, so their lines become writable with no restart. While it
  runs, those lines say "rebuilding", and a failure shows the build's
  error and leaves them read-only. Core lines stay usable throughout.
- D3. A rebuild by the voice tools makes what `just build <layer>` makes,
  in the layer's out folder, but never installs to `OPENMW_DATA`. The
  shared parent is built once per request, not once per mod layer.
- D4. A mod layer's build is stamped with the moment its whole chain
  began reading inputs, the parent's alignment and build included, not
  the moment the mod's own generation began: an input changed after
  that moment leaves the layer stale (E4). This holds for every caller
  of the build, hand-run ones included.
- D5. A build step that fails leaves that step's previous output as it
  was (E5): the mod's records and plugin, and the parent's plugins and
  archive the chain rebuilds first. Only a step that finished replaces
  its output.
- D7. Each English dump the alignment writes replaces the old one whole,
  so a catalog load during a rebuild reads a complete dump, old or new.
- D6. Rebuilds started by the voice tools run one at a time across
  processes (voice-ui and voice-fill), so two never write core's or a
  mod's build files at once. A second request waits for the first, then
  rebuilds only what is still stale.

## Invariants

- I1. No layer counts as fresh unless its last completed build began
  after every input's last change (D4).
- I2. A failed or interrupted build never replaces a layer's last
  complete output (D5).
- I3. Two voice-tool rebuilds never run at once (D6).
- I4. `voice-fill` never spends a credit on a run that would skip a mod
  layer's lines for staleness, unless `--layer` excludes that layer.
- I5. A catalog load never reads a partly written English dump (D7).

I1 and I2 hold for builds the voice tools serialize (D6); AR1 says what
a hand-run build racing them may leave.

## Proof obligations

- PO1. (D4, I1) A core input changed after the chain began reading,
  either before the mod's generation started or while it ran, leaves
  the layer stale afterwards, for the hand-run recipe too.
- PO2. (D5, I2) A failure in the parent's conversion or archive step, or
  in the mod's conversion after its records are written, and an
  interruption between writing a step's files, leave the previous
  output readable and the layer still stale.
- PO3. (D1, I4) `voice-fill` on a bank with a stale mod layer rebuilds it
  and takes that layer's lines in the same run; a failing rebuild, or a
  layer still stale after it because a publish landed meanwhile, stops
  the fill before any credit is spent; with `--layer core` it neither
  rebuilds nor takes mod lines.
- PO4. (D2) In one running voice-ui, after a core publish makes a mod
  layer stale and the catalog reloads, its lines are refused; after
  "Rebuild mods" succeeds they are accepted with no restart; after it
  fails they are still refused and the error is shown. A catalog load
  while the alignment rewrites a dump sees a complete dump and core
  lines stay usable (I5).
- PO5. (D6, I3) Two rebuild requests at once, from voice-ui and from
  voice-fill, run one after the other; with inputs unchanged between
  them and the same layers asked for, the second finds nothing left to
  build.
- PO6. (D3) A voice-tool rebuild with `OPENMW_DATA` set writes nothing
  outside the repository.

## Out of scope

- OOS1. Rebuilding automatically after each write (RI3).
- OOS2. Refusing a write to a line that went stale after the catalog
  loaded. TOOL-0570 checks freshness at load only, by choice; this plan
  keeps that.
- OOS3. Freshness from a receipt of the inputs a build read (the set of
  audio paths, not their mtimes), which would spare a rebuild after a
  retake replaces an existing clip. Worth its own plan if rebuilds stay
  frequent.
- OOS4. Speeding up `just build <layer>` itself.
- OOS5. A mod layer whose parent is another mod layer:
  `tools/mods/renames.py#Maps` refuses one, and a rebuild surfaces that
  refusal as its error.

## Accepted risks

- AR1. A `just build` run by hand while a voice-tool rebuild runs is not
  serialized with it (D6 covers the voice tools only). The two may
  interleave their writes and leave records, plugin and stamp that do not
  agree, which can read as fresh; the fix is a clean rebuild with nothing
  else running. The owner rarely builds by hand once this lands.

## Rejected ideas

- RI1. Rebuilding inside each write: a publish would wait for a whole
  build.
- RI2. Leaving a core twin repoint out of the mod's inputs: the mod's
  copy of the twin must follow it.
- RI3. Background rebuilds after a quiet period (the first draft): to be
  safe it needs one build owner across processes, staged build
  generations, a write guard that re-checks freshness, and startup and
  idle-page reconciliation. The owner chose an explicit action.
- RI4. Running the `just build <layer>` recipe as is from voice-ui: it
  rebuilds the shared parent once per mod layer and may install to
  `OPENMW_DATA`.

## Implementation discretion

- Where the "Rebuild mods" action sits in the UI, and how D6's
  one-at-a-time rule is held (a lock file, for instance).

## Commit progress

- [x] C1. fix(build): a failed or interrupted build step keeps its
  previous output, and each English dump is replaced whole (D5, D7).
- [x] C2. fix(build): stamp a mod layer's build with the moment its whole
  chain began reading inputs (D4).
- [ ] C3. feat(voice): voice-fill rebuilds the stale mod layers it fills,
  one rebuild at a time and never installing (D1, D3, D6).
- [ ] C4. feat(voice): a "Rebuild mods" action in voice-ui (D2).
