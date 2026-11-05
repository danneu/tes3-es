# Mod layers fail loudly where they now pass silently

Status: implemented, 2026-11-04. The owner asked for it after a Codex review of
the layer system (core against mod layers) found checks that can pass on
PfP and Expansion Delay while the build or the Spanish is wrong. It
hardens what exists before Tamriel Rebuilt, whose design is a later plan.
A first draft patched the time-based freshness test; a Codex review found
it could not tell the build's own intermediate files from its sources,
nor see the code of the parent steps, so the owner chose to record what
the build reads instead (RI4).

## Problem

- E1. A mod layer reads as current after one of its inputs is deleted.
  `tools/voice/lines.py#fresh` compares the times of the files that exist
  now (`tools/layout.py#Tree.own_inputs` lists files only), so deleting a
  mod's own translation file, an `overrides.tsv` or a keep file leaves the
  old built records looking fresh. voice-ui and voice-fill then serve
  text the next build would not make.
- E2. A change to the code that builds a mod's records, in the generator
  or in the parent's alignment and build, is not an input either: after a
  fix, `fresh` still accepts records the old code made, and voice-fill and
  voice-ui do not rebuild (TOOL-0576, TOOL-0577).
- E3. The time test also rebuilds for nothing. Every file under an
  ancestor's audio folder counts, so a retake published over an existing
  clip makes PfP and Expansion Delay stale, though the build reads only
  which clip paths exist (`tools/mods/renames.py#Maps.spanish_clips`,
  `Maps.own_clips`).
