# STATUS.md

The working board of the project: what is in flight, what is done, what is
queued and what was deferred. ROADMAP.md keeps the pass-level view and the
done tests; DECISIONS.md keeps the why. This file is the one place any agent
reads first to know where things stand, and the one file subagents are
expected to edit when they finish or defer something. Update it in the same
commit as the work. Plain ASCII except Spanish text.

## Current position (2026-09-09)

Run47 is applied and validated: bm-quest-17, BM_Missionary part 1, 28 targets
independently accepted with no corrections or disputes. It changes 22 text
fields in three files and retains six responses. Full quest context restores
the terrain, elapsed time, ongoing abuse, sarcasm and overdue-return meaning.
Five missing English matches were researched manually. Two explicit spelling
allowances preserve Erich's mock crying and contemptuous diminutive. No
companions, lost-topic exceptions or implementation changes. Final advisory
scan: 23 checked, five missing-English skips, zero findings, 65 mapping gaps.
The baseline sacarme candidate is not usable by Mirisa; no link repair claimed.
DECISIONS 127 and scratch/20260909-run47-review.md hold the audit. Operative
evidence: tmp/runs/run47/application1/, checks1/ and completion.json.
All required checks and complete-run pass: zero lint name/prose, type, spelling
and variety findings; all four plugins build. Do not reapply. Durable progress:
722/1456 required complete, 734 remaining, 189 optional. Next: run48,
bm-quest-18 (BM_Missionary part 2, 27 targets).

Run46 is applied and validated: bm-quest-16 plus Svenja's hunting-order menu,
five targets, four accepted, one verifier correction and no disputes. All five
text fields change in one file. Full context restores why another hunt would
be futile, clarifies trophy/pelt wording and corrects Svenja's feminine role.
The verifier retains mi señoría for players of either sex. Two exact lobos
overlap decisions allow the consistent species phrase lobos de la nieve;
these are not diagnosed missing English links. Final combined advisory scan:
five checked, zero findings, 65 mapping gaps remain explicit. DECISIONS 126
and scratch/20260909-run46-review.md hold the audit. Operative evidence:
tmp/runs/run46-expanded/application1/, checks1/ and completion.json.
All required checks fully passed, as did complete-run: zero lint name/prose,
type, spelling and variety findings; all four plugins build. No implementation
or allowance changes. Durable credit: 721/1456 required complete, 735 remaining,
189 optional. Do not reapply. Next: run47, bm-quest-17 (BM_Missionary part 1).

Run45 is applied and validated: bm-quest-15 plus two Ingmar journal companions
and one Svenja victory twin, 40 targets, 36 accepted, four verifier corrections
and no disputes. It changes 38 text fields across six files and retains two
barks. Full context fixes Ingmar's rite/accusation/treasure, Svenja's role and
mead timing, and Jastal's books. The advisory diagnostic found three existing
Udyrfrykte links lost to del/el contraction; all three are restored naturally.
Final spoken review: 38 checked, zero findings, 65 mapping gaps remain explicit.
Two exact accidental-link decisions and one source-settled journal text
amendment; no allowance or implementation change. DECISIONS 125 and
scratch/20260909-run45-review.md hold the audit. Operative evidence:
tmp/runs/run45-expanded/application4/, checks1/ and completion.json.
All required checks and complete-run pass: zero lint name/prose, type, spell
and variety findings; all four plugins build. Durable completion credits one
unit: 720/1456 required complete, 736 remaining, 189 optional. Do not reapply.
Next translation: run46, bm-quest-16 (four Thirsk hunting-order responses).

Source-bound contextual pairing choices are implemented (DECISIONS 124).
The two prior full-context reviews now enable nieve/snow and Imperial @ley#/
Imperial law in advisory detection. Full source bytes, candidate membership
and cell evidence must still match; stale choices remain unresolved.
Diagnostic unmapped names fall to 65 (normal alignment remains at 72).
Run44 reports 17 species-wording candidates, reviewed as non-actionable snow-bear
armor/pelt references; run39 retains its real ancestry-link defect. No prose
changes. All 315 tests and required checks pass: tmp/checks/reviewed-pairing1/.
Next: resume translation run45, bm-quest-15, with this diagnostic as a review aid.
Keep its remaining gaps and incidental word matches explicit; no blocking rule.

Conservative advisory recovery is implemented (DECISIONS 123). Five previously
unmapped names now participate in missing-link detection, with exact copy/INFO
provenance and unclaimed English membership retained. Normal alignment still
has 72 unmapped names; diagnostic coverage leaves 67. The all-English-copy
ambiguity check refuses nieve (snow/Thirsk) and Imperial @ley# (Imperial law/
Apelles Matius), despite their settled full-context identities. Run44 stays at
26 checked, zero findings; run39 stays at 14 checked and the real ancestry defect.
All 308 tests pass. All required checks pass: tmp/checks/cell-recovery1/.
Next: decide whether explicit, input-bound reviewed correspondence evidence is
worth adding for these two structural ambiguities; keep detection advisory.
Translation remains run45, bm-quest-15; 719/1456 required units complete.

Full-topic review confirms all seven new cell-based correspondences and the
peregrinaje replacement (DECISIONS 122). All 78 Spanish responses have unique
normalized counterparts; Imperial @ley# covers only Bloodmoon's Skaal response.
Alcohol's 43 responses were independently reviewed, including translated Choice
labels with unchanged mechanics. Evidence: scratch/20260908-cell-pairing-context-review.md.
Existing prose defects are recorded below for their queued quest reviews.
No production changes; required checks remain passing and fresh. Next: bounded
advisory recovery for unmapped names with complete, unique INFO correspondence;
keep replacements explicit and preserve source/copy boundaries and ambiguity.
Translation remains run45, bm-quest-15; 719/1456 required units complete.

