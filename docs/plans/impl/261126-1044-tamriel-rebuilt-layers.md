# Spanish for Tamriel_Data and Tamriel Rebuilt

Draft, 2026-11-26. This plan covers research/3 roadmap B2. The owner put
Tamriel Rebuilt first and cleared the permission question (research/3/D1).

## Outcome and evidence

A player can use Tamriel_Data in Spanish on core, then add TR_Mainland
and optionally TR_Factions. Each English plugin stays installed. The
Spanish files preserve the quests, dialogue choices and world of that
English installation. All player-facing plugin text and supported
OpenMW Lua text have Spanish coverage, including books and place names.

The counts below come from the dumps in `tmp/t10/` (research/3/F16)
unless an entry says otherwise.

- E1. The headers give the chain. TD masters the three game masters.
  Mainland adds TD. Factions and the Firemoth remover each add Mainland.
  The plan targets TR 26.11.19 (readme title "BUILD 26.11.19 (Poison
  Song Patch 3)", metadata 26.11.19, Mainland header "26.11a"). Its
  records match 26.11.01's, on which F16 counted, except the header text
  (research/3/F17). The TD header says 26.08 and its metadata 12. Pin
  the exact bytes and cite the readme title in player notes. The live
  English sources sit at `references/mods/<layer id>/`
  (`tools/layout.py#Tree.source`); an older release kept for a manual or
  dry-run diff sits beside it as `<layer id>@<version>/`.
- E2. F16 counts 0.74 million new words in TD and 1.94 million in
  Mainland, about 2.8 times the base game. Its size script counts
  distinct strings. Translation work also includes repeated strings whose
  speakers or senses differ.
- E3. F16 estimates script text from source patterns. Use the draft
  string and refusal reports for plugin work. Inventory the active Lua
  contexts and displayed literals separately.
- E4. Mainland writes 13,757 lines under 416 master topics core renames
  and 167 lines under TD topics. TD writes 953 lines under renamed
  topics and Factions 128. In the F16 replay with English TD and TR
  after core, 433 renamed English topics stand. With both before core,
  none stands. Neither order supplies the missing Spanish lines.
- E5. A mod layer declares no plugin directories. The maps reject a mod
  parent and read the parent's alignment and English master dumps.
  Headers admit only known English masters and add a parent's Spanish
  file only when a record takes text from it. A rider needs a
  translation-layer parent, and `after` names only a mod layer of the
  same parent. See `tools/layout.py#Tree`, `tools/mods/renames.py#Maps`,
  `tools/mods/generate.py#Generator.header` and `tools/mods/pack.py#fill`.
- E6. The one-level generator pairs an INFO or places it under its
  mapped topic. A new INFO on a topic with several Spanish IDs needs a
  unique holder, and a script argument needs a single target. Core
  splits two topics by master: "business" ("negocio", "asuntos") and
  "hire guards". Mainland writes 267 lines under "business", all new,
  and 16 result scripts call AddTopic "business". The build refuses each
  today. No file writes a line under "hire guards". One TD test script,
  `T_ScTest_TopicsTR3`, calls AddTopic for both. Mainland's lines belong
  to Hlaalu quest givers, as Morrowind's "negocio" lines do. Tribunal's
  "asuntos" belongs to Dovor Oren. DEC-0176 lets a split stand only
  while each topic is reachable and no speaker answers both.
  See `layers/core/topics.tsv`, `tools/mods/renames.py#Maps.info`,
  `tools/mods/renames.py#Maps.topic` and `tools/mods/generate.py#hidden_ids`.
  The overlay deletes an English dialogue ID when its own English source
  writes that dialogue and its generated body omits it. So every English
  file that writes dialogue needs its own overlay. See
  `tools/mods/overlay.py#records`, `tests/test_overlay.py#RecordsTests`
  and `tests/test_mod_layer.py#DialogueOrderTests`.
- E7. A file name does not identify a TR version. The source pin checks
  bytes at build time. An installed overlay can outlive its English pin.
  See `tools/mods/source.py#located`.
- E8. The remover holds land, 13 cells, and one start script that shows
  nothing. It writes no dialogue. Its two named cells, Firemoth Legion
  Fort and Sulfurwatch Keep, carry names Mainland gives its exteriors.
  A `.cel` row maps a name, whatever record holds it (TOOL-0635). The
  remover asks to load after Siege at Firemoth. TR's Lua warning names
  an English Firemoth plugin it finds loaded without the remover.
- E9. The draft survey found 72 interior name parts shared with core.
  Apply the owner's cross-layer cell rule before translating cells.
- E10. The term store resolves ancestry. The mod check set already checks
  learnable topics. It lacks core's full glossary and link checks. See
  `tools/terms/term_store.py#Store` and `tools/checks/runner.py#mod_commands`.
- E11. Mod string units group by count. The store keys text by record
  and field. TD's 6,744 containers use 529 distinct names. See
  `tools/mods/strings.py#units` and `tools/mods/store.py#store_key`.
- E12. Mod assembly copies plugins, companions and audio, and no Lua
  asset. Bundle assembly includes every shipped standalone mod layer
  and copies core's riders. No shipped folder holds a Lua script today.
  See `tools/mods/release.py#assemble` and
  `tools/build/release.py#assemble_bundle`.
- E13. Pins and own entries hold fingerprints. A fingerprint cannot
  supply the old words for a re-read. See `tools/mods/source.py#repin`
  and `tools/mods/store.py`.
- E14. The draft traced 824 TD book IDs directly from Mainland. Indirect
  placements can increase that count. Use this only to order the work.
- E15. The TR files and our other mods change the same records in
  different ways (keys by `tools/mods/source.py#keyed`, 2026-11-26).
  Expansion Delay and TD each add other filters to 4 "solstheim" lines.
  Patch for Purists and TD differ on 3 factions and 12 lines. Patch for
  Purists and Factions differ on 2 factions, 4 books, a cell and 10
  lines. Our overlays restate every such record, so the overlay order
  alone decides the winner. The launcher loads an `.esm` before every
  `.esp`, so in English Expansion Delay wins over TD, and Factions over
  Patch for Purists. All our overlays are `.esp` files. A TR block
  pasted after the bundle's block puts TD's overlay after Expansion
  Delay's, which reverses the English winner on those 4 lines.
- E16. TD's own download ships Polish and French catalogs beside its
  English one, in the folder D11 targets. TD and TR each ship a Lua
  menu script that warns from the loaded content list.

## Decisions

- D1. Use tamriel-data on core for `Tamriel_Data.esm`, tamriel-rebuilt
  on tamriel-data for `TR_Mainland.esm`, and tamriel-rebuilt-factions on
  tamriel-rebuilt for `TR_Factions.esp`. The layers mirror the English
  master graph (E1). A Spanish plugin whose parent is a mod layer
  masters that parent's plugin even when it takes no text from it, so
  the engine refuses it alone or out of order. Keep PfP and Expansion
  Delay optional.
- D2. A mod layer may build on a mod layer whose English mod its own
  English mod masters. This lifts plan/261104-1048/D10. Derive each
  child's inputs from one ordered ancestry. Each ancestor, core or mod,
  gives the same things: its English files, its winning Spanish records
  with their English partners, INFO identities, splits and order, and
  its registries, terms, cell names and placed references. No reader
  asks which kind of parent it has. Checks and build freshness use the
  same ancestry. Validate the English parent edge against the child's
  actual header. A child loads after every layer an ancestor loads
  after. Keep that order separate from masters. The chain work also
  lets an `in_parent` rider sit on a mod-layer parent (D13) and lets
  `after` name a mod layer of another parent (D14); the layout refuses
  both today (`tools/layout.py#Tree`).
- D3. Keep Spanish topic IDs (Q6). Reuse one-level INFO placement,
  script rewriting and source-local English ID deletion (E6). Carry
  those rules through D2. For a topic core splits, a paired line keeps
  its pair. The layer records one destination for each split topic it
  writes under, with the English evidence. A line or call may record
  another. The build refuses a use with no record and a record no use
  needs. It never chooses the first registry row. The split must still
  satisfy DEC-0176 on the whole set. Journal, Greeting, Persuasion and
  Voice keep their engine IDs.
- D4. The remover gets no layer. It writes no dialogue, and Mainland's
  cell companion covers both of its names (E8). PO6 proves it. If PO6
  fails, the remover gets a rider layer and RI4 falls. Support official
  Firemoth with the remover and its Spanish rider. Leave the official
  plugin and rider off in the normal TR install.
- D5. Check TR with core alone and with the recommended PfP and Expansion
  Delay layers. Keep Rebirth outside this set. This slice needs no
  general install-set manager.
- D6. Translate a repeated object name once per English name and record
  type. A name takes, in order: its record's reviewed entry, which needs
  a note; its layer's row; an ancestor mod layer's row; the one Spanish
  every core record of that type and English name shows. A name with
  none of these, or with two core renderings, needs a row. Keep lines
  and book bodies per record.
- D7. Settle names, terms, cells and topic IDs across the chain before
  writing prose that uses them. Check shared cell parts before the first
  cell pass. Record justified differences in kind (DEC-0631).
- D8. Use reviewed batch runs as in docs/DEVELOPMENT.md#a-batch-run.
  Opus writes and verifies prose. Keep each quest's journal, name and
  related lines together. Assign shared lines once. Group remaining
  dialogue by topic and preserve whole books. Prove extraction and apply
  cover each selected field once, including shared quest lines. Sweep
  each prose run for player-sex agreement.
- D9. Review changed master text against its previous English and
  Spanish. Share the word diff with plan/261113-1846/D7 if available.
- D10. Judge errata on the winning English chain for each layer. Carry
  or yield each affected record by the existing errata rules.
- D11. Ship Spanish for the TamrielData and TamrielRebuilt Lua contexts
  in their respective folders. Check keys and substitutions against the
  English assets from the pinned downloads. The pin covers only the
  plugin today (`tools/mods/source.py#load` hashes that one file), so
  every English file a layer translates beyond it, such as an
  `l10n/*/en.yaml`, joins the pin, and a mismatch fails the build as a
  plugin mismatch does. TR 26.11.19 changed only such files (F17), so a
  plugin-only pin would have missed the whole release. Prove locale lookup in
  OpenMW (research/3 H2 and T2). Account for displayed text outside
  those catalogs before declaring coverage.
