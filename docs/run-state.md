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

## Record direct work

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
unresolved decisions must be zero. Caller-supplied scope, frozen-plan unit
coverage and the eventual commit still need editorial bookkeeping. Legacy
manual receipts are not upgraded implicitly. External environment dependencies
retain the check runner's limitations.