- E4. A `clash-keep` row names a layer and a record key only
  (`tools/checks/layer_clash.py#main`). It judged particular content
  ("PfP's only change is the NoLore filter, which Expansion Delay's line
  holds"), but it keeps excusing the clash after either mod's record
  changes. If an updated PfP adds a second fix to one of those records,
  Expansion Delay, which loads later, silently drops it, and the row still
  passes.
- E5. `tools/checks/speaker_sex.py#mod_findings` judges only the lines the
  mod's plugin writes (`live.ours`), and only in the topics it writes
  (`tools/checks/load_order.py#live_dialogue`). A mod that turns a vanilla
  man into a woman without rewriting his lines leaves core's "Soy el
  capitán" in a woman's mouth, and no check sees it: core judged it with
  the man, and the mod check skips it.

## Decisions

- D1. A mod layer's records are current while everything the chain that
  made them read is unchanged since the chain began: the parent's
  alignment and plugin build, the source check and the generation, each
  process of it, whichever entry runs it (`tools/voice/rebuild.py` or a
  hand-run `just build <mod>`). The parent's archive is not part of that
  chain: the mod's records never read it, and it packs every clip's bytes
  (the `bsa` recipe), so a retake would otherwise make every mod stale.
  The whole `bsa` step stays out of the record on both entries, not only
  its output, though `build` runs it as a dependency.
  What the chain read is recorded while it runs, with the recorder the
  check cache uses (`tools/checks/trace.py`): files opened, folders
  listed, paths probed, the code each process imported. The inputs of the
  programs a trace cannot see (tes3conv's English masters, the programs
  themselves) and the size of each parent plugin the header reads
  (`tools/mods/renames.py#parent_size`) are part of the record too. A file
  the chain wrote and then read, and a folder the chain changed itself,
  are its own work, not an input; a folder changed by anything else
  during the chain is. A build whose record is missing, or that could not
  vouch for a read, is stale, and the voice tools show why. This replaces
  the time test for every caller of `fresh`; the chain start of
  plan/261104-1610/D4 stays, as the moment from which a read must be
  unchanged, while the records' backdated mtime need not.
- D2. A `clash-keep` row is pinned to what it judged: each of the two
  layers' own change to the record, bound to the record's mapped identity
  and to every half the build emits for it. A change to either layer's
  change makes the row stale, so the clash is judged again; a change to
  inherited wording or to a neighbour's link does not. The existing rows
  are pinned to today's content in the same change, notes unchanged.
- D3. A layer owns the effects of its own records. Core translates
  vanilla, and its speaker-sex splits (DEC-0076) follow vanilla's
  speakers only; a mod layer answers for an inherited line whose speaker
  its records change. The orchestrator writes this rule into DECISIONS,
  in the commit that lands D4, with its DIGEST line.
- D4. The mod speaker-sex check also judges each live line a woman can
  say and reach in the mod's build but not in its parent's, by the check's
  own model (`speaker_sex.py#female_speaker` over each build's final,
  merged dialogue and its own shadowing), in every topic, not only those
  the mod writes. A finding is fixed in the mod layer (D3), never by
  changing core. This plan reports what the check finds on PfP and
  Expansion Delay; each finding goes to the owner.
- D5. If D4 finds a line in today's mods, the mod layer's build gains what
  its fix needs, in this plan: carrying a parent line it does not write
  with the layer's own Spanish (same id and filters), and, for a sex-Any
  line a woman now reaches, a mod-layer split as DEC-0076 makes in core
  (the original filtered Male, a Female copy changing only her words). If
  D4 finds none, that support waits for the first mod that needs it, in
  the Tamriel Rebuilt design plan (OOS3), and the check holds the gate
  meanwhile.

## Invariants

- I1. No mod layer reads as current after anything its build chain read
  has changed, appeared or disappeared since the chain began, code
  included (D1).
- I2. A clip retaken over an existing path does not make a mod layer
  stale, unless the chain read that clip's content (D1).
- I3. A `clash-keep` row excuses only the changes it was written for (D2).
- I4. Every live line of a mod layer that the mod's records let a woman
  say is judged by the speaker-sex check (D4).

## Proof obligations

- PO1. (D1, I1) After a build, each of these leaves the layer stale: a
  changed, a deleted and a new file in the mod's own translation, keep and
  overrides folders; the same in a core plugin folder; a removed or
  renamed folder; a changed generator module; a changed module of the
  parent's alignment or build; a changed English master or tes3conv; a
  parent plugin replaced by anything but the chain. Each also counts when
  it lands during the chain. A rebuild with nothing changed converges
  through both entries, the voice tools' and the hand-run recipe: it
  reads as current afterwards, its own intermediate files, staging and
  temp folders notwithstanding.
- PO2. (D1, I2) A retake over an existing core clip leaves the layer
  current; a new clip path, a deleted one, and a new female twin clip
  leave it stale. The commit body reports how many of a review session's
  publishes still rebuild.
- PO3. (D1) The record of what a build read is checked fast enough for
  voice-ui's catalog load and voice-fill's start, with the parent's
  shared reads checked once per load, not once per mod; the commit body
  gives the time before and after on PfP, measured with the owner's
  go-ahead.
- PO4. (D2, I3) A pinned row excuses its clash. Each of these makes the
  clash fail and the row stale: a logic-only change by the earlier layer
  (a new filter or script), a change by the later layer, a changed half,
  a remap of the key. An unrelated core wording change does not. Today's
  Expansion Delay rows pass after migration.
- PO5. (D4, I4) Fixtures: a mod that changes only an NPC's sex, with a
  masculine self-reference the mod does not write, in a topic it does not
  touch, gets a finding; so does a mod change of race or faction that lets
  a woman reach the line, a script-local declaration that does, and the
  removal of a line that shadowed it. The same lines with the parent's
  records get none, and a line a woman could already say in the parent is
  not judged again.
- PO6. (D5) Only if D5 applies: the carried line and the mod-layer split
  are emitted, survive the merge, and leave the speaker-sex check passing.

## Out of scope

- OOS1. A mod's copy of core text that stays on old Spanish after core
  corrects it (Codex's fifth risk, unverified). It needs the explicit
  "follow core or own it" rule of the Tamriel Rebuilt design plan.
- OOS2. A mod that makes a vanilla woman a man: her feminine words in his
  mouth. The speaker-sex check looks for masculine words only; extending
  it the other way is its own change.
- OOS3. Everything Tamriel Rebuilt needs: several masters, a mod parent,
  new land and journals, mod audio and banks, source sets, and D5's
  support if no mod needs it yet.
- OOS4. Pinning other keep files that name records by id alone.
- OOS5. The check cache's own freshness: D1 reuses its recorder and its
  way of comparing reads, not its entries, and leaves the cache's rules
  as they are.
- OOS6. Freshness of the parent's archive: the voice tools never read it.

## Accepted risks

- AR1. D4 judges by the check's model, not the engine: locals count by
  declaration, other runtime conditions are ignored, and a speaker id
  skips the other filters (`speaker_sex.py#female_speaker`). A line the
  model misjudges stays as today.

## Rejected ideas

- RI1. A hand-kept list of generator modules: it goes stale the first time
  the chain imports a new module.
- RI2. Rebuilding every mod layer whenever any `tools/` file changes:
  every voice-ui fix would rebuild both mods for nothing.
- RI3. For D4, judging every live line of the mod again: it repeats
  core's judgment on thousands of lines and asks for core's keep rows
  again in each mod.
- RI4. Patching the time test with folder times and a module list (the
  first draft): the build writes its own intermediate files under `tmp`,
  so watching the folders it reads keeps a fresh build stale, and the
  parent steps run in other processes the generator's imports miss.
- RI5. Fixing a line a mod makes female in core, by a core split or a
  neutral rewording: core would change for one mod, against D3.

## Implementation discretion

- Where the build's record lives and how it is checked against the
  chain's start; how the programs' declared inputs are shared with the
  check runner's (`tools/checks/runner.py#declared_outputs` and its
  inputs).
- The pin's form in `clash-keep` (a short fingerprint the check prints is
  enough).

