# Journal quest_state / index review after the Correccion Quests fold (DECISIONS 202)

Method: replayed the load order (`tmp/en/Morrowind.json`, `Tribunal.json`,
`Bloodmoon.json`, then `src/Espanol - Morrowind`, `Tribunal`, `Bloodmoon`;
later id replaces earlier, DELETED removes) for both the English-only chain
and the full Spanish chain, then diffed `quest_state` and `data.disposition`
per live Journal DialogueInfo id. Script: scratch (not committed) adapted
from `scratch/archive/20260911-cq-fold-replay.py`.

758 live Journal topics. 14 id-level diffs found. 0 topics have a Name-flag
anomaly introduced by the fold (all 81 zero-Name topics and both 2-Name
topics -- CO_12a, MS_Warlords -- are inherited unchanged from vanilla; see
count summary).

## Engine background (cited for the collision verdicts)

- `Quest::getName()` (`references/openmw/apps/openmw/mwdialogue/quest.cpp:35-42`,
  checkout `f4bec41444214a7903bebd178389ca22ca13f646`, tag `openmw-0.51.0`):
  scans the topic's merged `mInfo` list in order and returns the response of
  the **first** record whose `mQuestStatus == QS_Name`. A second Name record
  is inert as long as the first one stays live.
- `JournalEntry::idFromIndex` (`.../journalentry.cpp:87-99`): a script's
  `Journal <topic> <index>` call resolves to the **first** info in the
  merged list whose `mData.mJournalIndex` equals that index. A second info
  at the same index is **unreachable** -- it can never be the one that
  fires, so its `quest_state` never takes effect and its text can never
  appear in a player's journal.
