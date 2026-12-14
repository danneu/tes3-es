# The checks ask OpenMW's rules, through danmw, what the game makes of a build

Status: in progress, 2026-11-04. The owner asked for it after plan/261104-1800,
whose last review found the speaker-sex model blind to vanilla scripts
(plan/261104-1800/FU3), and after the owner offered their engine,
`danmw` (github danneu/danmw, `rs/`), whose crates port OpenMW's script
compiler and dialogue merge. The owner chose each decision below in
conversation.

## Problem

- E1. Nothing checks that a translated script or dialogue result still
  compiles. Script text and results carry Spanish strings (`MessageBox`,
  `Choice`, `Say`); an edit that breaks a quote or an argument shows up
  only in the game. `script-lines` checks line length alone (TOOL-0560).
- E2. The speaker-sex model reads a script's locals with its own regex
  (`tools/checks/speaker_sex.py#world`, `DECLARATION`) and only from the
  plugins it loads, never the English masters. A `Local` filter on a
  vanilla script core does not carry never passes: core's own check
  skips those lines, and the mod check counts them as new when a mod
  re-saves the script (plan/261104-1800/FU3; most of PfP's 32 newly
  reached lines came this way).
- E3. Our dialogue merge (`tools/mods/merge.py#InfoOrder`) reimplements
  OpenMW's line order, and every mod check and the mod generator rest on
  it. Nothing compares it with an independent port; Tamriel Rebuilt will
  lean on it far harder.
- E4. Since plan/261104-1800/D1, an edit to any code a mod build imports
  makes PfP and Expansion Delay stale, and `just check` (so `just
  precommit`) fails their `voice-text` until both are rebuilt by hand.

## Decisions

- D1. A new command-line tool in danmw, `danmw-inspect` (crate
  `inspect`, under `rs/crates/`), built as a flake package beside
  `danmw-vanilla`. Given a load order of plugin files alone (no meshes,
  no playable character, no game settings beyond the plugins'), it prints
  as JSON what danmw's engine makes of it, and judges nothing: callers
  decide what fails. danmw gains a shared layer below world construction,
  the record merge and the script compiler, which both its engine and
  `inspect` use; limits the engine applies only at run time (Choice and
  button counts, protected globals, results refused with their speaker's
  script) stay in the engine, so `inspect` reports grammar, not engine
  policy. One record's refusal never hides another's outcome. It answers three questions, each its own subcommand: each
  script's and dialogue result's compile outcome under OpenMW's grammar
  (the `script` crate, with the leniencies it accepts); each script's
  declared locals (`script::declarations`, OpenMW's QuickFileParser); and
  each topic's merged line order (the `content` crate's port of
  `ESM::InfoOrder`), deleted lines dropped. Its output format is part of
  its contract and stays stable across releases, as `danmw-vanilla`'s
  does. A result is named by its topic and INFO id, never an internal
  index. It knows nothing of tes3-es.
- D2. tes3-es's flake pins danmw by commit over SSH
  (`git+ssh://git@github.com/danneu/danmw?dir=rs`), and the dev shell
  puts `danmw-inspect` on PATH. A danmw change reaches tes3-es only by a
  pin bump. The check cache and plan/261104-1800/D1's build record see
  the tool as a program, so a bump reruns what it feeds. The tool's own
  reads are invisible to the Python trace, so every check that runs it
  declares the plugin files it hands it, in order, as cache inputs
  (`tools/checks/cache.py`'s rule for external programs). tes3-es drops
  `x86_64-darwin`, which danmw's flake does not build and the owner does
  not use.
- D3. A script gate: for each layer's build, every Script and dialogue
  result the layer emits that compiles in its English source must compile
  in the Spanish. The English source is found by provenance, not by id:
  each emitted record is traced to the English record it came from (a
  split copy, a renamed topic or a new id included), and that record's
  outcome comes from compiling the English load order. One English
  outcome covers every Spanish copy made from it. A Spanish record whose
  English source cannot be found, or is ambiguous, fails. One whose
  English already fails (a mod's own irregularity outside what OpenMW
  accepts) is reported, not gated. A failure names the record, the line
  and danmw's reason.
- D4. The speaker-sex model takes each script's locals from
  `danmw-inspect`, over the build's whole load order, English masters
  included, in place of its regex. Core's own check and both worlds of
  the mod check use it.
- D5. A merge-order check: for core's build and each mod's, the set of
  topics and each topic's ordered list of live INFO ids from our merge
  (`tools/mods/merge.py#State`) must equal danmw's, deleted lines dropped.
  Links (`prev_id`, `next_id`) are not compared. A difference names the
  topic and the first line where they part.
- D6. `just check`, so `just precommit` and `just check-quick` too,
  leaves every mod layer current: the runner's own build jobs become the
  recorded rebuild of plan/261104-1800/D1, one chain shared with
  `tools/voice/rebuild.py`, run only where the build record says stale,
  and sealed. Every check that reads built plugins waits for those jobs.
  A failed build fails the run with its error, and no check reads its
  output.

## Invariants

- I1. No layer ships a Script or result that OpenMW's grammar refuses
  where its English compiles (D3).
- I2. The speaker-sex check reads a script's locals as OpenMW does, from
  every plugin of the load order, the English masters included (D4).
- I3. Every check of a mod layer sees records built from the current
  inputs (D6, with plan/261104-1800/D1).
- I4. Our merged dialogue order equals danmw's for every topic of every
  build (D5).

## Proof obligations

- PO1. (D1) In danmw, tests on small plugins with no meshes and no
  player: a script with a broken string, a result with a bad argument, a
  script whose header and declarations differ, a result over an engine
  run-time limit (reported as compiling), and a topic with a moved and a
  deleted line, each give the documented JSON, and one refusal leaves the
  others' outcomes intact. The engine still refuses a result whose
  speaker's script it refused (danmw's existing dialogue test stays). On the GOTY masters, the census matches
  danmw's own installation test (its expected refusals, `Museum`,
  `bladeScript` and three results, and every other script and result
  compiling).