Cell-based advisory suggestions are implemented (DECISIONS 121). Reports keep
normal findings, origins and coverage unchanged while showing source/grid
witnesses, rejected correspondences, candidate scores and explicit replacements.
The corrected replay finds 93 agreed exterior labels, ten per-copy candidates
(seven previously unmapped names), one pilgrimage replacement and eight remaining
unpaired copies. Bear/wolf ties remain visible. All 305 tests pass. Final replay
evidence: tmp/cell-pairing-run{39,44}-final.json; run39 retains the ancestry defect.
All required checks pass in tmp/checks/cell-pairing2/: zero lint name/prose,
type, spell and variety findings; all four plugins build. The first receipt
was invalidated by the interior-flag correction and is superseded.
Next: review the seven newly suggested topic pairs and the pilgrimage replacement
against complete source context before promoting recovery into normal matching.
Translation remains run45, bm-quest-15; no prose or completion credit changed.

Exterior-cell correspondence evaluation is complete (DECISIONS 120). Grid
witnesses support all three snow-topic cell labels. In-memory exact-label
normalization gives seven previously unpaired topics structural counterparts,
but also changes peregrinaje's reused-ID pairing; bear/wolf ties remain.
Evidence: scratch/20260908-cell-pairing-review.md. No production changes;
existing required checks remain passing and fresh. Next: expose separate
cell-based suggestions with source/grid evidence and explicit replacement
warnings, preserving normal origins and findings. No global alignment change.
Translation remains run45, bm-quest-15; 719/1456 required units complete.

Advisory pairing failure evidence is implemented (DECISIONS 119). Reports
retain unmapped_topics and add reasons, signature counts and scored English
candidates, including duplicate-copy indices. Matching decisions are unchanged.
All 298 tests pass, including five new behavioral tests. Run44 reproduces the
68/2/2 audit breakdown and zero findings; run39 retains its real ancestry defect.
Evidence: tmp/topic-pairing-tests.log and tmp/topic-pairing-run{39,44}.json.
All required checks pass in tmp/checks/topic-pairing-diagnostics1/: zero lint
name/prose, type, spell and variety findings; all four plugins build.
Next: evaluate validated cell-name correspondence against nieve/snow and
ambiguous counterexamples. Translation remains run45, bm-quest-15.

Missing-topic pairing audit is complete (DECISIONS 118). Of 2102 live topic
names, 72 are unpaired: 68 tied best candidates, two below threshold and two
without remaining signature overlap. nieve has regenerated INFO IDs and three
translated cell filters; accounting for those cells makes snow the unique 5/5
candidate in a research-only comparison. Filename changes are not the cause.
Evidence: scratch/20260908-topic-pairing-review.md. No implementation or prose
changed; run44 required checks remain passing with no stale inputs/changed logs.
Next: expose pairing failure reasons and candidate scores in the advisory
report, then evaluate validated cell correspondence without guessing ties.
Translation remains run45, bm-quest-15; 719/1456 required units complete.

Run44 is applied: bm-quest-14, 26 independently accepted targets, 17 text
changes and nine retentions in one file. Full custom-armor context restores
pelts, prices and made-to-order wording. One exact source-settled nieve
exception corrects the species grammar; no companion or allowance change.
Evidence: tmp/runs/run44/ and scratch/20260908-run44-review.md (DECISIONS 117).
All required checks and complete-run pass: zero lint name/prose, type, spell
and variety findings; all four plugins build. The first durable completion
record credits this bound unit, and generated progress reports 719/1456 required
units complete, 737 remaining. The existing 293-test implementation suite is
unchanged; no implementation changed in this translation run.
The advisory diagnostic has zero paired-topic candidates but lists 72 unmapped
topics, including nieve. Investigate that mapping gap before interpreting a
clean candidate list as complete coverage. Next translation: run45, bm-quest-15.

Creature-aware missing-link diagnostics are implemented (DECISIONS 116).
The 123-target replay now leaves only the reviewed Korst runtime candidate;
nine creature false positives join the two Athellor suppressions. The run39
writer still reports the real ancestry defect. Known creatures require explicit
speaker IDs and ignore NPC-only filters; conflicting/deleted actor kinds stay
unknown. JSON v2 exposes actor_profiles with kind. No translations changed.
All 293 tests pass, including four new creature behavior tests; evidence:
tmp/missing-topic-links-creature-tests.log. All required checks pass in
tmp/checks/missing-topic-links-creature1/: zero lint name/prose, type, spell
and variety findings; all four plugins build. Replay reports:
tmp/missing-links-creature-{sample,run39-writer}.json.
Next: use the advisory diagnostic in the next translation run, reviewing runtime
candidates manually. Do not expand into general script evaluation or enforcement
on this sample alone. Translation remains run44, bm-quest-14.

Broader missing-link review is complete (DECISIONS 115): 123 current targets
from runs 38-43 yield nine creature-speaker false positives and one candidate
that depends on ignored cell/quest/local conditions. No prose correction is
warranted. The tracked review lists all findings and primary engine evidence:
scratch/20260908-missing-topic-links-review.md. Documentation only; the existing
289-test suite is unchanged and the required-check receipt remains passing,
with no stale inputs or changed logs (tmp/missing-links-sample-check-status.json).
Next: recognize known Creature actors conservatively and require an explicit
speaker ID on their topic responses; replay this sample and the run39 writer defect.
Keep runtime eligibility advisory. Translation remains run44, bm-quest-14.

Missing-topic diagnostics now use agreed NPC race/class/faction (DECISIONS 114).
The run 39 writer replay retains only the real ancestry defect; its corrected
verifier has zero findings. Both retain the two suppressed false positives and
Athellor's known attributes for inspection. Missing/conflicting attributes stay
unknown; no load-order or quest/script eligibility is inferred. No translations
changed and no blocking rule was added. All 289 tests pass, including five new
NPC behavior tests (tmp/missing-topic-links-npc-tests.log). All required checks
pass in tmp/checks/missing-topic-links-npc1/: zero lint name/prose, type, spell
and variety findings; all four plugins build.
Next: review a broader diagnostic sample before deciding on more rules or
any enforcement. Translation remains run44, bm-quest-14; launch is deferred.

