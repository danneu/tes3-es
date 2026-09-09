# Incremental pass 6 run automation

## Problem, outcome and evidence

TODO item 3 removes repeated run administration while preserving translation
judgment and review stops. The run must survive a switch between Claude Code
and Codex without losing completed work or treating missing review as approval.
The project owns run state; an execution tool supplies work to that state.

Current position (2026-09-08):

- Isolated preparation and Claude journal collection are implemented in
  `scripts/pass6/prepare_run.py` and `scripts/pass6/collect_run.py`, with nine
  behavioral tests. Preparation records input fingerprints, frozen-plan
  selection and deduplicated chunks. Collection preserves report provenance
  and exposes missing results, retries and interrupted journals.
- The preparation trial `tmp/runs/run30-prep1/` contains 20 chunks and 582
  items. It is separate from the actual run 30 and must not acquire that
  run's results merely because its unit names or counts match.
- Actual run 30 used Claude Workflow for every rewrite and 17 verifiers.
  After Claude credits ran out, the owner authorized Codex to finish the
  three missing verifiers directly. All disputes were adjudicated and the
  run is applied and validated; Tribunal dialogue and journals are complete.
- Run 30 required custom scripts to join reviews and apply 20 chunks plus
  a 14-record sweep. Three original accepted counts were overstated by five
  in total. Seven exact link overrides needed approval, and post-review
  edits included a topic rename and accent normalization. Evidence is in
  `scratch/20260908-run30-adjudication.md` and DECISIONS 82-84.
- `checks.sh` and the application pipeline can hide command failures.
  Existing collector reports describe saved results, not approval of current
  file contents. Neither helper is a reliable run-completion gate.

## Decision and next increment

Use a project-owned, versioned run format that both imported Claude results
and directly recorded agent work can populate. Preserve source artifacts and
execution provenance; normalize their meaning at the project boundary.
A Claude journal is an input to this format, not the authority for whether
all work is complete. Tool or model identity does not confer approval.

The next increment provides registration/import and a read-only status report.
It accepts an existing prepared run or an explicitly identified legacy run,
imports saved Claude review results, and records direct writer/reviewer work
against the same contract. It reports unfinished or blocked work without
launching models, editing translations, or claiming application completion.
Existing Claude workflow arguments and collection commands remain usable.

The observable status distinguishes missing writing, missing verification,
unresolved decisions, stale evidence and a review-complete candidate. A
review-complete candidate still needs fresh application checks. An agent can
use the report to select the next eligible task; it is not a scheduler.

## Shared run contract

- **Run inputs.** A run identifies its brief, source basis, exact chunks and
  target membership. Target identity includes scope, record type, ID, field
  and DialogueInfo topic. Preserve the existing batch metadata and protected
  exclusions. Paths and matching counts alone do not establish identity.
- **Work evidence.** Each writer or verifier result identifies the exact
  input and output content it covers, its role, execution origin and available
  source evidence. A verifier records the writer output it reviewed. Imported
  history retains its original reports, including inaccurate claimed totals.
- **Coverage and accounting.** Validate output membership against each chunk:
  missing, extra and duplicate targets prevent completion. Accepted, corrected
  and disputed membership must be disjoint and account for every target;
  accepted entries may be derived from the validated remainder. Display any
  disagreement with provider counts. Do not silently discard foreign results.
- **Decisions.** A review dispute remains unresolved until a recorded decision
  identifies the target, chosen text, rationale and supporting context. Record
  owner authorization when project policy requires it. Reviewed link overrides
  identify exact targets, links and reasons; a chunk-wide force flag is not
  evidence that every failure is approved. Shared state records judgment;
  it does not perform it or relax GUIDELINES.
- **Changes after review.** Changed inputs or outputs cannot silently inherit
  prior verification. A later adjudication or explicit reviewed amendment may
  supersede a result while preserving its provenance. Topic renames need an
  explicit identity reconciliation; do not equate records by ID alone.
- **Retry and handoff.** Importing the same evidence again is harmless. Distinct
  conflicting results remain visible until explicitly superseded. Interrupted
  registration preserves prior usable state and cannot publish partial success.
  A tool switch preserves completed work and exposes the same unfinished tasks.
- **Historical limits.** Missing original artifacts or fingerprints are reported
  as unavailable evidence, never invented. Such records may document historical
  work but cannot authorize fresh application. Importing an applied legacy run
  does not schedule it for reapplication.
- **Separation of stages.** Registration and reporting do not change `src/`,
  original workflow files or project tracking documents. Verification, decision,
  application and check evidence stay distinguishable. No saved dry-run result
  alone proves current source safety or run completion.

## Next stopping point and proof obligations

The first implementation ends with an inspectable shared run report and
behavioral tests. Demonstrate:

1. Existing preparation guarantees remain intact: fresh source extraction,
   frozen selection, protected exclusions, cross-family deduplication and
   topic-aware identity. Reuse `tests/test_prepare_run.py` and
   `tests/test_batch.py` for the behavior already covered there.
2. Claude import and direct registration yield equivalent coverage/status for
   equivalent evidence. Preserve provenance and reconcile incorrect provider
   totals against actual target membership; distinguish records sharing IDs.
