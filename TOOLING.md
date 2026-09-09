# Tooling decisions

Tooling decisions: the why behind the scripts, the term store and the run
bookkeeping. Append-only, same numbering as DECISIONS.md (the two files share
one sequence; a number missing from one is in the other).

## 79. Terminology scope follows each translated field (2026-09-08)

Context: preparation for the structured term store requires distinguishing a
plugin's ownership from the terminology of text it inherits. The old alignment
discarded source paths and collapsed plugin copies before consumers saw them.
Decision: all four existing Spanish plugins belong to core. Additional layers
declare one parent and their source inputs explicitly. An unchanged Spanish
field retains its uniquely resolved parent's terminology scope; a changed or
new field takes child scope. DialogueInfo identity includes its topic.
Conflicting copies remain inspectable, and an ambiguous parent is an error.
English masters keep their declared load order. No translation is changed by
this infrastructure step.
Consequences: alignment carries layer, field scope, and exact source files.
Core readers and batch application preserve topic and copy identity. Legacy
terminology consumers reject non-core input until the JSON store cutover;
the four terminology TSV files remain authoritative for that next commit.
Status: applied.

## 80. Current terminology lives in scoped JSON collections (2026-09-08)

Context: current forms, rationale, prose allowances, reverse reservations and
name-fix instructions were spread across four TSVs and this history. The
TSVs also mixed inflections with sense alternatives and retained superseded
instructions. A verifier needs one inspectable answer before disputing a term.
Decision: `terms/<layer>/collection.json` is authoritative. Stable concept IDs
survive rendering changes; identical-policy spelling aliases share a concept.
Collections declare their source inputs and one parent. A child addition needs
a rationale, and an override replaces the complete definition with a reason
and decision reference. Lookup, lint, the generated decision index, name fixes
and glossary casing use the same validated definitions. This log remains
append-only history; its old TSV paths describe the workflow of their time.

The initial migration preserves explicit legacy matching lists: whole words,
case/accent folding and escaped-whitespace normalization. Inflections and
human qualifications do not silently add matching behavior. Overlapping senses
report non-enforcement until a supported selection rule exists. Unclassified
legacy variants, missing provenance and deferred work remain visible. Exact
term/direction/scope/type/ID/field/topic exceptions cannot exempt names.

Consequences: 310 glossary rows become 306 concepts, with 288 exact exceptions
and the separate Outlander reservation. The archived TSV bytes and the
line-by-line migration report preserve every row and note. Tower Shield's old
hyphen instruction stays inactive under entry 50; Resist Fire's instruction
stays inactive because its old form is already accepted by the current choice.
Two reused-ID Belt allowances are narrowed to the ring/boots topics identified
by their existing reasons, not expanded to every copy. The frozen comparison
preserves all nine existing prose findings, zero name/reverse findings, 255
used allowances and 33 stale allowances. No translation changes in this step.
`just term` is the writers' and verifiers' first stop for a settled rendering;
`just term-index` refreshes its decision links. TODO 1 closes; TODO 2 remains
open for sense selection and broader explicit matching, not the disproved
claim that Construct currently matches inside constructed.
Status: applied.

## 84. Run 30 preflight and validation follow-ups (2026-09-08)

Context: the complete preflight found two additional overrides explicitly
identified in the saved verifier notes but omitted from the initial dispute
list. Entry 83(4)'s five records are therefore not the entire override set.
Decision: also accept 21811258015411882 dropping "diamante" for the fabric's
"estampado de rombos", and 168302404413426767 replacing "juego de mesa ...
enano" with "vajilla dwemer", consistent with Detritus's dialogue and entry
78. The final set is seven exact records in four chunks, each checked before
any forced application. Add one exact Diamond forward exception for the
fabric-pattern journal entry; do not weaken the gemstone rule elsewhere.

Consequences: the build exposed a decomposed accent in 1624416215278124343;
normalize "Insulté" to composed Unicode so the Windows-1252 ESP encoder can
write it. No spell allowances are added. The migration test now freezes the
migration report's inventory and verifies each legacy rule in the live store,
while allowing post-migration terms and reviewed exceptions. Current store
sizes are not historical migration invariants.
Status: applied; final checks and run status are recorded in STATUS.md.

## 85. Project-owned review evidence across execution tools (2026-09-08)

Context: run 30 crossed from Claude Workflow to direct Codex verification
when Claude credits ran out. The owner approved continuing TODO 3 with shared
run state independent of the execution tool. Provider journals and output
filenames alone cannot establish which exact content a review covered.

Decision: record versioned run inputs, writer/verifier attempts and targeted
adjudications in a project-owned format. Bind direct work to exact input and
output hashes; preserve conflicting attempts until explicitly superseded.
Derive counts from validated target membership, retaining discrepant original
reports. A registered review does not apply translations or authorize force.
Research and owner-choice requirements continue to come from GUIDELINES.

Consequences: historical Claude collections and direct work use the same
registration/accounting contract. Missing original bindings remain explicit,
so historical imports cannot become fresh application candidates. The mixed
run 30 replay accounts for 17 Claude plus three Codex reviews, 582 targets and
519/47/16 derived counts; separate amendments record the resolved disputes.
Its original workflow, translations and preparation trial remain untouched.
No new blanket model authorization or model-launch interface is introduced.
Status: registration/reporting implemented; application, reliable checks and
completion bookkeeping remain later increments.

## 87. Required check evidence and thresholds (2026-09-08)

Context: the owner authorized the reliable-checks increment after the run 31
trial. The shell wrapper could hide command failures behind filtered output;
individual reporting tools can also exit zero with findings.

Decision: preserve each command's logs and exit code, and separately enforce
the required result thresholds. Lint consumes structured findings; name/rank
issues block completion while prose findings remain visible under the existing
commit rule. Type mismatches, unknown words and variety hits must be zero.
Missing/malformed summaries fail. A later success cannot erase an earlier
failure. The existing strict just build recipe already propagates failures.

Consequences: each attempt has a new directory, atomic versioned receipt and
source/rule fingerprints; changed inputs or incomplete execution cannot pass.
Read-only status checks current inputs and preserved logs. External English
masters and installed dictionaries remain environment dependencies; recheck
after environment changes. Check evidence neither approves translations nor
proves application, and does not update allowlists or shared review state.

## 88. Reviewed prose application and interruption recovery (2026-09-08)

Context: the owner authorized the application increment after reliable checks.
Run 31 showed that intended source changes need application evidence distinct
from review-state freshness, and that broad force flags mix unrelated risks.

Decision: preflight the complete fresh reviewed run into immutable file
snapshots and exact source/review bindings, then apply explicitly and serially.
Only core dialogue/book text is supported in this increment. Every plugin
copy must agree with the prepared text. Protected exclusions, exact topic
identity, placeholders and book markup remain enforced. A recorded amendment
may waive only the exact dropped links for its exact final text; other
failures cannot inherit that waiver. Renames, scripts and source-restored
placeholders remain separate reviewed operations.

Consequences: each source file is replaced atomically and checked by readback.
After interruption, source bytes determine whether it is original, applied,
or unexpected; retries skip applied files and refuse unexpected versions.
The application receipt does not imply validation succeeded, and the original
review state remains intact. Checks and application share a local lock.
No automatic rollback overwrites an intervening edit. Validation evidence and
the isolated real-data replay are recorded in STATUS and the run-loop plan.

## 89. Completion from matching evidence (2026-09-08)

Context: review, application and checks each establish a different part of a
run's outcome. The owner authorized the next bookkeeping increment.

Decision: a read-only completion command joins the saved completed review,
verified applied snapshots and passing checks over exactly the final source
and rule basis. It validates required logs and metrics again, retains warnings
and original verifier counts, and reports resolved disputes separately from
remaining decisions. It never makes the original review basis artificially
fresh after application.

Consequences: the result includes a STATUS row draft and optional evidence
hashes, not an automatic STATUS/queue edit or commit claim. Scope is editorial
input; chunk count cannot substitute for frozen-plan unit coverage. Changed
inputs or evidence require another inspection; changed external environment
requires fresh checks. Historical/manual receipts need their existing audit
path and cannot silently become current completion evidence.

## 92. Explicit companions during fresh run preparation (2026-09-08)

