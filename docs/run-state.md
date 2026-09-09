# Shared run evidence (version 1)

`just run-state` registers translation review evidence independently of the
execution tool. It does not launch models, apply batches, run checks or edit
STATUS. A review-complete candidate still needs fresh application checks and
project-required validation. Run state files are local artifacts under `tmp/`.

`just apply-reviewed` now consumes a fresh review-complete run for core
dialogue/book text. It has its own preflight plan, exact link exceptions,
application receipt and read-only status. `just run-checks` produces separate
validation evidence. See README for commands and supported operations. The
review-state version stays unchanged: its source basis intentionally becomes
stale after application; application status accounts for that transition.

## Start and inspect a prepared run

    just run-state --state tmp/runs/run31/state.json init \
      --prepared tmp/runs/run31 --run-id run31
    just run-state --state tmp/runs/run31/state.json status
    just run-state --state tmp/runs/run31/state.json status --json

For a read-only guide to the next work:

    just run-state --state tmp/runs/RUN/state.json next
    just run-state --state tmp/runs/RUN/state.json next --json

The version 1 recommendation reports run identity and one action per chunk:

| Action | Meaning |
|---|---|
| write | No result is registered; use the saved input and brief. |
| verify | Independently review the named writer event and exact output hash. |
| resolve | Research/adjudicate the listed unresolved targets, starting from the named current review/amendment. |
| blocked | Inspect the stated conflict, historical status or stale evidence; no parent is selected. |
| ready | This chunk's review is complete; wait for the whole run before preflight. |

The run-level action is preflight only when every chunk is ready. Otherwise it
is review, or blocked when historical/stale evidence prevents work across the
run. Review names the phase, not schedulable work: inspect each chunk's action,
since all chunks can have local conflicts. Local conflicts do not hide
independent work on other chunks. Missing verification alone never makes a
changed writer output safe: all active outputs
are checked, including results outside the current review chain. Superseded
results are ignored unless an active chain still relies on them.

JSON includes exact chunk paths, input path/hash, brief path/hash, parent event,
active writer/verifier IDs, blockers and unresolved target identities/reasons.
Recommendations do not choose a model, infer approvals, write files, reserve
work or launch agents. They are not commands to execute automatically. Results
are rechecked for observed state/input drift before printing. Exit zero means
inspection succeeded, including a blocked result; malformed/missing evidence
that prevents inspection and observed concurrent drift exit nonzero.

Application/check receipts are not inspected. A completed translation normally
has a stale original review basis; consult its existing application/completion
receipts instead of treating next as a request to reapply it. Even preflight
is only a recommendation to inspect application guards. A snapshot is not a
reservation or a guarantee that inputs will remain unchanged after printing.

Use a successful `just prepare-run` directory. Initialization refuses changed
preparation inputs, duplicate targets and existing state files. The printed
run identity binds the exact brief, input basis and chunk contents. It is not
interchangeable with the run label or another preparation of the same units.

The state has version, run_id, identity, root, historical, brief, basis,
source_paths, chunks, events and imports fields. Input/output references retain paths,
SHA-256 hashes and parsed batch contents. Events retain role, origin, parent,
input/output bindings, evidence, report, decisions and superseded event IDs.
Unknown state versions are rejected. Status reads files to detect drift;
it does not modify state. Registration is serialized with a local file lock
and publishes the whole validated update atomically.

Paths in specs resolve from the repository root. Relocating a run to another
checkout is not supported in version 1. Keep separate files for each output
version; editing a prior output in place makes its evidence stale.

## Generate a direct agent task

    just run-state --state tmp/runs/RUN/state.json task --chunk tmp/runs/RUN/batches/CHUNK.json
    just run-state --state tmp/runs/RUN/state.json task --chunk tmp/runs/RUN/batches/CHUNK.json --json