3. Missing or conflicting work, changed artifacts and unavailable historical
   evidence cannot appear review-complete. Recorded decisions and amendments
   resolve only the work they explicitly cover.
4. Retry, interruption and switching the supplying tool preserve prior evidence
   and expose unfinished work without mutating source or upstream artifacts.
   Retain existing journal-tail and missing-result tests as importer evidence.
5. Replay run 30's saved mixed-tool artifacts in a new isolated import: show
   the 17-plus-three reviewer coverage, all 582 input targets, corrected
   accounting and the distinction between review and later adjudication.
   Report gaps in historical evidence honestly; do not rerun models or apply
   text to make this demonstration pass. Keep the preparation trial separate.

Inspect this report before extending the format to control source writes.
Bloodmoon remains the next translation run, not part of this increment.

## Later increments

1. Reliable checks: preserve full logs and command exit statuses, verify the
   required result thresholds, and tie outcomes to the checked source state.
   Any required failure prevents a successful completion report.
2. Reviewed application: consume explicit approved artifacts and exact override
   reasons; preflight the full selection, apply serially, and record enough
   evidence to reconcile partial progress before resuming. Sweeps and topic
   renames remain explicit reviewed operations using existing project tools.
3. Bookkeeping: derive a completion draft and STATUS counts from validated
   evidence, with an unambiguous committed-run reference convention.
4. Optional execution adapters: automate launch/resume only through a verified
   interface. The shared format must remain useful with manual task execution.

These are review boundaries, not a commitment to implement all stages before
using the next increment.

## Non-goals, accepted risks and rejected ideas

- No replacement for Claude Workflow, automatic provider selection, concurrent
  task scheduler, model API integration or automatic translation in this slice.
- No change to translation-quality rules or blanket model authorization. The
  existing Claude writer setting remains compatible; direct work records the
  actual provider/model where known and follows session authorization.
- No application, checks runner, STATUS generation, spell allowances or commits
  in the first slice. No glossary matching, topic graph or mod-layer expansion.
- Legacy evidence may remain incomplete. Keeping that limitation visible is
  preferable to fabricating provenance or repeating completed translation work.
- Full quests/books remain research obligations under GUIDELINES; storing a
  review note is not proof that its linguistic judgment is correct.
- Reject coupling the run lifecycle to Claude cache keys or local conversation
  paths: a credit limit or tool switch must not strand the project's work.

## Implementation discretion

Command names, file layout and internal organization are implementation choices.
The versioned external format and its documented example belong with the first
implementation; later-stage fields need not be designed in advance.


## Shared evidence checkpoint (2026-09-08)

Implemented `just run-state` with prepared or legacy registration, historical
Claude collection import, direct writer/verifier events, targeted amendments
and read-only JSON/Markdown status. The version 1 contract and examples are
in `docs/run-state.md`. Atomic publication preserves prior state on failure;
input/output changes, conflicts and incomplete evidence block readiness.

The isolated `tmp/runs/run30-shared1/` replay imports 17 Claude and three Codex
reviews: 582 targets, derived counts 519/47/16, and 16 unresolved disputes
before importing adjudications, zero afterward. Historical content bindings
remain unavailable, so the report deliberately does not mark it fresh review
completion or schedule reapplication. Original artifacts and src/ are intact.

Thirteen new behavioral tests cover handoff, membership and topic identity,
count reconciliation, decisions, explicit rename mappings, stale evidence,
retry conflicts, interrupted publication and read-only reporting. The full
102-test suite passes. This is the planned report-inspection stopping point;
reliable checks, application and bookkeeping remain unimplemented.

## Live trial checkpoint (2026-09-08)

After report inspection, the owner authorized a small direct-Codex trial.
Run 31 completed frozen unit bm-quest-01: one chunk, 25 independently accepted
targets, no corrections or disputes, 21 changed fields and four unchanged.
Source readback matches all 25 final fields; lint, typecheck, spell and
variety report zero and all four plugins build. DECISIONS 86 and
scratch/20260908-run31-review.md record context and exact exceptions.

Shared state correctly progressed from missing verification to a complete
review candidate with separately recorded decisions. After application, it
marks the original source basis stale as designed. Keep the pre-apply report
and separate application receipt; version 1 cannot report an applied run.

The trial needed six manual English-source recoveries, per-record context
commands, handwritten registration specs and separate application/check
receipts. Do not grow a launcher yet. The next increment is reliable checks
with logs, statuses and thresholds; reviewed application then needs to
distinguish its intended source transition from unrelated drift and record
exact exceptions. Empty-English visibility and batch context remain concrete
follow-ups. Stop here to take inventory before implementing those increments.

## Reliable checks increment (2026-09-08)

`just run-checks` replaces the old checks wrapper's filtered pipelines with
sequential commands and retained stdout/stderr, exit codes and metrics.
Success requires all five commands to succeed and the existing required
thresholds: no name/rank glossary issues, type mismatches, unknown words or
variety hits. Prose glossary findings remain visible. Missing or malformed
checker output cannot count as zero findings.

Each attempt owns a new directory and a versioned receipt. Source and checking
rules are fingerprinted before/after; input drift prevents success. Read-only
status rechecks those bindings and log hashes. Interrupted attempts stay
incomplete; retries use new directories. Runner invocations share a lock;
independent alignment and source-writing commands must still remain serial.

