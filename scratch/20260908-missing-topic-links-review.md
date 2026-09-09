# Missing topic link diagnostic: run 39 review

The command is read-only and advisory. No translation changes or new unit credit.
Evidence snapshots: tmp/missing-links-run39-writer.json and
tmp/missing-links-run39-verified.json. Both inspect 14 targets with no missing
English skips. The original batches are historical proposals, not new approvals.
The diagnostic uses current source/topic data and supplied alignment; its hashes
identify this replay, not the original run's preparation basis.

## Findings reviewed

- noción absurda / 17893171522351311733: the writer's ascendencia élfica lacks
  the actual ancestros elfos topic. English INFO2454977152471127391 ends with
  Elven Ancestry; the topic has Athellor responses including
  EN73568883172923504. The full-context review in the run 39 audit and
  verifier-final-research confirms this is a real missing link. The verifier's
  corrected text is no longer reported. The behavioral fixture also catches
  inherited ancestros élficos and accepts case variants of ancestros elfos.
- 310417952296614819: Nord -> Nórdico is absent from the plural nórdicos.
  Reported compatible responses require Ashlanders faction, Dark Elf Noble,
  Nord race or Savant class. Athellor meets none. This is a false positive
  from the approximate compatibility test, not a reason to change the plural.
- 2292227551441223020: ancestors -> antepasados is absent from ancestros falmer.
  Reported compatible responses require Savant or a Temple healer/monk/priest.
  Athellor meets none. This is another speaker-test false positive.

Athellor's actual NPC record in Bloodmoon/16_Npc.json specifies High Elf,
Noble, no faction and the nolore script. The scanner compares line filters;
it does not infer these attributes from speaker_id. The two false positives
persist in the verified batch, while the confirmed ancestry candidate disappears:
writer 3 findings, verifier 2. No new prose correction follows from this trial.

## Stopping point

Keep the diagnostic optional. The next increment should resolve known NPC
attributes before comparing speaker filters and replay these two false positives.
Quest/script eligibility, English alignment freshness, overlapping names and
load-order deletion semantics still limit any claim about actual engine links.
Broader findings review should precede a proposal to block translations.

Validation: 284 tests pass (eight new diagnostic tests); all required checks
pass in tmp/checks/missing-topic-links1/, including all four plugin builds.


## NPC attribute refinement (DECISIONS 114)

Replay evidence: tmp/missing-links-npc-run39-writer.json and
tmp/missing-links-npc-run39-verified.json. Each still checks all 14 targets.
The writer now has one finding, ancestros elfos on
noción absurda/17893171522351311733; the verifier has zero findings. Both retain
Nórdico/310417952296614819 and antepasados/2292227551441223020 in the suppressed
list. The reported profile is High Elf, Noble, empty faction, from one source
copy of Athellor. This agrees with the manual review above.

Only attributes agreed across all Spanish copies are usable. Conflicting or
missing fields stay unknown; a deleted NPC copy prevents attribute assertions.
Generic lines still use approximate filter compatibility. Named response NPCs
also constrain generic lines. No sex, quest state or script inference is added.
The diagnostic remains advisory; broader sample review is the next stopping
point before considering additional rules or enforcement. No translations change.

Validation: 289 tests pass, including five new NPC behavior tests. All required
checks pass in tmp/checks/missing-topic-links-npc1/; all four plugins build.

## Broader sample review (DECISIONS 115)

The sample contains 123 targets from eight final batches across runs 38-43:

| Run | Batch | Targets |
|---|---|---:|
| 38 | verified.json | 22 |
| 39-expanded | verified.json + companion-verified.json | 15 |
| 40-expanded | verified.json | 21 |
| 41-expanded | verified.json | 20 |
| 42 | verified.json | 10 |
| 43-expanded | verified.json + companion-verified.json | 35 |

All 123 es_new values match current aligned Spanish for their exact topic/ID;
this is not a replay of superseded prose. Journal companions are outside this
spoken-dialogue sample. No targets lack aligned English. The report contains
ten candidates and the two previously reviewed Athellor suppressions.
Snapshot: tmp/missing-links-broader-sample.json (includes all input hashes).
Reproduce with:

```sh
just missing-topic-links --batch \
  tmp/runs/run38/verified.json \
  tmp/runs/run39-expanded/verified.json \
  tmp/runs/run39-expanded/companion-verified.json \
  tmp/runs/run40-expanded/verified.json \
  tmp/runs/run41-expanded/verified.json \
  tmp/runs/run42/verified.json \
  tmp/runs/run43-expanded/verified.json \
  tmp/runs/run43-expanded/companion-verified.json
```

### Nine creature-speaker false positives

| Spanish topic / INFO | Suggested link |
|---|---|
| maestro se ha ido / 211949291302148744 | Talk -> Habla |
| hacerse cargo / 201042871787889172 | sneak -> ocultación |
| Greeting 1 / 19387319521896125253 | business -> negocio |
| Greeting 1 / 112977253163236084 | Talk -> Habla |
| Greeting 1 / 366228171040622388 | Talk -> Habla |
| Greeting 1 / 493623105902821679 | Talk -> Habla; business -> negocio |
| ir arriba / 18048280613025428051 | Talk -> Habla |
| ir arriba / 1516420584199572110 | Talk -> Habla |