Context: run 33 needed one identical-English invitation outside its frozen
unit. The companion was reviewed normally, but preparing its input and a
combined manifest required one-off Python. The owner authorized a supported
preparation path and the next translation unit.

Decision: extend prepare-run with --companions FILE. Each request names an
exact core dialogue/book text target and a reason; dialogue requires its
topic. Extract current source context through the normal batch path, retain
protections and twins, and refuse unavailable/protected targets or conflicting
copies. Deduplicate against selected unit targets and chunk additions normally.
Bind the manifest to the preparation basis, preserve reasons in the inventory,
and give companions no frozen-unit credit.

Use a new run directory with the original ranges when research adds scope.
Do not edit an existing run, infer companion membership, inherit its approvals
or construct a parallel state-expansion mechanism. The prepared output enters
the existing writer/verifier/application path. The live run 33 replay prepares
29 targets in two chunks with one frozen unit and no source writes; new review
state correctly requires both chunks to be written and verified.

## 94. Preserve Spanish letters in source filenames (2026-09-08)

Context: the ASCII-only filename filter rendered búsqueda as b_squeda.
The owner requested Spanish characters specifically, after proving round-trip
correctness.

Decision: split.safe_name preserves áéíóúüñ and their uppercase forms in
addition to its existing ASCII set. Normalize labels to NFC before filtering
so composed and decomposed accents produce the same label. Other character
runs still become underscores; the 60-character cap and order prefixes stay.
rename_topic already shares this helper. Rename the 640 existing source
files with Spanish letters in their labels without changing any file bytes,
record IDs, translations or editor notes.

Before migration, all four plugins were tested in disposable trees: joined
JSON and built ESP bytes were identical before/after filename changes.
ESP decode, split using the proposed rule, join and rebuild also reproduced
identical ESP bytes. Evidence: tmp/spanish-filenames/, including moves.json
with before/after paths and content hashes. Behavioral tests cover the
Spanish whitelist, Unicode normalization, unsafe characters and split/join.
All 14 allowed lowercase/uppercase Spanish letters also survived a dedicated
JSON-to-ESP-to-JSON probe unchanged. All 156 tests and the required project
checks pass; the live build matches the pre-migration ESP bytes for each plugin.
Historical path-bound run evidence remains historical; fresh preparation and
alignment use the renamed paths. No terminology decision changes.

## 96. Ordinary direct-result registration without handwritten specs (2026-09-08)

Context: runs 31-35 used per-run Python to assemble run identities, input/output
hashes and verifier parent IDs. The owner authorized the next infrastructure
increment after run 35. Existing shared state remains the evidence authority.

Decision: add run-state record for ordinary writer/verifier results. Derive
identity and input hashes from saved state, hash the actual output, and pass
through the existing validator and atomic state save. A verifier must explicitly
name the writer event it reviewed and supply its classification report. Never
infer the newest writer or invent a review. Origin and research references are
required; these references remain narrative evidence, while the report content
is embedded in the event. The caller asserts the work covered the bound inputs.

Reject stale inputs and active outputs, historical runs, foreign or superseded
parents, and invalid role arguments. Recheck freshness before publishing under
the existing lock. Identical retries retain the same event; distinct results
remain conflicts. Explicit register specs remain available for amendments,
exact links, historical work and superseding attempts. No format change,
source application, model launch or automatic bookkeeping is introduced.

The live preparation-only trial registered an unchanged mechanical writer
output for the already-completed bm-quest-05, then correctly reported missing
verification. It gives no unit credit or application authorization. This trial
also exposed run-state's old just argument interpolation: the recipe now passes
positional arguments intact, including spaces, apostrophes and punctuation.

## 98. Exact-link amendments without handwritten specs (2026-09-08)

Context: run 36 used run-state record for ordinary writer/verifier results,
but the reviewed robado exception still needed a per-run Python spec wrapper.
The owner authorized the next infrastructure increment.

Decision: add run-state amend-links for one exact DialogueInfo.text target at
a time. Require an explicit verifier/amendment parent, topic and record ID,
complete dropped-link set, reason, origin and evidence. The field is text;
the parent supplies the chunk, complete final text and unchanged output
artifact. No new translation text, output copy or source write is involved.
Books are excluded: they do not use dialogue hyperlinks, and application does
not produce the topic-link failure that this exception handles.

Require either source-settled or recorded owner authorization. These declare
the caller's judgment; the tool cannot prove the research or approval. Inspect
the English and the relevant speaker/quest before declaring an accidental
match. Check the exact dropped set with the application's existing live
vocabulary and matching rules, preserving case-insensitive, accent-sensitive
whole-word behavior. Narrative evidence references retain their limitations.

The selected chunk must be fresh and review-complete, without disputes or
conflicts. New decisions extend its current event; exact retries of active
chain events remain idempotent. Refuse historical, stale, superseded or foreign
parents, topic reconciliations and new branches from older parents. Share the
existing registration validator, state lock and atomic save, rechecking inputs
before publication. Other chunks may remain unfinished; application still
requires the whole run and checks every existing guard.

The fresh structural trial in tmp/runs/link-amendment-trial1/ uses current
completed run36 text, with one deliberate companion paraphrase dropping
superviviente. All three responses to that topic belong to Falco Galenus and
CO_3b, not the journal's Geilir. Preflight refused the drop, then passed after
the exact amendment. Retry returned the same event and preserved state bytes.
Trial writer/verifier records are mechanically checked fixture evidence, not
new independent translation review. Nothing is applied and no unit is credited.

Explicit register remains for changed text, disputes, superseding attempts and
advanced operations. Launch and automatic bookkeeping remain unfinished.

## 100. Atomic alignment publication and context snapshots (2026-09-08)

Context: run 37's expanded preparation overlapped an existing context reader.
align.py truncated the live table and rewrote it in place; ctx encountered an
incomplete row. The owner authorized atomic publication. Investigation also
found that candidate sidecars were unbound and the twin cache used current path
metadata even when its rows came from an earlier read.

Decision: stage both UTF-8 outputs as temporary siblings, flush complete data
and replace paths atomically, sidecar first and main table last. Preserve the
mode of existing files and remove temporary files on handled failure. Parsing
or staged-write failure preserves prior outputs. Main replacement failure
preserves the prior table; the sidecar can already be newer. This is atomic
per-file publication, not a two-file transaction or a power-loss durability
guarantee. Concurrent source writes and alignment producers still need coordination.

Each candidate row records its main table's SHA-256. ctx hashes and parses the
same open-file snapshot, passes that identity to candidate lookup and omits the
whole sidecar with a diagnostic if any binding differs. Empty sidecars contain
no suggestions. Legacy unbound sidecars remain readable with an explicit warning.
After interruption or competing publication, rerun alignment to restore matching
candidates. No stale candidate is silently offered as belonging to a new table.

Twin-cache identity includes the actual supplied context rows, including text,
topics and provenance, rather than the current file path's timestamp/size.
Cache publication is atomic too; a late old reader can replace the cache but
cannot make its contents appear valid for different rows. Existing public row
parsing behavior is retained through a shared stream parser. Remove the unused
legacy candidate writer rather than leaving another direct-write path.

Tests exercise visible complete snapshots, failure preservation, mismatched
candidate omission, held old snapshots, legacy input and cache correctness.
The live full-corpus publication trial is under tmp/atomic-publication/.
All 201 tests pass, including 13 new behavioral tests. The live trial observes
five complete snapshots across publication, with identical main-table bytes,
45,352 fields, 461 candidate topics and 8,850 unchanged source files. Distinct
old/new generations and injected failures are covered by the isolated fixtures.
Required checks pass in tmp/checks/atomic-alignment1/: lint name/prose,
typecheck, spell and variety report zero; all four plugins build. No source
translation or frozen-unit credit changes.

## 101. Read-only next-work recommendations (2026-09-08)

Context: preparation, result registration, reviewed application and checks are
available, but deciding which writer/verifier work to launch after interruption
still requires manual interpretation. The owner authorized run-state next as
the next bounded step toward launch automation.

Decision: derive a read-only guide from the existing report and immutable event
bindings. Each chunk is write, verify, resolve, blocked or ready. Writing names
the prepared chunk/hash and brief; verification names one unambiguous active
writer event and its output/hash; resolution names the current review/amendment
and the exact remaining disputed targets/reasons. Superseding work never
silently selects a conflicting or mismatched parent. Ready chunks wait for the
whole run; only all-ready recommends preflight, never direct application.