Proof obligations include command failures followed by success, zero-exit
findings, malformed summaries, name versus prose thresholds, drift during
execution, added/deleted inputs, changed rules/logs, interruption, retries,
CLI exit status and runner exclusion. The existing strict build recipe must
also demonstrate that an early plugin failure prevents later plugin work.
Its shell already uses `-euo pipefail`; no build recipe rewrite is needed.

This receipt is check evidence, not review approval or an applied-source
transition. External English masters and installed dictionary/tool versions
remain environment dependencies, not fully pinned receipt inputs. Reviewed
application and bookkeeping remain the next increments. Stop after fixtures
and one real repository check run pass.

Checkpoint: all 114 tests pass, including 12 new runner fixtures. The live
`tmp/checks/run31-runner1/` attempt passes every command and threshold;
read-only status confirms unchanged input/log bindings. No translation source
changes were needed. The old shell entry point now delegates to the runner.

## Reviewed application checkpoint (2026-09-08)

`just apply-reviewed` preflights an entire fresh reviewed run before creating
an inspectable plan; explicit application then writes its files serially.
This increment supports core DialogueInfo.text and Book.text. Renames,
scripts, other fields, and source-restored placeholders stay separate
reviewed operations rather than acquiring a blanket force exception.

Preflight verifies target identity, complete source inventory, agreement of
plugin copies, protected exclusions and existing batch checks. Only exact
link drops recorded in a final-text amendment can override the link guard.
Books retain exact markup; other protected phrases cannot disappear. A
failure anywhere prevents the whole source application from starting.

The immutable plan binds review artifacts, source/rules and complete file
snapshots. Atomic per-file replacement and readback avoid partial JSON files.
Read-only status distinguishes original, applied and unexpected bytes; a
retry skips applied files and continues originals, refusing unexpected edits.
Progress counters do not decide whether a write landed. Checks and application
share a lock; other writers still require coordination. No automatic rollback
or modification of the original review evidence occurs.

Fifteen new fixtures exercise preflight refusal, exact exceptions, duplicate
IDs across topics, every plugin copy, protected records, unsupported changes,
source/rule/evidence drift, snapshot corruption, interruption after publish
but before receipt update, harmless retry, atomic write failure and CLI/lock
behavior. All 129 tests pass. An isolated copy of run 31 data applies 24
previously reviewed targets (20 changed fields, eight files), checks readback
and repeats application harmlessly. Its one direct placeholder restoration
is intentionally excluded; this fixture is not a new translation review.
Artifacts: `tmp/run31-application-fixture/` and `tmp/application-replay.py`.

Live repository checks pass in `tmp/checks/application-runner1/`; no live
translation changes were made. New Python helpers and tests have explicit
annotations, and AGENTS records the owner's typed-Python preference.
Bookkeeping remains the next increment: join application and validation
evidence into a completion draft without treating either alone as approval.

## Completion draft checkpoint (2026-09-08)

Join the saved pre-apply review, complete applied source transition and passing
validation over exactly the same source/rule basis. Refuse partial application,
missing or altered evidence, failed checks and changes during inspection.
Preserve review counts, resolved-decision accounting and application warnings.
Do not mutate review state or infer frozen-plan unit coverage from chunk count.

`just complete-run` prints a summary and STATUS row draft; JSON includes exact
evidence hashes. Scope is editorial input, units remain blank, and commit is
pending. Automatic STATUS/queue updates and launch remain later increments.
Tests cover the full join, stale pre-apply checks, partial/no-op applications,
resolved disputes, missing/foreign/failed checks, evidence corruption, missing
log inventories, metric disagreement, concurrent mutation and the shared lock.

Checkpoint: all 138 tests pass, including nine completion fixtures. Live
repository checks pass in `tmp/checks/completion-runner1/`: lint name/prose,
typecheck, spell and variety are zero; all four plugins build. No translation
source changes were made. The next operational proof should be a small fresh
translation run through this path before expanding automatic bookkeeping.

## Full-path live trial: run 32 (2026-09-08)

The fresh `bm-quest-02` unit completed with direct Codex writing and independent
verification: 28 accepted, zero corrected/disputed; 21 changed fields across
five files, seven no-ops. The writer and verifier read complete quest context.
No manual exception, out-of-batch sweep or code change was needed.

Prepared input, registered review, application snapshots/readback, passing
checks and the completion summary are all under `tmp/runs/run32/`.
`just complete-run` returned complete against the live source and check basis;
its draft supplied the correct verifier counts. Editorial bookkeeping filled
one frozen-plan unit and advanced the queue to `bm-quest-03`. The original
review basis remained intact after application.

This proves the ordinary prose path on live data. Launch and automatic
queue/commit bookkeeping remain incomplete. The only new friction was quoted
NPC IDs lost by the existing `just ctx` recipe; the direct Python entry point
worked. Fix that small issue separately before adding more run automation.

## Exact-link and companion live trial: run 33 (2026-09-08)

After the separate quoted-ctx fix, bm-quest-03 completed with 28 accepted
targets and one separately reviewed invitation twin, all accepted. The
asesinado mistranslation triggered preflight refusal; an exact link amendment
then permitted the reviewed correction while preserving the remaining guards.
Combined application changed 22 fields in three files; seven were no-ops.
All required checks passed and complete-run recognized the same transition.