Dulk and Krish are Creature records in Bloodmoon/12_Creature.json:
BM_riekling_Dulk_UNIQUE and BM_riekling_Krish_UNIQU. They are absent from the
NPC-only profile index. Every suggested response is generic: Habla requires
Ashlanders faction, negocio Hlaalu, and ocultación Savant class.

The relevant engine rule is stronger than comparing those attributes:
OpenMW Filter::testActor rejects responses without an explicit actor ID for
creatures. These nine responses cannot supply the suggested links to Dulk or
Krish. Source inspected 2026-09-08:
[OpenMW dialogue filter, testActor](https://github.com/OpenMW/openmw/blob/master/apps/openmw/mwdialogue/filter.cpp#L77-L91).
The nine findings are false positives; no wording changes follow.

### One runtime-dependent NPC candidate

Aesliip / 2661814100341231315: necromancy -> necromancia is absent from
Korst's nigromancia. The topic has 57 responses. After the existing named NPC
checks, only generic response 846221273040921408 remains compatible. It is
about Tashpi, restricted to Maar Gan, with MG_KillNecro2 >=10 and <100 and
NotLocal NoLore ==0. Its English is the same INFO ID in Morrowind.json.

Korst is a Nord Shaman of the Skaal. His attached korstScript declares nolore;
it updates hasdisease but never assigns nolore. His reviewed Aesliip dialogue
belongs to BM_Draugr at Lake Fjalding. Fresh ctx evidence is in
tmp/missing-links-korst-ctx.txt; the earlier full quest/source review is in
tmp/runs/run38/verifier-research.md. The complete relevant generic response,
Korst NPC record and korstScript were inspected. `just term necromancy` found
no settled core term, which does not authorize a topic rename.

OpenMW testPlayer checks the player's current cell using a case-insensitive
prefix; testSelectStructNumeric handles NotLocal and the journal tests also
require runtime state. Source:
[OpenMW dialogue filter](https://github.com/OpenMW/openmw/blob/master/apps/openmw/mwdialogue/filter.cpp#L184-L193).
This candidate does not demonstrate an available link in Korst's normal quest
context. Retain it as a runtime-dependent diagnostic limitation, not a confirmed
translation defect or a justification for automatically comparing spawn cells.
No prose correction or topic rename is warranted by this review.

### Next increment and validation

Add conservative actor-kind recognition and the explicit creature speaker-ID
rule to the advisory diagnostic. Retain uncertainty for missing, conflicting or
deleted actor copies. Test that named creature topics remain visible while
generic responses do not, then replay this sample and the run39 writer defect.
Do not infer creature race/class/faction or implement general script evaluation
as part of that increment. Keep the remaining runtime candidate advisory.

This increment changes documentation only. The existing 289-test suite is
unchanged. `just run-checks --status tmp/checks/missing-topic-links-npc1` confirms
all required checks still pass with no stale inputs or changed logs; saved
inspection: tmp/missing-links-sample-check-status.json. No translations, review
state or queue credit changed.

## Creature recognition implementation (DECISIONS 116)

The diagnostic now records actor kind only when every source copy agrees and
none is deleted. Missing or conflicting kinds remain unknown. Known creatures
require an explicit matching speaker ID on both the source line and the topic
response. NPC-only race/class/faction and sex filters do not reject a known
creature's explicitly addressed response. No NPC attributes are inferred for
creatures. Unknown actors retain the earlier approximate filter comparison.

Engine evidence was rechecked locally against OpenMW stable commit
f4bec41444214a7903bebd178389ca22ca13f646,
references/openmw/apps/openmw/mwdialogue/filter.cpp:82 (Filter::testActor).
This confirms both the explicit actor-ID gate and the creature handling of
NPC-only filters. No reference checkout was modified for this research.

JSON reports now use version 2: actor_profiles replaces npc_profiles and adds
kind (Npc, Creature or unknown). Suppressed candidates use the broader reason
known actor eligibility conflict. Existing version 1 reports remain historical
snapshots; no saved evidence or review state is upgraded.


The new 123-target replay (tmp/missing-links-creature-sample.json) has one
finding, the previously reviewed Korst runtime candidate, and 11 suppressions:
the nine creature false positives plus the two Athellor findings. All 123 targets
are checked with no missing-English skips. The run39 writer replay
(tmp/missing-links-creature-run39-writer.json) still detects ancestros elfos
on noción absurda/17893171522351311733, with two suppressions. These are
historical proposal replays, not new review approvals or unit credit.

All 293 tests pass, including four new creature tests covering explicit IDs on
both sides, ignored NPC-only filters, unknown/conflicting/deleted actor kinds,
consistent copies and input drift. Next: use the optional diagnostic during the
next fresh translation run and investigate findings in full context. Keep the
Korst runtime candidate advisory; do not grow a general evaluator on this
sample alone.

Required checks pass in tmp/checks/missing-topic-links-creature1/: zero lint
name/prose, type, spell and variety findings; all four plugins build.
