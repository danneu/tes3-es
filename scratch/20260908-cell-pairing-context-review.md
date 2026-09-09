# Full-topic correspondence review (2026-09-08)

Review against ce3a0aef. Scope: seven newly suggested topic names and the
peregrinaje replacement. This establishes correspondence, not prose acceptance,
runtime link eligibility or completion credit. No source or alignment edits.

## Evidence and method

Complete English and Spanish topic copies were collected from the masters and
src in tmp/cell-pairing-context/topics.json. Source/master SHA-256s are bound in
hashes.json and rechecked unchanged. record-pairs.json lists every Spanish INFO
and its unique English counterpart after exact, witnessed speaker_cell
normalization. All other signature fields remain exact. Representative just ctx
lookups are retained in ctx.txt; missing English in existing alignment is why
this review reads the full masters directly.

The root reviewed the seven smaller correspondences. A separate direct agent
reviewed all 43 alcohol/booze responses and their result scripts. No wording
proposal, batch approval or owner taste decision is involved.

## Findings

| Spanish topic | English topic and master | Spanish responses | Correspondence |
| --- | --- | --- | --- |
| Glaciar de Mortrag | Mortrag Glacier, Bloodmoon | 8 | Confirmed: regional glacier descriptions, collapse rumors and Carius's reaction |
| Imperial @ley# | Imperial law, Bloodmoon | 1 | Confirmed only for the Skaal guard response; a partial English topic copy |
| lago Fjalding | Lake Fjalding, Bloodmoon | 5 | Confirmed: lake location, ice, horker mating and strange events |
| hombres lobo | werewolves, Bloodmoon | 9 | Confirmed: changing sightings, Carius, Company and regional reactions |
| alcohol | booze, Bloodmoon | 43 | Confirmed independently: full response membership, selectors and Choice mechanics |
| nieve | snow, Bloodmoon | 5 | Confirmed: work, All-Maker gift, export joke, surplus, white/wet |
| lobos | wolves, Bloodmoon | 6 | Confirmed: sacred hunters, taming story, packs, disease and white wolves |
| peregrinaje | pilgrimage, Morrowind | 1 | Confirmed replacement for pligrimage; the Ashlanders filter is decisive |

Across all eight, 78 Spanish INFOs have unique normalized-signature counterparts.
All selected English INFOs are claimed once. Seven correspondences cover the
whole selected English topic copy; Imperial law intentionally does not.

### Glacier and lake

Glacier ES5434205131226019900 / EN30128247391111224793 describes collapse rumors
and Raven Rock's distance; ES2984120961788831732 / EN2318430462780016808 gives
Carius's wish never to return. The same BM_WildHunt >= 100 filters distinguish
collapse responses from ordinary regional descriptions in both languages.

Lake ES29774238811280130686 / EN31449129563240326799 identifies the largest lake
and horker mating ground. ES16151297751687713013 / EN41071852046625801 carries
the identical BM_Draugr >= 100 condition for strange events. The two identical
northeast/year-round-ice lines remain separate Raven Rock and Solstheim copies.
These distinctive descriptions establish topic identity beyond generic cells.

### Imperial law is a partial copy

ES139249720292006243 is EN20118248861986418183, a Guard response in Skaal Village:
the Skaal distinguish their strict laws from Imperial laws and punish outsiders
with death. After cell correspondence, every non-text/non-linkage field agrees.

Bloodmoon's other Imperial law INFO, 27746160923274624334, is Artisa Arelas's
Choice==1 fine/hard-labor continuation. It also exists in Morrowind's eight-entry
Imperial law topic. That extra response is not in Spanish Imperial @ley# and must
not be assigned to it. The complete Morrowind and Bloodmoon English copies were
read to establish this boundary. Keep master/topic/INFO provenance together.
The literal @ley# spelling is not approved as a good display name; any topic
rename remains a separate rename_topic.py operation.

### Werewolves and ordinary wolves

