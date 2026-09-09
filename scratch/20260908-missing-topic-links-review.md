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