Read-only missing topic candidates are implemented as `just missing-topic-links`
(DECISIONS 113). The run 39 writer replay reports three candidates; its corrected
verifier reports two. Review confirms the ancestry defect and identifies both
remaining candidates as false positives from unresolved named NPC attributes.
Evidence: scratch/20260908-missing-topic-links-review.md and
tmp/missing-links-run39-{writer,verified}.json. No translations changed or
blocking check added. All 284 tests pass, including eight new diagnostic tests
(tmp/missing-topic-links-tests.log). All required checks pass in
tmp/checks/missing-topic-links1/: zero lint name/prose, type, spell and variety
findings; all four plugins build.
Next: resolve known NPC attributes in the diagnostic and review its findings
again. Launch automation is deferred as optional. Translation remains run44,
bm-quest-14; queue credit is unchanged.

Automatic progress projection is implemented as `just progress-report`
and `--write` (DECISIONS 112). The generated queue combines an explicit
editorial baseline with immutable ledger credit; exact Git record bytes resolve
commit cells after commit. Existing manual history and deferred items stay intact.
The real baseline preserves 718 required units complete, 738 remaining and
189 optional units; bm-quest-14 remains next. No translations changed.
All 276 tests pass, including ten progress tests; evidence:
tmp/progress-report-tests.log. All required checks pass in
tmp/checks/progress-report1/: zero lint name/prose, type, spell and variety
findings; all four plugins build. Remaining run-loop infrastructure: agent launch
integration and special application operations. Future runs should record
completion, refresh progress, commit, and refresh again to resolve the commit.

Durable completion history is implemented as `just completion-ledger record`
and `status` (DECISIONS 111). New records require fresh validation and bound
unit coverage. Saved history survives later source changes and removal of
temporary artifacts; overlapping runs count units once per frozen-plan hash.
Exact retries preserve the original record, while changed requests fail.
All 266 tests pass, including 13 new ledger tests; evidence:
tmp/completion-ledger-tests.log. All required checks pass in
tmp/checks/completion-ledger1/: zero lint name/prose, type, spell and variety
findings; all four plugins build. No translations changed or historical runs
backfilled. Next: automatic STATUS/queue projection and commit lookup, with
existing manually recorded progress preserved. Translation remains run44,
bm-quest-14; another translation trial is not required before that increment.

Bound frozen-unit coverage is implemented (DECISIONS 110). New preparations
preserve exact selected rows and extracted target membership through review,
application and completion. Completion now lists units and fills the draft's
unit count without giving companions extra credit. Legacy runs report coverage
unavailable. The plan-selection fingerprint race is fixed.
All 253 implementation tests pass, including nine new coverage tests.
Evidence: tmp/coverage-tests.log. All corpus checks pass in
tmp/checks/unit-coverage1/: zero lint name/prose, type, spell and variety
findings; all four plugins build. No translations changed. Next infrastructure:
persistent completion records, then automatic STATUS/queue and commit
bookkeeping. Translation queue remains bm-quest-14 (run44); further translation
trials are not required before continuing the infrastructure.

Run 43 is applied and validated: bm-quest-13 plus nine explicit bear-armor response twins,
35 independently accepted targets, no corrections or disputes. All 35 text
fields change across two files. Full quest, NPC, price-list and script context
restores pelts, prices and made-to-order details while preserving equipment
variants and identical shared responses. No spelling allowance or application
exception. Operative evidence: tmp/runs/run43-expanded/; tracked audit:
scratch/20260908-run43-review.md; DECISIONS 109. Initial run43 is preparation
and research only. Do not reapply. Next: bm-quest-14 (run44).
All required checks and complete-run pass with application1/checks1: zero
lint name/prose, type, spell and variety findings; all four plugins build.
No implementation changed; the previously passing 244-test suite was not rerun.

Run 42 is applied and validated: bm-quest-12, ten independently accepted targets, no
corrections or disputes. Five text fields change across three files; five
already sound passages remain unchanged. Full context clarifies dead horkers,
Dulk's completed mission and the descent through Salón del Banquete. One exact
Almalexia-only topic exception is recorded; no companions or spelling allowance.
Operative evidence: tmp/runs/run42/; audit: scratch/20260908-run42-review.md;
DECISIONS 108. Do not reapply. Next translation: bm-quest-13 (run43).
All required checks and complete-run pass with application1/checks1: zero
lint name/prose, type, spell and variety findings; all four plugins build.
No implementation changed; the previously passing 244-test suite was not rerun.

Run 41 is applied and validated: bm-quest-11 plus one explicit alternate-branch prophecy twin,
21 targets, 20 accepted, one punctuation correction and no disputes. Exactly
21 fields change across five files. Full quest context restores Dulk's loyalty,
Krish's takeover intent and the red moon in both branches. The new spelling
diagnostic caught lamebotas before application; an explicit reviewed allowance
was settled before application1, avoiding the recovery run40 needed.
Operative evidence: tmp/runs/run41-expanded/; audit:
scratch/20260908-run41-review.md; DECISIONS 107. Original run41 is preparation
and research only. Do not reapply. Next translation: bm-quest-12 (run42).
All required checks and complete-run pass with application1/checks1: zero
lint name/prose, type, spell and variety findings; all four plugins build.
No implementation changed; the previously passing 244-test suite was not rerun.

Proposed spelling diagnostics are implemented as `nix develop -c just
spell-batch FILE...` (DECISIONS 106). Check new writer/verifier results before
registration and final proposals before application preflight. Unknown words
carry exact target locations; allowances stay explicit and final corpus checks
remain required. Generated handoffs include this step. The run40 replay catches
exactly redecorar without its allowance and passes with the current rules,
without applying any text. Next translation remains bm-quest-11 (run41).
All 244 tests pass, including 12 diagnostic tests. Evidence:
tmp/spell-batch-tests.log, tmp/spell-batch-run40.json and
tmp/spell-batch-trial/without-allowance.json. The latter also exercises a
quoted batch filename through the real just recipe.
All required checks pass in tmp/checks/spell-batch1/: lint name/prose,
typecheck, spell and variety report zero; all four plugins build.

