# Non-text drift from the masters, the partial DELETED stubs, and the check (phase 1 plan)

Owner call 9 (`docs/evidence/346/20261019-eval/owner-calls.md`): review and fix the
non-text drift before 0.0.1, repair the partial DELETED stubs, and extend
the esm-reverts check to catch both. This is the analysis and the plan.
Nothing under `layers/core/plugins/`, `scripts/` or `tests/` was changed.

Snapshot: the analysis reads `head/src/` (`git archive` of 1c672742, the
commit after sMagicFabricantID was fixed). The upstream import is `init/src/`
(58e569ca). 707c00c9, 8079b44b, 61b7d182, 0b5abc2c and 019779b4 landed after the
snapshot. A field diff of every `layers/core/plugins/` file present in both commits
(1c672742..HEAD) shows only `name`, `description`, `text` and String
`value.data` changed. The three topic files those commits renamed were not
diffed, since `rename_topic.py` changes ids and text only. So no row below
moves. The masters are `tmp/en/*.json`.
The OpenMW reference is `references/openmw` at f4bec41 (0.51.0).

## Correction first: the Bloodmoon summon visuals are inverted in verified.md

`verified.md` 3a says the Bloodmoon plugin blanks the visuals of SummonWolf
and SummonBear and that the fix is to restore `VFX_Conjure*`. It is the other
way round:

- Bloodmoon.esm leaves `cast_visual`, `bolt_visual` and `area_visual` blank.
- `layers/core/plugins/Bloodmoon (es)/04_MagicEffect.json` sets `VFX_ConjureCast`,
  `VFX_ConjureBolt` and `VFX_ConjureArea`. That comes from the upstream
  import.

The six BUILD entries in `verified.json` (`old: VFX_Conjure*`, `new: ""`)
have the right data direction (to the master value) but the wrong reason.
Applying them would remove visuals the player now sees. 707c00c9 did not
apply them. Treat them as part of owner call F1 below, not as CLEAR.

## Summary

Counts are field-level rows in `drift.tsv` and `dialogue/classified.tsv`.
"NOEFFECT" means a difference with no runtime effect. It is restored anyway,
so the gate needs no keep row for it.

| Kind | RESTORE | NOEFFECT-RESTORE | DOUBT | KEEP |
|---|---|---|---|---|
| Records (Npc, Class, Spell, Enchanting, Weapon, Light, Container, MagicEffect, Bodypart, Race) | 42 | 219 | 11 | 0 |
| Scripts (logic, strings masked) | 0 | 0 | 10 | 0 |
| GameSettings (numeric 458, `*ID` 34) | 0 | 0 | 0 | 0 |
| Cells: reference overrides by RefNum, cell-level data | 7 | 3 | 0 | 0 |
| Cells: clones against their English cell | 108 | 274 | 79 | 0 |
| Path grids | 3 (1 cell) | 0 | 0 | 0 |
| DialogueInfo (fields, order, re-created infos, added infos) | 109 | 111 (order rows that change no line) | 68 | 189 |
| DELETED stubs short of vanilla | 43 stubs, 5674 refs | | | |

No plugin carries LevelledItem, LevelledCreature, Static, Sound, SoundGen,
Region-data or Birthsign-data drift: the only plugin types with non-text
drift are the ones in the table. `layers/core/plugins/*/` has no Levelled* file, so leveled
lists cannot drift.

Origin: every non-dialogue row comes from the upstream import (58e569ca). No
project commit introduced non-text drift outside dialogue. DEC-0200
rebased only records that two or more masters define. `check_esm_reverts.py`
never saw the records that one master alone defines. So most rows are
Morrowind-only records the upstream changed.

What the upstream changes look like: two kinds.
1. **Data that matches no master and has no reason.** Examples: NPC classes,
   AI values, services, essential flags, a spell's type, light times,
   enchantments, ownership, locks, a path grid. Several of them break play.
   Rule 200(1) settles these: RESTORE.
2. **Changes that read as deliberate bug fixes from a third-party patch.**
   One script is named `PfP_umbraScript` (Patch for Purists). Others stop
   global scripts that run forever, fix the sealed-orders button, attach an
   unattached publican script, or add the summon visuals. They are DOUBT,
   gathered into one owner call, F1.

### Owner calls this plan needs