Historical runs/events and stale inputs suppress work globally. Check every
active result output, including a lone writer or an unreachable amendment;
the report's chain checks alone cannot establish their freshness. Superseded
outputs can be ignored only when an active review no longer depends on them.
Local conflicts block their own chunks while retaining independent work
elsewhere. Run-level review is an umbrella phase, not a scheduling instruction.

Return human output or version 1 JSON. Read one state snapshot, repeat evidence
inspection and compare state bytes before printing; reject observed drift.
No lock file, directory, state mutation, provider selection, launch, reservation
or approval inference is performed. A printed result is only a snapshot, not a
guarantee about later inputs. Exit zero includes successfully inspected blocked
states; unreadable/invalid state or observed drift exits nonzero.

Do not discover application or check receipts. Applied translation runs retain
their stale preparation basis, so direct the operator to existing receipts
instead of recommending reapplication. Application preflight still checks its
own supported operations and every protection guard.

The fresh structural trial in tmp/runs/next-action-trial1/ uses bm-quest-08,
22 targets. Initial next recommends writing; a mechanically unchanged writer
result makes it recommend independent verification of that exact event.
Inspection preserves state bytes. This is fixture evidence, not translation
review: no verifier, application or queue credit is claimed. Existing completed
run37 correctly reports blocked from its stale original basis.

Validation: all 219 tests pass, including 18 new behavioral tests. Independent
review found no blockers. Required lint name/prose, typecheck, spell and variety
checks report zero; all four plugins build (tmp/checks/next-action1/).

## 102. Explicit direct-agent task handoffs (2026-09-08)

Context: next-work recommendations identify exact eligible inputs, but direct
agent assignments still require manually rebuilding writer/verifier instructions.
Preserve full-context translation standards across execution tools without
coupling the project state to a model provider.

Decision: run-state task requires an explicit chunk and emits a read-only
writer or verifier handoff from the current next recommendation. Include the
run identity, repository root, state snapshot hash, original chunk, current
input and brief hashes, exact writer parent and complete task instructions.
Verification needs the original batch as well as the writer output. Refuse
noneligible chunks, historical/stale evidence and observed concurrent drift.
Keep independent eligible chunks available despite unrelated local conflicts.

Require complete relevant English journals, alternate outcomes, unfiltered
speaker dialogue, whole books and gameplay evidence when interpretation needs
them. Both roles consult settled terms; the verifier independently checks the
sources. Preserve exact target identity, including reused INFO IDs' topics,
and return complete batches plus exact verifier classifications. Missing
context stays unresolved; owner choices return to the orchestrator after
research. Instructions alone do not prove the work was performed.

No provider choice, launch, reservation, result registration, adjudication or
application is added. The orchestrator assigns independent agents and new
artifact paths, checks freshness before dispatch and records completed results.
The packet is a snapshot; existing registration/application validators remain
authoritative. Current GUIDELINES.md remains required reading, not a newly
fingerprinted preparation input. Translation queue and unit credit do not change.

Validation: all 232 tests pass, including 13 new handoff tests. An exact-topic
writer/verifier registration round trip retains a dispute for only the intended
reused INFO ID. The live mechanical trial generates a 22-target verifier task,
checks its exact parent and all artifact hashes, and preserves state bytes;
it dispatches no agent and grants no approval or credit. Required lint,
typecheck, build, spell and variety checks pass in tmp/checks/task-packet1/.

## 106. Check proposed spellings before application (2026-09-08)

Run 40 discovered valid redecorar only after source application, making an
allowance change require a fresh application basis. Add an explicit read-only
spell-batch diagnostic over complete proposed dialogue/book text before result
registration and application preflight. Reuse corpus tokens, es_ES dictionary,
allowances and record exclusions; preserve topic-aware locations and input/rule
hashes. Unknown words fail the diagnostic. Invalid inputs, dictionary failures
and observed snapshot drift cannot count as clean results.

Generated writer/verifier tasks request this check and report dictionary gaps
to the orchestrator. Allowances still require an explicit researched decision;
agents may not silently add them or distort accurate Spanish to appease the
dictionary. A diagnostic does not grant review or application approval, enforce
batch membership against a prepared run, or replace final whole-corpus checks.
It writes no state or source and introduces no automatic rollback. Rerun after
text/rule changes; dictionary and environment versions remain unbound.

## 110. Bind frozen-unit credit to reviewed extraction (2026-09-08)

Automatic bookkeeping needs exact unit evidence. Chunk counts are unsuitable:
preparation splits large units, deduplicates overlapping selections and adds
companions without additional unit credit. New preparations therefore bind a
coverage artifact, frozen-plan rows and raw topic-aware extraction membership
into their input fingerprints and review identity. Rereading the selected rows
after fingerprint capture closes a race where old rows could name a new plan
hash. Changes after capture prevent publication of ready workflow arguments.

Reviewed application retains those bindings. Completion validates the selected
membership against the reviewed application, lists exact units and fills the
STATUS draft's unit count. Overlapping units may share targets; explicit
companions add no units. An empty selected unit is recorded within a nonempty
run. Credit describes the extraction under existing protections and selectors,
not every record in a whole quest or topic. All-empty review is still unsupported.

Existing preparations and applications keep their identities and can complete
with coverage unavailable. Do not upgrade their receipts or infer coverage
from filenames, caller scope or matching counts. Missing or altered bound
coverage fails validation. Completion remains read-only; persistent completion
records, automatic STATUS/queue updates and commit lookup are the next increment.

## 111. Preserve completion as immutable history (2026-09-08)

Live validation must become stale when source or rules change, but completed
work must remain recorded. completion-ledger record therefore saves one
immutable record per run identity after fresh application, checks and bound
unit coverage pass. The record preserves the final source/rule basis, selected
frozen-plan rows, review totals and evidence hashes. Commit it with the work.
Temporary evidence is referenced rather than copied into a permanent archive.

Historical status reads the saved records without requiring those temporary
artifacts or revalidating current source. It counts the union of unit IDs per
frozen-plan hash: overlapping runs retain their separate results without
inflating unit credit. Different plan hashes are distinct inventories. An empty
ledger contains no recorded history; it does not erase manually recorded work.
Legacy runs lacking bound coverage cannot be upgraded through this command.

Exact retries require matching request scope, application/check paths and the
three original receipt hashes. They return previously_recorded, leave the
record untouched and explicitly make no claim about current source. Changed
requests fail. A complete staged file is published without replacing an
existing record; the shared check/application lock serializes cooperating
operations. Digests detect corruption, not maliciously recomputed history.
Directory metadata is not fsynced; power-loss durability is outside the existing
publication guarantee. STATUS/queue projection and commit lookup remain next.

## 112. Generate progress without resetting editorial history (2026-09-08)

The completion ledger starts after run43, so it cannot alone define the
remaining queue. progress/pass6/baseline.json explicitly preserves the existing
718 required-unit credits and 189 optional voice units. Its frozen-plan hash
and STATUS document at commit 479cfbd0 are bound and checked. The completed
Morrowind topic selection includes its explicit empty unit; the baseline is
editorial history, not a fabricated review/application receipt.

progress-report unions baseline credit with matching ledger selections. It
reports remaining required units in frozen-plan order, then optional units;
changed plan hashes and foreign units fail. The initial report reproduces
738 required units remaining and bm-quest-14 next. --write replaces only the
marked STATUS section atomically, preserving manual history and deferred items.
Repeated identical writes leave the file unchanged; observed input or STATUS
changes prevent publication. The shared check/application lock coordinates
writers, with the existing atomic publication limitations for external writers.

Commit lookup uses actual record bytes in reachable Git history and requires
HEAD to contain those same bytes. Staged or modified records say pending commit;
a later report resolves the hash after commit without changing the record.
No self-referential commit hash is inserted into its own completion record.
Checked-in STATUS is refreshed explicitly; old manual run-row placeholders
remain historical housekeeping rather than inferred ledger entries.

## 113. Advisory missing topic links before enforcement (2026-09-08)