Run 40 is applied and validated: bm-quest-10 plus one explicit prophecy twin, 22 targets,
20 accepted, two verifier corrections and no disputes. It changes 20 text
fields across seven files and keeps two unchanged. Full Castle Karstaag and
Bloodmoon context restores both prophecy branches, Krish's takeover account
and Dulk's alibi while preserving their voices. One exact seguridad exception
removes an unrelated Security-skill match. Operative evidence:
tmp/runs/run40-expanded/; audit: scratch/20260908-run40-review.md; DECISIONS 105.
Initial run40 is preparation and research only; no old approvals were reused.
Do not reapply this run. Next translation: bm-quest-11 (run41).
One valid redecorar spelling allowance was needed. Operative application2
binds it; application1/checks1 remain the failed first attempt. Recommended
next infrastructure: validate proposed spellings before source application.
All required checks and complete-run pass with application2/checks2.
No implementation changed; the previously passing 232-test suite was not rerun.

Explicit direct-agent handoffs are implemented as `run-state task --chunk PATH`
(DECISIONS 102). Eligible write/verify chunks receive complete instructions,
original/current input hashes, a brief and state binding, and the exact writer
parent. Full English context and independent verification are required. Agent
assignment, new output paths and result registration remain with the orchestrator.
All 232 tests pass, including 13 new behavioral tests (`tmp/task-packet-tests.log`).
Required checks pass in `tmp/checks/task-packet1/`.
The live handoff in `tmp/runs/next-action-trial1/verifier-task.json` binds the
22-target mechanical writer; all artifact hashes and unchanged state bytes were
checked. No agent was dispatched and no translation approval or credit is claimed.
Next: use the generated handoffs for fresh translation run 38, `bm-quest-08`.

Read-only next-work recommendations are implemented as `run-state next`
(DECISIONS 101). Each chunk reports write, verify with an exact writer parent,
resolve named outstanding decisions, blocked, or ready. Only an entirely ready
run recommends preflight. Historical/stale evidence blocks work; the command
does not launch agents, infer approvals or inspect application receipts.
The structural trial in `tmp/runs/next-action-trial1/` progresses from write
to verify against a mechanical unchanged writer and preserves state bytes.
It applies nothing and earns no unit credit. All 219 tests pass, including
18 new behavioral tests (`tmp/next-action-tests.log`); all required checks pass
in `tmp/checks/next-action1/`. Launch integration remains next; translation
queue stays at `bm-quest-08`.

Atomic alignment publication is implemented (DECISIONS 100). Table and candidate
outputs are staged and replaced individually; ctx binds candidate suggestions
to the exact table snapshot and warns/omits mismatches. Twin caches use actual
row content and atomic replacement. Interrupted publication retains complete
files, with candidate recovery by rerunning alignment. All 201 tests pass,
including 13 new behavioral tests (`tmp/atomic-publication/tests-final.log`).
The full-corpus trial read five complete snapshots during publication of 45,352
fields, retained identical table bytes and left all 8,850 source files unchanged
(`tmp/atomic-publication/result.json`). All required checks pass in
`tmp/checks/atomic-alignment1/`. No translations changed. Next: `bm-quest-08`;
launch and automatic bookkeeping remain pending.

Run 37 is applied and validated: `bm-quest-07` plus three explicit BM_Draugr journal
companions, 25 independently accepted, no corrections or disputes. All 25
fields change across 12 files. Full quest context restores Aesliip's story,
the lake-fire omen and the journal chronology; one missing English line was
recovered with the translated cell filter accounted for. The exact-link helper
recorded two source-supported exceptions after preflight refused each drop.
Evidence: `tmp/runs/run37-expanded/`; audit: `scratch/20260908-run37-review.md`;
DECISIONS 99. All required checks and complete-run pass. Do not reapply this
completed run or use the initial run37 preparation.
Next translation: `bm-quest-08`. The overlapping ctx lookup that saw a partial
table during expanded preparation motivated the atomic publication fix above.
The lookup was retried successfully before review.

Exact-link registration is implemented as `run-state amend-links` (DECISIONS 98).
It records an explicit target/link decision against unchanged reviewed text,
checks the actual dropped-topic set and requires declared source evidence or
owner authorization. Fresh review, current-parent and atomic-save checks retain
exact retries. Books are excluded because they do not use dialogue hyperlinks.
All 188 tests and required checks pass (`tmp/amend-links-tests.log`,
`tmp/checks/amend-links1/`). The fresh structural trial
in `tmp/runs/link-amendment-trial1/` fails preflight before its amendment, passes
afterward and retries without changing state bytes. It applies nothing and earns
no unit credit. Run 37 has now used the helper for two actual reviewed drops.

Direct-result registration is implemented as `run-state record` (DECISIONS96).
Ordinary writer/verifier results no longer need handwritten specs; verification
names the exact writer event reviewed. Existing validation, conflicts and
atomic persistence remain intact. The just recipe now preserves quoted
arguments. All 171 tests and required checks pass (`tmp/record-result-tests.log`,
`tmp/checks/direct-record1/`). The fresh mechanical trial in
`tmp/runs/registration-trial1/` registers one unchanged writer result, retries
idempotently and correctly reports missing verification. It applies nothing
and earns no unit credit. Run 36 has now used this helper for actual writing and independent review (see below).

Filename maintenance: 640 source filenames now preserve Spanish letters
(DECISIONS 94). File contents and all four built plugins are byte-identical
to the pre-rename versions; full ESP decode/split/join/rebuild also passed.
Evidence: `tmp/spanish-filenames/`. Earlier path-bound receipts retain their
original paths; prepare future runs from the current tree.
All 156 tests pass; lint, typecheck, build, spell and variety pass. Logs are
under `tmp/checks/spanish-filenames/`; its combined receipt records the
sandbox-blocked Nix cache access, followed by a successful standalone
`nix develop -c just spell` rerun (0 unknown words).

Pass 6, "Naturalness in prose" (ROADMAP). Morrowind dialogue is done
(runs 1-25), and Tribunal dialogue and journals are done (runs 26-30).
Bloodmoon has started: runs 31-44 complete `bm-quest-01..14`; voice units remain optional.