- **F1: keep the upstream's third-party fixes, or restore vanilla?** It
  covers 21 items: 11 record fields, 10 scripts and the Morvayn Manor
  ownership.
  - Recommended: restore vanilla.
    - DEC-0200 Rejected already ruled "faithfulness wins" for
      `treboniusScript`'s duplicate `PCRaiseRank`.
    - 205 ruled that our record follows a master that blanks a field.
    - A translation that quietly carries part of a patch, without that
      patch's documentation, cannot be audited.
  - Rejected: keeping them with a keep row each. That is a defensible
    product choice, but it makes the translation a partial PfP.
  - If the owner keeps them, each becomes a KEEP row in the new keep file,
    citing a new DECISIONS entry.
- **F2: the foreign quest content** (`ltm_maduraquest`; see Dialogue).
  - Recommended: remove it.

## 1. Non-text drift

Data: `drift.tsv` (all non-dialogue rows, with effect, origin and verdict),
`records.tsv`, `gmst.tsv`, `scripts-only.txt`, `cells.tsv`. The scripts
that produce them are `detail.py`, `origin.py`, `gmst.py`,
`scripts_diff.py`, `cells_diff.py` and `classify.py`, all in this folder.

### 1.1 Records: RESTORE (gameplay effect)

| Record | Field | Master | Ours | Effect |
|---|---|---|---|---|
| Light `light_com_candle_03_64`, `light_de_buglamp_01`, `light_de_buglamp_01_64` | data.time | -1 | 0 | The light is removed the moment the player equips it. Only -1 is infinite (`apps/openmw/mwmechanics/actors.cpp`, equipped-light update). |
| Light `light_de_lantern_02-177` | data.time | 150 | 0 | Same |
| Container `de_r_chest_01_mcloth2` | inventory | random clothes only | adds `exquisite_amulet_hlervu1` | The chest record is shared by 38 placed chests (37 Morrowind, 1 Tribunal), so a unique quest amulet is duplicated 38 times. Its floor copy in Venim Manor Guard Quarters is missing from the Spanish clone (cells). Restore all three: the record, the clone reference, the stub deletion. |
| Npc `Goris the Maggot King`, `Luven` | ai_data.fight, npc_flags, flags | 90, not essential, PERSISTENT | 30, ESSENTIAL, not persistent | Two hostile targets stop attacking on sight and become essential. |
| Npc `crazy_batou` | npc_flags | ESSENTIAL | none | Loses the essential warning |
| Npc `paur maston` | stats, spells, npc_flags | fixed stats, 5 spells | AUTO_CALCULATE, no spells | Loses his spells; stats recomputed from his class |
| Npc `asciene rane`, `effe_tei` (Tribunal) | travel_destinations | none | one each | A Travel button appears (`apps/openmw/mwgui/dialogue.cpp` shows it whenever the list is non-empty). It is a paid teleport between Ebonheart and Mournhold that vanilla gives only through the quest dialogue. |
| Npc `hecerinde` | inventory | | adds a restocking (-1) Secret Master's lockpick and probe | An endless supply of the best tools |
| Npc `Thalestris` | class, ai_data.alarm | Guard, 100 | Barbarian, 0 | Autocalc stats change; she ignores crimes |
| Npc `dilami androm` | class | Caravaner | Pauper | Autocalc and class-filtered dialogue change |
| Npc `huleeya` | ai_data.alarm | 0 | 100 | He reports crimes |
| Npc `mebestian ence` | hello, fight, flee, alarm | 30, 30, 30, 100 | 0, 0, 0, 0 | He no longer greets or reports crimes |
| Npc `yakov` | mesh | `anim_dancingGirl.NIF` | empty | He loses his dance (`apps/openmw/mwrender/npcanimation.cpp` adds a custom model's animations only when `mModel` is set) |
| Class `Pawnbroker`; Npc `Perien Aurelie`, `dralasa nithryon` | services | includes BOOKS, APPARATUS | without them | Pawnbrokers stop trading books and apparatus |
| Npc `fryfnhild` | ai_data.services | most goods | ingredients only | |
| Npc `Sirollus Saccus` | ai_data.services | no training (both masters) | OFFERS_TRAINING | |
| Spell `helljoint` | spell_type | Disease | Blight | Cure Common Disease stops curing it |
| Spell `skillmephala_sp` | effects | 60 s, two effects | 30 s, adds Fortify Short Blade 10 | A different quest reward |
| Enchanting `stroris_en` | cost, max_charge, flags | 5, 25, AUTO_CALCULATE | 0, 0, none | A cast-when-used enchantment with no charge |
| Weapon `iron viperskewer`, `iron vipersword` | enchanting | `viper_en` | `viper_enu` | A weaker enchantment |
| Weapon `iron viperslayer` | enchanting | `viper_en` | `shard_enu` | The wrong enchantment, a cast-when-used shard with 5 charge |
| Container `chest_small_02_anararen` | inventory | | adds a yellow light | |

### 1.2 Records: NOEFFECT-RESTORE

- 37 bows, arrows and darts: `slash_max` and `thrust_max` are 1 where the
  master has 0.
  - A marksman weapon shows and deals chop only
    (`apps/openmw/mwclass/weapon.cpp#getToolTipInfo`).
  - Only NPC auto-equip reads these values
    (`apps/openmw/mwworld/inventorystore.cpp`).
- 132 beast NPCs have an empty mesh where the master has
  `base_animKnA.nif`.
  - The default beast skeleton is the same file
    (`apps/openmw/mwrender/actorutil.cpp#getActorSkeleton`).
  - `asciene rane` runs the other way: ours names the default female
    skeleton.
- Seven race spell lists: the same spells in another order.
- Case only: `dwarven war axe_redas` mesh, three dancer meshes.
- `viras guls` loses BLOCKED, an editor flag.

### 1.3 GameSettings: clean

- Numeric: 458 settings compared, 0 differ.
- Id-valued: the String settings whose id ends in `ID`, which
  `apps/openmw/mwmechanics/spelleffects.cpp` and `summoning.cpp` read as
  record ids. There are 34 in the plugins. All 34 equal their last master
  once 1c672742 fixed sMagicFabricantID.
- A wider heuristic (a value that equals some record id) is wrong. "Acrobat",
  "Admire Fail" and "Training" are English labels that happen to be class
  and topic ids. The check must use the `ID` suffix only.

### 1.4 Scripts (logic with strings and comments masked): all DOUBT, owner call F1

Bytecode is ignored, because OpenMW compiles the source (DEC-0200(4)).
All of these come from upstream. Diffs are in `scripts-only.txt`.

| Script | Change | Reading |
|---|---|---|
| `PfP_umbraScript` (new), Npc `umbra`.script | Umbra's death sets MS_Umbra 60 | Patch for Purists by name |
| `BAR_packrat_scr` (new, Tribunal), Creature `Rat_pack_rerlas`.script | Companion follow and warp for Rerlas's pack rat | A third-party companion fix |
| `sealedTreasuryOrders` | Drops the early `set wasActivated to 0` | Fixes the "Pick up Scroll" button. Vanilla resets the flag before reading the button. |
| `yellowBookScript` | Reads the book through PCSkipEquip, so equipping it from the inventory also starts the Hlaalu councilor topics | A bug fix |
| `AzuraEnd` | Adds `EnableTeleporting` | A workaround. The expansions place a `teleport_enabler` in Facility Cavern for this, and the Spanish clone lacks it (1.5). |
| `bloodmoonScript`, `dbFixScript`, `plant2Script` | Each stops itself once its quest stage is past | Performance fixes |
| `MirisaTeleport` | `StopScript` moved to run every pass | Can stop before teleporting Mirisa. It is a fix with a possible regression. |
| `dariusScript` | Declares `short ltm_maduraquest` | Foreign quest content, owner call F2 |

The Morrowind fields Npc `Drarayne Girith` (class Trader becomes Publican,
script Pub_TelAruhn_Plot attached), the Bloodmoon summon visuals and the new
Bodypart `A_Ice_F_gauntlet.1st` belong to the same F1 group.

### 1.5 Cells and path grids

`cells_diff.py` compares three things:
- every plugin reference that names a vanilla RefNum;
- every cell-level field;
- every renamed interior's Spanish clone against the English cell. The
  vanilla references are merged over the three masters. The clone is found
  by object id and position, and 1194 of 1196 stubs pair. The two left are
  the Vor Lair cells, which are empty in vanilla.

Door destinations (3366) and NPC travel and AI cells (218) all name the
Spanish clone of the master's cell.

RESTORE:
- **Facility Cavern lacks the expansions' `teleport_enabler`.**
  - Tribunal.esm #26303 and Bloodmoon.esm #30809 place it in "Dagoth Ur,
    Facility Cavern". Its script is `enable_teleport`.
  - The Spanish clone "Dagoth Ur, Complejo Caverna" lacks it.
  - The Morrowind plugin cannot add it, because it does not master the
    expansions. The Tribunal and Bloodmoon plugins must each re-declare the
    clone with that one new reference, as the Tribunal plugin already does
    for "Ebonheart, Cámaras del Gran Consejo" and Asciene Rane.
- **Ownership dropped.** Caldera Mine: 12 ebony rocks and crates lose the
  owner `hlaalu guard`, so mining them is no longer theft. Dagon Fel, The End
  of the World: 10 sacks owned by `sarnir the clerk` instead of `fryfnhild`.
- **Locks.**

  | Cell | Object | Master lock | Ours |
  |---|---|---|---|
  | Venim Manor Guard Quarters | `in_r_s_door_01` | 50 | unlocked |
  | Dren Plantation, Dren's Villa | `de_p_closet_dren` | 80 | 50 |
  | Dren Plantation, Dren's Villa | `de_p_chest_dren` | 95 | 30 |
  | Vivec, The Abbey of St. Delyn the Wise | `in_velothismall_ndoor_01` | unlocked | 10 |
- **Light references with remaining time 0** (`health_left`). Vanilla has
  -1 (infinite) or 150.0. There are 63 references, all CAN_CARRY: candles, buglamps and
  lanterns. A carried one vanishes when equipped
  (`apps/openmw/mwclass/light.cpp#getRemainingUsageTime`, `actors.cpp`).
- **Path grid of Gnisis, Lower Eggmine.**
  - The clone's grid has 102 hand-made points.
  - It matches no vanilla grid, and it lies outside the cell's reference
    box: y spans -3072..768 against the objects' -5920..-2383.
  - NPCs path wrongly there. Restore the vanilla grid (52 points).
- **Abaelun Mine:** darker ambient and sunlight, fog 1.0 against 0.8.
- **Sarys Ancestral Tomb:** gains RESTING_IS_ILLEGAL.
- **Moved objects:**
  - Two Daedric strongholds (exteriors 4,-3 and -6,-1): door, entrance and
    dome lowered by about 30 units.
  - An ebony shortsword at -5,-5, raised 56 units.
  - In the clones: Abassel, Thalestris, a mud rock, the Buckmoth cell key,
    and Asciene Rane in the Tribunal plugin's clone. Each is a few units
    off.
  - An extra `furn_de_ashl_post` in Arenim Ancestral Tomb.
  - `exquisite_amulet_hlervu1` is missing from the Venim Manor clone (see
    1.1).
- `iron vipersword` placed in Ferele Athram's shop: its charge follows the
  swapped enchantment.

DOUBT (F1): Morvayn Manor. 79 vanilla-unowned items (cutlery, plates,
crates) are owned by `remas morvayn` in ours, so taking them is theft. This
reads as a third-party ownership fix.

NOEFFECT-RESTORE:
- 89 interior `data.grid` values. These are float bits the engine never
  reads for an interior, plus 3 in the Tribunal plugin's same-name
  overrides.
- 182 explicit defaults or unread values: `object_count` 1, and
  `health_left` on containers, beds, rocks and misc items.
- ToddTest's ambient color and its three Bloodmoon test crates.

## 2. Dialogue

Data: `dialogue/classified.tsv` has 477 rows (plugin, topic, info, field, ours, master, origin, effect, recommendation, reason). The evidence is in `dialogue/`:
- `order.tsv`, `prevdrift.tsv`: info order;
- `unpaired.tsv`: the re-created and added infos;
- `foreign.tsv`: identifiers no English master has;
- `dump.txt`: per-row evidence.

The method:
- A Spanish info pairs with the last master's info of the same topic and id. A topic renamed by `rename_topic.py` pairs through `topics.tsv`.
- Infos that upstream re-created under new ids (3072, in renamed expansion topics) pair through `cell_parity.refit_keys` / `align.dialogue_fallback`.
- Text, cell filters and `speaker_cell` are left out. `cell_refs` and `cell_parity` own those.
- `script_text` is compared with literals and comments masked.

| Kind | Rows | KEEP | RESTORE | DOUBT |
|---|---|---|---|---|
| Same-id field rows (228 infos) | 244 | 114 | 64 | 66 |
| Order changes | 133 | 0 | 131 | 2 |
| Re-created infos against their English partner | 25 | 0 | 25 | 0 |
| Added Female copies | 74 | 74 | 0 | 0 |
| Added info with no English counterpart | 1 | 1 | 0 | 0 |

KEEP:
- 74 `speaker_sex` splits and their 74 Female copies (DEC-0274, TOOL-0275, TOOL-0276, DEC-0277, TOOL-0278, DEC-0279, DEC-0280, TOOL-0281, DEC-0282).
- 29 script rows whose only difference is a translated string (ShowMap cells, Choice labels, `addtopic`; DEC-0200(1)).
- 10 journal flags (202, 208(4)).
- The 'peregrinaje' filter (TOOL-0167).
- 'Tumbas de Skaalara' (185(3)).

No plugin deletes a DialogueInfo. Every English topic that a DELETED Dialogue erases (1662) has a live Spanish partner with every info.

### RESTORE: quest breaks and wrong lines (most are from upstream; one is a project slip)

- **A1_6, index 70 (project slip).**
  - Upstream moved Addhiranirr's "smugglers" entry 5594065291889243 to index 70.
  - ef8302ee (DEC-0178) put it back at 45, and 63931fef (208) dropped the twin.
  - But 'culto de la Sexta Casa' 19596203352217613160 and 305462521182802563 still run `Journal, "A1_6_AddhiranirrInformant", 70` (checked in the snapshot).
  - OpenMW throws "unknown journal index" (`apps/openmw/mwdialogue/journalentry.cpp#idFromIndex`), so the entry is never written. Seven filters test `< 70`.
  - Restore 45 and the master's filters.
- **Greeting 1 1215227585220936854 "Who's there?".**
  - Bloodmoon gives this line to Ulfgar only. Ours has no speaker and keeps Morrowind's place in the list.
  - Any NPC the player talks to while undetected ends the talk with -5 disposition.
- **Orc female race hellos (8 infos)** are shifted one PCRace value: an Argonian hears "¿Un bosmer?".
- **Thieves Guild bounty deal** 28131227231632925176 lost its PCHasGoldDiscount check, so a player who cannot pay is cleared anyway. The greeting-side gates (DOUBT) go with it.
- **Expansion reverts DEC-0200 missed**, because the check skips Dialogue:
  - 'cazavampiros' ×5 lost `AddTopic "future rewards"`.
  - 'futuros incentivos' sets VA_VampHunter 100 again, which ends the quest early.
  - HH_WinCamonna 110.
  - Writ gates for Dram Bero, Larrius Varro and Therana.
  - The B2_AhemmusaSafe gate.
  - Addhiranirr's Goodbye.
  - CountMonopolyVotes.
  - Trebonius's AddTopics.
  - The HT_DwemerLaw updates.
  - NotLocal NoLore.
  - "Keep moving." at 10%.
- **Filters and scripts changed by upstream with no reason found:**
  - Faral Retheran's refusal fires on PcBlightDisease.
  - Larrius Varro's level test is inverted.
  - Habasi's Hla Oad line can never fire (speaker_class Scout).
  - Frelene follows through a locked door.
  - "Talk to Trebonius." fires after his death.
  - Ulyne Henim's greeting fires at any stage.
  - Aryon lost `StartScript CountWizardSpells`.
  - Zabamund no longer pacifies Sul-Matuul.
  - The guard's writ branch runs PayFine instead of PayFineThief.
  - Hlormar and Sosia attack without SetFight.
  - Movis Darys answers before the writ.
  - Thavere Vedrano is no longer excluded.
  - Miun-Gei no longer stops at EB_Actor 90.
- **Info order.**
  - 1408 paired infos have a `prev_id` different from the last master's. 723 of them are Morrowind-plugin infos that Bloodmoon re-chained.
  - 133 of these change the effective order, and 22 change which line fires. Examples: Volmyni Dral's confession never fires (her denial now precedes it); Nerile Andaren's ">= 120" greeting shadows her "== 170" one; Carnius Magius gives the generic Fort Frostmoth answer.
  - Of the 133 order rows, 22 change which line fires. The other 111 have
    no speaker who can match both lines (no effect).
  - The fix must not reset `prev_id`/`next_id` wholesale from the master.
    That would detach the Female copies (each is chained after its
    original), and it would point re-created infos at English ids their
    Spanish topic lacks. Also check what
    `components/esm3/loaddial.cpp#readInfo` does with an unknown `prev_id`
    before writing any chain.
  - Instead, reorder only the 22 effective rows, plus the no-effect rows
    for gate cleanliness. The acceptance test is `dialogue/order.py`: each
    topic's effective order equals the master's, apart from the excused
    inserted copies.
- **Re-created infos:** 'informe' 45868055315181185 lost its Goodbye. 24 Topic infos carry `quest_state` Restart. That has no effect, because OpenMW reads quest_state on Journal infos only. Remove them as cleanup.

### DOUBT (66 field rows, 2 order rows; goes to F1 or its own call)

These read as deliberate upstream quest fixes. Examples:
- Caldera mine gates;
- Hides-His-Eyes stopping after MV_BountyHunter 110;
- the 'mujer dunmer con una daga' denials;
- the Irarak ranges;
- Tul's ranges;
- the scrib jelly exploit removed;
- the Ocato letter finishing MG_Guildmaster;
- Milyn Faram's +10 instead of -10 disposition;
- the Thieves Guild greeting gates.

Two need a decision of their own, whatever F1 says:
- **'compasión'** sets TT_Compassion 100, which exists. The master sets 110, which throws. Keep the fix: KEEP with a DECISIONS entry.
- **'falso encarnado'**: `TT_Compassion 55` became `TT_FalseIncarnate 55`, and neither index exists. Read the quest and pick the index.
- Also: listen to the Khajiit female hellos. Their Argonian and Bosmer clips look swapped.

### F2: foreign quest content

- `LtM_MaduraQuest`, a local declared only in our `dariusScript`, gates three of Darius's Madura Seran infos:
  - 'Órdenes' 26152322701389323290 sets it and drops `MaduraRescued == 0`.
  - 'Órdenes' 1557214595312296170 and Greeting 5 2552425192600632346 require it.
  - Darius follows up only once he assigned the quest himself, and he can assign it after Madura is free.
- Kaye's +200 gold (Greeting 5 26309109213216639) has no English source.
- Recommended: restore the master's infos and variables (rejected: keeping another mod's quest change inside a translation).