- PO2. (D2) A fresh `nix develop` puts the pinned tool on PATH on each
  system tes3-es supports; a bump of the pin makes the checks it feeds
  rerun and the mods stale. For each check that runs the tool, a changed
  plugin's bytes, a changed load order, a missing plugin and a changed
  tool each defeat cache reuse, `speaker-sex` included.
- PO3. (D3, I1) Fixtures: a Spanish MessageBox with a lost quote and a
  result with a mistyped argument fail, naming record and line; the same
  breakage already in the English is reported and passes. Provenance:
  an INFO id reused across topics, a renamed topic, a new id, both halves
  of a split copy (a break in the Female copy alone fails), and a mod
  replacement plugin sharing its English filename each judge against the
  right English record; an untraceable Spanish record fails. The real core,
  PfP and Expansion Delay builds pass, or each failure goes to the owner.
- PO4. (D4, I2) A fixture where a line's `Local` filter names a local
  declared only in an English master's script: core's check now judges
  the line, and the mod check no longer counts it as new when a mod
  re-saves that script. Rerun on the real tree: report what core and the
  mods find, each finding to the owner, none fixed by this plan.
- PO5. (D5, I4) Fixtures: our merge and danmw agree on a moved, an
  inserted and a deleted line, in a topic the mod touches and in one it
  does not; a deliberate break in our order fails, naming the topic.
  Our side is read from the built plugins, not a draft's placed records:
  a record the build refused is absent on both sides. The real core, PfP and Expansion Delay builds agree,
  or each difference is reported to the owner before anything is changed.
- PO6. (D6, I3) Through the whole runner: after an edit to a module a
  mod build imports, `just check` rebuilds both mods once, then passes,
  and both read current afterwards; a second run rebuilds nothing; with
  `--reuse` the same holds; a failing build fails the run with its error
  and no check reads its output.