Run 36 is applied and validated: `bm-quest-06` plus one explicit journal companion,
30 accepted, four verifier corrections and no disputes. It changes 30 fields
across seven files and keeps four unchanged. Full quest context restores
Thormoor's sleeplessness and the Ristaag preparations; two missing English
lines were recovered by exact topic/signature matches. One unmatched directions
line stays unchanged with corroborating quest evidence. The new record helper
registered both writer/verifier pairs; one exact-link amendment permits the
unrelated robado match to disappear (DECISIONS 97). Operative evidence:
`tmp/runs/run36-expanded/`; audit: `scratch/20260908-run36-review.md`.
All required checks and complete-run pass. Do not reapply the run or use the
initial run36 preparation.

Run 35 is applied and validated: `bm-quest-05`, 36 independently accepted
and no corrections/disputes. It changes 30 fields across six files and keeps
six unchanged. Full Carius disappearance and unfiltered NPC context restores
meaning while preserving Gaea's and Saenus's differing suspicions. One exact
link amendment corrects Tharsten's collective voice (DECISIONS 95).
Fresh alignment/application use the renamed Spanish source paths; the filename
audit found no missing aligned paths or obsolete full paths in live tooling.
All required checks and complete-run pass. Evidence: `tmp/runs/run35/`;
audit: `scratch/20260908-run35-review.md`. Do not reapply this run.

Run 34 is applied and validated: `bm-quest-04` plus four explicit dialogue
twins, 27 accepted and no corrections/disputes. It changes 25 fields across
seven files and keeps two unchanged. Full Ulfgar/Sovngarde and cure-quest
context supports the rewrites; two missing English lines were recovered by
exact dialogue signatures. One deliberate spelling allowance preserves
Ulfgar's interrupted death utterance (DECISIONS 93). The new --companions
path prepared all added targets and retained one frozen-unit credit.
All required checks pass. Operative evidence: `tmp/runs/run34-final/`;
audit: `scratch/20260908-run34-review.md`. Do not reapply earlier preparations.

Run 33 is applied and validated: `bm-quest-03` plus one explicitly reviewed
Ristaag invitation twin, 29 accepted and zero corrections/disputes. It changes
22 fields across three files and keeps seven unchanged. The existing exact-link
amendment handles the accidental asesinado link without a manual source edit
(DECISIONS 91). Evidence: `tmp/runs/run33/review-state.json`, application/check
receipts and completion report; audit: `scratch/20260908-run33-review.md`.
One frozen unit is complete; the companion earns no extra unit credit.
All required checks pass. Do not reapply either chunk.

Run 32 is applied, validated and recognized by `just complete-run`: one
28-target chunk (`bm-quest-02`), 28 accepted by an independent Codex verifier,
no corrections or disputes. It changes 21 text fields across five files and
keeps seven records unchanged. Full quest context restores the underwater
castle entrance directions and reconciles in-batch NPC name references
(DECISIONS 90). No application exception or out-of-batch sweep was needed.
All required checks pass. Evidence: `tmp/runs/run32/`; review and infrastructure
inventory: `scratch/20260908-run32-review.md`. Do not reapply this run.

Run 31 is applied and validated: one 25-target chunk, 25 accepted by an
independent Codex verifier, no corrections or disputes. It changes 21 text
fields and keeps four greetings unchanged. Six missing English sources were
recovered and checked; two narrow application exceptions are in DECISIONS 86.
Lint, typecheck, spell and variety report 0, and all four plugins build.
Review and infrastructure inventory: `scratch/20260908-run31-review.md`.
Shared evidence, pre-apply report and application/check receipts:
`tmp/runs/run31/`. This run is complete; do not reapply it from live status.

Run 30 is applied: 20 greeting/journal chunks (582 entries), all 16 disputes
resolved, and 14 related terminology records swept. The owner approved
"El afortunado" for Gaenor's quest and "Llama Verdadera" for Trueflame
(DECISIONS 82-84). Codex completed the last three verifiers directly after
Claude credits ran out. Lint, typecheck, spell and variety report 0; build
passes, and all 89 tests pass. The final review is
`scratch/20260908-run30-adjudication.md`; application receipts and final
batches are under `tmp/runs/run30-final/`. Do not resume the old workflow.

Run preparation, result collection and shared review-state registration/reporting
are implemented and tested. `just run-state` accepts historical Claude reports
and direct agent results, tracks exact content bindings and adjudications, and
reports unfinished work. The mixed run 30 replay is in
`tmp/runs/run30-shared1/`: all 20 reviews and 582 targets, reconciled counts,
and zero unresolved disputes after importing the recorded decisions. It remains
historical evidence, not authorization to reapply the run (DECISIONS 85).

Infrastructure stopping point: run 32 completed the full project-owned path:
preparation, direct writer, independent verifier, review registration,
`just apply-reviewed`, `just run-checks` and `just complete-run`. The completion
report correctly recognizes the intended source transition while original
review status retains its preparation basis. STATUS and queue bookkeeping
remain editorial; the draft's unit count was checked against the frozen plan.
Launch automation and special application operations remain pending. The
quoted-NPC-ID `just ctx` issue found in run 32 is fixed: arguments containing
spaces or apostrophes now reach the context tool intact. Run 33 also exercised
the exact-link exception and a separately reviewed companion through combined
application and completion. `prepare-run --companions FILE` now replaces
manual companion extraction and manifest construction with fresh source
extraction, explicit reasons, deduplication and separate counts. It preserves
the original run and gives no extra frozen-unit credit (DECISIONS 92).
The live preparation-only replay is `tmp/runs/companion-trial1/`; it correctly
requires fresh writing and verification for both chunks. All 150 tests and
required checks pass (`tmp/checks/companion-preparation2/`).
Run 34 then used this companion path for four related records in fresh
translation work, with matching review/application/check evidence.
Ordinary direct result registration uses `run-state record` (DECISIONS 96).
Exact-link decisions for unchanged reviewed dialogue use `run-state amend-links`
(DECISIONS 98); explicit specs remain for text amendments and superseding attempts.
Launch/bookkeeping automation remains pending. Next translation:
`bm-quest-08`. Run 36 completed actual direct-result registration, and the
remaining exact-link spec wrapper now has a supported command.
Older source/rule-bound receipts retain their original snapshots;
the tooling change does not authorize reapplying completed runs.
The plan is `plans/wip/pass6-run-loop.md`; the format is `docs/run-state.md`.

