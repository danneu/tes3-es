# A mod's records stop waiting on core's plugin build, and a twin move need not stale them

Status: C1 implemented 2026-11-05; C2 parked (owner, Q2). The owner asked
for it after voice review sessions kept making both mods stale: promoting
a female twin clip moves the twin in core's plugin JSON, and both mods
rebuild (plan/261105-0543/E2, OOS1).

## STOP: is this net positive?

Resolved for C1 (owner, 2026-11-05): Q1 implement C1; Q2 keep C2 parked;
Q3 keep the per-clip probes (plan/261105-0543) parked; Q4 the records'
header carries no parent sizes. C2 stays behind this block.

- Do not implement either part until the owner decides it is net
  positive (Q1, Q2).
- Evidence, read from what already exists. Nothing new was timed.
  - Rebuild cost. The check receipts of 2026-11-05 that rebuilt both mods
    (`tmp/core/checks/20261105T*/receipt.json`, fields `rebuild` and
    `checks`) give per job: `align` 15.8 to 23.0 s, core's `build` 18.3 to
    28.3 s, `pfp:build` 7.5 to 18.2 s, `expansion-delay:build` 3.8 to
    10.2 s, each `mod-source` under 1 s; the rebuild's wall time was 30.1
    to 51.9 s. The runner runs some of these jobs side by side. The voice
    tools run the same steps one after another
    (`tools/voice/rebuild.py#rebuild`, `#steps`), core's build included.
  - How often core JSON changes in a voice session. 59 of the 64 voice
    commits since 2026-10-27 edit core plugin JSON. In 47 of those 59 the
    only changed field is `sound_path`; they hold 1,136 twin moves. Over
    all 64 commits, 1,327 DialogueInfo records changed in `sound_path`
    alone: 1,069 in Morrowind (es), 234 in Tribunal (es), 24 in
    Bloodmoon (es). (Scratchpad probe over `git show` of each commit.)
  - What a twin move changes in each mod (E2, E3). Expansion Delay: its
    records hold 7 INFOs, none a twin and none on a clip, so none of the
    1,327 moves reached them; its header lists Tribunal's and Bloodmoon's
    sizes, so 258 of the moves changed its plugin file and 1,069 changed
    nothing it ships. PfP: its header lists all three sizes, so every move
    changed its plugin file. Its records hold 7,472 INFOs, 877 of them
    twins. 286 of the 1,327 moves reach them by a cheap test: PfP writes
    the twin (269), writes its male line (1), or plays the male's clip
    (16). The other 1,041 change only its header. But 48 of the 55
    commits that move a twin move at least one PfP reaches.
- Gain of part 1 (C1, the split). Every voice-tool rebuild skips core's
  plugin build, 18 to 28 s by the receipts, whatever made the mod stale:
  a twin move, a text edit or a code edit. `just check` gains little:
  core's build runs there anyway, and the mods' generation may start
  before it ends.
- Gain of part 2 (C2, twin-blind reads). Expansion Delay's records never
  go stale on a twin move, which saves its 3.8 to 10.2 s generation per
  rebuild. PfP gains nothing from C2 alone: each female twin publish adds
  an F clip to an audio folder PfP's record lists, which stales it anyway
  (plan/261105-0543/E1). With that plan done too, PfP stays current only
  in sessions that move no twin it reaches: 7 of 55 commits.
- Risk. C1 adds a second verdict to the build record and moves the
  header's sizes out of the generator: moderate. C2 hides a field of core
  records from the chain and adds an answer log to the record, the
  component that must never be wrong: high.
- Recommendation: C1 is net positive; implement it. C2 is not, now: it
  buys seconds per rebuild at a real soundness cost. Revisit C2 only with
  plan/261105-0543, and only if a count of voice-ui rebuilds shows that
  sessions which move no twin PfP reaches are common.

## Problem

- E1. Each mod's record holds core's plugin JSON at file grain. The
  generator reads all 8,626 core plugin files (`tools/mods/renames.py
  #Maps.parent_plugins`), and so do the parent's alignment and the
  parent's plugin build, each a process of the chain (record parts
  `files`, plan/261104-1800/D1). Promoting a female twin clip
  (`tools/voice/ui/server.py#State.promote`, with `twin_of` set) calls
  `tools/voice/clips.py#move_twins`, which rewrites that twin's
  `sound_path` to its own path (DEC-0399(3)). The file's digest changes,
  so both mods go stale, though the record cannot tell this one field
  from any other edit.
