# Run 30 dispute adjudication (complete)

All sixteen disputes are resolved and the run is applied to src/. The final 20 batches and 14-record terminology sweep are listed in `tmp/runs/run30-final/application-files.json`; preflight logs and application receipts are beside it. Earlier verifier files and reports are historical snapshots.

## Decisions

- 2658211338272011690 (resolved): Verifier: report to a location means presentarse, not submit a report. DECISIONS 78(2) permits removing a mistranslation-born link.
- 2272532113259665328 (resolved): Third rendering: recast the praise as me sirves tan bien y con tanta lealtad; preserves Almalexia's relationship and praise without masculine player agreement (DECISIONS 77(7)).
- 13514253082346028041 (resolved): Third rendering: retain Gaenor's sarcastic affection with con lo mucho que te aprecio, avoiding both masculine amigo and unnatural querida amistad. Use idiomatic a manos tuyas and remove the comma before the question.
- 939879761689631433 (resolved): Third rendering: Todo salió describes the date outcome; trabajo invents an assignment as grammatical subject. Remove the unsupported link under DECISIONS 78(2), also in the two failed-date siblings. Drop the male-only greeting vocative.
- 183220155172256086 (resolved): Writer: dejó mi servicio is understandable service/employment language. The alternative is a preference, not a demonstrated defect; preserve it and the matching renewal entry.
- 9600323391971825337 (resolved): Verifier: restore Arena robot, the original sentence-case quest title. The brief explicitly forbids re-casing those titles; topic matching is case-insensitive.
- 17969196652566912378 (resolved): Writer: campeón de los cacharros maintains the journal family and the quest's rendering of clutter. Eight related chatarra dialogue uses were reviewed and swept to the same rendering.
- 3165715463534531776 (resolved): Writer: cubiertos de plata imperial is understandable here and preserves the protected imperial form. No settled term requires the alternative word order; retain the defensible writer version.
- 2236516992277824129 (resolved): Writer: servir a Vivec y difundir su palabra is natural and faithful to the religious commitment; the alternative parse does not justify a correction.
- 2666018666762628612 (resolved): Verifier: entrar a is already the Mexican tie-break in DECISIONS 76(7). Apply it to both outcome entries; corpus majority is not authority.
- 2639234031414822333 (resolved): Owner approved El afortunado after full quest review; DECISIONS 82.
- 1549740701351017690 (resolved): Writer: the restructured coordinated alternatives need no replacement comma. The brief bans literal double dashes, not grammatical rewriting.
- 13939280921716627324 (resolved): Third rendering: Denunciaron la ejecución como un crimen matches the English, the brief and the sibling. Neither proposed insertion of a written informe is supported. Remove that mistranslation-born link under DECISIONS 78(2).
- 1528186272159130154 (resolved): Writer: avisarle a alguien and ayudarlo have different grammatical constructions; using both is not inconsistent or a leismo error.
- 2364417248242112556 (resolved): Verifier: correct to Fedris Hler. English dialogue 670117236176892167 and 848132832549217153 explicitly says report back to Hler; 2473522454227912742 is his receipt of the report. The journal's Drin contradicts the functioning quest.
- 1695570725107486 (resolved): Owner approved Llama Verdadera (DECISIONS 83). The topic was renamed with rename_topic.py and all nine prose mentions aligned with the existing weapon names. The full quest context gives no royal meaning supporting Llama Real.

## Gaenor title: fuller context

The initial recommendation of El prodigio used the five journal entries but had not examined all dialogue. After the owner questioned that scope, all 31 Gaenor dialogue/journal records, both NPC definitions, scripts, ability and amulet were read. The owner approved the revised recommendation, El afortunado (DECISIONS 82).
Gaenor describes being down on his luck as unusual, promises repayment because of his excellent luck, and attributes wealth, influence and an undefeated fighting streak to good fortune. His gaenor_abilities record grants Fortify Luck 500. These support the existing writer's luck-centered title. No claim about an external cultural allusion is established.
Full text evidence: tmp/runs/run30-adjudication/gaenor-full-context.json.

## Validation and reviewed overrides

All 21 application files were preflighted before serial application. Seven
reviewed topic-link drops in four chunks required --force; the exact failure
set was checked before applying (DECISIONS 83-84):

- greeting-02: 2658211338272011690 drops informe (report to the plaza means presentarse).
- greeting-04: 939879761689631433, 22641128031748513574 and 1390398751530823726 drop trabajo (the date working out is not work performed).
- journal-03: 21811258015411882 drops diamante (diamond pattern means rombos); 168302404413426767 drops enano (the dinnerware is vajilla dwemer, not a board game).
- journal-08: 13939280921716627324 drops informe (reported as a crime does not establish a written report).

The 14-record sweep covers six out-of-batch Trueflame mentions and eight
Champion of Clutter mentions. Both terms are registered in the structured
store. One exact diamond-pattern exception records the geometric sense.
One decomposed accent was normalized to NFC for ESP encoding.

Read-back verified 596 target fields against the final batches. Lint reports
0 divergences and 0 reserved-word misuses; typecheck, spell and variety
report 0. All four plugins build, and all 89 tests pass. Final logs and
receipts are under `tmp/runs/run30-final/`. No spell allowlist additions.

Reviewer totals before adjudication are 519 accepted, 47 corrected and 16
disputed across 582 entries. Accepted counts in three original reports
were overstated by five in total; the counts here are derived from input
membership and the unique corrected/disputed IDs (DECISIONS 83).

Tribunal dialogue and journals are complete. Bloodmoon is next; no new run
has been launched. STATUS.md and ROADMAP.md record this stopping point.
