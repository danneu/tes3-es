# Pre-release evaluation: the verification (2026-10-19)

This is the verifier's read of the 171 findings that 19 readers wrote under
`brief.md`. Nothing in `src/` was changed and nothing was committed.

Files in `scratch/20261019-eval/`:
- `verified.json`: one entry per verified edit. It has 402 entries on
  291 records, plus their `twins`. A pattern item (Task 2) expands
  to one entry per record.
  - `counted: true` marks the one entry that stands for an upheld reader
    finding.
  - `source_findings` names the reader findings as `file#index`, where
    the index is the position in that file's `findings` list.
- `rates.py`: computes the rates below from `verified.json`.
- `bookpop.py`: recomputes the DECISIONS 340 book population.
- `drift.py`: lists non-text fields that differ from the last master
  (Task 3a).
- `cells.py`: lists DELETED cell stubs short of vanilla and every live
  use of their English names (Task 3b).

Each verifier entry checked its `old` against the current `src/` text. No
record touched is voiced (`voice/provenance.json`) or keep-listed. So the
VOICED and KEEP-LISTED verdicts are empty, except where a CALL or LINK
says otherwise.

## Summary

Counts by reader finding (171; twins counted once, as the readers did):

| Verdict | Findings | MEANING err/min | NATURALNESS err/min | CONSISTENCY err/min | TYPO/GRAMMAR err/min |
|---|---|---|---|---|---|
| CLEAR | 115 | 4 / 35 | 1 / 21 | 0 / 19 | 6 / 29 |
| LINK | 7 | 1 / 0 | 0 / 2 | 0 / 3 | 0 / 1 |
| CALL | 12 | 0 / 0 | 0 / 2 | 0 / 9 | 0 / 1 |
| REJECT | 37 | 1 / 8 | 0 / 14 | 0 / 9 | 0 / 5 |
| VOICED, KEEP-LISTED | 0 | | | | |

Counts by entry in `verified.json`:

| Verdict | Entries |
|---|---|
| CLEAR | 278 |
| LINK | 14 |
| CALL | 63 |
| REJECT | 47 |

The pattern sweeps (Task 2) account for most CLEAR entries that no reader
counted. The CALL entries include the 43 "Durmiente" spans in 33 records
that the Durmiente CALL would lower. Six CLEAR entries of kind BUILD
restore the Bloodmoon summon visuals (Task 3a).

### Severity changed by the verifier

- **Downgraded to minor: GameSettings OpenMW never shows.**
  - sDialogMenu1, sEnchantmentMenu10, sWornTab, sSaveGameTooBig,
    sNotifyMessage6 and 20-23, and sMastPlugMismatchMsg.
  - sInventorySelectNoSoul, whose only call (`enchantingdialog.cpp`) is
    commented out.
- **08#0, "Cuentos confusos":** downgraded from error to minor.
- **Fix changed from the reader's proposal:**
  - sUntilHealed: "Hasta curarse", an infinitive label. The L10n key
    `Interface:UntilHealed` copies it (DECISIONS 147).
  - 09#9 and #10: "Su Majestad", the fossilized formula of GUIDELINES
    "Variety".
  - 07#11: "una persona más indicada".
  - 09#5: "culto a los ancestros" (336(3); "antepasados" would link).
  - 07#4: the twins number 18, not 15.
  - 17#0: the span is in 11652314692818029225, not the id the reader gave.

### Notable REJECTs

| Finding | Why rejected |
|---|---|
| 10#0 "les llamamos daedra", 16#6 "le llaman Nerevarine" | DECISIONS 47 keeps "le" with "llamar" in the naming sense ("se le llama Stalhrim"). The whole "llamar" family is settled. |
| 06#5, 07#2 "Culto Imperial" | A faction name in `tables/proper-nouns.tsv`. |
| 05#3 "vendedor de libros" | Settled by 277(1). |
| 16#7 "Mujer Sabia" | `tables/proper-nouns.tsv` cites this record. |
| 11#0 / recall#5 "Seis peces", recall#4 "Libros raros de Jobasha" | Prose may use sentence case (333(2), 342 Rejected). |
| 18#0 Karstaag "él" | The English is just as ambiguous. |
| 17#3 | An English slip kept by 313(3). |
| 05#0, east and west swapped in the Balmora line | 314(3) keeps an English slip that only changes a fact, and the side of the river is a fact. If the owner wants it fixed (the line copies bk_guide_to_balmora, every other source puts the Commercial District west, and the player may act on it), that means amending 314(3). |
| 01#28 "Tópicos" | Accepted American usage, a word choice. |