One frozen unit receives credit despite two chunks and 29 targets. The
companion's original English, Spanish and branch context were checked before
registration. A derived manifest retained the original preparation basis and
left the original artifacts intact. This still required one-off typed Python:
a supported companion preparation operation is the next concrete way to reduce
manual work without hiding added scope or altering unit coverage. Launch and
automatic queue/commit bookkeeping remain pending. Audit and decisive English
IDs: scratch/20260908-run33-review.md; receipts: tmp/runs/run33/.

## Companion preparation checkpoint (2026-09-08)

Extend fresh preparation with explicit companion requests and reasons. Extract
current source context through the normal batch path, require exact dialogue
topics, respect exclusions and reject conflicting copies. Deduplicate against
unit targets, chunk additions normally, fingerprint the request manifest, and
report companions separately without increasing frozen-unit credit.

Use a new run directory with the original ranges and --companions FILE; leave
previous preparation and review evidence intact. This avoids a second mechanism
for mutating active review state. Every resulting chunk needs the normal writer
and independent verifier. No implicit relationship discovery or source writes.

Checkpoint: 150 tests pass, including eleven companion fixtures covering exact
identity, source context, deduplication, chunk limits, unsupported/unavailable
requests, protected records, copy conflicts, manifest drift, existing artifacts
and shared-state review requirements. The preparation-only run33 replay in
tmp/runs/companion-trial1/ produces 29 targets in two chunks and one frozen
unit; its state reports both writing and verification missing. The quoted
manifest path also passes through the just recipe intact.
Required checks pass in tmp/checks/companion-preparation2/: zero lint name/prose,
type, spell and variety findings; all four plugins build. No translation changed.

## Companion translation trial: run 34 (2026-09-08)

The next fresh unit, bm-quest-04, needed four external twins. --companions
prepared these explicitly from source, retaining reasons, separate chunks and
one frozen-unit credit. The writer and independent verifier accepted all 27
targets. Two missing English lines were recovered by exact source signatures;
one deliberate spelling allowance preserves Ulfgar's interrupted death speech.
Final preparation retained identical chunk bytes, and fresh registrations
recorded the verifier's explicit approval with that allowance.

Application changed 25 text fields across seven files with no warnings, link
waivers or manual source edits. All required checks passed; complete-run joined
the review and applied/check basis. Evidence: tmp/runs/run34-final/; source
findings and inventory: scratch/20260908-run34-review.md. Earlier preparations
remain intact and must not be reapplied. Result registration and automatic
launch/bookkeeping remain the unfinished infrastructure work.

## Current-path translation trial: run 35 (2026-09-08)

After the Spanish filename migration, fresh preparation and alignment selected
36 bm-quest-05 targets with no missing source paths. Independent review accepted
all 36; an exact-link amendment corrected Tharsten's plural voice. Application
changed 30 text fields in six current-path files; checks and completion passed.
No infrastructure fix or companion expansion was necessary. Evidence:
tmp/runs/run35/ and scratch/20260908-run35-review.md.

Direct result registration still uses a per-run typed Python wrapper for output
hashes, parent IDs and report binding. A supported registration helper is the
next recommended infrastructure increment; launch and editorial bookkeeping
remain separate unfinished work.

## Direct result registration helper (2026-09-08)

Add run-state record for ordinary writer/verifier results, sharing existing
validation and atomic persistence. Derive hashes from saved inputs and current
output; require an explicit writer event for verification, plus origin,
research references and classification report. Do not infer review, resolve
conflicts or extend scope. Refuse stale/historical evidence and superseded or
foreign parents; keep explicit specs for amendments and superseding attempts.
Research references retain their existing narrative-evidence limitations.

The actual just recipe must preserve argument boundaries. A fresh mechanical
trial of already-completed bm-quest-05 registers writer evidence and correctly
stops at missing verification, with no application or queue credit. Tests cover
ordinary handoff, retries, stale inputs/outputs, concurrent source drift,
conflicts, report/target validation and real just forwarding. Required project
checks complete the stopping point. Launch and automatic bookkeeping remain.

Checkpoint: all 171 tests pass, including 15 direct-registration fixtures.
Required lint/typecheck/build/spell/variety checks pass in
tmp/checks/direct-record1/. The live trial retains one writer event after retry
and reports missing verification. No source or queue unit changed.

## Direct registration translation trial: run 36 (2026-09-08)

bm-quest-06 plus one explicit curse-journal companion completed ordinary
writer/verifier registration through run-state record. Both exact writer events
were assigned before verification. Independent review accepted 30 targets and
corrected four, with no disputes. Two missing English lines were recovered by
topic plus exact signatures; one unmatched directions line stayed unchanged
with corroborating English context.

Application initially refused an accidental robado match, then passed with an
explicit exact-link amendment supported by separate speaker/quest audits.
It changed 30 fields across seven files; one frozen unit is credited. Research
and receipts are under tmp/runs/run36-expanded/; the tracked audit is
scratch/20260908-run36-review.md. The initial preparation remains intact.