- PO7. The checks this adds are timed on the real tree, with the owner's
  go-ahead, and kept fast enough for every cycle (AGENTS.md).

## Out of scope

- OOS1. Shipping compiled bytecode for vanilla Morrowind
  (`docs/research/1-vanilla-engine/roadmap.md` B2, parked by the owner).
  The pin this plan adds is the one B2 would reuse.
- OOS2. Judging who can say a line with danmw's dialogue filter, in place
  of the speaker-sex model (plan/261104-1800/AR1). Worth it only if the
  model misses a real case.
- OOS3. Fixing any finding the new checks make; each goes to the owner.
- OOS4. Per-clip probes in the build record, so a new clip path no
  longer rebuilds every mod: the owner's next plan.

## Accepted risks

- AR1. danmw's compiler accepts only the irregularities GOTY's own
  scripts use (`script::ACCEPTED`), and OpenMW may run a mod script it
  refuses. Such a script's English fails, so D3 reports it and leaves our
  Spanish in it ungated. The report names each; widening danmw's accepted
  set for one is the owner's call, in danmw.

## Rejected ideas

- RI1. Porting the declarations reader and compiler to Python: it drifts
  from the engine, and the compiler is a large port.
- RI2. Building the tool from `~/Code/tes3-browser` unpinned: a danmw
  work-in-progress edit could break or change tes3-es's checks unseen.
- RI3. `danmw-vanilla check` as the gate: it follows the Construction
  Set, not OpenMW, which is what tes3-es ships for.
- RI4. Gating every compile error: it fails on upstream mod bugs tes3-es
  did not write.
- RI5. A tes3-es-specific tool name (`tes3es_probe`): the tool is general.
- RI6. Wrapping danmw's full content loader: it needs actor meshes, a
  player and game settings, and applies engine run-time limits, so a
  valid translation could fail for reasons other than grammar (Codex
  review 1).
- RI7. Prepending `rebuild.py` to the runner: the runner's own mod build
  would build again, unsealed, after it.
- RI8. Matching a Spanish record to its English by id: split copies,
  renamed topics and new ids would compare the wrong record or none.

## Implementation discretion

- The JSON's exact fields, and where provenance comes from (the aligned
  table, the mod maps).
- The design of danmw's shared layer, within D1's contract.
- Whether D3 and D5 are new checks or parts of existing ones, per
  docs/checks.md.

## Commit progress

- [x] C1. feat(checks): `just check` keeps every mod layer current through the recorded rebuild
- [x] C2. build: pin danmw-inspect in the flake
  - Its danmw side (D1, PO1) is committed first on a branch in danmw;
    the owner pushes it, and this commit pins that revision (D2, PO2).
- [x] C3. feat(checks): a translated script or result must compile where its English does
- [x] C4. fix(checks): the speaker-sex check reads script locals as OpenMW does
- [x] C5. feat(checks): our merged dialogue order matches OpenMW's

## Implementation notes

- C2: the owner chose to keep `danmw-inspect` out of the build record
  (`tools/build/inputs.py#CHAIN_PROGRAMS`): no build step runs it, so a pin
  bump reruns the checks it feeds and leaves the mods current. This
  narrows D2's and PO2's "the mods stale"; a build step that starts
  running the tool must add it to that list.
- C2: the rev sits in `flake.nix`'s URL, not only in `flake.lock`, so
  `nix flake update` never moves it. danmw keeps its own nixpkgs.
- C2: the danmw side landed as `d0901fdda` on danmw master, rebased past
  master's newer commits; the owner chose to land it without rerunning
  the full danmw checks on the final tip.
- C2: PO2's per-check cache inputs (plugin bytes, order, a missing file)
  belong to C3 to C5, which add the checks that run the tool; C2 keys
  only the tool itself. PO2 was shown on aarch64-darwin alone
  (`nix develop -c danmw-inspect` prints its usage); Linux is unbuilt here.