- `Quest::addEntry` (`.../quest.cpp:69-95`): `Finished` sets `mFinished =
  true`; `Restart` sets `mFinished = false` (and also triggers
  `Journal::addEntry`'s "restart all other quests with this name" sweep);
  any other state leaves `mFinished` untouched. So a `Restart` entry placed
  *after* an earlier `Finished` entry in index order is the normal, correct
  way to reopen a quest that had already closed -- not a sign of damage by
  itself.
- New ids introduced by a plugin (rather than overriding an existing id) are
  appended to the end of the topic's merged `mInfo` list. This is why the
  Addhiranirr twin below is unreachable: the original vanilla id at index 45
  sits earlier in the list, so it -- not the twin -- is what `idFromIndex`
  always returns.

## Named collisions (2026-09-09 research)

| topic | index(es) | live today? | verdict |
| --- | --- | --- | --- |
| A1_SleepersAwake | 50 | single id, no collision | resolved by the fold; no action |
| HT_DwemerLaw | 110, 120, 130 | single id each, no collision | resolved by the fold; no action |
| A1_6_AddhiranirrInformant | 45 | **collision**: `5594065291889243` (vanilla, first in list, reachable) + `3227018532120027082` (CQ twin, appended last, unreachable) | **drop the twin, fix the original** (see below) |

Checked directly against the current `src/` tree (idx groupings per topic);
only the Addhiranirr pair still has two ids sharing an index.

`git show 281b116a` (the fold commit) confirms the mechanism: it literally
inserted CQ's `3227018532120027082` record with `quest_state: "Finished"`
next to the vanilla `5594065291889243` record, instead of setting
`quest_state` on the vanilla record and dropping the CQ id. Net effect: the
entry that actually fires in game (`5594065291889243`) has no `Finished`,
and the one carrying `Finished` (`3227018532120027082`) never fires.
Recommendation: delete `3227018532120027082` and set
`"quest_state": "Finished"` on `5594065291889243`.

## Full diff table (14 ids)

Grouped by quest topic. "Class" is (a) fix Bethesda/CQ missed, (b) harmless
reordering, (c) probable mistake.

### A1_6_AddhiranirrInformant -- "Addhiranirr Informant" / "La informante Addhiranirr"

| id | idx EN/ES | quest_state EN/ES | English (first 100 chars) | class | action |
| --- | --- | --- | --- | --- | --- |
| 5594065291889243 | 45/45 | Finished / "" | "Addhiranirr says that some smugglers are now working for the Sixth House, but Addh" | (c) | set `quest_state: Finished` (this is the id the engine actually resolves index 45 to) |
| 3227018532120027082 | --/45 | --/Finished | (ES-only twin, same text) | (c) collision, unreachable | delete the record |
| 31000343144618781 | 60/60 | Finished / "" | "I finally managed to persuade Addhiranirr to answer my questions on the Nerevarine" | (c), but **not** introduced by the CQ fold (git blame: untouched by commit 281b116a) -- a pre-existing gap in `Espanol - Tribunal`'s flagless copy, out of DECISIONS 202's scope but worth fixing alongside it | set `quest_state: Finished` |

### EB_Bone -- "The Dwemer's Bone" / "El hueso del dwemer"

| id | idx EN/ES | quest_state EN/ES | English | class | action |
| --- | --- | --- | --- | --- | --- |
| 25198308261192225778 | 30/30 | "" / Finished | "I have decided not to help Balen Andrano." | (a) -- terminal decline branch, no further entry in this topic follows from declining; without `Finished` the quest never leaves the active list for a player who refuses | keep |
| 23122140451506923446 | 80/80 | "" / Restart | "After returning to Jeanne's store, the shopkeeper tells me that she has been haunted by a dwarven gh" | (a) -- indices 60/70 already mark `Finished` (reward received), so entries 80-110 (a follow-on ghost subplot) resume a quest the engine already considers closed; `Restart` is exactly the documented mechanism (`quest.cpp:80-81`) to reopen it | keep |

### EB_Invisible -- "An Invisible Son" / "Un hijo invisible"

| id | idx EN/ES | quest_state EN/ES | English | class | action |
| --- | --- | --- | --- | --- | --- |
| 1271616104306827533 | 40/40 | "" / Finished | "I have decided not to help Cassius remove the wizard's curse." | (a) -- decline branch, same pattern as EB_Bone 30 | keep |
| 292058592450024775 | 50/50 | "" / Restart | "I have spoken to Lucretinaus Olcinius, a trader and the father of the invisible" | (a) -- reopens the quest for a player who declined at 40 (now `Finished`) and then re-engages; matches the Restart-after-Finished pattern | keep |

### EB_Unrequited -- "For the Love of a Bosmer" / "Por el amor de una bosmer"

| id | idx EN/ES | quest_state EN/ES | English | class | action |
| --- | --- | --- | --- | --- | --- |
| 285573229139524747 | 30/30 | "" / Finished | "I've decided not to get involved with Gadayn and his love for Eraldil." | (a) -- decline branch, same pattern | keep |

### HH_EggMine -- "House Hlaalu: Inanius Egg Mine" / "Casa Hlaalu: Mina de Huevos Inanius"

| id | idx EN/ES | quest_state EN/ES | English | class | action |
| --- | --- | --- | --- | --- | --- |
| 15143119632639622818 | 200/200 | "" / Finished | "Avon Oran paid me 1000 gold to stay out of the Inanius egg mine. I should return" | (a) -- a player who takes the bribe and stops has no further entry; EN leaves the quest open forever in that branch | keep |

### HR_Shurinbaal -- "House Redoran: Shurinbaal" / "Casa Redoran: Shurinbaal"

| id | idx EN/ES | quest_state EN/ES | English | class | action |
| --- | --- | --- | --- | --- | --- |
| 3194027223008328872 | 10/10 | Name / "" | "Serjo Athyn Sarethi believes there are smugglers in the cave of Shurinbaal, just" | (b) harmless | The topic also has a dedicated idx-0 Name record (`1944308643252616338`, "Casa Redoran: Shurinbaal") that still carries `Name` and is earlier in the merged list, so `Quest::getName()` returns the same title either way (`quest.cpp:35-42`). No visible effect. Leave as-is. |

### MV_AbusedHealer -- "Recovering Cloudcleaver" / "Recuperar la Partidora de nubes"

| id | idx EN/ES | quest_state EN/ES | English | class | action |
| --- | --- | --- | --- | --- | --- |
| 2481769841740918543 | 75/75 | "" / Finished | "Sosia Caristiana was so grateful to me for my protection that she gave me three" | (c) -- this is a side reward note, not the quest's resolution; the real conclusion is one of the two mutually exclusive endings at 80/85 (who keeps Cloudcleaver). Marking 75 Finished can close the quest out from the active list while the axe dispute is still open | revert to vanilla (clear `quest_state`) |

### MV_BountyHunter -- "The Drunken Bounty Hunter" / "El cazarrecompensas borracho"

| id | idx EN/ES | quest_state EN/ES | English | class | action |
| --- | --- | --- | --- | --- | --- |
| 4651172192673532038 | 40/40 | "" / Finished | "I've decided not to take up this bounty hunter's quest to find the escaped slave." | (a) -- decline branch, same pattern as EB_Bone/EB_Invisible/EB_Unrequited | keep |

### MV_RichTrader -- "A Man and His Guar" / "Un hombre y su guar"

| id | idx EN/ES | quest_state EN/ES | English | class | action |
| --- | --- | --- | --- | --- | --- |
| 1829461442819417989 | 25/25 | Finished / "" | "I've decided to escort neither Teris Raledran nor his guar to Vivec. This man is" | (c) -- this is the one case where ES *dropped* a flag vanilla has, rather than adding one; a plain regression, not a design fix | revert to vanilla (set `quest_state: Finished`) |

### VA_VampChild -- "Blood Ties" / "Lazos de sangre"

| id | idx EN/ES | quest_state EN/ES | English | class | action |
| --- | --- | --- | --- | --- | --- |
| 102598898599515294 | 0/0 | "" / Name | "Blood Ties" | (b) harmless, arguably a fix -- this id is the only idx-0 record for the topic; EN leaves it flagless (a vanilla quirk: `Quest::getName()` then returns `{}` and the title falls back to whatever the UI does for an untitled quest), ES's `Name` flag gives it a real title with no other candidate to collide with | keep |

## Count summary

- 758 live Journal topics compared.
- 14 ids differ in `quest_state` and/or index between the live EN master
  chain and the live ES chain.
  - 10 classed (a) fix / keep as-is: EB_Bone x2, EB_Invisible x2,
    EB_Unrequited x1, HH_EggMine x1, MV_BountyHunter x1,
    A1_6_AddhiranirrInformant id `5594065291889243` (needs the flag put back,
    not dropped), VA_VampChild x1, HR_Shurinbaal x1 (classed b, harmless).
  - 3 classed (c) probable mistake: `A1_6_AddhiranirrInformant`'s twin
    (unreachable duplicate, delete), `MV_AbusedHealer` idx 75 (premature
    Finished, revert), `MV_RichTrader` idx 25 (dropped vanilla Finished,
    restore).
  - 1 additional pre-existing gap found in the course of this review but
    outside the CQ-fold's own diff: `A1_6_AddhiranirrInformant` idx 60
    (`31000343144618781`) also lacks `Finished` in ES, same as EN's
    Tribunal copy; not caused by commit 281b116a, worth fixing anyway.
- Name-flag audit: 81 topics with zero live `Name` records and 2 topics
  (`CO_12a`, `MS_Warlords`) with two -- all inherited unchanged from
  vanilla English, none introduced by the fold. No action.
- Collisions named in the 2026-09-09 research: 3 of 4 (A1_SleepersAwake 50,
  HT_DwemerLaw 110/120/130) are no longer live duplicates -- resolved by the
  fold. The 4th (A1_6_AddhiranirrInformant 45) is still live and is the twin
  above -- drop it.