No ordinary result wrapper was needed. The remaining exact-link amendment
still required a per-run typed Python spec wrapper; a supported narrow command
is the next recommended increment. It must retain explicit parent, target,
final text, dropped-link set and evidence without inferring safe exceptions.
Launch, special application operations and editorial bookkeeping remain pending.

Validation: lint name/prose, typecheck, spell and variety all report zero;
all four plugins build. checks1/ and complete-run confirm matching reviewed,
applied and checked evidence. No implementation changed, so the previously
passing 171-test suite was not rerun for this translation-only change.

## Exact-link amendment helper (2026-09-08)

run-state amend-links records one explicit link decision for unchanged reviewed
DialogueInfo.text. Parent evidence supplies the complete text and output;
caller supplies target, actual dropped links, reason, origin, research and an
explicit source-settled/owner-authorized declaration. Use the existing vocabulary,
registration validator, lock and atomic save. Require a fresh completed review,
refuse new branches from an old parent, and preserve exact retries. Book text
has no dialogue hyperlinks and is excluded. Do not infer accidental matches,
resolve disputes, change output text or apply sources.

The structural trial in tmp/runs/link-amendment-trial1/ reproduces a dropped
superviviente match on current completed run36 text. Preflight refuses before
amendment and passes after; exact retry preserves state bytes. The trial is
mechanical fixture evidence only, with no source writes or queue credit.
Tests cover target identity, exact drops, explicit authority, stale evidence,
conflicts, chained decisions, retry/failure persistence, concurrent drift and
application. Required checks pass in tmp/checks/amend-links1/.

Next practical use: prepare run37 (bm-quest-07), using the helper if research
requires an exact-link exception. Explicit registration remains for text
amendments and other advanced evidence; launch and bookkeeping remain pending.

Checkpoint: all 188 tests pass, including 17 behavioral amendment tests.
The application integration test exposed an unsupported Book exception;
narrowing the helper to dialogue resolved it without changing application.
Tests also confirm live vocabulary, accents and word boundaries. Required
checks pass with no stale inputs; no translations changed.

## Exact-link translation trial: run 37 (2026-09-08)

bm-quest-07 plus three explicit BM_Draugr journal companions completed the
project-owned path: 25 independently accepted, no corrections or disputes,
25 changed text fields across 12 files. Full source context supports the
Aesliip chronology, the lake-fire omen and one recovered English line whose
cell filter was translated. One frozen unit is credited; journal units remain
queued. Research, application1/, checks1/ and completion.md are under
tmp/runs/run37-expanded/; the tracked audit is scratch/20260908-run37-review.md.

Two successive preflight refusals identified trabajo and matarme drops.
Independent speaker audits prove those topics have no responses for Korst and
Aesliip respectively. run-state amend-links records each exact decision on the
unchanged verified output, without specs or copies. The final preflight and
application pass. Lint name/prose, typecheck, spell and variety all report zero;
all four plugins build. No implementation changed; the previously passing
188-test suite was not rerun.

The next concrete infrastructure recommendation comes from a failed ctx read
during expanded preparation: align.py writes the live table in place, exposing
an incomplete row to an overlapping reader. The context lookup was successfully
retried before writer finalization; the independent verifier's 25 reads all
succeeded. Coordinate preparation with readers, then make alignment publication
atomic, considering candidate/cache consistency and preservation of old data
on failure. Launch and automatic bookkeeping remain pending. Next translation
unit: bm-quest-08.

## Atomic alignment publication (2026-09-08)

Address run 37's partial-table read by staging complete files and replacing
paths atomically. Publish the candidate sidecar first and main table last;
bind candidates to the main bytes and have ctx parse/hash the same snapshot.
Mismatches omit suggestions with a warning; legacy sidecars warn that they
are unbound. The pair is not a transaction, and producers/source writers still
need coordination. Failed main replacement retains the previous table.

Key twin caches by supplied row content and replace cache files atomically.
Retain existing alignment schema and consumer parsing through a shared stream
parser; add only the sidecar binding column. No translation or queue change.
Behavioral validation covers old/new complete reads, staging/replacement
failures, candidate consistency and cache correctness under stale path metadata.
Live trial and checks are recorded in STATUS. Launch/bookkeeping remain pending.

Checkpoint: independent code review found no blockers. All 201 tests pass,
including 13 new behavioral tests. Full-corpus trial reads five complete
snapshots while 45,352 fields are republished; main bytes remain identical,
461 candidate topics are bound and all 8,850 source files remain unchanged.
Injected failures and differing generations are exercised in isolated tests.
Required checks pass in tmp/checks/atomic-alignment1/; no translation changes.

## Read-only next-work recommendations (2026-09-08)

Add run-state next, with human and JSON output, as the next step toward launch
automation. Derive actions from existing review evidence: write, verify an
explicit writer event, resolve exact outstanding decisions, blocked, or ready.
Recommend preflight only for a wholly ready run. Global historical/stale inputs
or any active stale output block scheduling; local conflicts retain independent
work elsewhere. Include saved input/brief hashes and exact parents, never an
implicit newest attempt. Recheck observed state/evidence drift before output.

No writes, launch/provider choice, work reservation, approval inference,
application or receipt discovery. Applied runs retain their original stale
review basis. Test interrupted and mixed states, conflicts/superseding attempts,
dispute amendments, stale lone writers, drift and read-only CLI behavior.