Also rejected as word choice or not a calque:
- 01#12, #14, #15, #17, #18, #21, #25, #27;
- 02#1, #9;
- 04#0, #6;
- 05#4 ("un cuchilla oscura" is grammatical, like "un espada");
- 12#0;
- 16#0, #3.

## Task 3: build-level bugs

The OpenMW reference is `references/openmw` at f4bec41 (tag `stable`,
openmw-0.51.0).

### 3a. sMagicFabricantID breaks Summon Fabricant (CLEAR, error)

**The bug.**
- The Morrowind plugin sets sMagicFabricantID to "Fabricant", in
  `src/Espanol - Morrowind/01_GameSetting.json`. It has been there since
  the initial commit (upstream).
- Tribunal.esm and Bloodmoon.esm both set "Fabricant_summon".
  Morrowind.esm does not define the setting at all.
- An ESP loads after every ESM, so "Fabricant" wins.
- No creature "fabricant" exists in any master or plugin. The summon
  creature is `fabricant_summon` (Tribunal).

**How OpenMW fails.**
- `apps/openmw/mwmechanics/summoning.cpp#getSummonMap` builds the
  creature RefId from the setting's string.
- `summonCreature` catches the failed `ManualRef` and logs "Failed to
  spawn summoned creature". Nothing appears.
- The only user is the enchantment `mazedband`: SummonFabricant, cast
  when used, on Barilzar's Mazed Band (`mazed_band_end`). That is the
  Tribunal main quest's ring.

**The fix.** Set the value to `Fabricant_summon` in the Morrowind plugin.
DECISIONS 204(1) keeps the expansion-only GameSettings there. Do not
delete the record.

**A sweep of every GameSetting in the three plugins against the last
master that defines it** (Morrowind < Tribunal < Bloodmoon):
- The id-valued settings are the 41 `sMagic*ID` that `summoning.cpp` and
  `spelleffects.cpp` read. Every one equals its last master's value
  except sMagicFabricantID, and every one names an existing record.
  - sMagicCreature01-03ID already carry Bloodmoon's ids (200(3)).
  - sMagicCreature04/05ID keep Bloodmoon's placeholder.
- No numeric GameSetting differs from its last master.
- `just _esm-reverts` reports 0.

**Why `check_esm_reverts.py` missed it.** It has two blind spots.
1. The script flags a leaf only when the value equals an earlier
   master's value ("a revert"). Its docstring says this rule exists so
   that a translated string, which matches no master, never registers.
   "Fabricant" matches neither Tribunal's nor Bloodmoon's value, and
   Morrowind.esm has no such setting, so it passes as if it were a
   translation. The script has no idea of which strings are ids.
2. It compares only records whose key two or more masters define (the
   `multi` filter). A record one master alone defines is never checked.
   This is how the Bloodmoon plugin blanks the cast, bolt and area
   visuals of SummonWolf and SummonBear (Bloodmoon-only effects) and
   passes. Those six fields are CLEAR entries of kind BUILD: restore
   `VFX_ConjureCast`, `VFX_ConjureBolt` and `VFX_ConjureArea` (DECISIONS
   200(1)).

**Recommended check change.**
1. Treat a String GameSetting whose id ends in `ID` (or whose last-master
   value resolves to a record id in the masters) as data, not text.
   Require it to equal the last master's value, or at least to name an
   existing record.
2. More generally, flag any non-text leaf that differs from the last
   master, not only one that equals an earlier master.
3. Drop the `multi` filter for that comparison, so records one master
   alone defines are checked too.

**Do the other id fields resolve?** Every id-valued field in the
three plugins was checked against the record ids of the masters and the
plugins: `script`, `enchanting`, `class`, `race`, `faction`, inventory
items, NPC and race spells, and travel-destination cells. No id fails to
resolve. So sMagicFabricantID is the only dangling id. The added scripts
`PfP_umbraScript` (Npc umbra) and `BAR_packrat_scr` (Creature
rat_pack_rerlas) exist in the plugins, which suggests the upstream
absorbed another patch's edits.