## 3. The partial DELETED stubs

Data:
- `stubs.tsv`: one row per stub, with its vanilla, deleted and missing
  counts.
- `stub-missing.tsv`: one row per missing reference. It gives the plugin to
  edit, the cell, the owner master, the refr_index, the object, whether the
  reference is persistent, and the exact JSON to append.
- Script: `stubs.py`.

**Method.** A RefNum is (owner file, refr_index).
- In `tmp/en`, every reference has `mast_index` 0 (its own file).
- In a plugin, `mast_index` is 1-based into that plugin's `masters` list:
  - Morrowind plugin: [Morrowind.esm];
  - Tribunal plugin: [Morrowind.esm, Tribunal.esm];
  - Bloodmoon plugin: [Morrowind.esm, Bloodmoon.esm].
- The verifier's `cells.py` matched on refr_index alone. Indices from
  different masters collide, which is why it counted 42.

**Result: 43 stubs leave 5674 vanilla references live.** None of the stubs
deletes a reference that is not vanilla.

| Plugin | Stubs | Missing refs | Notes |
|---|---|---|---|
| Bloodmoon | 34 | 5503 | Fort Frostmoth (5 cells), Raven Rock (7), Skaal Village (7), Castle Karstaag (2), Mortrag Glacier (4), Gandrung Caverns, Tombs of Skaalara, Chamber of Song, Gloomy Cave, four dwellings, Uncle Sweetshare's Workshop |
| Tribunal | 2 | 161 | Old Mournhold: Forgotten Sewer (160, among them `Golena Sadri_a`); Mournhold, Secret Office (1 NorthMarker, which the verifier missed) |
| Morrowind | 4 | 4 | Venim Manor Guard Quarters (the amulet), Caius Cosades' House (a bed), Hecerinde's House (`hecerinde`), Nine-Toes' House (`nine_toes`) |
| Tribunal, new stubs | 2 | 2 | "Ebonheart, Grand Council Chambers" (`asciene rane`, Tribunal #7404) and "Dagoth Ur, Facility Cavern" (`teleport_enabler`, Tribunal #26303) |
| Bloodmoon, new stubs | 2 | 4 | "Dagoth Ur, Facility Cavern" (`teleport_enabler`, Bloodmoon #30809) and "ToddTest" (three test crates) |

**Why it matters more than the verifier said.**
- 127 of the missing references are persistent: NPCs, Imperial guards,
  doors, `key_nuncius2`, `bk_BMtrial_unique`, `active_BM_karstaag`.
- `apps/openmw/mwworld/worldmodel.cpp#getPtrByRefId` resolves a script's
  `"id"->` by walking every interior in the store, ghosts included. So a
  script that addresses `hecerinde`, `nine_toes` or `Golena Sadri_a` from
  outside their cell can reach the ghost copy instead of the clone's.

**The repair (DEC-0203(1)'s method).** No script for 203 survives in
`scripts/` or `scratch/archive/` (d2076588 changed only data). The rule is:
- For each missing RefNum, append to the stub's `references` the vanilla
  reference object as it is.
- Set `deleted: true` and zero `translation` and `rotation`.
- Set `mast_index` to the owner's 1-based index in the editing plugin's
  `masters`.

`stub-missing.tsv`'s last column is that object. When the editing plugin
does not master the owner (marked "new stub needed" in the table), the
repair adds a new DELETED Cell record of the English name to the plugin
that does:
- Tribunal: "Ebonheart, Grand Council Chambers" and "Dagoth Ur, Facility
  Cavern";
- Bloodmoon: "Dagoth Ur, Facility Cavern" and "ToddTest".

Each new record takes the shape of the existing stubs: flag DELETED,
`IS_INTERIOR`, the zeroed atmosphere, and only the deleted references.
OpenMW merges every plugin's record of an interior name.
`apps/openmw/mwworld/store.cpp#Store<ESM::Cell>::load` keeps each file's
context, and the cell store reads every context's references. So a
Tribunal-plugin stub's deletions apply on top of the Morrowind plugin's.

In the same commits:
- The Tribunal and Bloodmoon plugins each add a new `teleport_enabler`
  reference to "Dagoth Ur, Complejo Caverna" (1.5).
- The Morrowind plugin puts `exquisite_amulet_hlervu1` back in the Venim
  Manor clone (1.1).

The repair is one script run (scratch, typed). It writes the Cell files
under `layers/core/plugins/*/<NN>_Cell/` and is checked by the new stub gate (3.2). It is
data only: no text changes. So no glossary, link or voice gate is affected.

## 4. Check design

### 4.1 `tools/checks/check_esm_reverts.py` becomes a drift check

Keep the name and the `just esm-reverts` recipe, so the receipt line and
TOOL-0212 still hold. The JSON gains keys:
`{"reverts": N, "drift": M, "stale": K}`.

1. **Every record that any master defines is compared.**
   - Drop the `multi` filter.
   - Fold ids to lower case. The engine's ids are case-insensitive, and
     `key_of` now matches `GameSetting sMagicFabricantID` across files in
     any case.
   - Keep the DELETED-record skip.
2. **Any non-text leaf that differs from the last master is a finding**, not
   only one that equals an earlier master. Report the old "revert" subtype
   separately, for continuity.
   - Text is an allowlist per type, the one `detail.py` uses: `name`,
     `description`, `text`, `Faction.rank_names`, a String GameSetting
     whose id does not end in `ID`, and `Script.text`.
   - `Script.text` is compared after `scripts_diff.normalize` (comments
     dropped, literals masked, case folded). Bytecode and
     `header.bytecode_length` are ignored, since OpenMW compiles the
     source. Variable counts and names are compared.
   - `travel_destinations[].cell`, `ai_packages[].cell` and
     `destination.cell` must equal the master's cell or its Spanish clone,
     using the same pairing as 3.2.
   - Ids are compared case-folded. Mesh and icon paths are compared
     case-folded with `/` and `\` equal.
   - Explicit tes3conv defaults (`object_count` 1, `health_left` 1 off a
     Light) equal absence.
3. **Id-valued GameSettings.** A String setting whose id ends in `ID` is
   data:
   - with a master, it must equal the last master's value;
   - without one, it must name a record of the masters or the plugins.
4. **Records no master defines** (`PfP_umbraScript`, `BAR_packrat_scr`,
   `A_Ice_F_gauntlet.1st`) are findings, unless excused.
5. **Cells and path grids.** This is the part `cells_diff.py` prototypes.
   - A plugin reference with `mast_index` != 0 is compared with its vanilla
     RefNum.
   - A renamed interior's clone is compared with the merged vanilla
     references of its English cell, by object id and position rounded to
     1 unit. Missing, added and changed references are findings. This
     catches a reference that an expansion adds to a renamed base-game
     cell, such as `teleport_enabler`.
   - A clone's PathGrid must equal its English cell's.
   - An interior's `data.grid` is ignored.
6. **DialogueInfo joins the check.** Section 2 shows the skip hid real
   expansion reverts.
   - Compare filters other than Cell and NotCell, the speaker fields,
     `data` (disposition or journal index, ranks, sex), masked
     `script_text`, `quest_state` on Journal infos, and `prev_id`/`next_id`
     against the last master.
   - Pair through `topics.tsv` and `cell_parity.refit_keys`.
   - Structural excuses, not keep rows:
     - an info pair split by speaker sex (the original takes Male, the
       Female copy follows it, the other fields are equal; DEC-0274, TOOL-0275, TOOL-0276, DEC-0277, TOOL-0278, DEC-0279, DEC-0280, TOOL-0281, DEC-0282);
     - a PcSex split;
     - a journal flag under 202;
     - a literal that is a cell name or a topic id mapped through the
       rename tables.
   - `--staged` then fires on `NN_Dialogue/` paths too (amends TOOL-0212).
7. **Excuses.** A new `esm-drift-keep.tsv` read through `tools/tree/keeps.py`:
   - header `# type<TAB>id<TAB>field<TAB>note`;
   - `*` allowed in `field`;
   - the note cites the DECISIONS entry;
   - stale rows fail, as in every keep file (`keeps.py` docstring).

   It starts empty if F1 restores vanilla. If the owner keeps the fixes, it
   holds one row per kept item. Add the file to the table in `keeps.py`'s
   docstring.
8. **`checks.py` `--staged` trigger.** `affects_structure('esm-reverts', ...)`
   today fires on `layers/core/plugins/*/<NN>_<Type>.json` only. It must also fire on
   `layers/core/plugins/*/<NN>_Cell/*.json` (cells now count) and on `esm-drift-keep.tsv`.
   This is a TOOLING entry, since it amends 212.

### 4.2 New gate `tools/checks/check_cell_stubs.py` (`just cell-stubs`)

This is `stubs.py` made a gate.
- For every interior name that any plugin DELETEs, the union of all plugins'
  deleted RefNums must cover every live vanilla RefNum of that cell.
- A RefNum is (owner file, index). An owner is resolved through each file's
  own master list.
- A reference owned by a master the stub's plugin lacks must be deleted by a
  plugin that masters it.
- A deleted reference that names no vanilla RefNum, or names a different
  object, is also a finding.
- It is a gate, so it has no ratchet row. `--json` prints
  `{"missing": N, "orphan": M}`.
- In `checks.py`, add it to `STRUCTURAL_CHECKS`. It runs when a
  `layers/core/plugins/*/<NN>_Cell/*.json` or `00_Header.json` is staged.

### 4.3 Tests

`tests/test_check_esm_reverts.py` (new), on small in-memory master and
plugin lists:
- `test_id_gmst_differing_from_last_master_is_flagged` (the "Fabricant"
  case);
- `test_id_gmst_without_master_must_name_a_record`;
- `test_translated_label_gmst_is_not_flagged` ("Acrobat" against
  "Acróbata", even though "acrobat" is a class id);
- `test_record_defined_by_one_master_is_compared` (the `multi` blind spot:
  the Bloodmoon-only MagicEffect);
- `test_any_non_text_difference_is_flagged_not_only_reverts`;
- `test_revert_subtype_still_reported`;
- `test_script_string_change_is_not_flagged` and
  `test_script_logic_change_is_flagged` (a removed `set x to 0`, an added
  variable);
- `test_bytecode_difference_is_ignored`;
- `test_id_and_mesh_case_is_ignored`;
- `test_travel_cell_must_be_master_cell_or_its_clone`;
- `test_record_without_master_is_flagged_unless_kept`;
- `test_keep_row_excuses_a_finding` and `test_stale_keep_row_fails`;
- `test_clone_missing_vanilla_reference_is_flagged` (an expansion-added
  reference in a renamed base cell);
- `test_reference_override_field_change_is_flagged` (lock, owner);
- `test_clone_pathgrid_must_equal_english_grid`;
- `test_interior_grid_is_ignored`;
- `test_info_filter_change_is_flagged` and `test_info_cell_filter_is_left_to_cell_parity`;
- `test_info_order_change_is_flagged` (prev_id against the last master);
- `test_speaker_sex_split_pair_is_excused` and `test_lone_speaker_sex_change_is_flagged`;
- `test_journal_index_written_by_script_must_exist` (the A1_6 index 70 case).

`tests/test_check_cell_stubs.py` (new):
- `test_complete_stub_passes`;
- `test_missing_refnum_is_flagged`;
- `test_colliding_indices_from_two_masters_are_not_confused` (the same
  refr_index from Morrowind.esm and Bloodmoon.esm);
- `test_later_master_reference_needs_the_plugin_that_masters_it` (Asciene
  Rane);
- `test_stubs_in_two_plugins_cover_together`;
- `test_empty_vanilla_cell_stays_bare` (Vor Lair);
- `test_deleted_reference_matching_no_vanilla_is_flagged`.

`tests/test_checks.py`:
- `test_esm_reverts_runs_for_staged_cell_file`;
- `test_cell_stubs_runs_for_staged_cell_file`;
- `test_cell_stubs_metric_parses_json_receipt`;
- update the structural-check list test.

## 5. Order of work (phase 2, after F1 and F2)

1. **Stub repair (section 3).** It is data only and independent of F1.
   Commit: `fix(cells): delete every vanilla reference of the partial
   stubs`, plus a DECISIONS entry that extends 203 and records the RefNum
   method.
2. **RESTORE rows of `drift.tsv` and `dialogue/classified.tsv`.** One
   commit per kind: records; cells and path grid; dialogue fields;
   dialogue order (the 133 rows, checked with `dialogue/order.py`); and A1_6 index 70
   first, since it is a project slip. The fix script
   takes the master's value field by field from `tmp/en`. Then a DECISIONS
   entry: "200 extends to records one master defines".
3. **F1/F2 outcome.** Restore, or write keep rows.
4. **The check (4.1) and the stub gate (4.2), with their tests.** They land
   after 1-3 so they start at 0. TOOLING entries amend 212.