- D12. Before replacing a pin, compare against the outgoing English.
  Report added, changed and removed strings. Show old English, Spanish
  and new English for changes. Carry a moved entry only after reviewing
  its identity and context. A shared string alone cannot identify a move.
- D13. Start all three layers as drafts. Release TD and Mainland together
  when complete and the owner asks. Give each a separate optional Nexus
  file. Ship Factions in Mainland's folder, switched off. Exclude all
  three from the bundle and its configuration. Ship the Lua check in
  TD's folder (Q8) and enable it through the documented install.
- D14. The overlays load in the order of their English files: PfP, TD,
  Mainland, Factions, then Expansion Delay (E15). The layers declare
  that order. `layer-clash` judges every record two layers of the set
  write. Each release folder's notes and paste block give that order.
  Q7 decides how a player with Expansion Delay gets it.
- D15. A full release ships every non-draft layer and the bundle, and
  names each draft it skipped. A release that names a draft refuses
  (Q9). The TR drafts stay on master while they are translated.

## Invariants

- I1. Each shipped overlay names its English plugin and required Spanish
  ancestry as masters. Each size matches the file the player installs.
  No optional sibling becomes a required master.
- I2. The English chain owns game logic and world records. Translation
  preserves winning values, deletions and order, apart from documented
  project transformations and approved deviations (DEC-0612).
- I3. Every surviving English INFO has its intended Spanish counterpart
  under the right topic, including approved splits. Deleted lines stay
  deleted. No obsolete English topic survives the supported load orders.
- I4. Each rewritten topic argument selects the intended live topic.
- I5. Repeated names follow D6.
- I6. A shared English cell part has a consistent Spanish rendering
  across the chain, except for declared differences in kind.
- I7. Existing installations without TR keep their previous outputs.
- I8. Where two layers of the TR set write one record, the documented
  order leaves the record the English order leaves (D14).

## Proof obligations

- PO1. Build and pack a three-level mod chain from clean inputs. Include
  an ancestor-only name, new topic, paired INFO, placed reference and a
  child that inherits no text. Inspect packed masters and sizes. Refuse
  a missing English parent edge. Edit an ancestor translation and rebuild
  the leaf through its normal entry point. Its output must reflect the
  edit. Exercise a TD-only installation as well. (I1)
- PO2. Replay the supported overlay order with English files anywhere
  after their masters and before their overlays. Include Mainland before
  and after core, and between TD's English and Spanish files. Compare
  the resulting winning records, dialogue order and deletions with the
  intended chain. Reuse the master filter in
  `tools/checks/load_order.py#places`. The combined check currently
  collects siblings through `tools/checks/load_order.py#combined`.
  (I2, I3)
- PO3. Exercise a repeated name, each source of D6's order, a justified
  exception, two core renderings of one name and an unused row. Check
  the names in generated records. (I5)
- PO4. Extend the existing erased-topic and learnability checks. Exercise
  a core rename, a TD rename and a Mainland-only rename in the Factions
  chain. Keep an unrelated live topic and its lines intact. Catch an INFO
  lost or moved to the wrong live topic. Cover AddTopic of a plain and
  of a split topic in both Script and INFO results, with the E6 records.
  A wrong but live destination must fail. So must a split-topic use with
  no recorded destination, a stale record, and a speaker who answers
  both halves of a split. (I3, I4)
- PO5. Reject an inconsistent cell part across two layers. Accept a
  justified difference. Verify the effective name on the shipped chain.
  (I6)
- PO6. Replay TR alone, then TR with Siege, its Spanish rider and the
  remover in the documented order. Check both cell names in the game
  and confirm the remover's world and script changes still win.
- PO7. Require passing layer checks and the release checks for the TR set,
  including load-order, layer-clash, merge-order and errata. Require
  zero findings under live-layer rules. A draft status cannot prove this
  (see `tools/checks/runner.py#is_draft`). Verify the
  two release folders, their config blocks and the Factions switch.
  Check bundle files and config with the completed layers present.
  Exclude English plugins from all Spanish packages.
- PO8. On each draft inventory refusals by kind and reason and record
  errata outcomes. Read every yielded record. Reconcile names, cells,
  topics, lines, scripts, books and remaining shown fields against their
  respective sources. Require zero unexplained omissions at completion.
- PO9. Measure the same build and check commands on the same inputs
  before and after tooling changes. Record machine, cache state and
  elapsed time. Measure draft TR cost separately. A draft that slows
  the checks of the other layers does not land until that is fixed.
  - Result (2026-12-12, after C25). Apple M1 Pro, 10 cores, 32 GiB.
    The machine was not idle: another job's game took 100 to 180% CPU
    at times, and fseventsd about 100% throughout; one-minute load was
    5 to 22 at run starts. Each figure is the median of the runs, with
    the range. "Cold build" starts with no `tmp/` or `out/`, layers in
    tree order, so each mod builds on a warm parent; "cold checks"
    starts with every `tmp/*/checks-cache` removed and the builds warm.
    The operating system's file cache stayed warm throughout.
  - `just build`, two runs each, cold then warm: core 17.6 s
    (15.8 to 19.4) and 6.5 (6.0 to 7.0); each bundle mod 13 to 17 s
    and 2.5 to 3.0, the first of them 23.4 as it aligns core; TD 18.9
    (18.5 to 19.2) and 2.9 (2.6 to 3.2); Mainland 72.7 (72.5 to 72.8)
    and 4.0 (3.7 to 4.3); Factions 40.2 (37.4 to 42.9) and 5.5 (5.0 to
    6.0). TD, Mainland and Factions in a row from clean, 132 s, against
    C7's 134 s.
  - `just check-quick tamriel-data`: cold 658.6 s (657.9 to 659.3, two
    runs), warm 318.3 (304.8 to 329.7, four). C7 had 437 s with core's
    results warm and 937 s cold. Its warm floor is the linkmap jobs:
    Factions' `linkmap` 142 to 154 s, Mainland's `linkmap-learnable`
    134 to 148.
  - `just precommit`: cold 523.7 s with no TR `below.json` yet (below)
    and 304.6 after a TD run wrote them; warm 190.9 (162.8 to 212.8, four, each
    after a TD run). C7 had 128 to 131 s. The rise is not TR's: with
    the three TR layers removed from the tree, warm is 190.1 (163.1 to
    217.1, two). Its floor is the 66 jobs that rerun in every warm run,
    each bundle mod's `linkmap`,
    `linkmap-learnable` and `phrase-forms` among them: they read core's
    joined plugins (`tmp/core/<plugin>.json`), which `build` rewrites in
    every run (`tools/build/outputs.py#plugins`), without waiting for it
    (`tools/checks/runner.py#after_of`); `phrase-forms` reads
    `aligned.tsv` from `BESIDE_ALIGN`.
  - TR's cost to core: core's `linkmap` reads each TR layer's game from
    its `below.json` (TOOL-0794) and computes it in process when that
    file cannot vouch. It cannot after any change to what TD's run
    read: a core record, a tool, the justfile. Then core's `linkmap`
    takes 229 to 251 s (four runs), against 16 to 19 s with fresh TR
    files and 29 to 34 s with no TR layers, and it is the run's
    critical path. Interleaved, warm, the files stale: precommit 345.3 s
    (332.0 to 358.5) with TR against 190.1 without. So TR slows core's
    checks by about 155 s after any commit that touches what TD reads,
    which is most commits.
  - Fix (2026-12-12). Core's run writes the three TR games itself, one
    `linkmap-below` job each, all at once, and its `linkmap` reads their
    files (TOOL-0836). Core's build waits for `align`, every other check
    for both, a mod layer's for core's build too, and `phrase-forms` for
    every `mod-source` (TOOL-0837). The English voice cache keys each
    dump by its resolved path, and a mod's `voice-text` waits for core's
    `box-says` (TOOL-0838). Measured on this machine, interleaved, master
    (f9694655) against the fix, two rounds of three cycles, each cycle a
    one-note edit of a core line, then a precommit on each tree
    ("changed"), then another with nothing changed ("warm"); one-minute
    load 3.4 to 8.5 at each start but one (22.9):

    | precommit | master | fix |
    |---|---|---|
    | changed | 318.1 s (286.8 to 350.2) | 232.5 s (187.5 to 260.1) |
    | warm | 276.6 s (269.4 to 307.5) | 31.4 s (29.9 to 36.6) |

    Core's `linkmap` takes 15 to 21 s in a changed run, against 197 to
    237 s on master. The TR-games jobs (about 92 to 169 s each) are now
    a changed run's critical path. Jobs that ran in a warm run: 34 to 35
    on master, every bundle mod's `linkmap`, `linkmap-learnable` and
    core's `linkmap` among them ("read tmp/core/Bloodmoon (es).json, which
    build writes", "changed while the check ran"); 8 with the fix: `build`
    and `align`, whose entries the changed run could not store, the three
    TR-games jobs, core's `linkmap` (it keys on the stat of
    `tmp/core/aligned.ids.tsv`, which `align` rewrites), and `digest` and
    `cites`, which fail on the new entries' placeholder numbers. A second
    run with nothing changed ran only those two, in 13.7 s. Done.
- PO10. Load the packaged files in OpenMW in both orders of PO2, with
  and without Factions. Compare the surviving dialogue against its
  English source and expected Spanish mapping. Exercise both Lua
  contexts with Spanish preferred, including substitutions. Trigger
  the version guard with a mismatched marker and verify the warning
  names the pin. Use a marker the shipped overlay cannot mask. Matching
  markers must leave play uninterrupted.
- PO11. In game, verify a town and interior, a renamed master topic and
  the topic its TR line teaches, a quest name and journal, a TD item,
  spell effect and book, and a Factions quest line. Record the cells
  and actions that reproduce each observation.
- PO12. Compare existing generated records, packed plugins, errata and
  release-folder contents on the same pins across each tooling change.
  (I7)
- PO13. Exercise re-pinning with a changed literal, an addition, a
  removal, a unique move and two identical strings on different records.
  Keep the old evidence available through review. No ambiguous move
  may automatically acquire another record's Spanish.