## Commit progress

- [x] C1. fix(build): a mod layer is current while everything its build read is unchanged
- [x] C2. fix(checks): pin each clash-keep row to the changes it judged
- [x] C3. feat(checks): the mod speaker-sex check judges lines a mod lets a woman say
- [x] C4. (dropped) feat(mods): a mod layer carries and splits a parent line a woman now says
  - Only if C3 finds a line in today's mods (D5); otherwise dropped, with a note.
  - Dropped in C3's commit: the check finds no line on PfP or Expansion Delay.

## Implementation notes

- C2: the pin leaves out the Spanish cell name in a Cell or NotCell
  filter of the parent's split lines (`tools/checks/layer_clash.py#split_logic`),
  so a core cell rename, which is inherited wording, does not stale a row.
- C3: on today's mods the new check finds nothing. PfP lets women reach
  32 inherited lines it does not write, none with masculine self-words:
  most through vanilla scripts it re-saves, whose locals (`dancingGirl`,
  `nointruder`) the parent's world lacks, others through NPC changes
  (a class change for Flaenia Amiulusus; `brerama selas`, whom it makes
  female, reaches 4). Expansion Delay lets her reach none. So D5's generator support waits for the Tamriel
  Rebuilt plan (OOS3), and C4 is dropped.

## Follow Up

- [x] FU1. A `clash-keep` row's note can rest on a record its pin does not
  cover: the Louis Beauchamp row relies on Expansion Delay's script
  `h11_Beauchamp` declaring `NoLore`, and an edit to that script leaves
  the row standing (`layers/expansion-delay/keep/clash-keep.tsv`).
  Fixed by the row's `also` column (TOOL-0587).
- [ ] FU2. Time voice-ui's catalog load and voice-fill's start on PfP
  before and after C1, with the owner's go-ahead (PO3).
- [ ] FU3. The speaker-sex model never reads the English masters' Script
  records, so a `Local` filter on a vanilla script core does not carry
  never passes: core's own check skips such lines, and the mod check
  counts them as new when a mod re-saves the script. Load the masters'
  scripts into each world (`tools/checks/speaker_sex.py`).