**Other non-text drift.** `drift.py` (changes 2 and 3) finds non-text
leaves that differ from every master. These are not reverts. They mostly
come from the upstream Spanish data (initial commit).

| Records | Field | Our value | Master value |
|---|---|---|---|
| 37 bows, arrows and darts | slash/thrust max | 1 | 0 |
| The race spell lists (argonian, high elf, imperial, khajiit, nord, redguard, wood elf) | spells | other order | |
| Npc Yakov | mesh | empty | `anim_dancingGirl.NIF` (he would lose his dance animation) |
| Npcs Goris the Maggot King, Luven, Crazy Batou | ESSENTIAL flag | flipped | |
| Npcs (several) | class, services, AI fight/alarm | changed | |
| `paur maston` | spells, stats | missing | present |
| Npcs `asciene rane`, `effe_tei` (Tribunal) | travel_destinations | added | none |
| MagicEffect SummonWolf, SummonBear (Bloodmoon plugin) | cast/bolt/area visuals | blank | VFX_Conjure* (no conjure VFX) |
| Enchanting `stroris_en` | cost, charge | 0 | 5 / 25 |
| Weapon enchantments (`iron viperskewer` and others) | enchantment | `*_enu` | `*_en` |
| Lights (4) | time | changed | |
| Container inventories (2) | inventory | extra items | |
| Spell `helljoint` | type | Blight | Disease |

`skillmephala_sp` has a duration of 30 against 60. The 132 beast NPCs
with an empty mesh are harmless: `apps/openmw/mwclass/npc.cpp#getModel`
falls back to the beast animation for a beast race.

These are not translation and need an owner pass: decide per row whether
the upstream value was a deliberate fix (`python3
scratch/20261019-eval/drift.py` lists them). Only the summon visuals
are entered in `verified.json`, because a blank visual cannot be a
deliberate fix.

### 3b. English Bloodmoon cells beside their Spanish clones (intended, but 34 stubs are incomplete)

**The design.** The ESM format keys a cell by name. A renamed cell is
therefore a DELETED English record beside a Spanish clone (DECISIONS 203).
"Solstheim, Castle Karstaag, Tower" and the other cells the reader named
are such stubs: flag DELETED, `IS_INTERIOR`.

**What the engine does.** `Store<ESM::Cell>::load` (store.cpp) inserts
the cell and merges its references before it reads the deleted flag, and
never erases a cell. So a stub empties its cell only through one DELETED
reference per vanilla object. 203 added those lists to the 47 stubs that
had none.

**What 203 missed.** The stubs that already carried a few deleted
references were never completed. Counted against the vanilla reference
lists in `tmp/en`:

| Plugin | Stubs short of vanilla | Live vanilla objects left |
|---|---|---|
| Bloodmoon | 34 | 1 to 430 per cell |
| Tribunal | 1 | 160 |
| Morrowind | 7 | 1 to 3 per cell |

- **Bloodmoon examples:**
  - Castle Karstaag, Caverns of Karstaag: 165 of 166 objects live,
    including the PERSISTENT scripted activator `active_BM_karstaag`.
  - Castle Karstaag, Throne Room: 36 of 37 live.
  - Gandrung Caverns: 284 of 289 live.
  - Tombs of Skaalara: 306 of 329 live.
  - Mortrag Glacier, Inner and Outer Ring and Huntsman's Hall.
  - Fort Frostmoth's Armory, Carius' Chambers, General Quarters and
    Shrine.
  - The Raven Rock Bar, Trader, Smith and Mine.
  - Six Skaal Village houses.
- **Tribunal:** Old Mournhold: Forgotten Sewer, with 160 live objects,
  among them the NPC `Golena Sadri_a`.
- **Morrowind:**
  - The ghost cells hold second copies of `hecerinde`, `nine_toes` and
    `asciene rane`. The clones place new references of the same NPCs.
  - Asciene Rane's reference comes from Tribunal.esm, which the Morrowind
    plugin cannot delete.
  - The other Morrowind gaps are a bed, an amulet, two teleport enablers,
    a NorthMarker and ToddTest crates.