- E2. Part of each mod's output really depends on a twin's sound. The
  generator reads a twin's rule (on the male path, or on its own path:
  `tools/tree/align.py#twin_sound`) in `Generator.split` for each half it
  writes of a parent split, in `split_donors` and `moved_donors` for a
  line that takes its donors' Spanish, and in `Maps.clip_owners`. A move
  of a twin PfP writes changes PfP's records: the half moves to the F
  path. Twin detection itself does not depend on the rule:
  `align.py#player_sex_copy_of` reads an own-path twin as on the male
  path.
- E3. The header of each mod's plugin lists the size of each parent
  plugin it names (`tools/mods/generate.py#Generator.header`, through
  `renames.py#parent_size`; record part `plugins`). A twin move changes
  that plugin's length, so a header that lists it really changes. PfP
  lists `Morrowind (es).esp`, `Tribunal (es).esp` and `Bloodmoon
  (es).esp`; Expansion Delay lists the last two
  (`tmp/*/*.record.json`, part `plugins`).
- E4. The size is the only thing a mod's records take from core's
  plugin build. The PfP generator's trace
  (`tmp/pfp/build-trace/pfp/*.json`) reads core's plugin JSON, topics,
  tables, `tmp/core/aligned.ids.tsv` and the English dumps, and only
  stats `out/core/*.esp`. Yet the voice tools wait for that whole build
  (`rebuild.py#steps` runs `just build <parent>`), and so does the
  record (part `plugins`).

So the rebuild is needed in principle only in part. For a twin move,
neither mod's records need regenerating unless the mod reaches that twin
(PfP, about one move in five; Expansion Delay, never). The plugin file
needs a new header whenever the parent plugin it lists changes size. The
rest comes from the record's file grain (E1) and from tying the records
to the plugin build (E4).

## Decisions

Part 1: the split (C1).

- D1. A mod build makes two products, and each has its own verdict.
  - The records: the built JSON and the files beside it (strings,
    placed, refusals), which the voice tools, the text gates and
    `just ctx` read. The records chain makes them: the parent's
    alignment, the source check and the generation. Their header names
    the masters and holds no parent size, so no reader of the records
    can depend on one.
  - The plugin file: the mod's plugin in its out folder, and its install.
    The plugin chain makes it: the parent's plugin build, then a pack
    step that writes the header's sizes from the parent plugins and
    converts the records. Only the pack reads a parent size
    (`parent_size` moves to it).
