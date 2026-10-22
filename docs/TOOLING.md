# Tooling decisions

<!-- history-note -->
> This file holds only what is in force. Superseded entries and older
> wording are deleted; git keeps them. Find an entry with
> `git log -S DEC-0417`, a run with `git log --grep RUN-A385`, and old
> wording with `git log -S "<phrase>" -- <file>`. Commits before
> DEC-0447 spell these `## 417.`, `DECISIONS 417` and `A385`.
<!-- /history-note -->

Tooling decisions: the why behind the scripts, the term store and the run
bookkeeping. Same numbering as DECISIONS.md (the two files share one
sequence; a number missing from one is in the other or was deleted). Only
live entries stay (DEC-0447): plan/261022-1259 shrinks this file to the
principles that span tools, with each tool's behavior in its docstring and
the why of a change in its commit body. An entry's heading reads
`## TOOL-NNNN. Title (YYYY-MM-DD)` and it is cited by that token; `just
cites` fails any other spelling.

## TOOL-0079. Terminology scope follows each translated field (2026-09-08)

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

## TOOL-0080. Current terminology lives in scoped JSON collections (2026-09-08)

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
hyphen instruction stays inactive under the tower-shield.legacy term; Resist Fire's instruction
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

## TOOL-0084. Run 30 preflight and validation follow-ups (2026-09-08)

Context: the complete preflight found two additional overrides explicitly
identified in the saved verifier notes but omitted from the initial dispute
list. The run 30 false-link overrides (a mistranslated link yields to the English, DEC-0078) are therefore not the entire override set.
Decision: also accept 21811258015411882 dropping "diamante" for the fabric's
"estampado de rombos", and 168302404413426767 replacing "juego de mesa ...
enano" with "vajilla dwemer", consistent with Detritus's dialogue and entry
DEC-0078. The final set is seven exact records in four chunks, each checked before
any forced application. Add one exact Diamond forward exception for the
fabric-pattern journal entry; do not weaken the gemstone rule elsewhere.

Consequences: the build exposed a decomposed accent in 1624416215278124343;
normalize "Insulté" to composed Unicode so the Windows-1252 ESP encoder can
write it. No spell allowances are added. The migration test now freezes the
migration report's inventory and verifies each legacy rule in the live store,
while allowing post-migration terms and reviewed exceptions. Current store
sizes are not historical migration invariants.
Status: applied; final checks and run status are recorded in STATUS.md.

## TOOL-0085. Project-owned review evidence across execution tools (2026-09-08)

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

## TOOL-0087. Required check evidence and thresholds (2026-09-08)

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

## TOOL-0088. Reviewed prose application and interruption recovery (2026-09-08)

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

## TOOL-0089. Completion from matching evidence (2026-09-08)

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

## TOOL-0092. Explicit companions during fresh run preparation (2026-09-08)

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

## TOOL-0094. Preserve Spanish letters in source filenames (2026-09-08)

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

## TOOL-0096. Ordinary direct-result registration without handwritten specs (2026-09-08)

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

## TOOL-0098. Exact-link amendments without handwritten specs (2026-09-08)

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

## TOOL-0100. Atomic alignment publication and context snapshots (2026-09-08)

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

## TOOL-0101. Read-only next-work recommendations (2026-09-08)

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

## TOOL-0102. Explicit direct-agent task handoffs (2026-09-08)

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

## TOOL-0106. Check proposed spellings before application (2026-09-08)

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

## TOOL-0110. Bind frozen-unit credit to reviewed extraction (2026-09-08)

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

## TOOL-0111. Preserve completion as immutable history (2026-09-08)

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

## TOOL-0112. Generate progress without resetting editorial history (2026-09-08)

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

## TOOL-0113. Advisory missing topic links before enforcement (2026-09-08)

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

## TOOL-0114. Conservative NPC attributes in missing-link diagnostics (2026-09-08)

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

## TOOL-0115. Broader missing-link review: actor kinds before runtime rules (2026-09-08)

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

## TOOL-0116. Known creatures require explicitly addressed topic responses (2026-09-08)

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

## TOOL-0118. Investigate topic-pairing gaps before expanding recovery (2026-09-08)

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

## TOOL-0119. Explain advisory pairing failures at the matching decision (2026-09-08)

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

## TOOL-0120. Keep cell-based pairing proposals separate from established origins (2026-09-08)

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

## TOOL-0121. Report exterior-cell proposals without changing normal pairing (2026-09-08)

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

## TOOL-0122. Confirm cell-based topic identity without approving its prose (2026-09-08)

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

## TOOL-0123. Recover only structurally unique unmapped topic names (2026-09-09)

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
Thirsk; Imperial @ley# matches both Imperial law and Apelles Matius. TOOL-0122
settled their contextual identities, but that review is not encoded as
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

## TOOL-0124. Bind contextual topic choices to their complete source evidence (2026-09-09)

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

The TOOL-0122 review's recorded source/master hashes were rechecked unchanged.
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

- Term store TODO 2: sense selection and broader explicit matching (entry TOOL-0080).
- Bundling `just ctx` output into each batch file (TODO 5) is not started.

## TOOL-0130. Deleted topics are not protected phrases (2026-09-09)

Decision: `scripts/protect.py` skips any Dialogue record flagged DELETED when it builds the list of topic ids a rewrite must keep. The Spanish plugins delete 1330 English topics so that Spanish-id topics can replace them, and some of those English ids are also Spanish words ("saber", "Arena", "Nords"); a deleted topic never links in game, so a match against it was noise that forced units by hand (nine of run 29's eleven forced records, DEC-0078(1)). The speaker test for live topics is unchanged.
Consequences: one condition in protect.py, one test (tests/test_protect.py); the owner call of STATUS.md closed.
Status: applied.

## TOOL-0134. Quest names are not link-bearing (2026-09-09)

Decision: the batch link check (`protect.links_text`, used by `scripts/batch.py` extract and apply) treats journal quest-name records (quest_state Name) like Books: no topic links to protect. OpenMW renders quest names as plain strings (`apps/openmw/mwgui/journalviewmodel.cpp:155` visitQuestNames passes `quest.getName()` straight to the list; the only `parseHyperText` call is line 108 inside `BaseEntry::ensureLoaded`, over entry bodies), checked at references/openmw commit f4bec41444214a7903bebd178389ca22ca13f646 (openmw-0.51.0). Before this, mistranslated titles that happened to contain a topic id forced whole journal units by hand (nine of run 50's twenty forced files, DEC-0133(1)).
Consequences: `links_text` in protect.py, `meta.quest_state` written by extract; five tests in tests/test_protect.py (134 tests pass).
Status: applied.

## TOOL-0137. One-line install: a release config directory OpenMW chains (2026-09-09)

Context: installing the translation meant editing openmw.cfg by hand (two `data=` lines, four `content=` lines) and running `openmw-iniimporter` over `data/Morrowind.ini` to carry the character-creation questions and level-up messages, which live in the ini and in no plugin (`apps/openmw/mwgui/charactercreation.cpp:45` reads them from `Fallback::Map`). The importer is not in the dev shell and not something a player should need.
Decision: `just release` assembles `release/tes3-es/` (the built plugins, the tracked `data/` assets, and an `openmw.cfg` with `data="."`, the four `content=` lines and the ini text as `fallback=` lines) and zips it. A player adds one line, `config="/ruta/a/tes3-es"`, at the end of their openmw.cfg. OpenMW's `config` and `fallback` options are both composing (`components/files/configurationmanager.cpp:182`, `apps/openmw/options.cpp:84`), and a relative `data=` in a chained config resolves against that config's own directory (`processPaths(variables, path)`, configurationmanager.cpp:385), checked at references/openmw commit f4bec41444214a7903bebd178389ca22ca13f646 (openmw-0.51.0). `scripts/fallback.py` replicates the importer's key rule (Section:Key -> Section_Key, verbatim value after the comma; `apps/mwiniimporter/importer.cpp` mergeFallback) for the 60 text keys only: the Question sounds and gameplay numbers are not a translation's to change, and a missing key fails the build rather than shipping an English question. Rejected: distributing a full Morrowind.ini for players to copy over their own (clobbers their settings, and OpenMW never rereads it).
Consequences: `just release`, `scripts/fallback.py`, five tests in tests/test_fallback.py (139 pass), README "OpenMW setup" split into Players and Development, `release/` ignored. Not yet verified on a real OpenMW install; the first player report or a local run closes that.
Status: applied.

## TOOL-0138. The Morrowind.ini text is edited as `Ini` records in ini/Morrowind.json (2026-09-09)

Context: the 60 ini strings (10 class-quiz questions with three answers each, 20 level-up messages) had never been through a pass: spell, variety and the batch tooling walk JSON record directories, and the ini is a Windows-1252 file nobody scanned. Entry TOOL-0137 made them part of the release, so they needed the same review path as a dialogue line.
Decision: `scripts/ini_text.py unpack` mirrors the text keys as `{"type": "Ini", "id": <fallback key>, "section", "key", "text"}` records in `ini/Morrowind.json`, the edited source; `just build` runs `pack`, which rewrites only those values inside `data/Morrowind.ini` and leaves every other byte (encoding, CRLF, comments, gameplay numbers) alone, so the ini stays what the release and `openmw-iniimporter` read. `align.FIELDS` gains `"Ini": ("id", ["text"])`, which is all spell.py, variety.py and batch.py need; the `spell`, `variety`, `batch-extract` and `batch-apply` recipes pass `ini` after `src/*/`. `ini_text.py batch` writes a batch.py-shaped batch with the English from the game's own English ini, since align.py has no English plugin field to pair these with. Rejected: a fake record type inside `src/Espanol - Morrowind/` (the join would ship it to tes3conv), and translating the ini by hand outside the loop (no spell or variety coverage, no verifier).
Consequences: `ini/Morrowind.json` (60 records), `scripts/ini_text.py`, four tests in tests/test_ini_text.py, the recipe changes above; the first unit through it is DEC-0139.
Status: applied.

## TOOL-0142. The batch link check mirrors the engine's keyword matching (2026-09-09)

Decision: `protect.Vocabulary.topics_in` now matches topic ids the way OpenMW's KeywordSearch does (references/openmw commit f4bec41444214a7903bebd178389ca22ca13f646, `apps/openmw/mwdialogue/keywordsearch.cpp` lines 39-99): a match may start at the text start or after one of the seven separators `\n \r space tab ' " ( [`, nothing is required after it (so "sanador" links inside "sanadora"), and overlapping candidates are resolved by the globally longest match, not the leftmost. The old leftmost-longest regex reported "gremio de luchadores" as dropped inside "maestro del Gremio de Luchadores" and "sanador" as dropped when the text said "sanadora". On top of the mirror sits one project policy, `whole_word_only`: the OLD text is protected only for whole-word links (a topic inside a longer word, "entrega" in "entregado", is an accidental prefix link and is never a constraint), while the NEW text is credited with every engine-true link. `batch.py check_item` also reads dialogue_type and quest_state from the src record in hand instead of `meta`, because the workflow's writer and verifier emit items without meta, so entry TOOL-0134's quest-name exemption never fired on workflow batches.
Consequences: replaying every applied batch item, reported drops go from 369 to 320 (74 false positives gone, 25 genuine drops newly seen). Seventeen new tests; 161 pass. One of the genuine drops is an engine fact worth an audit: an inverted mark directly before a topic ("¿Drulene Falen") is not a separator, so the topic does not link; STATUS lists the audit.
Status: applied.

## TOOL-0146. Engine UI strings ship as l10n YAML in data/, checked by nothing (2026-09-09)

Decision: OpenMW's own UI strings are translated by adding `data/l10n/<Context>/es.yaml` files, one per context, alongside the eight upstream ships (references/openmw commit f4bec41444214a7903bebd178389ca22ca13f646). They are found through the VFS, not by an install path: `components/l10n/manager.cpp` `readLangData` builds `l10n/<name>/<locale>.yaml` and asks the VFS for it, so any data directory supplies them, and the project's `data/` is already one. The same drop makes "español" selectable in Options -> Language, because `apps/openmw/mwgui/settingswindow.cpp` builds that dropdown by walking the VFS for `l10n/**/*.yaml` and taking the stems, skipping the fake `gmst` locale. The player then has `preferred locales = es,en`; `gmst overrides l10n` stays at its default `true`, so a GameSetting still beats a YAML string wherever both exist. `just release` must carry the new directory: the rsync in the justfile lists `Bookart Sound Textures` explicitly and silently omits anything else.
Consequences: nothing in the project checks these files. `spell.py`, `lint` and `variety.py` all scan `src/` and take their fields from `align.py`, which maps record types, not YAML keys, so the 456 keys have no spelling, glossary or variety gate and are reviewed by hand. The failure mode that matters is not a typo in the Spanish but a broken ICU placeholder or `\n`: `Manager::readLangData` catches the parse failure, logs "Cannot load message bundles" and moves on, so one malformed file drops its whole context back to English at load with nothing on screen to say why. `scripts/l10n_check.py` (`just l10n`, 18 tests) covers what can be checked mechanically: key parity, order and duplicates against the pinned `en.yaml`, YAML parse, and ICU placeholder and plural-skeleton identity, which is the class of mistake that causes the silent drop. It warns without failing on a renamed argument, on a value that disagrees with the GameSetting the engine's `gmst.yaml` maps its key to, and on a value still identical to the English. It reads keys with `yaml.BaseLoader`, because `On`, `Off`, `Yes` and `No` are real keys in the Interface context and YAML would otherwise read them as booleans. Spelling and glossary remain uncovered and are reviewed by eye. The strings are also pinned to an OpenMW version: an upgrade that adds or renames keys leaves the new ones falling through to the secondary language.
Status: proposed; applied with the l10n pass.

## TOOL-0149. `just links`: the inverted-mark link check (2026-09-09)

Decision: `scripts/link_marks.py` (`just links`, run first by `just lint`, a row of `scripts/pass6/checks.py` with threshold 0) reports every DialogueInfo line where a topic id would link if "¿" or "¡" were separators and does not link as written. It reuses `protect.trie_matches` and `resolve_overlaps`, the engine mirror of entry TOOL-0142, on two versions of the text (the marks replaced by spaces, and the original) and reports the difference, so overlaps are resolved the way `KeywordSearch::highlightKeywords` resolves them (references/openmw f4bec414, `apps/openmw/mwdialogue/keywordsearch.cpp:45`: the separators are `\n \r space tab ' " ( [`, compared byte-wise, so the multi-byte marks never match). Three classes are not reported: a topic that also links elsewhere in the line; a prefix match ("guardia" inside "¡GUARDIAS!", "salud" inside "¡Saludos"), which `whole_word_only` already declares an accidental link the project never counts; and a Topic response that echoes its own topic ("¿Contrabando? No sé nada de eso"), because the player clicked that topic to hear the line. Voice lines are skipped. Accepted lines go in `link-keep.tsv` (id, topic, note), stale rows are counted on stderr, and the summary line goes to stderr so `just lint --json` keeps a JSON stdout. Five tests in `tests/test_link_marks.py`, one row added to `tests/test_checks.py`.
Consequences: the first run reported 356 lines, 162 after the three filters; the audit (DEC-0150) took it to 0 with 10 keeps. What it cannot tell is a homonym: a Spanish topic id that is also an ordinary word ("preparado", "lanza", "Habla", "tanto", "matarme", "preguntas") is reported whenever the word opens a question, and the English line never linked anything; those are the keep rows. `topic_collisions.py` answers that with the English topic id, and folding its English-side test into this check is the next refinement if the keep file grows.
Status: applied.

## TOOL-0160. The legacy migration ledger is provenance, not a freeze (2026-09-10)

Context: entry TOOL-0080 migrated the old glossary TSVs into `terms/core/collection.json` and proved the migration lossless with `tests/test_term_migration.py`, which compared every migrated `.legacy` term's Spanish forms, exceptions, reservations and replacements against the line-by-line ledger in `terms/migration-report.json`. The proof was never retired, so it became a translation constraint: a legacy rendering could not change without failing the test. Pass 7 held 39 reviewed renames behind it (DEC-0154, DEC-0156, DEC-0157) and could not record five more (DEC-0159).
Decision: the archive stays and the freeze goes. The test keeps checking that the archived TSV bytes hash to the ledger, that every old row is listed with a disposition, that every term id the ledger names still exists, and that each migrated term keeps the row's English form and its original note in `legacy_notes`; it no longer compares a migrated term's Spanish forms, exceptions, reservations or replacements against the ledger, and the historical totals stay as recorded. Migrated terms keep their `.legacy` ids (294 exceptions and the index reference them) and change under the same rule as every other term: a decision reference per change, the retired form in `rejected`. The 138 legacy terms with provenance `partial` remain unenforced until a pass documents them.
Consequences: `tests/test_term_migration.py` rewritten (the frozen-comparison test becomes the archive check, docstring updated); no data change in this step. The held pass 7 rows are applied next with their own DECISIONS entry.
Status: applied.

## TOOL-0165. `just lint` indexes English forms by first word (2026-09-10)

Context: `just lint` took 2m33s, of which `scripts/glossary.py check` took 145s. `analyze` ran every term's English `word_re` against every aligned row: about 1,040 forms times 45,000 rows, 47 million regex searches, then walked all 1,018 terms per row again for the reservation check.
Decision: `compile_scope` keeps the compiled terms and adds an index of English forms keyed by the form's first run of word characters. `word_re` anchors a form at word boundaries, so a form can only match a text that contains that first word as a whole word; a row's word set therefore selects the forms worth searching, and the original pattern still decides. The per-row loop visits only the terms that matched or that carry reservations, in term order, so the findings come out in the same order. The matching semantics, `fold` and `word_re` are unchanged.
Consequences: 880 thousand searches instead of 47 million; the check takes 10s and `just lint` 21s. The `--json` report before and after is byte-identical (2.17 MB) and the 188 tests pass. What is left is regex work on long book rows and the character-level `fold`; the next saving is skipping `align` when `src/` has not changed.
Status: applied.

## TOOL-0166. Spellchecking asks `hunspell -l`, never `-a` (2026-09-10)

Context: `-a` returns correction suggestions, and generating them is an ngram search over the whole dictionary run once per rejected word. Three call sites asked for them. `spell.py` printed them in its report; `pass6/spell_batch.py` passes them to a translator; `spell_seed.py` discarded them outright and kept only whether the word was rejected. The cost scales with how much is unknown, which is exactly the mid-pass and re-seeding case: `spell_seed.py` over the three English masters took 8m18s, and `spell.py` over `src/` with the allowlist emptied (7789 unknown words) took 116.5s.
Decision: one `spell.ask(words, dictionary)` asks `hunspell -l`, which lists the words it rejects and nothing else. The `near` kind is dropped -- the report is read by someone who can already spell -- so `kind` reports only "accent", and the accented forms are no longer inferred from a suggestion list but asked for directly: variants are generated from the accent-stripped word and the dictionary says which it accepts. Three words ride along with every batch. A known-bad and a known-good one prove the dictionary loaded, because with `-l` a run that dies after printing nothing is indistinguishable from "everything is spelled correctly" and would report 0 unknown words and pass the gate. A nonsense apostrophe word reveals whether the dictionary counts an apostrophe as a word character -- en_US does and judges "Aren't" whole, es_ES does not and only ever judges the fragments -- so a contraction is read back the way that dictionary actually tokenized it.
Consequences: `spell_seed.py` takes 6.3s instead of 8m18s and its output is byte-identical; `spell.py`'s worst case takes 3.7s instead of 116.5s over the same 7789 unknown words and 79465 occurrences; `just spell` takes 4.3s instead of 6.5s. Accent classification gains six cases the suggester never ranked into its list ("Anora" against "añora", "Tanar" against "tañar") and loses none. The report keeps its columns and its summary line, so `pass6/checks.py` is unchanged, but the `near` kind never appears again and the suggestions column now holds only accented forms. The hand-rolled `-a` response parser and its `strict` protocol validation are gone, replaced by the canary check. 171 tests pass.
Status: applied.


## TOOL-0167. The topic graph is checked in both directions, and topic pairing gets a fourth stage plus an override file (2026-09-10)

Context: `just links` (TOOL-0149) catches one cause of a missing hyperlink, the inverted mark, and `just topic-collisions` (DEC-0064) reports stray links only for single-word ids hunspell knows, under nix. Neither says whether the Spanish dialogue offers the player the same topics the English does. While building the check, the alignment turned out to skip 70 live topics (201 dialogue lines with no English beside them in any pass): `align.pair_topics` signatures include `speaker_cell`, and cell names are translated, so Bloodmoon's per-settlement lines never matched; and Bethesda ships the same entries under `pilgrimage` and its typo `pligrimage`, which one-to-one pairing could not hold.

Decision: (1) `scripts/topic_graph.py` runs the engine's keyword walk (`protect.trie_matches`, `resolve_overlaps`, `whole_word_only`, per TOOL-0142) over both texts of every aligned dialogue line with the live topic ids of each language, keeps a link only when the line's speaker filters are compatible with a response of that topic, ignores a response echoing its own topic, maps Spanish ids to English through `topic_collisions.english_ids`, and reports `missing` (English links, Spanish does not) and `stray` (the reverse) to `tmp/topic-graph.tsv`, summary on stderr, exit 0. Exceptions: `topic-collisions-ok.tsv` for stray rows, `topic-graph-keep.tsv` for missing rows; both accept `*` as the id for a whole topic (note required), and stale rows are counted. `just topic-graph` runs it; it joins `just lint` and the check set once the DEC-0163 rewrites land, with both counts required at 0. (2) `topic_collisions.english_ids` excludes the DELETED rename stubs from pairing, treats an unclaimed English topic all of whose entries sit in one live Spanish topic as a second name for it, and votes through aligned lines for whatever is still unpaired. (3) `align.pair_topics` gains stage 4, `pair_by_shape`: same master, same entry count, identical cell-insensitive filter sequence, ties broken by a strictly unique maximum of shared hard tokens, iterated to a fixpoint, never overriding an earlier pair; refusals go through the existing `failures` diagnostic. `dialogue_fallback` places the entries such a topic leaves without English by the same cell-insensitive shape, only where there was nothing. (4) `topic-pairs.tsv` at the root (topic_es, topic_en, note) is read before every stage for the coin flips no rule can settle; a row naming a missing topic is stale on stderr. `SIG_FIELDS` is unchanged.

Rejected: dropping `speaker_cell` from `SIG_FIELDS` (changes every signature; a rebuild and a full diff first); pairing by AddTopic (none of the 70 is granted by one) or by record order (35% to 59% of consecutive pairs ascend); pairing on an entry subsequence (starts guessing).

Consequences: `tmp/aligned.tsv` grows by rows only, none changed; 13 rows in `topic-pairs.tsv` settled by reading both topics; `Tumbas de Skaalara` has no English topic at all (a Spanish-only addition, deferred). Tests in `tests/test_topic_graph.py` and `tests/test_topic_pairs.py`. Counts in the STATUS run log.

## TOOL-0168. A batch item may unprotect the stray links it is meant to lose (2026-09-10)

Context: `batch.py apply` refuses an item whose rewrite drops a topic id the old Spanish linked as a whole word, which is right for every pass but the one that removes stray links (DEC-0163(2)): there the drop is the point, and `--force` waives every other check with it.

Decision: an extract report category of the form `stray:<topic_es>` makes `extract` add `"unprotect": [topic_es, ...]` to the item, and `apply` leaves exactly those ids out of the link protection for that item; `protect` is still computed and listed as before, `unprotect` overrides it for the named ids. An item whose `es_new` equals `es` is a counted no-op. `tmp/triage/graph_to_batches.py` turns `tmp/topic-graph.tsv` into such a report and chunks the extract by topic.

Rejected: `--force` for the stray chunks (waives the placeholder and register checks too); dropping link protection for the whole pass.

Consequences: 5 tests in `tests/test_batch.py`; 227 tests.

## TOOL-0169. `just voice-ui`: Spanish voice files are generated and promoted through a local ElevenLabs tool (2026-09-10)

Context: the chargen audio under `data/Sound/Vo/Misc/` was produced by hand in the ElevenLabs web app and documented in a README beside the files. The remaining voice corpus is about 6,400 files across three plugins, organized by voice bank (race and sex, plus Ordinators and the scripted Misc lines), and every file's transcription and translation already sit in the dialogue records (`sound_path`) and script `Say` lines.

Decision: (1) `scripts/voice_ui/` (stdlib only) joins the English file tree under `$MW_DATA/Sound/Vo` to the records in `tmp/en/*.json` and `src/` on the normalized sound path (backslashes, leading `vo/`, case, `.wav` vs `.mp3`), groups files by bank or by Misc stem prefix, and serves a single-page UI at `just voice-ui`: one ElevenLabs voice per group, candidates generated per file or for a whole group, playback of English, Spanish and candidates, promotion into `data/Sound/Vo/<same path>`. (2) Candidates are normalized with ffmpeg to the English file's integrated loudness and re-encoded to the game format (mono, 44.1 kHz, 64 kbps MP3); raw API output is kept beside them under `tmp/voice-candidates/`. (3) `voice/voices.json` holds the voice, model and settings per group key, an opaque string so later passes can add finer keys (per class, per speaker) without a format change; `voice/provenance.json` records how every promoted file was made, including the 32 hand-made chargen files as `manual`. The Misc README is gone. (4) Promotion reruns `scripts/voice_progress.py`. (5) The API key comes from `ELEVENLABS_API_KEY` or, failing that, `.envrc`, now ignored by git.

Rejected: ElevenLabs dubbing (translates on its own, no control over the text); speech-to-speech (keeps the source language); a per-NPC voice now (the game itself shares one voice per race and sex; deferred as polish).

Consequences: `tests/test_voice_catalog.py` (29 tests, 256 total); the spec is `scratch/20260910-voice-ui-spec.md`. The `b/m` group carries a placeholder premade voice from the live test; no generated file has been promoted yet.

## TOOL-0170. Voice files with no spoken words are marked "no speech" and count as done (2026-09-10)

Context: several hundred English voice files are not speech at all -- vampire hit grunts, werewolf noises, screams and laughs. They need no Spanish override: the game falls back to the English file, which is already the right sound. Before this they sat in the voice UI forever as "missing Spanish", inflated the generate-missing estimates and held the progress bar below 100 percent.

Decision: (1) `POST /api/skip` records the mark in `voice/provenance.json` as `{"tool": "none", "reason": "no speech", "marked": "<stamp>"}` under the original-case path, beside the `elevenlabs` and `manual` entries; `DELETE /api/skip` removes it. A file cannot be both marked and promoted: marking one that has Spanish audio is a 409, and promoting a marked file replaces the mark. (2) `POST /api/skip-group` marks every file of a group with no English and no Spanish text and no Spanish audio, for the vampire and werewolf banks. (3) `scripts/voice_progress.py --provenance voice/provenance.json` counts marked files as ported, so the README bar and the group counts read `(with_spanish + skipped) / files`; the flag is optional and the script still works without it. (4) The UI greys marked rows with a "no speech" tag, offers "No speech" (prominent on textless rows) and a two-click "Unmark", a "skipped only" filter and `n` on the row cursor; generate-missing and its character estimate ignore marked files.

Rejected: a separate `voice/no-speech.json` (a second file to keep in sync for the same per-file fact); deleting such files from the catalog (they must stay visible and reversible, and the English is the shipped audio).

Consequences: `tests/test_voice_catalog.py` grew store and progress-counting tests (263 tests). Nothing is marked yet; the vampire and werewolf banks are the first candidates.

## TOOL-0171. Candidate ids are UUIDv7 strings, and a fresh candidate plays itself (2026-09-10)

Context: candidate numbers were "highest existing plus one", scanned from the candidate directory. Deleting the last candidate removed the directory, so the next candidate for that file was number 1 again and reused the `/audio/cand/<path>/1` URL; Chrome then replayed the stale audio it had buffered under that URL, and the new take could not be heard at all.

Decision: (1) a candidate id is a UUIDv7 string (`store.uuid7()`, RFC 9562: 48-bit unix milliseconds, version 7, variant 10, the rest from `secrets`, monotonic within a process; `uuid.uuid7` is used when the interpreter has it). Files are `<id>.raw.mp3`, `<id>.mp3`, `<id>.json`; `Store.candidate_ids` returns them sorted, which is creation order; `candidate_files` refuses anything that is not a lowercase hyphenated v7 id, since the id becomes a filesystem path, and the server turns that refusal into a 400. `next_candidate` is gone. (2) The `candidate` field in candidate metadata, in provenance entries, in `/api/promote` and `DELETE /api/candidates` bodies and in the `/audio/cand/<path>/<id>` route is the id string. (3) `Store.migrate_candidates()` runs on server start: every `<int>.*` triple is renamed to a fresh id in ascending number order, its metadata is rewritten, and a provenance entry whose `candidate` is an int is pointed at the new id when the number matches a renamed triple (otherwise the int stays as a record of a candidate that no longer exists). (4) Candidate audio URLs carry `?v=<created>` as a cache-buster, which the server ignores, so a reused URL could not serve stale audio even in principle. (5) The UI plays a per-row Generate's new candidate immediately by clicking that candidate's own chip button, so the chip shows the playing state, another play stops it and `p` promotes it; generate-missing jobs never autoplay. Chips keep a short ordinal label (#1, #2 ... by creation order) that the 1-9 keys address, and carry the full id in the tooltip.

Rejected: a counter file per directory (one more thing to keep in sync, and still reusable after a manual delete); keeping integers and appending a random query string only (the file names would still collide across a delete-and-regenerate cycle).

Consequences: the three numbered candidates on disk were migrated (`b/m/Atk_BM003` 3 and 4, `b/m/Hlo_BM001` 1) and the `b/m/Atk_BM003.mp3` provenance entry now names the id of its take. `tests/test_voice_catalog.py` grew uuid7, id-validation and migration tests (269 tests). The spec is `scratch/20260910-voice-ui-spec.md`.

## TOOL-0172. A group's voice is cloned from its own English lines, and every file records which voice made it (2026-09-10)

Context: the premade and library voices sound nothing like the game's own actors, and the hand-made chargen files proved that a clone of the original English audio is what works. Cloning meant leaving the tool for the ElevenLabs web app: pick files, join them by hand, upload, copy the id back into `voice/voices.json`. Nothing recorded which voice a promoted file was actually made with either, so re-cloning a bank silently left older files in the old voice with no way to see it.

Decision: (1) file rows carry a checkbox and the file list gets a "Voice sample" bar (`n selected, total m:ss`, "Select shown", "Clear", "Build sample", `x` on the row cursor). The selection is per group, in memory, and survives filter changes and lazy rendering. (2) `POST /api/samples` concatenates the selected English files in catalog order with 250 ms of silence between them -- the gap is generated once with `anullsrc`, the files are joined with the concat demuxer and the result is re-encoded with libmp3lame to mono 44.1 kHz 64k, so the frames are clean -- into `tmp/voice-samples/<group key with / as _>/<uuid7>.mp3` beside a `<uuid7>.json`; `GET /api/samples/<key>`, `DELETE /api/samples` and `GET /audio/sample/<key>/<id>` complete the set, and a selection over 25 files or 10 minutes (the instant-cloning limits) is a 400 before any ffmpeg runs. (3) `POST /api/voices` uploads the sample to `POST /v1/voices/add` as `multipart/form-data` built by hand from the stdlib (`eleven.multipart_body`, boundary from `secrets.token_hex`, fields `name`, `description`, `labels` = `{"project": "tes3-es", "group": "<key>"}`, `remove_background_noise`, one `files` part), then assigns the new voice to the group and records `cloned_from` (sample, paths, stamp) in its config. The UI asks for the name in an in-page modal, never a browser dialog. (4) A file entry carries `voice_id`, `voice_name` and `voice_mismatch` -- true when the file has Spanish audio and the voice that made it is not the group's current voice, a missing id on either side included. Mismatched rows show an amber "made with <voice>" line, mismatched candidate chips an amber outline, and there is a "voice mismatch only" filter (`mismatch=1` in the hash) and a `k mismatched` count in the group header. (5) `scripts/voice_ui/backfill_voices.py` resolved the 32 hand-made `manual` provenance entries against the account's voice list (exact name, then a unique case- and accent-insensitive prefix, with an alias table for the two Ergalla clones the old notes could not tell apart, one of them spelled "Sococius").

Rejected: professional voice cloning (needs 30 minutes of audio and a verification step); building the sample with the concat demuxer alone without re-encoding (mixed frame headers, and the durations ffprobe reports drift); a `window.prompt` for the voice name (a browser dialog, which this UI does not use anywhere else); guessing the two Ergalla clones apart by a prefix rule (both names are prefixes of each other's account name).

Consequences: `tests/test_voice_catalog.py` grew multipart, sample-limit, mismatch, name-resolution and sample-id tests (293 tests). The backfill resolved 29 of the 32 manual entries; the three `chargenwalk` files keep a name-less entry because the old notes never recorded their voice. No voice was cloned against the account yet: the request builder is unit-tested and the HTTP layer was verified against a local stub. The spec is `scratch/20260910-voice-ui-spec.md`.

## TOOL-0174. The topic graph is a gate: `just lint` and the check set require 0 missing and 0 stray (2026-09-10)

Context: TOOL-0167 said the check would join the gate once the DEC-0163 rewrites landed; DEC-0173 landed them.

Decision: `just lint` depends on `topic-graph` beside `links`; `scripts/pass6/checks.py` runs `just topic-graph` and requires both counts at 0, reading the summary line on stderr. Exceptions stay per line in `topic-graph-keep.tsv` and `topic-collisions-ok.tsv` with a note each; a stale row is reported and should be removed in the commit that made it stale. `topic-collisions` (hunspell, nix) is kept as the wider single-word probe but is no longer the measure.

Rejected: wildcard rules per topic (DEC-0173).

Consequences: the check set has seven checks; `just lint` takes about twenty seconds longer.

## TOOL-0175. The topic pairing is a committed registry, checked by `just topics` (2026-09-10)

Context: `align.pair_topics` guessed the English-Spanish topic pairing on every run -- four heuristic stages behind a 15-row `topic-pairs.tsv` (TOOL-0167) -- so a rename, a lost entry or a changed filter could silently re-pair a topic and nothing failed.

Decision: (1) `topics.tsv` at the root is the registry: `master, kind, topic_en, topic_es, note`, one row per Topic record of either language, sorted by master in load order, kind, then `topic_en` case-folded; an empty side (no Spanish record of its own, or no English original) needs a note. Only `Topic` rows are required: Greeting, Voice, Persuasion and Journal ids are identical in both languages, so a row of another kind records a divergence that should not exist (the three `HH_...TreaClaro` journals). (2) `scripts/topics.py seed` writes the registry from the current pairing, keeping the notes already written; `check` reports a live record with no row on either side, a stale row (including one naming another kind or master), an over-claimed id and a Spanish id of another kind that no English master carries, exits 1 on any, and warns when the stages would pair a topic differently. (3) `pair_topics` takes the registry as stage 0: a row's pair is forced, an empty-sided row takes its topic out of the running, and the four stages only run for what the registry does not name; an id naming two records in one master (`Imperio`) stays with the stages, and `topic_collisions.english_ids`, which has no master, keeps them too. (4) `topic-pairs.tsv` is retired into it, `rename_topic.py` rewrites the row of every master it renames in, and `just topics` joins `just lint` and the check set at 0 problems.

Rejected: rows for Journal/Greeting/Voice/Persuasion (identical ids; a rule is cheaper than 3200 rows); requiring every English Journal or Greeting record to have a Spanish one (a plugin need not override a record); blocking one-sided rows in `english_ids`, which lost the `Fuerte Frostmoth` links its own vote recovers.

Consequences: 2195 rows (2192 Topic, 3 Journal), 13 without an English topic and 39 without a Spanish one, notes on all of them; `tmp/aligned.tsv` byte-identical, `just topic-graph` 0/0, `just lint` name rows 0; `check` costs about seven seconds. Nine unsettled pairings and the three mangled journal ids are STATUS deferred items. Tests in `tests/test_topics.py` and `tests/test_topic_pairs.py`; 320 tests.

## TOOL-0177. Alignment coverage is a gate: every live field of either language is in a pair (2026-09-10)

Context: `tmp/aligned.tsv` holds pairs, so the two remainders are invisible in it -- a live English field no Spanish record translates, and a live Spanish field with no English original. `just align` printed "931 unclaimed English lines listed for review" for the first, which overcounts (a topic paired twice reports its own claims as spare), and counted the second not at all.

Decision: (1) `align.Coverage` collects both while the records are in memory -- every live English field, the ones a Spanish field claimed, and every Spanish field dropped for want of English -- and `align.py` writes them to `<out>.coverage.tsv` (side, type, id, topic, field, layer, source, text) beside the table; `just align` stays the only producer and nothing parses `src/` twice. Live means what the alignment means: `align.FIELDS` types and fields only, no DELETED record, no blank field; Cell names and Dialogue topic ids are identity, not fields, and are gated by `just topics` and rename_cell.py. (2) `scripts/coverage.py check` reads the sidecar against `coverage-keep.tsv` (side, type, id, field, note; `*` for every field of a record), reports `en-only`, `es-only` and `stale` one line each, writes `tmp/coverage.tsv` with the first 80 characters of the text, and exits 1 on any. A stale row is its own problem class: an exception that excuses nothing is a decision that no longer describes the tree. (3) `align.rename_stubs`: where one live entry and one DELETED stub of a topic in a file carry the identical text, the stub names that entry's vanilla id. It is consulted only where nothing else found English, so it cannot move a row. (4) `just coverage` runs it; `scripts/pass6/checks.py` gains the command and a metrics branch requiring all three counts 0.

Rejected: adding rows to `aligned.tsv` for the unpaired side (every consumer reads it as pairs); re-running the pairing inside `coverage.py` (a second parse for data align already has); exception rows for untranslated lines (that is a translation run, not a note).

Consequences: the stub rule paired 160 journal and quest-name lines, additions only (45485 -> 45645 rows, no row changed); the first reading is 122 en-only, 46 es-only, 0 stale, 2 kept, so `coverage` is not on the `lint` line yet -- the en-only side is a 121-record translation run and the es-only side is alignment residue, both STATUS deferred items. Tests in `tests/test_coverage.py`; 337 tests.

## TOOL-0179. Duplicate dialogue is a gate: the loader replay, `just dupes` (2026-09-11)

Context: a Spanish plugin translates a master by overriding its records, and DEC-0178 found it adding instead -- an invented info id puts a second line in the topic, and a renamed topic leaves the English one standing. Nothing measured either, because both are invisible in a table of pairs: the duplicate is a pair, and the English topic is a record nobody claims.

Decision: (1) `scripts/dupes.py` replays the four Spanish plugins over the three English masters with the loader's dialogue semantics, cited in its docstring against references/openmw at openmw-0.51.0 (f4bec41): topics are shared by case-folded id and a plugin re-declaring one appends into the InfoOrder the masters filled (store.cpp:1062-1083); `insertInfo` overwrites a known id and re-assigns its deleted flag, so a later live record resurrects a deleted one (infoorder.hpp:20-59); `removeDeleted` runs once, in `Dialogue::setUp`, after the last content file (infoorder.hpp:72-85, loaddial.cpp:118-122, store.cpp:1007-1013); a DELETED Dialogue erases the whole topic with every info any master or earlier plugin gave it (esmstore.cpp:450-455, store.cpp:1087), and that branch continues without re-pointing `dialogue`, so an INFO after a DELETED DIAL lands in the previous topic -- the replay reproduces the bug and a deletion file therefore carries no infos. (2) `check` reports `line` (a live Spanish info a surviving English info of the topic still fires beside, on `align.entry_shape`; both the invented and the English id, and an entry with neither text nor sound file is not a line on either side), `topic` (a `topics.tsv` Topic row with both sides filled and differing whose English topic survives with infos) and `stale`, exits 1 on any, exceptions in `dupes-keep.tsv` (kind, topic, id, note; `*` id for a whole topic). (3) `report` prints the plugin x class table of the probe behind DEC-0178. (4) `just dupes` joins the `lint` line and the check set.

Rejected: reading `tmp/aligned.tsv` (a duplicate is a pair, so the table cannot see it); trusting the topic pairing for the `line` rule (the firing signature is what the engine compares); an exception row for a line that is simply unfixed.

Consequences: first reading 7 line, 335 topic, 0 stale, no exceptions; the check set has ten checks and `just dupes` costs about fifteen seconds. Tests in `tests/test_dupes.py`; 359 tests.

## TOOL-0181. One reader and one policy for the exception files (2026-09-11)

Context: five TSV exception files and the term exceptions inside `terms/*/collection.json` each had their own reader and their own idea of what a stale row costs: `coverage` and `dupes` failed on one (TOOL-0177, TOOL-0179), `links` printed "1 exceptions matched nothing" and passed, `topic-graph` counted them on stderr, `lint` reported "44 stale" and passed. An exception that excuses nothing is the record of a decision that no longer describes the tree, so a checker that tolerates one is not measuring what it claims to.

Decision: (1) `scripts/keeps.py` is the reader for every TSV exception file: `#`-comment lines only whole-line (a note is prose and may contain `#`), a required `# col1<TAB>col2...` header line the reader checks against the columns the checker asks for, exactly as many fields as columns with every field required and stripped, `*` only in the column the file allows it, duplicate keys refused, keys compared case-folded. `Keeps.match` returns the key that excuses a finding -- the exact row, else the wildcard rule -- `Keeps.stale(used)` the rows nothing used, `Row.stale_line(check)` the one line a checker prints, and `keeps.summary` the `K stale (J kept)` fragment every one of these summary lines now ends with. (2) `links`, `topic-graph`, `coverage` and `dupes` read through it, print `<check>: stale <file>:<line> <key> <note>` one line per stale row and exit 1 on one; `glossary.py check` keeps its JSON exceptions but prints and fails the same way. `scripts/pass6/checks.py` requires stale 0 for links, topic-graph and lint as it already did for coverage and dupes. (3) `variety-keep.txt` is read a second time as `just variety`'s own keep file: a listed record is still scanned and a row with no peninsular usage left is reported, but it does not fail the run, because that file and `spell-nofix.txt` are also the registry of records no script may rewrite and a row can stop excusing a hit while still earning its place.

Rejected: moving the files or renaming their columns (the notes are the value, and a rename is a diff nobody can read); a shared reader for the two `Type:id` protection lists (they are a registry, not one checker's exceptions); deleting the `variety-keep` and `spell-nofix` rows that no longer excuse a hit, or gating on them (an owner call, in STATUS).

Consequences: stale is 0 everywhere -- the one `link-keep.tsv` row went (DEC-0173 rewrote the line, so the topic links again) and 44 term exceptions did, 43 dropped because the Spanish now carries the term or because DEC-0178 deleted the record, one re-keyed to its renamed topic; lint 50 prose findings, name rows 0. `just variety` reports 10 stale rows of 71 and `spell-nofix.txt` has 16 of 28 that no unknown word is left in, both owner calls; 514 of the 8249 words of `spell-allow.txt` no longer occur in any Spanish text, a sweep of its own. Tests in `tests/test_keeps.py`; 381 tests.

## TOOL-0182. Numbers that cannot be zero yet are ratcheted, and the check set runs on commit (2026-09-11)

Context: four counts the check set records are gated by nothing -- lint `prose_issues` 50, variety `stale` 10, the `topics` heuristic warnings 18 and the live Spanish topics the pairing cannot place 1 -- so each could rise unseen; and the check set only ran when someone remembered to run it.

Decision: (1) `ratchet.tsv` at the root (check, metric, value, note), read by `scripts/keeps.py` on the terms of TOOL-0181, is the baseline for exactly the metrics it lists. `scripts/pass6/checks.py` compares every row after the run and records the comparison in receipt.json: above the baseline fails (`ratchet: <check>.<metric> <now> > <baseline>`), below it fails too (`..., lower it`), so the file always states the truth and an improvement is a visible diff; a row naming a metric the run did not produce is stale and fails, a metric with no row is not ratcheted. `checks.py --ratchet` (`just ratchet`) writes the last receipt's values back, keeping the notes. `topics.py` prints its warning count unconditionally and `topic_collisions.pair_topics` gained `topic-pairing: N tied, M unpaired`, so both counts come off a summary line like every other metric. (2) `.githooks/pre-commit` (installed with `git config core.hooksPath .githooks`, `just hooks`) runs `sh scripts/pass6/checks.sh` when the staged tree touches `src/`, `scripts/`, `terms/`, `ini/`, `tests/`, a root `*.tsv`/`*.txt` or the `justfile`, and the unit tests as well when `scripts/` or `tests/` are staged; a docs-only commit prints one line and exits 0, and `SKIP_CHECKS=1` bypasses it with a warning. The staged tree is read against HEAD, so an amend of a docs-only change is docs-only here too, and the hook adds no dependency of its own: a missing `nix` still fails the spell check.

Rejected: gating the four counts at 0 (three of them are pass-6 work and an owner call, one is a diagnostic); a ratchet that only fails upwards (slack nobody spends is a baseline that lies); a `pre-push` hook (the commit is where the tree is measured); making the hook re-run `just align` or skip the spell check to be faster.

Consequences: a full hook run costs 2:34 (2:28 of check set, 6 s of tests) and a docs-only one 0.05 s; the four seeded rows are the ones above. Tests in `tests/test_ratchet.py`, the hook's branches in the throwaway-repo fixture `scratch/hook-check.sh`; 389 tests.

## TOOL-0190. The tables scripts read live in `tables/`, not in `scratch/` (2026-09-11)

Context: `scratch/` is the directory of throwaway working notes (briefs, run reviews, probes), yet seven files in it were load-bearing: four tables read by ten scripts and the pass-6 unit extractors (proper nouns, case exceptions, the prose plan, the book section rulings) and three notes those scripts cite as their rationale (rank words, leismo, dialogue case). A reader could not tell a table the check set depends on from a note nobody would miss, and the September 4 date prefixes gave the tables a shelf life they do not have.

Decision: the four tables move to `tables/` without their date prefixes (`tables/README.md` names each one and its readers); the three cited notes move to `docs/`. Every path in scripts, tests, the justfile, README, GUIDELINES and STATUS is updated; ROADMAP, DECISIONS and this file keep the old paths as history. Briefs stay in `scratch/`: a brief is an argument to one workflow run, not a standing input. Rule from here: a file a script or the check set reads never lives in `scratch/`.

Rejected: moving the tables to the repository root beside the eleven exception registries (fifteen root files is the clutter TOOL-0181 was cutting, and the registries are the next thing to gather under a directory); keeping the date prefixes (they record when a table was seeded, which `git log` already does).

Consequences: 7 renames, 10 scripts and 3 docs edited, `tables/README.md` added; 407 tests and the check set pass unchanged. The debt board's next registry item can move the root exception files into the same directory.

## TOOL-0191. Finished working notes live in `scratch/archive/` (2026-09-11)

Context: after TOOL-0190 `scratch/` still held 87 tracked files, 77 of them briefs, run reviews and probes of passes already closed, beside the three briefs that are still inputs and the current week's reports. A reader opening the directory could not tell the live books brief from a September 4 dispute list without checking STATUS.

Decision: the finished files move flat into `scratch/archive/` with their names unchanged; `scratch/` top level holds only the briefs a workflow still runs against (`20260909-books-brief.md`, the `20260904-prose-brief.md` it supplements, `20260904-variety-brief.md` as the model AGENTS.md and README.md cite) and the current week's reports, which move to the archive once their pass closes. `scratch/README.md` states the split. DECISIONS, ROADMAP and this file keep the old `scratch/` paths as history; STATUS, the only live document that named archived files, is updated. Untracked files in `scratch/` are another session's and are not touched.

Rejected: deleting the uncited files (29 of the 77; git keeps them, but which citations are load-bearing is the owner's call, and the move costs nothing); a per-pass subdirectory layout (the date prefix already sorts them).

Consequences: 77 renames, 4 path edits in STATUS.md, `scratch/README.md` added; tests and the check set unchanged.

## TOOL-0193. `just voice-stale`: the clips whose record text moved after they were voiced (2026-09-11)

Context: `voice/provenance.json` records, per generated clip, the text it was synthesized from. A translation fix to a voiced record silently invalidates its clip, and nothing listed those. The voiced text is also not the record text: the voice UI carries respellings for pronunciation ("duunmer", "doon-mer"), doubled letters ("Mueree"), pause dots and `*emphasis*`, so a plain comparison reports intentional differences.

Decision: `scripts/voice_stale.py` walks every `DialogueInfo` with a `sound_path`, looks up its clip in the provenance (entries without a `text`, i.e. `tool: none`, are skipped), and reports the record when the two texts differ after normalising to lowercase letters and apostrophes with runs collapsed, so only a change of words counts. `just voice-stale` prints a TSV (clip, id, generated text, current text) with the count on stderr; `--out` writes it to a file. It is a report, not a gate: the voice work is the owner's queue.

Rejected: storing the record text in the provenance beside the voiced text (the right fix, but a voice UI change; can follow); an exact comparison (25 false positives on the first run against 7 real drifts); adding it to the check set (a stale clip is not a defect of the tree).

Consequences: first run 7 clips, 5 of them real drifts where a record was fixed after voicing (bIdl_AM001, Atk_OF004, Hlo_AM056, Hlo_AM022, Hlo_BM000e) and 2 respellings the normaliser cannot see through ("doon-mer", "Arrhgh"). Run it after every pass that touches voiced records.

## TOOL-0196. The check runner aligns once and invokes every gate once (2026-09-11)

Context: `scripts/pass6/checks.py` invoked the public `just lint`, which already
ran `links`, `topic-graph`, `topics`, `coverage` and `dupes`, then invoked each
of those checks again. Every separate public recipe also regenerated
`tmp/aligned.tsv`. A warm run took 140.4 s even though the checks themselves
needed about half that time.

Decision: the public recipes keep their alignment dependencies and `just lint`
remains the convenient aggregate command. Each table-backed check also has a
dependency-free private recipe. The check runner records one explicit `align`
step, then invokes each private recipe exactly once.

Rejected: caching alignment by timestamps (the source basis includes inputs
outside `src/`, and a stale table would weaken standalone checks); removing
checks from `just lint` (it is the documented human-facing aggregate).

Consequences: the same gates, metrics, per-check logs, ratchet comparison and
source binding remain. The full warm check set passes in 65.61 s, down from
140.4 s (53%); 412 tests pass.

## TOOL-0197. Variety rejects impossible lexicon fields before the exact rules (2026-09-11)

Context: `just variety` took 14.5 s. A function profile attributed 9.6 s to
lexicon matching, 4.8 s to the vosotros rules and 2.6 s to loading JSON. The
47 lexicon regexes traversed each of 54,461 text fields even when no relevant
stem occurred, producing most of the run's 3.2 million regex scans.

Decision: one deliberately broad, case-insensitive candidate regex contains a
stem consumed by every current lexicon rule. A field with no candidate skips
the lexicon rules; a candidate still runs all 47 authoritative regexes, so the
prefilter can add work through false positives but cannot decide that text is
a hit. The prefilter is enabled only when the ordered source-pattern hash
matches the checked-in lexicon; an edited or alternate lexicon falls back to
the exact matcher until its coverage is reviewed. Tests cover every candidate
family, contextual and named-group rules, a non-candidate field against the
exact matcher, and that fail-safe fallback.

Rejected: combining the 47 full rules into one alternation (behavioral fixtures
passed, but regex backtracking raised the run to 23.8 s); combining the
vosotros rules (about 1 s in isolation and no repeatable whole-run gain).

Consequences: the report is byte-equivalent apart from its output pathname;
`just variety` falls from 14.5 s to 11.3 s (22%). The fresh profile makes the
remaining costs explicit: 5.6 s lexicon, 4.8 s vosotros, 1.5 s JSON loading;
415 tests pass.

## TOOL-0198. Gate player-visible links once; structural checks follow staged structure (2026-09-11)

Context: the post-optimization audit measured the topic cluster after one
shared alignment: `links` 3.4 s, `topic-graph` 8.7 s, `topics` 7.0 s,
`coverage` 0.07 s and `dupes` 6.3 s. `links` recognizes one cause of a missing
link, an inverted mark touching a topic, while `topic-graph` checks the actual
English-versus-Spanish link result for every cause. All six current `links`
exceptions are deliberately not missing player-visible links. The registry
and load-order checks remain distinct, but ordinary nonblank prose rewrites
cannot change either invariant.

Decision: (1) `links` leaves `just lint` and `scripts/pass6/checks.py`; `just
links`, its tests, report and reviewed exceptions remain as an optional narrow
diagnostic. `topic-graph` remains the link gate -- it caught 26 real misses in
the J01 voice rewrite. (2) The hook invokes `checks.py --staged`. The selector
compares each indexed Dialogue JSON file to its `HEAD` blob after erasing only
the values irrelevant to the selected invariant: every `DialogueInfo.text`
value for `topics`, and a text value for `dupes` only when the entry's
text-or-sound speaking state is unchanged. Any malformed, added, deleted or
otherwise changed record runs the checks. Changes to checker code, tests,
`justfile`, `topics.tsv`, `dupes-keep.tsv`, the topics ratchet or a term
collection's source-selection fields also run their affected structural
checks. (3) A partial receipt records its selected and skipped checks and
ratchets only metrics it produced; `just ratchet` refuses a partial receipt.
The runner without `--staged` remains unconditional.

Rejected: deleting the specialized diagnostic (it remains useful when
researching punctuation); dropping `topic-graph` (recent evidence shows it
catches prose regressions); dropping coverage (distinct and effectively
free); trusting filenames or diff lines without comparing parsed staged JSON;
merging three full-corpus parsers before removing work that does not need to
run.

Consequences: an ordinary dialogue prose commit omits 16.7 s of audited warm
work (`links` 3.4 s, `topics` 7.0 s, `dupes` 6.3 s). Structural edits and the
full manual check set retain the topic registry, coverage, link graph and
load-order guarantees.

## TOOL-0199. Reuse the authoritative topic graph inputs (2026-09-11)

Context: `topic-graph` is essential and recently caught 26 real link
regressions, but its warm 8.7 s runtime repeated work its inputs had already
settled. It walked each English and Spanish line twice to obtain the
whole-word and engine-prefix views, opened every source JSON including about
124 MB of unrelated Cell files, parsed the 209 MB English masters once for
links and again for topic pairing, and scanned `aligned.tsv` again because it
called the pre-registry heuristic path. That path called the Spanish-only
`tumbas de skaalara` unpaired even though `topics.tsv` explicitly settles it.

Decision: retain the complete bidirectional graph and its speaker,
self-echo, prefix and exception behavior. Compute both link views from one
trie walk, cache compatibility by topic and speaker-filter signature, and
skip unescaping the 99.8% of English dialogue rows with no escape character.
Read only the split `*_Dialogue` source directories. The one English parse
now builds both the link side and the topic snapshot. When the committed
registry is present, `topic_collisions.english_ids` unions its rows directly
instead of re-running heuristic pairing and the aligned-row vote; its existing
entry-owner rule still discovers an unregistered duplicated English alias.
Callers without a registry retain the old fallbacks. A registry-declared
Spanish-only topic is settled, so remove its obsolete `unpaired` ratchet.

Rejected: removing or narrowing the check; caching results across runs, which
would add invalidation state; replacing speaker compatibility with a looser
test; hard-coding the one duplicated `pilgrimage` alias instead of retaining
the general entry-owner rule.

Consequences: the live report is byte-identical at 0 missing, 0 stray and 0
stale with 2421 reviewed findings kept. Warm runtime is 4.0 s, down from 8.7 s
(54%), and the pairing summary now truthfully reports 0 unpaired topics.

## Removed

The run-state layer (`prepare-run`, `run-state`, `apply-reviewed`,
`collect-run`), the completion ledger, the generated progress table and the
missing-topic-links diagnostic were removed on 2026-09-09. The numbered entries
above still describe them, and the code is in git history before this commit.
What survives is the term store, `just run-checks` (scripts/pass6/checks.py),
`just spell-batch` (scripts/pass6/spell_batch.py) and the alignment
improvements in scripts/align.py.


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
| infra-12 | atomic alignment files, snapshot-bound candidates and content-bound atomic twin caches; 201 tests and all checks pass (TOOL-0100) | | | | | adccec31 |
| infra-13 | read-only next-work recommendations with exact parents, unresolved targets and stale/conflict handling; 219 tests and all checks pass (TOOL-0101) | | | | | dda1226b |
| infra-14 | explicit writer/verifier task handoffs with bound artifacts and full-context instructions; 232 tests and all checks pass (TOOL-0102) | | | | | 2b7f4667 |
| infra-15 | proposed batch spelling diagnostic before application; explicit allowances and final checks retained (TOOL-0106) | | | | | dc554e0d |
| infra-16 | bound frozen-unit extraction coverage through completion; TOOL-0110 | | | | | ff36c186 |
| infra-17 | durable completion history and unique frozen-unit credit; TOOL-0111 | | | | | 479cfbd0 |
| infra-18 | generated queue and ledger run log with exact Git commit lookup; TOOL-0112 | | | | | 3698636f |
| infra-19 | advisory missing topic candidates; run39 replay and false-positive review; TOOL-0113 | | | | | e4edcf63 |
| infra-20 | conservative named NPC attributes in advisory missing links; TOOL-0114 | | | | | 92bfeef2 |
| infra-21 | reviewed 123-target missing-link sample; creature and runtime boundaries; TOOL-0115 | | | | | 39123af2 |
| infra-22 | added `just fetch-references`: ignored shallow OpenMW stable checkout; initial fetch, repeat refresh and local-change guard verified; translation queue unchanged | | | | | cad3b40b |
| infra-23 | conservative Creature recognition and explicit speaker IDs in missing links; TOOL-0116 | | | | | 9cdaec4f |
| infra-24 | complete unique cell-based advisory recovery; five names, preserved copy evidence and ambiguity; TOOL-0123 | | | | | f2c45665 |
| infra-25 | source-bound reviewed topic choices; two accepted, stale evidence refused; TOOL-0124 | | | | | 9267c48f |
| filenames | preserve Spanish letters in 640 filenames; identical content/build bytes, full round trips and 156 tests pass (TOOL-0094) | | | | | be2261fb |
| infra-26 | `just release` and `scripts/fallback.py`: one-line `config=` install with the ini questions as fallback lines; TOOL-0137; 139 tests pass | | | | | 1f28c48d |
| infra-27 | `ini/Morrowind.json` mirror of the Morrowind.ini text, `scripts/ini_text.py`, Ini in align.FIELDS and protect.UNLINKED_TYPES; TOOL-0138; 144 tests pass | | | | | 1283cfcc |
| infra-28 | legacy migration ledger demoted to provenance; `tests/test_term_migration.py` archive check; TOOL-0160 | | | | | c5f85e2b |
| infra-30 | `just voice-ui`: ElevenLabs voice tool (scripts/voice_ui/, voice/voices.json, voice/provenance.json); catalog 94 groups, one live candidate generated and promoted then removed, 256 tests pass; TOOL-0169 | | | | | |
| infra-31 | "no speech" marks for wordless voice files (`POST/DELETE /api/skip`, `/api/skip-group`, `voice_progress.py --provenance`); UI tag, filter and `n` key; skip/unskip round trip verified live on `ww/scrm.mp3` and in the browser, 263 tests pass; TOOL-0170 | | | | | |
| infra-29 | `just lint` 2m33s to 21s: English forms indexed by first word in `scripts/glossary.py`, identical report, 188 tests pass; TOOL-0165 | | | | | |
| infra-32 | UUIDv7 candidate ids in the voice UI (`store.uuid7`, `migrate_candidates`, `?v=<created>` cache-buster, 400 on a malformed id); a per-row Generate autoplays its candidate through the chip's play path; 3 numbered candidates and one provenance entry migrated, live API and Chrome checks pass, 269 tests pass; TOOL-0171 | | | | | |
| infra-33 | voice cloning from selected English lines in the voice UI (`POST /api/samples`, `/api/voices`, `/audio/sample/...`, row checkboxes, sample bar, clone modal) and voice provenance on every file (`voice_id`, `voice_name`, `voice_mismatch`, amber row and chip marks, "voice mismatch only" filter); `scripts/voice_ui/backfill_voices.py` resolved 29 of 32 manual entries; live sample build probed mono/44100/64k at the expected duration, the clone request verified against a local stub, 293 tests pass; TOOL-0172 | | | | | |
| infra-34 | Topic graph checked both ways (`just topic-graph`, scripts/topic_graph.py); topic pairing: stubs excluded, duplicated English topics as second names, stage 4 by master + count + cell-insensitive filter shape, `topic-pairs.tsv` overrides (13 rows); aligned.tsv +257 rows, 0 changed, unpaired live topics 70 -> 1; graph 2046 missing / 1995 stray before the rewrites; 222 tests; TOOL-0167 | | | | | 2a54aa46 |
| infra-35 | batch items may unprotect the stray links they lose; 227 tests; TOOL-0168 | | | | | 7f526b20 |
| infra-36 | topic graph in `just lint` and the check set at 0 missing / 0 stray; TOOL-0174 | | | | | 16606b77 |
| infra-37 | `topics.tsv` topic registry, `scripts/topics.py seed`/`check`, stage 0 of `align.pair_topics`, `topic-pairs.tsv` retired, `just topics` in `just lint` and the check set; aligned.tsv byte-identical, 320 tests; TOOL-0175 | | | | | c1078e01 |
| infra-38 | alignment coverage sidecar (`tmp/aligned.coverage.tsv`), `scripts/coverage.py check`, `coverage-keep.tsv`, `align.rename_stubs` (+160 rows); first reading 122 en-only / 46 es-only; 337 tests; TOOL-0177 | | | | | 3180d8f6 |
| infra-39 | duplicate-dialogue gate: `scripts/dupes.py check`/`report` replaying the load order as OpenMW does, `dupes-keep.tsv`; first reading 7 line / 335 topic; 359 tests; TOOL-0179 | | | | | (next commit fills) |
| infra-40 | one reader and one policy for the exception files (`scripts/keeps.py`): stale fails links, topic-graph, lint, coverage, dupes; 1 link-keep row and 44 term exceptions cleared; variety reports stale (10) without gating; 381 tests; TOOL-0181 | | | | | (next commit fills) |
| infra-41 | `ratchet.tsv` baseline for the four ungated counts (lint prose 50, variety stale 10, topics warnings 18, unpaired topics 1), compared and recorded by checks.py, `just ratchet`; TOOL-0182 | | | | | d36db478 |
| infra-42 | `.githooks/pre-commit` runs the check set (and the tests when scripts/tests are staged) on commits that touch what the checks read; `just hooks`; 389 tests; TOOL-0182 | | | | | d36db478 |
| infra-43 | check runner aligns once and invokes each gate once; public recipes retain standalone dependencies; 412 tests and the live check set pass in 65.61 s, down from 140.4 s; TOOL-0196 | | | | | 45a5006a |
| infra-44 | variety lexicon candidate prefilter skips 47 exact regexes on impossible fields; changed lexicons fail safe to the exact matcher; failed combined-regex and vosotros prototypes rejected; 14.5 s -> 11.2 s, 415 tests pass; TOOL-0197 | | | | | 3e328cd4 |
| infra-45 | redundant links gate culled; staged JSON comparison skips topics/dupes only for irrelevant prose, full runner retained; TOOL-0198 | | | | | (next commit fills) |

## TOOL-0201. `topic_collisions.py` models the engine's prefix match, not a whole word (2026-09-11)

Context: the script's docstring said a topic id links "whole-word, on non-alphanumeric edges", and its regex enforced that on both edges. The engine requires a separator from `"\n\r \t'\"(["` before a keyword and checks nothing after it (`apps/openmw/mwdialogue/keywordsearch.cpp:36-64`, f4bec414), so `guardia` links wherever "guardia" starts a word, and `¡` or `-` is not a boundary. `protect.py`, `topic_graph.py` and `link_marks.py` already had this right; `topic_collisions.py` was the one model left over from before TOOL-0142.

Decision: `check()` finds matches with `protect.trie_matches` and `protect.resolve_overlaps`, and applies `protect.whole_word_only` only as the reporting filter over the English side (whether the English line already spells a deliberate whole-word link). Two tests in `tests/test_consumers.py` pin the prefix hit and the leading-separator rule. The report is still a diagnostic (`just topic-collisions`), not a gate.

Consequences: 429 hits on 56 topics became 2478 on 100; 8 rows were false positives on `¡` and `-` boundaries, 2054 are prefix links the old model could not see (`deber` 308, `servir` 232, `fe` 227, `guardia` 187, `salud` 164, `lanza` 128, `forastero` 112...). Whether the engine actually paints those in game depends on the speaker filters `topic_graph` applies and that check reads 0 stray; the reconciliation between the two reports is a deferred item in STATUS.md.

## TOOL-0207. `rename_topic.py` deletes the English topic it uncovers and refuses a new id that is one (2026-09-11)

Context: DEC-0206 renamed `plan` to `mi plan`. The Spanish id had been identical to the English one, so no Spanish plugin carried a DELETED stub for the English `plan` topic, and after the rename that topic went live again with its untranslated line; `just dupes` caught it and the stub was written by hand.

Decision: after a rename, if the old id still names a live English Topic in the master that owns it and no Spanish plugin deletes it, the script writes the DELETED Dialogue stub itself, one record in a new file numbered after the last file of that plugin's `NN_Dialogue` directory (DEC-0180's shape); a new id that equals a live English Topic id of any master is refused unless `--force`. Five tests in `tests/test_rename_topic.py`. The hand-made stub is renumbered to `3687_plan.json` to follow the rule.

Consequences: 426 tests, checks green; a Spanish id that happens to equal its English id can now be renamed in one step.

## TOOL-0210. Build tracked asset overrides as a TES3 BSA (2026-09-11)

Context: the custom engine consumes Morrowind-style layered archives, while
the project kept its Bookart, Sound and Textures overrides only as loose files.
Packing `data/` directly would also capture local junk such as `.DS_Store` and
would mix the OpenMW-only `l10n` tree and generated `Morrowind.ini` into the
engine asset archive.

Decision: pin `dream_archivetool` Git tag 0.1.1 in `just setup`. `just bsa` stages only
Git-tracked files below `data/Bookart`, `data/Sound` and `data/Textures`, creates
`out/tes3-es.bsa` in TES3 format, then verifies every payload. `just build`
depends on that recipe and installs the BSA beside the ESPs when `OPENMW_DATA`
is set.

Consequences: `out/` now contains one deterministic-scope asset archive for a
custom engine to load after the upstream archives. The loose-file OpenMW
release remains unchanged.

## TOOL-0211. Nix owns the Rust CLI tools; direnv activates the shell (2026-09-11)

Context: `just setup` installed mutable copies of `tes3conv` and
`dream_archivetool` under the ignored `tools/` directory. A fresh checkout
therefore depended on an imperative setup step and whatever dependency graph
Cargo resolved at that time, despite the repository already having a Nix
development shell.

Decision: package both Rust CLIs in `flake.nix`, pinning their source revisions,
source hashes and Cargo dependency hashes, and expose them on `PATH` from the
development shell. The justfile calls those names directly and no longer has a
setup recipe. `.envrc.example` contains `use flake`; the real `.envrc` remains
ignored because local copies may contain secrets.

Consequences: `nix develop` is the single explicit setup path, and direnv users
enter the same shell automatically. Tool versions and transitive Rust
dependencies are reproducible across supported systems.

## TOOL-0212. `check_esm_reverts.py` is a gate of the check set (2026-09-11)

Context: DEC-0200 fixed 125 fields where a plugin re-declared a base-game record in its pre-expansion shape and so undid a Tribunal or Bloodmoon patch. The script that found them was left as a one-off, so nothing stopped the class from coming back with the next record edit.

Decision: `just esm-reverts` (leaf `_esm-reverts`, which forwards its arguments) runs `scripts/check_esm_reverts.py` against `tmp/en`; `--json` prints `{"reverts": N}` for the receipt. `checks.py` runs it after `coverage` and passes only at 0; it is a gate, so no `ratchet.tsv` row. In `--staged` mode it runs whenever a non-Dialogue `src/*/NN_Type.json` is staged and is skipped for dialogue-only or docs-only commits, beside `topics` and `dupes`; the dialogue fail-safe that forces those two never forces it, since the script skips Dialogue records. Three tests in `tests/test_checks.py`.

Consequences: 19 tests in that file; the receipt gains one line, `esm-reverts: passed {'reverts': 0}`.

## TOOL-0213. Nine one-pass scripts retired (2026-09-11)

Context: `ranks.py`, `leismo.py`, `dialogue_case.py`, `book_headings.py`, `book_incantation.py`, `book_solo.py`, `demonyms.py` and `migrate_terms.py` were tools of passes 3 to 5, which are closed. No recipe, check or live module imported any of them; `book_sections.py` imported two of them and had no caller either. A recipe and a test per script would be permanent maintenance for tools nobody runs.

Decision: the nine scripts are deleted, not promoted to `just audit-*` recipes; git history at this commit's parent keeps them. `tests/test_term_migration.py` goes with `migrate_terms.py` except its ledger guard, which only reads `terms/migration-report.json` and the store and now lives standalone in `tests/test_legacy_ledger.py` (TOOL-0160 still holds: the legacy files are provenance). `tests/test_consumers.py` loses its leismo case. `docs/dialogue-case.md` and `docs/leismo.md`, output reports of two of the scripts, are deleted; `docs/rank-words.md` stays because GUIDELINES.md cites it as rationale. `tables/book-sections.tsv` stays as the record of the heading rulings.

Consequences: 420 tests; checks green; README, GUIDELINES and tables/README no longer name the scripts.

## TOOL-0223. The cell-refs gate and `rename_cell.py --repair` (2026-09-23)

Context: the Spanish plugins rename an interior by deleting the English Cell and adding a Spanish one, and an exterior by overriding its grid's name. OpenMW matches dialogue Cell/NotCell filters and GetPCCell against the current cell's display name as a case-insensitive prefix (openmw f4bec41: `apps/openmw/mwdialogue/filter.cpp:197-201, 596-599`; `apps/openmw/mwscript/cellextensions.cpp:164-175`). A deleted interior stays in the store as an empty shell (`mwworld/esmstore.cpp:449-454`; `Store<ESM::Cell>` does not override `eraseStatic`), so a filter left on the English name never fires, a NotCell fires everywhere, and a PositionCell lands in the shell. 108 such references survived from upstream (review R3).

Decision: `scripts/cell_refs.py` rebuilds the runtime cell-name set from the whole load order (English masters, then the Spanish plugins; interiors by name with deletions, exteriors by grid, region names, sDefaultCellname) and requires every speaker_cell, Cell and NotCell id and every GetPCCell/ShowMap literal to prefix a live name, and PositionCell, PlaceItemCell, AiEscortCell, AiFollowCell and CenterOnCell literals to equal one. Exceptions live in `cell-refs-keep.tsv`; a stale row fails. It runs in `checks.py` after align, and as `just cell-refs`. `rename_cell.py --repair` rewrites references to a name that is no longer live, provided some live cell starts with the new one. `align.py`'s `entry_shape` blanks Cell and NotCell filter names, as it did speaker_cell, so repairs do not unpair entries.

Consequences: 82 speaker_cell, 16 NotCell and 10 script references repaired (a 48-row map, each pair matched by identical reference lists); 1 keep row (a vanilla debug cell); `tests/test_cell_refs.py`. STATUS runs RUN-A32, RUN-A33, RUN-A34.

## TOOL-0226. The cell-refs gate reads cell arguments as the engine does (2026-09-23)

Context: an unquoted `ShowMap Plantación Dren` is read by the engine as its first word and revealed every "Plantación ..." cell; entry TOOL-0223's gate only saw quoted literals and the first cell function on a line. `rename_cell.py --repair` accepted any new name that prefixed some live cell, so a repair could widen or narrow a prefix test silently (review R7).

Decision: `scripts/cell_refs.py` checks every cell function on a line and takes each function's cell argument by position (GetPCCell, ShowMap, CenterOnCell 1st; PlaceItemCell, AiEscortCell, AiFollowCell 2nd; PositionCell 5th). A bare argument is checked as its first word, and a bare argument followed by another word is always a problem that no keep row excuses. `rename_cell.py --repair` requires the English masters (`--en`, once per master, in load order) and refuses when the new name prefixes a different number of live cells than the old name prefixed in the masters. Repair still rewrites quoted literals only.

Consequences: 25 result scripts quoted (Plantación Dren x4, Puerta Espiritual x21); 423 tests. STATUS runs RUN-A51, RUN-A52.

## TOOL-0228. Lint prose findings are a gate (2026-09-23)

Context: L02 closed the last of the 50 prose findings; the ratchet row held them at 0 while its header still called the count "not a gate".

Decision: `checks.py` passes `lint` only when name_issues, prose_issues and stale are all 0; the `lint prose_issues` row leaves `ratchet.tsv`.

Rejected: keeping the row and rewording the ratchet header.

Consequences: a new prose divergence fails the check set outright; test in tests/test_checks.py. STATUS run RUN-A60.

## TOOL-0229. Same-speaker twin drift is ratcheted (2026-09-23)

Context: the cleanup audit found about 115 groups where one NPC says one English line two ways in Spanish, the regression DEC-0056 and DEC-0132(2) kept meeting.

Decision: `scripts/twin_drift.py` counts groups of (speaker_id, English DialogueInfo text) whose Spanish twins differ; the speaker comes from the Spanish plugins, last one wins, and lines with no speaker id are not counted. Barks (at most 16 characters and 2 words, no `%`, DEC-0194(1)) and variants that differ only in gender endings or articles are excluded. A `twins` check in `checks.py` records `groups`, and `ratchet.tsv` pins it so it can only fall; it becomes a gate at 0 after the sweep.

Rejected: gating now; counting cross-speaker drift, which a player does not compare.

Consequences: `twins groups 121` (393 records); tests/test_twin_drift.py. STATUS run RUN-A61.

## TOOL-0230. Three one-shot scripts retired (2026-09-23)

Decision: as in entry TOOL-0213, `scripts/gmst_case.py` (DEC-0184 is applied), `scripts/spell_seed.py` (spell-allow was seeded) and `scripts/voice_ui/backfill_voices.py` (entry TOOL-0172(5); the manual ids are resolved) are deleted with their tests. No recipe, check, hook or workflow called them. The `gmst` rows of tables/case-exceptions.tsv stay as the record of the 184 keeps.

Consequences: STATUS run RUN-A62.

## TOOL-0231. topic_collisions.py covers every topic id and the cell filter (2026-09-23)

Context: candidates were only single-word ids hunspell knew, which hid non-word ids that prefix real words (`guar` in "guarnición", `Mara` in "maravilloso"), and the cell filter was ignored.

Decision: (1) Every live topic id is a candidate; hunspell is no longer needed. (2) `compatible()` compares speaker_cell by case-insensitive prefix, as the engine does (`apps/openmw/mwdialogue/filter.cpp:196-203`, openmw f4bec414); a topic paints only for NPCs who answer it (DEC-0206). (3) `topic_graph.py` stays cell-blind (`cells=False`): it tests both languages with the Spanish line's filters, and cell names are translated. Where only a cell filter makes a stray unreachable, the stray gets a reviewed row in topic-collisions-ok.tsv. (4) The review list no longer counts stale ok rows: the file belongs to the topic-graph gate, which reports stale itself, so the audit's "445 stale rows" were an artefact and none was deleted.

Consequences: 1949 hits on 226 topics (was 1551 on 95); tests in tests/test_consumers.py; justfile comment updated. STATUS run RUN-A63; the recount for Mara, guar, nada más and hacer por ti is scratch/20260923-topic-recount.md.

## TOOL-0232. Stale tooling rows pruned (2026-09-23)

Decision: with the method of scratch/20260923-audit-parts/8_allow.py, spell-allow.txt drops 64 lines: 50 words no unskipped record contains, and 6 hunspell es_ES now accepts (al, le, hambre, corpus, bipolar, serpiginosa, in every case form). Citations of the scripts retired in entry TOOL-0213 are corrected in tables/proper-nouns.tsv (demonyms.py), tables/case-exceptions.tsv (ranks.py) and STATUS.

Kept on purpose: the 10 variety-keep rows (owner call 2026-09-11, entry TOOL-0181(3)) and the 5 `record` rows of case-exceptions.tsv, protection notes with no reader.

Consequences: `just spell` stays at 0. STATUS run RUN-A64.

## TOOL-0234. twin_drift.py: barks only in Voice topics, gender stems only o/a (2026-09-23)

Context: R10 found two exemptions wider than DEC-0194(1) and the gender rule meant. `is_bark` excused any English line of at most 16 characters and two words, so a short answer in a spoken topic ("Very well.") said two ways was never counted. `stem` also stripped -e and -es, so "continúa" against "continúe" (tú against usted) passed as a gender variant.

Decision: (1) A group is a bark group only when every one of its lines sits in a Dialogue record of type Voice (`voice_topics`); one spoken-topic line makes the whole group count. (2) A gender stem strips only o, a, os and as. "señores" against "señoras" now counts too; that pair is rare and is accepted as drift to read rather than a hole for tú/usted. Tests in tests/test_twin_drift.py.

Consequences: the ratchet rises from 121 to 122 groups. The one new group is Holmar's "Wha?" (26 lines, "¿Qué?" against "¿Eh?"), outside a Voice topic; it goes to the twin sweep (T8). STATUS run RUN-A74.

## TOOL-0238. Voice lines never paint topic links (2026-09-23)

Context: a Voice dialogue line (Hello, Idle, Attack, Hit, Flee, Thief...) reaches the player through `DialogueManager::say`, which puts the response in a subtitle message box and plays its sound; it never goes through the dialogue window's hypertext (openmw f4bec41444214a7903bebd178389ca22ca13f646, apps/openmw/mwdialogue/dialoguemanagerimp.cpp:625-656, the message box at 655-656). `link_marks.py` already skipped Voice, but `topic_collisions.LINE_TYPES` listed it, so `topic_collisions.py` and `topic_graph.py` (which reuses the set) counted barks as painting links, and `protect.links_text` made batch checks protect topic ids inside them. The owner and reviewers kept excusing the resulting rows one by one (DEC-0235, DEC-0237).

Decision: (1) `LINE_TYPES` is Topic, Greeting and Persuasion; both reports stop walking Voice lines. (2) `protect.links_text` returns False for a Voice DialogueInfo, so a batch may reword a bark without "topic links dropped". (3) The 334 exception rows that excused only Voice lines are removed as stale: 307 from topic-graph-keep.tsv and 27 from topic-collisions-ok.tsv; each id was checked to belong only to Voice DialogueInfo records in src/. No `*` rule was stale. The list is scratch/20260923-t51-removed-rows.tsv; the section comment of topic-collisions-ok.tsv for the T20 Morag Tong Hello rows (all three removed) went with them.

Rejected: keeping Voice and excusing its rows (they excuse a link the engine never draws, and would keep costing review time); a Voice-only exemption inside each script (one set, `LINE_TYPES`, already feeds both).

Consequences: topic-graph stays 0 missing / 0 stray / 0 stale, with 2190 kept (was 2539). topic-collisions: 1713 hits on 223 topics (was 1937 on 226; the 224 dropped are Hello 205, Attack 11, Idle 6, Flee 1, Thief 1; Khajiita, matanza and ropa leave the list). No ratcheted count moves. Tests in tests/test_consumers.py, tests/test_topic_graph.py, tests/test_protect.py. STATUS run RUN-A78.

## TOOL-0240. cell_refs.py checks the English records the Spanish plugins leave running (2026-09-23)

Context: `cell_refs.py` (entry TOOL-0223) checked only live records under `src/`. An English Script or DialogueInfo that no Spanish plugin overrides still runs, with its English cell literals, against the Spanish cell names; GetPCCell and the dialogue cell filter match by case-insensitive prefix (openmw f4bec414, apps/openmw/mwscript/cellextensions.cpp:175, apps/openmw/mwdialogue/filter.cpp:196-203), so a renamed cell leaves them pointing at nothing. DEC-0239 left two such scripts open, DrothPost and IngmarTeleport (scratch/20260923-t52-unoverridden.py).

Decision: (1) After the Spanish records, `cell_refs.py` checks the English Scripts and DialogueInfos the load order leaves running: the last master's version of an id, not DELETED, with no Spanish record of the same type and id, and, for an info, whose topic no Spanish plugin DELETEs (DEC-0180) without a later one declaring it live. (2) A value that names no English cell either is skipped: it is dead in English too, and the Spanish plugins did not break it (ThiefTraderScript "Ald'ruhn", AirshipJournalScript "Hrothmund's Bane"). Comments are skipped as for the Spanish records (GlenmorilWitchCave). An English bare argument is read by its first word in both languages, so it is never the "unquoted multi-word" error. (3) A problem is fixed by a Spanish override of the record: the English record copied with bytecode verbatim (as `rename_cell.py` treats Script text) and only the cell literal changed; an info override keeps the English prev_id so the engine replaces it in place (components/esm3/infoorder.hpp:27). A record nothing runs takes a `cell-refs-keep.tsv` row with a note, which the check matches the same way.

Rejected: a rule that skips scripts nothing starts (it would need every object's script field, StartScript records and every StartScript call in both languages, for one record, dbattackScriptOLD, which takes a keep row instead). Leaving out the topic-alive test: the English infos of renamed topics are erased with their topic (DEC-0180) but would report their English cell filters and literals (scratch/20260923-t52-unoverridden.py listed four such infos, none of which runs).

Consequences: 3 overrides (Script DrothPost in Tribunal, Script IngmarTeleport in Bloodmoon, and the empty Hello 1097260391359021977 that silences greetings in the Cavern of the Incarnate, in Bloodmoon, with speaker_cell "Caverna del Encarnado"), 1 keep row (dbattackScriptOLD). cell-refs 0 problems, 2 kept. Tests in tests/test_cell_refs.py. STATUS run RUN-A82.

## TOOL-0241. cell_parity.py checks cell filter coverage by value; cell_refs.py's running records corrected (2026-09-23)

Context: a dialogue cell filter and a GetPCCell literal match every cell whose name starts with them, case-insensitively (openmw f4bec414, apps/openmw/mwdialogue/filter.cpp:196-203, apps/openmw/mwscript/cellextensions.cpp:175), and a ShowMap literal does the same over the exterior cells that carry a name (apps/openmw/mwscript/guiextensions.cpp:130-134). DEC-0236 and DEC-0239 checked that each Spanish value covers the cells its English covers with two one-shot scripts, scratch/20260923-t48-parity.py and t52-parity.py, which paired English and Spanish records by id. rename_topic.py gives the infos of a renamed topic new ids, so 339 filtered infos were never compared, and DEC-0239's "no filter loss or gain" held only for the id-paired infos: the English "Raven Rock, Mine" (topic raíces) covers the mine and its entrance, while the Spanish "Roca del Cuervo, Mina" missed the entrance and covered the abandoned shaft (RUN-A84). Separately, review R14 found two faults in entry TOOL-0240(1)'s rule for the English records left running.

Decision: (1) `scripts/cell_parity.py` compares values, never record ids. Cells pair English -> Spanish from the tree: an exterior by its grid, an interior by its own name when the Spanish plugins keep it, else by the references the renamed Spanish cell carries over (object id and rounded position). An English interior that pairs with nothing, or ties, is a problem only when a value covers it. (2) With cover(V) the Spanish names of the English cells an English value V covers, it reports a value in a live Spanish record whose cells are cover(V) of no English value of its kind (`spanish`, against the nearest V), a value in an English record left running (cell_refs.unreplaced) whose cells are not cover(V) of that same value (`running`), and an English value in a replaced record whose cover(V) no Spanish value of its kind reproduces (`english`). Filter and GetPCCell values are one kind, ShowMap values the other. A value that covers no cell at all is left to cell_refs.py. Exceptions in cell-parity-keep.tsv (kind, value, note). (3) It is a gate in checks.py, `cell-parity`, at 0 problems and 0 stale. (4) Entry TOOL-0240(1) is corrected: a Spanish DELETE of a topic removes the master infos for good, even when a later plugin declares the topic again (the DELETE erases the Dialogue with its infos, apps/openmw/mwworld/store.cpp:1087-1093), and DialogueInfo records are keyed by (topic, id) on both sides, since the engine orders and replaces infos per dialogue; entry TOOL-0240 said "no later one declaring it live" and keyed infos by id alone.

Rejected: keeping id pairing with a topic rename map (rename_topic.py re-ids infos, so the map would have to be rebuilt for every rename, and a merged or split topic has no one-to-one ids). A committed English -> Spanish cell table (it would repeat what the doors and references already say, and drift). Treating ShowMap like a filter over every cell (ShowMap never marks an interior, so it would report the Holamayan monastery, the Gyldenhul barrow and Sargon's "Vas" when nothing is wrong).

Consequences: `just cell-parity` recipe; scratch/20260923-t48-parity.py and t52-parity.py are superseded. 2885 cells pair (the 2 unpaired are the empty "Vor Lair" interiors, which nothing names); 415 Spanish values in 5080 uses, 421 English values, 14 values in English records left running. Run on the tree before RUN-A84 it reports Raven Rock and one more, the Ashlander lore line pequeño secreto 118536899228082123 whose `ShowMap Nchuleft` marked "Nchuleftingth" but not the ruin it describes (fixed in RUN-A88). `cell_refs.Ref` records the script function. R14 moves no cell-refs finding on the tree. Tests in tests/test_cell_parity.py, tests/test_cell_refs.py, tests/test_checks.py. STATUS runs RUN-A86, RUN-A89.

## TOOL-0245. cell_parity.py compares paired records one to one; fixes from review R15 (2026-09-23)

Context: entry TOOL-0241(2) compared cell values only as sets: a Spanish value passed when its cells were cover(V) of any English value of its kind. Review R15 found that this accepts a value swapped for a sibling value: on the tree of commit 4506a297 the Scripts brerasScript, rothisScript and treboniusScript read `GetPCCell "Vivec, Coliseo, Foso"` where their English reads "Vivec, Arena", and both covers exist elsewhere in the tree, so nothing was reported (fixed since in b13a09ef, R12). R15 also found three smaller faults: `Pair.mapped` required a Spanish name too, so a Spanish override that empties a named exterior's name went unseen by ShowMap parity; a renamed Spanish interior that two English interiors would claim went to the alphabetically first; and entry TOOL-0241(4) cited the Dialogue erase at store.cpp alone.

Decision: (1) Where pairing is unambiguous, records are compared one to one: a live Spanish Script with the English Script of the same id, a live Spanish info with the English info of the same (topic, id), both among the English records the Spanish replace. Each side's values give a multiset of (kind, cells), cover(V) on the English side and the runtime cells on the Spanish; a difference is a `record` finding, printed per English value against the nearest unmatched Spanish value (LOST/GAINED). Keep rows name it as `record<TAB><Type> <id>`. (2) The value-level checks of entry TOOL-0241(2) (`spanish`, `english`) now cover only the records left unpaired, which are the infos rename_topic.py re-ids and Spanish records with no English counterpart; `running` is unchanged. (3) ShowMap sees an exterior when its English cell carries a name: an emptied Spanish name is a loss. (4) A contested renamed Spanish interior goes to the English interior that shares the most references with it; the others, or all of them on a tie, are unpaired (and reported only when a value covers them). (5) An English bare multi-word argument (`ShowMap Dren Plantation`) is read by its first word, as the engine and cell_refs.py read it, instead of being dropped. (6) Correction to entry TOOL-0241(4): the load-time erase of a DELETED record is apps/openmw/mwworld/esmstore.cpp:450-454 (openmw f4bec414), which calls `eraseStatic`; for a Dialogue that is `Store<ESM::Dialogue>::eraseStatic`, apps/openmw/mwworld/store.cpp:1087-1093. The cell_refs.unreplaced docstring now cites both.

Rejected: a record pass for every info, pairing renamed topics through a rename map (entry TOOL-0241, Rejected: rename_topic.py re-ids infos and merges or splits topics). Comparing paired records as sets rather than multisets (a record that writes one value twice where the English has two different ones would pass).

Consequences: on the current tree the record pass found one problem, Arethan Mandas 2852529902886128917, whose Spanish carried 111953247520498920's `ShowMap "Maar Gan"`/`"Ebonheart"` (fixed in RUN-A96, before this change). Before (5), Ienith 360515014277765678 (English `ShowMap Dren Plantation`) read as a Spanish gain; with it, it passes. On the 4506a297 tree it reports brerasScript, rothisScript and treboniusScript (`english 'Vivec, Arena' is spanish 'Vivec, Coliseo, Foso'`). cell-parity 0. Tests in tests/test_cell_parity.py (sibling swap, ShowMap loss on a renamed "X Ruin", emptied exterior name, first-word English argument, contested interior). STATUS run RUN-A97.

## TOOL-0251. cell_parity.py pairs renamed topics' infos through topics.tsv and compares values per role; correction to 241 and 245 (2026-09-23)

Context: entries TOOL-0241 and TOOL-0245 say rename_topic.py "re-ids" the infos of a renamed topic, and TOOL-0245(2) left those infos to the value checks for that reason. It does not: rename_in_dir rewrites the Dialogue id, AddTopic literals and the topics.tsv row, and leaves every info id alone (scripts/rename_topic.py:220-222). An info of a renamed topic failed to pair only because its topic changed. Review R17 of writer 13 found this, and two more faults: the record pass of TOOL-0245(1) keyed its multiset on the ShowMap flag and the cells alone, so a speaker_cell turned NotCell filter, or turned GetPCCell condition, on the same cell passed; and TOOL-0245(5) read an English bare multi-word argument by its first word for every function, which the engine does only for ShowMap.

Decision: (1) A Spanish info is keyed by the English topic that topics.tsv pairs with its Spanish topic, plus its own id, when the pair is one to one within its master (align.master_of of the Spanish plugin directory). A merged or split topic, an id with several partners in one master, keeps its Spanish key and stays on the value checks. `just cell-parity` reads topics.tsv by default (`--registry`). (2) The record pass keys its multiset on the value's role, `ref.func or ref.where` (speaker_cell, NotCell filter, getpccell, showmap), plus the cells; a finding whose English and Spanish roles differ prints "(role <en> -> <es>)". (3) Only an English ShowMap reads a bare multi-word argument by its first word: its signature is "Sxxxx" (openmw f4bec414, components/compiler/extensions0.cpp:211), the extra words are scanned and discarded (components/compiler/exprparser.cpp:656-684), and a SkipParser drops the rest of the line (components/compiler/lineparser.cpp:278-284). GetPCCell takes one argument, "c" (extensions0.cpp:94), inside an expression: the second word is put back as an unexpected name (exprparser.cpp:349-353) and the enclosing parser raises reportSeriousError (controlparser.cpp:184-185, parser.cpp:13-16, 102-105), so the script does not compile and the value matches nothing; such an English value is skipped. `cell_parity.read_as` holds the rule and cites the source. (4) Correction to entries TOOL-0241 (Context, Rejected) and 245 (2, Rejected): rename_topic.py does not re-id infos. The infos the value checks still see are those whose ids no English info has at all (the upstream translation re-created them under new ids, e.g. Bloodmoon "booze", "latest rumors"), the infos of merged or split topics, and the English infos those replace.

Rejected: a global Spanish -> English topic map across masters (the Morrowind "my trade" is "mi oficio" and the Tribunal one "mi ocupación"; the Morrowind "Advancement" and the Bloodmoon "promotion" are both "Ascenso", so a global map would drop 33 more records to the value pass for no ambiguity the info id does not already settle). Pairing infos by id alone across topics (entry TOOL-0241(4): the engine orders and replaces infos per dialogue). Keeping the ShowMap flag as the only kind in the record pass (a speaker_cell made a NotCell filter makes the line play everywhere but there).

Consequences: 1706 Spanish topics pair one to one. The record pass compares 4265 records with cell values (was 2965); the value checks see 344 English and 346 Spanish records (were 1644 and 1646), so 1300 move from the value pass to the record pass. The record pass found nothing new: cell-parity 0. No English bare multi-word GetPCCell exists in the masters (the four multi-word arguments are all `ShowMap Dren Plantation`), so (3) moves no finding. Tests in tests/test_cell_parity.py (an info of a renamed topic swapped to a sibling filter is found only with the registry, a merged topic stays on the value pass, speaker_cell -> NotCell and speaker_cell -> GetPCCell are reported, an English multi-word GetPCCell is not read). Count script scratch/20260923-writer15-parity-count.py. STATUS run RUN-A106.

## TOOL-0252. cell_refs.py reads an English bare multi-word argument by its first word only where the engine compiles it; one rule shared with cell_parity.py (2026-09-23)

Context: entry TOOL-0251(3) settled that an English bare multi-word GetPCCell does not compile, so its value matches nothing, and put that rule in `cell_parity.read_as`. `scripts/cell_refs.py` still read every English bare multi-word argument by its first word (the `english` list in `main`), so a running English `GetPCCell Elith-Pal Mine` would be reported as a dead literal although the engine never reads it. Writer 16's task, 2026-09-23.

Decision: (1) `cell_refs.first_word_compiles(func)` holds the rule and cites the engine (openmw f4bec414). Every cell function but GetPCCell is an instruction (components/compiler/extensions0.cpp: showmap "Sxxxx" :211, centeroncell "S" :87, positioncell "ffffczz" :523, placeitemcell "ccffffX" :524, aiescortcell and aifollowcell "ccffff/l" :37, :40): the cell slot takes the first word, and the words after it are discarded by an 'x' or 'z' slot (exprparser.cpp:656-684, 699-709), read as a number by a float slot (exprparser.cpp:331-347, with a warning), or dropped by the SkipParser that ends every instruction (lineparser.cpp:278-284). GetPCCell is a function, "c" (extensions0.cpp:93), and a second word makes the script fail to compile (the chain entry TOOL-0251(3) cites). (2) `cell_refs.py` skips an English bare multi-word GetPCCell and reads every other English bare multi-word argument by its first word; a Spanish bare multi-word argument stays a problem of its own ("quote it"). (3) `cell_parity.read_as` calls the same function instead of testing `func == "showmap"`; for the prefix functions it compares, the two are the same rule. (4) Correction to TOOL-0251(3): "only ShowMap" holds among the prefix functions; among all cell functions, only GetPCCell fails. TOOL-0251(3)'s citation "extensions0.cpp:94" is wrong: getpccell "c" is registered at :93 in the f4bec414 checkout, and :94 is getwaterlevel (review R19).

Rejected: importing `cell_parity.read_as` into cell_refs.py (cell_parity already imports cell_refs; the rule belongs to the module that parses the arguments). Reading only ShowMap by its first word in cell_refs.py (CenterOnCell, PositionCell, PlaceItemCell and the Ai*Cell instructions compile a bare multi-word argument the same way).

Consequences: `just cell-refs` unchanged, 0 problems, 0 stale (2 kept); `just cell-parity` unchanged. The masters hold four English bare multi-word arguments, all `ShowMap Dren Plantation` (DialogueInfo 207417064473517776, 31249114601316122882, 2115419361728415632, 360515014277765678), so no finding moves. Test tests/test_cell_refs.py `test_english_bare_multiword_arguments` (a running English `ShowMap Raven Rock` is reported under "Raven", a multi-word GetPCCell is not, a single-word GetPCCell control is). STATUS run RUN-A111.

## TOOL-0254. cell_parity.py pairs re-created infos by entry_shape, compares script calls in line order, and takes the master from the --src directory; corrections to 251 (2026-09-23)

Context: review R19 of writer 15's entry TOOL-0251 found three faults in scripts/cell_parity.py and four errors in the entry. (F1) The value checks still saw the 344 Spanish infos whose ids no English info has (the upstream translation re-created them), and a value check cannot see a sibling swap: swapping speaker_cell between Bloodmoon infos 3150831046233128013 and 8782431546528411 (Fuerte Frostmoth <-> Poblado Skaal) on a scratch copy gave cell-parity 0. (F5) The record pass compared each role as a multiset, so two GetPCCell or ShowMap calls of one record that trade values passed; 50 English records (13 Scripts, among them devalFollow, eraldilScript, glathelScript, hannatScript, ShrineBoethiah, Sleepers, bookPilgrimsPath; 37 infos) hold two or more different values in one of those roles. (F6) `align.master_of` finds a Spanish file's master only through a `src` path component, so with --src outside src/ the topic map of TOOL-0251(1) matched nothing and every renamed topic's infos fell to the value pass without a word. Writer 17's task, 2026-09-23.

Decision: (1) A Spanish info whose id no English info has is keyed by the English info `align.dialogue_fallback` pairs it with (`cell_parity.refit_keys`): the topics as `pair_topics` pairs them (topics.tsv first), and inside a paired topic the entries by the cell-blind `entry_shape` alone, in record order where both sides hold as many of a shape. `dialogue_fallback` takes `shape_only=True` for this and skips its signature groups: `info_sig` carries speaker_cell, so where a cell name is the same in both languages a signature group pairs a swapped info with the English whose value it took, and the swap passes. What stays on the value pass: the infos of merged or split topics, a re-created info whose shape group is ambiguous, and a second Spanish copy that maps to an English key already taken (`keyed` keeps the last in load order). (2) The getpccell and showmap roles are compared in line order where both records hold as many (two or more) calls of the role, and as a multiset otherwise; such a finding prints "(in line order)". The other roles stay multisets (a dialogue filter list has no line order the engine reads as a sequence). (3) A Spanish file's master comes from its --src directory's own name (`align.master_of_dir`, "Espanol - X" -> X), and `cell_parity.check_masters` exits when a Spanish file's master is in no topics.tsv row, instead of matching nothing. `align.topic_meta` takes an optional `master` function so the fallback of (1) reads the same masters. (4) Corrections to 251: the topics.tsv row is rewritten by `update_registry` (scripts/rename_topic.py:299-314, called at :367), not by `rename_in_dir`, which rewrites only the Dialogue id and AddTopic literals; the `cell_parity.topic_map` docstring repeated the error and now names both. The Dialogue id rewrite is the block at rename_topic.py:216-225 (the test at :216-221, `rec["id"] = new` at :222; 251 cited :220-222, review R19 :215-223, and :215 is blank). "1706 Spanish topics pair one to one" should read "2147 one-to-one pairs, 1706 of them renamed" (`topic_map` holds 2147 pairs; in 1706 the Spanish id differs from the English). Three of the records 251 left to the value pass are harmless: the Morrowind-plugin copies of 6148285413040923321 and 1985516512255215012 ("Compañía del Imperio del Este", English "East Empire Company"), which the Bloodmoon plugin's copies of the same topic and id override, and the English 389879302635925829, which Bethesda shipped twice, under "pilgrimage" (topics.tsv pairs it with no Spanish topic) and under the typo "pligrimage", whose copy "peregrinaje" translates and the record pass compares.

Rejected: letting `refit_keys` use the full fallback, signature groups first (the swapped Bloodmoon pair is caught only because Fuerte Frostmoth and Poblado Skaal are translated; with a cell name the same in both languages, as "Ald Velothi" and "Gnaar Mok" in the test, the signature follows the value). Line order for every role (a speaker_cell is one value per info, and the filter list is compared as a set of conditions). Taking the master from the file path alone with a warning (the gate would still pass on a tree it could not read; the registry is the list of masters, so an unknown one is an error).

Consequences: all 344 re-created infos pair; the record pass compares 4608 records with cell values (was 4265) and the value pass sees 1 English and 3 Spanish records (were 344 and 346): the English 389879302635925829 under "pilgrimage", the two shadowed Morrowind-plugin East Empire Company copies, and the Tribunal-plugin "Botas del apóstol" info 9517257952310121711, whose English key the Bloodmoon plugin's re-created copy 484428438144599013 takes. On the scratch copy the Bloodmoon swap is now two record findings (DialogueInfo 8782431546528411 "english 'Skaal Village' is spanish 'Fuerte Frostmoth'", and 3150831046233128013 the other way); on the real tree cell-parity stays 0. 53 paired records are compared in line order, 48 of them with two or more different English values; no paired record has unequal counts in an ordered role. Not changed: `rename_topic.master_of_dir` still goes through `align.master_of`, so a rename_topic.py run on a plugin directory outside src/ names the master "_" and updates no registry row (it warns "no registry row named that topic"). Tests in tests/test_cell_parity.py: a re-created info is compared with the English its shape pairs; two swapped re-created infos whose cells keep their English names are found (and pass unswapped; the same test passes, wrongly, with the signature groups on); two GetPCCell and two ShowMap calls that trade values are found, a call more on one side stays a multiset; the master from the plugin directory name outside src/, and an unknown master stops; the same English topic "my trade" as "mi oficio" in Morrowind and "mi ocupación" in Tribunal, a sibling filter in either copy found. The value-pass tests now use an English topic whose shape group is ambiguous. Count script scratch/20260923-writer17-parity-count.py. STATUS runs RUN-A112, RUN-A113, RUN-A114.

## TOOL-0255. rename_topic.py takes a plugin directory's master from the directory's own name and stops on an unregistered one; the float-slot wording of 252 completed; corrections to 254 (2026-09-23)

Context: TOOL-0254 left `rename_topic.master_of_dir` going through `align.master_of`, which finds a master only through a `src` path component and takes the first one anywhere in the path. A rename_topic.py run on a plugin directory outside src/ named the master "_", and one under /x/src/copy/ named it "copy"; either way `update_registry` matched no topics.tsv row and the run ended with only a warning ("no registry row named that topic"), leaving the row stale. Separately, TOOL-0252(1) says the words after a bare cell argument are "read as a number by a float slot (exprparser.cpp:331-347)". That leaves out the lookups the engine tries first (openmw f4bec414, components/compiler/exprparser.cpp:302-347): a local variable of that name (:309-316), a global (:318-326), an object id, kept as the explicit reference of the next operand (:328-332), and only then the number fallback with a warning (:334-347). And a multi-word GetPCCell stops the whole script from compiling, so the script's other cell literals are dead too, yet `cell_refs.refs` still reports them. Writer 18's tasks 4-5 and review R21 F, 2026-09-23.

Decision: (1) `rename_topic.master_of_dir` calls `align.master_of_dir` (the directory's own name, "Espanol - X" -> X). (2) New `rename_topic.check_masters(dirs, path)` exits before any file is written when a directory's master is in no row of the registry, the rule `cell_parity.check_masters` applies (TOOL-0254(3)); a missing or empty registry checks nothing, as there. The registry path is the module's `REGISTRY` (topics.tsv), which `update_registry` is now also given, so a test can point both at a throwaway file. (3) The `cell_refs.first_word_compiles` docstring names the float slot's lookup order. Whichever the second word is taken as, the cell argument is still the first word, so the rule does not change. (4) The other literals of a script whose English GetPCCell is multi-word are not skipped. The masters hold no such GetPCCell (252: the four English bare multi-word arguments are all `ShowMap Dren Plantation`), so a skip would guard nothing today. A finding on a dead line is noise a reviewer can keep, never a missed break. The docstring says so. (5) Correction to 254: "the same test passes, wrongly, with the signature groups on" is wrong. With the signature groups on, the gate passes the swap, and tests/test_cell_parity.py `test_swapped_reided_infos_are_found_where_the_cell_names_agree` fails (its `assertEqual(code, 1)`). This was checked by forcing `shape_only=False` into `align.dialogue_fallback`.

Rejected: keeping the warning and adding a row by hand (the run writes the Dialogue files first and leaves the registry wrong). Skipping every literal of a script with a multi-word English GetPCCell (it adds code for a case the masters do not have).

Consequences: no finding moves. A dry run on the three real plugin directories reads Morrowind, Tribunal and Bloodmoon as before. Tests in tests/test_rename_topic.py (`RegistryMasterTests`): a plugin directory under src/copy/ updates its master's row, and an unregistered master ("Espanol - Copia") stops before any file or row changes. Both fail on the old rule, which gives "copy" and "_". The existing tests point `REGISTRY` at a missing file. STATUS run RUN-A120, commit c8fe00e1.

## TOOL-0256. The pre-commit hook lists staged paths unquoted, so an accented file under src/ runs the check set (2026-09-23)

Context: commit ae7abea6 changed the Choice labels in two Tribunal dialogue files, `0680_asesino_podía_atacar.json` and `0700_extraños_mecanismos.json`, plus STATUS.md. Its hook printed "nothing the checks read is staged; skipping the check set". The hook (.githooks/pre-commit) listed staged paths with `git diff --cached --name-only` under the default `core.quotePath=true`. That prints a path with a non-ASCII byte in double quotes with octal escapes (`"src/Espanol - Tribunal/22_Dialogue/0700_extra\303\261os_mecanismos.json"`), so the filter `^(src/|scripts/|terms/|ini/|tests/|justfile$|[^/]+\.(tsv|txt)$)` never matched it. The Spanish topic files carry accents in their names, so any commit that touched only such files and docs skipped every check. `scripts/pass6/checks.py` itself reads `git diff --cached --name-only -z` and was not affected. Review R21 counts ae7abea6 as the only commit of 175 wrongly skipped. Writer 18's task 6 and review R21 A, 2026-09-23.

Decision: (1) Both hook calls run `git -c core.quotePath=false diff --cached --name-only ...`, and a comment says why. A path with a `"`, a backslash or a control character is still quoted. No tracked path has one, and the check set's own path reading (`-z`) is unaffected. (2) The full check set on the tree after the fix covers what ae7abea6 skipped, and it passed (RUN-A119). (3) Test tests/test_pre_commit_hook.py runs a copy of the hook in a throwaway repository with a stub `scripts/pass6/checks.sh`. A staged `src/.../0700_extraños_mecanismos.json` runs the stub, and a staged `scratch/notas-extraños.md` still skips it. The first case fails on the old hook. The test clears every `GIT_*` variable, because inside a hook `GIT_INDEX_FILE` would point the throwaway repository at this one.

Rejected: `-z` in the hook (the shell pipeline reads lines; -z needs a NUL-aware filter for no gain here). A global `git config core.quotePath false` in `just hooks` (it would change every git command's output for the user, and a fresh clone would not have it).

Consequences: an accented dialogue file now runs the check set. STATUS run RUN-A119, commit 7f071afd.

## TOOL-0257. cell_parity.py compares every live Spanish copy of a key, and pairs line-order calls before dropping those that cover nothing (2026-09-23)

Context: review R21 found two faults in 254. (F2) `keyed` kept only the last record of each key in load order (the old scripts/cell_parity.py:404), on the Spanish side too. Tribunal 9517257952310121711 and Bloodmoon 484428438144599013 both refit (TOOL-0254(1)) to the English key (boots of the apostle, 30678111231429010357), so the Tribunal copy fell to the value pass, which cannot see a sibling swap. That copy is live whenever Bloodmoon is not loaded. (F5) The line-order pass of TOOL-0254(2) built its lists after dropping every value whose cover is empty (the old :522, :525), then zipped them (:535). A call that covers nothing, dead in English or a dead Spanish literal, therefore shifted the calls after it onto the wrong partner: English `Nowhere / Ald Velothi / Gnaar Mok` against Spanish `Ald Velothi / Gnaar Mok / Ninguna parte` passed. Writer 18, review R21 B-C, 2026-09-23.

Decision: (1) New `keyed_all` returns every record of each key in load order. The record pass compares each live Spanish copy of a key with the English record. `keyed` keeps the last record per key and is used for the English masters only, since the engine keeps the last English record. (2) The ordered roles (getpccell, showmap) are paired over all of a role's calls, empty covers included, with the count test (as many on both sides, two or more) applied to that full list. A pair with an empty side is skipped: a dead literal is cell_refs.py's to report. The multiset comparison still drops empty covers as before.

Rejected: keeping the last Spanish copy and sending the earlier ones to the value pass (the fault). Comparing the ordered roles over the non-empty covers only (the fault). Reporting a pair with an empty side as a finding (it would duplicate cell_refs.py for Spanish, and for English it would report a vanilla dead literal).

Consequences: the record pass compares 4611 Spanish records with cell values (was 4608). The three added are the Tribunal "Botas del apóstol" copy 9517257952310121711 and the two Morrowind-plugin East Empire Company copies (6148285413040923321, 1985516512255215012) that the Bloodmoon plugin's copies shadow. 254 called those harmless, and they are now checked all the same. The value pass sees 1 English record (389879302635925829 under "pilgrimage") and 0 Spanish (was 3). No paired ordered role on the tree holds an empty cover, so no finding moves. cell-parity 0. Tests in tests/test_cell_parity.py: a Morrowind-plugin copy of an info that took its sibling's cell, under a correct Bloodmoon copy of the same id, is found. A dead first English ShowMap and a dead last Spanish one, with the other two moved up a line, are found as "english 'ShowMap Ald Velothi' is spanish 'ShowMap Gnaar Mok' (in line order)". Both pass on the old code. Count script scratch/20260923-writer18-parity-count.py. STATUS run RUN-A122, commit 13537ecd.

## TOOL-0259. cell_parity.py's line-order pass reports an English call that covers cells against a Spanish one that covers none; corrections to 257 (2026-09-23)

Context: review R22 of commit 13537ecd (TOOL-0257(2)) found that the line-order pass skipped every pair with an empty side. For ShowMap that hides a loss. ShowMap sees only named exteriors, so a Spanish literal that starts only an interior's name covers nothing, yet cell_refs.py accepts it because the literal names a live cell. English `ShowMap "Raven Rock"` / `ShowMap "Holamayan"` against Spanish `ShowMap "Roca del Cuervo"` / `ShowMap "Monasterio"` gave 0 problems; the code before 13537ecd reported "LOST Holamayan" (scratch/20260923-review-r22/showmap_interior.py). With one call on each side the multiset comparison still finds it, so only a record with two or more calls of the role was blind. Writer 20's task 1, 2026-09-23.

Decision: (1) In the line-order pass a pair is skipped only when its English side covers nothing (a call dead in English asks for nothing). An English call that covers cells against a Spanish call that covers none is reported like any other line-order finding: "english 'ShowMap Holamayan' is spanish 'ShowMap Monasterio' (in line order)", then "LOST Holamayan". (2) The module docstring says the rule "a value that covers no cell is cell_refs.py's to report" has this one exception. (3) Corrections to 257. Decision (2) should have said "a pair whose English side covers nothing is skipped", and the Rejected paragraph's "Reporting a pair with an empty side as a finding (it would duplicate cell_refs.py for Spanish...)" is wrong for the Spanish side: cell_refs.py checks that a literal names a live cell, not that ShowMap can show it, so the two checks do not overlap there. A dead Spanish literal is now reported by both, which costs nothing. Rejecting an English-side report still holds (a vanilla dead literal is not the translation's fault). In 257's Consequences, "Both pass on the old code." should read "Both swaps pass the old gate; both tests fail on it." The old zip is at :536, not :535.

Rejected: sending the Spanish ShowMap literals that name only an interior to cell_refs.py as problems (cell_refs.py checks names, not what a function can reach; the cover sets belong to cell_parity.py, which already computes them).

Consequences: `just cell-parity` stays 0 problems on the tree: no paired ordered role holds a Spanish call that covers nothing. Test tests/test_cell_parity.py `test_a_spanish_showmap_naming_only_an_interior_is_lost_in_line_order` (R22's two-call case; fails on the old code with 0 problems, passes unbroken). The existing `test_a_call_that_covers_nothing_keeps_its_place_in_line_order` still passes: its moved case now also pairs the English Gnaar Mok with the dead Spanish "Ninguna parte" inside the same record finding. STATUS run RUN-A127.

## TOOL-0260. twin_drift.py reads a keep file, twins-keep.tsv; the twins ratchet is 0 (2026-09-23)

Context: DEC-0258 left `twins groups 2` in ratchet.tsv: two groups differ on purpose (Eno Hlaalu's "With this Belt", info 327162818482521907, cinto/zapatos; Vedam Dren's advancement line, 26003290602717310479 / 26392230222764727173, ascenso/subirte de rango), and twin_drift.py had no way to exempt a group, so the ratchet could not reach 0, and a new drift group arriving in the same commit that settled one of the two would pass unseen. 258's Consequences named the fix: an exemption file in the shape of topic-graph-keep.tsv. Writer 20's task 8, 2026-09-23.

Decision: (1) New twins-keep.tsv, read through keeps.py: columns `kind, who, en, note`; kind "speaker" (who is the speaker id, en the English line, as tmp/twin-drift.tsv prints them), keys case-folded, no wildcard, note required. (2) A group a row matches is not counted; a row that matches no group is stale: twin_drift.py prints `twin-drift: stale twins-keep.tsv:N ...` for it and exits 1. The summary line becomes `twin-drift: N groups, M records, S stale (K kept) -> <out>`, K the groups a row excused. (3) checks.py reads that line; the twins check records `groups` and `stale` and fails on a stale row, as every exception file does (TOOL-0177, TOOL-0179). (4) The two DEC-0258 groups are its first rows, and `twins groups` in ratchet.tsv is 0, so any new group fails the check set.

Rejected: keying a row by info id (Eno Hlaalu's group is one id in five topics, and Vedam Dren's two ids are the two copies; the group itself is speaker plus English, which is what the report prints). A gate in checks.py on groups == 0 (the ratchet at 0 already fails any rise, and keeps one mechanism for the count).

Consequences: `twins groups 0`, 2 kept, 0 stale. Tests: tests/test_twin_drift.py `KeepTests` (a kept group is not counted; without the row it counts; a row that excuses nothing is stale and exits 1); tests/test_checks.py reads the new summary and fails on a stale row. keeps.py's list of files names twins-keep.tsv. STATUS run RUN-A130.

## TOOL-0261. twin_drift.py counts speakerless drift per topic and English; spoken topics ratcheted, Voice topics reported (2026-09-23)

Context: TOOL-0229 left out every line with no speaker id ("different NPCs saying one line a little differently is not drift a player compares"). Writer 19's recount (scratch/20260923-writer19-speakerless.py, -speakerless.tsv) found 475 such groups of one topic and one English line whose Spanish differs: 452 in Voice topics (Hello, Idle, Attack, Flee, Thief) and 23 in spoken topics. A speakerless line in a spoken topic is said by a population (a class, a faction, the guards of a cell), and a player who asks the same topic of two of its members does compare the answers: "¿Qué querías preguntar?" and "¿Qué quieres preguntar?" (Greeting 9), "patrono de carniceros" in one priest's list of lesser saints and not in the next. About nine of the 23 differ only in the article before %Faction ("del %Faction" for a Guild, "de la %Faction" for the Legión or a House), which follows the faction filter. Writer 20's task 9, 2026-09-23.

Decision: (1) twin_drift.py also groups the lines with no speaker id by (Spanish topic id, English text). A group with a line outside a Voice topic is a `speakerless` group; a group said only in Voice topics is a `voice` group. (2) The exemptions of 229 and 234 apply to both (barks in Voice topics only; o/a gender variants), and one is added for every group, speaker groups included: the article before %Faction, contracted or not ("del", "de la", "al", "a la", "el", "la", "los", "las"), is read as agreement, since %Faction expands to the name of the faction the line's filter names. A dropped preposition ("del %Faction" against "%Faction") still counts. (3) twins-keep.tsv takes kind "topic" (who is the Spanish topic id) for a speakerless group that must differ. (4) The report is tmp/twin-drift-speakerless.tsv (kind spoken or voice, topic, en, variants, ids), and a second summary line, `twin-drift speakerless: N spoken groups, M records; V Voice groups, W records (not ratcheted) -> <out>`. checks.py records `speakerless` and `voice`; ratchet.tsv holds `twins speakerless`, and `voice` has no row. It is left to the Voice pass, where barks are varied across sibling records on purpose (DEC-0194(1)).

Rejected: grouping by the English topic (tmp/aligned.tsv carries the Spanish topic id, the name the player sees, and the report and keep file name the same thing). Ratcheting the Voice groups (most are bark wording varied on purpose, the optional Voice units are not planned, and a ratchet row would make every Voice edit that moves the count rewrite it). Exempting the %Faction article only in speakerless groups (a speaker line can carry a faction filter too; the rule is the same).

Consequences: on the tree before the sweep, 25 spoken groups (102 records) and 442 Voice groups (1194 records); the speaker count stays 0 (2 kept). Writer 19's 23 and 452 used an older tree and no %Faction rule. Tests in tests/test_twin_drift.py `SpeakerlessTests` (a spoken-topic group counts and a Voice one is apart; other topics and speaker lines do not join; the %Faction article is agreement and a dropped preposition is not) and `KeepTests` (a kind "topic" row excuses a speakerless group); tests/test_checks.py reads both lines, and the speakerless line is required. STATUS run RUN-A131; the sweep is RUN-A132.

## TOOL-0263. variety-lexicon.tsv gains "ir de" for "be about" and the exclamative "menudo"; the prefilter covers the lexicon again (2026-09-23)

Context: writer 19 saw peninsular usages in Voice lines that `just variety` did not report: "¿De qué va esto?" and "No tienes buena pinta". Writer 20 checked the rest of the candidates against the lexicon. coger, vale, mola, chaval, gilipollas, currar, flipar, tío and the vosotros forms were already covered and have no hit left. móvil, guay, mogollón, "a tope", "en plan", "me cago", "de puta madre", "anda ya" and "hecho polvo" have no use in the tree. colega, ostras, gamberros, capullo and tronco occur only in their pan-Hispanic senses (a colleague, the shellfish, "Capullo de belladona"). Two usages were missing and are unambiguous: "de qué va" in the sense of "what is it about" (33 lines, all Hello; two books) and "menudo/menuda" before a noun as an exclamative ("Oh, menuda infección tienes", "Menuda maravilla de armadura", two in BookSkill_Alchemy1). Separately, the last two rows added before this entry (cotilleo, and tío as "guy") had changed the lexicon without updating `LEXICON_CANDIDATE_SOURCE_SHA256`, and `LEXICON_CANDIDATE` covered neither, so the prefilter of scripts/variety.py was off (correct, only slower); the hash of the lexicon without those two rows is the old constant. Writer 20's task 10, 2026-09-23.

Decision: (1) Two rows in variety-lexicon.tsv. `de qué va/van/iba/iban`, not followed by "a" (so the future "¿de qué va a servir?" is not matched), replacement "de qué se trata". `menudo/menuda/menudos/menudas` followed by a word, not after "a" ("a menudo") or "por lo", and not "menudo y" (the adjective), replacement "qué" ("¡Qué banquete!"). (2) `LEXICON_CANDIDATE` gains `cotill`, `t[ií][oa]`, `qu[eé]\s+(?:va|iba)` and `menud`, and the source hash is recomputed, so the prefilter is on again. tests/test_variety.py asserts `candidate_safe` and its sample text carries one hit of each family, so a lexicon edit that forgets the hash or the stem now fails a test. (3) Every hit is rewritten, the Voice lines included, because the variety gate is at 0 hits: "¿De qué va esto, orco?" -> "¿De qué se trata, orco?" (and the other races), "¿De qué va todo esto?" -> "¿De qué se trata todo esto?", "Bien/Entonces, ¿de qué se trata?", Hello 3124825118504912484 "Vaya, qué infección tienes.", Cota de malla del señor 2361519532602122759 "Qué maravilla de armadura.", BookSkill_Alchemy1 "¡Y qué banquete!" and "Y qué muerte, por lo que me han contado.", BookSkill_Speechcraft3 "¡No sé de qué se trata todo esto", bookskill_illusion5 "“¿De qué se trata todo esto, señor?”".

Rejected: a row for "pinta" in the sense of appearance ("No tienes buena pinta", "Tienes pinta de aventurero", "si les gusta tu pinta"). It is colloquial in Spain and also current in the Southern Cone and the Andes, so it is not unambiguously peninsular. Mexican usage, the tie-breaker, says "te ves mal" or "tienes cara de", so it goes to the owner (23 uses: 7 Hello, 11 pequeño consejo, 2 últimos rumores, Greeting 9, Gremio de Ladrones, one book). Rows for "mala leche" (in LatAm it can also mean bad luck) and "colega" (a colleague everywhere).

Consequences: `just variety` 0 hits (38 records rewritten, 39 hits). The Voice count of twin_drift.py moves 442 -> 441. Script scratch/20260923-writer20-variety-fix.py. STATUS run RUN-A133.

## TOOL-0271. Corrections to 259, 260, 261 and 263 (2026-09-23)

Context: review R24 of writer 20's tooling entries (RUN-A127, RUN-A128, RUN-A129, RUN-A130, RUN-A131, RUN-A132, RUN-A133) recounted their figures.

Decision: (1) TOOL-0259(3): the old zip is at scripts/cell_parity.py:537, not :536 (the correction there corrected :535 to the wrong line). (2) TOOL-0260(3) should cite TOOL-0181, the entry that made every exception file fail on a stale row through keeps.py, beside 177 and 179. (3) 261 Context: writer 19's recount found 442 Voice groups and 33 spoken ones, not 452 and 23, and 9 of the 33 spoken groups differed only in the article before %Faction. The Consequences sentence "Writer 19's 23 and 452 used an older tree and no %Faction rule" is wrong and is withdrawn: the figures were the same tree's. (4) 263 Context: "pinta" for appearance had 24 uses, not 23 (22 dialogue records rewritten by DEC-0268, "tipos de mala pinta" kept, and bookskill_heavy armor1). "gamberros" is not only pan-Hispanic here: Scotti's "¡Gamberros!" in BookSkill_Marksman2 (English "Hooligans!") is the peninsular sense; it goes to the book queue as "¡Vándalos!". (5) TOOL-0263(3): "se trata" takes no subject, so the rewrites "¿De qué se trata todo esto?" (Hello 1661436891152024014, 21607125472954318630) and "¿De qué se trataba todo eso?" (Idle) are rewritten again, "¿Qué es todo esto?" and "¿Qué fue todo eso?"; the two books go to the book queue ("¡No sé qué es todo esto, pero yo no he hecho nada!", "¿Qué significa todo esto, señor?"). "¿De qué se trata, orco?" stays. The lexicon row's replacement column says so. Hello 3124825118504912484 takes its twin's "Vaya infección que tienes ahí." (Voice groups 441 -> 440).

Consequences: STATUS run RUN-A141 (text) and RUN-A142 (the lexicon note).

## TOOL-0272. variety rows for "pinta", "de qué va" and "menudo" tightened; the %Faction article agrees only across factions; twins-keep.tsv counts variants (2026-09-23)

Context: DEC-0268(3) asks for a variety-lexicon.tsv row for "pinta" meaning appearance. Review R24 found false positives in two rows of TOOL-0263: "de qu[eé] va" matches "Asegúrate de que van bien armados", and the "menudo" row matches the adjective ("un hombre menudo pero fuerte", "trozos menudos para") and "a  menudo" with two spaces (its guard was `(?<!a\s)`). R24 also found that twin_drift.py's %Faction rule (TOOL-0261(2)) excused any two copies whose article differed, even two copies for the same faction or a copy with no faction filter, where one article is simply wrong; and that a twins-keep.tsv row keeps excusing its group when a third wording drifts in beside the two accepted. Writer 23, 2026-09-23.

Decision: (1) A "pinta" row: "pinta(s)" after buena/mala (not after "de" or "de muy", so "tipos de mala pinta" passes), la, tu, su, sus, mi, esa, esta, qué, a form of tener, or con; "yegua pinta" (the adjective) and the verb ("Ella pinta retratos") pass. Replacement "te ves (bien/mal), se ve (mal), aspecto, cara de, se ve que, parece". Known false positive: the verb after a pronoun ("la pinta de rojo"). (2) The "de qué va" row matches only the accented "qué". (3) The exclamative "menudo" row matches only clause-initial: line start, "¡", an opening quote or parenthesis, punctuation and a space, or "y"; that also covers "a menudo" with any spacing, "por lo menudo" and the adjective after a noun, so the "a" and "por lo" lookbehinds go; the "menudo y" guard stays. (4) `LEXICON_CANDIDATE` gains `pint`; the source hash is recomputed. (5) twin_drift.py reads each DialogueInfo's speaker_faction (`factions()`), and the article before %Faction counts as agreement only between two variants whose copies are all filtered on factions, none shared between the two. Otherwise the article is part of the wording, "el %Faction" against "la %Faction" included, which the o/a rule would otherwise pass. Variants are compared pairwise, not only against the first. (6) twins-keep.tsv gains a key column `variants`, the number of Spanish wordings a row accepts (Eno Hlaalu's row: 2). A group with another count is not excused: it is reported, and the row goes stale.

Rejected: checking the article against a table of faction genders (it needs a table to keep; two copies for different factions is what the filter guarantees). Guarding "a menudo" with a list of fixed-width lookbehinds (the clause-initial rule excludes it whatever the spacing).

Consequences: `just variety` 0 hits after the rewrites of RUN-A140 (22 dialogue records, and bookskill_heavy armor1 "Esto tiene todo para ser un chiste verde"). twins 0 groups, 0 stale, speakerless 0, voice 440: the stricter %Faction rule finds no new group on the tree. Tests: tests/test_variety.py `test_pinta_for_appearance_is_peninsular`, and the false-positive cases added to `test_ir_de_and_exclamative_menudo_are_peninsular`; tests/test_twin_drift.py `test_the_article_before_faction_agrees_across_factions` (renamed from `..._follows_the_filter`, now with factions), `test_the_article_before_faction_must_agree_within_one_faction`, `test_factions_are_read_from_the_speaker_faction_filter` (real speaker_faction filters in a plugin tree), and `test_a_third_wording_beside_the_kept_two_is_reported`. STATUS runs RUN-A140, RUN-A142.

## TOOL-0275. align.py pairs a speaker-sex copy with its sibling's English; twin_drift.py lets the two halves differ (2026-09-24)

Context: DEC-0274 splits a "mi oficio" class line that describes the
speaker into the original info, filtered to Male, and a new Spanish-only
info filtered to Female, placed right after it. The English has no info
with the new id, so align.py would leave the copy with no English (a
`coverage` es_only row, and no row in aligned.tsv for the checks that read
the English), and twin_drift.py would count "Soy sacerdote" / "Soy
sacerdotisa" as drift in the speakerless group of the English line
("sacerdote" / "sacerdotisa" is not an o/a ending). Writer 24 (continuing
writer 24a's uncommitted work), 2026-09-24.

Decision: (1) align.py gives a Spanish-only DialogueInfo the English of the
info right before it, with match "sex-copy", when all of these hold: its
prev_id is that info's id in the same topic; the two carry opposite
speaker_sex filters, Male and Female; and every other field that decides
when and how the entry fires is identical (speaker, race, class, faction,
cell, player faction, the rest of `data`, the filter list, the result
script and the sound file). The sibling's English is found by id or by the
topic+filters fallback, as for any info. Nothing else is recognised: a copy
out of place, with another filter, or with no sex filter keeps no English
and stays a coverage finding. (2) twin_drift.py does not compare two
variants of a group when every copy of one is a "sex-copy" row and the two
are filtered to opposite speaker sexes. Copies the English itself filters
by sex (most Voice topics) are still compared, and so are two copies of one
sex or a copy with no sex filter. (3) Tests: tests/test_alignment.py (the
copy takes its sibling's English with match sex-copy and leaves no coverage
row; six near misses keep no English), tests/test_twin_drift.py (the two
halves may differ beyond an ending; copies of one sex must agree; a copy
with no sex filter is compared with both; English sex-filtered lines are
still compared; the sex filter is read from `data.speaker_sex`).

Rejected: exempting every pair of opposite-sex variants in twin_drift.py
(writer 24a's first cut): it also hid 330 Voice groups whose sex filters
come from the English (voice 440 -> 110). A keep row per split line (about
70 rows for one mechanism). Aligning the copy through the English id in a
side table (a second source of truth beside the chain and the filters).

Consequences: the splits of RUN-A144 onward align with no coverage row;
twins voice stays at 440. STATUS run RUN-A143.

## TOOL-0276. topic_graph.py: a speaker-sex copy shares its sibling's exception rows (2026-09-24)

Context: topic-graph-keep.tsv and topic-collisions-ok.tsv key their rows by
info id. The first split group of DEC-0274 gave four Female copies
whose Male originals carry such rows: "Counsel" for the noble and the
champion (the English "counsel" is not the wise woman's topic "mi consejo"),
"present" for the trader ("at present"), and "Grandes Casas" for the Dunmer
pauper (a stray the owner accepted as the same concept). The copy
translates the same English line and keeps the same wording around the
link, so the accident or the accepted stray is the same. Writer 24,
2026-09-24.

Decision: (1) topic_graph.py finds each Spanish line's sibling with
align.sex_copy_of (the live info right before it in the file, same topic)
and, when aligned.tsv pairs the line as a "sex-copy" (TOOL-0275), a
missing or stray row of the copy that no exception names by its own id is
excused by the sibling's row. A used row counts once per line it excuses;
it goes stale only if it excuses neither. (2) Tests in
tests/test_topic_graph.py: the copy is excused by its sibling's keep row;
an info aligned by id (not a sex copy) still needs its own row.

Rejected: one keep row per copy (four now, more with each split, each a
copy of its sibling's note); excusing by English text (a row would then
cover every twin of a line, which the per-id rows deliberately do not).

Consequences: topic-graph 0/0/0 with the splits of DEC-0274. STATUS
run RUN-A144.

## TOOL-0278. The variety "pinta" row: accented "qué", "con" only before "pinta de", and the missing tenses (2026-09-24)

Context: review R26 found the "pinta" row of variety-lexicon.tsv (TOOL-0263,
DEC-0268) too loose in two places and too tight in three. "qu[eé]"
matched the relative "que", so "El artista que pinta retratos" was a hit;
"con" matched any "con pinta(s)", so "un guar con pintas rojas" (spots) was
a hit. And "tiene una pinta horrible", "tuvo pinta de trampa" and "gente de
pinta rara", all the appearance sense, were missed. Writer 24, 2026-09-24.

Decision: (1) Only the accented "qué" counts ("¡Qué pinta tienes!"). (2)
"con" counts only before "pinta de" ("con pinta de pobres desamparados");
"con esa/esta/buena/mala pinta" was and is matched through the determiner
or the adjective. (3) "tener" in any form, now also "tuv-" (tuvo, tuve,
tuvieron), optionally followed by "una" ("tiene una pinta horrible"). (4)
"de pinta" followed by a word other than "de" ("gente de pinta rara"); the
lookahead takes the singular only, so "una tela de pintas blancas" passes.
"tipos de mala pinta" and "yegua pinta" still pass (DEC-0268(2)). (5)
The prefilter stem "pint" is unchanged; LEXICON_CANDIDATE_SOURCE_SHA256 is
updated. (6) tests/test_variety.py gains the five new hits and three
passes ("El artista que pinta retratos", "con pintas rojas", "de pintas
blancas").

Rejected: dropping "con" entirely (loses "con pinta de pobres
desamparados", a hit case of the row since RUN-A140); excluding "una pinta
de" (a pint) from the "tener" branch ("tiene una pinta de loco" is the
appearance sense; a pint is rare enough to take a keep row if it appears).

Consequences: variety 0 hits on the tree. STATUS run RUN-A149.

## TOOL-0281. twin_drift.py compares the halves of a sex-split line through twins-sex-words.tsv (2026-09-24)

Context: TOOL-0275(2) let twin_drift.py skip any pair of variants that
are the Male and Female halves of a line split by speaker sex (DEC-0274),
since "sacerdote" / "sacerdotisa" is not an o/a ending. The skip is
blanket: an edit to one half that the other does not follow is never
reported (review R27 fix 2). 275's Rejected also says a keep row per split
line would have been "about 70 rows"; in fact 58 of the 71 pairs differ only
in agreement, which gender_only already accepts, and only 13 pairs, in 9
kinds of difference, need anything more. Writer 25, 2026-09-24.

Decision: (1) The halves are compared: the Male text, with the rows of a
new exception file twins-sex-words.tsv applied, must differ from the Female
text only in gender agreement (gender_only, with the %Faction article
pinned as between copies of one faction). A row names a masculine word or
phrase, the feminine one the Female half says instead, and a note; it
applies to a pair when its masculine side is in the Male half and its
feminine side in the Female half, matched case- and accent-insensitive on
whole words, longest rows first. (2) Nine rows: sacerdote/sacerdotisa,
guardián/cuidadora (the Temple priestess, DEC-0277(2)), monje/monja,
príncipe/princesa, ropero/costurera, peleadores/peleadoras, and the three
reworded clauses that keep a topic id: the monks' "me defiendo cuerpo a
cuerpo y desprotegido" / "practico la defensa cuerpo a cuerpo y el arte de
pelear desprotegido", the healers' "sin armas y desprotegido" / "sin armas y
con el cuerpo desprotegido", the crusader's and warrior's "soy mi propio
armero" / "de las labores de armero me encargo yo misma". (3) The file is
read by keeps.py like every exception file (header `# masculine<TAB>feminine
<TAB>note`); a row no pair uses is stale, prints a `twin-drift: stale` line,
counts in the summary's stale figure and makes the run exit 1. (4) Tests in
tests/test_twin_drift.py: a listed word is accepted; an unlisted one is
drift; agreement alone needs no row; an edit to one half only is reported;
a listed phrase stands for a reworded clause and an unlisted rewording is
still reported; a row the halves do not use is stale, and main exits 1 on
it.

Rejected: a twins-keep.tsv row per reworded group (it excuses the group as
long as it has two wordings, so an edit to one half would still pass,
which is the defect); a built-in map of Spanish gendered nouns (it would
hold words no line uses, with no stale check); a wider stem rule in
gender_only (-e/-a would make the tú and usted forms "continúa" /
"continúe" one word, and it would apply to every twin, not only the halves
of a split).

Consequences: twins 0 / 0 stale, speakerless 0, voice 440; an edit to one
half is reported (a changed Male warrior line in a copy of aligned.tsv gives
1 spoken group). Corrects TOOL-0275's "about 70 rows". RUN-A152.

## TOOL-0284. make_book_units.sh survives a keep-listed last unit (2026-09-24)

Context: run B03's extraction (plan rows 49-72) includes five 36 Lessons
volumes, which are in variety-keep.txt and extract nothing. When such a
unit is the last of the range, the script's `files=$(for u ...; do ls
<chunk> 2>/dev/null; done)` ends with the failed `ls`, the substitution
returns non-zero, and `set -e` stops the script before dedupe_units.py runs
and before the chunk list is printed.

Decision: the `ls` ends `|| true`, so a unit with no chunk contributes
nothing and the script goes on; a range where every unit is keep-listed
prints "no chunks: every unit in rows i..j is keep-listed" instead of an
empty list entry. `set -e` stays for the steps that must stop the run.

Rejected: dropping `set -e` (it guards prose-report and the extraction);
filtering keep-listed units out of the plan range (the plan rows are the
run's unit count and the keep-listed rows count toward it).

Consequences: RUN-A156. Checked with rows 50-52 (Armorer3-5).

## TOOL-0301. `linkmap/`: a declared hyperlink manifest, required beside the topic graph (2026-09-24)

Context: `topic_graph.py` (TOOL-0167, TOOL-0174) takes the English as the oracle and excuses its findings through `topic-graph-keep.tsv` and `topic-collisions-ok.tsv`, keyed by (topic, id). Three consequences follow. A keep row does not say which word makes the link, so one accident can silently replace another. Spanish prefix links are never recorded (`whole_word_only`, TOOL-0142). And a topic whose every English link is excused line by line can stop being learnable without any report. Three topics had done so, and one AddTopic named a dead id (DEC-0300). The owner asked for a declared list of links per dialogue line, each marked intentional or accidental, with a lint over it, and made it a required check.

Decision: (1) `linkmap/links.tsv` is a TSV sidecar outside `src/` with the columns `kind, id, dialogue, topic, word, note`. The kinds are:
- `link`: an intentional Spanish link, keyed by line and topic, so any wording satisfies it.
- `accident`: keyed by line, topic and the lowercased word the match sits in.
- `en-accident` and `en-drop`: an English link the Spanish does not carry. A note is required, and a `*` id is allowed.

`dialogue` is filled only for a reused INFO id. A speaker-sex copy shares its sibling's rows (TOOL-0276).

(2) `python3 linkmap/linkmap.py check` imports `topic_graph.py`'s scans, `Side.link_sets`, English text lookup and registry pairing, and reports one line per problem:
- `unreachable`, naming the failing engine condition: not found in the text, overshadowed by a longer topic, no response for this speaker, self-echo, or not a live topic.
- `undeclared`.
- `new-accident`.
- `not-carried`: an English whole-word link that no `link` row carries and no `en-*` row excuses.
- `unnoted`: an `en-*` row without a note, or a `link` row the English line does not make, without a note.
- `stale`.

It writes `tmp/linkmap/check.tsv`, prints its summary on stderr and exits 1 on any problem.

(3) `learnable` takes every English topic that an English spoken line or an `AddTopic` makes learnable, and asks whether the built Spanish game still teaches one of its Spanish partners. The Spanish side counts the Spanish scripts plus the English master records the plugin leaves live. It reports `lost`, `unpaired` and `dead-addtopic` (an AddTopic naming no live Spanish topic, which openmw f4bec414 `apps/openmw/mwscript/dialogueextensions.cpp:126-131` reports and skips). `accident-only` is a warning.

(4) `seed` writes the file from the tree. Existing rows and notes win. Otherwise a link is intentional when the aligned English links a paired topic (as a whole word or a prefix), or when its `topic-collisions-ok.tsv` note says "same concept". An uncarried English link takes its `topic-graph-keep.tsv` note: `en-accident` when the note says "accident", `en-drop` otherwise. Reseeding a current file is a byte-identical no-op. After the first seed, agents edit the file by hand from `check`'s output, and a reseed is never used to clear findings.

(5) Wiring:
- `scripts/pass6/checks.py` runs `linkmap` (`check`) and `linkmap-learnable` right after `topic-graph`. Both must pass: all six check counts at 0, and 0 unpaired, lost and dead-addtopic.
- Both are structural checks. `--staged` skips them only when no Dialogue file, Script file (`src/*/NN_Script.json`), `topics.tsv`, `linkmap/` path, `scripts/`, `tests/` or `justfile` is staged. A prose-only dialogue commit that skips `topics` and `dupes` still runs them, because any text can gain or lose a link.
- `.githooks/pre-commit` counts `linkmap/*.py` and `linkmap/*.tsv` as checked paths, and runs the unit tests when `linkmap/*.py` is staged.
- `tests/test_linkmap_suite.py` is a `load_tests` hook that adds `linkmap/tests/` to `python3 -m unittest discover -s tests`.

`topic-graph` and its two keep files stay until the retirement steps in `linkmap/README.md`.

Rejected:
- JSON for the sidecar: notes need escaping, diffs are not per link, and merges conflict more.
- Keying intentional links by word: every rewrite would churn the file.
- Re-implementing the keyword walk: `topic_graph.py` stays the one engine model.
- Cell-aware compatibility in the check: both languages are tested with the Spanish line's filters, and cell names are translated (TOOL-0231 (3)).
- Moving the tests into `tests/`: the manifest keeps its code, data and tests in one folder, and one hook file collects them.
- Replacing `topic-graph` now: that is the owner's later step.

Consequences:
- The first seed declared 13431 linking lines in 32716 rows: 30740 `link`, 570 `accident` (517 of them prefix links no keep file recorded), 1322 `en-accident` and 84 `en-drop` (5 of them `*`). All 692 ok rows and 1404 keep rows mapped.
- After the fixes of DEC-0300 there are 32719 rows. `check` reports 0 problems, and `learnable` reports 2032 ok with 0 in every problem class.
- The books runs B10 and B11 caused no drift.
- The check set gains about 15 s.
- There are 33 tests in `linkmap/tests/` and 3 new ones in `tests/test_checks.py` and `tests/test_pre_commit_hook.py`. The repo run has 507 tests.
- `rename_topic.py` does not rewrite `links.tsv` yet, so after a rename the agent fixes the rows by hand from `check`'s output.
- STATUS L01.

Status: applied.

## TOOL-0320. `rename_topic.py` rewrites `linkmap/links.tsv` (2026-10-15)

Context: TOOL-0301 left the hyperlink manifest out of the rename. After `scripts/rename_topic.py`, `linkmap check` reported every row of the old id as stale and every link of the new id as undeclared, and an agent rewrote the rows by hand (linkmap/README.md open question 2). That is a mechanical edit the script already has every input for.

Decision: (1) `scripts/rename_topic.py#renamed_manifest` reads the manifest with `linkmap.read_map` and renames the old id case-insensitively in two columns:
- the `topic` of `link` and `accident` rows, which is a Spanish topic id;
- the `dialogue` of every row, `en-*` rows included. That column names the line's own Spanish topic (filled only for a reused INFO id), so a row left on the old name would stop applying to its line.

The `topic` of `en-accident` and `en-drop` rows is an English id and stays. So does every accident row's `word`: the rename changes no dialogue text, so an accident the new id no longer makes is reported stale by `check`, and the agent deletes it.

(2) The rewrite is planned before any file is touched. A rename that would give two rows one key (a line declaring both the old and the new id) stops there, the way `check_masters` stops an unregistered master. The file is written only when a Dialogue record was renamed, and never under `--dry-run`. The script prints `links.tsv rows updated: N`.

(3) The file is written whole through `linkmap.write_map`, so it keeps its sort order (kind, topic, word, id, dialogue). Three `link Ebonheart` rows sat in the en-accident block of the committed file; they moved into place in the same commit, with no row changed. `tests/test_rename_topic.py#LinkmapTests.test_the_committed_manifest_is_in_write_map_order` holds the committed file in that order, so a rename never reorders unrelated rows. The path is `rename_topic.LINKMAP`, which every test patches.

Rejected:
- Rewriting only the changed lines in place: the file has one defined order, `write_map` already produces it, and a moved topic belongs elsewhere in that order anyway.
- Rewriting `en-*` rows: their `topic` is the English id, which a Spanish rename does not change.
- Rewriting `word`: it is the text the engine matched, not an id. A wrong guess would hide a real change.
- Letting a key collision through to `check`: `read_map` would then refuse the whole file on every later run.

Status: applied.

## TOOL-0321. The topic-graph keep files are frozen, mechanically (2026-10-15)

Context: step 2 of the linkmap integration plan (linkmap/README.md) freezes `topic-graph-keep.tsv` and `topic-collisions-ok.tsv`: `linkmap/links.tsv` carries every one of their rows, and a new exception goes only there. A rule in prose would hold only while agents remember it. Nothing stopped a row being added, and an added row would excuse a `topic-graph` finding that `linkmap check` also reports, so the two gates could drift apart before the keep files retire.

Decision: (1) `scripts/keep_freeze.py` reads each file with `keeps.read`, as `topic_graph.py` does, and reads the same file as it stood at commit `FROZEN_AT` (7bd8dc60, the last commit that wrote either file) with `git show`. A key of today's file that the frozen file lacks is an added row. It prints one `keep-freeze: added <file>:<line> <key>` line per added row and the summary `keep-freeze: N added (topic-graph-keep.tsv R rows, topic-collisions-ok.tsv R rows; frozen at <sha>)`, and exits 1 when N is not 0. Keys compare case-folded, so an edited note passes and a swapped key fails. A removed row passes. So does a missing file, which keeps the later deletion of both files a pure deletion. An unreadable baseline is an error, not a pass.

(2) `scripts/pass6/checks.py` runs it as `keep-freeze`, gated on `added` = 0. It is not in `STRUCTURAL_CHECKS`, so `--staged` never skips it. The hook already counts every root `*.tsv` as a checked path, so a commit that stages only a keep file runs the check set and reaches it (`tests/test_pre_commit_hook.py#PreCommitHook.test_a_frozen_keep_file_runs_the_checks`).

(3) Both files open with a FROZEN comment, and linkmap/README.md says new exceptions go only in links.tsv.

Rejected:
- A row count in `ratchet.tsv`: deleting a stale row and adding a new one in one commit keeps the count, and the ratchet would also demand a "lower it" edit for every stale-row removal.
- A committed copy of the frozen keys: about 2100 rows duplicated beside the files they freeze, where git already holds the baseline.
- Folding the check into `linkmap check`: `--staged` skips the linkmap checks when only a root TSV is staged.
- A unit test only: the hook runs the unit tests only when `scripts/`, `tests/` or `linkmap/*.py` is staged.

Status: applied.

## TOOL-0322. `topic_collisions.py` skips what `links.tsv` declares (2026-10-15)

Context: `just topic-collisions` (TOOL-0231) is the ungated review list of accidental Spanish links. It skipped only the lines `topic-collisions-ok.tsv` accepts, so deleting that file (step 4 of the linkmap integration plan) would have brought back every line it excused. It would also go on reporting the roughly 520 prefix accidents `links.tsv` already declares. On the 2026-10-15 tree it reported 1728 hits on 226 topics.

Decision: (1) `scripts/topic_collisions.py#check` takes `map_path` (`--map`, default `linkmap/links.tsv`). A match is skipped when the manifest declares it, looked up the way `linkmap check` looks rows up (`linkmap.Manifest.for_line`: the line's own rows, a `dialogue` row only for its own topic, and the rows of its speaker-sex sibling when `aligned.tsv` pairs the line as `sex-copy`). Two kinds of row count:
- a `link` row for the topic: the link is intentional, which covers the 640 "same concept" rows carried over from the ok file;
- an `accident` row for the topic whose `word` is the word the match sits in. An accident through another word is still a hit.

`scan_src` now carries each line's `align.sex_copy_of` sibling, and `read_english` can collect the ids aligned as copies. The manifest is imported when the check runs, because `linkmap` imports this module.

(2) The ok file is still read, in addition, so the report does not depend on the order of the remaining steps. Measured: 241 hits on 113 topics with both lists, and exactly the same report (byte-identical) with the manifest alone, so deleting the ok file changes nothing. Every one of the 241 was already a hit before. All 241 are self-echo lines (a Topic response naming its own topic), which the manifest never declares because they teach nothing.

(3) `word_at` has one definition, `topic_collisions.word_at`; `linkmap.word_at` is that function.

Rejected:
- Skipping only `accident` rows, as the plan's first wording said: the 640 "same concept" ok rows are `link` rows in the manifest, so their lines would have come back as hits.
- Keying the skip by (topic, id) without the word: one accident could silently replace another, which is the weakness of the keep files that TOOL-0301 fixed.
- Also dropping self-echo hits: that changes what the review list reports, which is outside this step.

Status: applied.

## TOOL-0323. `linkmap` replaces `topic-graph` as the link gate (2026-10-15)

Context: TOOL-0301 made `linkmap` required beside `topic-graph` and left step 3 of the integration plan for later: retire `topic-graph` as the gate once `linkmap check` was shown to be strictly stronger. Running both costs a full keyword walk per check run. It also keeps two exception systems alive, the keep files and links.tsv, that agents must update in step.

Decision: (1) The claim is proven before the switch, in two parts.
- On the real tree: a test (since TOOL-0324, the `keep-freeze` check) checks that every `topic-graph-keep.tsv` row (English topic, id; `*` included) has an `en-accident` or `en-drop` row in `linkmap/links.tsv`, and that every `topic-collisions-ok.tsv` row (Spanish topic, id) has a `link` or `accident` row. On 2026-10-15 there were 0 gaps across 1390 and 693 rows, all matched by the line's own id.
- On a fixture: `linkmap/tests/test_linkmap.py#TopicGraphSubsumedTest` runs `topic_graph.check` and `linkmap check` on one seeded fixture, then on mutations of it. A dropped carried link gives topic-graph `missing` 1 and linkmap `unreachable`, or `not-carried` when its row goes too. A whole-word stray gives `stray` 1 and `undeclared`. A prefix stray ("vasija") passes topic-graph and fails linkmap, so linkmap is stronger.

(2) `topic-graph` leaves `scripts/pass6/checks.py#COMMANDS`, and with it its `metrics` branch. It was never a structural check, so this one change removes it from both the full and the `--staged` runs, and the hook needs no edit. `tests/test_checks.py` asserts that it is gone and that `linkmap` is present. `just topic-graph` and `scripts/topic_graph.py` stay as a diagnostic. The two keep files, their `scripts/keeps.py` rows and `keep-freeze` stay until the owner approves the deletion (STATUS "Waiting on the owner").

(3) What the run no longer records: the `topic-pairing: N tied, N unpaired` line that rode on `topic-graph`. It has had no ratchet row since commit e0d47691 moved the pairing onto the committed `topics.tsv` registry, which `topics` gates; both counts are 0 today. A stale keep row is no longer reported by any gate. Instead, `keep-freeze` fails on a keep row that has lost its links.tsv row (`uncarried`, TOOL-0324), on every check run, so the keep row goes with it.

(4) The justfile `lint` recipe depends on `linkmap` instead of `topic-graph`, so `just lint` no longer fails on a topic-graph finding; the `topic-graph` and `topic-collisions` recipe comments say what they now are, and AGENTS.md names `linkmap`, `linkmap-learnable` and `keep-freeze` among the pre-commit checks. These landed with the entry. The root README still names `topic-graph` as a gate: it holds the owner's uncommitted edit, so its update waits for that edit to be committed (STATUS "Waiting on the owner").

Rejected:
- Keeping `topic-graph` in the run as an ungated, recorded check: it would cost the walk, and it would still read the frozen keep files and report their stale rows as findings that nothing acts on.
- Retiring it before the proof: a keep row with no manifest row would have been an exception silently lost.
- Deleting the keep files in the same change: that deletes data and waits on the owner.

Status: applied.

## TOOL-0324. `keep-freeze` also fails on an uncarried keep row; receipts hash `linkmap/` (2026-10-15)

Context: TOOL-0323 retired `topic-graph`, so no gate reads the two frozen keep files any more. Its proof that every keep row has a links.tsv row lived in `linkmap/tests/test_linkmap.py#KeepFilesCarriedTest`. The pre-commit hook runs the unit tests only when `scripts/`, `tests/` or `linkmap/*.py` is staged. A dialogue commit could therefore delete a stale `en-*` row and pass, and the orphaned keep row would fail some later, unrelated tooling commit. Separately, `scripts/pass6/checks.py#basis` hashed no `linkmap/` path, so a saved receipt survived an edit of the only link gate's manifest.

Decision: (1) `scripts/keep_freeze.py` reads `linkmap/links.tsv` (`--map`, default `<root>/linkmap/links.tsv`, through `linkmap.read_map`). Every row still in a keep file must be carried by a manifest row with the same topic and id, case-folded:
- `topic-graph-keep.tsv` rows by `en-accident`/`en-drop` rows, a `*` rule by a `*` row;
- `topic-collisions-ok.tsv` rows by `link`/`accident` rows.

A row with no such manifest row prints `keep-freeze: uncarried <file>:<line> <key> -- ...`. The summary becomes `keep-freeze: N added, M uncarried (...)`, and `checks.py` records both counts and passes only when both are 0. Deleted keep files carry nothing and need nothing. On the 2026-10-15 tree both counts are 0; dropping the `en-drop * author` row from a copy of links.tsv gives 1 uncarried. `KeepFilesCarriedTest` is removed, since the check now runs on every check set, the real tree included. `tests/test_keep_freeze.py` covers the rule on a fixture: wrong kind, missing row, deleted files.

(2) `basis` also hashes `linkmap/*.tsv` and `linkmap/*.py`, so a links.tsv edit makes a saved receipt stale (`tests/test_checks.py#ChecksTests.test_a_linkmap_edit_invalidates_a_saved_receipt`).

(3) Wording: the `scripts/topic_collisions.py` docstring no longer calls the ok file part of the `topic-graph` gate. `linkmap/ORCHESTRATOR-todo.md` now presents `linkmap` as the link gate and `topic-graph` as a diagnostic. The paste-in prompt in linkmap/README.md and the todo also asks for 0 added and 0 uncarried.

This is a separate entry rather than an amendment to 321: 321 records the freeze as it was decided, and the carried rule follows from 323's retirement of the gate.

Rejected:
- Keeping the carried check as a unit test: the hook skips unit tests on dialogue-only commits, which are exactly the commits that delete links.tsv rows.
- Folding it into `linkmap check`: `--staged` skips the linkmap checks when only a keep file is staged. `keep-freeze` runs on every staged set.
- Hashing all of `linkmap/`: the README and drafts there do not change any check result.

Status: applied.

## TOOL-0325. The batch round trip reads and writes `linkmap/links.tsv` (2026-10-16)

Context: `batch.py apply` protected a spoken line's hyperlinks with its own rule: every topic id the old text spelled as a whole word had to be linked by the new text, except the ids an item's `unprotect` named (TOOL-0168). That rule disagreed with the link gate (TOOL-0323) both ways. It protected whole-word accidents that the manifest lets vanish ("preguntas", the verb, in 1421427949619953). And it never noticed a link the rewrite added: a new "guarda" (topic "guar") or "lanzado" (topic "lanza") passed apply and failed `linkmap check` at commit, after the batch was written, with the rows then fixed by hand. A rewrite that dropped an accident's word also left a stale `accident` row behind for the same commit-time cleanup. Writers saw topic ids in `protect` with no way to tell an intended link from an accident. This is the batch-extract and batch-apply part of the integration plan in linkmap/README.md.

Decision: (1) The manifest governs the text of a spoken line, a Topic, Greeting or Persuasion DialogueInfo (`linkmap/linkmap.py#is_spoken`, keyed by the record's own `dialogue_type`, as `batch.py#link_kind` is). Every other hyperlinked text keeps the whole-word `protect` check and `unprotect`, unchanged. That is a journal entry body above all, which the manifest never walks. One rule per kind of text, never both.

(2) `extract` gives such an item a `links` object: `{"link": [topic], "accident": [[topic, word]], "en": [[topic_en, kind, note]]}`. It holds the line's rows plus its speaker-sex sibling's, through `linkmap.Spoken#rows`, which is `Manifest.for_line` with the sibling `load_tree` would use (`linkmap.sibling_of`). The item's `protect` keeps only the cell names, including a name that is both a cell and a topic, so `links.link` is the one list of topics that must still link. `--map` names the manifest.

(3) `apply` collects every spoken item that changes its text as a `linkmap.Rewrite`, with the item's `links_new` (`{"link": [topic | [topic, note]], "accident": [[topic, word] | [topic, word, note]]}`, strictly validated) and its `unprotect`. It then calls `linkmap.check_rewrites` once for the whole batch. That function builds the Spanish side once (`topic_graph.scan_spanish`, the sex copies of aligned.tsv) and walks every line that shares a row with a rewritten one: the plugin copies, the sibling or copy, and the other topic of a reused id. It walks them with the batch's text in place, against the rows their ids hold after the batch, through `check_views` itself, so rules 1 to 4 and their messages are `check`'s. The whole batch is refused when:
- a `link` topic no longer links (`unreachable`, with the engine reason);
- a link goes through a word no row names (`undeclared`, `new-accident`);
- a `links_new` row is not one the new text makes, or names no live topic;
- an `unprotect` names a `link` row that belongs to the sibling.

(4) On success the rows change in the same run as the text, through `linkmap.write_map`, so the sort order is kept:
- the declared rows are added, on the item's own id, with `dialogue` filled for a reused id;
- the `link` rows `unprotect` names are removed (TOOL-0168, in the new reading);
- every `accident` row no walked line uses any more is dropped;
- an en-* row of the same line and dialogue is dropped when its English topic is carried by a new `link` row, paired through `topics.tsv` (`--topics`).

`--dry-run` prints each change as `links.tsv: - <row>` or `+ <row>` and writes nothing. The summary line ends `links.tsv -N +M rows`. A missing links.tsv or aligned.tsv refuses a batch that has a spoken line, instead of declaring nothing.

A dropped row can be the last carrier of a frozen keep row, which `keep-freeze` then fails as `uncarried` (TOOL-0324). Apply warns about each such keep row (`batch.py#orphaned_keeps`): `keep row topic-collisions-ok.tsv:<line> <key> loses its links.tsv row; delete it in the same commit`. It never edits the keep files, which wait on the owner.

(5) `unprotect` keeps its name and its extract rule (a `stray:<topic_es>` report category), so old batches still apply. On a spoken line it removes a `link` row. An accident needs no `unprotect`, since it may vanish anyway. If the topic still links after the row goes, that is `undeclared`, as the 2026-09-10 graph brief said ("keeps an unprotected stray id fails it").

(6) Writers learn the rules from `scratch/20261016-links-brief-paragraph.md` and from `.claude/workflows/translate-batches.js`. Both prompts now describe `links`, tell the writer to declare a new link in `links_new` or reword it away, and carry `links_new` and `unprotect` into the out and verified files. Until now the output shape dropped `unprotect`, so it never reached apply through the workflow.

Rejected:
- Trusting the item's `links` at apply: the workflow's output files never carried it, and links.tsv is the one source of truth.
- Keeping topic ids in `protect` beside `links` during a transition: two lists that disagree about accidents, and the old one was the weaker.
- Re-deriving rules 1 to 3 in batch.py: `check_views` on a minimal `Tree` (`english` an empty `Side`, no English text) gives the same verdicts and the same messages. Rule 5 is skipped because the views carry no English.
- Loading the English masters at apply to check rule 5 (`not-carried`, `unnoted`): it doubles apply's time for a case the commit-time `check` already reports. Removing a link the English makes, and carrying an English link through a topic `topics.tsv` does not pair, are left to it.
- A new key for link removal (`links_drop`): `unprotect` already means that for the only batches that used it, and renaming it would break them for no gain.
- Writing the en-* rows a removed link needs: the item cannot know the English topic without the masters. `check` reports `not-carried` and the row is written by hand.

Consequences:
- On the 2026-10-16 tree, every spoken line rewritten with its own text (21681 lines) gives 0 failures and 0 row changes in 0.9 s. `read_map` then `write_map` reproduces links.tsv byte for byte.
- A real five-line batch from `just batch-extract` shows the `links` objects, a Female copy's sibling `en-drop` included. In dry mode apply accepts it, and refuses planted copies: a lost "Arboleda Brodir" (`unreachable`) and an added "guarda" (`new-accident`, accepted words "guarida"). With `links_new` it accepts the "guarda" copy and prints `links.tsv: + accident 30881046752024907 guar "guarda"`. A reworded "guarida" prints the dropped row. Rewording "preguntas" in 1421427949619953 drops its accident row and warns that `topic-collisions-ok.tsv:8` loses its carrier.
- 19 fixture tests in `linkmap/tests/test_batch_links.py` cover extract (the `links` object, sibling rows, cells-only `protect`, journal entries unchanged) and apply (lost link, undeclared and new-accident, `links_new` accepted and written, unmade `links_new` refused, dropped accidents, `unprotect`, a sibling's link, an accident the sibling still uses, en-* retirement, the keep-row warning, dry run, missing manifest). The repo run has 547 tests.
- `linkmap.load_tree` now builds each view through `spanish_view`, `sibling_of` and `reused_ids`, which the batch path shares.
- RUN-A170.

Status: applied.

## TOOL-0326. `just ctx` shows a spoken line its links.tsv rows (2026-10-16)

Context: TOOL-0325 took topic ids out of a spoken line's `protect` in `batch-extract` and gave the item a `links` object. `scripts/ctx.py`, which writers and verifiers run on any unclear item, still printed every topic id in the Spanish under `protect`. A writer reading both saw an accident listed as a phrase to keep in one and as free to vanish in the other.

Decision: (1) For a spoken line (`linkmap.is_spoken`, keyed by the record's own `dialogue_type`, as `batch.py#is_line` is), ctx prints a `links:` section: the `link` topics, the `accident` rows with their word, and the en-* rows with their note. It builds them through `linkmap.Spoken#rows` and `linkmap.links_object`, the functions `batch.py extract` calls, so the line's sibling rows are included the same way. "links: none declared" and "links: <path> is missing" say when there is nothing to show. `--map` names the manifest. The manifest and the Spanish lines are read only when the record is a spoken line (about 1 s on the 2026-10-16 tree).

(2) `protect.py#Vocabulary.guarded` is the one rule for what `protect` lists: `found`, cut to the cell names for a spoken line (a name that is both a cell and a topic included). `batch.py extract` and ctx both call it. A journal entry and every other text keep their topic ids, unchanged.

(3) `linkmap/tests/test_batch_links.py#CtxTest` runs ctx and extract on the same fixtures: a Greeting with a cell, a link, an accident and an en-drop row; a speaker-sex copy; a line with no rows; a missing manifest; a journal entry.

Rejected:
- Printing the `links` object as JSON: ctx prints readable labelled lines everywhere else.
- Importing `batch.py` into ctx for `is_line` and the `protect` rule: it pulls in the whole batch tool for one predicate that `linkmap.is_spoken` already is.
- Also hiding `protect` for Book, Voice and quest-name text the way extract does (`protect.links_text`): outside this change; ctx has always shown those phrases.

Status: applied.

## TOOL-0327. `batch-extract` bundles ctx's context into each dialogue item (2026-10-16)

Context: writers and verifiers in `.claude/workflows/translate-batches.js` were told to run `just ctx DialogueInfo <id>` whenever the English was missing, a referent unclear or a reading doubtful. Each call reparses src/ and aligned.tsv (4.5 s on a spoken quest line of the 2026-10-16 tree) and prints the whole of every journal the line's filters name, 1 to 8 KB a record. Lines of one quest name the same journals, so each such call repeats what the last one printed. The batch already held the English, the Spanish, `meta`, `protect`, `twins` and `links`; it lacked the speaker conditions, filters, script, journals, neighbours and candidates. This is the TODO.md item "Bundle `just ctx` output into each batch file".

Decision: (1) One definition. `scripts/ctx.py#dialogue_context` computes ctx's dialogue sections as data (`DialogueContext`: speaker, topic, filters, script, journals, neighbours, candidates), and `report` prints from it through `show_dialogue`, `show_journal` and `show_candidates`. `journal_of`, `candidates_of`, `speaker_line` and `entry_index` hold the logic the old printers held. On eight real records (a quest line with four journals, a Greeting with links, a journal entry, a reused id, a Voice line with no English, two more quest lines and a Book, each with and without `--full --no-twins`) ctx's output is byte for byte what it was. `ctx.Src` now takes records one at a time (`Src.add`), so `batch.py extract` feeds it from its own pass over src/ and uses its protect vocabulary; there is no second pass. ctx builds its English index once per run instead of once per section.

(2) `extract` gives every DialogueInfo item a `context` object: `dialogue_context` for the shown copy, with the item's own `en`, minus ctx's `topic` line, which `meta.topic` and `meta.dialogue_type` already carry. Twins are not bundled again; the item keeps its own `twins`. Links and protect stay where TOOL-0325 put them. `--no-context` leaves the key out.

(3) Journals are hoisted. An item's `context.journals` holds only the journal names; each journal, every entry with index, English and Spanish, is written once to `<out stem>.journals.json` beside the batch file and beside each chunk (`batch.py#write_batch`), keyed by name. The sidecar is written only when an item names a journal, and a stale one at the same path is removed. Its name never matches the `*.[0-9][0-9][0-9].json` chunk globs in `scripts/pass6/make_units.sh` and `make_book_units.sh`, and their `rm -f <unit>.*.json` clears it on re-extract.

(4) Books and every record other than a DialogueInfo get no `context`. ctx shows such a record its text, its plugin copies and `protect`, all of which the item already has; a book's English and Spanish are the whole text.

(5) `apply` reads none of it. It reads `type`, `id`, `field`, `es_new`, `note`, `meta`, `links_new` and `unprotect` as before, so a verified file applies the same with or without `context`. The batch file stays a JSON list, which `apply` and `scripts/pass6/spell_batch.py` require.

(6) The workflow prompts describe `context` and the journals file, tell writers and verifiers to read them before anything else and not to run ctx for what they hold, and keep ctx for what the bundle leaves out: a neighbour's full text, a record outside the batch, the twins' layer and scope. An item with no `context` (a batch extracted before this change, or with `--no-context`) still gets ctx as before. The "Context before interpretation" paragraphs are unchanged in substance.

Size, on units extracted to the scratchpad from the 2026-10-16 tree (bytes of the chunk plus its journals file; tokens as characters / 4):

| unit | items | before | after | ratio | tokens before | tokens after |
|---|---|---|---|---|---|---|
| mw-mq-04 (A1_1_FindSpymaster) | 38 | 45928 | 77598 + 14541 | 2.01 | 11432 | 22930 |
| mw-quest-134 (Temple quests) | 33 | 24624 | 55547 + 23227 | 3.20 | 6129 | 19607 |
| mw-greeting-18 | 30 | 20377 | 42638 | 2.09 | 5072 | 10608 |
| three book units | 1 each | 502 to 12904 | same | 1.00 | | |

With the journals inline in each item, mw-mq-04 was 313287 bytes (6.8 times, about 78000 tokens) and mw-quest-134 172608 (7.0 times); journals were 220 KB of mw-mq-04's 245 KB of context. Of the rest, neighbours are the bulk (about 500 bytes an item), then filters and scripts. Extract takes about 0.5 s more on a dialogue unit (4.1-4.3 s to 4.6-4.8 s) and nothing more on a book.

Rejected:
- Journals inline in every item: 7 times the batch on a quest unit, the same journal repeated on every line that names it.
- A top-level object (`{"journals": ..., "items": [...]}`) in place of the list: `apply` and `spell_batch.py` refuse anything but a list, and every hand-written reader would need the change.
- One journals file per unit shared by its chunks: a chunk would no longer be self-contained, and the workflow passes chunks, not units.
- Printing a journal in full on its first item and referring to it after: `scripts/pass6/dedupe_units.py` can drop that first item.
- Bundling ctx's twins: the item already has extract's `twins`, and two lists for one fact would disagree in shape (ctx adds layer, scope, sources and the SAME mark).
- Bundling for books: no section ctx prints adds to a book item.
- Referring to a neighbour by id when it is another item of the batch: it saves about half the neighbour bytes on contiguous units, but dedupe can drop the item referred to.
- Cutting a journal to the entries up to the filter's index: GUIDELINES.md "Context before interpretation" asks for the whole quest.

Consequences:
- `tests/test_batch.py#ContextBundleTests`: the bundle and its journals file on a chunked extract; the bundle equal to `ctx.dialogue_context`; no context and no journals file for a book; `--no-context` and the stale-sidecar removal; apply giving the same result for the same item with and without `context`. The repo run has 557 tests.
- A real extract of mw-mq-04, mw-quest-134, mw-greeting-18 and three book units leaves every other item field identical to the extract before the change.

Status: applied.

## TOOL-0328. A term can name the English senses it does not cover (2026-10-16)

Context: entry TOOL-0080 left TODO 2 open: sense selection and explicit matching. The checker enforced a term wherever its English form appeared, so every other sense needed one exact exception per record. The store held 285 exceptions on 71 terms. Grouped by reason, most restate one sense many times: hide the verb (70 rows), lower-case associate (15), "drake for drake" on eight copies of one line, the inventory names that prose spells out in full (20 rows on 10 terms). A record exception names a record, not a sense, so a new line in that sense fails lint until someone adds another row. This is the TODO.md item "Explicit matching rules in the glossary checker".

Decision: (1) Two optional keys of a term's `matching`, both carrying a reason. `excluded_english` is a list of `{pattern, reason}`. Each pattern is a Python regex matched against the unescaped, unfolded English, so it is case-sensitive unless it says `(?i)`. Every span it matches is blanked before the term's forms are matched. The decision is per occurrence: a row keeps its enforcement while one occurrence outside the excluded spans remains. `names_only: {reason}` enforces the term only in name fields. The store validates both at load: a pattern must compile, a list must not be empty or repeat a pattern, and a reason must not be empty.

(2) Rules never apply to a name field, as exceptions never do (entry TOOL-0080). They act in both directions: an excluded sense does not authorize a reserved Spanish form either. A row a rule excuses is a finding with status `allowed`, its `rule` set and its `exception` empty, so `--explain` and `--json` show it like any exception.

(3) Same stale policy as exceptions (`scripts/glossary.py#analyze`). A rule is used only when it excuses a finding: it removed every occurrence of the term in a row that would otherwise diverge. A rule that excuses nothing prints `lint: stale <collection> {...}` and fails the check. Its count joins the `N stale` of the summary line, which now also reads `M allowed by sense rules`. `scripts/pass6/checks.py` reads the new line. When a rule and an exception both cover a row, the rule wins and the exception goes stale, so a migration shows up in lint.

(4) Migration took a group only when the rule excused exactly the group's exceptions: same (term, record) pairs, no more, no fewer. On the 2026-10-16 tree, `check --json` before and after gives the same 285 (term, record, status) findings. 170 of them move from exceptions to rules; the dropped exceptions equal the rule-allowed rows; no exception was added. 115 exceptions remain. The groups that moved:
- Case: associate 15, operative 5, ornate 10, "on Morrowind" 4.
- Sense phrase: hide the verb 69 of 70, "drake for drake" 8, "melting pot" 7, "river basins/valleys" 8, master files 4, "our Lady Almalexia" 4, "sea reaver" 3, "diamond pattern" 3, "Deputy Marshal" 2, "bowl of the mine" 2, "witch kings" 2, "glass of wine" 2, "run/through the gauntlet" 2.
- Names only: the two Sanguine belts, the Detect Enchantment ring, the Fighters Guild charter, Maryon's staff, the two intervention scrolls, the Spear of the Snow Prince, The True Nature of Orcs and Words of Clan Mother Ahnissi, 20 rows in all.

(5) A rule also stops checking rows that already comply. On this tree that happens to 13 rows, and in each one the blanked occurrence is the excluded sense. Six are book lines with the verb hide ("nothing to hide", "no place to hide"). Five are "river valleys". One is "these ornate, heavy weapons". One is "the Blight ended on Morrowind".

Rejected:
- A term-wide case flag: lower-case hide, master, bolt and river are also the term's own sense ("guar hide", "the Odai river"). A case-sensitive pattern names exactly which spelling is excluded.
- Topic or speaker scope: the evidence held no group that a topic named better than its English. The repeated lines are copies of one English line, which a phrase pattern covers whatever INFO ids they carry.
- Record-type scope (bolt and steward exceptions are all in books): the type is not the sense, and it would stop checking every future book line.
- Rules that would also stop checking an in-sense row that complies today. "manor house" fails because "a vacant manor house" is rendered "mansión", a Manor form. "master of security" fails because three rows render it "maestro de la seguridad". Lower-case heartland fails because the Cyrodiil lines use "Tierras Centrales". Lower-case pot fails because "redware pot" is the Vasija item. `(?i)the gauntlet` fails because it catches "the Gauntlet", a day name. Names-only for Great Houses of Morrowind fails because the book's own title line is in sense.
- Widening a pattern for a single record: "skulk, hide, and become invisible" (bk_specialfloraoftamriel) stays an exception, not a seventeenth alternative in the hide pattern.

Consequences:
- 7 tests in tests/test_terms_checker.py: an excluded span is blanked per occurrence and case-sensitively; names-only; rules never exempt a name; a stale rule fails the check; a rule makes an overlapping exception stale; an excluded sense cannot authorize a reserved form; invalid rules are refused at load. The repo run has 564 tests.
- `terms/decisions.md` does not change: the index renders no matching keys.
- TODO 2 of entry TOOL-0080 closes. The remaining 115 exceptions are single records or groups that no exact rule covers.

Status: applied.

## TOOL-0332. `just spell` splits words at a bare escaped `\n` (2026-10-16)

Context: tes3conv writes a line break inside a script string literal as the two characters `\n`. `scripts/spell.py#tokens` removed only the book form `\r\n`, so the letter of a bare `\n` stuck to the next word ("nAhora", "nColumnas"). The Bal Ur shrine poem (`Script:shrineBalUr`, one MessageBox of eight lines) could not be checked, and spell-allow.txt skipped the whole record with an `id:` row. The skip hid a real typo in player-visible text: "Encandenados" for English "Shackled". The audit scratch/20261016-spell-allow-audit.md (SUSPECT 3) found it.

Decision: (1) `tokens` replaces a literal `\n` with a space, after `\r\n`, so both escapes split words the same way.

(2) The `id:Script:shrineBalUr` row is removed and the poem is checked like any other text. With the row gone, its only unknown word was the typo, now "Encadenados".

(3) The other seven `id:` rows were checked against the new tokenizer. None was there because of `\n`: Activator:Test_Stats, the two Npc:BM_snowarmortest records and the three sMagicCreature0*ID GameSettings hold English editor text or engine ids, and Script:SoundTest is a developer script whose button captions are engine function names. They stay. SoundTest, a developer test script (activator Test_Sounds), also says "Parardo"; it is left alone.

Rejected:
- Keeping the `id:` row and fixing the typo by hand: the next edit to the poem would again go unchecked.
- Unescaping `\n` to a real newline in `align.texts`: other tools read those fields, and the spell check only needs a word boundary.

Consequences:
- `tests/test_spell.py`: tokens of a text with `\n` and `\r\n`, and the words of a MessageBox literal with `\n` breaks. The repo run has 566 tests.
- No word row of spell-allow.txt held a glued form, so none went stale.
- RUN-A178.

Status: applied.

## TOOL-0334. `sentence_case.py` keeps a sign that names a cell (2026-10-16)

Context: DEC-0333(1) gave 55 shop and tavern banners their cells' names verbatim, with the cells' capitals ("Ocho Platos", "Meldor: Armero"). These are the names that `scripts/sentence_case.py` lowered in the pass of DEC-0026 and DEC-0030. Nothing in the script or its tables protected them, so a rerun would undo the ruling. A row per banner in `tables/case-exceptions.tsv` would work, but it goes stale when a cell or a banner is renamed and has to be added again for every new sign.

Decision: (1) `sentence_case.py#sign_names` derives the names a sign may carry from the live Spanish cells, following the ruling's own rule. That is the part after the town ("Balmora, Ocho Platos" -> "Ocho Platos"). A Vivec canton cell "Vivec, <Cantón>, <Lugar>" also gives "<Lugar> <Cantón>", the natural order of DEC-0236(4) ("Mercancías Generales Hlaalu"). An Activator whose name is one of these is exempt. A DELETED cell names no sign. Other record types are never exempt, so an item that happens to share a cell's name still converts.

(2) A sign whose name shortens its cell's name cannot be derived. "Vari: Encantador", for "Ald-ruhn, Llether Vari: Encantador", takes a `name` keep row. `tables/case-exceptions.tsv` also gains a `policy` row that states the rule.

Rejected:
- A `name` row per banner: it is stale-prone, and the rule already says which names qualify.
- Exempting every Activator: that would also keep the descriptive signs that entries DEC-0026 and DEC-0030 meant to convert.

Consequences:
- `tests/test_sentence_case.py`: the derived names, including the canton order and a DELETED cell, and a dry run in which two signs keep their capitals while a non-matching Activator and a MiscItem with a cell's name still convert. The repo run has 570 tests.
- A dry run over the tree no longer touches any of the 55 banners.
- Still exposed, outside this entry: five older signs a rerun would lower. The Molag Mar road marker and town sign would become "Molag mar". The Caldera signs ("Gremio de Magos de Caldera", "Compañía Minera de Caldera") and "Suministros de Mebestian" would lose capitals, because "Caldera" and "Mebestian" are missing from tables/proper-nouns.tsv.
- RUN-A182.

Status: applied.

## TOOL-0344. The topic-graph keep files are deleted (2026-10-16)

Context: step 4 of the linkmap integration plan (linkmap/README.md) deletes `topic-graph-keep.tsv` and `topic-collisions-ok.tsv`. Since TOOL-0321 they were frozen. Since TOOL-0323 no gate read them, and since TOOL-0324 `keep-freeze` held every row to a links.tsv row; it reported 0 added and 0 uncarried. They were kept only because deleting data needs the owner's yes (STATUS "Waiting on the owner"). The owner gave it on 2026-10-16. Until then every link exception had two homes, and an agent who dropped a links.tsv row had to delete a keep row in the same commit.

Decision: (1) Both files are deleted. So is everything that existed only for them:
- `scripts/keep_freeze.py`, its `tests/test_keep_freeze.py`, and the `keep-freeze` command and its `metrics` branch in `scripts/pass6/checks.py`;
- `scripts/batch.py#orphaned_keeps`, the apply warning that named a keep row a dropped links.tsv row left uncarried, and its test in `linkmap/tests/test_batch_links.py`;
- the two rows of the `scripts/keeps.py` table and its paragraph on the freeze.

`checks.py#basis` keeps hashing `linkmap/*.tsv` and `linkmap/*.py` (TOOL-0324 (2)): that guards the link gate's manifest, not the keep files.

(2) The readers lose their keep-file inputs:
- `scripts/topic_graph.py` drops `--ok`, `--keep`, `read_exceptions` and the stale-row exit. `check` returns `(missing, stray)`. `just topic-graph` now reports the raw differences from the English, and it exits 0. On the 2026-10-16 tree that is `1496 missing, 701 stray`; with the keep files it was `0 missing, 1 stray (2200 kept)`.
- `linkmap/linkmap.py#seed` drops its `ok` and `keep` inputs, with the "same concept" and "accident" note heuristics. A reseed keeps the existing rows and notes, `*` rows included, and otherwise writes an unnoted `en-drop`. Measured: seeding a copy of the committed links.tsv with both files absent gives a byte-identical file, so every note the keep files gave the first seed is in the manifest.
- `scripts/topic_collisions.py` drops `--ok` and `read_ok`. `just topic-collisions` gives a byte-identical report before and after: 241 hits on 113 topics. This is the measurement TOOL-0322 (2) predicted.

(3) Tests: the topic-graph exception tests go with the inputs. The seed tests that built keep fixtures now cover kept `en-*` rows, notes, a `*` row and the unnoted `en-drop` (`linkmap/tests/test_linkmap.py#SeedTest`). `TopicGraphSubsumedTest` runs `topic_graph.check` with no exception files, as it always did in effect. `tests/test_checks.py` asserts that `keep-freeze` is gone. `tests/test_pre_commit_hook.py` still proves that a commit staging only a root `*.tsv` runs the check set, now with `dupes-keep.tsv` and `ratchet.tsv`.

Rejected:
- Making `topic_graph.py` excuse its findings through links.tsv, as TOOL-0322 did for `topic_collisions.py`. It is a diagnostic outside the check set. Every finding it can make is also a `linkmap check` finding (TOOL-0323), and linkmap reads the manifest. A second reader of the manifest would be more code for a report nothing gates.
- Deleting `scripts/topic_graph.py`. linkmap imports its scan, its engine model and `read_english_text`, so the module stays. Only its keep-file layer goes.
- Keeping `seed --ok/--keep` for a future reseed from scratch: the files no longer exist, and the manifest now holds their notes.

Consequences: `linkmap/links.tsv` is the one list of link exceptions. A dialogue commit that drops a links.tsv row needs no second edit. The paste-in prompt in linkmap/README.md and linkmap/ORCHESTRATOR-todo.md no longer asks for `keep_freeze.py`. The root README's keep-file table rows and its paragraphs on the files follow in their own commit, from `scratch/20261016-keepfiles-delete-pending.md`.

Status: applied.

## TOOL-0345. `run_loop.py` runs a pass 6 run in two halves around the workflow (2026-10-16)

Context: a reviewed-batch run had five manual steps between its pieces. They were `make_units.sh` (or `make_book_units.sh`), the `translate-batches` workflow, the dispute review, `apply_run.sh` and `checks.sh`. Between them the session copied the chunk list into the workflow's args by hand. It pulled the disputes and totals out of the workflow's return value or journal with an ad hoc Python snippet. It built the verified-file list for `apply_run.sh`, ran `spell-batch` on its own, and wrote the STATUS run-log row from all of that. Rows went in as "(next commit fills)" when the numbers were not yet to hand. This is the TODO.md item "One-command run loop", which the owner approved on 2026-10-16 as a thin loop over these pieces, not the run-state layer removed in 64144871 (TOOLING "Removed").

Decision: (1) Two subcommands, not one process. The Claude session launches the workflow through its Workflow tool, and a shell script cannot start it. A dispute review sits between the workflow and the apply step. So `scripts/pass6/run_loop.py prepare` ends where the workflow starts, and `finish` starts where it ends.

(2) `prepare <prefix> <from> <to> --brief --what [--writer] [--width]` runs `make_units.sh`, or `make_book_units.sh` when the prefix is `book`. It parses the chunk list the script prints on its last line and writes `tmp/runs/<prefix>-<from>-<to>.args.json`. That file is the workflow's `args` as they are (`chunks`, `brief`, `what`, `writer`), plus a `run` block that holds the run's name, the plan's units and the units that extracted. The workflow reads only its own keys. `writer` is always written, opus by default (DEC-0051), because the workflow falls back to sonnet when it is absent.

(3) `finish <args file>` reads the args file and nothing else that a run wrote. It recomputes everything from disk on every call:
- The verify results come from the workflow journals (`~/.claude/projects/<project>/*/subagents/workflows/*/journal.jsonl`) whose results name the run's chunks, or from `--journal` paths. A later journal's result for a chunk replaces an earlier one, so a relaunch of failed chunks just works. It prints which journals it used.
- A chunk with no verified file or no verify result is BLOCKED. The args file is the authority on which chunks exist: a failed agent leaves only a `started` event.
- The disputes are written to `tmp/runs/<name>.disputes.json`, the input to the dispute review, and listed.
- Every verified file is dry-run again (`batch.py apply --dry-run`, with `src/*/` and `ini` as `just batch-apply` passes them). The journal's `dryrun_ok` is never trusted, because the review edits the files afterwards. A summary line that does not parse is a failure, not a zero.
- `spell_batch.py` runs under nix on copies of the verified files with each item's `meta` joined from its chunk. The workflow's output shape drops `meta`, and `spell_batch.target` needs a dialogue line's topic from it. Unknown words are printed as spell-allow candidates. They do not block.
- It prints a draft STATUS run-log row: units from the plan, accepted, corrected and disputed from the journals, items changed and already matching from the dry-runs, and "this commit" in the commit column.

(4) `finish --apply` applies the verified files one at a time, then runs `sh scripts/pass6/checks.sh --out tmp/checks/<name>`. It refuses while a chunk is blocked. It also refuses while there are disputes, unless `--decided` says they were decided and the files patched. It stops at the first failed apply and names the files already written. `--force <verified file>` passes `--force` to that one file's apply and must name a file of this run. `--no-checks` skips the check set.

(5) No state. Besides the pieces' own files, the loop writes the args file (the workflow input), the disputes file and the spelling copies. `finish` rewrites the last two on every call, and nothing reads them back to decide anything. There is no phase, receipt, ledger or progress record. Coverage of the plan stays the owner's to track, as before.

Rejected:
- One process that also launches the workflow: the Workflow tool belongs to the session, not to a shell.
- A third subcommand for the dispute extraction: `finish` without `--apply` already does it and changes nothing, so running it twice is the same as running it once.
- Taking the chunk list from the journal alone: it cannot see a chunk whose writer or verifier failed.
- Calling `apply_run.sh`: it discards the dry-run output the row needs and cannot force one file. `finish` calls `batch.py apply`, the piece `apply_run.sh` wraps.
- Owning the sweeps (the hand fixes a run's rulings reach outside its units): they differ every run and are judgment, not plumbing.
- Rebuilding any of the removed layer's records (run state, task packets, completion ledger): the owner's yes was for a thin loop.

Consequences:
- 11 tests in `tests/test_run_loop.py` with an injected command runner: chunk-list parsing (the trailing comma, the books' "no chunks" message), the args file and its `run` block, the book script, a failed extract, later journals winning and relative paths matching, a missing verified file or result blocking, a failed or unparsed dry-run blocking, `--force` per file, the dispute gate, a stop at the first failed apply, the draft row, and `meta` joined for spelling. The repo run has 564 tests (with the concurrent keep-freeze removal in the tree).
- On the 2026-10-16 tree, `prepare mw-mq 4 4` extracted one 38-item chunk. A no-op verified copy and a synthetic journal then gave 38 already matching, the dispute listed, a planted word caught by spell-batch under nix, and `--apply` refused for the dispute. src/ was not written.
- `apply_run.sh` stays for hand runs. Nothing calls it any more.

Status: applied.

## TOOL-0354. `check_cell_stubs.py` is a gate of the check set (2026-10-19)

Context: DEC-0203 requires every DELETED interior to delete each
vanilla reference of its cell, one by one. Nothing checked it. The drift
review of DEC-0351 found 43 stubs short by 5674 references and
four references that only a stub in an expansion plugin can delete. The
verifier matched on refr_index alone. Indices from different masters
collide, so it undercounted.

Decision: `just cell-stubs` (leaf `_cell-stubs`, which forwards its
arguments) runs `scripts/check_cell_stubs.py` against `tmp/en`. For
every interior name that a plugin DELETEs, the union of every plugin's
deleted RefNums, (owner file, refr_index) resolved through each file's
own `masters` list, must cover every live vanilla RefNum of the cell
(`missing`). Every deleted reference must name a live vanilla RefNum of
the same object (`orphan`). `--json` prints `{"missing": N, "orphan":
M}`. In `checks.py` it runs after `esm-reverts`, passes only at 0, and
has no ratchet row. It is a structural check: in `--staged` mode it runs
when a `src/*/NN_Cell/*.json` or `00_Header.json` is staged (and, like
every check, for scripts/, tests/ or the justfile), and is skipped
otherwise. This amends TOOL-0212's list of structural checks; 212 itself is
unchanged.

Rejected: folding the gate into `check_esm_reverts.py`. A stub's
deletions are the one world-side exception to "equal the masters", and
a separate receipt line names it.

Consequences: `tests/test_check_cell_stubs.py` and three tests in
`tests/test_checks.py`. The receipt gains `cell-stubs: passed
{'missing': 0, 'orphan': 0}`.

## TOOL-0355. `check_esm_reverts.py` checks every non-text value against the masters (2026-10-19)

Context: TOOL-0212 gated only "reverts": a field of a record that two
or more masters define, where ours equals an earlier master. The check
skipped Cell, PathGrid, Landscape and Dialogue. So the upstream import's
changes to records one master alone defines, to cells and path grids,
and to dialogue survived until the drift review of DEC-0351.
DEC-0348(3) now requires every non-text value to equal the masters,
outside three exceptions.

Decision: the script keeps its name and the `just esm-reverts` recipe.
Its `--json` becomes `{"reverts": N, "drift": M, "stale": K}`, and it
passes only when `drift` and `stale` are 0 (`reverts` is a subset of
`drift`, kept for continuity). It compares:
(1) every record any master defines, ids case-folded. Text paths are
skipped: name, description, text, rank_names, and String GameSettings
whose id does not end in `ID`. Script logic is compared with comments
dropped and literals masked; the ShowMap, AddTopic and Choice arguments
count as text. Bytecode is ignored (DEC-0200(4)). Travel and AI
cells must be the master's cell or its Spanish clone. Paths fold case
and slashes. A record that no master defines is a finding;
(2) cells: references that name a vanilla RefNum; each renamed
interior's clone, taken as every plugin's record of the Spanish name,
against the English cell's merged references by object and position;
cell data, except an interior's `data.grid`; and the clone's path grid;
(3) dialogue: each info against the master info of the same id, or for
a re-created info against `cell_parity.refit_keys`'s partner. Compared
are speakers, data, sound path, filters other than Cell/NotCell, script
logic, and quest_state on Topic infos. Each topic's merged order is
compared with the English order by longest run. An info with no English
partner is a finding unless it is a Female copy (DEC-0274). A
Journal index that a script writes must exist, unless the master's own
record writes it too.
Structural excuses, which need no keep row: speaker-sex splits, journal
flags (quest_state on Journal infos), and renamed topic and cell names.
Anything else needs a row in `esm-drift-keep.tsv` (`# type<TAB>id<TAB>
field<TAB>note`, `*` allowed in `field`), read through
`scripts/keeps.py`. A stale row fails. In `--staged` mode the check now
also runs for `NN_Cell/` paths, for `esm-drift-keep.tsv`, and for
`NN_Dialogue/` paths whose shape outside the text changed (the same
shape `topics` uses), so a prose-only commit still skips it. This amends TOOL-0212.

Rejected: a separate script per kind (one receipt line, one keep file);
excusing ids by a wider heuristic than the `ID` suffix ("Acrobat" is a
class id and an English label).

Consequences: `tests/test_check_esm_reverts.py`; the receipt line gains
`drift` and `stale`.

## TOOL-0357. `rename_topic.py` renames a topic id by case alone (2026-10-19)

Context: DEC-0185 puts topic ids in sentence case. 347, 353 and 356
left twelve ids with stray capitals ("Metafísica Divina", "La Profecía
Perdida", "ataques de Durmientes", ...) because a case-only rename was not safe through
`scripts/rename_topic.py`. Two gaps made it unsafe. First, the file
rename: the script already went through a temporary name on disk. But
with `core.ignorecase`, the macOS default and this repository's
setting, a plain rename leaves git's index on the old spelling. `git
add` keeps it there, so the commit carried the old file name and a
fresh checkout on a case-sensitive disk would not match a new unpack.
Second, the engine compares topic ids without case. So when the old id
was also a live English topic id, the rename wrote a DELETED stub for
the old id, and that stub would delete the renamed topic itself. The
same match made the reverse-trap check refuse the new id.

Decision: a rename whose ids differ only by case keeps the same id in
the engine's eyes. It never writes the DELETED stub and is never refused
as the reverse trap. A topic file that git tracks moves with `git mv`,
so the index follows: through the temporary name for a case-only rename,
in one step otherwise. An untracked file, or one outside a repository,
moves with `os.rename` as before. Everything else is unchanged: the
record, AddTopic in result scripts and Script records, the topics.tsv
row and the links.tsv rows all follow the rename, comparing without
case.

Rejected: a separate `--case-only` flag. The case is detectable from the
two ids, and a flag the caller could forget would bring back the stub
trap. Also rejected: telling the caller to run `git mv` by hand after
the script. Every earlier rename went through the script so that no
step is manual (185).

Consequences: `scripts/rename_topic.py#move_file` and `#git_tracked`.
Three tests in `tests/test_rename_topic.py`: a case-only rename moves the
record, the file, AddTopic and the manifest without a stub; inside a
git repository with `core.ignorecase` the index takes the new spelling
(the test fails with a plain rename); the registry row follows. The git
test clears every GIT_* variable, since inside the pre-commit hook git
exports GIT_INDEX_FILE and the temporary repository would write the
outer index.

## TOOL-0358. `original/`, `just unpack` and `just check` are retired (2026-10-19)

Context: `original/` and `just unpack` are retired; `src/` is
the only source. `original/` held the three upstream plugins (`Espanol -
Morrowind.esp`, `Espanol - Tribunal.esp`, `Espanol - Bloodmoon.esp`).
Two justfile recipes read them. `just unpack` rebuilt `src/` from them and
would have wiped every edit. `just check` diffed `out/` against them with
tes3cmd. After thousands of edits that diff is all noise, and nothing
calls it. No script or test reads `original/`. The `unpack` subcommand of
`scripts/ini_text.py` and the "unpacked plugin directories" help strings
are a different thing: they turn an INI into JSON, or name `src/`.

Decision: `git rm -r original/`; the justfile loses `unpack`, `check` and
the `tes3cmd` variable only `check` used. README drops them from the
layout, workflow and dependency notes and says git history keeps the
upstream plugins (last in fc08b69d). TODO's licence item names the
upstream plugins without a path. The `scripts/rename_topic.py` docstring
says `split.py split` instead of "a fresh unpack".

Rejected: (1) Keeping `original/` read-only as a reference. DEC-0348(2)
keeps nothing of upstream alive, and a tracked copy invites a tool
to read it again. (2) Moving the plugins to another tracked path, for the
same reason. (3) Keeping `just check` against the plugins in git history.
Parity is now checked against the GOG masters
(`scripts/check_esm_reverts.py`, `scripts/check_cell_stubs.py`), not
against upstream.

Consequences: `src/` cannot be regenerated from anything; git history is
the only way back to the upstream plugins (`git show
fc08b69d:"original/Espanol - Morrowind.esp"`). tes3cmd is an optional
tool for ad hoc inspection only.

## TOOL-0362. `just ctx` glosses FactionRankDifference in the engine's order (2026-10-20)

Context: `scripts/ctx.py#GLOSS` printed FactionRankDifference as
"speaker rank minus player rank". In the voice review (DEC-0359) the
verifier checked Hello 3375291193212815445 ("Your bidding, sir?",
FactionRankDifference > 1) against OpenMW. There
(references/openmw f4bec414,
apps/openmw/mwdialogue/filter.cpp#Function_FactionRankDifference) the
function returns the player's rank in the speaker's faction minus the
speaker's rank. The gloss had it backwards, so "> 1" read as a speaker
who outranks the player, when the player outranks the speaker. A writer
choosing between an order and a request ("¿Qué ordenas?") would be
misled.

Decision: the gloss reads "player rank minus speaker rank". A comment
points at the engine function and does not restate it.

Rejected: printing the raw function name with no gloss. The name hides
the order, which is the whole question.

Consequences: commit 20bfd80f, RUN-A237. tests/test_ctx_filters.py
pins the printed line; 607 tests. Batch items built before the fix carry
the old gloss in `context.filters`. This matters only to batches
extracted before 2026-10-20.

## TOOL-0366. Players paste the release's cfg lines; the folder is a data directory (2026-10-20)

Amends TOOL-0137.

Context: entry TOOL-0137 shipped `release/tes3-es/openmw.cfg` and had players
chain it with one line, `config="/ruta/a/tes3-es"`. The 0.0.1 release
check found the cost. OpenMW makes the last config directory in the chain
the user config directory
(`components/files/configurationmanager.cpp#ConfigurationManager::getUserConfigPath`
returns `mActiveConfigPaths.back()`; references/openmw commit
f4bec41444214a7903bebd178389ca22ca13f646). So settings.cfg, input_v3.xml
(keybindings), the launcher's saved state, Lua storage and the logs would
all be written into our folder. Replacing the folder on upgrade would
delete them.

Decision (owner 2026-10-20): `just release` ships no file named
`openmw.cfg`. It ships `pegar-en-openmw.cfg`, a block between the marker
comments `# --- tes3-es: inicio ---` and `# --- tes3-es: fin ---`: `data=`
with a placeholder path, the three `content=` lines in load order, and the
`fallback=` lines from `scripts/fallback.py`. It also ships `LEEME.txt`,
kept in `dist/LEEME.txt`: what the release is, the steps (unzip, open
openmw.cfg, paste at the end, set the full path in `data=`, keep the
`content=` order after the masters), the language option for the l10n
strings, upgrade and uninstall. Pasting at the end puts the block after
the game's `data=` and master `content=` lines. It also overrides any
English `fallback=` line already in the file: `Fallback::validate`
(`components/fallback/validate.cpp`) writes each token into the map in
order, so a repeated key keeps the last value. The release folder is now a
plain data directory, so `data="."` became an absolute placeholder; a
relative path would resolve against the player's own config directory.

Rejected: (1) Keeping `config=` and telling players to move their settings.
It loses their data on every upgrade unless they remember. (2) `replace=`
or a `user-data=` line in the shipped cfg. Both change where OpenMW keeps
the player's files, which is not a translation's business. (3) Shipping a
complete openmw.cfg to copy over the player's own. It clobbers their other
data dirs and mods.

Consequences: installing takes a paste and a path edit instead of one
line, and the `fallback=` text now lives in the player's own openmw.cfg.
Replacing the folder therefore updates the plugins and assets but not that
text; when `pegar-en-openmw.cfg` changes, the player must replace the
pasted block (LEEME says so). Nothing in the folder is written by OpenMW,
so an upgrade is safe. README "OpenMW setup" Players rewritten; the
development setup already used plain `data=` lines and is unchanged. The
STATUS locale note no longer assumes a chained folder. LEEME names OpenMW 0.51, the version
references/openmw holds, as the minimum. Still not verified on a real
OpenMW install.

## TOOL-0367. A root VERSION file; the release ships loose files, not the BSA (2026-10-20)

Context: the 0.0.1 release check found two open points. The version lived
nowhere: `just release` always wrote `release/tes3-es.zip`, and nothing in
the folder said which build a tester had. And `just build` makes
`out/tes3-es.bsa` (entry TOOL-0210) while the release copies loose files, with
nothing recording which one players get or why.

Decision: (1) The owner chose the VERSION file on 2026-10-20. The version is the root file `VERSION`
(`0.0.1`). The justfile reads it as
`version := trim(read(justfile_directory() / "VERSION"))`. `just release`
removes `release/tes3-es` and every `release/tes3-es*.zip`, stamps the
version into `LEEME.txt` (the `@VERSION@` placeholder in `dist/LEEME.txt`)
and the comment of `pegar-en-openmw.cfg`, copies `VERSION` into the
folder, and writes `release/tes3-es-<version>.zip`. The folder inside the
zip stays `tes3-es`, so the `data=` path a tester set survives an upgrade.
README Workflow says where the version lives. (2) Settled by the engine's load order, not a taste call: The OpenMW release
ships loose files. OpenMW registers every BSA first and every data
directory after it, and the last one registered wins
(`components/vfs/registerarchives.cpp#VFS::registerArchives`, references/openmw
commit f4bec41444214a7903bebd178389ca22ca13f646). So any loose file in a
data directory overrides the same path in any BSA, and a loose folder
needs no `fallback-archive=` line for the player to add. The BSA stays
for the custom engine of entry TOOL-0210 and is not shipped.

Rejected: (1) The version only in a git tag. A tester's folder would
still not say what it is, and a build from a dirty tree would carry the
last tag. (2) The version in the folder name (`tes3-es-0.0.1/`). Every
upgrade would change the `data=` path the tester pasted. (3) Shipping the
BSA to OpenMW players. It needs one more cfg line (`fallback-archive=`),
and since loose files already override every BSA, the archive buys
nothing in OpenMW.

Consequences: a release starts with a `VERSION` bump. `release/` holds one
zip at a time. `nix develop` now provides git, rsync and zip, which
`just bsa` and `just release` call; `nix develop --ignore-environment -c
just release` succeeds.

## TOOL-0368. DIGEST.md states the live rules, and `just digest` keeps it whole (2026-10-20)

Context: DECISIONS.md and TOOLING.md hold 367 entries in one numbering
sequence, append-only, newest last. A rule's current form is often spread
over several entries (an amendment, a correction, a later ruling that
supersedes part of an earlier one), so an agent had to read both logs to
learn which rules still stand. The owner asked for a short, current digest
that agents read before the logs.

Decision: (1) The owner chose a digest on 2026-10-20. `DIGEST.md` states
the live rules by topic (scope, process, terms, register, names,
topics-links, dialogue, voice, books, journal, ui-l10n, cells,
build-tooling, checks, release), one or two plain sentences per line, each
ending with the entries it comes from: `D<N>` for DECISIONS, `T<N>` for
TOOLING, one number per cite, no ranges. Duplicates are merged into one
line citing all their entries; where two entries conflict, the later one
wins. Forms already in `terms/` are cited by term id or left to `just
term`. Entries with no live rule (superseded, finished runs, removed
tools) are listed under "History only". The logs stay as they are and are
opened only for the why. (2) Upkeep: a new entry adds or updates its
digest line in the same commit, and an entry that supersedes another
moves the old one to "History only" (AGENTS.md). (3)
`scripts/digest_check.py` (`just digest`) reads every `## N.` heading of
both logs and every `D<N>`/`T<N>` token of DIGEST.md, and reports
`missing` (an entry with no cite of its prefix; a number that heads an
entry in both logs needs both) and `unknown` (a cite that names no entry).
Both must be 0. It is `digest` in `scripts/pass6/checks.py#COMMANDS`,
selected in `--staged` mode when DECISIONS.md, TOOLING.md or DIGEST.md is
staged, and the three files are part of the receipt basis.

Rejected: (1) Rewriting GUIDELINES.md or the logs into a current form. The
logs are append-only by rule, and GUIDELINES.md holds style conventions
written for writers, not the tooling rules. (2) Ranges in cites ("D91-D99").
Both logs share one sequence, so a range spans numbers of the other file
and would hide a missing entry; one cite per entry fails closed. (3) A
check of each line's wording against its entries. No script can judge it;
the merge was spot-checked by hand (20 sampled lines read against their
entries).

Consequences: AGENTS.md reads STATUS, ROADMAP, GUIDELINES, DIGEST, README
in that order; README names DIGEST.md and `just digest`.
`tests/test_digest_check.py` and three tests in `tests/test_checks.py`.
`.githooks/pre-commit` counts DECISIONS.md, TOOLING.md and DIGEST.md as
checked paths, so a commit that touches only the logs or the digest runs
`digest` too; other `*.md` commits still skip the check set.

## TOOL-0369. The layer-first layout: every layer under `layers/<id>/`, one owner of paths, no tracked scratch (2026-10-20)

Context: the translation was one tree of kind-first roots (`src/`, `data/`,
`ini/`, `terms/<layer>/`, `linkmap/`, `tables/`, `voice/`, `dist/`, keep
files at the root), and every script, recipe, check and doc spelled those
paths itself. A second layer, such as a mod translated on top of core,
would have had to be spread over a dozen roots. Each tool also needed its
own rule for which file belonged to which layer. The layer declaration
lived inside the term store (TOOL-0080). Paths were spelled in 129 live
files. Separately, 242 files that log entries and run rows rely on sat in
`scratch/`, the folder the project also treats as throwaway (TOOL-0190,
TOOL-0191). The plan is docs/plans/impl/261020-0900-layer-first-layout.md; the
owner answered its questions on 2026-10-20.

Decision: (1) Layer first. `layers/<id>/layer.toml` is a layer's only
declaration: id, parent (`""` for the root), version, release name, its
English masters, and its plugins with the master each translates, in load
order. Everything the layer owns lives under `layers/<id>/`: `plugins/`,
`ini/`, `assets/`, `terms/`, `topics.tsv`, `links.tsv`, `keep/`, `tables/`,
`voice/` and `dist/`. Its reports go to `tmp/<id>/` and its build to
`out/<id>/`; the English dumps stay shared in `tmp/en/`. (2) One owner.
`tools/layout.py` parses every declaration once, checks the ancestry, and
answers every path question, the docs included. No other file spells a
layer path (`tests/test_layout_paths.py`). A child layer reads its
parent's inherited parts (the word lists) as a union and has its own
own-parts (keep files, registry, manifest, tables keyed by record).
(3) Tools are one package, `tools/`, with a subpackage per concern (tree,
terms, links, checks, edit, build, runs, voice), run as
`python3 -m tools.<concern>.<module>`. (4) Recipes take a layer, the root
layer when left out: `just build`, `just check` (the check set, run by
`tools/checks/runner.py`), `just release`, and the rest. The hook only
relays the runner's decision on the staged paths. (5) `spell-allow.txt`
holds words only. Its record skips moved to the layer's own
`keep/spell-skip.txt`, and a record row in a word list is an error.
(6) Docs. DECISIONS, TOOLING, DIGEST, GUIDELINES and ROADMAP are in
`docs/`. Briefs a pass runs against are in `docs/briefs/` and are
committed before a run (`just run prepare` refuses an untracked brief).
Designs and plans are in `docs/plans/`. Files a log entry or run row
relies on are in `docs/evidence/<entry>/`, filed under the oldest
DECISIONS or TOOLING entry citing them, else the oldest run row. git
tracks nothing under `scratch/`. (7) The doc-path gate
(`tools/checks/doc_paths.py`, `just doc-paths`, `doc-paths` in the check
set) fails when a live doc cites a repository path git does not track. A
live doc is every tracked `*.md` except: the log entries up to and
including this one, the run-log archive, `docs/evidence/`, each layer's
plugins and frozen term ledger, and a finished plan (one whose
"## Commit progress" has no open box). A cite of a retired path in a live
doc is rewritten to the live path, or to words and the entry that retired
it. (8) History stays as written: older entries keep their old paths, and
the table below maps them. No tool resolves an old path.

Rejected: (1) Kind-first with a layer level (`src/<layer>/`,
`terms/<layer>/`, ...). A layer would stay spread across a dozen roots,
and every tool would still need a per-kind rule. (2) A shared top-level
language directory. Core's own inherited files cover it. (3) Keeping
`linkmap/` as one folder of code, data and tests (TOOL-0301 had it so).
The data is per layer and the code is shared. (4) Letting old log paths
pass the gate through this table. Old entries also cite files that were
never tracked or were deleted long ago, so the gate would need an
allowlist that grows forever. (5) A pure `git mv` commit followed by a
fix-up. It breaks "every commit green", and git follows exact renames in
a mixed commit anyway. (6) A root `VERSION` beside the layer's version.
Two owners of one number drift. (7) A resolver for old paths in the
tools. It would keep two path vocabularies alive.

Consequences: eight commits (C1-C8 of the plan), each with the full check
set, the unit tests, linkmap 0 problems and learnable 2032 ok. Each
built `.esp`, the BSA and every release file are byte-identical to the
build before the move. The developer's openmw.cfg `data=` lines change
to `layers/core/assets` and `out/core` (README). The old `tmp/` and `out/`
caches are no longer read. Old -> new paths, in the order of the plan's
inventory:

| old | new |
|---|---|
| `src/<plugin>/` | `layers/core/plugins/<plugin>/` |
| `data/` (Bookart, Textures, Sound, l10n, Morrowind.ini) | `layers/core/assets/` |
| `ini/Morrowind.json` | `layers/core/ini/Morrowind.json` |
| `terms/core/collection.json` (its id, parent, en and es keys to `layer.toml`) | `layers/core/terms/collection.json` |
| `terms/legacy/*`, `terms/migration-report.{json,md}` | `layers/core/terms/legacy/` |
| `terms/decisions.md` | `layers/core/terms/decisions.md` |
| `topics.tsv` | `layers/core/topics.tsv` |
| `linkmap/links.tsv` | `layers/core/links.tsv` |
| `linkmap/linkmap.py` | `tools/links/linkmap.py` |
| `linkmap/tests/*` | `tests/` |
| `linkmap/README.md` | `docs/links.md` |
| `linkmap/ORCHESTRATOR-todo.md` | `docs/evidence/324/ORCHESTRATOR-todo.md` |
| root `*-keep.tsv`, `ratchet.tsv`, `spell-allow.txt`, `spell-nofix.txt`, `variety-keep.txt`, `variety-lexicon.tsv`, `twins-sex-words.tsv` | `layers/core/keep/` |
| the `id:` rows of `spell-allow.txt` | `layers/core/keep/spell-skip.txt` |
| `tables/*.tsv` | `layers/core/tables/` |
| `tables/README.md` | `docs/tables.md` |
| `voice/voices.json`, `voice/provenance.json` | `layers/core/voice/` |
| `docs/voice-progress.svg` | `layers/core/voice/progress.svg` |
| `dist/LEEME.txt` | `layers/core/dist/LEEME.txt` |
| `VERSION` | `version` in `layers/core/layer.toml` |
| `scripts/<module>.py`, `scripts/pass6/*`, `scripts/voice_ui/*` | `tools/<concern>/` (`scripts/pass6/checks.py` is `tools/checks/runner.py`; `scripts/pass6/checks.sh` stays one release as an alias) |
| `out/` | `out/core/` |
| `tmp/aligned*.tsv` and the reports | `tmp/core/` |
| `DECISIONS.md`, `TOOLING.md`, `DIGEST.md`, `GUIDELINES.md`, `ROADMAP.md` | `docs/` |
| `docs/rank-words.md` | `docs/briefs/rank-words.md` |
| `scratch/20260904-variety-brief.md` | `docs/briefs/20260904-variety-brief.md` |
| `scratch/20261016-links-brief-paragraph.md` | `docs/briefs/20261016-links-brief-paragraph.md` |
| `scratch/20260904-prose-brief.md` | `docs/briefs/20260904-prose-brief.md` |
| `scratch/20260909-books-brief.md` | `docs/briefs/20260909-books-brief.md` |
| `scratch/20260924-books-brief-addendum.md` | `docs/briefs/20260924-books-brief-addendum.md` |
| `scratch/20260924-books-brief-combined.md` | `docs/briefs/20260924-books-brief-combined.md` |
| `scratch/20261019-titles/brief.md` | `docs/briefs/20261019-titles-brief.md` |
| `scratch/20261015-player-sex-split-design.md` | `docs/plans/20261015-player-sex-split-design.md` |
| `scratch/20261019-eval/drift/plan.md` | `docs/plans/20261019-eval-drift-plan.md` |
| `scratch/20260911-pass7/` | `docs/evidence/A256/20260911-pass7/` |
| `scratch/20260923-audit-parts/` | `docs/evidence/232/20260923-audit-parts/` |
| `scratch/20260923-review-r22/` | `docs/evidence/259/20260923-review-r22/` |
| `scratch/20260923-review-r26/` | `docs/evidence/274/20260923-review-r26/` |
| `scratch/20260924-writer24/` | `docs/evidence/277/20260924-writer24/` |
| `scratch/20260924-writer25/` | `docs/evidence/279/20260924-writer25/` |
| `scratch/20260924-writer26/` | `docs/evidence/A153/20260924-writer26/` |
| `scratch/20261016-meaning-audit-2/` | `docs/evidence/339/20261016-meaning-audit-2/` |
| `scratch/20261016-smoke/` | `docs/evidence/243/20261016-smoke/` |
| `scratch/20261019-eval/` | `docs/evidence/346/20261019-eval/` |
| `scratch/20261019-retire-original/` | `docs/evidence/A231/20261019-retire-original/` |
| `scratch/20261019-review/` | `docs/evidence/359/20261019-review/` |
| `scratch/20261019-titles/` | `docs/evidence/356/20261019-titles/` |
| `scratch/20261019-upstream/` | `docs/evidence/348/20261019-upstream/` |
| `scratch/` archive/20260904-majority-sweep.md | `docs/evidence/28/` (same names) |
| `scratch/` archive/20260904-dialogue-disputes.md | `docs/evidence/41/` (same names) |
| `scratch/` archive/20260904-book-disputes.md | `docs/evidence/42/` (same names) |
| `scratch/` archive/20260904-duplicate-ids.md | `docs/evidence/45/` (same names) |
| `scratch/` archive/20260904-leismo-check.tsv, archive/20260904-leismo.md | `docs/evidence/47/` (same names) |
| `scratch/` archive/20260904-batching.md | `docs/evidence/48/` (same names) |
| `scratch/` archive/20260904-calques-books.md, archive/20260904-calques-dialogue.md, archive/20260904-dialogue-case.md | `docs/evidence/49/` (same names) |
| `scratch/` archive/20260904-prose-disputes.md | `docs/evidence/51/` (same names) |
| `scratch/` archive/20260908-run30-adjudication.md | `docs/evidence/83/` (same names) |
| `scratch/` archive/20260908-run31-review.md | `docs/evidence/86/` (same names) |
| `scratch/` archive/20260908-run32-review.md | `docs/evidence/90/` (same names) |
| `scratch/` archive/20260908-run33-review.md | `docs/evidence/91/` (same names) |
| `scratch/` archive/20260908-run36-review.md | `docs/evidence/97/` (same names) |
| `scratch/` archive/20260908-run37-review.md | `docs/evidence/99/` (same names) |
| `scratch/` archive/20260908-run38-review.md | `docs/evidence/103/` (same names) |
| `scratch/` archive/20260908-run41-review.md | `docs/evidence/107/` (same names) |
| `scratch/` archive/20260908-run42-review.md | `docs/evidence/108/` (same names) |
| `scratch/` archive/20260908-run43-review.md | `docs/evidence/109/` (same names) |
| `scratch/` archive/20260908-missing-topic-links-review.md | `docs/evidence/113/` (same names) |
| `scratch/` archive/20260908-run44-review.md | `docs/evidence/117/` (same names) |
| `scratch/` archive/20260908-topic-pairing-review.md | `docs/evidence/118/` (same names) |
| `scratch/` archive/20260908-cell-pairing-review.md | `docs/evidence/120/` (same names) |
| `scratch/` archive/20260908-cell-pairing-context-review.md | `docs/evidence/122/` (same names) |
| `scratch/` archive/20260909-reviewed-pairing-replay.md | `docs/evidence/124/` (same names) |
| `scratch/` archive/20260909-run45-review.md | `docs/evidence/125/` (same names) |
| `scratch/` archive/20260909-run46-review.md | `docs/evidence/126/` (same names) |
| `scratch/` archive/20260909-run47-review.md | `docs/evidence/127/` (same names) |
| `scratch/` archive/20260909-opening-brief.md | `docs/evidence/135/` (same names) |
| `scratch/` archive/20260909-ini-brief.md | `docs/evidence/139/` (same names) |
| `scratch/` archive/20260909-l10n-term-table.md | `docs/evidence/145/` (same names) |
| `scratch/` archive/20260909-links-brief.md | `docs/evidence/150/` (same names) |
| `scratch/` archive/20260909-spells-brief.md | `docs/evidence/152/` (same names) |
| `scratch/` archive/20260910-creatures-brief.md | `docs/evidence/154/` (same names) |
| `scratch/` archive/20260910-npcs-brief.md | `docs/evidence/155/` (same names) |
| `scratch/` archive/20260910-items-brief.md | `docs/evidence/156/` (same names) |
| `scratch/` archive/20260910-books-brief.md | `docs/evidence/157/` (same names) |
| `scratch/` archive/20260910-sermons-brief.md | `docs/evidence/158/` (same names) |
| `scratch/` archive/20260910-held-rows-brief.md | `docs/evidence/161/` (same names) |
| `scratch/` archive/20260910-topic-triage-brief.md | `docs/evidence/163/` (same names) |
| `scratch/` archive/20260910-voice-ui-spec.md | `docs/evidence/169/` (same names) |
| `scratch/` archive/20260910-graph-brief.md | `docs/evidence/173/` (same names) |
| `scratch/` archive/20260911-cells-report.md | `docs/evidence/187/` (same names) |
| `scratch/` 20260911-book-notes-triage.md, archive/20260904-book-oneoffs.md | `docs/evidence/188/` (same names) |
| `scratch/` README.md, archive/20260903-case-inventory.md, archive/20260903-glossary-report.md, archive/20260903-project-status.md, archive/20260903-untranslated-inventory.md, archive/20260903-yurta-fixes.tsv, archive/20260904-case-dryrun.md, archive/20260904-register-draft.md, archive/20260904-term-decisions.md, archive/20260904-variety-inventory.md | `docs/evidence/191/` (same names) |
| `scratch/` archive/20260911-cq-fold-replay.py | `docs/evidence/202/` (same names) |
| `scratch/` archive/20260911-journal-flags-review.md | `docs/evidence/208/` (same names) |
| `scratch/` 2026-09-23-cleanup-audit.md | `docs/evidence/215/` (same names) |
| `scratch/` 20260923-topic-recount.md | `docs/evidence/231/` (same names) |
| `scratch/` 20260923-t47-resolve.py | `docs/evidence/235/` (same names) |
| `scratch/` 20260923-t48-parity.py, 20260923-t48-renames.tsv | `docs/evidence/236/` (same names) |
| `scratch/` 20260923-t51-removed-rows.tsv | `docs/evidence/238/` (same names) |
| `scratch/` 20260923-t52-parity.py, 20260923-t52-renames.tsv, 20260923-t52-unoverridden.py | `docs/evidence/239/` (same names) |
| `scratch/` 20260923-t58-candidates.py, 20260923-t58-gender-research.md | `docs/evidence/243/` (same names) |
| `scratch/` 20260923-writer13-t3-renames.tsv | `docs/evidence/246/` (same names) |
| `scratch/` 20260923-writer15-parity-count.py | `docs/evidence/251/` (same names) |
| `scratch/` 20260923-writer17-parity-count.py | `docs/evidence/254/` (same names) |
| `scratch/` 20260923-writer18-parity-count.py | `docs/evidence/257/` (same names) |
| `scratch/` 20260923-writer19-targets.py, 20260923-writer19-twins0.tsv | `docs/evidence/258/` (same names) |
| `scratch/` 20260923-writer19-speakerless.py | `docs/evidence/261/` (same names) |
| `scratch/` 20260923-writer20-apply.py, 20260923-writer20-speakerless-filters.txt | `docs/evidence/262/` (same names) |
| `scratch/` 20260923-writer20-variety-fix.py | `docs/evidence/263/` (same names) |
| `scratch/` 20260923-writer21-order.py, 20260923-writer21-split-business.txt, 20260923-writer21-split-hire.txt, 20260923-writer21-split-lore.txt, 20260923-writer21-split-trade.txt, 20260923-writer21-splits.py | `docs/evidence/266/` (same names) |
| `scratch/` 20261016-exception-audit.md | `docs/evidence/330/` (same names) |
| `scratch/` 20261016-d331-refs.patch, 20261016-spell-allow-audit.md | `docs/evidence/331/` (same names) |
| `scratch/` 20261016-name-drift-audit.md | `docs/evidence/333/` (same names) |
| `scratch/` 20261016-d335-refs.patch, 20261016-english-names-audit.md | `docs/evidence/335/` (same names) |
| `scratch/` 20261016-meaning-audit.md | `docs/evidence/336/` (same names) |
| `scratch/` 20261016-d337-notes.md, 20261016-lessons-review-01-12.md, 20261016-lessons-rulings.md | `docs/evidence/337/` (same names) |
| `scratch/` 20261016-protected-review-a.md, 20261016-protected-review-b.md | `docs/evidence/338/` (same names) |
| `scratch/` 20261016-meaning-audit-2.md | `docs/evidence/339/` (same names) |
| `scratch/` 20261016-sample-audit.md, 20261016-short-books-audit.md | `docs/evidence/340/` (same names) |
| `scratch/` 20261016-voice-full-read.md, 20261016-voice-sample-audit.md | `docs/evidence/341/` (same names) |
| `scratch/` 20261016-minor-sweep.md | `docs/evidence/342/` (same names) |
| `scratch/` 20261016-keepfiles-delete-pending.md | `docs/evidence/344/` (same names) |
| `scratch/` 20260923-writer15-tooling.md | `docs/evidence/A106/` (same names) |
| `scratch/` 20260923-writer16-tooling.md | `docs/evidence/A111/` (same names) |
| `scratch/` 20260923-writer17-tooling.md | `docs/evidence/A112/` (same names) |
| `scratch/` 20260923-writer18-tooling.md | `docs/evidence/A119/` (same names) |
| `scratch/` 20260923-writer19-apply.py | `docs/evidence/A123/` (same names) |
| `scratch/` 20260923-writer19-drafts.md | `docs/evidence/A126/` (same names) |
| `scratch/` 20260923-writer20-drafts.md | `docs/evidence/A127/` (same names) |
| `scratch/` 20260923-writer21-drafts.md, 20260923-writer21-order-after.txt | `docs/evidence/A134/` (same names) |
| `scratch/` 20260923-writer21-order-lore.txt | `docs/evidence/A136/` (same names) |
| `scratch/` 20260923-writer22-trials-applied.txt, 20260923-writer22-trials.py | `docs/evidence/A138/` (same names) |
| `scratch/` 20260923-writer23-pinta.py | `docs/evidence/A140/` (same names) |
| `scratch/` 20260923-writer23-drafts.md | `docs/evidence/A142/` (same names) |
| `scratch/` 20260924-writer24-drafts.md | `docs/evidence/A143/` (same names) |
| `scratch/` 20260924-writer25-drafts.md | `docs/evidence/A150/` (same names) |
| `scratch/` 20260924-writer26-drafts.md | `docs/evidence/A153/` (same names) |
| `scratch/` 20260924-writer27-drafts.md | `docs/evidence/A157/` (same names) |
| `scratch/` 20261015-tooling-drafts.md | `docs/evidence/A164/` (same names) |
| `scratch/` 20261016-tooling-drafts.md | `docs/evidence/A170/` (same names) |
| `scratch/` 20261016-d330.md | `docs/evidence/A177/` (same names) |
| `scratch/` 20261016-d331.md | `docs/evidence/A179/` (same names) |
| `scratch/` 20261016-d333.md | `docs/evidence/A180/` (same names) |
| `scratch/` 20261016-d335.md | `docs/evidence/A184/` (same names) |
| `scratch/` 20261016-d336.md | `docs/evidence/A186/` (same names) |
| `scratch/` 20261016-lessons-review-13-24.md | `docs/evidence/A189/` (same names) |
| `scratch/` 20261016-lessons-review-25-36.md | `docs/evidence/A190/` (same names) |
| `scratch/` 20261019-cleanup-audit.md | `docs/evidence/A207/` (same names) |
| `scratch/` 20260923-t53-hawkmoth-prose.py | `docs/evidence/A80/` (same names) |
| `scratch/` 20260923-writer10-overrides.py, 20260923-writer10-tooling.md | `docs/evidence/A82/` (same names) |
| `scratch/` 20260923-t56a-renames.tsv | `docs/evidence/A84/` (same names) |
| `scratch/` 20260923-t56b-renames.tsv | `docs/evidence/A85/` (same names) |
| `scratch/` 20260923-writer11-tooling.md | `docs/evidence/A86/` (same names) |
| `scratch/` 20260923-writer12-t26.tsv | `docs/evidence/A90/` (same names) |
| `scratch/` 20260923-writer12-t9.tsv | `docs/evidence/A91/` (same names) |
| `scratch/` 20260923-writer12-t10.tsv | `docs/evidence/A92/` (same names) |
| `scratch/` 20260923-writer12-t35-fixes.tsv | `docs/evidence/A94/` (same names) |
| `scratch/` 20260923-writer12-t3.tsv | `docs/evidence/A95/` (same names) |
| `scratch/` 20260923-writer13-tooling.md | `docs/evidence/A97/` (same names) |
| `scratch/` 20260923-writer13-decisions.md | `docs/evidence/A99/` (same names) |
| `scratch/` 20260924-b03-drafts.md | `docs/evidence/B03/` (same names) |
| `scratch/` archive/20260911-prefix-link-triage.md | `docs/evidence/E06/` (same names) |
| `scratch/` archive/20260911-killing-report.md | `docs/evidence/K01/` (same names) |
| `scratch/` archive/20260909-l10n-brief.md | `docs/evidence/ui-l10n-tools/` (same names) |

## TOOL-0370. The Spanish plugins are named "<master> (es)" (2026-10-20)

Context: the plugins were `Espanol - Morrowind.esp`, `Espanol - Tribunal.esp`
and `Espanol - Bloodmoon.esp`, an unaccented "Español" that reads as a
misspelling. A second layer (a mod translated on top of core) needs a name
rule that works for any original, whatever its style. 0.0.1 testers'
saves already name the old files, so a rename had to come before any
public release.

Decision (owner 2026-10-20): (1) Every Spanish plugin is the English
plugin's stem plus " (es)", with a space before the parenthesis:
`Morrowind (es).esp`, `Tribunal (es).esp`, `Bloodmoon (es).esp`. The suffix
is fixed for every layer, so stripping " (es)" gives the master. (2) A
`.cel`, `.top` or `.mrk` companion takes the same stem, because OpenMW
loads each by its content file's stem
(`components/translation/translation.cpp#Storage::loadTranslationData`,
references/openmw commit f4bec41444214a7903bebd178389ca22ca13f646). None is
tracked yet, so this part is a rule, not a change. (3) The plugin
directories under `layers/core/plugins/` carry the same names, and
`layers/core/layer.toml` declares them; every tool derives the file name
from that declaration. (4) The layer version goes to 0.0.2: the files in
the release change name, so 0.0.1 is not reused.

The engine reads the name verbatim. OpenMW declares `content` as a list of
plain strings (`apps/openmw/options.cpp`), and its config parser takes the
trimmed text after the first `=` as the value
(`components/files/configfileparser.cpp#common_config_file_iterator::get`).
The launcher reads `content` without the quote handling it gives path keys
such as `data` (`components/config/gamesettings.cpp#Config::GameSettings::readFile`).
So `content=Morrowind (es).esp` names that file, and the release must
write it unquoted, as it does.

Rejected: (1) "Español", accented. The name would depend on NFC or NFD
and on legacy encodings in other tools. (2) Uppercase "ES". It is Spain's
country code, and the translation is neutral Latin American Spanish. (3)
Matching each mod's own style (spaces, underscores). The name could no
longer be reversed to its master by one rule.

Consequences: the built `.esp` files and `out/core/tes3-es.bsa` are
byte-identical to the build before the rename. No Spanish plugin lists
another as a master, and a TES3 header does not store its own file name.
Besides the plugin file names, the release differs only in the three
`content=` lines and the version stamp in `pegar-en-openmw.cfg`,
`LEEME.txt` and `VERSION`.
`tools/checks/doc_paths.py#clean` no longer strips a closing ")" from a
code span, which had made a cited plugin folder read as untracked. The
notes in `layers/core/links.tsv` keep their old `src/` paths as history,
as TOOL-0369 left them. The Step 0 smoke test files in
`docs/evidence/243/20261016-smoke/` keep the old names: run against this
build, its `.top` must be copied as `Morrowind (es).top`, and its
`content=` lines use the new names.

## TOOL-0374. The release ships its own default font, TES3ES Cards (2026-10-20)

Context: in the smoke test of 2026-10-20 a greeting showed "Quieres una
pequeña sugerencia?": "¿", "¡" and "Ñ" were invisible. The English GOTY
bitmap font `magic_cards_regular.fnt` has empty slots for them, and OpenMW
reads every bitmap font as CP437
(`components/fontloader/fontloader.cpp#FontLoader::FontLoader`, references/openmw
commit f4bec41444214a7903bebd178389ca22ca13f646, tag openmw-0.51.0), so no
bitmap font can draw capital Á Í Ó Ú, long dashes or curly quotes either.
The plugins hold about 11,000 "¿", 5,100 "¡" and 20 "Ñ". OpenMW picks the
default font from the fallback key `Fonts_Font_0`;
`FontLoader::loadFont` tries `fonts/<name>.fnt`, then
`fonts/<name>.omwfont`, a MyGUI TrueType resource. The last `fallback=`
line wins (`components/fallback/validate.cpp#Fallback::validate`). The
owner tested `fallback=Fonts_Font_0,MysticCards`, OpenMW's bundled
TrueType font, in game on 2026-10-20: "¿Puedo ayudarte en algo?" displays,
and the owner approved the look. MysticCards is SIL OFL 1.1 with the
Reserved Font Names "MysticCards" and "Pelagiad", and it has no "ª" or
"º", which our text uses 21 times (eight Divayth keys such as "637ª llave
de Divayth", a diary's "6ª luna", a contract's "Artículo 1.º").

Decision (owner 2026-10-20): (1) The layer ships a renamed copy of
MysticCards with "ª" and "º" added, rather than rewriting the 21 strings.
`tools/build/font.py` (`just font`, fontTools from the dev shell) reads the
pinned MysticCards files from references/openmw, checked by sha256, and
writes the layer's `font` part and its siblings:
`layers/core/assets/Fonts/TES3ES_Cards.ttf`, `TES3ES_Cards.omwfont` and
`TES3ES_CardsFontLicense.txt`. Each ordinal is the font's own "a" or "o"
scaled to 62% and raised to cap height, over a bar as thick as the scaled
underscore. The .omwfont changes only its `Source` and gains the Codes 170
and 186; MyGUI draws a character only when both the cmap and the Codes
have it. The output is byte-identical on a rerun. (2) The name. The family
is "TES3ES Cards" (PostScript "TES3ES-Cards"), the file stem
`TES3ES_Cards`: plain ASCII with no space for the cfg value, the project
prefix so another mod's font cannot collide in the VFS, and "Cards" to
keep the lineage visible without a reserved name. Every name record is
replaced; the copyright record keeps its credit and adds the change.
(3) The OFL obligations. The licence ships beside the font: a notice
naming the original, what changed and the new name, then the original
licence verbatim with its copyright lines. The font is never sold alone,
and the derivative stays under OFL 1.1. (4) `pegar-en-openmw.cfg` ends its
`fallback=` lines with `fallback=Fonts_Font_0,TES3ES_Cards`, written by
`tools/build/fallback.py --font`; `Fonts_Font_2`, the Daedric scroll font,
is untouched. The release copies `Fonts/`; the BSA does not carry it.
LEEME says why the block changes the font and that the OpenMW import
wizard removes the `fallback=` lines, so the block must be pasted again.
(5) The `glyphs` gate (`tools/checks/glyphs.py`, `just glyphs`, in the
check set, 0 problems): every character of the plugin and ini JSON and the
l10n files must be in the cmap and the Codes, reported with its record id.
Text after `<FONT FACE="Daedric">` up to the next `<FONT` tag is skipped,
since OpenMW draws it with the scroll font
(`FontLoader::getFontForFace`). Space, tab and line breaks are exempt. The
cmap half comes from the layer's `font-coverage` table, which the font
tool writes with the .ttf's sha256, so the gate needs neither fontTools
nor references/ and fails when the table is stale.

Rejected: (1) Dropping "¿" and "¡". The RAE's Diccionario panhispánico de
dudas says the opening marks are required in Spanish and must not be
dropped in imitation of English. (2) Better Dialogue Font. It is derived
from Bethesda's font, and as a bitmap it cannot show Á Í Ó Ú or long
dashes in OpenMW. (3) Patching Bethesda's bitmap font. The same CP437
limit applies, and the font is Bethesda's to license. (4) An .omwfont named
`magic_cards_regular`, so no cfg line is needed. It is never read: the
game's `.fnt` of that name wins in `loadFont`. (5) Rewriting the 21 "ª"
and "º" strings ("637.ª" as "número 637", spelled-out ordinals). The owner
chose to keep the text.

Status: the font, the gate and the release line are in (RUN-A274, 02bc8a9d);
the 0.0.2 zip rebuilt with them holds `Fonts/` and the line. Pending the
owner's in-game check that "637ª", "¿", "¡", "Ñ" and "Á" display (STATUS).

## TOOL-0376. The `typography` gate (2026-10-20)

Context: the release sweep of 2026-10-20 found written rules that no check
enforced, after 15 item names had used "d" for "de" against DEC-0025 and
DEC-0225. Among them were inverted marks with no partner, double spaces, invisible
characters, curly quotes, the English "--", and capitals that the term
magicka.attribute, DEC-0299 and DEC-0378 lower. `lint` folds case and accents, so none of these could
live there.

Decision: `tools/checks/typography.py` (`just typography`) joins the check
set in `tools/checks/runner.py#commands_for` and fails on:
(1) marks: a "¿" or "¡" not closed in the same sentence (DEC-0049, DEC-0074,
DEC-0194); (2) spaces: a double space the field's English lacks; (3) invisible:
soft hyphens, no-break and zero-width spaces; (4) quotes: curly or angle
quotes (DEC-0144, DEC-0313(4)); (5) dashes: "--", except runs of three or more
hyphens (DEC-0375); (6) magicka: "Magicka" capitalized mid-sentence
(term magicka.attribute); (7) honorific: "muthsera", and "serjo" or "kena" with no
name after, capitalized mid-sentence (DEC-0299, DEC-0378).
`layers/core/keep/typography-keep.tsv` excuses a record from one rule with
a reason; a row that excuses nothing is stale and fails, as in the other
keep files. A second guard went into `lint` in the same sweep: a lone "d"
in a name field is a name issue (DEC-0025, DEC-0225).

Rejected: (1) A capital after a comma: 138 hits, nearly all lists and
bynames. (2) The sentence-case fixer as a gate: its proper-noun table is
out of date and would lower 47 names. (3) The books' extra double spaces:
their English puts two spaces after every sentence, and the Spanish splits
more sentences, so the rule compares against the field's English instead of
banning double spaces.

Consequences: l10n files sit in `tools/layout.py#UNCHECKED`, so a commit
that stages only l10n skips this gate and `glyphs` in the hook; `just
check` still runs both.

## TOOL-0380. `typography` gains numbers, gold, months, lord, placeholders and markup (2026-10-20)

Context: the second release sweep of 2026-10-20 (RUN-A289, RUN-A290, RUN-A291, RUN-A292, RUN-A293, RUN-A294, RUN-A295, RUN-A296) took
the written rules TOOL-0376 left unchecked. It found a dropped "3000 de
oro" in a Tribunal choice, "draques" for septims in three lines, two house
ranks written "Lord", and a Blades rank capitalized in prose. Placeholders
and book tags were checked only when a batch was applied, so a direct edit
could drop "%PCName" or a "<BR>" unseen (DEC-0086).

Decision: `tools/checks/typography.py` gains six rules, with exceptions in
the same `typography-keep.tsv`. (1) numbers: a thousands point or comma,
five or more digits with no grouping, or four digits split by a space
(DEC-0217); tags are blanked first, and a year has four digits or
fewer. (2) gold: a digit sum written "monedas/piezas de oro" (DEC-0060);
a sum in words passes. (3) months: a month name in other capitals
than the sMonth GameSettings, only where the field's English names a month
or there is no English, since "lucero del alba" is also a weapon
(DEC-0143). (4) lord: a capital "Lord"/"Lady" mid-sentence after an
article, before a bare Great House name, or in a "Lord-" compound
(DEC-0046, DEC-0298, DEC-0343); a possessive ("mi Lord Dagoth") and the
bynames of `LORD_BYNAMES` pass. (5) placeholders: each field's "%" tokens
match its English in kind and count, ignoring case, as OpenMW matches them
(`components/interpreter/defines.cpp`, references/openmw f4bec41); l10n is
left to `just l10n`. (6) markup: <BR>, <P>, <DIV>, <FONT>, <IMG> and their
closing tags match the English by kind and count. The English of a reused
DialogueInfo id (DEC-0045) is now taken per topic from the aligned
table, which also corrects the `spaces` rule. `tools/edit/batch.py`
imports the placeholder and markup patterns, so a batch apply counts the
same tags and reads placeholders without case.

Rejected: (1) Gating the English-to-Spanish amount pairing; good Spanish
drops units ("otras 5000 de recompensa"). (2) A lower-case "lord" before a
name as an error; house ranks and "mi lord Molag Bal" are lower case by
rule. (3) Gating line breaks; 25 books and GameSettings rewrap on purpose.
(4) A gate for faction ranks in prose; about 30 keep rows for 3 findings.

Consequences: `LORD_BYNAMES` copies two proper-noun rows by hand and must
follow that table. The ten "%faction" Service Refusal lines are keep rows
(DEC-0347(2)).

## TOOL-0381. The l10n files are checked at commit (2026-10-20, amends TOOL-0146 and TOOL-0376)

Context: `tools/layout.py#UNCHECKED` listed the l10n folder, so a commit
that staged only `layers/core/assets/l10n` ran no check: not `typography`
or `glyphs`, which read those strings (TOOL-0376 named the gap), and not
`just l10n` (TOOL-0146), which was not in the check set at all. The
receipt basis hashed only JSON, so an l10n edit did not stale a stored
receipt either.

Decision: the l10n folder leaves UNCHECKED; `Tree.inputs` hashes `.yaml`
as well as `.json`; `l10n` joins `tools/checks/runner.py#commands_for`,
failing on errors and recording warnings; a layer without l10n passes.
It reads the pinned references (`just fetch-references`).

Rejected: a special case in the hook's path classifier for l10n. It would
run the checks but leave the receipt basis blind to the YAML.

## TOOL-0382. `coverage` pairs the Scripts that show text (2026-10-21)

Context: the release scans of 2026-10-20 (`tmp/scans/sample.md`) found
nine English scripts the player meets with no Spanish override, among them
the werewolf cure's message, the Karstaag door refusals and "Read book" on
the Sovngarde book. `coverage` read Scripts as no text, and the aligned
table has no Script rows, so no gate saw them.

Decision: `coverage` treats an English Script that shows the player text
(a MessageBox, Choice or Say literal, read by `tools/tree/literals.py`) as
one more live field (`tools/tree/align.py#script_coverage`). A live
Spanish Script of the same id pairs it; otherwise it is an `en-only` gap.
A dead or debug script is excused by an `en Script <id> *` row in
`coverage-keep.tsv` that says why.

Rejected: adding Script to `align.FIELDS`. Whole script bodies would enter
`aligned.tsv` and every reader of it.

Consequences: pairing is by record, not by literal, so an override that
still carries English literals passes; `spell` and `typography` judge the
wording. The literal reader moved out of `spell.py` into
`tools/tree/literals.py` so align can use it without an import cycle.

## TOOL-0383. `twins` groups script literals by their English (2026-10-21)

Context: the release scans of 2026-10-20 (`tmp/scans/faithfulness.md`)
found identical English Choice and MessageBox strings rendered several
ways: "raise the gold" five ways, "dispuesto" against "ansioso" for
"willing", Wraithguard shortened to "Guardamano". `twin_drift.py` compared
dialogue text only (TOOL-0229).

Decision: `twins` also groups every MessageBox, Choice and Say literal, in
Scripts and in result scripts, by its English string alone, whoever says
it. Each Spanish literal is paired by position, and only when both records
show the same number of literals. The group count is ratcheted at 0
(`ratchet.tsv`, `twins literals`). Only gender agreement is excused on its
own; a group that must differ takes a `literal any <en> <variants> <note>`
row in `twins-keep.tsv`.

Rejected: (1) Grouping per speaker or topic: 110 groups, and it split
infos reused across topics. (2) Exempting barks.

Consequences: the two "Nevermind" rows let records use either wording of
DEC-0339. Records whose Spanish id has no English record (about 300,
regenerated or Spanish-only info ids) or whose literal count differs go
unchecked; pairing them would need align to export the English id it
matched.

## TOOL-0387. The name lint measures pixels in the shipped font (2026-10-21)

Context: DEC-0386 replaces the 38-character name cap with the pixel
width of the narrowest clipping list a record can appear in. A character
count cannot tell "iiii" from "MMMM", and the lint had no font data.

Decision: `tools/checks/name_width.py` sums each name's glyph advances from
a committed table, `layers/core/tables/font-widths.txt`, and compares the
sum, rounded up, with the record's budget. `tools/build/font_widths.py`
generates the table from the shipped TTF the way MyGUI draws it (FreeType's
default load, no kerning, at the GUI font size); the table records the
TTF's sha256, and the check stops with an error if the font changed. The
budget follows the record: its type, whether a weapon has a condition, and
its enchantment's cast type. `glossary.py` reports a name over budget as
`name-shape.width` and refuses one in `fix`. Faction ranks keep their
31-character test; other names have no limit.

Rejected: (1) Measuring at check time with fontTools or FreeType: the
dev shell would need FreeType for every lint, and fontTools reads the
unhinted advances, which run about 2 to 4 % narrower than the autohinted
ones MyGUI draws. (2) A per-type character cap tuned to
the pixel budgets: it still misjudges narrow and wide letters.

Consequences: a font change needs the table regenerated with freetype-py,
which the dev shell lacks, so the regeneration test skips there; the table
test runs everywhere. Budgets assume GUI scale 1.0 and the default font
size; the measurement's margin is about 8 px, which the in-game look
checks.

## TOOL-0389. Tooling for lines split by player sex (2026-10-21)

Context: DEC-0388 splits each line that genders the player into a
stored male line and a female twin, and carries a lost topic link with
`@word#` and a `.top` file. The smoke test of 2026-10-20 proved the engine
side with `Espanol - Morrowind.top` (`docs/evidence/243/20261016-smoke/`).
The tools read raw text, did not know the split's shape, and had no gate
keeping two halves together.

Decision: (1) Placement P2: the male line M keeps its id and gains `PcSex`
equal 0 in a new last filter slot; its twin `<M>F` follows it directly with
the slot set to 1. Vanilla INFO ids are all digits, so the suffix cannot
collide, and tes3conv round-trips it. (2) `layers/core/tables/player-sex-pairs.tsv`
lists the pairs, and the `player-sex` gate
(`tools/checks/player_sex.py`) checks them: the twin in place, the filter
slots, the halves equal but for text and shown literals, the prev/next
chain, no unlisted twin, and a hash per half recorded at acceptance, so an
edit to one half alone fails and names that half. `sync` accepts a
reviewed pair; `split` makes pairs from reviewed text; `draft` proposes a
twin from `player-sex-words.tsv` and never applies it. (3) `align.py` signs
a split male line without its added filter (`align.unsplit`), knowing it by
its twin's id right after it, so the lines paired with their English by
filters stay paired; a twin takes its male line's English (match
`player-sex-copy`). esm-reverts excuses the filter and the twin; dupes,
topic-graph and topic-collisions sign the same way; linkmap shares the
male line's rows with the twin (TOOL-0276); twin-drift groups twins apart.
(4) `layers/core/tables/phrase-forms.tsv` (phrase, topic, note) is written
by `just build` into one `.top` per plugin (cp1252, tab, CRLF), and
`just release` ships it. The `phrase-forms` gate fails a marker outside a
female twin's Topic, Greeting or Persuasion line, a marker with no row, a
row whose topic is not live, a row that cannot be encoded, and an unused
row. (5) `tools/tree/markers.py` is the one marker parser: the link tools
follow `parseHyperText` (an explicit link opens its mapped topic, and the
keyword walk runs only between markers); spell, variety, typography,
glyphs and lint read the shown text; ctx prints the other half and each
explicit link; batch-extract gives a half its `pair`, and batch-apply
refuses a misplaced marker. (6) `voice_stale` skips a twin, which plays its
male line's clip.

Rejected: (1) Gating F against a substitution of M, as the design had it:
DEC-0388(5) makes the substitution a draft only. (2) Stripping every PcSex
filter from signatures: vanilla carries 91, and twins would unpair their
male line. (3) Keying the signature strip from the pair table: the twin id
is enough, and align stays free of the table. (4) A plugin column in
phrase-forms: the engine merges every content file's `.top`, first file
wins, so each plugin carries every row and works alone. (5) The DEC-0274
comparison through `twins-sex-words.tsv`: no word list predicts a
twin's free wording.

Consequences: the check set gains `player-sex` and `phrase-forms`. No line
is split yet, and both tables are empty. The real `.top` name, with
parentheses ("Morrowind (es).top"), is unproven in game until the first
split ships. A player without the `.top` sees marked words as plain text.

## TOOL-0391. The pre-commit hook accepts a commit only on a matching receipt (2026-10-21, supersedes the staged selection)

Context: an edit, `just check`, commit loop cost about 280 CPU seconds,
and about 125 of them were the hook running checks again on content
`just check` had just verified (RUN-A331, RUN-A332, RUN-A333, RUN-A334, RUN-A335, RUN-A336, RUN-A337 measured it). The hook
was also wrong: it chose checks from the staged paths, but every check read
the working tree, so a partly staged commit was judged on content it did
not contain. Running inside the hook, the unit tests inherited git's hook
variables, and a test's `git init` set `core.bare` on the real repository.

Decision (owner 2026-10-21): (1) The hook runs no check.
`tools/checks/runner.py#commit_gate` passes only when the working tree
equals the index, no untracked file sits under a check input, and a
passing full receipt holds the index's tree and the current outside-input
fingerprint, with its basis and logs unchanged. It never falls back to
running checks; it refuses with "run just check core, then commit". (2)
`just check` runs the unit tests and every check, and records the tree a
full `git add` would produce (taken only if the working tree did not move
during the run) and the fingerprint: the MW_DATA path and its masters'
sha256, the resolved python3, just, nix, tes3conv and hunspell, their
versions, and the `references/openmw` HEAD. (3) The tests run git with
every `GIT_*` variable removed and an isolated config
(`tests/fixture_layers.py#isolated_git_env`). (4) `spell` skips `nix
develop` when the shell's hunspell and dictionary are the store paths the
flake pins (`tools/checks/spell_env.py`). (5) Same reports for less work:
an inverted index in `cell_parity.py#pair_cells`, and single loads in
esm-reverts, linkmap-learnable and twins.

Rejected: (1) Removing the hook outright: nothing would tie a commit to a
check. (2) A hook that runs a selected subset again: it repeats the work,
and its selection read the index while the checks read the working tree.
(3) Recording a tree only when the working tree equals the index: the usual
order, check then stage, would be refused every time. (4) A shared process
holding the English corpus: checks that mutate records or key on
`id(record)` would interfere, and a long-lived process can serve stale code.

Consequences: the loop costs about 125 to 145 CPU seconds; the hook about
1. Every commit, docs only included, needs a full `just check` of exactly
that tree, and MW_DATA set at commit time. `kind()` and the staged
selection are gone. A message-only amend passes, since the tree is
unchanged. `just clean` deletes the receipts.

## TOOL-0392. `player_sex_scan` lists the lines to split (2026-10-21)

Context: the split of DEC-0388 runs through the translate-batches
workflow and needs a candidate list a later session can regenerate. The
T58 research script (`docs/evidence/243/`) read paths that no longer exist.

Decision: `tools/checks/player_sex_scan.py` ports the T58 heuristic to the
layer layout and writes `tmp/core/player-sex-candidates.tsv`; `--topics`
narrows it, and `--report` writes the twins' ids in the batch-extract
report shape. Its first columns are what `player_sex draft` reads. It
counts a lost link as a `link` row in `links.tsv` whose topic holds a
gendered word of a hit or of `player-sex-words.tsv`, an upper bound.

Rejected: a tracked candidate table. It shrinks as pairs land, so a copy
would only go stale.

Consequences: on 2026-10-21 it lists 2041 lines in 398 topics (Topic 867,
Greeting 607, Voice 562, Persuasion 5), 366 of them with a possible lost
link. It has no `--skip`; a screened-out line is removed from the tmp
files by hand, and an unwanted pair is removed by hand (the brief's step
9).

## TOOL-0394. The player-sex tools learn from the pilot run (2026-10-21, extends TOOL-0389 and TOOL-0392)

Context: the first workflow run of the split, ps-p1 (RUN-A338, RUN-A339),
undid 7 of its 196 pairs by a hand script. Four were scan hits whose only
gendered word was a faction rank name, kept under DEC-0390(6)
("cuando seas consejero"). One was a line vanilla already gives to one
player sex through a `SameSex` filter and a fixed speaker. Two were nouns
of one gender after an article ("Eres un peligro", "Eres el único
caso"). The orchestrator also passed ids to `sync` on the command line,
and an id naming no row was ignored without a word.

Decision: (1) `tools/checks/player_sex_scan.py#predicate` drops a
copula or first-person hit with no article whose word starts a whole rank
name, read from the Faction records of the layer's ancestry
(`tools/checks/player_sex_scan.py#read_ranks`). A vocative and a predicate with an article still hit:
"eres el archimago" needs the rewording of DEC-0393(4). (2) After an
article, a noun of `tools/checks/player_sex_scan.py#FIXED_NOUNS`, or a
word right before one, does not hit. The list takes STOP's nouns, the
article-led nouns the 2026-10-21 scan showed, and a few more chosen on
grammar alone (ejemplo, estorbo, fracaso, milagro, regalo, tesoro,
insulto, desastre). (3) `tools/checks/player_sex_scan.py#fixed_player_sex`
reads a `SameSex` filter with the
speaker's sex (the speaker_sex condition, or the speaker NPC's FEMALE
flag). A line it gives to a male player is left out; one it gives to a
female player is left out and listed, to be fixed in place. (4)
`tools/checks/player_sex.py#unsplit` is the inverse of
`tools/checks/player_sex.py#split`: it
deletes the twin, drops the male line's last slot through
`tools/tree/align.py#unsplit`, mends the chain and deletes the row. It
takes a male id or its twin's, refuses the whole list on any bad id, and
prints the explicit link forms the deleted twin carried. (5) `sync` and
`unsplit` take `--ids-file`; `sync` refuses an id no row names. (6)
`tools/runs/run_loop.py#finish` counts the chunks and the "unsplit:"
notes in its draft row and writes those ids to
`tmp/runs/<name>.unsplit.txt`. (7) `tools/edit/batch.py#twins_of` shows a
twin by its stored id, so a female twin reads "<M>F", not "<M>f".

Rejected: (1) Dropping every hit whose word is a rank name: "Sí, señor",
"¡Viajero!" and ", hermano." are ranks too, and they address the player.
(2) A feminine-form test through the spelling dictionary: it needs
hunspell inside the scan, and "casa", "libra" and "ría" are words. (3)
Keeping a rank-only line when another word of `player-sex-words.tsv` sits
in it: of the 16 rank-only lines, it kept one true line and one generic
"ningún forastero". (4) Skipping the female-only `SameSex` lines without
a list: their masculine words are real errors.

Consequences: the full scan lists 1792 lines, down from 1842 on the same
tree. The rank rule also drops lines that gender the player through a word
the heuristic misses ("Eres consejero como yo y amigo de Athyn Sarethi",
302023902120415873), so the screening keeps the recall gap of T58. Every
current pair round-trips: `unsplit` of all 199 gives each file its
records from before its split.

## TOOL-0395. The player-sex tools follow the engine's info order (2026-10-21, extends TOOL-0389 and TOOL-0394, corrects TOOL-0394)

Context: preparing the run ps-p2 (RUN-A341) showed three tool gaps.
(1) `player_sex split` took the next record of the file for the male
line's chain partner and set its prev_id to the twin. In Greeting 9 that
record, 688666531463814199, has prev_id 86952829776707818, a Tribunal
line, and `unsplit` did not restore it. TOOL-0394's claim that every
pair round-trips held for its 199 pairs only because none had a neighbour
of that kind: the mechanism was wrong. (2) Tribunal's 159632969214530224
has prev_id 940215053234113895, so the run held that male line out,
fearing the merged order would put the Tribunal line between the halves.
(3) `check_esm_reverts` keyed a plugin's infos by id alone. Bethesda reused
some INFO ids in two topics, so splits in "unirte a la Casa Hlaalu"
(1733911399141146687, 19816109801401511688, 1585629843039518751) read as
drift: the twins had "no English partner", and the other topic's lines
lost their last filter.

OpenMW orders a topic's infos by prev_id alone and ignores next_id
(references/openmw f4bec414,
`components/esm3/infoorder.hpp#InfoOrder::insertInfo`). An info whose id
is already held at the same prev_id is replaced in place. Any other info
goes right after its prev_id, or last when the prev_id is unknown. Every
Spanish plugin loads after the English masters, so a new twin always lands
right after its male line. A later plugin's line that keeps its master's
prev_id, the male line, does not move, and stays after the twin.

Decision: (1) `split` and `unsplit` follow the prev_id links. `split`
repoints to the twin only the lines of the male line's own topic file
whose prev_id names the male line (`tools/checks/player_sex.py#led_by`).
The twin's next_id takes the male line's old next_id. A link to another
plugin's line is left alone. `unsplit` points the lines that follow the
twin back at the male line. (2) `split` refuses a male line when a later
plugin of the layer would reorder the pair
(`tools/checks/player_sex.py#later_conflicts`): (a) it redefines the male
line, whose filters then replace the `PcSex` slot; (b) it redefines a line
the split moves after the twin, with prev_id the male line; (c) it keeps a
line after the male line while the split moves a line of its own file
after the twin, which would then jump ahead of it, out of the English
order. A male line that a later plugin merely chains after is split as
usual.
(3) The `player-sex` gate's `order` takes the same rules. It no longer
requires the record after the twin to point back at it. It does flag any
other line of the topic whose prev_id is the male line.
`tools/checks/check_esm_reverts.py#split_order` checks, with the masters,
that every twin follows its male line in the merged order
(`.prev_id(split)`). The English order check skips twins, so it could not
see a line between the halves. (4) esm-reverts keys a plugin's infos,
speaker-sex copies, player-sex splits and refit pairs by (topic, id)
(`tools/checks/check_esm_reverts.py#topic_infos`).

Rejected: (1) Refusing every male line that a later plugin chains after:
the engine keeps 159632969214530224 after the twin, and a scratch split of
940215053234113895 merges as 940215053234113895, its twin,
159632969214530224, with 0 drift. (2) Repointing the later plugin's line
to the twin: Tribunal (es) does not master Morrowind (es), and a prev_id it
cannot resolve sends the line to the end. (3) Dropping the same-file
repoint of (1), though the engine would keep such a line after the twin
anyway: the plugin's own prev/next chain would disagree, and the 579
existing pairs use it. (4) Limiting esm-reverts' English partner to the
plugin's topic and its registry targets: it moved 389879302635925829
("peregrinaje"), which Bethesda shipped under "pilgrimage" and the typo
"pligrimage", onto the typo's filters and made new drift (TOOL-0167).
The partner keeps the fewest differences across topics.

Consequences: an in-memory `unsplit` of all 579 pairs gives 75 files whose
id order, prev_id, next_id and filters equal commit 89124233, before any
split, and changes no other file. On the live tree, an in-memory split of
the 4 lines held out of ps-p2 leaves 688666531463814199 at prev_id
86952829776707818 and passes the gate, and `unsplit` restores both files
byte for byte. In a scratch copy, the same split gives 0 drift, against 7
from esm-reverts as it was. The 4 lines can go into a later run; the
three Hlaalu rows need the dialogue column "unirte a la Casa Hlaalu".

## TOOL-0396. Draft pairs, identical twins and the gaps of the ps-p3 prep (2026-10-21, extends TOOL-0389, TOOL-0392, TOOL-0394 and TOOL-0395)

Context: a run of the split commits its draft twins before the writers
review them (RUN-A341, RUN-A344), and many drafts still say what the male
line says: 256 of the 397 lines ps-p3 split. Nothing told a draft from an
accepted pair, so nothing stopped `sync` from accepting a twin that was
never feminized. The ps-p3 prep (RUN-A344) also found six gaps.
esm-reverts flagged 1882929519273112565F, whose vanilla script writes the
undefined journal index mv_slavemule 40, though it excused the male line.
It flagged the item filter of 19449303251641231983 in "Custodia
sanguínea", an INFO id Bethesda reused in "Artes marciales sanguíneas" and
"Saber argénteo sanguíneo": the drift was on the male line, not the twin.
`unsplit` refused an id two rows name and gave no way to choose.
`sync --dry-run` wrote the table. The workflow's verifier dropped an
entry's `meta`, which apply needs for a reused id. And the scan's count
could rise unseen.

Decision: (1) `player-sex-pairs.tsv` gains a `state` column. `split`
writes `draft`; `sync` writes `accepted`. An accepted twin may not say
what its male line says, the same shown text and result script
(`tools/checks/player_sex.py#identical`), unless the row's note starts
"identical:" and says why; a note that starts so on halves that differ is
flagged too. `sync` refuses such a pair, and the gate's `identical` kind
flags an accepted one. A draft is held to every other rule, `changed`
included. The rows ps-p3's prep added are drafts; every older row is
accepted. (2) `sync` and `unsplit` take `<id>@<topic>`, which drops the
rows whose dialogue column names another topic
(`tools/checks/player_sex.py#select`), and `just run finish` lists an
"unsplit:" item whose meta names its topic that way
(`tools/runs/run_loop.py#unsplit_ids`); `sync --dry-run` writes nothing
(`tools/checks/player_sex.py#run_sync`). (3) esm-reverts excuses a split
male line's `PcSex` slot when it picks the English partner, so the slot
cannot tip a tie between two topics that reuse its id, and the female
twin takes its male line's partner, and with it the male line's excuses
(`tools/checks/check_esm_reverts.py#check_dialogue`). The partner is still
the English line with the fewest differences across topics, so the
"pligrimage" line of TOOL-0395 keeps its partner. (4) `player-sex-scan`
joins the check set; its candidate count is a ratchet row, so a change
that adds a line to split fails, and a run that splits lines lowers it
with `just ratchet`. The scan skips its second hit pass on a line with no
hit (rank names only remove hits) and the pair search on an English topic
with no `PcSex` line: 5.4 s to 4.4 s, the same output. (5) `linkmap seed`
matches a copy's topic against its sibling's rows, so the twin of a
reused id gets no rows of its own. `linkmap check` already held every
twin to its male line's `link` rows, through a plain word or a marker
(TOOL-0276, TOOL-0389(3)); every twin is aligned as a `player-sex-copy`. (6)
The translate-batches writer and verifier keep an entry's `meta`, as they
keep `links_new` and `unprotect`. A note or reason that starts "tooling:"
names an error a check could have caught.

Rejected: (1) Marking a draft in the note or with a sentinel hash: the
note carries the identical excuse, and a draft needs its hashes for
`changed` during the run. (2) Comparing text alone: a pair split only for
a Choice label ("Sí, soy digno") has the same text and a different script.
(3) Excusing a draft from `changed` as well: an edit to one half during a
run is still a half that moved. (4) A same-topic tiebreak for the
partner: with the slot excused the tie is gone, and a tiebreak could move
other lines' partners. (5) A new link check for twins: `linkmap check`
already fails a twin that drops a link (tests/test_linkmap.py).

Consequences: on 2026-10-21, 579 accepted pairs and 397 drafts; 0
accepted pairs are identical, and 256 drafts are. 1882929519273112565
and 19449303251641231983 (in its three topics, with the dialogue column)
now split with 0 gate problems and 0 drift. 14148643117627102 still
waits for the owner: `variety-keep.txt` names it. A run's step 8 still
cannot use `finish --apply`, since a draft keeps `changed`. The check set
costs about 4.4 s more for the scan. A run that undoes pairs raises the
scan's count and rewrites its ratchet row.

## TOOL-0397. The `voice-text` gate holds a voiced line to its clip (2026-10-21)

Context: DEC-0388(3) and DEC-0338 keep a voiced line's text until its
Spanish clip is regenerated, but only `just voice-stale` compared them, by
hand, and it skips female twins. A twin plays its male line's clip, so a
feminized twin of a voiced line says other words than the player hears.
On 2026-10-21, 8 lines already differ from their clips.

Decision: `tools/checks/voice_text.py` joins the check set. A
DialogueInfo whose sound path has a clip with a stored text in the
layer's voice provenance must say that text. The lookup folds case and
turns `\` into `/` (`tools/voice/voice_stale.py#clip_key`); the text is
`source_text` when the entry has one, else `text`
(`tools/voice/voice_stale.py#recorded_texts`, shared with `voice-stale`),
compared through `tools/voice/ui/catalog.py#normalize_voice_text`. A twin
is checked like any line. Exceptions go in the layer's
`voice-text-keep.tsv` (id, clip, note); the 8 lines are its first rows,
"pre-existing, owner to review". The voice provenance is now a check
input, so a receipt hashes it.

Rejected: (1) Making `voice-stale` the gate: it lists clips to
regenerate, one row per clip, and skips twins by design. (2) Comparing
with `text` alone: 73 entries respell a word for the synthesis
("doon-mer"), and would all read as mismatches.

Consequences: a text edit to a voiced line fails until the clip is
regenerated or a keep row says why. The 8 rows wait for the owner:
regenerate each clip or restore its text.

## TOOL-0400. `just check` runs independent checks side by side (2026-10-21)

Context: `just check core` ran the unit tests and 25 checks one after
another: about 135 CPU seconds and 158 to 213 seconds of wall time on a
10-core machine, most of it one core busy and nine idle. The checks share
only a few files. A run with an `open()` audit hook in every Python child
(`sys.addaudithook`, a perf-study `sitecustomize`) listed each check's
reads and writes: `align` writes the English dumps under tmp/en and the
aligned table and its coverage rows; 14 checks read them; every check
that writes a file writes its own report under tmp/<layer>; no check
reads another check's report, `build`'s output or the built ini. The
trace also found a unit test of `twin_drift.main` writing the real
tmp/core/twin-drift-literals.tsv.

Decision: (1) `tools/checks/runner.py#execute` runs its jobs through
`runner.py#Pool`: `align` and the unit tests first, beside them the
checks of `runner.py#BESIDE_ALIGN` (they read nothing `align` writes),
and every other check once `align` has ended (`runner.py#jobs_for`). A
check outside the set waits for `align` by default, so a new check is
safe without a decision. (2) At most `runner.py#workers` jobs run at once:
one per core, and no more than half the physical memory holds at
`runner.py#PEAK_BYTES` each (single checks peak at 1 to 2.4 GB RSS). (3)
The receipt keeps its shape: every row is written up front in
`commands_for` order and filled as its job ends; only the main thread
writes the receipt; the tree, the fingerprint, the ratchet and the
changed inputs are taken before the first job starts and after the last
one ends. (4) Each job runs in its own process group; on any interruption
`runner.py#Pool.stop` starts no more jobs and ends every live one with
its children (SIGTERM, then SIGKILL) before the receipt is saved as
interrupted. (5) The twin-drift tests pass `--out-literals` into their
temporary directory. (6) tests/test_checks.py pins the set: a module of a
`BESIDE_ALIGN` check that names the layout's aligned or English helpers
fails.

Rejected: (1) Running every check after `align` and nothing beside it:
simpler, but `variety`, `glyphs`, `spell` and `build` would sit idle
behind it for about 10 seconds. (2) Deriving the order from a declared
read set per check: more to keep true than one set of exceptions with a
safe default. (3) A cap by cores alone: eight checks at their peak would
need about 16 GB on top of whatever else the machine runs. (4) Longest
check first, from the last receipt's timings: the receipt records no
timings, and `commands_for` order already starts `lint`, the longest
dependent check, first.

Consequences: `just check core` takes about 51 seconds of wall time, down
from 158, with the machine's load average above 30 from other jobs both
times; CPU rose from 135 to 151 seconds, the cost of sharing the cores. Every check's metrics, the ratchet rows and every log are
byte-identical to the sequential run. The console prints "Checking X..."
as each job starts and its result as it ends, so the lines interleave. A
check that comes to read the dumps or the aligned table must leave
`BESIDE_ALIGN`; the source test catches only a direct use of the layout
helpers. A unit test that writes the real tmp/ now races a check; the
open() trace is the way to find one.

## TOOL-0401. `lint` folds, matches and resolves with less work (2026-10-21)

Context: once the checks ran side by side (TOOL-0400), the
wall time of `just check core` was `align` plus `lint`, the longest check
that waits for it: 17.2 CPU seconds. A profile put 9.5 seconds in 1.0
million whole-word regex searches from `tools/terms/glossary.py#english_matches`,
5.8 seconds in `glossary.py#fold` (a Python generator over 17.7 million
characters, each with a `unicodedata.category` call) and 2.5 seconds in
46,000 `Path.resolve` calls on the three English dump paths the rows cite,
plus more in `glossary.py#validate_provenance`.

Decision: (1) `glossary.py#fold` decomposes and lowers as before, then
drops the nonspacing marks with one `str.translate` over a table that
fills itself one code point at a time (`glossary.py#_NonspacingMarks`). It
returns the same string for every code point and every row of the
aligned table. (2) `glossary.py#english_matches` tests the folded form as
a substring before running its regex: the regex matches that literal at
word boundaries, so a text without the substring cannot match. (3)
`glossary.py#load_widths` resolves each distinct cited path once, and
`glossary.py#analyze` passes `validate_provenance` a resolver that
remembers each path for the pass (`glossary.py#resolver`).

Rejected: (1) One alternation regex over every form of a scope: it
changes which overlapping forms are reported unless each match is
re-checked, more code for less gain. (2) An ASCII fast path in `fold`:
Spanish text is rarely ASCII, and the translate table already makes
every string fast. (3) A process-wide `functools.cache` on
`Path.resolve`: a long-lived caller (the voice UI, the tests' temporary
trees) could see a stale answer; the resolver lives for one pass.

Consequences: `lint` takes 6.6 CPU seconds, down from 17.2, with the same
JSON report and summary lines. `just check core` takes about 31 seconds
of wall time, down from 51 (machine load 17 to 37 from other jobs).
`tools/terms/term_store.py`, `tools/terms/typecheck.py` and
`tools/checks/spell.py` keep their own copies of the old fold; they are
not on the critical path.

## TOOL-0402. Deleting a clip is the voice-text fix; a voiced twin gets its own path (2026-10-21)

Context: DEC-0399 rules that when a voiced line and its Spanish clip
disagree, the text wins: the clip and its provenance entry go, and the line
plays the English until the owner voices it again. It also gives a voiced
female twin its own clip once the owner makes one. The voice-text gate
(TOOL-0397) named a keep row as the way out, and deleting a clip by hand
meant finding the file under the English tree's spelling, its provenance
key, its candidate and its cached duration. Nothing let a twin carry a
sound path other than its male line's: the split's shape check
(`tools/tree/align.py#player_sex_copy_of`) and the pair gate
(`tools/checks/player_sex.py#structure`) both required the same path.

Decision: `python3 -m tools.voice.clips drop <id | clip>...`
(`tools/voice/clips.py#drop`) deletes a clip with everything that would
bring it back: the file (found with its case folded), the provenance entry,
the candidate it was promoted from and the `es:` duration in the voice UI's
cache. It prints every other line that played the clip, since they lose it
too. The voice-text gate prints that command as the fix for each mismatch
(`tools/checks/voice_text.py#Mismatch.line`), and the keep file's header
says a row is for a mismatch the owner chooses to hear. The voice UI's
"remove Spanish" uses the same function. A female twin that plays its male
line's clip is the exception: deleting that clip would take a right clip
from the male line, so the gate tells the owner to voice the twin, and
`drop` refuses the twin's id (`tools/voice/clips.py#resolve`).

A twin's own path is the male path with `F` before the extension
(`tools/tree/align.py#twin_sound_path`). `align.twin_sound` says whether a
twin is on its male line's path, its own, or another; a twin on its own
path is still the twin for every tool that finds twins by place and shape,
and the pair gate accepts it. The voice catalog
(`tools/voice/ui/catalog.py#twin_entry`) lists the twins of each voiced
male file as one entry right after it, in the same group, with
`english_path` naming the male file for playback, loudness and cloning; a
cache version makes an older cache rebuild. Promoting a clip for that entry
records provenance under the twin path and moves the twins onto it
(`tools/voice/clips.py#move_twins`); deleting it moves them back. The voice
UI refuses one clip for twins of the same file that say different things
(`tools/voice/ui/server.py#refuse_split_twins`). The gate holds a twin on
its own path to its own clip and fails one with no recorded clip there;
`voice-stale` compares such a twin too, and `voice-progress` does not count
a twin clip as a file without an English counterpart
(`tools/voice/voice_progress.py#unmatched_paths`).

Rejected: (1) A justfile recipe as the only entry point: the gate's output
must name a command that works today; a recipe can wrap the module later.
(2) One twin path per twin id: the engine plays a file per sound path, and
twins of lines that share a vanilla file say the same thing or should, so
one clip per male file serves them, as one male clip serves every line on
it. (3) Checking the twin clip's file on disk in the gate: a receipt hashes
the provenance, not the audio; promotion writes both and `drop` deletes
both.

Consequences: the 7 clips of DEC-0399 are gone and their keep rows
empty. A voiced twin waits in the voice UI next to its male line until the
owner voices it; twins whose texts differ on one male file must agree
before they can share a clip.

## TOOL-0403. The player-sex scan finds "solo" and the player's title; the gate holds %PCRace (2026-10-21)

Context: the writers of the run ps-p3 (RUN-A348) found lines the
player-sex scan had not flagged: the Champion of Clutter title, said of
the player in the third person as often as to her ("es impropio del
campeón de los cacharros"), and "solo" for "alone" agreeing with her
("sabes cuidarte solo"). The scan's T58 rules look for a copula, a
vocative or "tú mismo", and see neither shape. DEC-0398(1) rules that
nothing agrees across %PCRace, and its Consequences note that no check
flags that shape. The `draft` of those twins also left "hijo mío" as it
was, though the scan flags it: the words table had no row, and nothing told
the writer.

Decision: `tools/checks/player_sex_scan.py#hits_2p` gains two rules.
`solo` takes "solo(s)" closing a clause after an infinitive with an
enclitic "te", or after a second-person modal and an infinitive
(`SOLO_RE`); "solo" for "only" never closes a clause, and a third person's
"cuidarse solos" or the speaker's "déjame solo" do not match.
`title` takes a title the game gives the player wherever it occurs
(`PLAYER_TITLES`), but not after "propio", where the giver keeps it. Both
run only on lines that hold "solo" or a title, so the scan costs what it
did. The `player-sex` gate (`tools/checks/player_sex.py#race_agreement`)
reports `race` for a female twin that puts an article or determiner right
before %PCRace, or a word in -o/-a(s) right before or after it that is not
a preposition, adverb or pronoun. `draft` names in its rules column each
scan hit its proposal still holds (`player_sex.py#left_hits`), and the
words table gains "hijo mío" and "campeón de los cacharros". The scan's
lost links count only the -o words a row changes
(`player_sex_scan.py#changed_words`): the title row keeps "los", which
would otherwise mark every line linking a topic with "los" in it.

Rejected: (1) "campeón" as a vocative or after any article: the corpus is
full of other champions ("el campeón de la Casa"), so it would flood the
scan. (2) "solo" before any punctuation: the speaker is alone as often as
the player ("estoy completamente solo."). (3) The %PCRace rule in the
scan: the unsplit male lines may keep "un %PCRace" until their run comes
(398's Consequences); the gate holds the twins, which exist to avoid it.
(4) A bare "hijo" row: "tu hijo" is someone's son.

Consequences: the scan's count rose with the new rules, and its ratchet
row with it; the Champion of Clutter lines and the "solo" lines join the
next split run. A twin with "una %PCRace" or "%PCRace lista" fails the
gate.

## TOOL-0404. A batch script item is not link-checked and carries its English script (2026-10-21)

Context: in the run ps-p3 (RUN-A348) the writers of feminine Choice
labels had to `unprotect` a topic the label lost ("amigo" -> "amiga"),
because `tools/edit/batch.py#check_item` ran its whole-word topic check on
a DialogueInfo's result script as on a journal entry body. OpenMW never
hyperlinks a Choice: commit f4bec414, apps/openmw/mwgui/dialogue.cpp,
`DialogueWindow::updateHistory` runs the keyword search over the history
texts only, and writes each Choice with its own hot style, one link that
selects the answer. A MessageBox is a message box. The verifiers of those
items also got an empty "en", since the aligned table holds no scripts,
and a `pair.other_es` that held the male line's text, not its script.

Decision: `check_item` skips the topic check for a script field
(`batch.py#is_script`), and `extract` gives a script item an empty
`protect`. `tools/edit/ctx.py#Src.pair_of` takes the item's field and
returns the other half's result script for a script item. For a
DialogueInfo script item with no English, `extract` reads the English
result script from the English master dumps (`batch.py#english_scripts`,
`--english`, default the layer's masters), by the male line's id for a
twin; an id Bethesda reused with two different scripts gets none. The dumps
are read only when a batch holds such an item.

Rejected: (1) Adding scripts to the aligned table: every reader of that
table would grow for a field only this pass needs. (2) Keeping the check
and listing Choice topics in `unprotect` at extract: it still tells the
writer a label links, which it does not.

Consequences: a writer feminizes a Choice label without `unprotect`, and
the verifier sees the English labels and the male labels to compare.

## TOOL-0405. The checks run without the cyclic collector (2026-10-21)

Context: after `align`, the check set (TOOL-0400) is bound by the total
CPU of a dozen checks sharing the cores. Each loads the English dumps and
most plugin files into one large heap and exits, and Python's cyclic
collector walks that heap again every few thousand new containers.

Decision: the runner gives every check job `TES3ES_NO_GC=1`
(`tools/checks/runner.py#NO_GC`), and `tools/__init__.py` turns the
collector off when it is set. Every check is a module of `tools`, so one
place covers them all, whether the runner or a `just` recipe starts it.
The unit tests and every use outside the runner (the voice UI server,
standalone recipes) keep the collector.

Rejected: (1) `gc.disable()` in each check's entry point: two dozen edits
that a new check must repeat. (2) Turning it off for every `tools`
import: the voice UI and the unit tests live long. (3) A larger first
threshold alone: it saved less. (4) `gc.freeze()` after loading: the cost
is during the load.

Consequences: whole checks use 15-40% less CPU at about the same peak
memory (esm-reverts 13.3 -> 10.9 CPU-s, twins 8.1 -> 4.8, topics 10.7 ->
8.2). A full run took 126-129 CPU-s against 154-158 (RUN-A355). Every
metric, ratchet row, log and report under `tmp/core` was byte-identical
to a run with the collector.

## TOOL-0406. The English dumps are parsed once per content (2026-10-21)

Context: `align` writes the three English dumps (183, 20 and 14 MB), and
about a dozen checks, `align` included, parsed them again, each for about
a second with the collector off (TOOL-0405); loading the same values
from marshal takes 0.3 s. The dumps are byte-identical from one `just
align` to the next.

Decision: the dump readers call `tools/tree/english.py#load`, which
returns what `json.load` returns. It hashes the dump's bytes and keeps
the parse as a marshal file in a `.parsed` folder beside the dump, named
by that digest plus the Python and marshal versions. A hit loads the
marshal; a miss parses and writes the entry atomically, and the folder
keeps only the newest few (`english.py#KEEP`). A damaged entry is parsed
again, and every call returns a fresh object. `align.read_json` and the
plugin files are unchanged.

Rejected: (1) A path, size and mtime key: it is not the content, so it
can serve a stale parse. (2) Routing every JSON read through it above a
size: implicit, and it writes caches for any large JSON a test reads. (3)
Caching the plugin files: reading them costs more than parsing. (4) One
cache shared by all checkouts: an entry beside its dump goes with it.

Consequences: the dump readers took 53.0 CPU-s against 62.4 (RUN-A356),
with every metric, ratchet row, log and report byte-identical. A
new check that reads an English dump calls `english.load`, not
`json.load`.

## TOOL-0407. The voice-progress rewrite keeps README's spacing; `unsplit` drops a twin's own clip (2026-10-21)

Context: two voice tools left things behind. First, `just voice-ui` runs
`tools/voice/voice_progress.py` after every promote, and the tool rebuilt
the whole marked block of README.md as the start marker, the image line and
the end marker with no blank line between them. README.md has a blank line
after the start marker, so every promote changed README.md, even when the
numbers had not moved. Second, `python3 -m tools.checks.player_sex unsplit`
deletes a female twin, but a voiced twin may have its own clip at the male
clip path plus `F` (TOOL-0402). That clip and its provenance entry stayed
behind with no line to play them.

Decision: (1) `tools/voice/voice_progress.py#splice` replaces only the
content between the markers and keeps the whitespace around it, blank lines
included; empty markers get the line on a line of its own.
`progress_line` renders just the image line, and `update_readme` writes
nothing when the splice gives the same text. A test round-trips the current
README.md byte for byte with the image path `main` computes.
(2) `unsplit` records each removed pair's twin clip key
(`tools/checks/player_sex.py#twin_clip`, from `align.twin_sound_path` of the
male line's sound). After the files are written,
`tools/checks/player_sex.py#drop_twin_clips` deletes each such clip with
`tools/voice/clips.py#drop` (the file, its provenance entry, its promoted
candidate and its cached duration), and the command prints "dropped twin
clip <key>". A clip that a live line still plays stays, and the output
names the line ("kept twin clip <key>, still played by <id>"): twins of
male lines that share one recording share one twin clip, as the five twins
of n/f/bIdl_NF007 would. `--dry-run` reports "would drop" and changes
nothing. The voice modules are imported only on this path, so the
`player-sex` gate does not load them.

Rejected: (1) Removing the blank line from README.md: a Markdown formatter
or a hand edit can bring it back, and the tool would fight it again; the
tool should not own the spacing. (2) A second delete routine in
`player_sex`: `clips drop` already knows the file's case-folded spelling,
the provenance key, the candidate and the cache, and two copies would
drift. (3) Dropping the clip only when the twin sat on its own path: a clip
can stand there while the twin still plays the male clip (a promote that
failed halfway, a hand edit), and nothing plays it once the twin is gone.
(4) Calling `clips drop` with the voiced lines of the layer: `drop` moves
twins that sit on the clip back to the male path, which is wrong for a
twin that is not being undone; the clip is kept for it instead.

Consequences: a promote that leaves the numbers alone no longer touches
README.md, and a promote that moves them changes only the image line and
the SVG. An "unsplit:" pair of a run leaves no orphan clip or provenance
entry, so `voice-progress` and the voice UI do not count a clip no line
uses.

## TOOL-0409. The player-sex tools close the gaps of the run ps-p4 (2026-10-21, extends TOOL-0394, TOOL-0395, TOOL-0396 and TOOL-0404)

Context: preparing and finishing the run ps-p4 (RUN-A358, RUN-A360) took
five hand fixes that a tool should have made or refused. (1) `player_sex
split` repointed the prev_id of 21 accepted male lines onto a new twin, as
TOOL-0395 requires, but left their rows' male hashes stale, so the gate
called each "the male line changed alone" though only its place moved;
they were synced by hand. (2) `split` made a pair of 2047130459593218715
in "Trebonius", whose follower 145448221388318435 our file holds before it.
OpenMW reads a plugin's infos in file order (references/openmw f4bec414,
`components/esm3/loaddial.cpp#Dialogue::readInfo`) and places each after
its prev_id, or last in the topic when it has not read that id yet
(`components/esm3/infoorder.hpp#InfoOrder::insertInfo`). Once its prev_id
named the twin, 145448221388318435 came before the twin and moved to the
end of the topic. Only esm-reverts saw it (`.prev_id(order)`). (3) A
report row names a bare id, so `batch-extract` took both topics of
1582818284250414443, including the twin ps-p3 had accepted in "Marsus
Tullius". (4) The scan wrote no text row for 30831231841368617250, whose
only hit was its Choice label, though its text says "gran amigo", which no
hit rule takes. (5) `spell-batch` refused the whole run, "batch target
must be DialogueInfo.text or Book.text", because the batches held Choice
script items, and `just run finish` printed one line and went on, so the
run's spelling went unchecked.

Decision: (1) `split` records the new male hash of a row whose male line it
moves after the twin, but only when the recorded hash was current before
the move (`tools/checks/player_sex.py#current_rows`), so a row stale for an
unsynced edit stays stale and the gate still reports it. Draft rows are
covered too, a draft made earlier in the same `split` call included.
`unsplit` does the same for the lines it points back at the male line. (2)
`split` refuses a male line when a line whose prev_id is that male line
sits before it in the file (`player_sex.py#placed_before`), and the
`player-sex` gate's `order` flags a line that names a twin as its prev_id
but sits before the twin. A refused `split` exits 1 with "nothing
changed", as `unsplit` does, and writes nothing. (3) `batch-extract` reads
a DialogueInfo id written `<id>@<topic>` in a report row or an `--ids`
line as that topic's line only; a bare id still names every topic, and a
row naming a topic that holds no such line is reported missing. It skips a
female twin whose pair the layer's `player-sex-pairs` table (`--pairs`)
holds accepted when every report row of its item has the scan's category
(`player_sex.py#REPORT_CATEGORY`), and prints the count; a row of any
other pass still takes the twin. The scan's `--report` writes
`<id>F@<topic>` for an INFO id reused in two topics. (4) For a line whose
only hits are Choice labels, the scan's report adds a text row per
`player-sex-words` row its text drafts ("word:amigo"), through
`player_sex.draft` (`tools/checks/player_sex_scan.py#report_rows`). The
candidate list and its count do not change. (5) `spell-batch` takes a
DialogueInfo `script_text` item and checks its shown strings, as `spell`
does (`tools/tree/literals.py#script_literals`), with the item's own field
in its identity, so a twin's text and script items are two targets.
`tools/runs/run_loop.py#spell_report` raises when spell-batch exits with
neither 0 nor 1 or prints no report; `finish` then says so on stderr,
exits 1, and with `--apply` applies nothing.

Rejected: (1) Recomputing every led line's hash: it would hide an unsynced
edit to that male line. (2) For (2), keeping the follower's prev_id on the
male line: the engine would order it right, but the file's prev/next chain
would disagree with the pair, which TOOL-0395 Rejected (3) ruled out.
Moving the follower after the twin in our file: it changes a record's
place for a split, and `unsplit` could no longer give the file back byte
for byte. (3) Skipping every accepted twin in `batch-extract`: a later
variety or prose pass edits accepted twins. Dropping the bare id: other
reports name records by bare id, and a bare id of a one-topic line is
exact. (4) Adding "gran amigo" to the vocatives: new hits would add lines
to the candidate list and move its ratchet row, and the words table
already knows the word. A text row for every Choice-only line: an item
with nothing to change. (5) Skipping script items in spell-batch: the
Choice labels are what the player-sex writers change.

Consequences: 2047130459593218715 stays held out; it is the only line of
the scan's 643 the new rule blocks. By the engine model, untested, placing
145448221388318435 after it in our file would free it. A run's prep no longer syncs moved neighbours or
drops accepted twins by hand, and a Choice-only line's twin text reaches
the writer when the words table knows its word. The ps-p4 verified files
spell-check in full: 394 items, 0 unknown words. `player-sex` and
`player-sex-scan` cost what they did (1.00 -> 0.91 and 3.07 -> 3.12 CPU-s,
medians of three, the same output).

## TOOL-0410. `cell-parity` finds a value's cells in a sorted run (2026-10-21)

Context: `cell-parity` spent most of its own time in `Cover.english` and
`Cover.runtime`, which tested `startswith` against every cell pair and
every Spanish cell name for each value it checks: about 23 million calls.

Decision: `Cover` keeps its pairs sorted by English name and its cell
names sorted, and `tools/checks/cell_parity.py#starting` returns the run
of names with a prefix: `bisect_left` to the prefix, then forward while
the prefix holds. Every name with the prefix sorts at or after it, and
such names sort together, so the run is exactly the set the full scan
found.

Rejected: (1) A trie: more code for the same answer. (2) Caching each
value's answer: values rarely repeat.

Consequences: `cell-parity` takes 5.69 CPU-s, down from 6.49 (RUN-A358,
the perf row), with every metric, ratchet row, log and report
byte-identical.

## TOOL-0411. `align` resolves each directory once (2026-10-21)

Context: `align` is the first job of `just check`, and every dump reader
waits for it (TOOL-0400). Its profile put about 1.7 of 13 s in
`Tree._plugin_owner` and `Tree.english_master`, which called
`Path.resolve` on every file: about 336,000 lstat calls.

Decision: `tools/layout.py#Tree.resolved` resolves a path's directory
once per tree and joins the name to it. A path whose last part is a
symlink, that holds a ".." part, or whose name is empty, "." or ".."
still goes through `Path.resolve`, so the answer is the same in every
case. A comparison over every core plugin and dump file found no
difference, and a test covers symlinked files and folders, "..", missing
files and relative names.

Rejected: (1) Caching whole resolved paths: each file is resolved once,
so it saves nothing. (2) Comparing unresolved paths: a symlinked plugin
folder would fall outside its layer.

Consequences: `align` takes 5.60 CPU-s, down from 6.14 (RUN-A359),
with every metric, ratchet row, log and report byte-identical. The wall
time of the whole set moves with machine load more than with this.

## TOOL-0412. A female twin carries its male line's keep rows; Trebonius in engine order (2026-10-21, extends TOOL-0389 and TOOL-0409)

Context: the owner ruled on 2026-10-21 that a player-sex female twin
`<id>F` carries the exemptions of its male line, and approved one script
edit of a keep-listed record: `player_sex split` of 14148643117627102,
Dagoth Gares's sermon in "Dagoth Ur" (DEC-0388). The ps-p3 prep split
that line and undid it, because its twin failed `variety` on
"compartisteis", which the male line's `variety-keep.txt` row excuses
(RUN-A344). Every reader of the record lists matched the twin's
`DialogueInfo:<id>F` key exactly, so no twin could inherit a row. And
nothing stopped the split: `player_sex split` read no record list, though
no script may edit a record they name. Separately, `split` refuses
2047130459593218715 in "Trebonius" because our file holds
145448221388318435, whose prev_id it is, before it (TOOL-0409). The
owner approved moving 145448221388318435 after its prev_id, to the order
the engine already gives it (references/openmw f4bec414,
`components/esm3/infoorder.hpp#InfoOrder::insertInfo`), if the merged
order stays the same and esm-reverts reports no drift.

Decision: (1) `tools/tree/align.py#listed_key` returns the row of a record
list that covers a lower-cased `Type:id` key: the key itself, or, for a
`DialogueInfo` key that ends in the twin suffix, its male line's row. A
twin's own row is found first. `variety` (skip and keep; the twin's hits
mark its male row used, so the row is not stale while either half needs
it), `spell`, `spell-batch`, `batch-extract`, `prose-report`,
`sentence_case` and `just replace` ask it instead of testing set
membership. (2) `player_sex split` refuses a male line that the layer's
`variety-keep` or `spell-nofix` list names, unless `--allow-protected <id>`
names it. An allowed id that no row of the TSV splits as a protected line
is refused before anything changes, so a stale permission cannot sit in a
command, and the flag on any other command is an error. (3) In `3031_Trebonius.json`, 145448221388318435 now follows
2047130459593218715, and the two next_ids follow the new file order, as
the English master has them. The prev_ids do not change.

Rejected: (1) Adding `<id>F` rows to the lists: every split of a listed line
would need a hand edit of a file only the owner changes, and a missed row
fails `variety` as RUN-A344 saw. (2) A set subclass whose `in` knows twins: set
operations return a plain set and would drop the rule without a sound.
(3) Letting `split` edit a protected line freely: the rule that no script
edits such a record would hold everywhere but here. A blanket
`--allow-protected` with no id: the owner approves one record at a time.
(4) For Trebonius, keeping the file order and the stale next_ids: `split`
stays blocked, and the next_ids already disagreed with the prev_ids.
TOOL-0409 rejected moving the follower as part of a split, since
`unsplit` could then not give the file back byte for byte. This move is a
fix of its own, made before any split, so that reason no longer applies.

Consequences: no twin of a listed line exists yet, so every count is
unchanged (variety: 97 records skipped, 14 stale, 57 kept). The merged
order of "Trebonius" by esm-reverts' `merged_topics` is identical before
and after the move, and `split --dry-run` of 2047130459593218715 passes.
In memory, splitting it and the sermon (with `--allow-protected
14148643117627102`) gives `player-sex` 0 problems, `variety` 0 hits with
98 records skipped, and esm-reverts 0 drift. Because `batch-extract` skips
the twin of a listed line, no writer sees the sermon's twin, so its final
text goes in the split TSV ("si eres digna"; "un amigo fiel" is Dagoth Ur
and stays). Each reader does one more set lookup per twin record.
`unsplit` reads no list: it gives a split line back as it was.

## TOOL-0414. The player-sex tools close the gaps of the run ps-p5 (2026-10-21, extends TOOL-0389, TOOL-0392, TOOL-0403, TOOL-0409 and TOOL-0412)

Context: preparing and finishing the run ps-p5 (RUN-A363, RUN-A364) took
hand steps a tool should have made or refused. (1) Beauchamp's Choice
label "No soy una mensajera" went into a twin of a `spell-nofix.txt` line
through a one-item `batch-apply`, which read no record list, though no
script may edit a listed record. (2) It needed that batch because `player_sex
split` copies the male line's result script and takes only text. (3)
Every scan lists again the pairs a run undid as "unsplit:" (Holmar
2646028729211589912, Eydis Fire-Eye 298158591472427873, Fedris Hler
58802741427947025) and the 28 false hits RUN-A358 and RUN-A363 held out, so each
run screens them by hand. (4) The scan missed Peakstar's
1561421557898423058 ("Luna-y-Estrella"): "El Templo te considerará un
enemigo ... Debes prepararte y estar listo". It is not the case, a title
exception or the rank skip: no rule matched. The copula list had "te
considero" but no third person who takes the player for something, and
the modal rule needed the copula right after "debes". (5) `draft` swapped
"hermano" but left "un" ("como a un hermana"); it swapped words that are
not the player ("un señor daedra", "mi señor te ve", the speaker's
"estoy demasiado cansado"); and it left "¡Asqueroso %PCRace!", which
`split` wrote and the gate's `race` rule then failed, so that twin was
split, undone and split again. (6) Nothing showed a listed line before
`split` refused it.

Decision: (1) `tools/edit/batch.py#apply` refuses an item whose record
the layer's `spell-nofix` or `variety-keep` list names (or `--skip`
lists), a twin through its male line's row (`tools/tree/align.py#listed_key`),
unless `--allow-protected <id>` names the item's id as written (a twin's
`<id>F`). It is an identity failure: `--force` does not override it. An
allowed id no item edits as a protected record refuses the batch, as in
`split`. (2) A `split` row takes an optional eighth column `script`
(`tools/checks/player_sex.py#SPLIT_COLUMNS`), after `draft`'s male_text
and rules, so older five- and seven-column files read as before: the
twin's whole result script, escaped as the text is. `split` refuses a
script that differs from the male line's beyond its shown literals, and
checks every row before it splits any. (3) `layers/core/keep/player-sex-keep.tsv`
(id, note; `tools/tree/keeps.py`) names the lines the scan leaves out
last, after every other rule (`tools/checks/player_sex_scan.py#keep_out`).
On a scan of every topic a row whose line no rule flags is stale: the scan
prints it and exits 1, which fails `just check`. It holds the 3 undone
pairs and the 28 false hits, each with its reason and STATUS row; lines
held for structure (six filters, speaker-sex pairs, a Spanish clip) are
work still to do and get no row. (4) The copula verbs gain "te considera"
in its present, future, conditional and imperfect forms, and the modal
rule takes one infinitive and "y" between the modal and the copula
("Debes prepararte y estar listo"). (5) `draft` makes the determiners
before a swapped word agree (`player_sex.py#agree_before`, over
`FEMININE_DETERMINERS`: "un", "el", "del", "al", "buen" and others),
walking back over each one and over an invariable "gran" ("un buen amigo"
-> "una buena amiga", "del gran forastero" -> "de la gran forastera"),
and leaves a match that is not the player
(`player_sex.py#about_player`): after "tu", "tus", "su" or "sus", after a
first-person copula and its degree words (the scan's PC1), before a
capitalised name, and "señor" before another word. Its rules column names
each agreement with %PCRace as "race:<words>", and `split` refuses such a
twin with a message that cites DEC-0398(1) and that column. (6) The scan's
TSV gains a `protected` column after `speaker_sex`, naming the lists that
hold the line; the summary prints those lines.

Rejected: (1) A blanket `--allow-protected` for a batch, or letting
`--force` pass a listed item: the owner approves one record at a time
(DEC-0003). (2) Putting the script in the sixth column: `draft`
already writes the male text there. (3) Keeping the false hits in the
brief's screening step: they came back in every scan, and a hand screen
has no stale rule. A `--skip` file passed per run: it is not tracked and
goes stale silently. (4) "el Encarnado" and "Nerevar Renacido" as player
titles anywhere: Dagoth Ur's lines to Nerevar and the prophecy verses keep
them masculine (the brief's "These stay masculine"), so they would flood
the list. (5) Rewording a %PCRace agreement in `draft`: the right rewording
depends on the sentence (DEC-0398(1)); the draft flags it and the orchestrator
writes it. A list of nouns that "señor" may not precede: any word after it
makes it a title or a subject, and a vocative ends in punctuation or a
placeholder.

Consequences: the scan lists 507 lines (Voice 492, Topic 10, Greeting
5), down from 537: 31 kept out, and Peakstar's line added, the only line
of the 33,837 dialogue lines of the three plugins the new copula shapes
take, split or not. The `player-sex-scan` ratchet row falls to 507. The
scan costs what it did: 3.69 -> 3.74 CPU-s, medians of seven alternating
runs of the old and new scan on a loaded machine; `hits_2p` over every
dialogue line 1.74 -> 1.70 s, medians of three. A keep row is a bare id,
so it cannot name one topic of an INFO id reused in two; none of the 31
is. The draft
still misses words with no row ("No seas tímido", "héroe bendecido", "Te
tengo vigilado") and still swaps a generic or third-person noun that
precedes no name ("ahora como amigo y socio", "un forastero" in a rule);
the `left:` hits and the writers catch those.

## TOOL-0416. The voice-text gate holds a line to the clip it owns; the player-sex tools close the gaps of the run ps-p6 (2026-10-21, amends TOOL-0397 and TOOL-0402, extends TOOL-0414)

Context: DEC-0415 lets a voiced female twin fall back to its male
line's clip, Spanish or English, until the owner makes its own; only a
twin's own `F` clip must say the twin's text. The `voice-text` gate
(TOOL-0397, TOOL-0402) still held a twin on its male line's path to the male
clip, so the 11 voiced lines with a Spanish clip could not split (RUN-A366).
Running ps-p6 (RUN-A366, RUN-A367) also showed four other gaps. (1) Twins
whose male lines share one recording must read the same, because they
will share one clip on the twin path. Only the voice UI refused a split
group, and only at promote time, so RUN-A367 checked the groups by a one-off
script. (2) `tools/runs/run_loop.py#verify_results` read a verify result's
whole `verified` string as the path. A verifier that wrote a sentence
after the path left its chunk with no result, and `finish` blocked it.
(3) Most of the 111 twins the writers changed by hand held words the scan
flags but `player-sex-words.tsv` had no row for (viajero, ladrón, listo,
digno and others). `draft` also left the participle after a swapped noun
masculine ("la Encarnada profetizado"), and a race word in apposition
("Bienvenida, argoniano") came through with no warning. (4) The scan
missed "No me estás resultando muy encantador" and "Se te ve
indispuesto".

Decision: (1) `tools/checks/voice_text.py#file_mismatches` skips a twin
on its male line's path: it owns no clip. A twin on its own path is
still held to its `F` clip, and fails when there is none there. Male
lines are unchanged. The gate's per-file work takes a records list, so a
split can be checked in memory before any file is written. (2) The same
gate groups the twins by their male line's folded clip key. A group whose
texts differ is a problem (`voice_text.py#TwinGroup`), whether its twins
sit on the male path or their own. The comparison is
`tools/voice/ui/catalog.py#differing_texts`, which
`tools/voice/ui/server.py#refuse_split_twins` now also calls, so the
commit gate and the promote refusal cannot drift. It lives in
`voice-text`, not the `player-sex` gate, which loads no voice module
(TOOL-0407). (3) `run_loop.py#verified_path` takes the first token
ending in `.verified.json`, past quotes, backticks and any words around
it. A field with no such token is printed on stderr with its journal, and
its chunk is blocked as having no result. (4) `player-sex-words.tsv` gains
rows for the words the writers changed, each checked against every
accepted twin. A word gets a bare row where the twins swapped it in every
case, or in all but one that the writer keeps. A word that a twin keeps
for someone else gets phrase rows only: "sigues vivo", not "todo ser
vivo"; "sé bendecido", not a perfect "te ha bendecido"; "pareces
ridículo", not "Es ridículo". (5) `tools/checks/player_sex.py#agree_after`
makes the word right after a swapped one agree with it, past spaces only,
when it is lower case and in -o/-os, not a gerund, and not one of the
scan's STOP words or FIXED_NOUNS ("mío" agrees). (6)
`player_sex.py#unchanged_words` adds "unchanged:<word>" to `draft`'s rules
column in two cases, each skipped when a `left:` hit already names the
word. The first is the word of a scan hit on the male text that the draft
keeps, though the hit itself no longer matches. The second is a lower-case
word in -o/-os/-ón/-dor set off by a comma after a swapped word: a noun in
apposition to the address, which no scan rule takes. (7) The scan's COP2
gains `player_sex_scan.py#RESULT` as its first branch, so a plain
"estás" does not take "resultando" and end the match: "resultar" in the second person
("estás resultando", "resultarás", "has resultado") and an impersonal "se
te ve", "se te nota". With these verbs a word in -dor, -tor or -sor counts
too (`RESULT_RE`, behind a substring test). A bare "resulta" or "te ve"
takes other subjects and is left out.

Rejected: (1) Putting the same-recording rule in the `player-sex` gate:
it would load the voice modules into a gate TOOL-0407 keeps free of
them. A second copy of the comparison would drift from the voice UI's.
(2) Keeping a twin on its male path held to the male clip, with a keep row
per twin: DEC-0415 rules the fallback is not a defect. (3) Refusing
a whole journal whose `verified` field is wordy: the path is plain to
read, and the run's other chunks are good. (4) Bare rows for "vivo",
"bendecido", "ridículo", "fastidioso", "inmundo" and "asqueroso": the
accepted twins keep each of them for a third person, a place or an
impersonal "es". (5) Making every adjective after a swapped word agree,
STOP words included: "forastera como tú" and "amiga, todo" would break.
A comma ends the reach, so "Amiga, todo" stays. (6) Letting every COP2
verb take a word in -dor: it would widen the scan beyond the shape the
writers found, and change the count by more than this entry measured.

Consequences: the 11 voiced lines with a Spanish clip are free to split.
An in-memory split of all 11 passes `voice-text` and `player-sex`; the
old gate failed 10 of their twins. 7730429199679312 ("serás polvo") is a
false hit. A woman hears the male clip under her twin's text until the
owner promotes the twin's own (DEC-0415). The tree passes the
same-recording rule: 6 recordings carry several twins, and each group
reads the same. The scan lists 62 lines, up from 61. Over every dialogue
line the new shapes take 3: the two ps-p6 male lines (already split) and
27578249051902727234 in "pequeño secreto" ("No se te ve preparado"). The
`player-sex-scan` ratchet row rises to 62. The draft now equals the
accepted twin for 1169 of the 1914 pairs, up from 946, and for 398 of
ps-p6's 442, up from 331, with no pair worse. 42 of the 44 still
different carry a warning; the other 2 are a Khajiit "este" for the
player, which no rule takes. Costs:
`hits_2p` over the 34,279 dialogue lines 1.52 -> 1.55 CPU-s (medians of
seven alternating runs); the whole scan 3.5 -> 3.3 CPU-s, within noise.
`voice-text` 0.2 CPU-s, as before. A race word in apposition is only
warned: the right form ("orca", "guardia roja") is the editor's call (the
brief's "Voice lines").

## TOOL-0419. Twin drift compares the shown text; the scan takes "muñeco de nieve" (2026-10-21, amends TOOL-0229 and TOOL-0389, extends TOOL-0416)

Context: the run ps-p7 (RUN-A369, RUN-A370) left two tool gaps. (1)
Tharsten Heart-Fang's Bloodmoon Hello 12109247951228018206 says what his
Greeting line 1929830229122142844 says, with the same English. The
accepted Greeting twin carries the explicit link "@forastera#"; a Voice
twin may carry no marker (TOOL-0238), so it says "forastera". The
`twins` gate (`tools/checks/twin_drift.py#collect`) compared the raw
Spanish, so no Voice wording could match, and the line was held. (2)
The term snowman.slur makes "snowman" "muñeco de nieve", and "muñeca de nieve"
for her. The scan had no shape for an address noun that no word agrees
with, so the six "snowman" lines had to be found by hand (RUN-A370, RUN-A371).

Decision: (1) `twin_drift.py#collect` groups each line by the text the
player sees, `tools/tree/markers.py#shown`, behind an "@" substring test.
Two twins that differ only by a marker read the same; a shown word that
differs still drifts. (2) `tools/checks/player_sex_scan.py#VOC_WORDS`
gains "muñeco de nieve", so a vocative "snowman" is a `voc` hit; running
text ("Hice un muñeco de nieve") is not. `player-sex-words.tsv` gains the
row "muñeco de nieve" to "muñeca de nieve", so `draft` writes the twin.
(3) `tools/checks/player_sex.py#unchanged_words` judges a scan hit by its
gendered word (`head_word`: the last word in -o/-os/-ón/-dor, else the
last word). The draft no longer warns "unchanged:nieve" after a right
swap, and "maldito orco" and "mi señor" keep their old word.

Rejected: (1) A `twins-keep.tsv` row for Tharsten's group: it excuses a
difference the player never sees, and the next marker-only pair would need
another. (2) Allowing markers in Voice lines: a subtitle would show the
marks (TOOL-0238). (3) A table of every address noun the player is
called, in this entry. A sweep over the unsplit lines measured it:
race words would add 469 lines (465 Voice; "imperial", 22 of them, has one
form for both sexes); "ciudadano", "vampiro", "desconocido", "recadero",
"peregrino", "amo", "campesino", "novato", "extraño" and "plebeyo" 155
more; pet names ("bomboncito", "pastelito", "cielo") do not change for
her. About 600 lines is a run to scope, not a narrow scan shape.

Consequences: Tharsten's Hello splits with "Intentaba explicarte,
forastera, que tienes mucho que compensar." (1966 pairs). The `twins`
gate reported its group before the change and nothing after; no keep row
went stale, and the Voice count stays 251. The "muñeco de nieve" shape
adds no candidate, since RUN-A371 split every "snowman" line; the scan lists
14 lines, down from 15 for Tharsten's split, and the ratchet row follows.
Timing, best of 5 in process on the real tree: `collect` 0.373 s against
0.372 s on raw text; the scan's hit rules over 33761 texts 1.632 s
against 1.633 s without the new word. A Topic twin that drops a marker
it needs is still caught: its `link` row no longer links, and `linkmap`
fails it. The address-noun lines wait for the orchestrator. (4) The justfile's `bsa` and `release` recipes list assets with `git ls-files`, which still names a clip deleted but not yet staged, so the build failed (rsync exit 23) until the deletion was staged. Both now pass `--ignore-missing-args` to rsync.

## TOOL-0420. The scan flags a race or status noun said to the player (2026-10-21, extends TOOL-0389 and TOOL-0419)

Context: TOOL-0419 measured that about 600 unsplit lines call the player
by a masculine address noun the scan did not flag: a race word ("¿Qué
pasa, orco?", nearly all Voice Hello and Attack lines filtered by the
player's race) or a status noun ("Saludos, ciudadano", "¡Recadero!").
The brief makes a race word said to her agree with her
(`docs/briefs/20261021-player-sex-brief.md#voice-lines`), so these lines
need twins, and a writer can only fix the lines a scan lists.

Decision: (1) `tools/checks/player_sex_scan.py#VOC_WORDS`, the `voc`
rule's words, takes the race and status nouns that have a feminine
(`RACE_ADDRESS`, `STATUS_ADDRESS`). Only an address counts: the word must
be set off by punctuation or a clause edge, as every `voc` word is, so
"Un orco me atacó" and "los nórdicos" do not hit. A race word followed by
a comma and another race word, invariable ones included
(`RACE_INVARIABLE`), is a list item, not an address: "guardia rojo,
bretón, nórdico, altmer" in the "razas" lines. (2)
`layers/core/tables/player-sex-words.tsv` gains a row per noun, so `draft`
writes the twin ("orca" per DEC-0390(5), "guardia roja", "vampira",
which the tree already says to a woman). (3) `tools/checks/player_sex.py#address_only`
holds "señor" and the scan's `ADDRESS_NOUNS`: `draft` leaves such a word
when another word follows it ("Un orco me atacó, bretón." drafts only
"bretona"). (4) `player_sex.py#unchanged_words` no longer flags a word
of two letters ("no") or the speaker's own state ("estoy ocupado") after
a swapped address.

Rejected: (1) A parallel rule with its own regex: the `voc` rule already
holds what an address is, and its hits feed `draft`'s `left:` and
`unchanged:` warnings and the lost-links column. (2) "imperial",
"idiota" and "imbécil": one form for both sexes. (3) "extraño": both
lines it would add are the adjective ("Extraño."). (4) For now, the
rank addresses "novicio", "iniciado", "acólito" and "discípulo" (12
Voice lines, "Tres bendiciones, iniciado."). DEC-0390(6) keeps a
rank name's form in a predicate, but the scan already flags a rank word
as a vocative ("Hola, hermano."), so leaving these out is a scope
choice, not a ruling; adding them is a word each in `STATUS_ADDRESS`.
"Novato" is a rank name too, but its four lines say "rookie", not the
rank, so it is in. (5) "soldado", "lagarto", "renacuajo"
(epicene) and "aventurero", "pordiosero", "mocoso", "bruto", "amiguito"
(16 lines in all), outside the measured scope; adding one is a word in
the tuple and a row in the table. (6) Plurals: they address a group, not
the player.

Consequences: the scan lists 614 lines, 600 of them new (Voice 514,
Greeting 61, Topic 23, Persuasion 2): race words 447, status nouns 153.
Of the new lines 27 have a Spanish clip; none has six filters, a
speaker-sex pair or a protected row. A hand check found every Topic,
Greeting and Persuasion hit said to the player, and the race lines'
filters aimed at the player's race (`PCRace`). `draft` over all 614
writes no article before a swapped noun and no swap before another word.
The lost-links column grows by four lines: one more "forastero", and
three upper-bound hits ("convencido a mi hijo", "lagarto asqueroso")
that come from words of older rows, not the new nouns. Timing, best of 5 in
process on the real tree: the hit rules over 34331 texts 1.683 s against
1.647 s without the nouns. The `player-sex-scan` ratchet row rises to the
new count.

## TOOL-0421. A copy of a copy shares the rows at the end of its chain; the scan's speaker-sex pair is an aligned copy; `finish` always reports its unsplit list (2026-10-21, extends TOOL-0276, TOOL-0345 and TOOL-0389)

Context: the last holds of the player-sex split are six lines the scan
marked as halves of a speaker-sex pair (DEC-0274), held for a ruling
the brief said they needed. DEC-0390(3) already splits such pairs
into a chain of four (Mm, MmF, Fm, FmF). A trial split of the six in a
throwaway copy showed three tool gaps. (1) `linkmap check` failed on
4177538260429124847F, the female speaker's female twin in "mi oficio"
("undeclared forastero 'forastera'", "not-carried outlander"):
`tools/links/linkmap.py#sibling_of` followed the copy chain one step, to
4177538260429124847, which is itself a copy and holds no rows; the rows
sit on 15382100702495829733. `tools/links/topic_collisions.py` did the
same, and so did the views `linkmap.py#check_rewrites` judges for a
batch, which left FmF out when a batch rewrote Mm. (2) The scan's
`speaker_sex` column tested place and filters only
(`align.speaker_sex_copy_of`). Four of the six lines
(5856306951826118985, 774318286171811680, 76282863150919762,
2509716915230410303) only sit next to a line that differs by speaker sex
and has its own English; they are no copy, and aligned.tsv matches them
by `id`. Only the "mi oficio" pair is a real copy. (3) `just run finish`
wrote `tmp/runs/<name>.unsplit.txt` only when an item said "unsplit:",
and printed nothing otherwise, so a list an earlier finish wrote stood,
and a clean run looked the same as a run that never checked.

Decision: (1) `topic_collisions.py#copy_owners` maps each line aligned as
a copy to the id whose rows it shares: it follows `align.sex_copy_of`
while every line on the way is aligned as a copy, and stops at the first
that is not. linkmap (`owners_of`, `sibling_of`, `Spoken`,
`check_rewrites`) and topic-collisions read that map. (2)
`player_sex_scan.py#speaker_sex_pair` counts a line as a pair only when
it, or the line after it, is aligned as `sex-copy` and copies its
neighbour by place and filters. (3) `finish` always writes the unsplit
list, empty when no item says "unsplit:", and prints
"unsplit: N pairs to undo" and one "finish:" line: the dry-runs passed
and blocked, the unknown words (or "spelling unchecked") and the unsplit
count, zeros included. (4) The brief's step 2 splits a speaker-sex pair
under DEC-0390(3) instead of holding it, and says a six-filter line
is reworded under DEC-0390(4). (5) `tools/tree/align.py#copy_source`, which
finds the English a Spanish-only copy translates, has the same gap as
(2) and lands with the records (RUN-A377): splitting Zainab's
10508252262594319629, which follows 774318286171811680 with the same
filters and the other speaker sex, aligned its twin to the neighbour's
English ("Ho, look! An outlander."), and linkmap failed it (four
not-carried, two unnoted). The walk now stops at a line with English of
its own; on the whole tree only that twin's row changes.

Rejected: (1) Making `Line.copy_of` the end of the chain at scan time:
the walk must check at each step that aligned.tsv agrees the line is a
copy, which the scanner does not know. (2) Matching the scan's pair on
`align.COPY_MATCHES`: it holds `player-sex-copy` too, so a female twin
would count as a speaker-sex pair. (3) Printing "0 unsplit" in the draft
run-log row: every run uses that row, and only the player-sex pass has
unsplit items.

Consequences: with the "mi oficio" pair and Zainab's line split,
linkmap is clean, and topic-collisions lists no hit on the "mi oficio"
chain. The scan reports
"speaker-sex pair 2" instead of 6 on the same 14 lines. Timing, best of
5 in process on the real tree: `copy_owners` over 23186 lines and 2638
copies takes 2.5 ms; the scan's `read_aligned`, which now also keeps
the `sex-copy` keys, takes 0.22 to 0.34 s against 0.30 s before, within
the noise; `just align core`, old and fixed `copy_source` run in turn,
best of 3: 15.9 s and 15.2 s, the same 47616 fields. Whole-command times on the loaded machine moved with the
load (scan 3.5 s before, 4.9 s after; linkmap 3.5 s and 3.9 s;
topic-collisions 4.6 s and 4.4 s), not with the change.

## TOOL-0422. The scan flags a prophecy title said of the player and her third-person mentions as an outlander (2026-10-21, extends TOOL-0389 and TOOL-0420)

Context: with the last holds closed (RUN-A377) the scan listed 0
lines, but a measure over the unsplit spoken lines found two shapes it
could not see. (1) A prophecy title said of the player: "eres el
Nerevarine", "afirmas ser el Encarnado". DEC-0390(1) makes her "la
Nerevarine" and DEC-0388(4) "la Encarnada", but the `cop2` rule wants a word
in -o, and "Nerevarine" has none; a claim verb ("afirmas ser") or a verb
that names her by the title ("te consideren el Nerevarine", "te acepten
como", "convertirte en") is outside COP2 even for "Encarnado". (2) The
player in the third person, as DEC-0393(2) ruled for Kaushad: "este
forastero que afirma ser el Nerevarine", "un forastero que busca cumplir
las profecías", "¿Eres tú ese forastero?", the Ashlanders' "el
Forastero". No rule took a demonstrative or a relative clause.

Decision: (1) `tools/checks/player_sex_scan.py#PROPHECY_RE`, the
`prophecy` rule: a COP2 verb, a claim ("afirmas", "dices", "crees",
"optas por", "debes de", "debas", "tú quien afirma" + "ser") or a verb
that names her by the title (TITLE_VERBS, "%PCName es" among them), an
optional short aside between commas ("Eres, en efecto, el Encarnado"),
the degree words, then "el" or "un" and "Nerevarine" or "Encarnado".
The COP2 verbs "para", "antes de" and "sé" do not count: they take a
generic subject or an aside. A span a `cop2` hit already took ("eres el
Encarnado") is not counted twice. (2) `THIRD_RE` and
`CAPITAL_OUTLANDER_RE`, the `third` rule: "este/ese/aquel forastero";
"un/el forastero que" (or "quien") with a claim or a quest verb
("afirma", "busca", "viene", "reclama", "dice"); "el Nerevarine es un
forastero"; and a capitalized "el Forastero", the Ashlanders' name for
her. (3) COP2_RE takes a demonstrative and a "tú" before its noun:
"¿Eres tú ese forastero?", "Quizás tú seas ese forastero". (4) `pc1`
takes "Soy el Nerevarine" in a Choice label (PC1_PROPHECY_RE). (5)
`layers/core/tables/player-sex-words.tsv` gains "el Nerevarine" > "la
Nerevarine", "ser nombrado Nerevarine" and "ser nombrado" > "ser
nombrada", and "invitado de honor" > "invitada de honor". (6)
`tools/checks/player_sex.py#unchanged_words` judges a `prophecy` hit by
its article and title ("el Nerevarine"), not by its last word: the word
"Nerevarine" never changes, so every correct twin was flagged
"unchanged:Nerevarine", and "te acepten como" gave "unchanged:como".

Rejected: (1) Making "Nerevarine" a PLAYER_TITLES word, flagged
wherever it occurs: most lines name the Nerevarine of the prophecy or
the doctrine, not the player ("la doctrina del Templo sobre el
Nerevarine"). (2) Rows scoped by verb in the words table ("eres el
Nerevarine", as "eres el Elegido" is): the hits use about fifteen verb
shapes, and each missing row would be a `left:` warning. The bare row
also swaps a doctrine's "el Nerevarine" in the same line; the draft run
over all 96 lines found one clear case (212372527952679549, "la doctrina
del Templo sobre el Nerevarine") and one arguable (3025523536158696475,
"su maldición sobre el Nerevarine", after Vivec has acknowledged her),
which the writer judges. (3) A rule for "un %PCRace" said of the player: about 15
lines, a shape of its own that DEC-0398(1) rewords rather than
agrees; it needs its own measure. (4) A one-line pattern for
17735163812640212748 ("el forastero era un %PCRace que se parecía un
montón a ti"): it has no anchor a general rule could share. (5) "ese
tipo", "este extranjero" and other demonstratives: "tipo" names the
bound armor's kind in four lines, and no other noun added a hit.

Consequences: the scan lists 96 lines (Topic 71, Greeting 24, Voice 1):
prophecy 80 (Nerevarine 68, Encarnado 12), third person 15 (of them 7
through the copula's demonstrative), a Choice label 1. One has a Spanish
clip (Hello 19689121492311620406, "Creo que este forastero habla
demasiado"), none has six filters, a speaker-sex pair or a protected
row, and 18 lose the topic "forastero". A hand check found every hit
said of the player, including 183821252677021636 (Kausi's "un forastero
que viene a reclamar el nombre de Nerevarine" after journal stage 50)
and the Argonian Hello above, so no keep row is added. A third party's
claim ("Elvil Vidron afirma ser el Nerevarine", "una persona que afirma
ser") and a generic outlander ("Ningún forastero puede", "un forastero
puede ascender") do not hit. `draft` over the 96 leaves `left:` on four
"Eres el Nerevarine Erabenimsun/Ahemmusa" lines, since a capital after
the title reads as a name, and `race:` on the two "no eras más que un
%PCRace" lines; it also swaps "hechicero argoniano", a third party, in
3025832412143820982, because an address noun is judged only by the word
after it, and the older "forastero" row makes a generic rule feminine
("Ninguna @forastera# puede unirse al culto", 26046267772728426298). The
scan skips a line that tests PcSex, so the new rules were also run over
every female line: three female twins in "quién eres tú"
(548828339314879592F, 835328303897027160F, 21975313771929414701F) keep
the Choice label "Soy el Nerevarine en una búsqueda...", which DEC-0390(1)
makes "Soy la Nerevarine"; no female text hits. Still unflagged, measured: "eres el que"/"Eres al que" (7
lines), "Bendito seas" (5), "Tú, bendecido" (1), "no seas lo bastante
devoto" (1), the %PCRace article shape (about 15) and
17735163812640212748. Timing, best of 5 in process on the real tree: the
hit rules over 34938 texts take 1.735 s against 1.700 s before; the
whole scan 3.435 s against 3.644 s, within the noise. The
`player-sex-scan` ratchet row rises from 0 to 96.

## TOOL-0423. The scan flags "eres el que", a blessing, "lo bastante" and an article on %PCRace said of the player, and a twin's gendered Choice label (2026-10-21, extends TOOL-0422)

Context: TOOL-0422 left measured shapes said of the player that no
rule took: "eres el que" and "Eres al que" (7 lines), "Bendito seas"
(5), "Tú, bendecido por Azura" (1), "no seas lo bastante devoto" (1,
since the degree words lacked "lo bastante") and an article on %PCRace
after her copula ("eres un %PCRace decente", "Pareces un %PCRace
listo"), which DEC-0398(1) rewords in her twin. A run of the new
rules over every female line also found three twins in "quién eres tú"
(548828339314879592F, 835328303897027160F, 21975313771929414701F) whose
Choice label still said "Soy el Nerevarine en una búsqueda...": `split`
copies the male line's result script, and the scan skips every line
that tests PcSex, so nothing would catch such a label again.

Decision: (1) `tools/checks/player_sex_scan.py#RELATIVE_RE`, the
`relative` rule: a form of "ser" (eres, eras, fuiste, fueras, seas,
serás, serías, has sido), an optional "tú", then "el que", "al que",
"el mismo que" or "quien". Only "ser": "vas al que" and "vienes al
que" name a place. (2) `BLESSED_RE`, the `blessed` rule: "bendito
seas", "tú, bendecido" and "héroe bendecido". A perfect ("te ha
bendecido") never agrees, and a third party ("Airan, bendecido por
Azura", "Bendita sea tu alma", "Benditos sean tu aliento") is not the
player. (3) `PCRACE_RE` and `PCRACE_ADDRESS_RE`, the `pcrace` rule: a
COP2 verb or a claim ("debes de ser", "has demostrado ser"), the degree
words and an optional "que" ("no eras más que"), then "un", "el" or
"uno de los" and %PCRace; and an address set off by punctuation whose
word agrees with %PCRace by `player_sex.race_agreement` ("Sí, tú,
%PCRace feo.", "amiguito %PCRace."). "para" and "sé" do not count, as
in the prophecy rule. (4) DEGREE gains "lo bastante". STOP gains
"contigo" and "conmigo": "Estoy contigo" in two twins' labels was a
`pc1` hit on a pronoun. (5) The scan fails, with one line per id, when
a female twin (`PcSex Equal 1`, `for_female_player`) keeps a `pc1` hit
in its Choice label; a false hit takes a `player-sex-keep` row under
the twin's id. (6) `layers/core/tables/player-sex-words.tsv` gains
"bendito seas", "tú, bendecido", "lo bastante devoto", "eres el que"
and "eres al que". (7) `tools/checks/player_sex.py#unchanged_words`
skips a `pcrace` hit, which `race:` and `left:` already name, and
judges a `relative` hit by its article and pronoun ("el que"), as a
prophecy title.

Rejected: (1) COP2 for the relative rule: "vas al que" and "vienes al
que" take a place. (2) Bare rows "bendecido", "devoto" and "el que":
a third party's "Airan, bendecido", "los devotos del Templo" and "fue
un forastero el que" share the drafted lines. (3) A pcrace rule for
any determiner on %PCRace: "cómo piensa un %PCRace", "Nunca conocí a
un %PCRace que", "cada %PCRace por su cuenta" and Holmar's "tu amigo
%PCRace" are generic or someone else. The third-person mentions of her
("el %PCRace que rescató a mi hija", "ningún %PCRace como tú", "el buen
%PCRace") have no shared anchor; about 10 stay unflagged. (4) Running
every text rule over the female twins: it adds about 12 old false hits
("Durante eras hemos", "a todas luces herético") that the runs already
judged, for one real miss (below). (5) "eres de los que" in the
relative rule: a sibling shape of 3 lines, left for its own measure.
(6) A substring gate of " que" for the relative rule: it let the
pattern run on most lines, and the hit rules took 8% longer; the gate
is "l que", "l quien" and "mismo que".

Consequences: the scan lists 124 lines (Topic 89, Greeting 34, Voice
1), 28 more: pcrace 12, relative 7, blessed 7, and cop2 2 through "lo
bastante" (313982951892930909 and 2235920545589115316, "si eres lo
bastante persuasivo"); 2279283641614131562 and 2376414997533914631
gain a pcrace hit. None of the 28 has a Spanish clip, six filters, a
speaker-sex pair or a protected row; 2300511018106117836 loses the
topic "forastero". A hand check found every new hit said of the
player, including Dagoth Uvil's "¿Héroe bendecido por las estrellas?"
(5562177692283826616), which the words table already drafted, so no
keep row is added. The three "quién eres tú" twins now offer "Soy la
Nerevarine..."; the label is defined only in the six records' own
scripts. `draft` over the 28 swaps every relative and blessed hit and
"lo bastante devoto", and leaves `left:` and `race:` on each pcrace
line and on "lo bastante persuasivo". Still unflagged:
2743228013242411209F, a twin whose "Querida amiga, no seas prestatario
ni comerciante honrado" quotes the speaker's father, for a ruling.
Timing, best of 5 in process over 34938 texts: the hit rules take
1.70-1.76 s against 1.66-1.72 s before. The `player-sex-scan` ratchet
row rises from 96 to 124.

## TOOL-0424. The player-sex scan reads a verdict table: one row per spoken line a sweep judged (2026-10-22, extends TOOL-0389 and TOOL-0423)

Context: the scan's rules (TOOL-0389, TOOL-0420, TOOL-0421, TOOL-0422, TOOL-0423) grew one shape at a
time, each found by hand after a run, and every hand measure found more.
An audit workflow then had readers sweep every unsplit Topic, Greeting,
Persuasion and Voice line the scan did not flag and whose English or
Spanish could concern the player (18684 lines in 44 slices), and a second
agent verified each finding: 826 lines that gender the player and that
no rule took, 49 findings refuted. A critic sampled the 6254 lines the audit's
filter dropped and found 16 more families ("¿Qué necesita el nórdico?",
"¡Un ladrón!", a female speaker's "viajar juntos"). The workflow cost
about 8.1M tokens over 90 agents. A positives-only list would make the
next sweep reread the 17858 lines judged clean, and the owner wants the
regex rules retired once a table holds every verdict.

Decision: (1) `layers/core/tables/player-sex-reviewed.tsv`, read by
`tools/checks/player_sex_review.py`: one row per judged line (plugin, id,
topic, type, hash, verdict, source, words, shape, note). The verdict is
`twin` (the line genders the player and wants a female twin) or `none`;
a twin row names the words that change, a shape and why. The topic
decides only for an INFO id the plugin uses in two topics, as the pair
table's `dialogue` column, so a topic rename leaves most rows valid. (2)
The hash is `player_sex_review.py#review_hash`: the Spanish text and the
result script's Choice labels, through `player_sex.py#digest`. (3)
`tools/checks/player_sex_scan.py`: a twin row whose line no rule flags and
that is not split is a candidate with the rule `audit`
("audit:<words> [<shape>]"; a Choice label's in the choices), whatever its
hash: the writer reads the whole line when it splits it. The usual skips
still apply (split, `SameSex`, a vanilla pair half, the keep list). A row
whose line is split stays and is harmless, so a run need not edit the
table; a row that names no line fails the scan, as a stale keep row does.
(4) A line no rule flags whose row is missing, or whose row's hash is for
another text, is unreviewed unless it is split, given to a male player by
`SameSex`, the English half of a vanilla pair or kept. The scan prints
"N unreviewed lines", and `--unreviewed-out <path>` writes those lines as
JSON Lines in the audit slices' format (`sweep_item`, plus the hash the
next verdict records): the next sweep's input. A none row whose text
changed is unreviewed again, not an error. (5) `tools/checks/runner.py`
records `unreviewed` beside `candidates`, and both have ratchet rows. (6)
`tools/checks/player_sex.py#audit_draft`: after the words table, `draft`
makes each piece of a twin row's words feminine where the draft still
holds it as often as the row says ("(xN)", once by default): a
determiner by its map, a word of three letters or more by its ending
(-o, -os, -ón, -dor), adverbs and fixed nouns kept, a capitalized word
after the first kept unless a determiner other than "del" leads it ("el
Necio" -> "la Necia", "maestro del Gremio" -> "maestra del Gremio"). It
writes "audit:<piece>><feminine>", or "left:audit:<piece>" for a piece it
cannot place or change ("héroe", "jefe de guerra"). (7) The seed: every
slice line (twin if confirmed, none otherwise, a refuted line's note
saying why), the critic and family-check misses verified by hand, the
scan's 124 candidates as twins (source `scan`) and the 38
`player-sex-keep` rulings as nones (source `keep`), so no verdict lives
only in the regex rules or the keep file. Lines only the filter dropped
get no row.

Rejected: (1) A positives-only list of the confirmed ids: a later sweep
could not tell a clean line from an unread one. (2) The pair table's male
hash: it covers prev_id and the filters, and a split moves the prev_id
of the line after it, which would void that line's verdict. (3) Keying
by topic always: `tools/edit/rename_topic.py` does not know the table,
and a rename would fail every row of the topic. (4) Dropping a twin row
from the candidates when its hash no longer matches: a typography fix
would hide a known miss. (5) Leaving the unreviewed count unratcheted:
nothing would then show that an edit voided a verdict; a rise is a
visible diff in the ratchet file, or the commit adds the verdict. (6)
Deriving a whole twin text from the readers' words: the words are free
prose ("mi buen amigo, el", "DETÉNGANLO (lo)"), so the draft swaps only
what it can place and names the rest.

Consequences: of the 826 confirmed lines, 23 became nones: 17 English
halves of a vanilla PcSex pair and 4 lines a `SameSex` filter gives to a
male player only (the scan never lists either), and two bare rank names
under DEC-0390(6) ("eres maestro del Gremio", "quieres ser mago").
The scan lists 1016 lines (Topic 540, Voice 256, Greeting 216, Persuasion
4), 892 through the table: third person 189, address 172, predicate noun
167, predicate adjective 122, participle 67, title 58. 5 have a Spanish
clip, 5 six filters, 3 a `spell-nofix` row, none a speaker-sex pair, and
109 lose a link. 6111 lines are unreviewed (Topic 3512, Voice 2147,
Greeting 377, Persuasion 75). `draft` over the 1016 makes an audit swap
in 671 and leaves a `left:audit` in 59. Timing, best of 7 alternating in
process on the real tree: the scan takes 3.551 s against 3.516 s before.
The `player-sex-scan` candidates row rises from 124 to 1016, and the new
`unreviewed` row starts at 6111. No regex rule is removed; the keep file
stays, though its rulings now also have none rows and it becomes
redundant once the rules retire.

## TOOL-0425. The player-sex verdict table imports a sweep's verdicts (2026-10-22, extends TOOL-0424)

Context: TOOL-0424 seeded `layers/core/tables/player-sex-reviewed.tsv`
with a one-off script, and `player_sex_scan --unreviewed-out` writes the
next sweep's input, but nothing wrote that sweep's verdicts back. A
second hand-made script per sweep would drift from the table's rules
(the shape bucket the scan routes Choice labels by, the row order, how a
line's old row is found).

Decision: (1) `tools/checks/player_sex_review.py#main` gains `import`:
`python3 -m tools.checks.player_sex_review import --slices '<glob>'
--twins <json> --source <name> [--note <text>] [--layer <id>]`. Every
line of the slices (the `--unreviewed-out` format, its hash included)
becomes a row: `twin` where the twins list (`{id, plugin?, topic, words,
shape, why}`) names it, `none` otherwise, with `--note` as its note. (2)
`merge` replaces a line's old row, matched as `Reviewed.find` matches:
by plugin and id, and by topic only where the table or the slices hold
the id in two topics, so a row left behind by a topic rename goes too.
(3) It refuses the whole import, writing nothing, on a twins entry that
is in no slice, matches two plugins without naming one, is listed twice
or lacks words, shape or why, and on a line two slices give two hashes.
(4) A twin's shape goes through `shape_bucket`, the seed's bucket, so a
Choice-label shape becomes `choice label`, which the scan routes to the
labels; free text loses its tabs and line breaks (`one_line`). (5) Rows
keep the seed's order (`order_key`), so an import's diff is only its
rows. The seed script and its drop list are kept in
`docs/evidence/A380/20261022-reviewed-seed/`.

Rejected: (1) A slice field for a none row's note: the slices are the
scan's output, and a reader's notes there would mix with the scan's own
`notes`. (2) Keying the replacement by (plugin, id, topic) always: a
topic renamed since the old row would leave a stale row that fails the
scan. (3) Importing what a valid subset of the twins names and warning
on the rest: a misspelled id would turn a confirmed twin into a none.

Consequences: the editor's three rulings of RUN-A381 went in through
`import` with `--source editor` and an empty twins list. The scan lists
1016 lines; unreviewed falls from 6111 to 6108. The scan is untouched,
so nothing was timed.

The sweep itself is the saved workflow `.claude/workflows/sweep-player-sex.js` (added by the editor in the same commit as this entry). It asks the scan for `--unreviewed-out`, gives each slice of at most 450 lines one reader and one refuter, and imports the confirmed lines as twin rows and the rest of each slice as none rows; a slice with no result is left out of the import and stays unreviewed. It commits nothing. It is the shape of the audit that seeded the table (TOOL-0424) without its filter, since a sweep reads only lines nobody has judged.

## TOOL-0426. One-off verdicts, a zero gate on unreviewed lines, and article agreement in twins (2026-10-22)

Context: after run ps-p9, four spoken lines stayed unreviewed. In RUN-A382
the editor had typed their none rows by hand and guessed the topic of
ids that Bethesda reused in two topics. RUN-A384's apply agent built a slice
by hand to give the undone pairs their none rows. The unreviewed count
was ratcheted, so the limit rose to 4 and the error stayed hidden. And
seven female twins read "a un asesina tan vil" until the verifiers
caught it; no check did.

Decision:

1. `python3 -m tools.checks.player_sex_review none` writes a none row
   for each line it names. It takes plugin, id, topic, type and hash
   from the line as it stands (`tools/checks/player_sex_review.py#locate`,
   `#none_items`). It refuses an id that names no line, an id the plugin
   uses in two topics unless the topic is given, and a split line. A
   twin id that names no line names its restored male line, so a run's
   unsplit list serves after `player_sex unsplit`.
2. A line's old row is replaced by topic whenever the plugin uses the id
   in two topics (`#merge`, `#reused_ids`). Before, the one row of such
   an id was taken for a renamed topic and replaced.
3. `import` and `none` end by printing the lines the scan still finds
   unreviewed, and any stale row (`#report_unreviewed`).
4. An unreviewed line fails the check set
   (`tools/checks/runner.py#metrics`), and its ratchet row is gone. The
   scan names the lines and the commands that judge them
   (`tools/checks/player_sex_scan.py#unreviewed_lines`). It still exits
   0 for them, since a sweep runs it to list them.
5. The `player-sex` gate's rule `article` compares a twin with its male
   line word by word. It fails a masculine determiner that stays,
   unchanged and directly before a word that differs from the male word
   only by a feminine ending, except before a stressed-a noun
   (`tools/checks/player_sex.py#article_agreement`, `#twin_articles`).
   Batch-apply's dry-run fails a twin item by the same rule, against the
   male line in src or in the batch (`tools/edit/batch.py#twin_article_fails`).

Rejected: keeping a ratchet on the unreviewed count, which allows a
rise. Making the scan exit 1, which would break the sweep and drop the
scan's metrics. Giving `unsplit` its own flags to write rows, which
would make two writers of none rows.

## TOOL-0427. A failed check prints its logs, and the vanilla-pair skip needs a matching female line first (2026-10-22)

Context: a failed `player-sex-scan` in `just check` printed only its
metrics. The lines it names were only in its log under the receipt
folder. A look for unsplit lines that share a recording with a split
line showed why some gendered lines escaped the scan and every sweep.
The scan took a line for the English half of a vanilla PcSex pair when
any PcSex line of its topic had the same filters and speaker fields; it
ignored disposition, speaker sex and order. So one Nord "What is it,
lass?" at disposition 50 covered every unfiltered Nord Hello, including
"Get out of here, before you get hurt!" at disposition 0, which a woman
hears. Such lines were neither candidates nor unreviewed. This extends
TOOL-0424 and TOOL-0426.

Decision:

1. Under a failed check's status line, the runner prints its stdout and
   stderr logs (`tools/checks/runner.py#failure_lines`). For
   player-sex-scan it also prints the first few lines the scan names
   (unreviewed lines, stale rows, a twin's gendered Choice label), then
   how many more, counted from the `unreviewed` metric.
2. A line is a half of a vanilla pair when it tests PcSex itself, or
   when a female-player line with exactly its other conditions, speaker
   sex and disposition included, comes before it in its topic
   (`tools/checks/player_sex_scan.py#sex_paired`, `#fires_when`). The
   engine takes the first line that fires, so only then does a woman
   never reach the line.

Rejected: a check keyed on shared recordings (an unsplit line on a split
line's clip). It catches only lines whose clip happens to have a split
line, while the loose pair rule hid lines on every clip.

Consequences: the scan found new candidates a woman hears and neutral
lines to judge, which got none rows (RUN-A386). Over the English
masters, `sex_paired` gives the same pair halves in file order and in
the engine's merged order (`tools/checks/check_esm_reverts.py#merged_topics`).
The scan's time did not change.

## TOOL-0428. The player-sex scan reads only the verdict table (2026-10-22)

Supersedes TOOL-0420, TOOL-0422 and TOOL-0423; amends TOOL-0389, TOOL-0392, TOOL-0394, TOOL-0396, TOOL-0403, TOOL-0409, TOOL-0414,
TOOL-0416, TOOL-0419, TOOL-0424 and TOOL-0426.

Context: the verdict table now covers every spoken line of a split kind
(RUN-A380, RUN-A381, RUN-A382, RUN-A383, RUN-A384, RUN-A385, RUN-A386, RUN-A387, RUN-A388). The scan's regex rules found nothing the table
lacked. They also kept their own ways past the table: a rank-name skip,
a keep list of false hits, and a draft whose word swaps writers had to
undo. The owner wanted them retired.

Decision:

1. `tools/checks/player_sex_scan.py#classify` puts each spoken line in
   one class: split, male only by `SameSex`, English half of a vanilla
   pair, current twin verdict, current none verdict, or unreviewed. Only
   a current twin verdict on an unsplit line is a candidate. A stale row
   of either verdict is unreviewed. A unit test holds the partition.
2. The scan's regex rules, the rank-name skip, the lost-links column,
   `player_sex draft`, `player-sex-words.tsv` and `player-sex-keep.tsv`
   are gone. The keep list's rulings were already none rows.
3. A female twin fails the scan when its Choice labels equal its male
   line's and the male line's twin verdict is about them
   (`tools/checks/player_sex_scan.py#twin_labels_unchanged`).
4. The scan's list and report carry the verdict's words, shape and why,
   so each batch item's flags show the reader's finding.
5. `split` starts a twin as its male line's text when the text column is
   empty, so writers start from the male line.
6. `python3 -m tools.checks.player_sex_review twin` writes twin rows from
   the line as it stands, as `none` does.
7. Parsers whose options share a prefix refuse abbreviations (RUN-A388:
   `--ids` was read as `--ids-file`).
8. `tools/checks/doc_paths.py#once_tracked` lets a live log entry cite a
   file git once tracked. Append-only entries cite the tree of their
   day, and would otherwise block any deletion. Other docs still fail on
   a deleted path.

Rejected: keeping the regex rules as a guard, since they found no line
the sweeps missed after RUN-A382 and their exceptions were a second,
hand-kept verdict list. Computing lost links from the verdict's words,
since knowing whether a link survives needs the feminine form, which is
the draft again; each item's links and the batch-apply and linkmap gates
catch a lost link. Letting DIGEST cite a deleted file, since DIGEST
states the live rules.

Consequences: a twin split before RUN-A380 whose male line has no verdict
row gets no Choice-label check; the old rule flagged none of them. Any
edit to an unsplit spoken line's Spanish leaves it unreviewed until a
verdict covers it, so every pass that edits dialogue must judge its
lines.

## TOOL-0429. The batch workflow judges player sex on the lines it edits (2026-10-22)

Extends TOOL-0345, TOOL-0426 and TOOL-0428.

Context: since TOOL-0426 and TOOL-0428, an edit to the Spanish of an
unsplit spoken line of a split kind changes its review hash. The line is
then unreviewed, and the check set fails until a verdict covers it.
Every pass that edits dialogue would stop there.

Decision:

1. `docs/briefs/player-sex-verdict.md` holds the rules for judging a
   line and the verdict's format. The sweep workflow's readers and
   refuters and the batch workflow's verifiers read it. Each script names
   it as `VERDICT_RULES`, and a test checks both name the same file.
2. The verifier of `.claude/workflows/translate-batches.js` judges every
   DialogueInfo item of a split kind that is neither a female twin nor
   split. It judges the line as its file leaves it, text and Choice
   labels. The verdict goes in the item's verified entry as
   `player_sex`: none, or twin with words, shape and why.
3. `just run finish` writes one entry per edited DialogueInfo line, with
   its verdict, to `tmp/runs/<run>.player-sex.json`
   (`tools/runs/run_loop.py#verdict_lines`). It sets a verdict aside when
   the decided es_new is not the `es_writer` the dispute reported, and
   when one line's items carry two verdicts. It runs
   `player_sex_review run --dry-run` before apply, and a failure blocks
   apply. It runs `player_sex_review run` after the batches and before
   the checks.
4. `python3 -m tools.checks.player_sex_review run` writes a row for every
   plugin copy of each line, hashed on the line as applied
   (`tools/checks/player_sex_review.py#run_plan`). A line whose row is
   still current keeps it, and a verdict that disagrees with that row is
   named, not applied. A line of another kind or a split line takes no
   row (`#needs_no_row`). A line whose field is not the run's text is
   reported, not judged.
5. `run` names the twin verdicts as candidates of a later player-sex run,
   and lists the run's lines the scan still finds unreviewed, with the
   commands that judge them (`#report_run`).

Rejected: a `twin` or `none` call per line, since each ends in a full
scan. Verdicts in the journal's verify result, since disputes there are
keyed by id alone and an INFO id can sit in two topics. Blocking apply on
a missing verdict, since the check set already fails on it and `finish`
names the line.

Consequences: a pass applied with bare `batch-apply` writes no verdicts;
an args file lets `finish` drive it (README.md#the-batch-loop). A
disputed verdict is also set aside when the verifier's `es_writer` quote
is inexact; that line then needs a one-off ruling.

## TOOL-0430. No apply drops the batch verifiers' player-sex verdicts (2026-10-22)

Extends TOOL-0345 and TOOL-0429.

Context: TOOL-0429 left two gaps. A pass applied with bare
`batch-apply` dropped the verifiers' player-sex verdicts and said
nothing. And `just run finish`, the one path that writes them, needed a
hand-written args file for a batch set `just run prepare` did not make.

Decision:

1. `just run finish` takes the chunk paths in place of the args file:
   `just run finish tmp/batches/x.000.json ... [--name <run>]
   [--layer <id>] --apply` (`tools/runs/run_loop.py#read_sources`). One
   JSON object with "chunks" is an args file; otherwise every source must
   be a chunk, a JSON list. The run's name defaults to the stem the
   chunks share (without `.NNN.json`, or `.json` for an unchunked batch)
   and is required when they share none. The layer defaults to the root
   layer. `--name` and `--layer` are refused with an args file, which
   names both. A `.verified.json` is refused, since `finish` finds it
   from its chunk. `--run` stays the draft row's label. The `just run`
   recipe forwards its arguments, so the justfile is unchanged.
2. `batch apply` refuses a real apply of a file in which any item
   carries a `player_sex` verdict, even with `--force`, and names the
   `just run finish` command (`tools/edit/batch.py#verdict_count`). A
   dry run is never refused, so the verifiers' `batch-apply-dry` works.
   `finish` passes `--from-finish` on its real applies.

Rejected: `batch apply` writing the verdicts itself. The set-aside for a
decided dispute compares es_new with the `es_writer` that only the
workflow journals hold (`tools/runs/run_loop.py#verdict_lines`), and
`batch apply` sees one verified file. It would hash a verdict on the
writer's text onto the owner's decided text. It would also lose the
check for two verdicts on one line across chunks, and run the scan once
per chunk. This is not 429's rejected "blocking apply on a missing
verdict": that blocked on verdicts that are absent; this blocks an apply
that would throw away verdicts that are present.

Consequences: a batch set made by hand or by `just batch-extract` goes
through `finish` with its chunk paths; no args file is written by hand.
Hand batches, female-twin chunks and book chunks carry no verdicts and
apply with bare `batch-apply` as before. When a chunk's journal is lost,
`finish --journal <path>` points at it; failing that, a hand
`batch apply --from-finish` followed by one-off `player_sex_review`
rulings is the escape. `tools/runs/apply_run.sh` prints the refusal for
a verdict file but, through its `| tail -1`, still exits 0.

## TOOL-0432. Base-game corrections: the log, the generated plugin and its check (2026-10-22)

Implements DEC-0431.

Context: 431 moves every fix of a vanilla mistake out of core into a log
beside it, from which the build generates a separate plugin, and left
the plugin's name and masters to this entry. An INFO in a later plugin
replaces the whole record
(components/esm3/infoorder.hpp#InfoOrder::insertInfo, references/openmw
f4bec414); an INFO is read under the DIAL before it
(apps/openmw/mwworld/esmstore.cpp#ESMStore::load); the engine matches
masters by name only
(components/esm3/esmreader.cpp#ESMReader::resolveParentFileIndices).
Child layers do not build, release or check, and the commit gate hashes
only core's inputs.

Decision: (1) The log is the core part `corrections`
(`layers/core/tables/corrections.tsv`, docs/tables.md). Each row is one
field: type, id, topic (only for an id in two topics), a field path into
the tes3conv JSON, was and now as JSON, what was wrong, and the
evidence. (2) `tools/build/corrections.py` copies each row's line whole
from the last core plugin that defines it and changes only the logged
fields. It keeps core's prev_id and puts each topic's DIAL first. A row
on a split male line covers its twin, written right after it. Text,
identity, order and flags fields are refused (DEC-0431(6)), and so is any row
whose value in core is not was. It reads core only, since `build` runs
beside `align`. `just build` calls it after the phrase-forms step. (3)
The plugin is `Correcciones (es).esp`
(`tools/layout.py#CORRECTIONS_PLUGIN`). Its masters are the English
masters of the core plugins it copies from, then those plugins with
their built size. `python3 -m tools.layout content` lists it last for a
layer that has a log, so `just release` copies it and writes its
content= line last. It is not a `[[plugins]]` entry. (4) The
`corrections` check (`tools/checks/corrections.py`) runs after `align`.
It requires was to equal the last English master's value, a filter
row's slot to test the same thing in core and the English, every row to
apply, and the plugin to differ from core only in logged fields, with
each split line's twin present. The name is the one exception to
TOOL-0370(1): stripping " (es)" gives no master. The suffix still marks the
file as the project's.

Rejected: (1) A `[[plugins]]` entry in layer.toml: every check would
read the generated plugin as a translation of a master. (2) Committing
the generated JSON: it would go stale when core changes (431 Rejected
(2)). (3) Keeping the English masters' prev_id: core re-chains lines it
split, so the engine would move the line. (4) A name such as
`tes3-es correcciones.esp`, which avoids the TOOL-0370(1) exception but drops
the project's suffix.

Consequences: the first rows are RUN-A391's three PCRace slips (six lines
with their twins). Core's built files are byte-identical. Only
DialogueInfo rows are supported; another type needs its own placement
rules first. LEEME tells the player the last content= line may be
deleted to play the game as it shipped.

## TOOL-0435. Corrections rows that fill an empty filter slot (2026-10-22)

Extends TOOL-0432; implements DEC-0434(3).

Context: a 432 row can only change a value the line already holds, so
the upper bound of DEC-0434(3) needs a new filter. The engine takes
a filter's slot from the first byte of its SCVR rule and tests every
filter of a line, whatever their order
(components/esm3/dialoguecondition.cpp#DialogueCondition::load,
apps/openmw/mwdialogue/filter.cpp#Filter::testSelectStructs,
references/openmw f4bec414). The player-sex split puts PcSex last in
both halves (tools/tree/align.py#pc_sex).

Decision: (1) A row whose was is null adds a filter. Its field is
filters[N], N the number of filters the core line has, so the filter is
appended; on a split line both halves get it after PcSex. (2) now is a
whole filter whose index is a slot from 0 to 5 that neither half and the
English line use. (3) Once all the line's rows apply, another filter of
the line must test the same filter_type, function and variable, so the
new filter only bounds what the line already tests
(tools/build/corrections.py#empty_slot_problem, #ladder_problem). (4)
The corrections check reports a row that breaks this as `empty`, and as
`english` when the master has a filter at that place or in that slot.

Rejected: (1) Renumbering PcSex to put the bound before it, an unlogged
change to a field. (2) Letting a row name any list position or slot,
which can collide with PcSex on a split line. (3) Allowing any new
filter, which would let a row add a design condition rather than fix a
slip.

Consequences: RUN-A395's bounds use it. Core and the player-sex structure do
not change. A row's filters[N] depends on whether core splits the line:
a later split or unsplit of a bounded line fails the corrections check
until the row is renumbered, loudly. Nothing yet flags two filters of
one line sharing a slot index (core's split of 14229176771973728820 gave
PcSex the slot its clothing filter uses); OpenMW reads the index from
the rule, so it is harmless there.

## TOOL-0436. A split's PcSex takes a free filter slot (2026-10-22)

Extends TOOL-0389 and TOOL-0435.

Context: `split` gave PcSex the slot index `len(filters)`. A line whose
filters do not sit in slots matching their list order could already use
that slot: 102 of core's 3669 pairs had two filters in one slot
(14229176771973728820 put PcSex in its clothing filter's slot 1). The
engine reads each filter's slot from its rule (references/openmw
f4bec414, components/esm3/dialoguecondition.cpp#DialogueCondition::load),
so play was unaffected. But the Construction Set expects one filter per
slot, and 435's empty-slot rows must know which slots are free.

Decision: (1) `split` puts PcSex last in both halves' lists, in the
highest slot no other filter uses (tools/tree/align.py#free_slot). This
leaves the low slots to 435's bounds. (2) `align.pc_sex` reads PcSex
last in the list in any slot. (3) The player-sex gate fails a line two
of whose filters share a slot (`slot`) and halves whose PcSex slots
differ (`filters`) (tools/checks/player_sex.py#structure). (4)
`player_sex reslot` moves a colliding PcSex to that slot on both halves;
a row whose male hash was current gets the new hash and keeps its state,
and a protected line needs `--allow-protected`. It repaired the 102
pairs (RUN-A396).

Rejected: (1) The lowest free slot, which would take slot 0 on
14229176771973728820, the slot its corrections row bounds. (2)
Renumbering every pair for uniformity, which churns 3567 sound pairs for
no gain. (3) A slot check over every line of the layer: no unsplit line
shares a slot, and the pair gate already reads the split lines.

Consequences: 435's note that nothing flags a shared slot no longer
holds. A pair's PcSex slot need not equal its list position, so a tool
reads it as the last filter, not by slot number.

## TOOL-0437. The check runner can reuse a check whose inputs are unchanged (2026-10-21)

Context: with the checks side by side (TOOL-0400) and the cheaper
checks of TOOL-0401, TOOL-0405, TOOL-0406, TOOL-0410 and TOOL-0411, a full run of
`just check core` still took about 26 s and 100-113 CPU-s, and nearly
all of that work repeated the last run's: a doc edit, a STATUS row or
one tool fix re-ran 25 checks whose inputs had not moved. An earlier
`open()` trace (TOOL-0400) had shown that each check reads a small,
knowable set of files.

Decision: (1) `tools/checks/trace.py#Recorder` records, in every Python
process of a check job, what the process read and wrote. It uses the
audit hooks for opens, listings, renames, removals and started programs.
It wraps `os.stat` and `os.lstat`, because no audit event covers a probe.
It records `os.environ` reads by name, and at exit the repository
modules in `sys.modules`. The runner sets `TES3ES_TRACE` for each check
job (`tools/checks/runner.py#Pool.run`); `tools/__init__.py` installs the
recorder. Every check and every `python3 -m tools.layout` a recipe runs
imports `tools`. Python's own imports are left out.
(2) At the end of a run whose tree, basis and fingerprint did not move,
`runner.py#remember` saves an entry for each check that executed and
passed (`tools/checks/cache.py#store`, under the layer's tmp
`checks-cache`). The entry keys on: the check's command; the runner's
fingerprint; the environment (`cache.py#environment`: a fixed list, the
`LC_`, `PYTHON` and `TES3ES_` prefixes, and every name a trace saw read);
the content of every file read and module imported, with the justfile;
the names in every directory listed; the kind of every path only probed;
the declared inputs of the programs no trace sees (`cache.py#declared`:
`git ls-files` and HEAD, whose history
`tools/checks/doc_paths.py#once_tracked` reads, for doc-paths; for
spell, hunspell's path and the dictionaries outside the nix store); and the content of every file the
check wrote, with `align`'s tes3conv dumps (`runner.py#declared_outputs`).
(3) A trace that cannot vouch saves nothing (`cache.py#manifest`): a
process that left no record, a trace problem (a listing by descriptor,
`os.system`, a fork, a socket), a program outside `cache.py#SPAWNS`, an
untraced Python child, a file read and then rewritten, a file outside
the basis or a listed directory that changed after the job started, or
a file another check of the run writes that the reader does not wait
for. `build` and the unit tests are never reused (`cache.py#NEVER`).
(4) With reuse on (since TOOL-0440 only in `just check-quick`, never
in the run that verifies a commit), each check's entry is looked up when its turn comes, so a
dependent check sees what `align` just wrote or kept. On a hit the
runner copies the saved logs into the receipt, recomputes the metrics
from them with the current `runner.py#metrics`, and marks the row
`reused_from` with the receipt of the run that executed it. An entry is
never written from a reused row, so `reused_from` always names a run
where the check executed, and every reuse re-checks the whole key: reuse
may chain without a limit. (5) tests/test_check_cache.py changes one
input of each kind (a record file, a new file in a listed directory, a
module, a keep file, a probed keep file, an environment variable, the
fingerprint) and shows the next run executes the check. It pins the
traces that must save nothing, and the programs the check recipes start
from their shell.

The invariant: a reused row means every file the check read, every
directory it listed, every path it probed, the environment it read or
the runner names, the declared inputs of the programs it starts, the
justfile and the runner's fingerprint are byte-identical to an earlier
run in which the check executed and passed, and every file that run
wrote still holds what it wrote. TOOL-0440 keeps a receipt with a
reused row from verifying a commit.

Rejected: (1) A hand-kept list of each check's inputs: it goes stale
silently, and a stale list serves a wrong pass. (2) Keying on the whole
tree, or on the whole environment: any doc edit, or a terminal variable,
would miss everything. (3) Tracing in a separate study run: the inputs
could differ from the run that is reused. (4) Caching `build`: its
tes3conv, rsync and archive tool work out of sight, and its out/ files
and the OPENMW_DATA copy are products, not reports. (5) Caching the unit
tests: they run git in throwaway repositories and child processes no
trace sees; parallel tests (TOOL-0439) make them cheap instead. (6)
Trusting stored metrics: a parser change in the runner would keep stale
numbers; recomputing from the logs costs nothing. (7) An age limit on
reuse: the key re-checks everything each time, and a limit would only
hide a missing input instead of finding it.

Consequences: all reused, a run takes 10.5 s and 15.6 CPU-s
(load 28 from other jobs): the unit tests and `build`. A doc-only change
reruns doc-paths (10.7 s, 13.2 CPU-s, load 12). A tool change reruns
the checks that import the module (typography.py: typography and twins;
17.1 s, 24.0 CPU-s, load 11). A one-record change reruns 19 checks; the
five that read only the aligned table and docs are reused when the table
did not change (29.8 s, 111.5 CPU-s, load 7). Reusing nothing, a run
takes 26.5 s and 100.9 CPU-s (load 36); the recorder costs about 2% per
check (cell-refs 2.12 -> 2.16 CPU-s, median of five). Every metric,
ratchet row, log and tmp/core report of a cold and of a warm run was
byte-identical to the run before the change (RUN-A397). A check that
starts a new program, or a recipe that runs one, must declare that
program's inputs in `cache.py#declared` and `SPAWNS`, or it stops being
reused; tests/test_check_cache.py fails for a recipe. A Python process
that does not import `tools` is not traced, so a check must not run one.

## TOOL-0438. The checks share one parse of the plugin tree (2026-10-21)

Context: after TOOL-0437, a run that reuses nothing still took about
100 CPU-s. About fifteen checks each parsed the same plugin files of the
layer (1 to 1.5 CPU-s apiece), and several parsed the English dumps
again. On a one-record change 19 checks run, so the repeated parse is
paid on the common edit too.

Decision: (1) The runner starts one loader process per run
(`tools/checks/runner.py#Forks`, `tools/checks/zygote.py#Loader`). It
parses every plugin file of the layer into `tools/tree/shared.py`, and
the English dumps when the first check that waits for `align` asks for
them. It then forks one child per check (`zygote.py#serve`). The child
shares the parsed values copy-on-write; the collector stays off
(`TES3ES_NO_GC`) so it does not touch the shared pages. The child takes
its own session and logs and the job's environment, and runs the
check's module as `python3 -m` would (`zygote.py#run_module`).
(2) Every reader of a plugin file asks `shared.py#parsed`, and every
reader of a dump asks `tools/tree/english.py#load`, which asks
`shared.py#english`. A child gets the stored value only on its first ask
and only while the file's size, inode and times are the ones the loader
saw; any other ask reads the file. Outside a forked check the stores are
empty, so each check's command line works as before. A stored value a
child takes counts as a read in its trace (TOOL-0437), and the loader's
own record is saved into each child's trace folder, so the cache key
still covers what the child used.
(3) A check forks only when `zygote.py#plan` can say how: a `python3 -m
tools.*` command, or a `just` recipe that is plain: no dependency,
shebang, quiet mark, `@` or `-` line prefix, attribute other than
`positional-arguments` (`zygote.py#ATTRIBUTES`), or setting that changes
how a line runs (`zygote.py#settled`); each line a `mkdir -p` or, last,
the Python call. The child answers the line's `$(python3 -m tools.layout
...)` in-process and writes the lines `just` would echo, so its logs are
`just`'s. Anything else runs as a subprocess.
(4) A forked check that exits non-zero runs again as a subprocess, so a
failure's logs are the command's own. One ended by a signal fails its
row and does not run again. When the loader dies, every check waiting on
it fails its row; an interrupted run kills the forked children with the
rest (`runner.py#Pool.stop`, `zygote.py#end`, which also signals a child
too new to have its own process group).
(5) `runner.py#PEAK_BYTES` and `LOADER_BYTES` come from the physical
footprint (macOS `proc_pid_rusage`, which charges a forked child only
the pages it copies), not RSS: `align` 1546 MB, the loader 1303 MB, the
heaviest forked check 914 MB (cell-parity). On 10 cores and 32 GB the
runner now starts 8 checks at once instead of 6.

Rejected: (1) A shared cache file of parsed records (pickle or a
database): each check would still pay to deserialize, which costs most
of what parsing does. (2) Threads in one process: the checks are
CPU-bound Python and keep module state; the GIL and their globals rule
it out. (3) Forking every check, recipes included, by running bash in
the child: the child would exec and lose the shared pages. (4) Keeping a
forked failure's logs: a fork can differ from the command in what it
prints at exit (buffers, the collector), and a failure's log is what the
owner reads, so it comes from the command itself. (5) Measuring memory by
RSS: it counts the shared pages in every child and would cap the
workers at the old count.

Consequences: reusing nothing, three alternating pairs at 8 workers took
79.3 to 83.4 CPU-s forked against 99.4 to 119.2 not forked; the wall
times (19.3 to 64.0 s forked, 20.9 to 63.7 s not) follow the load from
other jobs (13 to 52). Every metric, ratchet row, log and tmp/core report
was byte-identical to the cold receipt of TOOL-0437 (RUN-A398). A
new reader of plugin files must use `shared.py#parsed` to gain from the
loader; one that does not stays correct and just parses again. A recipe
that gains a shell feature stops forking and runs as a subprocess;
tests/test_zygote.py pins which commands fork.

## TOOL-0439. The unit tests run in several processes (2026-10-21)

Context: once checks could be reused (TOOL-0437), a run where nothing
changed was the unit tests and `build`, and the unit tests were the
longer: `python3 -m unittest discover -s tests` ran every module in one
process, 12 to 14 s of the 14 to 16 s such a run took. The unit tests
are never reused (TOOL-0437, Rejected 5), so they set the floor of
every run.

Decision: (1) `tools/checks/unit_tests.py` runs the test modules in
worker processes, half the cores by default. Each worker takes one whole
module at a time and loads it as `discover` would
(`unit_tests.py#run_module`), so a module's tests run together, in their
usual order, in one process. (2) The modules go out longest first, by
the time each took in the last run (kept in tmp/unit-test-times.json, a
cache that orders the work and never touches the result); a module
never timed goes first, then by file size. (3) The output is unittest's
report for each module as it ends, then one summary. The exit code is 0
only when every test module in the start directory was loaded and
passed; a failure, an error, an import error or a dead worker fails it.
(4) `tools/checks/runner.py#UNIT_TESTS` runs it, so the receipt keeps
one unit-test row and the commit gate reads it as before.

Rejected: (1) One process per module: about sixty interpreter starts,
seconds of CPU. (2) Fixed groups of modules per process: one slow
module would hold its group's others back; a shared queue lets the
short modules fill in. (3) Splitting below the module, by class or
test: modules keep their own fixtures and order today, and the longest
module (tests/test_checks.py, about 6 s) is no longer the run's longest
job. (4) A third-party runner (pytest-xdist): a new dependency for what
the standard library does.

Consequences: inside a full run, the unit-test job takes 7.2 to 7.6 s
against 19.6 to 23.5 s (load 76 to 101 from other jobs); a run that
reuses every check takes 5.9 to 7.4 s against 13.6 to 16.2 s (load 33
to 55), at about 3.5 more CPU-s for the workers' starts and imports
(RUN-A399). The longest module now sets the floor; split it if it
grows. A test that ends its process (os._exit) fails the run with
"modules not run" instead of ending it silently. Tests that write a
shared path outside their temporary folder would race with each other
now; a search of tests/ found none.

## TOOL-0440. Reuse never verifies a commit (2026-10-21, supersedes TOOL-0437 in part, extends TOOL-0438)

Context: two independent reviews of the reuse cache (TOOL-0437) and the
loader (TOOL-0438) found ways a run could reuse a pass that a fresh run
would not give. The first found six. (1) A forked check's own module was
in no key: `runpy.run_module(alter_sys=True)` puts the old `__main__` back
before the recorder reads `sys.modules`, and the recorder dropped the
opens of Python's imports. (2) A listing and a probe followed symbolic
links, while `Path.rglob` does not descend through one. (3) The declared
`git ls-files` input of doc-paths was sampled at the end of the run, so
staging a document after the check ran bound the old result to the new
index. (4) The recorder dropped the import system's listings, so a new
package that shadows an imported module went unseen. (5) `BASH_ENV` was
in no key. (6) A program was keyed on its path. Those were fixed (RUN-A400),
each with a test in tests/test_check_cache.py#ReviewFindingTests
that failed first. The second review then found eight more, some opened
by those fixes. (1) A module loaded from its byte code was keyed by
neither file. (2) A missing import search path that appears later could
shadow a module. (3) Keys and the startup-file block use the runner's
environment, not the one a recipe exports. (4) An input deleted after the
check read it was saved as a valid "missing" input. (5) The listing
encoding `name@target` let a file named `x@y.json` pass for a link
`x -> y.json`. (6) A declared input changed and restored between the
start and end samples passed. (7) The output check compared modified
times, so a deletion or a replacement with the old time passed. (8)
`/usr/bin/env`, which the shebang recipes start, was in no key.

The pattern is the finding: each fix closes one hole, and a trace sees
only what Python's hooks see, so the cache can never prove it saw every
input. A wrong cache is worse than a slow check, and the commit gate is
where a wrong one costs most.

Decision: reuse never verifies a commit. `just check` executes every
check. Reuse moves to `just check-quick` (`--reuse`,
`tools/checks/runner.py#main`): fast feedback while editing. The commit
gate reads a receipt's rows and refuses one in which any row has
`reused_from` set, or whose rows cannot say (`runner.py#reused`,
`runner.py#gate`); its message names `just check`. The check sits in the
gate itself, so no receipt-level flag can vouch. `--ratchet` refuses the
same receipts (`runner.py#rewrite`). `--fresh` and `TES3ES_NO_REUSE` are
gone: with reuse off by default they would only mislead.

The cheap leaks of the second review are closed anyway, so quick runs
mislead less; each has a test in
tests/test_check_cache.py#SecondReviewTests that failed first. (1) A read
of a repository `.pyc` keys the byte code and its source
(`tools/checks/trace.py#Recorder.tables`). (2) A search path the import
system found no directory at is probed as missing
(`trace.py#Recorder.searched`). (5) A listing is JSON triples of name,
kind and link target (`tools/checks/cache.py#Hashes`). (7) Each output is
hashed as its check ends (`cache.py#completed`, `runner.py#Pool.run`),
and one missing or changed by the end of the run saves nothing. (4) An
input gone since the check read it saves nothing, unless its nearest
directory shows it was absent all along (`cache.py#gone`). (8) Every
interpreter a shebang recipe names is keyed, and for `env` the program it
finds (`cache.py#interpreters`). The entry format is now 3
(`cache.py#VERSION`).

Known limits, left open because the gate never accepts reuse: (3) a
recipe that exports `BASH_ENV` or a PATH is keyed by the runner's
environment, and (6) a declared input changed and restored during a
check passes. Both need a change to today's justfile or a concurrent
edit.

The invariant a reused row claims is unchanged: every file the check read
(byte code with its source), every directory it or the import system
listed, every path it probed (as it saw it, links told apart), every
environment variable it or the runner names, the declared inputs and the
programs (both as they were while the check ran), the justfile and the
runner's fingerprint are byte-identical to an earlier run in which the
check executed and passed, and every file that run wrote still holds what
it held when the check ended. It is a best effort for quick feedback, not
a proof, and nothing that verifies a commit relies on it.

Rejected: (1) Keep reuse in the gate and close holes as reviews find
them: two reviews found fourteen, and nothing bounds the next. (2) Keep
`--fresh` as a no-op: nothing outside old log rows cites it. (3) Close
finding 3 by sampling the environment a recipe exports: the forked and
the `just` paths export differently, and the gate no longer depends on
it. (4) Compare output times more strictly: a replacement can keep its
time, and only content tells.

Consequences: a commit costs a full run (17.2 to 18.3 s wall on this
tree, RUN-A403); a warm `just check-quick core` takes 5.8 to 6.0 s,
running only build and the unit tests. Fresh runs and warm quick runs
gave byte-identical metrics, ratchet rows, logs and tmp/core reports, and
a commit attempted on a quick receipt of the staged tree was refused.

## TOOL-0441. The checks start longest first (2026-10-21, extends TOOL-0400)

Context: the checks that wait for `align` (TOOL-0400) started in
command order, so a long one could start last and end the run. In a cold
run, esm-reverts (about 6 s) started 1.6 s after `align` ended and
finished last. The runner kept no times to order by.

Decision: each executed row of a receipt records its wall time
(`seconds`; the unit-test row too, a reused row none).
`tools/checks/runner.py#past_times` takes each job's time from the
newest of the last `PAST_RECEIPTS` receipts where it executed, and
`runner.py#jobs_for` starts the jobs after `align` longest first. A job
never timed goes before the timed ones, since it may be long; without
times the order is the command order. `align` stays first, because every
other check waits for it. The receipt still lists its rows in command
order.

Rejected: (1) A hand-kept order: it goes stale as checks change. (2)
Ordering by the critical path through the `after` graph: the only
dependency is `align`, so longest first gives the same order. (3) The
times of the last receipt alone: a warm run reuses most rows and times
none of them.

Consequences: cold forked runs, three alternating pairs, took 26.3,
22.3 and 18.5 s ordered against 23.3, 32.8 and 20.9 s in command order
(load 11 to 21 from other jobs). At equal load the last check after
`align` ended at 16.2 s instead of 18.5 s (RUN-A401). `variety`,
about 16 s and running beside `align`, now bounds a cold run; making it
faster is the next gain there.

## TOOL-0446. A split in a renamed topic relinks a later plugin's follower (2026-10-22, extends TOOL-0389)

Context: `player_sex split` refused 307481458477726961@Ascenso, Vedam
Dren's "Eres el gran maestro de la Casa Hlaalu, %PCName.", which run
ps-p13 held (RUN-A409, RUN-A410). Tribunal (es)'s 26392230222764727173
also names it as its prev_id, and 389(2c) refuses that shape. 389 reasoned
that a later plugin's line that keeps its master's prev_id stays in place
(references/openmw f4bec414,
`components/esm3/infoorder.hpp#InfoOrder::insertInfo`). That holds only in
a topic an English master holds under the same id. "Ascenso" renames
"Advancement" (`layers/core/topics.tsv`), so no master holds it, and the
engine reads every line of it as new. A line whose prev_id is the male
line then lands right after the male line, between the halves. Leaving our
own follower at the male line did not help either: esm-reverts' merged
order put 26392230222764727173 between the halves anyway. The same thing
happens to a male line whose only follower is in a later plugin: `split`
allowed it, and only esm-reverts' `split_order` would have caught it at
`just check`.

Decision: (1) `tools/checks/player_sex.py#renamed_topics` reads the
rename registry. A topic is renamed when its Spanish id is no English
topic's id. `layer_index` stores the set in `Index.renamed`. (2) In a
renamed topic, `split` also points the twin's way each later plugin's line
whose prev_id is the male line (`player_sex.py#relinked`). It leaves out a
later redefinition of one of the male line's own followers, which 389(2b)
still refuses. `unsplit` points the later lines that name the twin back
at the male line (`player_sex.py#later_led`). Both write those files and
refresh the hash of a pair whose male line only moved
(`player_sex.py#current_rows`). (3) The gate's `order`
(`player_sex.py#later_conflicts`) reports a later line in a renamed topic
that still names the male line. It also reports a later line that names
the twin in a topic a master holds, so the cross-plugin link is allowed
only where (2) makes it. (4) The ps-p13 hold is split: Tribunal (es)'s
26392230222764727173 now names 307481458477726961F, and the merged order
is the male line, its twin, 26392230222764727173, 2805147082959621558,
26003290602717310479. esm-reverts reports 0 drift.

Rejected: (1) 389's Rejected (2), which kept a later plugin's line off the
twin because Tribunal (es) does not master Morrowind (es). That reason
does not hold in a renamed topic. Its line already names the male line,
which exists only in Morrowind (es)'s copy of the topic. Without Morrowind
(es) loaded, the line falls to the end of the topic whether its prev_id
names the male line or the twin, so the relink adds no dependency. The
English order is kept: the master put the line ahead of the male line's
own followers, and a line pointed at the twin lands ahead of them too.
(2) Leaving the male line's own followers at the male line when a later
plugin follows it. That works in a topic a master holds, where the engine
keeps them in place behind the later line. In a renamed topic,
esm-reverts showed the later line between the halves anyway. (3) Rewording
the line neutrally: Vedam Dren names her rank, and DEC-0444(1) makes
it hers. (4) Reading the masters to decide whether a topic is held: the
registry already pairs every Spanish topic with its English one, and
reading it costs about 7 ms.

Consequences: the scan lists 0 candidates, and the ratchet row falls from
1 to 0. On 3805 pairs, the gate reports nothing new: no existing pair in a
renamed topic has a later follower. `player-sex` CPU time is unchanged
within noise (index plus check, two runs each: 4.68 and 4.80 s before, 4.96
and 4.59 s after, with other jobs loading the machine).

## TOOL-0448. One token per cite, and a gate that holds it (2026-10-22, extends DEC-0447)

Rule: a log heading reads `## DEC-NNNN.` or `## TOOL-NNNN.`; every cite in
a live file is one such token or `RUN-A###`, and `just cites`
(`tools/checks/cites.py`) fails a malformed or dead token and any retired
spelling. `tools/edit/rename_cites.py` did the one-time rewrite. A
history-note block is exempt, and `just digest` fails a log with no entry.

Why: a parser that matched the old headings would pass on nothing after
the rename, and a cite left in the old spelling hides from
`git log -S`. A gate makes the rule hold for every later deletion
(plan/261022-1259/D14).

Rejected: exempting the header note by line numbers (they move); checking
the tests (fixtures name old spellings on purpose); a regex sweep without a
dry run (it could not report the cites it left).

## TOOL-0449. Size budgets ratcheted, orphans gated (2026-10-22, extends DEC-0447)

Rule: `just sizes` measures the bytes of STATUS.md and DIGEST.md, the
DIGEST lines over 400 characters and the log entries over 150 words (body
only, to the next `##` heading). Ratchet rows hold them; the final caps
wait in `tools/checks/sizes.py` for plan/261022-1259's last commit.
`just orphans` fails on any evidence file, brief or plan that no live file
cites and no open plan holds, a folder cite keeping what is under it, so a
commit that orphans a file deletes it in the same commit.

Why: fixed caps would fail until the compaction ends. Orphans were 0, and
deleting with the last cite needs no sweep (plan/261022-1259/D1, D14).

Rejected: a plan with no Commit progress counted as open (nothing in it
shows pending work); counting the heading in an entry's words (it is the
entry's name and supersedes list); folder roots such as `docs/evidence/`
as cites of everything under them.

## TOOL-0450. Record notes are pinned and gated (2026-10-22, extends DEC-0447)

Rule: a `_note` sits on its chain's original line, in the first plugin
holding it (`tools/tree/notes.py`), beside a `_note_pin`: the hash of the
English and Spanish text and script literals of every line that shows
the note. `just notes` fails a stale, missing or orphan pin, a note on a
copy, one over 300 characters, and one repeating a keep row's reason
(equal once folded, or a difflib ratio of 0.85). `just ctx` and
batch-extract show the note and the matched terms' reasons; a batch
item's `rationale` writes the note, and apply refuses a changed noted
line that returns none.

Why: an unpinned note goes stale unseen, and a reason no tool shows
reaches nobody (plan/261022-1259/D6, D7).

Rejected: keying the pin on plugin, type and id (INFO ids repeat across
topics); re-pinning on apply without a rationale (it certifies a stale
note); a substring keep repeat (it flags added evidence).

## TOOL-0451. The term index is untracked and a rationale documents a term (2026-10-22, extends DEC-0447)

Rule: `just term-index` writes the term-to-decision index to
`tmp/<layer>/term-index.md`; nothing tracks or checks it. A term row has
no `historical_decision_refs`. A term with provenance "documented" needs a
nonempty `rationale`; its `decision_refs` may be empty, and each one it
lists must name a live DECISIONS entry. An override still needs a reason
and a decision ref.

Why: the tracked index was 330 KB of generated text whose heading links
broke on any heading edit, and git keeps the old refs. A term-only reason
can then leave DECISIONS without leaving its term invalid
(plan/261022-1259/D10).

Rejected: deriving provenance from the rationale, which would relabel the
partial terms whose limitations are still open.

## TOOL-0452. A run lives in git, and `run finish` drafts its commit subject (2026-10-22, extends DEC-0447)

Rule: STATUS keeps no run log and the run-log archive is gone. `just run
finish` prints a draft commit subject ending in `(RUN-A###)` and a body
line with the run's counts; the number is `--run`, else one past the
largest run id in git log (`tools/runs/run_loop.py#next_run_id`). The run's
commit carries that subject, so `git log --grep RUN-A###` finds it.

Why: the run log was 200 KB of STATUS and retold each commit
(plan/261022-1259/D9, E4). Counting from git log needs no second list to
keep in step.

Rejected: a commit-msg hook that demands the token (plan/261022-1259/RI6);
a separate counter file, a second copy of what git log holds.