Select one exact chunk, relative to the saved repository root or absolute.
Only write and verify recommendations produce a task. Unknown chunks, stale or
historical evidence, conflicts, unresolved decisions and already-ready chunks
exit nonzero without a task. Independent eligible chunks remain available when
another chunk has a local conflict. No automatic first-chunk selection occurs.

Version 1 JSON contains run_id, identity, root, role, items, parent, prompt and
path/sha256 references for state, chunk, input and brief. A verifier receives
both the original chunk and the exact writer output, with its writer event as
parent. Human output is the self-contained prompt. State bytes and current
recommendations are rechecked before output; generating a task changes no files.

The prompt requires full relevant English context and independent source checks,
preserved target identity including dialogue topic, complete result batches,
and a verifier report with accepted counts and exact corrected/disputed targets.
It directs unresolved context and owner choices back to the orchestrator.
The orchestrator supplies new result/report/evidence paths, assigns independent
agents, rechecks freshness before dispatch and registers completed evidence with
record. The task does not choose providers, launch or reserve work, register
results, adjudicate decisions or apply translations. Saving a task does not keep
its inputs fresh. Current GUIDELINES.md is required reading; its bytes are not
part of the preparation binding, and the prompt is not proof research occurred.

## Record direct work

For ordinary direct writer and verifier results, use `record` after the work
is complete. It derives the run identity and input hash from saved state,
hashes the actual output, and uses the same registration validator and atomic
save as an explicit spec:

```sh
just run-state --state tmp/runs/run36/state.json record --role writer \
  --chunk tmp/runs/run36/batches/bm-quest-06.000.json \
  --output tmp/runs/run36/batches/bm-quest-06.000.out.json \
  --origin 'Direct Codex writer' --evidence tmp/runs/run36/writer-research.md
# Keep the printed writer event ID for the verifier's assignment.
just run-state --state tmp/runs/run36/state.json record --role verifier \
  --chunk tmp/runs/run36/batches/bm-quest-06.000.json \
  --parent WRITER_EVENT_ID \
  --output tmp/runs/run36/batches/bm-quest-06.000.verified.json \
  --report tmp/runs/run36/bm-quest-06.000.verifier-report.json \
  --origin 'Independent Codex verifier' --evidence tmp/runs/run36/verifier-research.md
```

The verifier must name the exact writer event it actually reviewed. The helper
does not select the latest writer, infer approval, or prove that an agent read
the bound content. Assign work against the saved chunk or writer event first;
registration records the caller's assertion that this is the completed work.
Writer results forbid parent/report arguments; verifier results require both.
The report has the accepted/corrected/disputed shape below. The evidence option
is required and repeatable; references are narrative evidence, not independently
hashed research attachments. Report content is embedded in the saved event.

Paths resolve from the state's repository root. The helper refuses historical
runs, stale inputs/evidence, and foreign or superseded writer parents. It
rechecks freshness and output content before saving under the existing state
lock. Identical retries return the same event ID. Different results remain
visible conflicts; use explicit `register` specs for superseding attempts,
text amendments and historical evidence. `amend-links` handles exact link
decisions for unchanged reviewed dialogue, as described below. No source, queue, model
launch or application work occurs. The explicit interface remains available:

Before doing a task, read status and the applicable brief and guidelines.
Use the input hash recorded in state; record the hash of the exact output
after writing it. A writer specification looks like this:

```json
{
  "run": "<printed run identity>",
  "chunk": "tmp/runs/run31/batches/bm-quest-01.000.json",
  "role": "writer",
  "origin": "Codex; actual model if known",
  "input_sha256": "<input batch SHA-256>",
  "output": "tmp/runs/run31/batches/bm-quest-01.000.out.json",
  "output_sha256": "<writer output SHA-256>",
  "evidence": ["Relevant research references or task notes"]
}
```

Register the spec with `just run-state --state ... register result.json`.
The command prints the new event ID. Repeating an identical registration is
harmless. A verifier specification uses the same run and chunk, role
`verifier`, `parent` set to the writer event ID, `input_sha256` set to that
writer output hash, and its own output path/hash. It also includes:

```json
{
  "report": {
    "accepted": 29,
    "corrected": [
      {"type": "DialogueInfo", "id": "123", "field": "text",
       "topic": "QuestTopic", "reason": "Correction with decisive source evidence"}
    ],
    "disputed": []
  }
}
```

Output files use the existing batch array with `es_new`. Preserve `meta`
where present. Target identity is core scope, type, ID, field and topic;
legacy abbreviated references resolve only when unambiguous within a chunk.
Scope expansion to mod layers is not implemented.

Every output target must appear exactly once and belong to the input chunk.
Corrected and disputed references must be disjoint. The tool derives accepted
membership as the remainder and displays both derived and reported counts.
For a fresh verifier, text changes require corrected classification; disputed
entries retain the writer's text until adjudicated. Evidence fields document
research; structural validation does not judge translation quality.

## Adjudication, amendments and retries

For a reviewed dialogue result that needs an exact dropped-topic decision:

```sh
just run-state --state tmp/runs/RUN/state.json amend-links \
  --parent VERIFIER_OR_AMENDMENT_EVENT_ID \
  --type DialogueInfo --id RECORD_ID --topic 'Exact dialogue topic' \
  --link 'exact dropped topic' --reason 'Why this match is accidental' \
  --origin 'Codex orchestrator' --evidence path/to/source-audit.md \
  --source-settled
```

This command records one target per invocation. It fixes the field to `text`
and derives the chunk, complete final text and output hash from the explicit
parent. The amendment references the unchanged parent output file; it does
not copy or edit that file. Repeat `--link` for every actual dropped topic and
`--evidence` for additional references. Links must be nonempty and distinct,
and exactly match the complete dropped-topic set according to the same live
vocabulary and matching rules used by application. Case-insensitive matching
does not relax accents or word boundaries. Books are excluded because their
text does not use dialogue hyperlinks.

Supply exactly one authority declaration: `--source-settled` asserts the
source evidence settles the decision; `--owner-authorization 'recorded approval'`
records a decision that required and received owner approval. Neither option
establishes the truth of the supplied evidence. The caller must inspect the
source and speaker/quest context; the tool does not infer that a match is
accidental. Evidence references retain their narrative-only limitation.

The selected chunk must have a fresh, conflict-free completed review with no
unresolved disputes. Other chunks may still be unfinished. New decisions must
name its current verifier/amendment event; multiple targets are recorded in
sequence using each newly printed event ID. An identical request for an event
already in the active chain is an idempotent retry. Changed requests against
an older parent are refused rather than creating a competing branch. Historical,
stale, superseded or foreign evidence and topic-reconciliation chains are refused.

Registration shares the normal lock, validator and atomic state save, and
rechecks freshness before publication. Application still checks the exact final
text and dropped-link set, source copies, placeholders and all other guards.
This command neither applies text nor resolves a translation dispute. Use the
explicit format below when changing text, adjudicating disputes, superseding
attempts or recording more advanced operations.

An `amendment` event names a verifier or previous amendment as parent and
binds its input/output hashes like a verifier. Its output is a complete batch.
Each changed target needs a decision; decisions can also settle disputes
without changing their text. For example:

```json
{
  "decisions": [
    {"type": "DialogueInfo", "id": "123", "field": "text",
     "topic": "QuestTopic", "es_new": "Chosen full text",
     "reason": "Why this reading follows the source",
     "evidence": ["English record IDs and fields; decision reference"],
     "owner_required": true,
     "owner_authorization": "Reference to the owner's recorded choice",
     "links": ["exact approved dropped topic link"]}
  ]
}
```

Declare `owner_required` for every decision. If true, authorization must be
recorded. The agent follows project policy when determining whether an owner
choice is required. `links` is optional and records exact reviewed overrides;
it never invokes `--force`. Decisions resolve only their named targets.