The loop for one run (about 50 units, 55 minutes, one 5-hour window holds
at most two):

    just prepare-run run44 bm-quest:14:14  # fresh units, deduplication, saved manifest
    # Workflow translate-batches with args {chunks:[...], brief:"scratch/20260904-prose-brief.md", what:"...", writer:"opus"}
    # disputes: the "type":"result" lines of the workflow journal; dump them to tmp/runNN-disputes.json
    # an Opus review agent decides each dispute, patches the verified files, appends "## Run NN" to scratch/20260904-prose-disputes.md
    # dry-run every chunk; apply; --force only for the records the reviewer listed (accidental links)
    # sweeps the reviewer recommends, glossary rows, prose-ok rows, spell-allow rows
    just run-checks  # sequential checks, full logs, thresholds and source-bound receipt
    # DECISIONS entry for anything reaching more than one record; update this file; commit "fix(prose): ... (pass 6 run NN)"

If a workflow dies with "You've hit your session limit", resume it with the
same script path, run id and args after the reset: finished chunks replay
from cache. Verified files written before the failure are complete and
usable; only their dispute report is lost, so scan their "note" fields.

## Run log

| run | scope | units | accepted | corrected | disputed | commit |
|---|---|---|---|---|---|---|
| infra-25 | source-bound reviewed topic choices; two accepted, stale evidence refused; DECISIONS 124 | | | | | (this commit) |
| infra-24 | complete unique cell-based advisory recovery; five names, preserved copy evidence and ambiguity; DECISIONS 123 | | | | | (this commit) |
| infra-23 | conservative Creature recognition and explicit speaker IDs in missing links; DECISIONS 116 | | | | | 9cdaec4f |
| infra-22 | added `just fetch-references`: ignored shallow OpenMW stable checkout; initial fetch, repeat refresh and local-change guard verified; translation queue unchanged | | | | | (this commit) |
| infra-21 | reviewed 123-target missing-link sample; creature and runtime boundaries; DECISIONS 115 | | | | | 39123af2 |
| infra-20 | conservative named NPC attributes in advisory missing links; DECISIONS 114 | | | | | 92bfeef2 |
| infra-19 | advisory missing topic candidates; run39 replay and false-positive review; DECISIONS 113 | | | | | e4edcf63 |
| infra-18 | generated queue and ledger run log with exact Git commit lookup; DECISIONS 112 | | | | | 3698636f |
| infra-17 | durable completion history and unique frozen-unit credit; DECISIONS 111 | | | | | 479cfbd0 |
| infra-16 | bound frozen-unit extraction coverage through completion; DECISIONS 110 | | | | | ff36c186 |
| infra-15 | proposed batch spelling diagnostic before application; explicit allowances and final checks retained (DECISIONS 106) | | | | | dc554e0d |
| infra-14 | explicit writer/verifier task handoffs with bound artifacts and full-context instructions; 232 tests and all checks pass (DECISIONS 102) | | | | | 2b7f4667 |
| infra-13 | read-only next-work recommendations with exact parents, unresolved targets and stale/conflict handling; 219 tests and all checks pass (DECISIONS 101) | | | | | dda1226b |
| infra-12 | atomic alignment files, snapshot-bound candidates and content-bound atomic twin caches; 201 tests and all checks pass (DECISIONS 100) | | | | | adccec31 |
| infra-11 | exact-link decisions for unchanged reviewed dialogue; fresh parent, exact drops, authority and idempotent retries; 188 tests and all checks pass | | | | | d1177b43 |
| infra-10 | direct result registration with explicit verifier parent, fresh evidence and quoted arguments; 171 tests and all checks pass | | | | | bc26ab5f |
| filenames | preserve Spanish letters in 640 filenames; identical content/build bytes, full round trips and 156 tests pass (DECISIONS 94) | | | | | be2261fb |
| infra-9 | explicit source-extracted companions during fresh preparation; 150 tests and all checks pass; run33 preparation-only replay | | | | | bf0327ef |
| infra-8 | preserve quoted ctx IDs and source paths; 139 tests and real NPC lookups pass; all checks pass (`tmp/checks/ctx-quoting1/`) | | | | | 5dd926fd |
| infra-7 | completion evidence join and read-only STATUS draft; 138 tests and live checks pass (`tmp/checks/completion-runner1/`) | | | | | adeeea0f |
| infra-6 | reviewed dialogue/book application, exact link decisions, atomic files and resumable receipts; isolated run31 fixture passed; 129 tests and live checks pass (`tmp/checks/application-runner1/`) | | | | | (this commit) |
| infra-5 | sequential checks runner with logs, thresholds, source binding and read-only status; 114 tests pass; live checks pass (`tmp/checks/run31-runner1/`) | | | | | (this commit) |
| infra-4 | shared run review evidence across Claude and direct agent work; mixed run 30 replay; 102 tests pass | | | | | (this commit) |
| infra-3 | isolated pass 6 preparation and saved verifier-result collection; launch/apply automation remains pending | | | | | adbeba63 |
| terms-follow-up | reconcile eight Bloodmoon journal titles with approved terms and live Tribunal copies (DECISIONS 81); lint/typecheck/spell 0, build clean | | | 8 | 0 | (this commit) |
| infra-2 | structured term store: scoped JSON authority, lookup, exact exceptions, audited migration and safe name fixes; no translation edits | | | | | 04dcc4ee |
| infra-1 | structured term store: field provenance and scoped identity | | | | | e1093d1b |
| 1 | main quest mw-mq-01..14 | 14 | | | | beb71769 |
| 2 | main quest mw-mq-15..28 | 14 | | | | 973ec294 |
| 3 | main quest mw-mq-29..42 (first Opus writer) | 14 | | | | a8ecb80a |
| 4 | main quest mw-mq-43..56 | 14 | | | | 0b49768d |
| 5 | main quest mw-mq-57..70 | 14 | | | | cb612efa |
| 6 | main quest mw-mq-71..74, journal 01..07 | 11 | | | | 89675549 |
| 7 | side quests mw-quest-001..014 | 14 | | | | b10f264c |
| 8 | side quests mw-quest-015..028 | 14 | | | | 9bb5bbbf |
| 9 | side quests mw-quest-029..042 | 14 | 448 | 18 | 9 | 46315575 |
| 10 | side quests mw-quest-043..056 | 14 | 384 | 13 | 8 | bb284e38 |
| 11 | side quests mw-quest-057..070 | 14 | 407 | 24 | 14 | f680c8a6 |
| 12 | side quests mw-quest-071..084 | 14 | 442 | 30 | 6 | 9cf91748 |
| 13 | side quests mw-quest-085..098 | 14 | 439 | 22 | 18 | 008848ab |
| 23a | generic topics mw-topic-176..200 | 25 | 750 | 60 | 22 | 8758dc07 |
| 23b | generic topics mw-topic-201..225 | 25 | 806 | 62 | 16 | efdc4687 |
| 24 | generic topics mw-topic-226..255 | 30 | 821 | 61 | 15 | 86bc334a |
| 25 | persuasion mw-persuasion-01..16 | 16 | 445 | 11 | 3 | 2667fadc |
| 26 | Tribunal quests tr-quest-01..24 | 24 | 624 | 47 | 19 | ff27c3e7 |
| 27 | Tribunal quests tr-quest-25..48 | 24 | 539 | 29 | 15 | 1eab773b |
| 28 | Tribunal topics tr-topic-01..24 | 24 | 677 | 48 | 24 | 19883e51 |
| 29 | Tribunal topics tr-topic-25..48 | 24 | 687 | 47 | 23 | (next commit fills) |
| 30 | Tribunal greetings tr-greeting-01..07 and journals tr-journal-01..13; DECISIONS 82-84 | 20 | 519 | 47 | 16 | (this commit) |
| 31 | Bloodmoon bm-quest-01; direct Codex trial, DECISIONS 86; all checks clean | 1 | 25 | 0 | 0 | (this commit) |
| 32 | Bloodmoon bm-quest-02; full-path trial, DECISIONS 90; all checks clean | 1 | 28 | 0 | 0 | 613f1f5c |
| 33 | Bloodmoon bm-quest-03 plus one Ristaag invitation twin; DECISIONS 91; all checks clean | 1 | 29 | 0 | 0 | 5de79cbf |
| 34 | Bloodmoon bm-quest-04 plus four dialogue twins; DECISIONS 93; all checks clean | 1 | 27 | 0 | 0 | 11c3afc1 |
| 35 | Bloodmoon bm-quest-05; DECISIONS 95; all checks clean | 1 | 36 | 0 | 0 | 0db1721a |
| 36 | Bloodmoon bm-quest-06 plus one curse journal companion; DECISIONS 97; all checks clean | 1 | 30 | 4 | 0 | 764a0f9b |
| 37 | Bloodmoon bm-quest-07 plus three strength-test journal companions; DECISIONS 99; all checks clean | 1 | 25 | 0 | 0 | 1d3f925f |
| 38 | Bloodmoon bm-quest-08; generated writer/verifier handoffs; DECISIONS 103; all checks clean | 1 | 19 | 3 | 0 | 13ce7d72 |
| 39 | Bloodmoon bm-quest-09 plus refusal companion; DECISIONS 104; all checks clean | 1 | 14 | 1 | 0 | ddc60095 |
| 40 | Bloodmoon bm-quest-10 plus prophecy twin; DECISIONS 105; all checks clean | 1 | 20 | 2 | 0 | 237d7e6d |
| 41 | Bloodmoon bm-quest-11 plus prophecy twin; early spelling allowance; DECISIONS 107 | 1 | 20 | 1 | 0 | aff54ae2 |
| 42 | Bloodmoon bm-quest-12; Castle Karstaag siege, dead horkers and exact topic exception; DECISIONS 108 | 1 | 10 | 0 | 0 | 53d79176 |
| 43 | Bloodmoon bm-quest-13 plus nine armor-response twins; DECISIONS 109 | 1 | 35 | 0 | 0 | 43517357 |
| 14 | side quests mw-quest-099..112 | 14 | 383 | 41 | 6 | 687c710e |
| 15 | side quests mw-quest-113..126 | 14 | 405 | 34 | 15 | 0c1fdc24 |
| 16 | side quests mw-quest-127..142 | 16 | 455 | 29 | 11 | de061fa9 |
| 17 | side-quest journals mw-quest-journal-01..41 | 41 | 1242 | 119 | 34 | 04134b81 |
| 18 | greetings mw-greeting-01..54 | 54 | 1357 | 98 | 49 | c4ba7e6e |
| 19 | generic topics mw-topic-001..050 | 49 | 1394 | 119 | 40 | abdb4894 |
| 20 | generic topics mw-topic-051..100 | 50 | 1519 | 137 | 50 | d653ec68 |
| 21 | generic topics mw-topic-101..150 | 50 | 1489 | 126 | 42 | c0127376 |
| 22 | generic topics mw-topic-151..175 (writer: Codex CLI, retired; verifier Opus) | 25 | 555 | 177 | 28 | ddebc3c6 |