Checkpoint: 219 tests pass, including 18 new behavioral tests. Independent
review found no blockers. Required checks pass in tmp/checks/next-action1/.
The fresh next-action-trial1 preparation reports write for 22 bm-quest-08
targets, then verify after a mechanical unchanged writer result is registered.
Its exact parent/hash is retained and next leaves state bytes unchanged. No
independent verification, source application or queue credit is claimed.
Completed run37 remains blocked from its original stale basis. Next increment:
use these recommendations to supply explicit writer/verifier launch tasks.

## Explicit direct-agent handoffs (2026-09-08)

Generate a read-only task for one explicitly selected write/verify chunk.
Bind run identity, state snapshot, original chunk, current input, brief and
exact writer parent. Carry the full-context research and independent verification
rules plus complete result/report requirements. Reject stale, historical,
conflicted, unresolved or ready selections and observed drift. The orchestrator
assigns agents and new output paths, rechecks freshness and registers results.
No provider choice, launch, reservation, approval or application is introduced.

Validate actual CLI read-only behavior, exact writer-parent selection, original
batch availability for reviewers, reused topic identities, ineligible selections
and snapshot drift. Exercise a live prepared handoff without granting review
approval or unit credit. The next translation remains bm-quest-08.

Checkpoint: 232 tests pass, including 13 handoff tests and an exact-topic
registration round trip. The live mechanical 22-target verifier handoff has
matching parent/artifact bindings and unchanged state. Required checks pass
in tmp/checks/task-packet1/. Use fresh run 38 to exercise these handoffs in
actual translation next.

## Run 38: generated handoffs in live translation (2026-09-08)

Fresh bm-quest-08 preparation produced one 22-target chunk. Generated writer
and verifier tasks bound the original batch, brief and exact current writer
event. Both roles independently researched the full BM_Draugr context. Final
review accepted 19 and corrected three agreement errors, with no disputes.
Application changes 18 text fields across four files; four remain unchanged.
No companions or exceptions are needed; the original source metadata is intact.

The dry-run exposed overlapping cell/topic protection when poblado skaal hid
the separate Skaal match. Equally accurate aldea skaal preserves the link;
independent review corrected the writer's late agreement regression. Generate
both human and JSON task files for future handoffs to simplify hash inspection.
No new infrastructure increment is required before bm-quest-09 (run 39).

Checkpoint: application readback and complete-run pass with matching checks1
evidence. All required checks report zero findings and four plugins build.
No implementation changed; the previously passing 232-test suite was not rerun.

## Run 39: expanded Athellor review (2026-09-08)

Fresh bm-quest-09 preparation selected 14 targets. Independent full-context
research found a refusal-branch grammar and meaning error; expanded preparation
added one explicit companion with no inherited approval or extra unit credit.
Both chunks used generated human and JSON handoffs with exact writer parents.
Review accepted 14 and corrected one missing ancestros elfos topic link,
with no disputes. An exact source-settled descubrimiento amendment removes
an unrelated Falco/CO_8 match after initial preflight correctly refused it.

Application changes 14 text fields across five files, with one unchanged.
Snapshot audit preserves all other fields and English source hashes. Required
checks and complete-run pass. No implementation changed; the previously passing
232-test suite was not rerun. Next translation is bm-quest-10 (run40).

Inventory: human plus JSON handoffs worked without embedded-JSON parsing.
Existing helpers handled companion expansion, direct registration and the
exact exception without manual state specs. The ancestry correction supplies
a concrete case for the existing topic-graph TODO: preserving existing matches
does not catch a link already missing upstream. BM_Falmer100 attribution
remains in its queued journal review, with exact evidence in DECISIONS 104.

## Run 40: prophecy branches and spelling recovery (2026-09-08)

Fresh bm-quest-10 preparation selected 21 targets. Full-context research
identified one identical prophecy twin in the alternate quest branch; fresh
expanded preparation added it with no inherited approval or extra unit credit.
Both chunks used bound writer/verifier handoffs. Review accepted 20 and
corrected two, with no disputes. An exact seguridad amendment removes the
unrelated Security-skill match from Korst's protective reward line.

First checks found valid redecorar missing from the dictionary. Independent
review confirmed an explicit spelling allowance. The orchestrator checked the
full basis and snapshots, restored only its seven exact source changes,
refreshed alignment and prepared application2 with the allowance. No saved
receipt was rewritten; application2 differs only in its spell-allow.txt basis.
The reviewed prose is identical. Recovery evidence and failed application1/
checks1 remain in tmp/runs/run40-expanded/.

Checkpoint: application2 changes 20 fields across seven files, keeps two
unchanged, and passes all required checks and complete-run with checks2.
No implementation changed; the previously passing 232-test suite was not rerun.
Next translation: bm-quest-11 (run41). Recommended next infrastructure work:
validate proposed spellings before application so dictionary gaps surface
before source writes. Allowances stay explicit and whole-corpus final checks
remain required. Design that bounded increment before implementation.

## Proposed spelling diagnostic (2026-09-08)

Check explicit proposed batch files before result registration and application
preflight. Reuse the corpus spellchecker's tokenization, dictionary and explicit
allowances/exclusions. Check complete es_new text, including unchanged entries;
retain exact topic-aware target locations and input/rule hashes in a read-only
JSON report. Unknown words return failure; malformed inputs, unavailable or
malformed dictionary responses and observed input drift cannot report success.

