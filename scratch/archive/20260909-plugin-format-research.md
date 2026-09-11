# Plugin format research: duplicates, dead weight, and "Correccion Quests"

Outcome (2026-09-11): acted on in DECISIONS 200 (expansion reverts), 202
(Correccion Quests folded and retired), 203 (Bloodmoon ghost cells), 204
(misplaced base-game records; the no-op removal deferred until the coverage
pass closes), 205 (text-side divergences) and TOOLING 201
(`topic_collisions.py` prefix match); item 4 had already landed as DECISIONS
180. Section 7 below is the ranked list as written before that work; the
re-evaluation log in section 8 records which first-pass claims were wrong.
Restored from the session transcript after the untracked original was lost.

Research only -- nothing in `src/` was changed. Evidence is from `src/*/`,
`tmp/en/{Morrowind,Tribunal,Bloodmoon}.json` (tes3conv dumps of the English
masters, produced by `just align`) and the OpenMW `stable` checkout at
`f4bec41444214a7903bebd178389ca22ca13f646` (tag `openmw-0.51.0`).

Load order under test is the release `openmw.cfg` order:
Morrowind -> Tribunal -> Bloodmoon -> Correccion Quests, after the three ESMs.

## 0. Where we are

| plugin | records | built size |
| --- | ---: | ---: |
| Espanol - Morrowind | 41541 | 37M |
| Espanol - Tribunal | 6651 | 4.2M |
| Espanol - Bloodmoon | 6851 | 3.1M |
| Espanol - Correccion Quests | 2571 | 457k |

## 1. Why "Correccion Quests" exists

It is not a quest-text mod. It touches no dialogue prose at all. Every one of
its 2010 DialogueInfo records does one of three things:

| what it does | count |
| --- | ---: |
| overrides an existing INFO, changing only `quest_state` (819 of these restore the exact vanilla value) | 886 |
| adds a `Name` (quest title) record under a new INFO id | 560 |
| DELETES the vanilla `Name` record that `Espanol - Bloodmoon.esp` supplies | 558 |
| adds a genuinely new journal entry | 5 |

The root cause is a vanilla quirk. `Morrowind.esm` has **no** journal metadata
at all -- 2489 journal INFOs, zero `Name`, zero `Finished`. Bethesda added the
quest-name/finished system in the expansions, and `Tribunal.esm` (615 `Name`,
813 `Finished`) and `Bloodmoon.esm` (623 `Name`, 831 `Finished`) each re-save
the whole base-game journal to carry it.

`Espanol - Morrowind.esp` overrides those journal INFOs with the *flagless*
`Morrowind.esm` shape, and ESPs load after every ESM -- so it silently wipes
every quest title and every "quest finished" flag in the base game.
Correccion Quests is the band-aid that puts them back.

**All 559 of its topics are Morrowind base-game quests.** Not one is a
Tribunal or Bloodmoon quest. It needs `Tribunal.esm` only because the `Name`
records it deletes carry ids that `Tribunal.esm` and `Bloodmoon.esm` both
define; it does not declare `Bloodmoon.esm`, whose copy is the one actually
live before it loads.

So the answer to "why isn't this just corrected in the parent plugins" is:
there is no reason. It is a separate file because it was authored as a patch
on top of a translation someone else had already shipped. The work belongs in
two places:

- the 886 `quest_state` overrides -> fold into the journal INFO records that
  `Espanol - Morrowind.esp` already carries (zero new records; it is the same
  records, with the field set correctly).
- the 560 quest titles -> `Espanol - Bloodmoon.esp` already carries 563 `Name`
  records for exactly these quests, under the vanilla ids, and masters
  `Bloodmoon.esm`. Overriding those in place removes both the 558 deletions
  and the 560 new-id records.

That is a straight win, and it also fixes a live divergence: 524 quest titles
currently exist twice (once dead in Bloodmoon/Tribunal, once live in CQ) and
**35 of those pairs already disagree**, e.g.

    FG_CorprusStalker   BM: "Gremio de los Guerreros: El acechador de Berwen"
                        CQ: "Gremio de Luchadores: El acechador de Berwen"
    HH_EbonyDelivery    BM: "Casa Hlaalu: Envio de ebano"
                        CQ: "Casa Hlaalu: Cargamento de ebano"

DECISIONS 81 was this problem surfacing once already, on 8 titles.

Open question for the owner: Bloodmoon.esp is the right home only if we accept
that a Tribunal-without-Bloodmoon install loses the base-game quest titles.
The alternative is to keep them in Tribunal.esp *and* Bloodmoon.esp (the
duplicate we have today, minus CQ) or to keep adding them under new ids in
Morrowind.esp.

Minor: 4 CQ entries add a journal index that already exists in the same quest
(`A1_SleepersAwake` 50, `HT_DwemerLaw` 110/120/130). Worth checking in game.

## 2. English topics left live beside their Spanish renames

This is the largest correctness finding, and it came out of the format audit
rather than a translation pass.

`Espanol - Morrowind.esp` renames topics correctly: 1329 Spanish topics added,
1325 English originals DELETED. The two expansion plugins do not:

| plugin | Spanish topics added | English originals deleted | English originals left live |
| --- | ---: | ---: | ---: |
| Espanol - Tribunal | 193 | 2 | **177** |
| Espanol - Bloodmoon | 173 | 3 | **152** |

Those 334 orphan English topics still carry **2693 fully English INFO
records**. Verified example -- both of these are live topics with 38 responses
each, one English, one Spanish:

    EN  "evidence of conspiracy"    "I don't get it. Don't you want to fight?..."
    ES  "evidencia de conspiracion" "No entiendo. No quieres pelear?..."

Most are unreachable in practice, because a topic only becomes known when
its keyword is found in displayed text, and the displayed text is Spanish.
But OpenMW's matcher is anchored at the *start* of a word only: it requires
a separator before the keyword and checks nothing after it
(`apps/openmw/mwdialogue/keywordsearch.cpp:36-60`, `wordSeparators`). So
`guard` matches "guardia", and 11 of the 334 orphan topics occur that way
inside live Spanish text (`contract`, `plot`, `decision`, `sacred`,
`report`, `estate`, `Ashkhan Kaushad`, ...); one, `locked door`, is added
outright by an `AddTopic` call in a Spanish script.

Two consequences for tooling: `scripts/topic_collisions.py` documents the
OpenMW match as whole-word "on non-alphanumeric edges", which is wrong on
the trailing edge, and it only scans *Spanish* topic ids, so it cannot see
this class at all.

## 3. Records that change nothing -- and 83 that revert expansion fixes

Object records byte-identical to the *last-loaded* English version they
override are pure bloat and pure mod-conflict surface:

| plugin | in an ESM | true no-op |
| --- | ---: | ---: |
| Espanol - Morrowind | 36944 | **3837** |
| Espanol - Tribunal | 4338 | **352** |
| Espanol - Bloodmoon | 4853 | **550** |

Worst by type in Morrowind: Npc 2309/2675 (NPC names are proper nouns,
correctly untranslated -- the records simply should not be in the file),
Light 424/574, Activator 383/697, GameSetting 642/1497; Enchanting 45/45 in
Tribunal and 42/42 in Bloodmoon. Dialogue headers are *not* in this set: a
DIAL must precede its INFOs in the file, and every identical header in every
plugin has INFOs under it.

The first pass compared against *any* ESM version and so missed the
dangerous subset. `Tribunal.esm` and `Bloodmoon.esm` patch base-game records,
and `Espanol - Morrowind.esp` -- which loads after both -- re-declares **83
of them in the pre-expansion shape**, undoing the patch:

| n | type | expansion data lost | examples |
| ---: | --- | --- | --- |
| 39 | Weapon | `data` flags: the SILVER bit Bloodmoon adds | silver dagger, silver arrow, silver bolt, silver claymore |
| 17 | Creature | `sound` | ancestor_ghost_summon, atronach_*_summon, Bonewalker_Greater_summ |
| 7 | Script | `text` (and bytecode) | AzuraEnd, CavernIncarnateDoor, CharGen_ring_keley |
| 3 | Armor | `biped_objects` | imperial cuirass_armor, imperial_chain_cuirass, netch_leather_cuirass |
| 3 | Light | `data` | green light_256, light_com_lamp_01_77 |
| 4 | Npc | inventory / head / flags | Ekkhi, achel, Glonagoth, Sirollus Saccus, sjoring hard-heart |
| 2 | Container | `inventory` | Com_Chest_11_k01, com_chest_02_misc06 |
| 2 | Script | bytecode only (cosmetic under OpenMW) | DagothUrCreature1, LorkhanHeart |
| 1 each | Door, MiscItem, GameSetting, Weapon | sounds, flags, `sWerewolfAlarmMessage`, enchanting | |

Verified: `silver dagger` is `IGNORES_NORMAL_WEAPON_RESISTANCE | SILVER` in
`Bloodmoon.esm` and `IGNORES_NORMAL_WEAPON_RESISTANCE` only in
`Espanol - Morrowind.esp`. With this translation loaded, silver weapons do
not count as silver against werewolves. Same mechanism as the journal-flag
wipe in section 1, on object records. Tribunal.esp and Bloodmoon.esp have
zero reverts.

## 4. Cell renames: the 147k deleted references are load-bearing

Renaming an interior cell in the ESM format requires delete + recreate,
because the cell name is the key. 1021 DELETED cell records in
`Espanol - Morrowind.esp` carry **147194 reference records, every one flagged
deleted**, next to 1021 Spanish-named clones carrying the same objects again.

The first pass called those references dead weight. They are not. OpenMW's
`ESMStore::load` does call `eraseStatic` on a deleted record
(`apps/openmw/mwworld/esmstore.cpp:450-455`), but `Store<ESM::Cell>` derives
from `DynamicStore` and never overrides it (`store.hpp:74` returns `false`;
the `Store<ESM::Cell>` class at `store.hpp:357` declares no `eraseStatic`),
and `Store<ESM::Cell>::load` has already inserted the cell and merged its
references before the flag is even returned (`store.cpp:652-726`). A DELETED
cell record therefore stays in the world; it is the per-reference DELE
subrecords (149542 of them in the original plugin) that empty it.