Run 39's inherited Spanish already lacked ancestros elfos, so preserving
existing Spanish matches could not detect the defect. Add a read-only diagnostic
that searches English for paired topic names, checks exact Spanish presence and
uses the collision checker's approximate speaker compatibility. It accepts live
dialogue or explicit proposed batches and reports candidates with context and
input hashes. It never approves, applies, renames, blocks translations or writes
state. Exit 0 may contain findings; invalid input exits 2.

The saved writer has three candidates: the confirmed Elven ancestry link plus
Nord and ancestors. The corrected verifier retains only the latter two. These
are false positives from treating blank line filters as unrestricted even for
a named NPC: Athellor is a High Elf Noble with no faction, which does not meet
the reported generic response filters. Review evidence is in
scratch/20260908-missing-topic-links-review.md. The next useful refinement is
resolving known NPC attributes, followed by more findings review. Do not turn
this approximate search into enforcement. Launch adapters remain optional and
are deferred while this demonstrated translation-quality gap is investigated.

## 114. Conservative NPC attributes in missing-link diagnostics (2026-09-08)

The first run 39 replay found the real ancestry defect plus two false positives:
blank response/line filters hid Athellor's known race, class and faction. The
advisory diagnostic now rejects a candidate response when a named actor's known
attributes contradict either side's explicit filters. The NPC may be named by
the line or the response. Race/class/faction are known only when all Spanish
source copies agree; absent fields or disagreement remain unknown. Any deleted
NPC copy makes its attributes unknown rather than guessing a load-order winner.
Empty faction means no membership, unlike an unrestricted dialogue filter.

The writer replay now reports only ancestros elfos; the corrected verifier has
zero findings. Both retain the two suppressed candidates and Athellor's profile
for review. Evidence is appended to the existing diagnostic review. This is
still optional, read-only and approximate: quest/script eligibility and engine
matching semantics are not implemented, and NPC sex is not inferred. Broader
sample review is the next step before considering further rules or enforcement.

## 115. Broader missing-link review: actor kinds before runtime rules (2026-09-08)

A 123-target sample from completed runs 38-43 produced ten candidates. All
sampled final text still equals current Spanish. Nine candidates concern Dulk
or Krish, who are Creature records absent from the NPC profile index. OpenMW's
explicit creature speaker-ID rule settles these as false positives. The tenth,
Korst's necromancy mention, leads only to a generic Tashpi response restricted
to Maar Gan and unrelated quest/local conditions. It does not establish a
missing link in Korst's normal quest context.

The next bounded refinement is conservative actor-kind recognition and the
explicit creature speaker-ID rule, followed by the same replay. Do not infer
race/class/faction for creatures, compare static spawn cells as runtime proof,
or add general script evaluation. Keep the diagnostic advisory. Full target
inventory, primary engine references and validation are in
scratch/20260908-missing-topic-links-review.md. No translation change follows
from this sample, and no new implementation is included in this review.

## 116. Known creatures require explicitly addressed topic responses (2026-09-08)

The broader sample's nine creature false positives are addressed by recognizing
Npc versus Creature only when all Spanish source copies agree and none is
deleted. Known creatures require explicit matching speaker IDs on both dialogue
sides. Their NPC-only race/class/faction and sex constraints are ignored, so
valid named creature responses remain candidates. Missing or conflicting kinds
retain the prior approximate comparison; no creature NPC attributes are invented.

The rule was checked against local OpenMW stable commit
f4bec41444214a7903bebd178389ca22ca13f646 in
references/openmw/apps/openmw/mwdialogue/filter.cpp, Filter::testActor.
JSON version 2 exposes actor_profiles with kind and keeps suppressions
inspectable. Old reports are not rewritten. The diagnostic stays advisory;
no runtime cell, quest or script evaluator and no translation edits are added.
See scratch/20260908-missing-topic-links-review.md for the replay and validation.

## 118. Investigate topic-pairing gaps before expanding recovery (2026-09-08)

The run44 coverage gap contains 72 unpaired names among 2102 live Spanish
topics. Structural fallback first refuses 68 ties, two below-threshold cases
and two without overlap. The frozen pre-structural candidate pool matters:
new structural matches do not remove competitors. Names and paths are separate;
the filename sanitizer is not responsible.

Full snow/nieve response comparison finds five regenerated INFO IDs and three
translated cell filters. Only two signatures match, tied with Captain Carius
and below the 50% threshold. Substituting the three independently observed cell
names in a research-only comparison gives snow a unique 5/5 match. This is
support for exploring validated cell correspondence, not permission to weaken
matching or infer translations from a dictionary. Other gaps remain ambiguous,
including snow bears/snow wolves and custom fur armor with five competitors.

Next expose pairing failure reasons and candidate scores in advisory output;
then evaluate recovery with explicit provenance and ambiguity handling. Preserve
existing pairing behavior and no-enforcement status in this increment. The
tracked audit includes all 72 topics, candidates and decisive snow INFO IDs:
scratch/20260908-topic-pairing-review.md. No code or translations changed;
run44 required-check status remains passing and fresh. The unchanged 293-test
suite was not rerun. Translation queue and completion credit are unchanged.

## 119. Explain advisory pairing failures at the matching decision (2026-09-08)

The existing topic matcher can now collect structural refusal evidence while
returning the same pairs. The diagnostic exposes this as additive JSON v2
pairing_failures alongside unchanged unmapped_topics: reason, signature count,
threshold, best overlap and every positive-overlap remaining English candidate.
Snapshot-local indices distinguish duplicate topic copies; they do not create
stable identities or establish reviewed correspondence. Ties are reported before
threshold failures. The candidate pool remains fixed during structural matching.

Using the original decision point avoids maintaining a second heuristic in the
diagnostic. english_ids now calls pair_topics directly, omitting unused INFO
fallback work while retaining the same topic pairs and identical-name fallback.
Only failures for live names with no origin are exposed. No matching recovery,
cell normalization, translation change or blocking rule is introduced.

All 298 tests pass, including five new behavioral tests for translated-cell
mismatches, ambiguity and duplicate copies, the fixed candidate pool, empty
signatures and report integration. The input-drift fixture accepts the new
optional evidence argument and still verifies refusal. Run44 reproduces the
72-topic audit (68 ties, two below threshold, two without overlap); its findings
and unmapped list are identical to the preceding report. Run39 retains the
single real ancestros elfos defect. Evidence: tmp/topic-pairing-tests.log and
tmp/topic-pairing-run{39,44}.json. Next evaluate validated cell correspondence
with provenance and ambiguity handling; do not assume all gaps share that cause.

All required checks pass in tmp/checks/topic-pairing-diagnostics1/: zero lint
name/prose, type, spelling and variety findings; all four plugins build.

## 120. Keep cell-based pairing proposals separate from established origins (2026-09-08)

Exterior-grid research identifies 93 agreed candidate label correspondences,
38 translated, including two grid witnesses for each of Poblado Skaal,
Fuerte Frostmoth and Roca del Cuervo. In-memory exact speaker_cell substitution
produces seven additional structural topic pairs, including nieve/snow. Bear
and wolf topics still tie at 5/5; custom fur armor retains six candidates.

The same global normalization changes peregrinaje from pligrimage to pilgrimage.
The shared INFO 389879302635925829 has identical English prose in both topics,
but only pilgrimage shares Spanish's additional NotFaction Ashlanders filter.
Accounting for Puerta Espiritual/Ghostgate settles that structural counterpart;
no Spanish prose correction is needed. Preserve this evidence for an alignment
fix rather than silently changing established origins in a diagnostic increment.

Next implement separate advisory cell-based suggestions with grid/source
witnesses, before/after scores and explicit existing-pair replacements. Keep
normal origins/findings and unmapped-topic coverage unchanged until recovery
is separately vetted. Exact exterior labels only: engine cell filters use
prefix matching, so grid correspondence does not prove complete filter reach.
Retain ambiguity and conflicting/deleted/missing-copy uncertainty.

No production code or translations changed. The tracked review contains the
seven proposals, snow grid witnesses, pilgrimage comparison and local stable
OpenMW evidence: scratch/20260908-cell-pairing-review.md. Required-check status
remains passing with no stale inputs or changed logs; the unchanged 298-test
suite was not rerun. Research hashes all source/master inputs and confirms
unchanged bytes. Translation queue and completed-unit count remain unchanged.