Werewolf ES23418167402178820674 / EN8530353148485107 has Carius admitting the
beasts were not extinct, with BM_Smugglers >= 100. ES2609831957281273094 /
EN1288518901242177597 explicitly describes people turning INTO wolves, contrasted
with berserkers. All nine responses retain their exact faction, cell and quest
filters, including the upstream BM_WildHunt >= 10 condition on the glacier line.
This is correspondence evidence, not a new interpretation of quest timing.

Ordinary wolf ES4929136211760115662 / EN11242257181890822225 tells the distinctive
failed-guar-taming story and ends with the dead man's debt. Its Random100 <= 30
branch differs from the default Fort Frostmoth packs/disease answer. The rare
white-wolf line, ES1759431213516923 / EN510245541229330839, uses that same random
condition in Raven Rock. All six match their own filters and meanings.

### Alcohol

The independent agent read all 43 ordered pairs, confirmed current snapshots,
prev/next links and every selector after the witnessed Fort Frostmoth label
correspondence. All twelve result-script differences translate Choice labels;
numeric branches and mechanics agree. ES17186178582534715759 /
EN10712915108355508 has an added _note explaining the upstream grief/ greef typo,
not a gameplay change. Independent evidence: tmp/cell-pairing-context/
alcohol-writer-review.md and alcohol-writer-audit.py/.json. No response membership or script discrepancy undermines
the alcohol/booze correspondence. This is not acceptance of the prose.

### Snow and pilgrimage

All five snow responses were read again. The exact pairs and cell witnesses are
also in the preceding reviews. ES6610699023728767 / EN241786553612023324 is the
generic Solstheim white/wet answer, so the topic is not speaker-ineligible.
Confirming this correspondence does not revoke run44's reviewed species exception.

Both English pilgrimage spellings reuse INFO389879302635925829 with identical
shrine prose. Only pilgrimage includes NotFaction Ashlanders == 1 before
NotLocal NoLore == 0. Spanish peregrinaje has both filters and Puerta Espiritual
for Ghostgate. This confirms the corrected origin without a Spanish prose edit.

## Follow-up boundaries

A correspondence review is not a prose pass. Glacier ES222958101825330773 /
EN26098147251684223764 renders "I heard the whole thing collapsed!" as
"Escuché cómo se derrumbaba toda la mole", changing reported news to direct
hearing. The other collapse-rumor responses support the reported-news reading.
Carry this precise finding into the frozen BM_WildHunt units (bm-quest-37..39), with full quest
context and ordinary independent prose verification.

Alcohol ES23081155911142610798 / EN12337293053027529039 reverses the negation:
English says the player has no more alcohol; Spanish says they probably have
some more. Both have BM_Morale >= 50, Choice == 3 and the identical disposition
penalty/Goodbye result. Carry this finding into BM_Morale (bm-quest-21..24)
with the surrounding offer/refusal branch; the correspondence remains sound.

The alcohol reviewer also identifies ES3002219667257447001 /
EN2662419136307604715: English alcoholic "spirits" becomes literal espíritus.
Its report records repeated fuerte seco calques and el/en typos in gift requests.
Carry these details into the same BM_Morale review; complete per-record evidence
is in alcohol-writer-review.md. No unrelated prose was silently accepted.

Next enable advisory missing-link recovery for previously unmapped names only
when a single candidate supplies a unique normalized counterpart for every
live Spanish INFO. Preserve exact source/copy evidence, partial-topic boundaries,
and ties; do not require importing unclaimed English responses. Existing-origin
replacements such as pilgrimage remain explicit separately reviewed work.
Replay run44 and run39 and inspect any new link findings before broader use.
This does not authorize blocking translations or globally rewriting alignment.

## Validation

No implementation changed. The 305-test suite was not rerun. Required checks
from tmp/checks/cell-pairing2 remain passing with no stale inputs or changed logs
(tmp/cell-pairing-context/check-status.json). All source/master hashes remain
unchanged. Queue stays run45, bm-quest-15; completed required units stay 719/1456.
