# Incremental pass 6 run automation

## Problem and evidence

TODO item 3 aims to remove repeated run orchestration while retaining the
translation review loop. Start with preparation, vet its artifacts, then
extend through a real run before designing the rest.

Inventory (2026-09-08):

- `scripts/pass6/make_units.sh` selects frozen-plan units, extracts chunks,
  deduplicates them and prints a chunk list. It uses shared scratch paths,
  deletes existing batch outputs for selected units, and silently tolerates
  missing unit rows. Separate invocations deduplicate each family separately.
- `scripts/prose_report.py` and `scripts/batch.py` provide the selection and
  extraction machinery. Batch extraction has behavioral tests for topic
  identity, source-copy disagreements and rejection of non-core input in
  `tests/test_batch.py`; the run helpers have no dedicated tests.
- `.claude/workflows/translate-batches.js` accepts chunks, a brief, a scope
  description and a writer. Pass 6 requires `writer: "opus"` (DECISIONS 51).
  The workflow produces verified files and structured review results without
  applying translations. Its launch/resume interface and actual journal event
  format still need inspection before automating that stage.
- Run 27 is the worked example: 24 chunks, 583 items, 15 disputes, two forced
  applies and three sweeps (DECISIONS 76). Its saved dispute JSON, apply log,
  check log and prose-disputes section demonstrate separate manual artifacts.
- `apply_run.sh` dry-runs all supplied chunks before applying sequentially,
  but has no per-file force list or recovery record for partial application.
  `checks.sh` filters command output through pipelines without reliably
  preserving failures; it is not yet a dependable completion gate.
- The next queued run combines `tr-greeting-01..07` and `tr-journal-01..13`:
  20 units and 582 lines in the frozen plan. Those are historical selection
  counts, not a promise of current extracted item counts after reused-ID expansion
  and deduplication.

## Decision and first increment

Provide one preparation command taking a run identity and one or more unit
ranges from the frozen pass 6 plan. Reuse the existing selection/extraction
machinery and produce isolated run artifacts plus ready-to-use arguments for
the existing workflow. Include a readable inventory of selected units,
emitted chunks, item counts and duplicate removals.

The first increment ends with inspection of the prepared Tribunal greeting
and journal run. Workflow launch follows that review boundary.

## Preparation contract

- Every requested unit is accounted for. Invalid or missing units fail;
  units yielding no work are explicit in the inventory. Only emitted,
  nonempty chunks enter workflow arguments.
- Preparation reads current translation inputs and records the input revision
  or fingerprints, selected units and brief used. It preserves the frozen
  partition and existing protected-record exclusions.
- Each target field appears once across the entire run, including across
  families. Identity includes record type, ID, field and DialogueInfo topic;
  different targets sharing English text remain distinct. Conflicting copies
  remain inspectable through the existing batch metadata.
- Existing run artifacts survive another preparation attempt. An incomplete
  or failed preparation cannot be mistaken for a ready run, and unrelated
  files in shared scratch directories cannot enter the chunk list.
- Preparation does not edit translations or project tracking documents and
  does not launch model work. Its workflow arguments use the selected brief,
  exact emitted chunks and the established Opus prose writer.

## Proof obligations

- Demonstrate complete selection accounting, including missing and empty
  selections, and that the inventory agrees with actual emitted contents.
- Demonstrate extraction reflects changed source text while preserving the
  frozen plan and protected exclusions; record the inputs behind the result.
- Demonstrate cross-family duplicate removal preserves distinct topics and
  distinct records with identical English. Retain existing batch identity and
  conflicting-copy tests as evidence for the reused extraction behavior.
- Demonstrate repeated and failed preparation preserves prior artifacts and
  cannot expose a partial or contaminated run as ready.
- Demonstrate preparation leaves source/tracking files unchanged and emits
  workflow-compatible arguments without launching agents.
- Inspect the 20-unit Tribunal preparation as the first operational trial;
  reconcile its counts and omissions before launching the translation run.

## Later increments and review boundaries

1. Launch/resume and dispute collection: inspect the actual workflow runner
   and journal first. Vet complete and interrupted runs, preserving each
   result's originating chunk and distinguishing missing results from zero
   disputes. Stop for translation judgment and reviewed overrides.