## 121. Report exterior-cell proposals without changing normal pairing (2026-09-08)

missing-topic-links now adds cell_pairing evidence to its advisory JSON v2.
Exact exterior labels require agreement across observed grid/source copies;
missing, deleted, conflicting or malformed copies and ambiguous reverse names
prevent correspondence. Accepted and rejected witnesses remain inspectable.
Interior cells are excluded using tes3conv's IS_INTERIOR flag. No dictionary,
interior-name or prefix equivalence is inferred.

A separate in-memory pairing comparison reports per-copy candidates,
replacements, lost pairs and remaining unpaired copies with old/proposed topic
indices, established origins, substituted labels and before/after overlap.
The whole comparison's grid evidence is retained because global competition
can affect topics without their own substitution. Normal origins, findings,
unmapped_topics and pairing_failures remain unchanged. No recovery is promoted
into alignment or link detection and nothing writes source or alignment files.

All 305 tests pass, including seven new tests for grid/source witnesses,
uncertain copies, reverse ambiguity, actual interior flags, exact labels,
snow recovery, surviving bear/wolf ties, the reused-ID pilgrimage replacement,
unchanged findings and cell-input drift refusal. An initial fixture used
INTERIOR instead of the actual IS_INTERIOR and the first corpus replay exposed
interior inclusion; the parser and fixture were corrected before final replay.
The initial run/check evidence is superseded by the final artifacts below.

The final run44 replay preserves all normal findings and coverage exactly.
It exposes 93 agreed exterior labels, ten per-copy candidates (seven names
previously unmapped; three other names already have an origin from another
copy), one peregrinaje replacement and eight remaining unpaired copies.
Run39 still detects its one real ancestros elfos defect. Final evidence:
tmp/cell-pairing-run{39,44}-final.json and tmp/cell-pairing-tests.log.
Next independently inspect full source context for proposed pairs before
promoting any recovery. No translation, queue or unit credit changed.

Final required checks pass in tmp/checks/cell-pairing2/: zero lint name/prose,
type, spell and variety findings; all four plugins build. The cell-pairing1
receipt detected the parser change during execution and is invalidated.

## 122. Confirm cell-based topic identity without approving its prose (2026-09-08)

Full-topic review confirms Glaciar de Mortrag/Mortrag Glacier, Imperial @ley#/
Imperial law (Bloodmoon Skaal response only), lago Fjalding/Lake Fjalding,
hombres lobo/werewolves, alcohol/booze, nieve/snow and lobos/wolves, plus the
peregrinaje replacement with pilgrimage. Every one of the 78 selected Spanish
INFOs has a unique normalized-signature counterpart. Preserve English master,
topic and INFO provenance: the Imperial law match must not import its unclaimed
Artisa Arelas continuation or conflate it with Morrowind's whole topic.

The root read the seven smaller correspondences; an independent direct agent
read all 43 alcohol pairs. Its twelve script differences are translated Choice
labels with unchanged branch numbers/mechanics, and one _note records the
upstream grief/greef typo. The pilgrimage Ashlanders filter confirms the
replacement despite the two English spellings having identical prose.

This approves correspondence only. Clear existing prose findings remain
with their queued quest reviews: glacier ES222958101825330773 /
EN26098147251684223764 changes reported collapse news into direct hearing
(BM_WildHunt, bm-quest-37..39); alcohol ES23081155911142610798 /
EN12337293053027529039 reverses the no-more-alcohol negation (BM_Morale,
bm-quest-21..24). No owner taste decision is needed; use full branch context
and independent prose verification when applying their corrections.
The alcohol review also records the lost alcoholic sense of spirits in
ES3002219667257447001 / EN2662419136307604715 and repeated calques/typos;
carry the linked audit into the same BM_Morale review.

Next enable bounded advisory recovery for currently unmapped names only when
one candidate supplies a unique counterpart for every live Spanish INFO after
witnessed cell normalization. Keep source/copy boundaries, partial-topic
membership and ambiguity explicit. Do not silently apply existing-origin
replacements, merge topic names, globally rewrite alignment or enable blocking.

Tracked evidence: scratch/20260908-cell-pairing-context-review.md; full snapshots,
record pairs and unchanged source/master hashes: tmp/cell-pairing-context/.
No production code or translations changed. Required-check status remains
passing and fresh; the unchanged 305-test suite was not rerun. No unit credit.

## 123. Recover only structurally unique unmapped topic names (2026-09-09)

The read-only missing-link diagnostic now promotes nominated cell-based
candidates only when every live Spanish Topic copy has a witnessed exact-cell
substitution, every Spanish INFO has a distinct normalized signature, and
exactly one English Topic copy supplies one unique response per signature.
Search all live English copies, including copies claimed by normal alignment;
all Spanish copies must qualify and agree on the English name. Existing origins
and replacement suggestions are never changed. Retain source paths, topic/INFO
positions, paired IDs/signatures, cell witnesses and unclaimed English responses.
Only the actual Spanish responses participate in speaker eligibility. Scripts
and prose still need contextual review; structural identity is advisory.

Five names qualify: alcohol, Glaciar de Mortrag, hombres lobo, lago Fjalding and
lobos. The stricter all-copy search exposes complete competitors excluded from
the original structural matcher's candidate pool: nieve matches both snow and
Thirsk; Imperial @ley# matches both Imperial law and Apelles Matius. DECISIONS
122 settled their contextual identities, but that review is not encoded as
input-bound machine evidence. Keep both unresolved rather than weakening the
uniqueness test. Reused-ID peregrinaje remains an explicit replacement only.

Reports preserve the normal unmapped_topics (72) and pairing_failures, add
cell_recovery evidence and diagnostic_unmapped_topics (67), and include recovered
names in advisory findings. Replay run44 checks 26 targets with zero findings,
without claiming snow coverage; run39 checks 14 and retains the real ancestry
link defect. No new findings or translation changes. Evidence:
tmp/cell-recovery-run{39,44}.json. All 308 tests pass, covering recovery and source
provenance, partial membership without importing English responses, incomplete
or duplicate INFO matching, claimed English competitors, incomplete Spanish
copies, existing-origin protection, replacement exclusion and input drift.
All required checks pass: tmp/checks/cell-recovery1/. No frozen-unit credit changes.

Next consider explicit input-bound reviewed correspondences for the two settled
but structurally ambiguous names. The diagnostic remains nonblocking and does
not modify alignment or authorize translation application.

## 124. Bind contextual topic choices to their complete source evidence (2026-09-09)

The CLI loads topic-pairings.json to choose among complete but structurally
ambiguous candidates after contextual review. Each choice binds all refused
candidate copies and INFO membership, cell witnesses, and full bytes of the
participating source files using repository-relative paths. Prose, scripts,
changed cell evidence, or changed candidate/copy inventory invalidate it.
A stale or inapplicable choice is reported and remains unresolved; malformed or
duplicate entries fail inspection. The review file joins the input hash/drift
check. Review references are human evidence, not machine proof of review.

A choice must select exactly one complete candidate in every Spanish copy.
It cannot replace established origins, import unclaimed English responses,
resolve partial matches or distinguish duplicate English copies by name.
Normal alignment is untouched; accepted choices only feed advisory detection.
No automatic refresh: recheck changed context before renewing the evidence hash.
Full-file binding is deliberately conservative, even for unrelated master edits.

The DECISIONS 122 review's recorded source/master hashes were rechecked unchanged.
Its nieve/snow and Imperial @ley#/Imperial law choices are now recorded with
reasons and the tracked context audit. Both accept on the corpus, reducing the
diagnostic gap from 67 to 65 (normal alignment remains at 72). Run39 still finds
the real ancestry defect. Run44 now finds 17 snow mentions in armor/pelt species
references. All preserve oso de las nieves, where the singular nieve does not
match. The eight equipment acceptances, eight pelt refusals and menu were already
reviewed with complete BM_FurArmor, Brynjolfr, both price books and the snow topic.
No weather clause or prose edit is justified; the exact menu exception remains
valid. These are incidental word matches, not evidence of a lost intended topic.
All show already_missing relative to today's applied source, not pre-run44 text.