For an approved topic rename, an amendment can include `reconciliations`, an
array of `{from, to, reason, evidence}`. `from` and `to` are full target
references; only the topic may change. This maps renamed output membership
back to the original input. It does not rename anything in `src/`; use the
project's topic-renaming tool at the application stage. A later amended
output that still uses the new topic includes the same mapping.

Different results for one role remain conflicts. A replacement event lists
exact prior event IDs in `supersedes`; only same-chunk, same-role events may
be superseded. A new writer needs a review of that writer's output. Old
amendment branches remain visible and need explicit supersession when moving
to a different review. Failed registration leaves prior state intact.

## Import a historical Claude run

    just run-state --state tmp/runs/run30-history/state.json init \
      --workflow /path/to/workflows/RUN_ID.json --run-id run30-history
    just run-state --state tmp/runs/run30-history/state.json import-claude \
      tmp/runs/run30-results1

The collection directory is an existing `just collect-run` snapshot. The
import retains its provenance and original counts. It imports reported
verifiers and associated writer artifacts; chunks without verifier reports
remain incomplete. Register other available writer artifacts separately if
needed to distinguish missing writing from missing verification.

Direct historical registration uses `historical: true`, a source reference
in `evidence`, and the same parent/report contract. Original input/output
hashes may be unavailable; the importer records what exists now without
asserting those were the bytes originally reviewed. Missing output files are
explicit. Historical runs never become fresh review-complete candidates and
are never scheduled for application. Importing an already applied run serves
as an audit, not a request to repeat it.

The initial operational trial is `tmp/runs/run30-shared1/`: 17 Claude reviews
plus three direct Codex reviews, 582 targets, derived counts 519/47/16, and
16 disputes resolved in separately recorded historical amendments. Its report
keeps unavailable original content bindings visible. The separate
`run30-prep1` trial does not share its identity or results.

## Completion draft

`just complete-run --application DIR --checks DIR --scope "..."` joins the
saved pre-apply review with current application readback and check evidence.
The checks must cover exactly the application's final source/rule basis;
required logs must exist, match their hashes and reproduce passing metrics.
Missing evidence, incomplete application, changed inputs or unresolved review
cannot produce a completion draft. Inspection shares the runner lock and
rechecks bindings before returning. Use `--json` for the evidence hashes.

The result is a current snapshot, not a persistent completion flag. It leaves
original review state intact and never updates STATUS or the queue. The draft
preserves original verifier counts even when amendments resolved disputes;
unresolved decisions must be zero. Caller-supplied scope and the eventual
commit still need editorial bookkeeping. Legacy
manual receipts are not upgraded implicitly. External environment dependencies
retain the check runner's limitations.

New preparations publish `preparation_version: 2` and an explicit `coverage`
path in workflow-args.json. The version 1 coverage.json artifact binds the
frozen plan path/hash, exact selected rows, raw per-unit extraction paths/hashes
and topic-aware target membership before deduplication. Explicit companion
requests and their extraction are bound separately. These artifacts enter
inputs.json and the optional review-state coverage reference enters the run
identity. Existing workflow arguments remain usable by the Claude adapter.

Application carries this evidence forward. Completion validates every bound
artifact and matches the union of unit and companion targets to the reviewed
application. Its JSON `coverage` reports `available`, exact `unit_ids`,
`unit_count`, per-unit target counts, unique `unit_targets`, requested
`companion_targets` and `added_companion_targets`. The STATUS draft fills its
unit count from this evidence. Overlapping units share reviewed targets;
companions never add unit credit. Empty selected units are explicit within a
nonempty reviewed run. A unit means its actual extraction under the protection
rules, not a claim about all records in the surrounding quest. All-empty runs
retain the existing nonempty-review restriction.

Older preparations and applications omit this binding and report coverage
unavailable, leaving the unit count blank. They remain usable; no coverage is
inferred from filenames, inventory counts or caller-supplied scope. Changed or
missing bound evidence is an error. Persistent completion records are available
as described below; queue/STATUS writes and commit lookup remain separate work.