Runs 1-8 predate the counts in the run headers; their details are in
`scratch/20260904-prose-disputes.md`. The unit partition is frozen in
`scratch/20260904-prose-plan.tsv` (written once by `just prose-report
--write-plan`); do not regenerate it mid-pass, unit membership would shift.

## Queue and recorded completions

<!-- pass6-progress:start -->
Generated by `just progress-report --write`; editorial history and ledger credit.

Required units: 722/1456 complete; 734 remaining. Optional units remaining: 189.
Next required unit: bm-quest-18.

| Family | Remaining | Next unit | Priority |
|---|---:|---|---|
| bm-quest | 48 | bm-quest-18 | required |
| bm-journal | 34 | bm-journal-01 | required |
| bm-topic | 23 | bm-topic-01 | required |
| bm-greeting | 5 | bm-greeting-01 | required |
| bm-persuasion | 1 | bm-persuasion-01 | required |
| cq-journal | 44 | cq-journal-01 | required |
| books | 579 | book-bk_bm_stockcert | required |
| mw-voice | 143 | mw-voice-001 | optional |
| tr-voice | 21 | tr-voice-01 | optional |
| bm-voice | 25 | bm-voice-01 | optional |

Ledger run log (older runs remain in the manual log above):

| run | scope | units | accepted | corrected | disputed | commit |
|---|---|---:|---:|---:|---:|---|
| run44 | Bloodmoon bm-quest-14: snow-bear custom armor orders | 1 | 26 | 0 | 0 | e3fd30920bdb |
| run45-expanded | Bloodmoon bm-quest-15 plus two Ingmar journal companions and one Svenja victory twin | 1 | 36 | 4 | 0 | ac1a9137474a |
| run46-expanded | Bloodmoon bm-quest-16 plus Svenja hunting-order menu companion | 1 | 4 | 1 | 0 | e61f83f7b8b3 |
| run47 | Bloodmoon bm-quest-17, BM_Missionary part 1 | 1 | 28 | 0 | 0 | pending commit |
<!-- pass6-progress:end -->