- D2. The records' record is today's record of the records chain alone.
  The plugin's record holds what the plugin chain read (the parent's
  build, traced as today), the digest of the records it packed, each
  parent size it wrote (today's `plugins` part), and the programs it ran.
  The plugin is current only while its records are current and its own
  record holds.
- D3. The voice tools need, check and rebuild the records only
  (`tools/voice/lines.py#fresh`, `rebuild.py#rebuild`, voice-fill). The
  hand-run `just build <mod>` and the check runner's build jobs
  (`tools/checks/runner.py#Rebuild`) run both chains. In the runner the
  records chain starts once the parent is aligned, and the pack waits for
  the records and for the parent's build. The errata build and every
  check that reads a mod's plugin file wait for the pack.
- D4. When the records are current and only the plugin is stale, only
  the pack runs: it rewrites the header and converts, with no generation.
- D5. Both records' `VERSION` goes up. A record of the old form loads as
  missing, so each mod rebuilds once.

Part 2: twin-blind reads (C2). Only if the owner says yes to Q2.

- D6. A twin's rule is an answer the chain asks for, not a file read. In
  a traced records-chain process, `tools/tree/shared.py#parsed` hides the
  `sound_path` of each female twin of a parent plugin file whose rule is
  `male` or `own`. A twin is found against the record before it in the
  same file (`player_sex_copy_of`). The hidden value fails any use: as a
  string, a truth value, in a comparison, a hash or a JSON dump. One
  accessor (`align.py#twin_sound`, or its successor) returns the rule and
  records (file, topic, twin id, rule) in the process's trace. Twin
  detection uses the rule-blind form, which records nothing (E2). A
  twin on another path (`other`), or one whose male line sits in another
  file, is not hidden: it is read and compared as today.
- D7. The seal adds, for each core plugin file every process of the chain
  read only through the hiding reader, a twin-blind digest: the parsed
  records with each hidden path replaced by one marker. It adds a part
  `twins`: each rule the chain asked for. A file some process read any
  other way keeps only its byte digest, as today. Two processes that saw
  a different rule for the same twin leave the record unverified.
- D8. `check`: a core plugin file whose bytes differ from the sealed
  digest is still unchanged when it has a twin-blind digest that matches
  the file now, and when each twin rule asked for in it still gives the
  same answer. Otherwise the records are stale, and the reason names the
  twin ("twin <topic>/<id> moved to its own clip" or back). The plugin's
  record keeps byte digests: a twin move always stales the plugin, which
  is right (E3).

## Invariants

- I1. The records verdict says current only when a records rebuild now
  would write the same records.
- I2. The plugin verdict says current only when a full build now would
  write the same plugin file, header sizes included. It implies I1.
- I3. No product of the records chain depends on a parent's built
  plugin: no read, no listing, no probe and no size.
- I4. The voice tools never wait for a parent's plugin build.
- I5. (C2) A process of the records chain learns a hidden twin's rule
  only through the recording accessor; any other use fails the process.
- I6. (C2) A core plugin file whose bytes changed leaves the records
  current only if it differs in hidden twin rules alone, and the chain
  asked for none of the rules that changed.

## Proof obligations

Behavioural tests on small fixture layers, through `seal` and `check`, in
`tests/test_build_record.py` and the rebuild and runner tests, unless
noted.

- PO1. (I3) On the real tree, after a records rebuild, the records'
  record holds no read, listing or probe under any parent's out folder,
  and its built header holds no size. No module of the records chain
  can reach `parent_size`.
- PO2. (I1, I2) After a full build, a `sound_path` edit to a core
  dialogue file stales both verdicts (C1 alone). The voice tools' rebuild
  makes the records current and leaves the plugin stale. A following
  `just build <mod>` runs no generation, only the pack, and both are
  current. A core text edit stales both.
- PO3. (I2) A parent plugin replaced by anything but the chain stales
  the plugin and not the records. Records rebuilt after a pack stale the
  plugin until the next pack.
- PO4. (I4, D3) `rebuild.py#steps` holds no `just build <parent>`. In the
  runner the errata build and each check that reads a mod's plugin file
  wait for that mod's pack. A second `just check` rebuilds nothing.
- PO5. (C2, I5) With hiding on, every generator, align and record test
  passes. A fixture step that reads a hidden twin's `sound_path` without
  the accessor fails loudly. Outside a traced chain, the same verdicts
  as today (checks and `player_sex_scan` are unaffected).
- PO6. (C2, I6) A twin moved to its own path and back, which the build
  never asked about, leaves the records current; one it asked about
  stales them, the twin named. A twin moved to an `other` path, a second
  field edited on a twin, a new split, a male line's path change: each
  stales them.
- PO7. (C2) On a scratchpad copy of the tree, replay one voice commit's
  twin moves: building the records before and after gives identical
  output exactly when the record says current.
- PO8. With the owner's go-ahead, time a voice-ui rebuild before and
  after C1 (and C2), and `record check` per layer (AGENTS.md,
  plan/261104-1800/PO3).

## Out of scope

- OOS1. The per-clip probes (plan/261105-0543): the audio folder
  listings in PfP's record. C1 leaves them as they are. C2 makes them the
  next cause of PfP's stales (Q3).
- OOS2. Core JSON churn: 47 of 59 voice commits edit core plugin JSON
  only to move twins. That is a question about where a twin's rule lives
  (RI6), not about rebuilds.
- OOS3. Skipping the parent's alignment in a records rebuild when its own
  reads still hold. It needs a record for the alignment's products.
- OOS4. Finer grain for other core edits: a text edit in a core file
  still stales both mods' records, even where neither reads that record.
- OOS5. The parent's archive (plan/261104-1800/OOS6).

## Accepted risks

- AR1. (C1) After a voice-tool rebuild, a mod's plugin file in its out
  folder lags its records until the next `just build <mod>` or
  `just check`. The plugin's verdict says so, and every recipe that
  reads or installs the plugin runs the pack first. A game started by
  hand from that folder sees the older plugin, as after any edit today.
- AR2. (C2) A code path that only rare data reaches may read a hidden
  path directly. The build then fails loudly (fails closed) until that
  path goes through the accessor.
- AR3. (C2) Twins are found by their neighbour in the same file. A twin
  the hiding reader misses is read and compared as today, which is
  conservative.

## Rejected ideas

- RI1. Ignoring twin `sound_path` changes in the record. Unsound: PfP
  writes 269 of the 1,327 twins moved so far, and their halves move with
  them (E2).
- RI2. Predicting the parent plugin's new size (one byte per move)
  instead of building it. It guesses tes3conv's encoding. One wrong
  guess ships a wrong header under a current verdict.
- RI3. Writing no size (0) into the header's master list. It changes what
  the shipped plugin says about its masters, against the English mod's
  header form. That is a release question for the owner, not a
  build-record fix.
- RI4. Incremental generation: regenerating only the records a change
  reaches. The generator works on the whole plugin: topic placement
  replays whole topics, the header counts records, and the reports cover
  everything. A map from each parent field to each output record is C2's
  machinery, for every field.
- RI5. Recording every `Maps` lookup with its answer. The global indexes
  (`clip_partners`, the cell cover, `clip_owners`) read everything, and a
  check would need the parent's merged state, which costs about a
  generation.
- RI6. Deriving a twin's rule from the audio tree at build time instead of
  storing it in core JSON. Core's plugin still changes, so PfP's plugin
  file does too. The dependency moves to the audio listings
  (plan/261105-0543). Every reader of core JSON would need the derived
  view. It would end the JSON churn (OOS2), which is a separate question.
- RI7. Holding the alignment's products by digest instead of its inputs.
  Sound only if the alignment reruns, or if its inputs are held, which
  for a twin move needs C2 anyway.
- RI8. A list of the twins a mod may reach, derived from its built
  records (the test behind the STOP block's counts). It is a convention
  about the generator's code. A change to that code could widen the set
  with no check noticing. D6 records what the code actually asks.

## Implementation discretion

- Where the pack lives (`tools/mods/generate.py` or its own module), and
  the file layout: whether the engine-form JSON is a separate file or
  only exists in memory for tes3conv.
- How the two verdicts share one module (`tools/build/record.py`) and
  their file names beside the built records.
- The runner's job names for the records chain and the pack.
- (C2) The hidden value's type; how the hiding reader tells the recorder
  which files it read; the form of the `twins` part and of the stale
  message.

## Commit progress

- [x] C1. feat(build): a mod's records no longer wait for its parent's plugin build
  - D1 to D5, PO1 to PO4. One commit: the two verdicts, the steps and the
    pack are sound only together; a split verdict with the old steps
    would pack nothing, and new steps with one verdict would call the
    plugin current with an old header.
  - Touches `tools/mods/generate.py` (header, publish), `tools/mods/
    renames.py` (`parent_size` moves), `tools/build/record.py`,
    `tools/voice/rebuild.py`, `tools/voice/lines.py`,
    `tools/checks/runner.py`, the justfile's `build` mod branch, their
    tests, a TOOLING entry that supersedes TOOL-0578 and TOOL-0582 with
    its DIGEST lines, and STATUS.md.
- [ ] C2. feat(build): a twin's sound rule is an answer the record keeps (only after Q2)
  - D6 to D8, PO5 to PO7. One commit: the hiding reader, the accessor
    and the record part are sound only together.
  - Touches `tools/tree/shared.py`, `tools/tree/align.py`,
    `tools/mods/renames.py`, `tools/mods/generate.py`,
    `tools/checks/trace.py`, `tools/build/record.py`, their tests, a
    TOOLING entry with its DIGEST line, and STATUS.md.

## Implementation notes

C1, as built. Each decision names the option rejected.

- IN1. The pack is its own module, `tools/mods/pack.py`, and the only
  holder of `parent_size`. Its engine-form JSON exists only in a temp
  file for tes3conv. Rejected: packing inside `tools/mods/generate.py`,
  which the records chain imports (PO1).
- IN2. The records list each parent master with size 0, the form core's
  source headers already use (`tools/build/master_sizes.py`); the pack
  fills exactly those and refuses a size-0 master no parent builds.
  Rejected: leaving the parent masters out of the records, which changes
  the master list every reader of them sees.
- IN3. The pack writes what it packed beside the records
  (`tools/mods/pack.py#packed_path`): the records' digest it read, each
  size it wrote and the plugin's digest. The plugin seal checks each
  against the tree. Rejected: the seal taking them from the tree alone,
  which cannot tell the pack's view from a change between pack and seal;
  in the runner the records chain may write the records after the plugin
  chain began, so they are no source file of it (D2).
- IN4. The records seal refuses a chain that read, listed or probed
  anything in a built plugin folder of the ancestry
  (`tools/build/record.py#Sealer.no_plugin_read`). This holds I3 on the
  real tree at every seal. Rejected: a test on the real tree alone, which
  would miss a read a later change adds.
- IN5. `tools/build/outputs.py#plugins` imports `master_sizes` itself, so
  the alignment's `convert` step no longer puts it in the records'
  record. Found by the entry test: a module only the plugin build needs
  staled the records.
- IN6. `just build <mod>` runs each chain only when its record does not
  hold, the records' first; with both current it runs nothing. The
  plugin chain is the parent's plugin build and the pack, traced, even
  when the records are current (D4's "only the pack" read as "no
  generation"). Rejected: the pack alone onto the parent's out folder as
  it stands, which would seal a header from a parent plugin older than a
  core edit (I2).
- IN7. One chain start for both chains in each entry. The plugin record
  holds no English masters: its chain converts JSON only.
- IN8. The runner adds a `<mod>:pack` job after core's `build` and the
  mod's `build`; `tools/checks/runner.py#PLUGIN_READERS` (`speaker-sex`,
  `script-compile`, `merge-order`) wait for it, and the errata build for
  every pack. A unit test pins the set against the check modules' sources
  (`spanish_order`, `mod_plugin`). Rejected: every mod check waiting for
  the pack, which holds the records' checks behind core's build.
- IN9. A rebuild step the run has no job for, other than a seal, now
  stops the run (`Rebuild.jobs`). Before, it would have run as a seal's
  neighbour under the wrong job.
- IN10. Records rebuilt to the same bytes leave the plugin current: its
  record holds their digest, and a full build would pack the same file.
- IN11. TOOL-0588 amends TOOL-0578 (parent sizes left its rule) and
  TOOL-0575 (a mod's side files, not its plugin, land before its
  records). Rejected: superseding TOOL-0578 and TOOL-0582, as the commit
  note said: their other rules stay live, and one entry of 150 words
  cannot hold all three.
- IN12. DIGEST.md had 2 bytes free. TOOL-0588 is cited on the
  mod-freshness line ("a mod's records and plugin each stay fresh"), the
  voice line says the tools "rebuild stale records", and the `just check`
  line lost its code pointer, which TOOL-0582 and TOOL-0588 hold.
  Rejected: a line of its own, which needed about 75 bytes more than the
  text it could replace.
- IN13. `just playtest-build` packs each mod after its generation,
  sealing no record, as before.

## Open questions for the owner

- Q1. Implement C1, the split? Recommended: yes. Every voice-tool rebuild
  then skips core's plugin build, 18 to 28 s by the receipts, for any
  cause of staleness. The verdicts stay exact: the plugin file is still
  stale after a twin move, as its header really changes (E3).
  Rejected: keeping one verdict and the full chain in the voice tools,
  which makes the voice tools wait for a product they never read.
- Q2. Implement C2, twin-blind reads? Recommended: no, not now. It saves
  Expansion Delay's 3.8 to 10.2 s per rebuild. PfP gains nothing
  without plan/261105-0543, and with it only in sessions that move no
  twin PfP reaches (7 of 55 commits). It hides a field of core records
  from the build, in the record that must never be wrong.
  Rejected: implementing C2 now, for a few seconds at a soundness cost.
- Q3. What becomes of plan/261105-0543 (per-clip probes)? Recommended:
  keep it parked. C1 does not change its case. Under C2 it becomes a
  prerequisite for any PfP gain, so the two stand or fall together.
  Rejected: implementing it first, since a twin move still stales PfP
  through core JSON (E1) without C2.
- Q4. Should the records' header hold no sizes, or the last sizes marked
  as not vouched for? Recommended: no sizes, so no reader of the records
  can use one (I3). Rejected: stale sizes in the records, which a later
  reader could take for real.

Overall recommendation: implement C1 only. Leave C2 and the per-clip
probes parked together, and revisit them if a count of voice-ui rebuilds
per session shows that Expansion Delay-only stales, or stales from twins
PfP does not reach, are common.