This is an early diagnostic, not review or application evidence. It does not
change source, register results, approve allowances or replace final corpus
checks. The orchestrator resolves legitimate dictionary gaps explicitly before
preflight; changed prose still follows normal independent review. Saved reports
describe their input snapshots and must be rerun after changes. Dictionary and
environment versions are not fingerprinted. No automatic rollback is added.

Validate spelling parity, accents and markup, explicit exclusions, duplicate
and reused-topic identities, malformed inputs/backend output, drift, read-only
behavior and CLI exit codes. Replay run 40's saved proposed text with and without
its allowance in an isolated rule fixture, without applying the completed run.
Then run the full test suite and required project checks. Translation queue
remains bm-quest-11; launch and bookkeeping remain separate increments.

Checkpoint: all 244 tests pass, including 12 new diagnostic tests. Independent
review found and verified fixes for parsing rules outside their captured snapshot
and accepting malformed dictionary status strings. The real es_ES replay of
run40's 22 proposed targets passes with current rules and reports exactly one
redecorar occurrence without its allowance in an isolated fixture. The actual
just recipe preserves a quoted filename. No translation or queue unit changed.
Required checks pass in tmp/checks/spell-batch1/: zero lint name/prose,
typecheck, spell and variety findings; all four plugins build. Next: exercise
the diagnostic in fresh translation run41 before application preflight.

## Run 41: early spelling diagnosis in live translation (2026-09-08)

Fresh bm-quest-11 selected 20 targets. Both roles independently identified one
identical alternate-branch prophecy twin; expanded preparation added it with
fresh review and no extra frozen-unit credit. Full English quest/speaker/script
research restores Dulk's loyalty, Krish's takeover and the red moon. Review
accepted 20 and corrected punctuation in one, with no disputes.

Both proposed-spelling diagnostics found lamebotas for English suck-up. The
orchestrator recorded the independently supported allowance before preflight;
the final diagnostic passed. Application1 changes 21 fields across five files
with no exceptions or warnings. It binds the settled rule from the start, with
no restoration or replacement receipt. No implementation changed; the previously
passing 244-test suite was not rerun. Next translation: bm-quest-12 (run42).
The new helper handled the concrete failure it was designed for; no new
infrastructure increment is required before the next translation unit.
Checkpoint: all required checks and complete-run pass for application1/checks1;
zero lint name/prose, type, spell and variety findings, all four plugins built.

## Run 42: repeat the supported translation path (2026-09-08)

Fresh bm-quest-12 selected ten targets. Both roles used generated handoffs and
independent full-context research; all ten were accepted, with five changed
and five retained. No companions were needed. One exact-link amendment removes
an Almalexia-only topic match from Dulk's instruction to stop Krish.
Proposed-spelling diagnostics pass without an allowance. Application1 changes
five fields across three files; its typed audit confirms only reviewed text
changes and unchanged English masters. No implementation changed or new
workaround was needed. Next translation: bm-quest-13 (run43); launch and
automatic bookkeeping remain separate infrastructure increments.
Checkpoint: application1/checks1 pass complete-run; lint name/prose, type,
spell and variety report zero, and all four plugins build. No implementation
changed; the previously passing 244-test suite was not rerun.

## Run 43: keep repeated armor responses consistent (2026-09-08)

Both roles independently identified nine identical-English bear-armor twins
alongside the 26 selected wolf-armor targets. They paused before fresh expanded
preparation; original chunk and English master hashes stayed identical, with
no reused review approvals. Generated handoffs covered both new chunks.
Full quest, NPC, price-list and script research supports all 35 accepted
rewrites, with no corrections or disputes. Matching response families remain
identical. Early spelling and dry-runs pass without allowances or exceptions.
Application1 changes 35 text fields in two files; typed audit/readback confirm
the reviewed changes. No infrastructure workaround is needed. Next translation:
bm-quest-14 (run44); launch and automatic bookkeeping remain pending.
Checkpoint: application1/checks1 pass complete-run; lint name/prose, type,
spell and variety report zero, and all four plugins build. No implementation
changed; the previously passing 244-test suite was not rerun.

## Bound unit coverage for bookkeeping (2026-09-08)

### Problem and decision

Completion currently proves reviewed targets and checked source changes, but
leaves frozen-unit credit editorial. Chunk counts cannot stand in for units:
preparation splits large units, deduplicates overlapping selections and adds
companions without extra credit. Before automating queue updates, preserve
the selected units and their extracted membership as preparation evidence.

### Contract

- New preparations bind exact selected frozen-plan rows and topic-aware
  per-unit extracted targets to their review identity. Overlapping membership
  and empty selections remain explicit; companions receive no unit credit.
- Successful completion reports the exact units and fills the STATUS draft's
  unit count only when that evidence covers the reviewed run. Missing,
  conflicting, foreign or changed bound coverage cannot yield unit credit.
- Existing preparations and applications retain their current behavior, with
  coverage explicitly unavailable. Do not infer it from filenames or add
  evidence retroactively to completed runs.