Evidence: tmp/reviewed-pairing-run{39,44}.json and the tracked replay audit
scratch/20260909-reviewed-pairing-replay.md. All 315 tests pass, including stale
source bytes/cells/copies, protected existing origins, incomplete or duplicate
candidates, invalid manifests, newly enabled findings and review-file drift.
All required checks pass: tmp/checks/reviewed-pairing1/. No translations or unit credit
changed. Next resume run45, bm-quest-15, using advisory findings with context;
retain the remaining coverage gap and avoid turning incidental matches into a
blocking translation requirement.

## Deferred tooling items

Carried over from STATUS.md's old current-position narrative; each has an
owning entry above.

- Launch automation and the special application operations (renames, scripts,
  source-restored placeholders) remain pending (entries 101, 102, 88).
- Term store TODO 2: sense selection and broader explicit matching (entry 80).
- The missing-link/topic-pairing diagnostic stays advisory and non-blocking;
  65 mapping gaps remain explicit and unresolved (entries 116, 123, 124).
- Topic-graph enforcement -- the speaker test, the prefix-id rule and dead
  topic links as hard failures -- waits for TR's topic list; `just
  missing-topic-links` is its read-only first increment (entries 113 to 124).
- Run 44 showed incidental-match noise (17 snow-bear references) beside the
  real ancestry defect: keep the evaluator advisory, review practical use
  before expanding it, and treat the remaining diagnostic gaps as explicit.
- Launch automation stays optional; no further translation trial is needed
  just to exercise the bookkeeping.
- Bundling `just ctx` output into each batch file (TODO 5) is not started.
- The run loop plan is `plans/wip/pass6-run-loop.md`; the run-state format is
  `docs/run-state.md`.

## 130. Deleted topics are not protected phrases (2026-09-09)

Decision: `scripts/protect.py` skips any Dialogue record flagged DELETED when it builds the list of topic ids a rewrite must keep. The Spanish plugins delete 1330 English topics so that Spanish-id topics can replace them, and some of those English ids are also Spanish words ("saber", "Arena", "Nords"); a deleted topic never links in game, so a match against it was noise that forced units by hand (nine of run 29's eleven forced records, DECISIONS 78(1)). The speaker test for live topics is unchanged.
Consequences: one condition in protect.py, one test (tests/test_protect.py); the owner call of STATUS.md closed.
Status: applied.

## Run-state tooling manual

The reference for the run-state commands (`prepare-run`, `run-state`,
`spell-batch`, `run-checks`, `apply-reviewed`, `complete-run`,
`completion-ledger`, `progress-report`, `collect-run`,
`missing-topic-links`). README lists the commands; this section is their
contract. The version 1 state format, retry rules and evidence retention are
in `docs/run-state.md`; the plan is `plans/wip/pass6-run-loop.md`.

### Preparing a run

    just prepare-run run30 tr-greeting:01:07 tr-journal:01:13

The numeric bounds use the frozen plan's padding. Preparation refreshes
alignment, extracts current source text and deduplicates target fields across
the entire run. Inspect `tmp/runs/run30/inventory.md`; `workflow-args.json`
holds the exact nonempty chunks and the Opus writer setting for
`translate-batches.js`. Source inputs are fingerprinted in `inputs.json`, and
raw extractions and logs stay beside the chunks. Only a successful preparation
publishes workflow arguments. Existing run directories are refused, including
failed attempts; choose a new run name to retry. Preparation does not launch
translation work, apply text or update STATUS. Review the inventory before
launching, and prepare again under a new name if translation inputs change
before launch.

To include related records outside the selected units, add an explicit
companion manifest when preparing a new run:

    just prepare-run run34-expanded bm-quest:04:04 --companions tmp/companions.json

The manifest is a nonempty JSON array of exact targets with a reason each:

```json
[
  {"type": "DialogueInfo", "id": "7585277012213828179", "field": "text",
   "topic": "Ristaag", "reason": "Keep the alternate quest invitation identical to its reviewed twin."}
]
```

Only core DialogueInfo.text and Book.text are supported; dialogue requires an
exact topic, books omit it. Preparation extracts current English, Spanish,
speaker, protections and twins from source using the normal batch path. It
refuses duplicate requests, missing, deleted or protected targets and
disagreeing source copies. A target already selected by a unit counts as a
duplicate and appears only once in the run. Additional targets are chunked
separately, with requests and reasons in `companions.json` and `inventory.md`.
The manifest is fingerprinted with the other inputs; changed inputs cannot
publish ready workflow arguments. Keep the manifest inside the repository.

Companions earn no frozen-unit credit. They need the same writing and
independent verification as unit targets. If research finds a companion after
preparation, prepare a new directory with the original ranges plus the
manifest, then initialize new review state. This does not edit or reuse an
earlier run's review approvals, apply text, infer related records or update
the queue.

### Collecting a Claude Workflow run

To collect an existing Claude Workflow run without launching or applying it:

    just collect-run --workflow /path/to/workflows/RUN_ID.json \
      --journal /path/to/subagents/workflows/RUN_ID/journal.jsonl \
      --out tmp/runs/run30-results1

The new snapshot directory contains `report.md`, `summary.json`, per-chunk
`results.json`, `corrections.json` and `disputes.json`. The saved workflow's
chunk list determines what is missing; a verified file alone is not a verifier
result. Corrections and disputes retain their chunk and journal line. Repeated
events are counted once, incomplete journal tails are flagged, and malformed
events or results outside the chunk list fail collection. Use a new snapshot
directory after resumption. Reported counts and dry-run outcomes describe the
saved reports; they do not prove the current files are approved or applied.

### Shared review state

For project-owned run state shared between Claude and direct agent work:

    just run-state --state tmp/runs/run31/state.json init \
      --prepared tmp/runs/run31 --run-id run31
    just run-state --state tmp/runs/run31/state.json register /path/to/result.json
    just run-state --state tmp/runs/run31/state.json status

Registration records exact content bindings and preserves attempts; status
reports missing work, conflicts, unresolved decisions and stale evidence.

`run-state next [--json]` turns that evidence into a read-only guide: write,
verify an exact writer event, resolve named decisions, blocked, or ready per
chunk. Only an entirely ready run recommends application preflight. It checks
all active output hashes and suppresses work for stale or historical runs. It
never launches agents, selects providers, reserves work or approves
application; existing application and check receipts remain separate. See
`docs/run-state.md` for the output and exit-code contract.

`run-state task --chunk PATH [--json]` generates a writer or independent
verifier handoff for one explicitly selected eligible chunk. It includes the
original batch, current input, brief and state hashes, the exact writer
parent, full-context research instructions and result/report requirements. It
prints instructions only; the orchestrator assigns an agent and new output
paths, then registers the result with `record`. Recheck before dispatching a
saved task; it does not reserve work. See `docs/run-state.md` for the handoff
contract.

For ordinary direct results:

    just run-state --state S record --role writer|verifier --chunk PATH \
      --output PATH --origin TEXT --evidence REFERENCE

This derives hashes and the run identity without a handwritten spec.
Verifiers additionally require `--parent WRITER_EVENT_ID --report REPORT_JSON`,
naming the actual writer event reviewed. It refuses stale or historical runs
and superseded parents, uses the existing validator and atomic save, and
preserves identical retries.

`run-state amend-links --parent EVENT --type DialogueInfo --id ID --topic TOPIC
--link LINK --reason TEXT --origin TEXT --evidence REFERENCE --source-settled`
records an exact link decision for unchanged reviewed text. Use
`--owner-authorization TEXT` instead of `--source-settled` when the decision
required owner approval. It checks the complete actual dropped-topic set and
requires a fresh completed review; it does not infer that a link is
accidental. Explicit `register` remains the path for text amendments and
superseding attempts. Claude collection snapshots can also be imported into
explicitly historical runs. Neither registration nor a review-complete report
applies translations. `docs/run-state.md` has the version 1 format and
examples, direct result specifications, historical import and adjudication
records.

### Spellchecking proposed text

Before registering new results, and again after any final text or allowance
change before application preflight, run:

    nix develop -c just spell-batch tmp/runs/RUN/verified.json

Pass all proposed batch paths together to check the full selection. The
command prints a JSON diagnostic with unknown words, suggestions, exact target
locations and input/rule hashes. Exit 0 means no unknown words, 1 means
unknown words, and 2 means invalid input, dictionary failure or observed input
drift. It checks complete es_new text using the same tokenization, allowance
and record exclusions as corpus spelling. Only core dialogue and book text
batches are supported. It writes no files and does not validate review
membership or authorize applying the batch. Research legitimate dictionary
gaps and record explicit allowances before preflight; prose corrections still
need independent review. Saved reports are snapshots, with dictionary and
environment versions unbound. Final `run-checks` over the applied corpus
remains required.

### Checks with preserved evidence

    just run-checks --out tmp/checks/run32-1
    just run-checks --status tmp/checks/run32-1

With no arguments, `run-checks` creates a timestamped directory under
`tmp/checks/`. Existing destinations are refused. The old
`sh scripts/pass6/checks.sh` entry point forwards to this runner. Lint,
typecheck, build, Nix spellcheck and variety run sequentially, retaining each
command, exit code, full stdout/stderr and parsed metrics in a version 1
`receipt.json` and separate logs. Failed commands do not suppress later
checks. Success requires every command to exit zero, name/rank glossary issues
zero, type mismatches zero, unknown words zero and variety hits zero. Prose
glossary findings stay visible but do not strengthen the existing name-only
commit threshold. Missing or ambiguous summaries fail; lint uses its JSON
report.

The receipt fingerprints source JSON, term JSON, checker scripts, root TXT/TSV
rules, Nix configuration, justfile and tes3conv before and after checking.
Changed, added or removed inputs invalidate completion. `--status` is
read-only and exits nonzero for failures, incomplete runs, changed inputs or
altered logs. A receipt describes this checkout's inputs and command results;
it does not pin external English master files, installed dictionaries or tool
versions other than the fingerprinted converter. It does not verify current
ESP bytes or prove review/application approval. Recheck after environment
changes.

Concurrent runner invocations are refused through a local lock. Other tools do
not take that lock: continue to avoid concurrent source writes or alignment
commands. Interrupted runs keep partial logs and a non-passing receipt; retry
in a new directory. This runner neither applies translations nor updates
shared review state, allowlists or STATUS.

### Applying reviewed text

    just apply-reviewed --state tmp/runs/run32/state.json --out tmp/runs/run32/application1
    # Inspect application1/plan.json: exact targets, decisions and before/after files.
    just apply-reviewed --apply tmp/runs/run32/application1
    just apply-reviewed --status tmp/runs/run32/application1
    just run-checks --out tmp/runs/run32/checks1

Preflight requires a fresh, complete review and validates the whole run before
creating a new application directory. It supports core DialogueInfo and Book
text, preserves topic-aware identity, and updates every agreeing plugin copy.
Missing targets, conflicting copies, protected records, stale evidence,
changed placeholders and dropped protected phrases refuse the run. Book markup
must remain exact. A dropped topic link is allowed only when an amendment
records the exact final text, exact dropped links and rationale; there is no
general force switch. Renames, script changes, non-text fields and
source-restored placeholders remain separate reviewed operations.

The plan saves the review result, source/rule hashes, exact before/after file
snapshots and review-artifact hashes. Application replaces files atomically
and serially, checks readback, and records progress separately. After
interruption, inspect status and repeat `--apply` on the same directory: files
matching the saved result are skipped, originals can still be applied, and any
unexpected version blocks further writes. No automatic rollback overwrites
intervening edits. All writes finish only when the complete source basis
matches the planned transition. Status is read-only; it returns zero only for
an applied, still-matching result. It also reports missing or corrupt
snapshots and changed review evidence. Keep all artifacts for later
inspection.

Application and checks share the same runner lock. Other source writers and
alignment commands still require coordination. The application report owns the
intentional source transition; original `run-state status` continues to report
its preparation basis as stale after application. An applied receipt does not
imply checks passed, and a checks receipt does not prove review. The legacy
`scripts/pass6/apply_run.sh` accepts arbitrary file lists and does not provide
these guarantees; use `apply-reviewed` for new shared-state runs.

### Completion, ledger and progress

After application and checks, generate the completion summary and STATUS
draft:

    just complete-run --application tmp/runs/run32/application1 \
      --checks tmp/runs/run32/checks1 --scope "Bloodmoon bm-quest-02..24"
    # Add --json to include the exact evidence hashes.

This read-only command requires matching completed review, fully applied
source snapshots and passing checks over the same source/rule basis. It
rechecks all required logs and their thresholds, and refuses missing or
changed evidence. It uses the saved pre-apply review; intentional source
changes do not require rewriting the original review state. Original verifier
counts remain intact; resolved disputes are reported separately from
unresolved decisions.

The STATUS row is a draft: scope is supplied by the caller and the commit is
explicitly pending. New preparations bind exact frozen-unit extraction
evidence through review and application, so completion lists the selected
units and fills their count. Overlapping units share reviewed targets;
companions earn no extra units. Older applications report coverage unavailable
and leave units blank for manual checking (`docs/run-state.md` has the
coverage contract). Review warnings are retained. Nothing updates STATUS, the
queue, source files or review state. Redirect output to save a snapshot, and
rerun before using it if evidence or inputs change. This shares the
application/check lock; external English masters, dictionaries and environment
versions retain the check runner's documented limitations. Manual application
receipts such as run 31's original receipt are not accepted.

To preserve a freshly validated completion beyond later source changes:

    just completion-ledger record --application tmp/runs/RUN/application1 \
      --checks tmp/runs/RUN/checks1 --scope "Reviewed selection"
    just completion-ledger status

Recording requires bound unit coverage and saves an immutable JSON record
under `progress/pass6/completions/`. Commit that record with the reviewed
work. Exact retries preserve it; conflicting requests fail. Status reads
historical facts without requiring the original temporary artifacts, counting
overlapping units once per frozen plan hash. It does not certify current
source, import old runs, update STATUS or the queue, or infer commits.

Project the remaining queue and ledger run log with `just progress-report`
(`--json` lists every remaining unit). Use `just progress-report --write` to
refresh only the marked STATUS section. It combines the explicit editorial
baseline in `progress/pass6/baseline.json` with ledger records, preserving
older manual history. Overlap counts once; optional units follow required
units. Commit columns identify the earliest reachable commit containing the
exact record bytes when HEAD also contains them; otherwise they say pending
commit. Rerun after committing a record to resolve its hash. The command never
commits or updates the old manual run rows. Its checked-in STATUS output is a
snapshot until the next explicit refresh.

### The missing-topic-links evaluator

`just missing-topic-links [--batch FILE...]` prints advisory JSON for English
mentions of paired topics whose exact Spanish topic is absent. With no batch,
it scans current spoken dialogue; batches select exact dialogue targets and
use es_new (books are counted as skipped). It reads existing
`tmp/aligned.tsv`, English JSON masters and src; run `just align` separately
when needed. The command writes nothing and does not participate in
application or checks. Exit 0 includes findings; exit 2 means invalid, stale
or changing input. Reports include exact target/topic identities, full English
and Spanish, compatible response filters, missing-English skips, unmapped
topics and hashes.

This is a candidate finder, not an engine simulation or proof of lost links.
It reuses topic pairing and approximate speaker compatibility from the
collision checker, refined with named NPC race, class and faction when every
Spanish source copy agrees. Empty faction means known non-membership. Missing
attributes, conflicting copies or any deleted NPC copy leave the affected
facts unknown; no load-order winner is guessed. Either the line or response
can name the NPC. JSON version 2 reports `actor_profiles` (replacing
`npc_profiles`), including kind: Npc, Creature or unknown. Actor kind is known
only when all source copies agree and none is deleted. Known creatures need an
explicit matching speaker ID on both the line and response; NPC race, class,
faction and sex filters are ignored for them, and unknown actors retain the
earlier approximate filter comparison. Reports retain suppressed candidates
and the profiles used. NPC sex is not inferred; explicit NPC dialogue sex
filters still apply. Quest state, scripts, rank, cell and disposition are
ignored. Deleted records are skipped per source copy, without resolving
load-order overrides. Overlapping topic names are all tested. Spanish
alignment must agree with each inspected source copy; supplied English
alignment freshness is not certified by the report. Read full context before
editing. The run 39 replay and reviewed false positives are documented in
`scratch/20260908-missing-topic-links-review.md`. No enforcement is enabled.

**Pairing failures.** The additive `pairing_failures` field explains each
unpaired topic copy: reason is `tied_candidates`, `below_threshold` or
`no_overlap`; `signature_count`, `best_overlap` and `minimum_overlap` expose
the structural threshold. Candidates list every remaining English topic with
positive signature overlap, sorted by score then name/index, with `best`
marking all top-scoring copies. Snapshot-local Spanish/English topic indices
distinguish duplicate names; they are not stable record IDs. The candidate
pool excludes prior shared-ID/name matches and stays fixed during structural
matching. Ties take precedence over the threshold. These are structural
suggestions, not reviewed correspondences. The existing `unmapped_topics` list
and JSON version 2 remain unchanged. Translated cell filters can reduce
overlap; normal pairing does not normalize them.

**Cell pairing.** The additive `cell_pairing` section evaluates exact
exterior-cell label correspondences separately. Agreed names at shared grids
retain all source witnesses; missing, deleted, conflicting or malformed copies
and ambiguous reverse names prevent a correspondence. Interior records
(IS_INTERIOR) are excluded. Accepted and rejected evidence remains
inspectable. Suggestions compare the normal and cell-normalized topic
snapshots: `candidate`, `replacement`, `lost_pair` or `unpaired`. Each
identifies the Spanish copy, established origins, old/proposed English copy,
substituted cell labels, signature counts and before/after candidate overlaps.
Remaining ties retain their failure evidence. Candidate is a per-copy status;
another copy may already provide an origin for that name. Global competition
can affect a copy without its own substitution. Cell labels in suggestions
refer to the correspondence evidence in the same section. Snapshot indices are
not stable IDs. This section changes neither normal origins nor
`unmapped_topics` and never authorizes application. Exact labels only:
exterior-grid correspondence does not establish equivalent interior names or
cell-prefix reach. Review full context before accepting a pair.

**Cell recovery.** The additive `cell_recovery` section promotes only candidate
names with no normal origin. Every live Spanish Topic copy must use a
witnessed cell substitution and have a unique normalized signature for each
response. Exactly one English copy, searched across all live Topic copies
including already claimed ones, must provide one unique counterpart per
Spanish response; every Spanish copy must agree on the English name. Partial
matches, duplicate signatures, competing copies and existing-origin
replacements remain unresolved. Evidence retains source paths, topic/INFO
record positions, IDs, normalized signatures and unclaimed English responses.
Only Spanish responses feed speaker eligibility; unclaimed English responses
are never imported. Result scripts and prose are not identity proof in this
structural check; review their full context separately. Recovered names
participate in advisory findings: `diagnostic_unmapped_topics` reports the
remaining diagnostic gap, `unmapped_topics` and `pairing_failures` retain the
original matcher's coverage and refusals, and `cell_recovery.recovered` and
`.refused` expose the separate decision and supporting copies. This does not
change alignment, translation approval, source files or blocking checks. A
clean report still does not prove full coverage.

**Reviewed pairings.** Context-reviewed ambiguous pairs live in
`topic-pairings.json`, loaded by the CLI by default; `--reviewed-pairs FILE`
selects another version-1 document (an empty entries array disables reviewed
choices). Each entry names `topic_es`/`topic_en`, review evidence and reason,
plus `evidence_sha256`. The digest from `reviewed_pairing.basis` binds all
current refused candidate copies, INFO pairs, cell witnesses and full bytes of
their source files, using repository-relative paths. This deliberately
invalidates a choice after any edit to a participating master or source file,
including prose or scripts outside the matched responses. New candidate/copy
membership also changes the digest. Renew it only after reviewing the changed
context, never by blindly copying a stale report's digest. The review path and
reason are human evidence references, not proof of review.

A reviewed choice can select only one complete candidate per live Spanish
copy; it cannot replace an existing origin, resolve incomplete response
membership, import English-only responses or distinguish duplicate copies with
the same English name. `reviewed_pairing.accepted`/`rejected` exposes the
decision. Stale or inapplicable choices remain unresolved with reasons;
malformed or duplicate entries fail inspection. The review file is included in
the diagnostic's input hashes and checked for mid-run changes. Accepted
choices contribute to findings and `diagnostic_unmapped_topics` while normal
alignment stays unchanged.

## Tooling run log

| run | scope | units | accepted | corrected | disputed | commit |
|---|---|---|---|---|---|---|
| infra-1 | structured term store: field provenance and scoped identity | | | | | e1093d1b |
| infra-2 | structured term store: scoped JSON authority, lookup, exact exceptions, audited migration and safe name fixes; no translation edits | | | | | 04dcc4ee |
| infra-3 | isolated pass 6 preparation and saved verifier-result collection; launch/apply automation remains pending | | | | | adbeba63 |
| infra-4 | shared run review evidence across Claude and direct agent work; mixed run 30 replay; 102 tests pass | | | | | 51665316 |
| infra-5 | sequential checks runner with logs, thresholds, source binding and read-only status; 114 tests pass; live checks pass (`tmp/checks/run31-runner1/`) | | | | | 137d64d1 |
| infra-6 | reviewed dialogue/book application, exact link decisions, atomic files and resumable receipts; isolated run31 fixture passed; 129 tests and live checks pass (`tmp/checks/application-runner1/`) | | | | | 137d64d1 |
| infra-7 | completion evidence join and read-only STATUS draft; 138 tests and live checks pass (`tmp/checks/completion-runner1/`) | | | | | adeeea0f |
| infra-8 | preserve quoted ctx IDs and source paths; 139 tests and real NPC lookups pass; all checks pass (`tmp/checks/ctx-quoting1/`) | | | | | 5dd926fd |
| infra-9 | explicit source-extracted companions during fresh preparation; 150 tests and all checks pass; run33 preparation-only replay | | | | | bf0327ef |
| infra-10 | direct result registration with explicit verifier parent, fresh evidence and quoted arguments; 171 tests and all checks pass | | | | | bc26ab5f |
| infra-11 | exact-link decisions for unchanged reviewed dialogue; fresh parent, exact drops, authority and idempotent retries; 188 tests and all checks pass | | | | | d1177b43 |
| infra-12 | atomic alignment files, snapshot-bound candidates and content-bound atomic twin caches; 201 tests and all checks pass (DECISIONS 100) | | | | | adccec31 |
| infra-13 | read-only next-work recommendations with exact parents, unresolved targets and stale/conflict handling; 219 tests and all checks pass (DECISIONS 101) | | | | | dda1226b |
| infra-14 | explicit writer/verifier task handoffs with bound artifacts and full-context instructions; 232 tests and all checks pass (DECISIONS 102) | | | | | 2b7f4667 |
| infra-15 | proposed batch spelling diagnostic before application; explicit allowances and final checks retained (DECISIONS 106) | | | | | dc554e0d |
| infra-16 | bound frozen-unit extraction coverage through completion; DECISIONS 110 | | | | | ff36c186 |
| infra-17 | durable completion history and unique frozen-unit credit; DECISIONS 111 | | | | | 479cfbd0 |
| infra-18 | generated queue and ledger run log with exact Git commit lookup; DECISIONS 112 | | | | | 3698636f |
| infra-19 | advisory missing topic candidates; run39 replay and false-positive review; DECISIONS 113 | | | | | e4edcf63 |
| infra-20 | conservative named NPC attributes in advisory missing links; DECISIONS 114 | | | | | 92bfeef2 |
| infra-21 | reviewed 123-target missing-link sample; creature and runtime boundaries; DECISIONS 115 | | | | | 39123af2 |
| infra-22 | added `just fetch-references`: ignored shallow OpenMW stable checkout; initial fetch, repeat refresh and local-change guard verified; translation queue unchanged | | | | | cad3b40b |
| infra-23 | conservative Creature recognition and explicit speaker IDs in missing links; DECISIONS 116 | | | | | 9cdaec4f |
| infra-24 | complete unique cell-based advisory recovery; five names, preserved copy evidence and ambiguity; DECISIONS 123 | | | | | f2c45665 |
| infra-25 | source-bound reviewed topic choices; two accepted, stale evidence refused; DECISIONS 124 | | | | | 9267c48f |
| filenames | preserve Spanish letters in 640 filenames; identical content/build bytes, full round trips and 156 tests pass (DECISIONS 94) | | | | | be2261fb |