- PO14. Compare spoken links against English for every line the set
  ships, including links a new Spanish ID creates in existing core
  lines. Reject dead targets, conflicting IDs, unsafe prefixes and
  links with no intended responding speaker, at batch apply and in the
  built set (TODO.md, DEC-0173, DEC-0075, DEC-0076).
- PO15. Replay the set with PfP and Expansion Delay in the order of D14
  and in the order a paste after the bundle gives. The E15 records must
  end as the English order leaves them in the first, and the second
  must fail or be ruled out by Q7's answer. Every record two layers of
  the set write has a `layer-clash` verdict. (I8)
- PO16. A full release with a draft in the tree ships the other layers
  and the bundle and names the skipped draft. A release that names the
  draft refuses. (D15)

## Delivery order

1. Record the PO9 baseline. Prove the ancestry and split-topic cases on
   small fixtures. Build the three pinned drafts and inventory their
   refusals (PO8). The split between the bundle's set and the TR set
   (D5, D13) and the release rule of D15 land with or before the
   drafts: core's own gates and a full release read every mod layer,
   drafts included (`tools/layout.py#Tree.mods`,
   `tools/layout.py#Tree.released`).
2. Put the term, topic, link and cell checks in the batch path before
   their first runs. Complete names and topic registries from TD through
   Factions. Verify that the glossary sees ancestor terms in child text.
3. Review changed master records. Translate quests, remaining dialogue,
   script literals and books in reviewed units. Check each pass on its
   own fields. Run full mod coverage after the books and remaining fields.
4. Prove both Lua contexts and the version warning from the installed
   folders. Verify release contents, replay and in-game behavior before
   retiring the drafts. Prepare the Nexus TR section and versioned notes.

## Owner decisions

- Q1. Selected (owner, 2026-11-26): B, the Lua version check.
- Q2. Selected (owner, 2026-11-26): the TR layers stay out of the bundle.
- Q3. Selected (owner, 2026-11-26): build the cell-part gate before the cell pass.
- Q4. Selected (owner, 2026-11-26): release both layers together, each complete.
- Q5. Selected (owner, 2026-11-26): optional files on the tes3-es page.
- Q6. Selected (owner, 2026-11-26): proceed with Spanish topic ids; TR does not wait on D10.
- Q7. How a player with Expansion Delay gets D14's order. Q2 has
  each TR block pasted after the bundle's block, which loads TD's
  overlay after Expansion Delay's (E15). Recommendation: TD's notes
  tell that player to move the Expansion Delay line below the TR lines,
  and the Lua check of Q1 warns while the order is wrong. Worst case: a
  player who skips both gets TD's filters on 4 Solstheim rumor lines.
  Rejected: an accepted risk with no warning, which leaves a silent
  logic change; commented TR lines inside the bundle's block, which
  ties each bundle release to the TR zips and has the player paste it
  again.
  Selected (owner, 2026-11-26): the note and the Lua warning.
- Q8. What else the Lua check of Q1 covers. Q1 names the TR
  version alone. Recommendation: the check ships in TD's folder, guards
  TD's pin as it does Mainland's, and warns when an English file of the
  set loads without its Spanish plugin. That turns AR2 and AR5 from a
  note into a warning. Worst case: a false warning on a renamed file,
  which the player can dismiss. Rejected: notes alone for TD's version
  and for a missing partner, which leaves both failures silent.
  Selected (owner, 2026-11-26): widen the check as recommended.
- Q9. How releases work while the TR layers are drafts. A full release
  refuses when any layer is a draft, and only a full release stages the
  bundle (`tools/build/release.py#main`). Recommendation: a full
  release ships every non-draft layer and the bundle and lists the
  drafts it skipped; a release that names a draft still refuses. Worst
  case: a player misses that TR is not yet released, which the skipped
  list states. Rejected: no full or bundle release until TR leaves
  draft, which freezes the shipped set for months; TR on a long-lived
  branch, which drifts from master's tools and core text.
  Selected (owner, 2026-11-26): skip drafts, list them.

## Out of scope

- OOS1. Spanish voice recording. Keep English mod audio with Spanish text.
- OOS2. Other projects that consume TD.
- OOS3. Vanilla engine and MWSE localization.
- OOS4. TR development plugins and TRMusic.
- OOS5. Translating text embedded in book art. FU1 inventories it.
- OOS6. Writing the player's load order. Document the tested order.

## Accepted risks

- AR1. A hotfix that leaves the guard's markers intact can pass silently.
  The exact supported pin belongs in the notes and paste block.
- AR2. Loading English TR with TD Spanish alone can lose renamed-topic
  lines. The notes require Mainland Spanish whenever English TR is active.
- AR3. Exact matches with core cover little of the prose (research/3/F16).
- AR4. F16 estimates workload. Draft reports and installed coverage
  determine completion.
- AR5. English Factions with its Spanish rider left off brings back 11
  English topics with 128 lines (E4). The notes say to switch the rider
  on with the English file, as core's riders do.

## Rejected ideas

- RI1. A single TD and TR layer would prevent standalone TD use.
- RI2. A sibling donor would leave the Spanish parent dependency implicit.
- RI3. Waiting for research/3/D10 would delay this work despite Q6.
- RI4. A remover layer would duplicate the names PO6 checks.
- RI5. Folding Factions into Mainland would require the optional add-on.
- RI6. Independent entries for every repeated name allow accidental drift.
- RI7. Choosing a split topic's destination at each use from context
  alone leaves 283 unrecorded judgments nobody can check (E6, D3).
- RI8. Rewriting AddTopic of a split topic to add every Spanish ID.
  DEC-0176 already makes each half reachable by its own lines.

## Not established

- The TR version label. E1's three labels disagree.
- E9 and E14. Their scratch scripts were not kept, and nobody reran them.
- The Spanish destination of each split-topic use. E6 gives the
  evidence for "negocio". The names pass records the rows.
- The locale OpenMW picks for a mod's Lua context (research/3 T2).
- Whether a `.cel` row shows on the remover's two cells in game (PO6).
- Which marker of a TR version the overlay cannot mask (PO10).

## Implementation discretion

How a layer declares the chain, the name rows and a split topic's
destination. Where each new check lives. The unit sizes of D8. Where
D12 keeps the outgoing English. The guard's markers. Layer IDs and
release folder names may change before the first draft.

## Follow-ups

- FU1. Read TD's book art and identify images that contain English words.
- FU2. Capture a TR Nexus screenshot once the layers ship.
- FU3. `player-sex` on a chain counts only the translation layer's
  accepted pairs and the layer's own splits: a line a mod ancestor splits
  (its `overrides.tsv` `split` rows or donors) is no pair in the child
  (`tools/checks/player_sex.py#mod_pairs`).
- FU4. `player-sex-scan`'s donor verdicts match donors only against the
  translation plugins' folders, so a donor in a mod ancestor's plugin gives
  none (`tools/checks/player_sex_scan.py#donor_verdict`).
- FU5. `twins` pairs literals from the English masters' scripts alone, not
  a mod ancestor's (`tools/checks/twin_drift.py#literal_pairs`).
- [x] FU6. `layer-clash` still refuses an earlier mod layer of another parent
  outside the chain (pfp on core before tr on td); C12's cross-parent
  order should settle it before C7's drafts come after pfp in tree order
  (`tools/checks/layer_clash.py#clashes`). Done in C12: each other layer
  gets maps of its own parent, shared among the layers of that parent.
- FU7. A mod ancestor's errata is no master of its child's errata, so a
  player who loads TD's errata after TR's undoes what TR's re-carries;
  only the paste block's order prevents it, and `load-order` places the
  erratas but never moves an ancestor's after the child's
  (`tools/checks/load_order.py#errata_replays`).
- FU8. `just precommit` runs core's set alone, so since C5 a core change
  that breaks a TR draft's build or check shows only in `just check
  tamriel-data`. Decide, once C7's drafts land, whether precommit also runs
  each head's set, weighed against PO9 (`tools/checks/runner.py#commands_for`).
- [x] FU9. Nothing builds or judges the errata of a set outside the bundle's:
  `errata-build`, `errata-base`, `audience` and the erratas' builds in
  `script-compile` and `merge-order` run only in core's run, which now reads
  the bundle's set (`tools/build/errata.py#build`,
  `tools/checks/runner.py#layer_commands`). The head's run needs them for
  TR before C24's release folders; C24 owns it (its sub-bullet). Done in
  C24 (TOOL-0776).
