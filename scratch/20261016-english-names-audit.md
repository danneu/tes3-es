# English left in Spanish name fields (audit, 2026-10-16)

Read-only audit. Nothing in `src/` or the keep lists was edited.

## Method

Helper: `/private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/en_names.py`
(typed Python, run as `nix develop -c python3 en_names.py <repo> <out.tsv>` after
`just align`). Raw output: `hits.tsv` beside it.

1. Fields scanned (14529): every non-prose row of `tmp/aligned.tsv` (all `name`
   fields, Faction `rank_names[*]`, GameSetting `value`; the `text` and
   `description` fields are prose and were skipped), plus the name of every
   live Cell record under `src/*/*_Cell/`, plus the id of every Topic-type
   Dialogue record (the topic name the player sees).
2. Two tests per field:
   - identical: the Spanish equals the English master byte for byte;
   - English word: a token that hunspell es_ES rejects and en_US accepts. A
     token in `tables/proper-nouns.tsv` or in a Spanish form of
     `terms/core/collection.json` is dropped. A token in `spell-allow.txt` is
     kept as "allow-hidden" with its reason, so the allow list could not hide
     anything (entry 331 showed it does).
3. Superseded English cells: a Cell record whose header flags say DELETED is
   excluded. That is the mechanism `scripts/rename_cell.py#deleted` describes:
   the Spanish plugins delete the English-named record next to the renamed
   Spanish one. 1196 DELETED Cell records were excluded this way.
4. Coverage checks:
   - Every named English record of the 23 name-bearing types has a
     non-empty Spanish row in `aligned.tsv`: 0 records fall through to the
     English master.
   - Cells: `just cell-parity` reports 0 problems. Of the 1423 English cell
     names, the interiors no Spanish record overrides (95) are all bare proper
     nouns (Aharnabi, Shishi, Magas Volar, Gnisis, Arvs-Drelen...). Every named
     exterior grid is overridden except 5 bare proper nouns (Bal Fell, Gnisis,
     Molag Mar, Nchurdamz, Thirsk). This matches STATUS C09 and
     DECISIONS 162's closing entry ("A cell whose English name is a bare
     proper noun ... keeps that name").
5. Triage by hand: who sees it. Placement was counted in `tmp/en/*.json` and
   in `src/*/*_Cell`. Scripts were searched for spawns. Spell holders were read
   from the Npc and Creature spell lists. Engine use was checked in OpenMW
   `references/openmw` at f4bec41 (openmw-0.51.0).

6. Topics: of the 2098 English master Topic ids, every one but two has a
   Dialogue record of the same id (case-insensitive) in `src`. The two,
   "Gates of Symmachus" (Tribunal) and "my tale" (Bloodmoon), have no
   DialogueInfo in the masters, so the game never lists them: INVISIBLE.

Limitation: an English word that es_ES also accepts ("Red", "Noble") passes
the word test. The identical test catches it only when the whole name equals
the English. A second pass ran en_US over every token of the identical names,
and that pass found Red Livia.

## Counts

The test rows overlap: one row can be both identical and allow-hidden.

| Test | Rows |
|---|---|
| fields scanned | 14529 |
| flagged by any test | 3284 |
| identical to the English | 3168 (2936 of them with no English-word token) |
| English word not in any keep table | 31 |
| English word hidden only by spell-allow.txt | 325 (93 of them not identical) |

Outcome of triage, in records:

| Outcome | Records |
|---|---|
| **VISIBLE** | **14**: 4 Npc names, 3 Fair Helas cells, 2 scriptholder Activators, 5 GameSettings |
| **UNCLEAR** | **1**: Gravetar |
| **INVISIBLE** | 4 Resists1 Spells, 25 Sound_* and 3 Script_* Activators, test_stats, 4 dev Npcs, 2 dev cells, 124 sKeyName captions, 33 engine-id GMSTs, 9 placeholder GMSTs, sJoystickShort, sShift, 2 empty topics |
| excluded, legitimately identical | the rest: personal names of Npcs and Creatures; lore proper nouns and places (cells per C09 and DECISIONS 162's closing entry, city signs and banners, artifacts, drinks, lore creatures); words that are Spanish too (Noble, Imperial, Inspector, Factor, Protector, Vigor, Panacea, Ataxia, Audio, Video, Decimal); decided loans (ghoul, goblin, grizzly, khan, ashkhan, gulakhan, master/plugins: 331(6); scuttle: 28; ashlanders as a people word: DECISIONS 68(3)) |

No hit is in `spell-nofix.txt` or `variety-keep.txt`.

## VISIBLE

### 1. Npc names that entry 155 never reviewed (owner calls)

Entry 155 read only the 392 Npc names whose Spanish already differed from the
English. These four are identical to the English, so nobody reviewed them. The
"person name" rows in spell-allow.txt (Breech, Elf, Hewer, Livia, Murk,
Stream) then kept them out of `just spell`. No prose line, script, topic id or
journal quotes any of them (`rg -i` over src and tmp/en finds only the Npc
records, their cell placements, and the `speaker_id` "Red Livia" of one
Greeting 1 line, which matches the record id, not the name). All are placed, so
the player sees the name on hover and in dialogue.

| Record | English | Where | Proposal | Rejected |
|---|---|---|---|---|
| Npc:alfhedil elf-hewer | Alfhedil Elf-Hewer | Nord Barbarian, Falensarano, Upper Level | **Alfhedil Taja-Elfos** (Nord byname, verb+object like "Horstar Rompe-Hogares", "Skjoldr Corre-con-Lobos") | "Cortaelfos" (one word breaks the hyphenated byname family); keeping English (155 translates every Nord byname) |
| Npc:red livia | Red Livia | Imperial Smuggler, Arkngthand, Weepingbell Hall | **Livia la Roja** (155(3): a personal epithet follows the name and takes the article, "Bronrod el Rugiente") | "Roja Livia" (English order); "Livia la Pelirroja" (reads hair into an opaque nickname) |
| Npc:stream-murk | Stream-Murk | Argonian Slave, Molag Mar | **Arroyo-Turbio** (descriptive Argonian name, hyphenated Spanish like "Pluma-de-Charrán") | "Turbiedad-del-Arroyo" (heavy); keeping English (entry 12 keeps only syllabic names like On-Wan) |
| Npc:breech-star | Breech-Star | Argonian Slave, Molag Mar | **Estrella-Trasera** (breech = hind part) -- weakest of the four; the owner may prefer to keep it as unresolvable, as 155(9) kept Gacha-Simple for Mush-Mere | "Culata-Estrella" (the gun sense); "Estrella-de-Nalgas" (comic) |

The spell-allow rows that exist only for these names go stale once the names
change (331(8)): Breech, Elf, Hewer, Livia, Murk, Stream (each "person name").
Check that no other record uses them before removing a row.

### 2. Cell: Fair Helas (3 live cells)

`Fair Helas, Camarote`, `Fair Helas, Nivel Inferior`, `Fair Helas, Nivel
Superior` (src/Espanol - Morrowind/30_Cell/2040-2042). The cell name shows
when the player enters and on the map. The sibling ships are translated:
"Arrow" is "Flecha, ..." and "Falvillo's Endeavor" is "Conato de Falvillo,
...". Grytewake and Chun-Ook stay because they are bare proper nouns. Helas is
a Dunmer family name (Tumba Ancestral Helas, Vorar Helas), so "Fair" is an
English epithet. The allow row `Fair # ship/cell name (Fair Helas)` hid it,
and the C09 sweep ("only Spanish false positives") missed it.
Proposal: **Bella Helas** through `scripts/rename_cell.py` (the Ald Velothi
door destinations follow). No prose quotes the ship. Rejected: keeping it
(no decision covers ship names, and the siblings were translated). The
`Fair` allow row then goes stale.

### 3. Scriptholder banners (2 Activators)

| Record | Name | Placement |
|---|---|---|
| Activator:lucan_scriptholder | Lucan Scriptholder | Ald-ruhn exterior (-2,6), scale 0.5 |
| Activator:active_nels_pelagiad | Nels Llendo Scriptholder | Pelagiad exterior (0,-7) |

Both use the visible mesh `f\Furn_banner_hlaalu_01.nif` and carry a quest
script (lucan_ostorius, nels_llendoScript) that never disables the banner. In
OpenMW an Activator with a non-empty name shows a tooltip
(`apps/openmw/mwclass/activator.cpp#Activator::hasToolTip`, f4bec41). So the
player who aims at the banner reads "Lucan Scriptholder". Proposal: **Casa
Hlaalu**, the Spanish name of `furn_banner_hlaalu_01`, which uses the same mesh.
The player then sees the same banner name everywhere. Rejected: a literal
"Portaguion de Lucan" (it names an editor device, not the object the player
sees). Not checked: whether geometry hides either banner. If it does, they are
INVISIBLE, but the rename is harmless either way. The `Scriptholder` allow row
(`English masters, 2x`) then goes stale.

### 4. GameSettings that OpenMW shows

| GMST | Spanish now | Where OpenMW shows it (f4bec41) | Proposal |
|---|---|---|---|
| sPrefs | Prefs | settings window caption: `files/data/mygui/openmw_settings_window.layout` `#{OMWEngine:Preferences}` -> `files/data-mw/l10n/OMWEngine/gmst.yaml` "sPrefs" | **Preferencias** (siblings: sControls "Controles", sOptions "Menú de opciones") |
| sScrollup / sScrolldown | Scroll arriba / Scroll abajo | controller hints `#{Interface:ScrollUp/Down}` (dialogue.cpp, statswindow.cpp, scrollwindow.cpp) via `l10n/Interface/gmst.yaml` | **Desplazar arriba / Desplazar abajo** |
| sInfo | Info | controller hint `#{Interface:Info}` in ten windows (inventorywindow.cpp, container.cpp, ...) | **Información** (or keep "Info" as an accepted short form; owner call) |
| sEnableJoystick | Habilitar joystick | settings window `#{OMWEngine:EnableController}` | **Habilitar mando** (or keep "joystick"; owner call) |

These are not key-name captions, which are the only labels DECISIONS 12 keeps
in English. The allow reasons do not describe these hits, the same kind of
mismatch 331(8) fixed:
- `Info # GameSetting key / internal dialogue id`: here it is a visible label.
- `Scroll # key name in GameSetting strings (Scroll Lock)`: it also covers
  sScrollup and sScrolldown.
- `Joystick # GameSetting key name`: it also covers sEnableJoystick and
  sJoystickNotFound "Joystick no encontrado." (OpenMW shows no use of the
  latter).
- `Prefs # English masters, 1x`.

sJoystickShort "Joy" and sShift "Shift" appear only in
`apps/opencs/model/world/defaultgmsts.cpp`, so they are INVISIBLE in the game.

## UNCLEAR

1. **Ingredient:ingred_gravetar_01 "Gravetar"** (Bloodmoon; also in 5
   Creature inventories). It is an English compound (grave + tar) on a visible
   ingredient, the same shape as Bristleback, which 331(5) translated. The allow
   row says only `English masters, 1x`. No prose quotes it. Recommendation: a
   coinage under entry 33 ("Brea de tumba", or one word, "Breatumba"), owner
   call. Keeping it is defensible only as a lore name, and nothing records that.
## INVISIBLE (brief)

- Hircine/Karstaag Resists1 (Spell:bm_huntresist, bm_spdresist,
  bm_strresist, bm_frstgnt): Abilities, spell_type Ability. They are held only
  by Creature:BM_hircine_huntaspect, BM_hircine_spdaspect,
  BM_hircine_straspect and bm_frost_giant. No Script or result script names
  the ids (`rg` over tmp/en and src), so the player can never hold them, and
  OpenMW shows no creature's abilities. Optional tidy-up, after the sibling
  "werewolf resists" -> "Resistencias de hombre lobo": **Resistencias de
  Hircine** and **Resistencias de Karstaag**, which drop the developer "1".
  That would retire the `Resists # internal spell name (Karstaag Resists1)`
  allow row, which exists only for these four.
- Sound_* (25 Activators) and Script_IgnBBot2, Script_PlayScript,
  Script_Taren_Enable: mesh `EditorMarker.NIF`. OpenMW skips EditorMarker
  geometry in rendering and collision
  (`components/nifosg/nifloader.cpp`, `components/nifbullet/bulletnifloader.cpp`,
  f4bec41), so the player can neither see nor focus them.
- Developer NPCs and cells:
  - Npc:BM_snowarmortest, BM_snowarmortest_2 ("Snow Bear/Wolf armor test guy")
    and Chappy_test_guy: not placed, and no script spawns them.
  - Activator:test_stats "I setup your stats and stuff": only in ToddTest /
    Prueba de Todd.
  - Npc:lord cluttermonkey: only in the Clutter Warehouse dev cell.
  - Cells `Draugr Test` and `Mark's Script Testing Cell`, and the three
    vanilla dummies (STATUS C09).
  - Entry 12 keeps developer test records in English.
- GameSetting sKeyName_* captions (124 rows, e.g. "Web Back", "Right Enter",
  "Np Equals"): OpenMW names keys through SDL. The GMSTs appear only in
  `apps/opencs/model/world/defaultgmsts.cpp` (DECISIONS 12).
- GameSetting engine ids (sMagicBound*ID, sMagic*summon ids,
  sMagicCreature0xID; 33 rows) and placeholder values identical to the key
  (sEffectSummonCreature04/05, sMagicCreature04/05ID, sQuick0-9Xbox).

## Not findings, noted in passing

- Topic "corazón de Ghoul" capitalizes Ghoul mid-name (casing, not English).
- Activator talker_dae_sheogorath: "Estatua parlante de Sheorgorath" copies the
  English typo "Sheorgorath" (a typo, not English residue).