## Historical completion ledger

`just completion-ledger record --application DIR --checks DIR --scope TEXT`
requires a fresh successful completion with bound coverage and publishes
progress/pass6/completions/RUN_IDENTITY.json. The version 1 record contains a
completion payload and its canonical JSON SHA-256: timestamp, request paths and
receipt hashes, completion summary, final source/rule hashes, frozen-plan hash
and selected plan rows. It retains review counts, warnings and referenced
evidence hashes. Full temporary artifacts are not archived. Commit the new
record in the same commit as the reviewed work; the command performs no Git
operations. Existing runs without bound coverage cannot be backfilled here.

An exact retry matches application/check paths, scope and the three original
application-plan/application-receipt/check-receipt hashes. It returns
`previously_recorded`, preserving bytes and timestamp even after later source
changes. This acknowledges historical completion and performs no fresh source
validation. Those three artifacts must still exist for retry; use `status`
when they have been removed. Changed requests or receipts fail. Another
application path cannot overwrite an existing run identity.

`just completion-ledger status` reports saved runs and unique completed unit
IDs/counts grouped by frozen-plan hash. Two runs covering the same unit retain
their separate results and earn one combined unit credit. Different plan hashes
are separate inventories. Inspection validates stored record digests and unit
accounting without consulting original artifacts or today's source. An empty
ledger means no runs have been recorded through this command, not that no
translation work has happened. Corrupt records fail inspection.

Recording and inspection use the shared application/check lock. Publication
flushes a complete temporary file and creates the final name without replacement;
interruption cannot expose partially written JSON or overwrite prior history.
As with existing publication helpers, directory metadata is not fsynced, so
this is not a power-loss durability guarantee. External uncoordinated writers
remain outside the shared lock; observed drift is rejected. Digests detect
corruption, not intentional rewriting with recomputed hashes. Saved history
does not certify current source or automatically advance the queue.

## Progress projection

`just progress-report [--json]` combines the editorial baseline with completion
records and reports the queue in frozen-plan order, required units before
optional units. `--write` replaces exactly the single section between
`<!-- pass6-progress:start -->` and `<!-- pass6-progress:end -->` in STATUS.md.
Missing, duplicate or reversed markers fail. Other bytes, including older manual
run rows and deferred items, remain unchanged. An unchanged section is not
rewritten. The projection does not launch work or change source.

progress/pass6/baseline.json version 1 records kind editorial_baseline, rationale,
plan path/hash, explicit completed/optional unit IDs, and a source document's
Git commit/path/hash. The anchor must be reachable from HEAD and its document
must match. This baseline is reviewed editorial credit, not retroactively
verified completion evidence. The initial baseline preserves 718 required units
through run43, including the explicit empty Morrowind topic unit, and leaves
738 required and 189 optional units. Its provenance is STATUS at 479cfbd0.

The baseline, current plan and all ledger selections must agree; foreign units,
changed plan hashes or altered selected rows fail. Unit credit is the union of
baseline and ledger IDs. JSON reports all remaining IDs, exact run commit hashes,
the inspected HEAD and input hashes. Markdown summarizes families and next units.
The baseline hash does not prove its editorial assertions; its rationale and
anchored history remain reviewable in Git.

Commit lookup requires HEAD to contain the exact current record bytes, then
finds their earliest reachable occurrence at that record path. Untracked,
staged-only or modified records remain pending commit. This lookup never writes
the record or creates a commit. After committing a completion record, rerun
the report; the next --write refresh fills its STATUS commit cell automatically.
Old manually maintained placeholders are outside this operation.

Inspection and writing use the shared application/check lock. Writing rechecks
the projection's input hashes, HEAD and original STATUS bytes before atomic
publication. Observed external edits fail without overwriting them; external
writers must still coordinate. Directory metadata and uncoordinated edits in
the final publication window retain the existing atomic helper's limitations.