## Deferred items

Each has an owning DECISIONS entry; close it by doing the work, updating the
entry's status with a new entry (never edit an old one) and removing the row.

- BM_Missionary journal (DECISIONS 127, queued bm-journal-08): title
  El misionero perdido misgenders Mirisa (English 1993326604289994235;
  female NPC mirisa). Review with stage 10's over-a-month absence,
  stage 50's over-three-week captivity and stage 100's safe return.
  Run47 reviewed spoken dialogue only; no journal credit is claimed.

- Cell-pairing review prose findings (DECISIONS 122): Glaciar de Mortrag
  ES222958101825330773 / EN26098147251684223764 turns reported collapse news
  into direct hearing; review with BM_WildHunt, bm-quest-37..39. Alcohol
  ES23081155911142610798 / EN12337293053027529039 reverses "don't have any more"
  into "tendrás un poco más"; review the Choice 3 refusal with BM_Morale,
  bm-quest-21..24. That review should also restore the alcoholic sense of spirits
  in ES3002219667257447001 / EN2662419136307604715; the tracked audit links
  the repeated calques/typos. Correspondence approval did not approve this prose.

- BM_Falmer100/30751120132903932323 (DECISIONS 104, queued bm-journal-07):
  restore that the identification of the Snow Prince as Falmer is Athellor's
  conviction (English "he's convinced"), not an independently established fact.
  No dependency on the completed run39 dialogue; review with the full journal.

- Cursed captain topic labels (DECISIONS 97): eterno despertar describes
  sleeplessness, and mi único amigo refers to female Oddfrid. Correct topic
  labels and linked prose together through rename_topic.py; preserve their
  functional links until that separate reviewed operation.

- Topic-collision triage (DECISIONS 64): `nix develop -c just
  topic-collisions` lists lines that hyperlink a common-word topic id. Policy:
  a proper name or item that is a Spanish word gets a qualified id ("ruinas
  de Vas" done; "tanto" the Akaviri dagger and "ceder" (English "yield", entry 68) are the next candidates), a verb or
  function-word topic takes a noun form when the English allows ("servir",
  "encanta"), content words that link their own concept are accepted in
  `topic-collisions-ok.tsv`. "Fondo" for Background is also a poor rendering
  and should become "Antecedentes" or similar in the same triage. About 175
  topics to look at; an Opus agent pass.
- "mujer sabia" casing (DECISIONS 63): follow the English's own case; the
  corpus has 91 lowercase to 41 capitalized to reconcile.
- "killing" versus "asesinato" in the law and honor lines (run 21): the
  seven Redoran/Hlaalu/Temple lines now say "asesinato vil" for "foul
  murder" but still render "killing" as "asesinato"; "homicidio" or "matar"
  is the distinction the English draws. Revisit when `mw-topic-151..255`
  reaches the murder topics, or as a small sweep.
- Cell casing "Vivec, Oficinas del Canónigo" versus "Oficinas del canónigo"
  in prose (run 21 note): pending the casing pass.
- Books: the two heartwight books (DECISIONS 66, prose-ok rows), the
  Helseth dinner address, "glorifica" versus "honra", epithets, month
  names, truncated books (earlier book-pass notes in
  `scratch/20260904-book-disputes.md` and `scratch/20260904-book-oneoffs.md`).
- Voice units: optional, not planned.

## Open owner calls

- Should `scripts/protect.py` skip topics whose Dialogue record is DELETED
  ("saber", "Nords")? Recommendation: yes; nine of run 29's eleven forced
  records were forced only by dead topics, and every future "hazme saber"
  pays the same toll (DECISIONS 78(1)). Rejected: forcing each unit by
  hand, which hides the real speaker-test drops among the noise.


- Topic id "vampiro de ceniza" is singular; the English prose is always
  plural, and the English id "ash vampire" links inside "ash vampires",
  which Spanish cannot do. Recommendation: rename the id to "vampiros de
  ceniza" with scripts/rename_topic.py and let the ~12 invariable plurals
  ("los vampiro de ceniza") read naturally; the singular mentions (Dagoth
  Uthol "el Vampiro de Ceniza", the creature descriptions) would then stop
  linking unless reworded. Rejected: keeping the singular id and the
  determiner-only plural, the holding position of DECISIONS 73(4).

## Conventions worth remembering

- Sweeps keyed on an English word must check the speaker and the English of
  every hit (DECISIONS 55, the honey lesson). Replacing "el X" inside "del X"
  needs a word-boundary aware pattern (the "dla señora" slip of run 21).
- `--force` on a batch apply is only for links the reviewer listed as
  accidental (DECISIONS 54, 67); a topical link is never forced away.
- Twins: identical English and filters get identical Spanish; a single
  out-of-batch twin is swept to the faithful reading rather than matched.
- Two processes never write `src/` at once: a review agent patches only
  `tmp/batches/*.verified.json`; sweeps and renames wait for the workflow.
- Subagents never edit ROADMAP.md, DECISIONS.md, GUIDELINES.md, README.md
  or justfile, never `git add` or commit, never run `just lint` or `just
  align` while the orchestrator might. They may and should edit this file.