The proof is in `Espanol - Bloodmoon.esp`, which deletes 49 cells the "lean"
way, with no reference list. Those 49 English-named interiors are **live and
fully populated today**: 5281 vanilla references in ghost copies of Castle
Karstaag's Banquet Hall, Hrothmund's Barrow, the Caves of Fjalding, Fort
Frostmoth's Supply Room, and so on. No door leads to them, but `coc`,
Mark/Recall and any script that positions into them can. One Bloodmoon line
(DialogueInfo 18355254251923415665) is still filtered to `speaker_cell`
"Fort Frostmoth, Supply Room" and so can never fire in the Spanish cell.

Exterior cells are handled correctly everywhere -- renamed in place, no
delete/recreate, 1001 references total in Morrowind.

Corrected measurement: dropping only the true no-op records (section 3)
takes `Espanol - Morrowind.esp` from **37M to 33M**. The remaining bulk is
the recreated interiors, and that is the price of Spanish cell names.

## 5. Cross-plugin duplicate translations

Text fields translated in more than one plugin, where only the last-loaded
copy is live:

| field | shadowed copies | currently disagreeing |
| --- | ---: | ---: |
| DialogueInfo.text | 1453 | 0 |
| MiscItem.name | 40 | 0 |
| Container.name | 12 | 0 |
| Activator.name | 2 | 0 |
| Light.name / DialogueInfo.script_text | 3 | 0 |

Zero disagreements today is the result of deliberate reconciliation work
(DECISIONS 81, the structured-term-store migration), not of the format being
sound: every one of these is a second copy that can drift, and the quest
titles in section 1 are the same pattern already drifted 35 ways.

Also misplaced: `Espanol - Tribunal.esp` carries 42 object records that
vanilla defines only in `Morrowind.esm` (25 MiscItem, 7 Light, 6 Container,
4 Activator -- bottles, jugs, a pantry key), and `Espanol - Bloodmoon.esp`
carries `sDefaultCellname`. These belong in `Espanol - Morrowind.esp`.

## 6. Smaller notes

- `Espanol - Tribunal.esp` has two Dialogue records for `proteger a
  Barenziah`; `Espanol - Bloodmoon.esp` has two for `armadura de Stalhrim`.
- 138 records in `src/` carry a `_note` field. Confirm `split.py join` drops
  it before it reaches an ESP.
- Header metadata is still the inherited authorship: author "Josseh & Eiduk"
  / "Clan DLAN", descriptions saying "al Castellano", and CQ's author and
  description are empty. Given the neutral-LatAm port, this wants a decision.
- Morrowind.esp ships 968 PathGrid records and Tribunal/Bloodmoon 87/84.
  These are required -- a pathgrid is keyed by cell name, so a renamed cell
  needs its grid renamed or it loses pathfinding (`rename_cell.py` documents
  this). Not a cleanup target.

## 7. What this suggests, in order of value

1. **Rebase the 83 expansion reverts onto the last ESM version.** Silver
   weapons, summon sounds, seven patched scripts. A gameplay bug today.
   Section 3.
2. **Fold Correccion Quests into the parents and delete the plugin.** Removes
   a file, 558 deletions, 560 duplicate title records and 35 live title
   divergences. Section 1.
3. **Give the 49 Bloodmoon ghost cells their deleted-reference lists** (the
   Morrowind.esp shape), and fix the one `speaker_cell` filter. Section 4.
4. **Delete the 334 orphan English topics in Tribunal/Bloodmoon.esp.**
   `Store<ESM::Dialogue>::eraseStatic` does honour a deleted DIAL
   (`store.cpp:1087`), and Morrowind.esp already relies on it 1325 times.
   Removes 2693 English lines and closes a real, if narrow, leak. Section 2.
5. **Drop the ~4700 records identical to the last English version.**
   Mechanical, mod-compatibility win, 37M -> 33M. Section 3.
6. **Move the 42 misplaced base-game records out of Tribunal.esp** and settle
   whether shadowed duplicate translations are kept at all. Section 5.
7. Fix `topic_collisions.py`'s trailing-edge assumption and extend it to
   orphan English ids. Section 2.

Do **not** strip the 147194 deleted cell references; under OpenMW they are
what empties the English-named cells. Section 4.

1-4 change behavior and need a `just check` / in-game pass. 5-6 are
provably text-neutral and could be verified by a diff of the aligned table.

## 8. Re-evaluation log

Second pass (Fable) over the first pass (Opus). Kept: the CQ analysis, the
orphan-topic counts, the shadowed-copy table, the PathGrid note. Corrected:
(a) "identical to English" was measured against any ESM version, hiding the
83 reverts; (b) deleted cell references were called inert on a misreading of
`ESMStore::load` -- `Store<ESM::Cell>` has no `eraseStatic`; (c) Dialogue
headers were counted as bloat; (d) the size figure was 26M on the wrong
premise, it is 33M; (e) CQ's Tribunal master is used, not unused; (f) the
substring claim is right for the wrong reason -- OpenMW is prefix-anchored,
not substring.