- FU10. `audience` builds a mod layer's install as the layers it loads
  after plus itself, so a layer on a mod parent (Mainland on TD) is heard
  without its ancestors' plugins (`tools/checks/audience.py#builds_of`,
  `tools/checks/audience.py#Hearing`). It predates C5; it matters from
  C7's drafts on. Since C12 the chain is what the layer loads after, then
  the layer (Mainland's is PfP, Mainland), still without its ancestors;
  `tools/checks/load_order.py#combined` shows how to place them.
- [x] FU11. `tools/checks/inspector.py#run` drops danmw-inspect's merge warnings
  on a clean exit, so no check log shows them; decide whether a check
  should print or gate them. Done: the owner chose print, never gate
  (2026-11-26); the door copies them to each check's stderr log (TOOL-0583).
- [x] FU12. `batch-apply` writes an object name as an own entry on its record
  (`tools/mods/batch.py`), so C14's names pass would give each record its
  own entry; it needs extract and apply to write one `names` row per
  English name and kind. Done (TOOL-0659): a name the shared sources decide
  is one `names` item with all its records, and apply writes the row.
  - The item holds the records that reach the lookup now
    (`Resolved.shared`). So the row it writes always has a taker, and
    FU14's case cannot arise from it: a record that a refusal stopped
    before its name lookup is not among them, and is not counted. Apply
    refuses an answer whose `own` entries cover every record, since that
    row would have no taker. A record with a stale own entry stays an item
    of its own: its entry comes before the row. FU13's prune could delete
    such an entry once its row exists. FU15 and FU16 concern cells, not
    object names. A record whose partner lookup fails for another reason
    (`tools/mods/generate.py#Texts.spanish`, `raise failed`) is in neither
    `records` nor `others`. It takes the row unseen once that refusal is
    fixed. A batch can add or restate an own entry through `own`, but not
    remove one: a noted entry stays among `others`, and `prune` keeps it.
    Only a store edit returns that record to the row.
  - On real data, `tamriel-data`'s 13,156 name strings that need Spanish
    became 8,219 items (containers 2,026 to 478). Its 4,718 container
    names that take core's rendering became 51 items. The largest item
    is `Book:<Placeholder>`, with 394 records in 138 KB. A dry run of
    hand-written answers gave two rows, one own entry and one no-op
    (`Crate`, core's "Caja"). An unnoted departure from core's "Cofre"
    failed, and so did an own entry on every record.
- FU13. `prune` leaves an own entry on a name that says what its shared
  source says (pfp has 178, firemoth 8): D6 translates a name once, so it
  could delete them (`tools/mods/generate.py#prune`).
- FU14. A row counts as taken only when a build lookup reaches it, so in a
  draft a record stopped earlier by another refusal (a partner lookup that
  fails for a reason other than a missing partner) leaves its row looking
  unused, which stops the draft (`tools/mods/names.py#Names.table_problems`).
  A static scan of the source, as C4's `split_topics.uses`, would not.
- FU15. `cell-names`' `key` rule on a mod on a mod reads the masters alone,
  so a Mainland row could key a name TD's English gives, which then shows
  only with Mainland loaded; the three today are "Shipal-Shin Region",
  `T_ScriptHolder` and `T_Test_TR` (`tools/tree/cell_names.py#mod_main`).
  The part rule already gives those cells to TD.
- FU16. The part rule skips a cell whose Spanish splits into another number
  of parts (core has 124, DEC-0236's "<Nombre>, Ruinas"), so a C15 row that
  restructures a name so escapes it; the gate's log counts them
  (`tools/tree/cell_parts.py#judge`).
- FU17. Done (TOOL-0666): a mod layer's `lint` and batch dry run hold its
  names to their lists' pixels (`tools/mods/widths.py`). The lint reads the
  chain's dumps only when a list shows one of the layer's own names, so
  Mainland's 635 MB dump costs its `lint` once Mainland has names of its
  own; FU19's slim extract beside the pin would serve both.
- [x] FU18. A mod layer's `lint` reads no l10n catalog: `tools/terms/glossary.py#l10n_rows`
  pairs a key with OpenMW's English, not the mod's `en.yaml`. C22's TD and
  TR catalogs need their own English there. Done in C22 (TOOL-0774): a mod
  layer's rows pair each key with its pinned `en.yaml`.
- FU19. Once a TR layer defines its first own term (C14),
  `tools/terms/glossary.py#mod_masters` reads its whole English dump for
  absent forms on every cold `lint`: 8.05 s on Mainland's 635 MB dump
  (`master_texts`, 12,585 texts, this machine, 2026-11-26). C14 should
  measure that against PO9 and, if it matters, keep the dump's cell names,
  topic ids and scripts beside the pin.
- FU20. A mod layer's `linkmap-learnable` and `link-oracle` each load the same
  game `linkmap check` loads (`tools/links/linkmap.py#mod_game`), about 6 s
  on a mod with dialogue and 40 s on Mainland; neither skips a mod whose pin
  holds no Dialogue record, as `mod_check` now does.
- FU21. A check that no topic stands right after "¿" or "¡", in any layer.
  OpenMW starts a link only after one of
  `tools/tree/protect.py#LINK_SEPARATORS`, and neither mark is one, so a
  name the Spanish opens a question or an exclamation with never links.
  C11 met it in masterindex: core's lines 147528851240478515 and
  2350313426131210090 ("pequeño secreto") open "¿Falasmaryon, la vieja
  fortaleza dunmer...?", and the topic master_index.esp adds cannot link
  there, so the layer holds two `en-drop` rows. The check should name each
  such line and topic, so a writer moves the name or the layer keeps an
  en-* row knowingly; `check` reports these only as not-carried or
  unreachable, without the cause.
- [x] FU22. PO15's `layer-clash` verdicts: the TR set's 20 clashes (C12's
  note) have no `clash-keep` row. Write them once the drafts ship every
  record E15 counts, before C25 takes the layers out of draft.
- [x] FU23. Moving the late layers after the set reorders them against the
  bundle layers after them in tree order: in a TR install Expansion Delay
  loads after firemoth, lefemmarmor and masterindex, which the bundle's
  `layer-clash` judges the other way, and no run judges those pairs
  (`tools/layout.py#Tree.installed`). They share no record today. Either
  the set sits at Expansion Delay's place in tree order (the late layers a
  tree-order suffix), which rewords Q7's note, or the head's run judges
  those pairs. Resolved by C26: the bundle's own order was wrong too, and
  the head's run judges every pair the TR install reverses.
- FU24. `tools/layout.py#Tree.loads_after` returns tree order, and the
  audience check builds each layer's chain and view from it
  (`tools/checks/audience.py#builds_of`), while
  `tools/checks/load_order.py#combined` sorts the same layers by
  `Tree.installed`. The two differ only for a rider that loads after a
  rider and a layer that sorts after it; none exists today. Sort
  `loads_after` by the install's order, or have audience sort as
  `combined` does.
- FU25. No test replays a whole install with two layers that write one
  record differently and shows the record ends as the later layer's in
  each install (`load-order`'s `errata_replays` or `set_answers` on
  `tests/test_mod_sets.py`'s rider `ad` and `ed`); C26's tests prove it
  through `layer-clash`'s pins alone.
- FU26. C26 tells a zip player to put the riders below Expansion Delay's
  lines, while the TR install the checks judge loads them before TD's
  (`tools/layout.py#Tree.installed`). TD's notes (C24) must say the riders
  stay above the TR block and Expansion Delay's line moves below it. C24's
  notes say so.
- [x] FU27. `units` counts a `names` item as one of its 40 per chunk, however
  many records it holds, so a chunk with a few large names can outgrow a
  writer's context: TD's `Book:<Placeholder>` alone holds 394 records in
  138 KB (FU12's note). Weigh chunks by records, or show the context of
  only some records of a large name, before C14's run
  (`tools/mods/strings.py#units`). Done (TOOL-0660): a mod layer's chunk
  stops at a byte budget as well as its item count, and an item over it
  is a chunk alone, whole. TD's names went from 206 chunks (largest
  268 KB) to 210 (largest 181 KB, `<Placeholder>` alone), Mainland's from
  361 (256 KB) to 362 (145 KB).
- FU28. The TR erratas have no keep file of their own: the head's run reads
  core's `errata-keep` and judges no row stale (C24). A row only a TR
  layer needs (a fix a TR record cannot hold) would pass TR's build and
  fail core's next one as stale. Give the set's head a keep file of its
  own, judged stale in its run, when the first such row appears
  (`tools/build/errata.py#erratas`). Found by Codex's review of C24.
- FU29. In a merged mod game the NPC records load after the dialogue, so
  `tools/links/topic_graph.py#scan_spanish_files` tests a class-only
  earlier INFO with `covers` before the named NPC exists. Its final pass
  should recheck `covers` for every opener, not only a later file's
  (TOOL-0771 review).
- FU30. That scan reads INFOs in file order, but OpenMW orders them by
  `prev_id` (infoorder.hpp#InfoOrder::insertInfo), so a file whose order
  differs from its prev chain can miss a shadowing INFO (TOOL-0771 review).
- FU31. `FactionRankDifference` with a player rank floor, or with
  `SameFaction` 0, can still prove an impossible speaker in
  `tools/links/topic_collisions.py#Actors.can_say`. A fix needs a model of
  each actor's rank (TOOL-0771 review).
- FU32. Pending the owner's answer. A script can ForceGreeting another
  actor while the window is open, and OpenMW redraws the history with the
  new actor's topics; the link cleanup ignores this (95592a0c's body gives
  the counts). The narrow fix counts only the actors a script force-greets
  in the same window; build it only if a playtest shows a real case.
- FU33. `just digest` misses a DEC and TOOL number collision (a TOOL
  entry once took 0769, DEC-0769's number). Sharpen
  `tools/checks/digest_check.py` to refuse a number both logs use.

## Commit progress

- [x] C1. feat(mods): build and pack a mod layer on a mod layer
- [x] C2. feat(checks): check a mod-layer chain along its ancestry
- [x] C3. feat(errata): build a mod layer's errata on its English chain
- [x] C4. feat(mods): record and enforce split-topic destinations
- [x] C5. feat(mods): keep the TR set out of the bundle's set and checks
- [x] C6. feat(release): a full release skips drafts and names them
- [x] C7. feat(mods): add the Tamriel_Data, Mainland and Factions drafts
- [x] C8. feat(mods): translate a repeated name once per name and type
- [x] C9. feat(cells): gate shared cell parts across a layer chain
- [x] C10. feat(checks): lint mod layers against the ancestor glossary
- [x] C11. feat(links): check the set's spoken links against English
- [x] C12. feat(mods): load the TR overlays between PfP and Expansion Delay
  - Also runs C4's DEC-0176 gate (`tools/mods/split_topics.py#answer_problems`)
    over the whole TR set with PfP and Expansion Delay (D3): C4 reads one
    layer's chain, so PfP and Mainland could together let one NPC answer
    both halves of a split while each passes alone.
- [x] C13. feat(mods): re-pin against the outgoing English
- [x] C14. Names, terms and topic registries settled from TD to Factions
  - Batch run (docs/DEVELOPMENT.md#a-batch-run): brief commit first, then one `just run finish --apply` commit per run, each ending in its `RUN-A###` token.
- [x] C15. Cell names settled across the chain
  - Batch run (docs/DEVELOPMENT.md#a-batch-run): brief commit first, then one `just run finish --apply` commit per run, each ending in its `RUN-A###` token.
- [x] C16. Changed master records reviewed
  - Batch run (docs/DEVELOPMENT.md#a-batch-run): brief commit first, then one `just run finish --apply` commit per run, each ending in its `RUN-A###` token.
- [x] C17. Quests translated with their journals, names and lines
  - Batch run (docs/DEVELOPMENT.md#a-batch-run): brief commit first, then one `just run finish --apply` commit per run, each ending in its `RUN-A###` token.
- [x] C18. Remaining dialogue translated by topic
  - Batch run (docs/DEVELOPMENT.md#a-batch-run): brief commit first, then one `just run finish --apply` commit per run, each ending in its `RUN-A###` token.
- [x] C19. Script literals translated
  - Batch run (docs/DEVELOPMENT.md#a-batch-run): brief commit first, then one `just run finish --apply` commit per run, each ending in its `RUN-A###` token.
- [x] C20. Books translated whole
  - Batch run (docs/DEVELOPMENT.md#a-batch-run): brief commit first, then one `just run finish --apply` commit per run, each ending in its `RUN-A###` token.
- [x] C21. Remaining fields translated; full mod coverage passes
  - Batch run (docs/DEVELOPMENT.md#a-batch-run): brief commit first, then one `just run finish --apply` commit per run, each ending in its `RUN-A###` token.
- [x] C22. feat(mods): ship Spanish TamrielData and TamrielRebuilt Lua catalogs
- [x] C23. feat(mods): warn in game on a wrong TR pin, partner or order
- [x] C24. feat(release): release folders for Tamriel_Data and Mainland
  - Also gives the TR head's run the errata build and the checks that
    judge it (FU9): since C5 core's run builds and judges the bundle's set's
    erratas alone, so a TR zip would ship none.
- [x] C25. feat(mods): the three TR layers leave draft
  - PO6, PO9, PO10 and PO11 stay open as release gates of
    `docs/plans/impl/261210-2200-core-markup-links.md`'s C11 (owner,
    2026-12-12).
- [x] C26. fix(layout): judge each install in the order its player loads it

## Implementation notes

- C1. A mod ancestor gives the maps two views of its Spanish: its built
  records, walked for its lines and their sex copies (`parent_plugins`),
  and its shipped plugin, merged after the English files
  (`parent_files`). The shipped plugin restates each line twice, which
  breaks the walk's prev_id chains, so `Maps.clip_owners` now walks
  `parent_plugins` too. The dialogue walk reads every file, not only a
  plugin folder's `_Dialogue` files: core's other files hold 13,192
  records, and the whole walk takes 0.19 s on expansion-delay.
- C1. Freshness stays one chain per layer: `record.check` holds a product
  stale while its mod parent's same product is, and `just build` and the
  voice tools' rebuild build a stale mod parent first, in its own chain.
  Folding the parent's steps into the child's chain was rejected: the
  child's seal would see the parent's fresh records as changed during the
  chain unless it also took the parent's traces.
- C1. The header masters every mod ancestor's plugin, not only the
  parent's (I1, "required Spanish ancestry"); core's plugins stay masters
  only when a record comes from them. The English parent edge is checked
  against the parent alone.
- C1. PO9, warm caches, this machine (`python3 -m tools.mods.generate
  build`): pfp 5.21 s before, 5.77 s and 4.17 s after; expansion-delay
  2.76 s before, 2.84 s and 3.01 s after. The spread is run-to-run noise.
- C1. Left to C2: the check runner plans one rebuild chain from
  `tools/voice/rebuild.py#steps` (`tools/checks/runner.py#Rebuild`), which
  would put a mod parent's records and its child's in one chain. Left to
  C12 and C24: D2's rider on a mod parent, `after` across parents and a
  child loading after what an ancestor loads after; the layout still
  refuses the first two.
- C2. In a check run, a layer on a mod parent gets chains of its own, one
  for its records and one for its plugin file, with no parent step
  (`tools/voice/rebuild.py#steps` without `with_parents`). Each chain
  takes its start when its first job starts (`Rebuild.prepare` in
  `tools/checks/runner.py`), and its jobs wait for the parent's build and
  pack (`after_of`). The runner has one `align` job per run, so a child
  chain cannot run it again as the voice rebuild does; the child's record
  still holds core's alignment through its parent's
  (`tools/build/record.py#check`). Rejected: one start per depth, since
  two layers at one depth may sit on parents that finish at different
  times.
- C2. A mod layer's check order is the chain's: the masters, then each
  English mod from the nearest translation layer down, then the
  translation plugins, then each of those mod layers' Spanish plugins
  (`tools/checks/inspector.py#with_mods`,
  `tools/checks/merge_order.py#with_mod_files`). `layer-clash` skips a
  layer's ancestors, whose plugin its English mod changes.
- C3. A mod layer's errata judges the log on core and its English chain:
  each mod ancestor's overlay on its English mod, then its own
  (`tools/build/errata.py#mod_errata`). It carries only the groups its own
  overlay defines a half of; a record only an ancestor defines stays in
  the ancestor's errata. `errata-base` keys its scope on the layer's own
  overlay (`tools/checks/errata_base.py#in_scope`), not on "not core's".
  Both test scope by the core record a half is judged against, not the
  half's own id: a twin TD splits off a line core keeps whole and TR
  redefines alone is judged against core's male line, which core's errata
  carries (found in review).
- C3. The errata header masters each English mod and overlay of the chain,
  not a mod ancestor's errata: that one exists only when the ancestor
  carries a record, and `errata-base` derives masters from declarations
  alone (plan/261111-1730/PO4). FU7 records what that leaves open.
- C3. `load-order` replays a layer's whole mod chain, core's errata after
  core's plugins and each ancestor's after its overlay. The moved-errata
  replay of plan/261111-1730/I4 moves every earlier errata with core's,
  since a mod ancestor's errata masters core's and the engine refuses it
  before it.
- C3. PO12 on the real tree, whose mod layers all sit on core: the four
  erratas the build writes (core, pfp, ebqartifact, entertainers) are
  byte-identical before and after (`python3 -m tools.build.errata build`).
- C4. The destinations are rows of a new `split-topics` table
  (`tools/mods/split_topics.py`): topic, record (`*` or a source pin key),
  Spanish id and the English evidence as the note. A record row covers both
  a line's place and the AddTopic calls in its result. Rejected: rows in
  the layer's `topics.tsv`, which has no record column and names only new
  topics (`Maps.own_problems`); `overrides.tsv`, whose rows change logic and
  each name a DEV entry, where a destination is a translation choice.
- C4. "A record no use needs" comes from a static scan of the source
  (`split_topics.uses`), not from marking rows as lookups use them. So a
  record refused before its lookup, such as a script whose literals do not
  pair, does not make its row look stale. Faults in the table stop even a
  draft, as an override no record takes does.
- C4. A line the parent holds under one Spanish id keeps it even when the
  `*` row names the other; one held under both is refused. No new check
  reads the built plugin: `mod-coverage` regenerates it, so a line or an
  AddTopic left on the wrong but live half fails as a stale record
  (`current`) or a missing key (`records`).
- C4. The DEC-0176 gate (`answer_problems`) runs in every mod build, over
  every topic the parent splits, on the parent's merged state with the
  layer's lines and NPCs. It tests speaker id, sex, race, class, faction
  and rank and the Not- filters of those, and treats cell, Local and
  function filters as passing, so it errs toward a collision. On core with
  the real masters no NPC answers both halves of either split ("negocio" 122
  answerers, "asuntos" 1; "contratar guardias" 2, "reclutar guardias" 20),
  and the test costs 0.03 s once core's merged state is loaded. It reads
  one layer's chain; the whole set is C12's (see its entry).
- C4. PO12 on the real tree, which has no `split-topics` row: `just
  precommit` rebuilt every mod layer, and each one's built, shipped and
  strings files are byte-identical to the build before the change.
- C5. The head of a set declares `[mod] bundle = false`; every layer below
  it joins its set by ancestry (`tools/layout.py#Tree.head`, `members`,
  `below`). Rejected: a list of the bundle's layers in core's `layer.toml`,
  which each new mod layer would need a second edit for; a named `set` key,
  since the ancestry already says which set a layer is in.
- C5. A run holds its layer's set below it, a mod layer's as a
  translation layer's always did, so `just check tamriel-data` will check
  Mainland and Factions too; a full release runs core's set and each
  head's (`tools/build/release.py#main`). No layer of the real tree has a
  mod child in the bundle's set, so no run there changes.
- C5. The run's fingerprint names only the English sources its set reads
  (`tools/checks/runner.py#run_mods`), so re-pinning TR leaves core's stored
  results reusable. Kept tree-wide on purpose: topic renames, `just play`,
  voice-ui, the English-plugin-name guard, `@MOD_VERSION:<layer>@`, the
  Nexus example's English names, and core's receipt basis, since its
  `deviations`, `reasons`, `cites` and `doc-paths` read every layer (found
  in review).
- C5. Another set installs on the bundle's: a TR layer's `layer-clash`
  order, its whole-set replay and its audience view hold the bundle's
  layers and its own set (`tools/layout.py#Tree.installed`), as they held
  every mod layer before; the bundle's layers never see a TR one. Rejected:
  judging each set alone, which left TD's clashes with PfP and Expansion
  Delay judged nowhere, and `just ctx` showing no audience on a TR line
  (found in review). C12 still settles the order across sets (FU6).
- C5. PO12 on the real tree, which declares no `bundle = false`: `below`
  and `installed` of every layer are then every mod layer, so each check
  set, basis, errata, audience view and the bundle are what they were.
- C6. A layer on a draft is skipped too, not only a draft
  (`tools/layout.py#Tree.draft_of`): its plugin masters the draft's (C1),
  so its zip would not load alone. A release that names one refuses, as it
  does a draft. D15 names drafts alone; Mainland on a draft TD is the case.
- C6. A full release runs no check of a draft head's set, since nothing in
  it ships; a head that is no draft still runs its set, whose drafts gate
  nothing (TOOL-0481). The skip is one rule (`tools/build/release.py#unreleased`)
  that the bare form's layers, `units` (so `just publish` asks no row of a
  draft), the bundle and `stage` all read.
- C6. The `skipped` lines name every draft of the tree and every layer on
  one, an `in_parent` draft included, which `Tree.riders` already left out
  without a word.
- C7. A source sits at `references/mods/<layer id>/`
  (`tools/layout.py#Tree.source`); `just mod-fetch <layer> <download>`
  finds the plugin in the download and places its data folder there
  (`tools/mods/source.py#fetch_download`), and TR's download serves Mainland
  and Factions. The downloads here were already unpacked in place, so this
  checkout fetched each plugin by its path, which places the plugin alone.
- C7. The commit before C7 ("build(nix): move danmw to a rev that reads a
  SOUN with no FNAM") moves the danmw pin to a rev that reads one, as
  OpenMW does (`components/esm3/loadsoun.cpp#Sound::load`): the old one
  refused Tamriel_Data's `T_SndObj_Silence`, so `speaker-sex` crashed on all
  three layers. The new rev also prints the record merge's warnings to
  stderr; `tools/checks/inspector.py#run` reads stderr only on a failed
  exit, so they reach no check. Over each TR layer's whole load order
  `danmw-inspect locals` prints none.
- C7. PO8 first inventory (`tmp/<layer>/<plugin>.refused.tsv`), refusals by
  reason, store problems apart:
  - TD, 24,294 of 58,871: own Spanish needed, no core partner 23,833; new
    topic 456; format-only, unreviewed 2; split topic with no destination 1
    (`T_ScTest_TopicsTR3`); English differs from core's 1; header author
    does not fit 1. No store problem.
  - Mainland, 94,328 of 115,864: no core partner 54,284; new topic 39,736;
    split topic with no destination 276; the parent's lines on its clip do
    not fit its audience 27; English differs 3; the parent's lines on its
    Spanish clip say different things 1; header author does not fit 1. 97
    store problems, all "no order of the plugin's lines leaves the topic in
    the mod's English order mapped to the parent".
  - Factions, 196 of 246: no core partner 138; new topic 33; English
    differs 24; header author does not fit 1. 1 store problem, the same
    kind (`recados`).
  - Each header's author is over 32 bytes (48, 42, 42), so each layer needs
    a `[mod] author`, as pfp's has.
- C7. PO9, this machine: `just build tamriel-rebuilt-factions` from clean
  TR inputs takes 134 s (TD alone 23 s). `just check tamriel-data` takes
  437 s with core's results warm, 937 s after the danmw bump left every
  danmw check cold. `just precommit` took 128 s at the commit before and
  131 s with the drafts in the tree, before the bump, so the drafts do not
  slow core's checks; 203 s after it, with every danmw result cold.
- C8. The rows are the layer's `names` table (`tools/mods/names.py`):
  type, English name, Spanish and an optional note. The partner by id
  comes before every row, after the own entry: D6 lists no partner, and
  putting the shared sources first would rename records the parent
  already names. Patch for Purists takes 6 names from partners whose
  English core renders two ways, so the strict order would refuse them
  and stop its build (I7).
- C8. The kind is the record type, and of an Npc its sex
  (`Npc:female`, `Npc:male`). By type alone core renders 13 names two
  ways; 7 are NPC names split by sex ("Vampire": "Vampiro", "Vampiresa"),
  which one row per English name could not serve (GUIDELINES.md#names).
  By kind, 6 remain, all real splits ("Silver Staff").
- C8. "Its record's reviewed entry, which needs a note" is read as: an
  own entry on a name needs a `_note` only where it departs from the
  shared source, and two unnoted entries on one name must agree. 496 of
  the shipped layers' 505 own name entries have no note, so the strict
  reading would stop every shipped layer. A row likewise needs a note
  only to depart from an ancestor's row or core; one that repeats them,
  or that no record takes, is a fault even in a draft, as C4's rows are.
  A row counts as taken when a build lookup reaches it; an object reaches
  its name lookup unless it is DELETED, which shows no name. An unnoted
  entry is held to what its record would take without it: its partner's
  Spanish where their English is the same, else the shared source (found
  in review).
- C8. Core's renderings count the translation layer's records alone
  (`Maps.translation_states`): on Mainland, a TD own entry on a core
  record is no second core rendering. The text gates read each row once
  (`tools/mods/store.py#own_texts`, location `names:<kind>:<English>`).
- C8. PO12 on the real tree: the ten shipped mod layers generate the same
  built records, shipped records and strings report as before, with the
  entry rule muted for pfp. The entry rule found two pfp entries,
  `crate_01_empty_Float` and `crate_01_float_ebon`, saying "Caja flotante"
  where core's "Floating Crate" and pfp's other two said "Caja flotando".
  The owner ruled (2026-11-26) "flotante" everywhere, so this commit
  renames core's and pfp's floating crates and barrels to "Caja flotante"
  and "Barril flotante".
- C8. TD's refusals fall from 24,294 to 17,697: 6,654 names take core's
  one rendering, and 33 wait for a row because core renders the name two
  ways. PO9, this machine, warm: `Maps.core_names` takes 0.02 s on a layer
  whose parent is core and 0.21 s on Mainland, against runs of 5 to 33 s.
- C9. A part is a ", "-separated piece of a cell name, paired by position
  with the name the layer's whole chain shows for the cell: the nearest
  table's row, else the English (`tools/tree/cell_table.py#shown_names`), so
  a cell with no row is judged by its English (PO5's effective name). A cell
  whose Spanish splits into another number of parts is counted, not judged:
  core has 124 (DEC-0236 restructures). Rejected: judging words inside a
  part, which would pair "Nivel" with "Lower".
- C9. A cell belongs to the first layer of the chain whose English files
  name it, and a layer is judged on its own cells: a part they show two
  ways, or a way no ancestor shows while an ancestor shows that part. An
  ancestor's own split stays the ancestor's finding, so a child that
  follows either form passes. A difference in kind is a `cell-parts-keep`
  row (cell, part, pinned spanish, note). A kept form does not count for a
  child, which declares its own, and a row is stale unless its form
  differs from what the part shows unkept. Where a layer's rows keep every
  form, one needs no row: of the forms its ancestors show, the one most of
  its cells show; none if the ancestors show the part but none of its
  forms; else its own commonest (`tools/tree/cell_parts.py#settle`). Each ancestor's forms are worked out by that same rule, so a
  child is held to what the ancestors' own gates leave (all found in
  review). The
  rule runs inside `cell-names`, as kinds `part` and `stale`, so a draft
  gates nothing, and a mod layer with no table is now judged too.
- C9. On the real tree: core, every shipped mod layer, TD and Factions show
  no part problem (Firemoth and areaeffectarrows already take core's
  parts). Mainland shows 68 of the 69 parts it shares with core otherwise,
  all because it has no rows yet: "Lower Level" in 56 cells, "Cabin" 37,
  "Guard Tower" 23, "Inner Shrine" 14, "Dome" 10. E9 counted 72. Some will
  want a keep row, such as Mainland's "Arena" against core's "Coliseo".
- C9. PO9, this machine, warm caches, the faster of two fresh processes
  of `python3 -m tools.tree.cell_names check`, HEAD's module before and
  C9's after, on the same tree: core 0.82 s and 0.86 s; firemoth 0.75 and
  0.72; areaeffectarrows 0.71 and 0.71; pfp 0.06 and 0.91 (its mod edits
  master cells, so it now loads the masters); expansion-delay 0.06 and
  0.13; TD 0.08 and 1.59; Mainland 0.06 and 15.10; Factions 0.06 and
  13.72, most of it loading Mainland's source. The check cache reuses each
  result while its inputs hold, so the cost falls on a cold run alone;
  accepted against runs of minutes.
- C10. A mod layer's `lint` reads its own Spanish (`tools/terms/glossary.py#mod_rows`):
  each store string with the English the last build's strings report gives
  it (`tools/mods/store.py#own_english`, which `typography` now reads too),
  script literals apart as core's aligned table leaves them, and each
  `names` row once. The row's scope is the layer, whose resolved terms are
  every ancestor's and its own (`tools/terms/term_store.py#Store`). A string
  the plugin takes from core or a mod ancestor keeps that layer's Spanish
  and English, so that layer's run lints it. Rejected: linting every string
  of the built plugin, which judges core's text a second time and needs
  core's exceptions copied to each mod.
- C10. Each run judges only its own layers for staleness and absence
  (`tools/terms/glossary.py#analyze`, `judged`): the aligned run every translation
  layer, as before, a mod run its own layer. Without it a mod run calls
  every core exception and rule stale and every core form absent, and core's
  run calls a mod-scoped exception stale. A mod's exception sits in the
  collection whose term it excuses, with the mod layer as scope; the store
  already allowed that.
- C10. A layer beneath's exception on the same record, field, topic, term
  and direction also covers a mod layer's own text of that record, which
  revises that layer's; only the excusing layer's run calls it stale
  (owner, 2026-11-26). On the real tree it clears 45 pfp findings, books
  whose pfp Spanish is at least 96.5% core's. Rejected: 45 copied rows
  scoped to pfp, which write each reason twice (DEC-0447).
- C10. A name takes no term exception, save a mod layer's own whose reason
  is `<DEV id>: <why>` with a live id of that layer
  (`tools/terms/term_store.py#_term`, owner, 2026-11-26): pfp's
  `Spell:wild fortify mercantile skill` keeps core's name by DEV-PFP-12.
  Such an excuse carries to no child, whose deviations are its own.
  Rejected: an override of the spell's term in pfp, which would say its
  English means "mercantil" for the whole layer. The owner's rulings on the
  other 8 first-run findings (2026-11-26) gave two text fixes, four
  exceptions and the "recaderito" forms of `fetcher.slur`.
- C10. `batch-extract` on a mod layer gives term reasons in the layer's own
  scope, not its parent's, so a layer's own terms reach the writers.
- C10. PO9, this machine, warm caches, `nix develop -c /usr/bin/time -p
  python3 -m tools.terms.glossary check ...`: core's aligned run 5.34 s
  before and 5.50 s after, its JSON report byte-identical (PO12); the new
  mod runs: pfp 1.64 s, tamriel-data, tamriel-rebuilt and
  tamriel-rebuilt-factions 0.35 s each (no own text yet, so no strings
  report is read). A layer that defines no term reads no English for
  absent forms.
- C11. A mod layer's `check` (`tools/links/linkmap.py#mod_check`) walks the
  game `learnable` reads (`mod_game`): every spoken line of the Spanish game,
  core's and each ancestor's included, with the English the English game
  with the mod gives the line's English partner (`GameEnglish`): the id align
  paired it with (`Maps.info_back`, 3,070 core lines), else its own id; a sex
  copy, and a female twin a mod layer of the chain splits (its strings'
  `twin_of`, `twin_owners`), takes its male line's English and rows, in the
  batch path's `mod_spoken` too (found in review). Every line of the game
  then has English, so a line that gets none stops the check instead of
  muting rule 5 for it (found in review). The rows are the parent's as the layer reads them plus its own,
  so a parent's line the mod changes takes its rows in the mod's file. Only
  the layer's own rows can be stale. Rejected: walking only the layer's own
  lines, which misses PO14's "links a new Spanish ID creates in existing core
  lines"; judging a parent's unused rows in the child, which it cannot edit.
- C11. PO14's four rejects are the existing classes on that game: a dead
  target and a speaker who does not answer are `unreachable` reasons, a
  conflicting (longer) id is `unreachable` "overshadowed", an unsafe prefix
  is an `undeclared` accident word. Batch apply keeps rules 1 to 4 on the
  rewritten lines (`mod_spoken`), and `just run finish` ends in the layer's
  `just check`, which now holds `linkmap`.
- C11. A mod whose pin names no Dialogue or DialogueInfo record leaves the
  parent's game, which the parent's run judges, so its check loads nothing
  and calls each own row stale. A mod layer has no `seed`.
- C11. PO9, this machine, warm caches, `nix develop -c /usr/bin/time -p
  python3 -m tools.links.linkmap check --layer <id>`: core 4.42 s before and
  3.98 s after (report unchanged, 0 problems). New, per mod layer: pfp
  6.26 s, expansion-delay 5.74, firemoth 5.94, ebqartifact 6.04, entertainers
  6.06, masterindex 6.56; the four with no dialogue 0.08 to 0.10 (6 to 12 s
  before the skip); tamriel-data 7.94, tamriel-rebuilt 44.26 (36.3 user),
  tamriel-rebuilt-factions 44.23. For scale, `learnable` on HEAD: pfp 6.58 s,
  tamriel-data 8.71, tamriel-rebuilt 40.23.
- C11. On the real tree the check fails six shipped layers, 627 findings,
  each sorted by its mechanism against core's game: pfp 143, masterindex
  278, entertainers 163, firemoth 31, ebqartifact 11, expansion-delay 1. 521
  need only rows: 439 lines both languages link with no row (a mod's new
  line, or a parent line a responder the mod adds now links), 44 parent rows
  a speaker or responder the mod changes no longer holds (a `drop`), 31
  Spanish-only links (an `accident`), 7 stale pfp rows that repeat core's.
  106 are wording calls: the English links a topic the Spanish does not, or
  a link row the English line no longer makes: 79 in mods' new lines, 5 in
  lines whose mod text and English both changed, 4 in core lines a
  responder change reaches in one language only, and 18 in pfp lines whose English
  pfp fixed ("Druegh-jigger's" to "Dreugh-jigger's", "Argonians
  abolitionists" to "Argonian abolitionists") while the Spanish kept core's.
  Drafts gate nothing: tamriel-data 580, tamriel-rebuilt 4,777,
  tamriel-rebuilt-factions 22,423, whose game holds its ancestors'
  untranslated English lines.
- C11. Owner rulings on those findings (2026-11-26): `linkmap` gates every
  mod layer, shipped ones included; a script wrote the row-only fixes with
  seed's rules; the wording calls go through one reviewed batch per layer
  (docs/briefs/20261126-c11-link-calls-brief.md). The rows: pfp +25 `link`
  and +31 `drop`, less the 7 that repeated core's, and an `en-accident` for
  Lorbumol's "Orders" (pfp's own `accident` row already judged the word);
  new files for masterindex (131 `link`, 3 `accident`, 2 `drop`, 2 `en-drop`
  for the "¿Falasmaryon" lines, FU21), entertainers (40, 23, 4), firemoth
  (11 `link`, 1 `accident`), ebqartifact (4 `link`) and expansion-delay (1
  `drop`). That leaves 105 findings on 102 lines: pfp 37, masterindex 9,
  entertainers 56, firemoth 2, ebqartifact 1. Two Falasmaryon lines left
  the 106 for rows, and pfp's female copy 1475766503070330006F, which says
  "infectada" under its male line's "infectado" row, joined them. The
  batch's answers that are rows need TOOL-0653: an item writes en-* rows
  and notes on kept links through `links_new`, and a mod layer's own row
  replaces the parent's of its key, since a drop row beside it would share
  the key.
- C11. The five batches (docs/briefs/20261126-c11-link-calls-brief.md)
  came back with 105 items accepted, none corrected or disputed: 7 lines
  reworded (pfp 6, ebqartifact 1), 98 settled by a row. Applying them met
  three apply faults, fixed as TOOL-0654: a kept reviewed string became an
  own copy, a reworded one left its format-reviewed row stale for the next
  chunk, and every store file was rewritten in canonical order.
- C12. A set's head declares `[mod] before`, the bundle's layers that load
  after its set (`tools/layout.py#Tree.late`). The set's installed order is
  the bundle's other layers, the set, then those: the order Q7's note
  leaves, the bundle's block, the TR block, then Expansion Delay's line
  moved below. Tamriel_Data declares `after = ["pfp"]` and
  `before = ["expansion-delay"]`. Rejected: the set right after PfP, as
  its .esm files load in English, since the riders' lines sit in the
  bundle's block above the TR block; Expansion Delay's `after` naming TR
  layers, which C5 refuses so that the bundle's checks never read the TR
  set.
- C12. D2's "a child loads after every layer an ancestor loads after" is
  `Tree.loads_after`, which reads each mod ancestor's `after`. `combined`
  replays a layer's mod ancestors with the layers it loads after, in
  installed order, so TD's plugin sits between PfP's and Mainland's. With
  that, no layer needs an `after` that names another parent's layer, so the
  layout still refuses one; D2's rider on a mod parent stays C24's (D13).
- C12. `layer-clash` judges the bundle's layers after the set from each
  TR layer's run, since theirs never sees TR; the pin reads the two in load
  order. A run now builds every layer its replays and clash check read
  (`tools/checks/runner.py#installed_reads`), as it built the layers it
  loads after; before, a TR run read the bundle layers' last builds unseen.
  Its fingerprint names their sources too. A bundle layer's own run builds
  the layers before it as well (`just check firemoth` now holds 8 builds,
  2 before), so its stored results go cold once. Core's run holds the same
  jobs; its last layer's `load-order` also runs `set_answers`.
- C12. PO15: the order of the five layers D14 names is the English one by
  construction. The other bundle overlays, the riders, load before TD's,
  while in English their .esp files load after TD.esm and TR_Mainland.esm;
  each record such a pair writes is a `layer-clash` finding, and the real
  tree has none today. The verdicts wait (FU22). No whole-set
  replay proves each record live from its last writer: the bundle has none
  either, and `errata_replays` already replays the whole set from the
  set's last layer. The second order of PO15 is Q7's, left to C23's warning.
- C12. On the real tree, drafts gating nothing: `layer-clash` finds 16 on
  TD (PfP 10 lines and 2 factions, Expansion Delay 4 Solstheim lines), 0
  on Mainland (before, FU6's refusal) and 4 on Factions (PfP 2 lines and 2
  factions; before, the refusal). The 4 Solstheim pins equal Expansion
  Delay's rows for PfP, so TD's lines there are PfP's. `load-order`: TD 26
  to 36, Mainland 287 to 936, Factions 12,506 to 12,373. The new ones are
  the combined replay's: lines a draft refuses for a string sit in its
  placed plugin with no key, so they read as live from the later layer,
  and topic orders the drafts miss, in each place. The whole-set errata
  replay with Expansion Delay last finds 1,135 fewer. DEC-0176 on the
  whole set: none on the TR set, none on the bundle's.
- C12. PO9, this machine, warm caches, one `python3 -m tools.checks.<check>`
  each: `layer-clash` TD 3.0 s (last run's receipt) and 4.6 s, Mainland
  25.1 and 17.4, Factions 8.0 and 29.7; `load-order` TD 19.5 and 17.9,
  Mainland 107.9 and 192.4, Factions 330.9 and 497.0, all from the combined
  replay of the ancestors. Core's set: `set_answers` adds 1.25 s to
  masterindex's `load-order` (37.0 s, 30.6 to 36.3 in recent runs).
- C13. The outgoing English is the pinned file still in place, read before
  the new pin is written; its Spanish is a fresh generator run on it
  (`tools/mods/source.py#outgoing_changes`), so a re-pin needs the outgoing
  build to work and costs one generator run. The order is pin, then fetch;
  `fetch` already refuses a file the pin does not name. Rejected: the last
  build's strings report, which may be older than the store; the kept
  `<layer>@<version>/` folder of E1, which nothing guarantees exists.
- C13. D12's "where it keeps the outgoing English" is one report per
  re-pin under `tmp/<layer>/repin/`, named by both sha256s, never deleted
  by a tool, an empty one included. It cannot go into git: it holds the
  mod's English. `batch extract` walks the chain of reports back from the
  current pin, so a string keeps the evidence of the re-pin that last
  changed it across later re-pins, until own Spanish translates it again.
  A stale own field takes the English its Spanish translates by its
  fingerprint, from any report; a string changed twice before anyone
  translated it takes the last outgoing Spanish it had (both found in
  review). A dry run writes no report, so no pin never made joins a chain.
- C13. A move candidate is English a removed or changed record leaves and
  an added or changed record now says, in one field of one record type;
  it is unique only when one record of each file says it, unchanged ones
  counted. The batch item shows a unique one's Spanish and its outgoing
  record without its text, which no later tool can read, and only the
  records of an ambiguous one; nothing writes the store, so a move is
  carried only by a reviewed batch (D12, all found in review). A
  script's literals pair as a change only one for one; otherwise each is
  added or removed, since pairing by order offered one literal's Spanish
  for another (found in review). A literal that
  moves within its script is no change.
- C13. On real data, a dry run from each pinned 26.11.19 file back to
  `references/mods/tamriel-rebuilt@26.11.01/` finds one string each, the
  header description ("Main File v. 26.11a" against 26.11.01's "v. 26.11",
  Factions' "Faction File v26.11a"), as F17 found; neither draft has its
  Spanish yet. PO9, this machine: Factions 36 s, Mainland 72 s, the
  26.11.01 dump (tes3conv) and the outgoing generator run included. No
  check reads a report, and `batch extract` reads only the layer's own.
- C26. FU23 widened: the bundle's own checks read tree order, which put
  Expansion Delay after five riders and before three, while the bundle's
  paste block and the Nexus example load it before all eight
  (`tools/build/release.py#assemble_bundle`); the bug predates C12.
  `tools/layout.py#Tree.installed` is now the player's order: the bundle's
  riders last, the TR install that order with Expansion Delay below the
  set, so all eight rider pairs reverse. `Tree.below` and `Tree.riders`
  follow it, so the block, the erratas' load orders and the audience's
  bundle build do too. TD's run judges the eight reversed pairs once
  (`tools/checks/layer_clash.py#reversed_pairs`); the pairs both installs
  load alike keep the bundle's verdicts. Rejected: changing Q7's order,
  which rewords the note the owner chose; judging only FU23's three pairs,
  which leaves the bundle's five wrong. On the real tree no pair clashes:
  every `layer-clash` and `load-order` log of pfp, expansion-delay,
  masterindex, tamriel-data and tamriel-rebuilt is byte-identical before
  and after, and each rider's run is 0. PO9, this machine, warm caches,
  one process each, before and after: `layer-clash` pfp 1.9 s and 1.8,
  expansion-delay 3.3 and 3.6, masterindex 1.6 and 1.5, TD 4.1 and 4.1,
  Mainland 15.8 and 16.5; `load-order` pfp 8.9 and 8.9, expansion-delay
  9.0 and 8.4, masterindex 32.8 and 34.8, TD 16.5 and 18.0, Mainland 175.0
  and 190.2. The four erratas `python3 -m tools.build.errata build` writes
  are byte-identical before and after.
- C26. A player who installs zip by zip loaded a third order: core's notes
  moved the riders below PfP alone, so Expansion Delay's block, pasted
  after core's, landed below them. The owner chose (2026-11-26) to tell
  that player to put the riders below Expansion Delay too, so the bundle,
  the zips and the Nexus page give one order. Core's notes and block name
  those zips from the install's order (`tools/build/release.py#riders_below`,
  the `@BELOW@` line, which core's notes must hold), and Expansion Delay's
  notes now say to move the riders' lines below its block, as PfP's say.
  So does the Nexus page's prose, in three lines a real-tree test holds to
  the same names.
  `just play` loads the TR install's order (`tools/build/playtest.py#order`).
  Rejected: the zip order as a third install its runs judge, which needs
  verdicts for an order the notes left open; a follow-up that left it.
- C14. The owner ruled (2026-11-27) that TD's developer names no player
  sees stay English. They are `unseen:` rows of TD's `names` table, one per
  name and kind, each note naming its evidence (TOOL-0661). A scan of TD
  12, Mainland and Factions 26.11.19 found none of those records placed
  outside `T_Test_*` cells, held by anything placed, named by a live
  script or line, or used by an NPC (a faction or class). TD's news
  scripts name the `<Placeholder>` slots Bellman 44 to 48 and Echo 38 to
  48 in branches nothing reaches: no script, line or tracker start value
  of TD, Mainland or Factions gives Bellman a number above 43 or Echo one
  above 37. "Dummy Decapitation" (`T_Glb_Var_DecapitationHelm`) is no row:
  Mainland's corpse `TR_m4_Borgas Too-Sure` in Romavel Ancestral Tomb
  carries it, so a player loots it. On real data TD's names extract went
  from 8,219 items in 210 chunks to 8,202 in 207, and its draft from
  17,697 refused records to 17,274: 588 names now resolve, and a record
  still refused has another string to translate (a book's text, a
  faction's ranks). Keyed by record id instead, the rows would be 588 and
  go stale with each pin.
- C14. The guard judges the name a player would see, not how it resolved:
  a record of an unseen row's name and kind counts while it shows its
  English, the layer's own as its build resolved it, an ancestor's the
  layer does not restate as the parent ships it. So a child's own row or
  own entry clears the child's records but not TD's, and a child that
  restates TD's record under the same name is held to the row. It follows
  an NPC's class and faction and holds a playable class, the UI uses the
  ruling names; it walks the
  ancestry's cells as well as the layer's, so a child that puts a kept
  record into a container TD places is caught, and reads the layer's line
  results. It does not follow script records. On real data it takes
  0.18 s in TD's build and 0.61 s in Mainland's, and finds nothing. A
  row's English loses any space at its ends in the Spanish, as every
  row's Spanish does.
- C14. The names pass's brief is `docs/briefs/20261129-c14-names-brief.md`.
  On real data (2026-11-29) TD's `strings units --kinds name` gives 8,202
  items in 207 chunks, 11.5 MB in all (mean 55 KB, largest 150 KB). Every
  item is a `names` item, and all but the `renderings` ones are `new`:
  no `shared` Spanish. TD's 31 topics core has no row for are not in the
  extract: a layer's `topics.tsv` rows are the owner's.
- C14. FU19 measured (2026-11-29, this machine, warm): with TD's first own
  terms, TD's `lint` (`python3 -m tools.terms.glossary check --layer
  tamriel-data`) went from 1.0 s to 4.6 s, as it now reads TD's English
  dump for absent forms; Mainland's stays 0.85 s while it defines none.
- C22. TD's catalog is `layers/tamriel-data/assets/l10n/TamrielData/es.yaml`
  (158 keys) and TR's `layers/tamriel-rebuilt/assets/l10n/TamrielRebuilt/es.yaml`
  (8 keys), each against its own download's `en.yaml`; TR's copy of
  TD's catalog is byte for byte TD's. The pin names a file by its data
  path and finds it there or one folder down, since the owner's unpacked
  downloads keep `00 Data Files/` and `00 Core/`. TD's Lua renames spells,
  potions and scrolls to catalog strings at load
  (the mod's `load_magic.lua`), so those names follow core's
  forms ("Invocar X", "Poción de X asequible"). The locale OpenMW picks
  stays open: both ship as `es.yaml`, as core's do, and PO10 proves it.
- C23. The warning is an OpenMW Lua menu script that TD's folder ships
  (`tools/mods/guard.py`, TOOL-0775):
  `layers/tamriel-data/assets/scripts/tes3es/tr/menu.lua` and the pure
  `guard.lua` beside it, and
  `pins.lua` and `Tamriel_Data (es).omwscripts`, written from the pins
  whenever the folder is (`tools/mods/release.py#assemble`, `just play`).
  TD's block loads the `.omwscripts` after its plugin. It warns, for each
  member whose English plugin loads, on a file whose markers differ from
  the pinned file's, naming the pinned version, and on a missing Spanish
  plugin; then once on two loaded Spanish plugins of the install
  (`Tree.installed`), one a member's, in the other order. The guard's
  markers (implementation discretion) are each pinned file's size and
  Adler-32: of a plugin its header record, of an `en.yaml` the whole file.
  The overlay cannot mask them: they are the English file's bytes, read
  through `openmw.vfs`, which takes a name from the last data folder, as
  the engine takes a content file. On real data the header tells
  26.11.01's Mainland (3617535900) from 26.11.19's (1840920573) at one size,
  244,642,958 bytes. Erratas are left out of the order: the TR set has none
  until C24. The text is TD's own context `Tes3EsTR`, `en.yaml` beside
  `es.yaml` (`tools/mods/catalogs.py#own`). No tool runs Lua: a one-off run
  of `guard.lua` and `menu.lua` under LuaJIT and Lua 5.4, with stubs for
  OpenMW's modules and the real downloads as data folders, gave no warning
  on the pinned files, one naming "TR_Mainland 26.11.19" with 26.11.01's
  Mainland, one on English Factions without its Spanish, and one on
  Expansion Delay's plugin above TD's; it proves nothing about the engine,
  which PO10 does.
- C24. Factions rides in Mainland's folder as an `in_parent` layer
  (TOOL-0776): the layout lets a rider sit on a mod layer with a folder of
  its own outside the bundle's set, never on a bundle mod layer, whose
  riders the bundle's block would not place, nor on a rider. The folder
  copies it switched off by `tools/build/release.py#copy_riders`, as core's
  folder does, under a comment that names it a module, not an official
  plugin. Rejected: a Factions folder of its own, which D13 rules out.
- C24. The head's run (`just check tamriel-data`) holds
  `tamriel-data:errata-build`, `:errata-base` and `:audience`, and its
  `script-compile` and `merge-order` add the build of core with the set and
  each errata (`tools/checks/inspector.py#with_erratas`). The build writes
  the members' erratas, core's, which they master, and the bundle's, which
  the run's `load-order` replays in the whole install: without them a
  fresh checkout's run judged Factions' install without PfP's errata
  (25,039 findings). A member's own run (`just check tamriel-rebuilt`)
  holds the head's errata build too, and a run with that build packs the
  bundle's overlays, whose sizes the erratas master (Codex's review).
  Core's and the bundle's are rewritten only when their
  JSON changed, so core's stored results stay warm, and no keep row is
  judged stale there, since core's run sees the bundle's. `audience` keys
  the lines the set's plugins and erratas define, so core's findings are
  not judged twice, and builds each member on its mod ancestors (FU10's
  gap stays for core's run). The set's errata build holds the set on core
  alone, not the bundle's layers: each errata is judged on its own chain,
  and the TR run does not pack the bundle's layers. Rejected: the TR
  erratas in core's run, which C5 keeps out of it.
- C24. On real data (2026-12-10) TD carries 4 lines of core's errata (2
  rows no-op), Mainland and Factions none: `python3 -m tools.build.errata
  build --layer tamriel-data` writes `Tamriel_Data - correcciones extra
  (es).esp`, and a second run leaves core's errata files untouched (same
  mtime). `errata-base` 0 problems on 4 records; `audience` 0 problems over
  8 builds and 84,814 lines. The guard's order still leaves the erratas
  out (C23); each errata masters what it follows, and FU7 stays open.
- C24. The notes: TD's name the `.omwscripts`, its errata, Mainland's file
  (AR2), the warning, and FU26's order: Patch for Purists' files and the
  official plugins stay above the TR files, Expansion Delay's line moves
  below them. Mainland's cite the readme's title (E1), a test holding it to
  the pinned readme, and list Factions at `@OPTIONAL@` (AR5). They say
  nothing of the Firemoth remover until PO6 proves its order (D4).