2. Apply and checks: preserve reviewed override reasons and make partial
   progress recoverable. Establish reliable check outcomes before claiming
   completion. Sweeps and spell allowances remain explicit reviewed work.
3. Bookkeeping: draft STATUS counts and outstanding work from observed
   outcomes. Resolve commit-reference bookkeeping when this stage is designed.

These are provisional behavioral boundaries, not prescribed commits or a
complete design for later stages.

## Non-goals and accepted risks

- The first increment does not automate application, sweeps, term decisions,
  spell allowances, STATUS edits or commits. It does not implement TODO 2, 4
  or 5, change translation policy, or extend the batch tools to mod layers.
- Existing extraction can expand a unit through reused IDs in other topics;
  twins with different IDs are context metadata, not extra rewrite targets.
  Final chunk counts
  may differ from frozen-plan line counts. Inspection reconciles this rather
  than requiring numerical equality.
- Existing workflow and checker limitations remain until their corresponding
  increments; successful preparation alone does not establish a safe full run.

## Implementation discretion

Command spelling, run artifact layout and internal decomposition are left to
implementation, subject to the preparation contract above.

## Preparation checkpoint (2026-09-08)

Implemented `just prepare-run RUN PREFIX:FIRST:LAST ...`. The isolated trial
is `tmp/runs/run30-prep1/`, prepared from fresh alignment. Its inventory has
20 units, 20 nonempty chunks and 582 items: 158 greetings and 424 journals.
All selected counts match the frozen plan, with no duplicate removals or
conflicting Spanish copies. Workflow arguments specify the prose brief and
Opus writer. No translation work has launched and no source text has changed.

Two journal items have no aligned English and require context lookup when
translation starts: `224225473348612427` in `HH_BuriedTreaClaro`, and
`1339315885322008490` in `HH_SunkenTreaClaro`. Missing English is already
handled by the existing workflow's `just ctx` instruction.

Verification: the full 84-test suite passed; an additional multiple-chunk and
empty-selection test was then added and all five preparation tests passed.
Fixtures cover cross-family deduplication, reused topic IDs, identical-English
records, both protected lists, fresh text and input fingerprints, missing and
duplicate selections, existing artifacts, failed preparation and input changes.
The real trial also exposed book IDs outside the original name validator;
validation now accepts the frozen plan's filenames, covered by the fixtures.

Stopping point: inspect preparation and its artifacts before extending into
workflow launch/resume. The later increments remain unimplemented.

## Collection checkpoint (2026-09-08)

The existing Claude history contains the actual run 30, `wf_0dcc3571-b15`,
using the original `tmp/batches/` paths. The owner confirmed it paused because
weekly Claude credits ran out until tomorrow; its completed results are good.
Preserve that run's identity and arguments for resumption. The separate
`run30-prep1` preparation is an infrastructure trial, not its replacement.

Inspection found saved workflow metadata with the original arguments and a
journal of `started`, `result` and `failed` events keyed by agent cache key.
Verifier results carry the verified path and counts; writer results carry
`out`. Existing launches use Claude's `Workflow` tool. This session has no
callable equivalent, and the installed CLI help exposes no direct workflow
subcommand. Launch/resume automation remains unimplemented pending a verified
runner interface; do not replace it with a new translation execution system.

Result collection moved ahead of launch automation because a real interrupted
run is already available. `just collect-run` snapshots per-chunk results,
corrections, disputes and missing work from explicit workflow and journal
paths. It preserves original chunk identity, counts repeated journal events
once, flags interrupted tails and unresolved attempts, and refuses malformed
or foreign results. Snapshot output never modifies the workflow or batches.
File presence and saved dry-run outcomes are reported, not treated as approval
or proof of current file contents. Later collection uses a new directory.

Operational checks:

- `tmp/runs/run27-results1/`: all 24 verifier results; 539 accepted,
  29 corrected, 15 disputed, matching DECISIONS 76. The saved unit-45 dry-run
  failure remains visible even though the historical run was later applied.
- `tmp/runs/run30-results1/`: 17 of 20 results; 439 accepted, 36 corrected,
  15 disputed. The missing results are `tr-journal-11.000` through
  `tr-journal-13.000`; no completed verifier reports a dry-run failure.

The next review boundary is this collection snapshot and the launch/resume
interface decision. No models were launched and no translations were applied.