**Can a player see it?** No. 203's scan covered only its 49 names, so
`cells.py` checked these 42 again:
- **Doors.** Every master door into one of these cells is re-declared by
  a plugin with the Spanish destination, except doors that sit inside
  another ghost cell (Fort Frostmoth's quarters, the Raven Rock mine
  cells, Mortrag Glacier's Entry, the Forgotten Sewer trapdoor).
- **Travel.** The only travel destination is the test NPC `todd` to
  ToddTest.
- **Text.** No text, script, filter or speaker cell in any plugin names
  one of these cells.
- **Clones.** `hecerinde`, `nine_toes` and `asciene rane` each have a live
  copy in their Spanish clone ("Balmora, Casa de Hecerinde", "Balmora,
  Casa de Nueve-Dedos", "Ebonheart, Cámaras del Gran Consejo"), so the
  Tribunal boat and the quests use the right copy.

So a player meets these cells only through `coc` or a mod. The risk is
duplicate objects, among them the PERSISTENT `active_BM_karstaag`, which
no script addresses by id. The affected NPCs are not persistent.

**Recommendation.** Extend 203's repair to every DELETED stub whose
deleted-reference list is shorter than the vanilla list. Add a gate that
compares each stub's deleted references with the vanilla references by
RefNum. A reference added by a later master (Asciene Rane) needs the
deletion in that master's plugin.

**Side note.** The topic id "Glaciar de Mortrag" differs from the cell
"Solstheim, Glaciar Mortrag" (from reader 18's notes). That is prose
against a cell name, not a build fault.

### 3c. sLevelUpMenu1 (CLEAR, error)

`apps/openmw/mwgui/levelupdialog.cpp` sets
`"#{sLevelUpMenu1} " + toString(level)`. The value "Has subido un nivel "
(with a trailing space) shows as "Has subido un nivel  5". The fix is
"Has subido al nivel", with no trailing space, which shows as "Has subido
al nivel 5". "Has ascendido al nivel" is equally correct.

### 3d. Other engine claims, confirmed

- **sGold:** `dialogue.cpp` prints `"#{sGold}: " + gold`, so the leading
  space of " Oro" shows in the dialogue, travel, training, spell and
  repair windows (01#29, CLEAR).
- **Labels the readers placed on screen:**
  - sEnchantmentMenu6: the enchanting layout.
  - sRangeDes: the effect editor tooltip.
  - sInputMenu1: class.cpp DescriptionDialog.
  - sUntilHealed: the wait layout.
  - sSellerGold: tradewindow.
  - sNotifyMessage51: repair.cpp and recharge.cpp.
- **Unused GameSettings:** sDialogMenu1, sEnchantmentMenu10 and
  sMastPlugMismatchMsg have no reader in `apps/`.
- **Topic matching:** the matcher `apps/openmw/mwdialogue/keywordsearch.cpp`
  folds each character with `Misc::StringUtils::toLower`, which is
  ASCII-only (`components/misc/strings/lower.hpp`; multibyte characters
  are unchanged). A case-only change keeps a link
  only when the changed capital is ASCII. "Él" against "él" would break
  it. This applies to every case-only fix below; none of the CLEAR ones
  changes an accented capital.
- **Journal links:** the journal links known topics
  (`journalviewmodel.cpp#ensureKeyWordSearchLoaded`), which matters for
  17#4 and 18#4.

## Task 2: cross-cutting patterns

### 2a. `%Faction` with no article

**Filtered lines (CLEAR).** Only the Greeting 4 and 6 records with a
faction filter lack the article: 03#1, #2 and #3 and their twins, 7
records.

| Faction | Fix |
|---|---|
| Fighters Guild | "al %Faction" |
| Hlaalu | "a la %Faction" |
| Redoran, Hlaalu, Telvanni | "de la %Faction" |

The chargen captain line 1089120605269088053 (Imperial Legion) also
takes "de la". Every other faction-filtered line already carries the
article that matches the Spanish faction name's gender. Reader 04
confirmed this for the Service Refusal sets.

**Unfiltered lines (CALL).** 714212201106014849, 18977317001260911679 and
the Trasfondo lines 178622957440379472, 28500140682499026062 and
206847122036726324. The project has no construction for these yet.
- Recommended: "la facción %Faction" ("Te expulsaron de la facción
  %Faction.").
- Rejected: "de tu facción, %Faction" (stiff, and wrong after an
  expulsion or for the speaker's own faction), and per-faction copies.

### 2b. "Lord" with no name after it

Ruling, from DECISIONS 46, 313(5), 314(4), 317, 319, 343 and GUIDELINES
"Names":
- "Lord X" stays.
- A bare "the Lord" is "el señor" (GUIDELINES: "the Lord and Lady" with
  no name is "el señor y la señora").
- "the Lord of <place>" is "el señor de <place>" (313(5): "el señor y la
  señora de Mournhold").
- A possessive with no name is "tu/su/nuestro señor".

Results: 94 hits, all in the Morrowind plugin, none voiced or
keep-listed.

| Form | Records | Verdict |
|---|---|---|
| Bare "el Lord" | 19 | CLEAR. Includes 07#4, "el señor y Padre de la Montaña" (a byname keeps its capitals). |
| "un Lord daedroth" | 1 | CLEAR, "un señor daedroth" |
| "Lord of <place>" | 13 spans in 9 records | CLEAR |
| Possessive, no name | 26 | CLEAR. Includes 07#5 and 16#5. |
| "la amistad del Lord" (7515207672663932667) | 1 | LINK: "amistad del Lord" is a topic id; rename to "amistad del señor" through `scripts/rename_topic.py` |
| Possessive plus a name ("tu Lord, Dagoth Ur") | 21 | CALL, below. Includes 03#5, 07#6, 08#9. |
| ALMSIVI triad (342), the scare-quoted title for Lord Irarak, "Lord-mago", "Lord alta inspectora" | 13 | REJECT, left |

The "Lord of <place>" spans are in bk_redbook426, bk_yellowbook426,
bk_widowdeed, bookskill_light armor3 ("del Lord de Gaer", 15#1) and four
dialogue lines.

Outside the scope: bk_yellowbook426's "Lady de la plantación Omani"
should be "señora de la plantación Omani" by the same rule.

### 2c. MagicEffect patterns

All hits are in `src/Espanol - Morrowind/07_MagicEffect.json`; no other
plugin carries a bad copy. One entry per record:

| Pattern | Records | Fix |
|---|---|---|
| "(por ejemplo," for "i.e." | 12 | "(es decir," |
| "durante la duración" | 12 | per record |
| "que le ataque" | 15 summons | "que ataque al lanzador" |
| "sea matada" | 16 (the 15 plus SummonGhost) | "muera" |
| "re-equipada/o" | 11 Bound effects | "se vuelve a equipar automáticamente" and similar |
| "y" closing a negated list | 8 (5 with an English serial comma) | "ni" |

- The other 32 "por ejemplo" in `src/` render "e.g.", "for example" or
  "for instance".
- No line-broken "re-\nequipada" exists; the reader was wrong there.
- SummonFabricant (Tribunal) is rewritten to its siblings' form with
  "invoca".
- "le llaman Nerevarine" and "les llamamos daedra" are not leísmo: DECISIONS
  47 keeps "le" with "llamar" in the naming sense. REJECT.

### 2d. Name capitals

The rule: a banner names its cell verbatim (333(1)). Prose may use the
cell form, sentence case or lower case (333(2), 342 Rejected). A form
that is none of these is fixed.

| Name | Ruling |
|---|---|
| Seis Peces | The banner `active_sign_c_inn_02` "Seis peces" becomes "Seis Peces" (CLEAR). Prose "Seis peces" is REJECT. |
| Taberna A Medio Camino | The banner `furn_sign_inn_halfway` and 19-20 prose records take "Taberna A Medio Camino" (CLEAR; 340(1) set the cell form for prose). "A medio camino" is neither the cell form nor sentence case. |
| Libros Raros de Jobasha | The banners match the cell. Prose sentence case is REJECT. |
| Libro rojo / amarillo / marrón | CLEAR in 16 records, after the book names "Libro rojo del año 426 3E" and so on. |
| Mujer Sabia | REJECT: `tables/proper-nouns.tsv` protects the office phrase (GUIDELINES "Names"). |
| durmiente / Durmiente | CALL (below). 08#10-12 are moved from CLEAR to CALL. |

### 2e. "la cinta" for Barilzar's Mazed Band

Six Tribunal records, all CLEAR MEANING error, "cinta" becomes "sortija"
(336(3) already ruled "la sortija"):
- the journals 11652314692818029225 (17#0) and 3778226541834828937 (17#1);
- four lines of the topic "Sortija laberíntica de Barilzar", one of them
  with two spans.

The other "cinta" hits in `src/` are real ribbons.

### 2f. Class words in prose

| Line | Ruling |
|---|---|
| Savant "Soy un sabio" (05#2) | CLEAR, "erudito/erudita", 4 records |
| Merchant "Soy comerciante" (05#7) | LINK: the Merchant class is "Mercader" and Trader is "Comerciante". "mercader" is a topic id, so the fix adds a link row. |
| Bookseller, Clothier (female), Warlock (female) | Settled by 277 |
| Trader lines | Use both "mercader" and "comerciante"; no entry |
| Pauper "pobre" against the class "Mendigo" | Noted only |

## LINK list (each needs `scripts/rename_topic.py` or a link-row change)

| Finding | Change | Ripple |
|---|---|---|
| 03#0 (MEANING error) | Topic "altos cargos" becomes "lugares altos" (Ajira sells levitation, "high places") | Ajira's 2 greetings and her topic answer 1060424891210213132. The 4 "amigos en altos cargos" rumor lines keep their text and lose an accidental link: 4 rows out of `linkmap/links.tsv`, 2 renamed. |
| 07#3 | Topic "Informar a Caius Cosades" becomes "Presentarse ante Caius Cosades", the quest title | The Órdenes line, 2 Greeting 5 lines, 3 links.tsv rows, 1 topics.tsv row. 2572521291321832207 "Debes informar a Caius Cosades" must stay learnable. |
| 2b | "amistad del Lord" becomes "amistad del señor" | One topic rename |
| 05#7 | "Soy mercader." | Adds a "mercader" link row |
| 06#0 | "Cammona" becomes "Camonna" | Adds a "Camonna Tong" link |
| 16#4 | "pez carnicero" becomes "peces carniceros" | Drops the journal link |
| 17#4 | Tribunal topic "esta materia" becomes "este asunto" (336(3)) | 12 lines say "esta materia", 4 with declared links. 48 lines already say "este asunto" and would start to link Helseth's topic, so check them before the rename. 11#6 (Tienius Delitian, no declared link) is a plain CLEAR. |
| 18#4 | "hacer el trabajo con Carius" becomes "colaborar con Carius" | 5 BM_WildHunt journals. The phrase keeps an accidental journal link to the Morrowind topic "trabajo", which no Bloodmoon line answers. |

## CALL list (for the owner, one at a time)

1. **"tu Lord, Dagoth Ur" (21 records; 03#5, 07#6, 08#9).**
   - Recommended: "tu señor, Dagoth Ur". It is devotional speech, like
     317(2)'s "nuestra señora Almalexia", and it matches the "tu señor" of
     the no-name lines in the same sermons.
   - Rejected: "tu lord, Dagoth Ur", after 343(3)'s "mi lord Molag Bal".
     That was a vocative kept as found, not a rule, and one sermon would
     then say "tu señor" and "tu lord" side by side.
2. **"Durmiente" / "durmiente" (08#10-12; 33 capitalized against 48
   lower-case mid-sentence uses). The 43 spans to lower are CALL entries
   in `verified.json`.**
   - Recommended: lower case under DECISIONS 46, as a member noun. The
     quest titles already read "Los durmientes despiertan", and the topic
     links survive (the "D" is ASCII).
   - Rejected: a capitalized "Durmiente" with a `proper-nouns.tsv` row.
     The English quotes ('Sleeper') support it, but 46 lowercases member
     nouns.
3. **Unfiltered `%Faction` (5 records; 03#3's twin, 04#2, the Trasfondo
   lines).**
   - Recommended: "la facción %Faction".
   - Rejected: "de tu facción, %Faction", and per-faction copies.
4. **05#5, "moverme con ocultación" (4 Thief records).**
   - Recommended: "a escondidas".
   - Rejected: keeping the skill-name echo. It is grammatical, so it is
     not CLEAR.
5. **05#6, "labores forzadas" (74 occurrences).**
   - Recommended: a sweep to "trabajo forzado", the form 163(2) chose for
     the same collision with the topic "trabajos".
   - Rejected: "trabajos forzados", which links "trabajos".
6. **16#1 and #2, prophecy titles ("el Extraño", "Las Siete
   Maldiciones").**
   - Recommended: the prophecy names keep their capitals, as 264(2) rules
     for "las Siete Visiones". The book names follow: "El Extraño", "Las
     Siete Maldiciones", "La Profecía Perdida".
   - Rejected: lowering the quotes to the books' current sentence case.
     That would leave "Siete Visiones" as the only capitalized prophecy.
7. **18#1, frost giant.**
   - Recommended: "gigante de hielo". Every Frost record uses "de hielo".
   - Rejected: "gigante de escarcha", the Thirsk books' form (6 records
     against 4). No term is settled.

## Task 4: rates

Only upheld findings count: CLEAR and LINK, at the verified kind and
severity, with twins counted once as the readers did. CALL does not count.

### Set B dialogue

400 lines, 11,266 English words (chunks 10 and 11).

| Kind | Severity | n | per 100 lines (Wilson 95%) | per 1000 words (exact Poisson 95%) |
|---|---|---|---|---|
| MEANING | error | 0 | 0.00 (0.00-0.95) | 0.000 (0-0.33) |
| MEANING | minor | 3 | 0.75 (0.26-2.18) | 0.27 (0.06-0.78) |
| NATURALNESS | minor | 1 | 0.25 (0.04-1.40) | 0.09 (0.00-0.50) |
| CONSISTENCY | minor | 1 | 0.25 (0.04-1.40) | 0.09 (0.00-0.50) |
| TYPO/GRAMMAR | minor | 1 | 0.25 (0.04-1.40) | 0.09 (0.00-0.50) |
| all | | 6 | 1.50 | 0.53 (0.20-1.16) |

**Against DECISIONS 340.**
- 340 found 0.25 meaning errors per 100 lines (Wilson 0.04-1.4), 0.08 per
  1000 words (upper 0.47). This sample found 0 (upper 0.95 per 100
  lines, 0.33 per 1000 words). The two agree.
- Pooled, 1 error in 800 lines: 0.125 per 100.
- The minor-plus-non-MEANING-error rate is 1.50 per 100 lines, against
  340's MINOR rate of about 2.75. These are loosely comparable only
  (manifest "Comparing with 340").

### Set B books

40 books, 38,918 words.

| Kind | Severity | n | per 1000 words (95%) |
|---|---|---|---|
| MEANING | error | 0 | 0 (upper 0.095) |
| MEANING | minor | 1 | 0.026 |
| CONSISTENCY | minor | 3 | 0.077 |
| TYPO/GRAMMAR | minor | 2 | 0.051 |
| all | | 6 | 0.154 (0.057-0.336) |

- 340's bound was 0 meaning errors in 33,353 words (upper 0.11).
- Pooled with 340: 0 in 72,271 words, upper 0.051 per 1000.
- The population is now the corrected 429 books (below).

### Set A

A count, not an estimate. 4,681 items, 99,025 words.

| Category | Items | Words | Upheld | per 1000 w | per 100 items | MEANING err | NAT err/min | CONS err/min | TYPO err/min |
|---|---|---|---|---|---|---|---|---|---|
| opening | 38 | 1,846 | 0 | 0.00 | 0.00 | 0 | 0/0 | 0/0 | 0/0 |
| ini | 60 | 1,489 | 1 | 0.67 | 1.67 | 0 | 0/1 | 0/0 | 0/0 |
| l10n | 177 | 1,021 | 1 | 0.98 | 0.56 | 0 | 0/0 | 0/0 | 0/1 |
| gmst | 1,041 | 3,238 | 20 | 6.18 | 1.92 | 2 | 1/6 | 0/0 | 2/1 |
| descriptions | 216 | 7,306 | 19 | 2.60 | 8.80 | 0 | 0/3 | 0/1 | 0/10 |
| names | 479 | 1,056 | 1 | 0.95 | 0.21 | 0 | 0/0 | 0/0 | 1/0 |
| persuasion | 483 | 5,772 | 2 | 0.35 | 0.41 | 0 | 0/0 | 0/1 | 0/1 |
| greeting | 481 | 10,204 | 6 | 0.59 | 1.25 | 1 | 0/0 | 0/2 | 3/0 |
| generic topics | 456 | 22,628 | 10 | 0.44 | 2.19 | 0 | 0/2 | 0/4 | 0/1 |
| main-quest dialogue (A1) | 445 | 18,668 | 33 | 1.77 | 7.42 | 0 | 0/7 | 0/4 | 0/11 |
| main-quest journals | 805 | 25,797 | 12 | 0.47 | 1.49 | 2 | 0/2 | 0/5 | 0/1 |
| **all** | 4,681 | 99,025 | 105 | 1.06 (0.87-1.28) | | 5 (0.05 per 1000 w) | 1/21 | 0/17 | 6/26 |

The set A MEANING errors (5):
- sEnchantmentMenu6 "Cambiar" for "Chance";
- sInPrisonTitle "Tiempo de servicio" for "Serving time";
- 03#0 "altos cargos" for "high places" (LINK);
- 17#0 and 17#1, "cinta" for the Mazed Band.

The set A error-severity items (12):
- MEANING: the 5 above.
- NATURALNESS: sRangeDes.
- TYPO/GRAMMAR:
  - sMagicFabricantID;
  - sLevelUpMenu1;
  - the missing %Faction article (03#1-3);
  - "Hacha. batalla" (4 Bloodmoon weapon names).

The gmst and descriptions density comes from short labels and from
pattern faults the reader counted once (2c).

### Recall (chunk 11, two readers)

Both readers read all 200 items and 5,822 words.

| | Reader 11 | Recall reader |
|---|---|---|
| Raised | 7 | 7 |
| Upheld | 6 | 5 |

- **Upheld by both: 3** (escudero, Khajiit/Khajiita, Tribunal ... son).
  Union: 8.
- **MEANING:** reader 11 has 3 and the recall reader 2. They share 1
  (escudero), union 4. Only reader 11: Casa dunmer and llamarada. Only
  the recall reader: "La leyenda del asesino de Nerevar".
- **NATURALNESS:** 1 each, shared 0. Reader 11 has "esta materia", the
  recall reader "mandado este encargo".
- **CONSISTENCY:** 1 each, shared 1.
- **TYPO/GRAMMAR:** 1 each, shared 1.
- **Both raised and both rejected:** "Seis peces" in prose. The recall
  reader also raised "Libros raros" (rejected).
- **Capture-recapture.** Upheld total about 6 x 5 / 3 = 10, so one reader
  catches about 55%. On MEANING it is 3 x 2 / 1 = 6, about 40-50%.
- The sample counts are therefore lower bounds, as in 340. No reader
  raised a MEANING error in set B, so the error rate is a bound, not a
  point estimate.

## The DECISIONS 340 book population, corrected

340's script looked up a book's English by its exact-case src id, while
`tmp/aligned.tsv` stores Book ids in lower case. So every book whose id
has a capital found no English and dropped out (manifest.md "Books").
`bookpop.py` reproduces both populations from the current tree:

| | Books with text (not keep-listed) | 10+ words | Bands 10-149 / 150-599 / 600-1499 / 1500+ |
|---|---|---|---|
| 340 (exact-case lookup) | 396 | 268 | 132 (7,230 w) / 56 (20,312) / 54 (55,204) / 26 (55,431) |
| Corrected | 564 | 429 | 173 (9,803 w) / 104 (36,060) / 95 (95,997) / 57 (119,744) |

- 340's sampling frame had 138,177 book words of 10+ words. The real
  frame has 261,604, about 1.9 times as much.
- The real population has 135 books under 10 words, not 128.
- 340's claim that "290 of the 396 books not keep-listed have now been
  read whole" is 290 of 564.
- The capitalized-id books the short-book audit never saw are 41 in the
  10-149 band and 7 under 10 words, less any drawn in this sample.
- The bound of 0 meaning errors in the sampled books still holds. It now
  rests on a frame twice as large, and with this sample the pooled bound
  is 0.051 per 1000 words.
- **340's text needs a correction entry** (DECISIONS is append-only):
  "268 books" becomes 429, "396" becomes 564, and "290 of the 396"
  becomes "290 of the 564".