- Existing application, check and read-only completion guarantees continue
  to apply. Coverage describes the selected extraction under its protections,
  not a new claim that every record in a whole quest or topic was reviewed.

### Proof obligations and stopping point

Prove exact unit accounting through preparation, independent review,
application and passing checks. Exercise overlapping units, reused dialogue
IDs in different topics, companions, empty units within a nonempty run and
unchanged reviewed text. Prove changed or inconsistent coverage cannot report
credit, and legacy completion still succeeds without inventing units. Retain
the existing tests for missing review, stale sources and failed checks.
Run all implementation tests and required project checks before committing.

Non-goals: persistent completion ledger, STATUS/queue writes, commit lookup,
historical backfill, all-empty run completion and agent dispatch. These remain
later increments. This stopping point establishes evidence those writes can
consume; the translation queue remains bm-quest-14 (run44).

Checkpoint: all 253 tests pass, including nine new coverage tests. The
end-to-end fixture proves three selected units, overlapping topic-aware targets,
an empty unit and one extra companion through unchanged reviewed application
and completion. Legacy completion retains a blank unit count. Drift tests
cover plan capture and changed bound artifacts. Required corpus checks pass
in tmp/checks/unit-coverage1/: zero lint name/prose, type, spell and variety
findings; all four plugins build. No translation or queue credit changed.

## Durable completion records (2026-09-08)

### Problem and decision

A live completion report becomes stale when later runs change source. Persist
one immutable historical completion record per run identity, only after fresh
completion and bound unit coverage pass. A read-only ledger report counts the
union of completed units separately for each frozen plan hash. Overlapping
runs retain their own review counts without increasing unique unit credit.

### Contract and proof obligations

- New records require current completed application, passing checks and bound
  coverage. Retain the run identity, selected plan rows, review totals, source
  basis and evidence hashes. Test refusal of incomplete, failed, stale and
  legacy-unbound results without publishing a record.
- Exact retries return the existing record without rewriting it or claiming
  current validation. Retry requires matching application/check receipt hashes
  and scope; conflicting requests fail. Test retry after later source changes,
  conflicts and preservation of the original bytes.
- Historical inspection works without original temporary artifacts or current
  source agreement. Validate record integrity and report unique unit credit per
  plan identity. Test overlapping runs, distinct plan hashes and corrupt records.
- Publication is atomic and cannot overwrite a prior record. Cooperating writes
  share the application/check lock; test contention and interrupted publication.
  Records live under progress/pass6/completions and are committed with the work.

Non-goals: STATUS/queue writes, commit lookup, automatic historical backfill,
translation edits or a claim that saved checks certify today's source.
Temporary evidence is referenced by hash, not archived in full. The Git history
is the durable review trail; the record digest detects corruption, not malicious
rewriting. Stop after tests, required checks and a logical commit. Queue
projection and commit bookkeeping are the following increment.

Checkpoint: all 266 tests pass, including 13 ledger tests. Historical reads
survive removal of source and temporary artifacts; retries preserve bytes,
overlap counts once, changed plan hashes stay separate, and failed/stale or
unbound completions cannot publish. Interruption and shared-lock tests pass.
All required checks pass in tmp/checks/completion-ledger1/: zero lint name/prose,
type, spell and variety findings; all four plugins build. The live status command
reports an empty ledger, correctly leaving manually recorded progress intact.
No source changes or historical completion records were created in this increment.

## Progress projection and commit lookup (2026-09-08)

Combine an explicit editorial baseline with durable completion records to
project the remaining frozen-plan queue. The baseline preserves the existing
STATUS credit through run43, identifies its source Git revision and plan hash,
and marks optional units explicitly. It is historical editorial evidence, not
an imported verification receipt. New records add set-union unit credit.

A read-only report is the default. Explicit --write replaces only one marked
STATUS section with queue counts, next units and ledger run rows. Existing
manual run history and deferred items remain outside that section. Require the
baseline and ledger selections to match the current frozen plan. Missing,
malformed, mismatched or changing inputs fail rather than reset progress.

Resolve each ledger record's commit from reachable Git history containing its
exact bytes, only when HEAD also contains those bytes. Otherwise show pending
commit. Never create commits or rewrite immutable records to insert hashes.
Baseline history must be reachable and its referenced document hash must match.

Prove baseline preservation, overlap/optional accounting, deterministic queue
order, baseline/plan/record mismatch refusal, exact committed versus uncommitted
record lookup, and repeatable STATUS updates preserving all surrounding bytes.
Retain atomic publication and shared-lock guarantees; test observed input drift
and interrupted publication. Validate the real baseline counts and full test
suite, then required checks and one logical commit. Historical run-row cleanup
outside the generated section and automatic Git commits remain non-goals.

Checkpoint: all 276 tests pass, including ten progress projection tests.
The live report reproduces 718 completed required units, 738 remaining and
189 optional; bm-quest-14 is next. A repeated --write preserves STATUS bytes,
and deferred text matches the prior commit exactly. Evidence:
tmp/progress-report-tests.log and tmp/progress-report-live.json.
All required checks pass in tmp/checks/progress-report1/: zero lint name/prose,
type, spell and variety findings; all four plugins build. No translation edits
or new ledger completions were made. Remaining loop work is launch integration
and special application operations; the normal bookkeeping path is available.