- C3: the pin moved to danmw `dd7e5f48f`. At `d0901fdda` danmw refused
  core's build: it could not read a deleted interior cell (core deletes
  each renamed one) and read a script's text past its first NUL, where
  OpenMW stops (`components/esm3/esmreader.cpp#ESMReader::getStringView`).
- C3: D3 is a new check, `script-compile`, in core's set and each mod
  layer's. Core's provenance is align's: a new `aligned.sources.tsv`
  (`tools/tree/align.py#SourceRow`) publishes the English record
  `align_layer` already pairs each Spanish line with. A mod's comes from
  `tools/mods/generate.py#mapped_states`, reversed.
- C3: the errata is judged as its own build (owner's go-ahead through the
  orchestrator): its header masters both mod plugins, so its Spanish load
  order is the masters, core, every mod in tree order and the errata, and
  only the records the errata wins are judged. The errata copies a
  record's last definition in the set, so one a mod's build defines is
  judged against that mod's source and English, any other against core's.
  So core's check waits for the errata build too.
- C3: danmw-inspect folds case by ASCII alone, the Python maps by `lower`;
  two records only the latter joins fail rather than shadow each other. A
  source with no outcome passes only while it is live with no result text.
- C3: only compile success is compared: a Spanish copy may be refused for
  another kind of error than its English (the forged land deed's Choice).
- C4: core's `speaker-sex` now reads the built plugins, so it waits for
  core's build as well as `align` (`tools/checks/runner.py#after_of`).
  Rejected: handing the tool plugins converted from the JSON on the fly
  (a second build), or only the masters (core's own scripts would go
  unread).
- C4: one module starts the tool for both checks
  (`tools/checks/inspector.py`), and `script-compile` moved onto it.
  The cache's declared inputs come from each check's `load_orders`
  (`tools/checks/cache.py#INSPECTS`).
- C4: a script id and a local's name are folded by ASCII, as the engine
  compares them; the locals are the tool's whatever their `declarations`
  state, since it already gives the list the engine binds against.
- C4: on the real tree the master-declared locals let a woman reach 69
  more of core's lines with a Local filter, none with a masculine word
  about the speaker: core, PfP and Expansion Delay find nothing new.
- C5: D5 is a new check, `merge-order`, in core's set and each mod
  layer's, rather than part of `load-order`: that check runs on mod
  layers alone and judges what the layer means, while this one judges our
  merge model against the engine's, core's build included.
- C5: our side merges what the build converted: the English dumps, each
  translation layer's joined plugin JSON (`tools/build/outputs.py#plugins`)
  and a mod's built JSON, never a draft's placed records. Rejected:
  converting the built plugins back with tes3conv (seconds a run, and the
  same records), and the plugin directories (the build's input, not its
  output).
- C5: topics and ids compare folded by ASCII, as the engine's, so two
  topics only Python's `lower` joins would show as a difference.
- C5: the errata is compared as its own build, as `script-compile` judges
  it (the orchestrator's call, by I4's "every build"): the masters, core,
  every mod in tree order and the errata, our side adding each mod's built
  JSON and the errata's. So core's `merge-order` waits for the errata
  build too.
- C5: on the real tree core, the errata, PfP and Expansion Delay agree
  with danmw on every topic; no merge fix was needed.

## Follow Up

- [ ] FU1. PO2 on Linux: build the dev shell on x86_64-linux and aarch64-linux (`nix develop -c danmw-inspect`); only aarch64-darwin was shown.
- [ ] FU2. PO7: time `just check` before and after the danmw checks, with the owner's go-ahead. The runner's per-check times so far: script-compile 3.6 s, merge-order 5.7 s, speaker-sex 4.1 s on core.
- [ ] FU3. danmw grammar mode reports a source past the script crate's safety caps (1,024 locals, nesting depth 64, expression height 256) as a plain refusal; marking or lifting them is the owner's call in danmw.
