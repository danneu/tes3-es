# spell-allow.txt audit (2026-10-16)

Read-only audit. Nothing in `src/`, `spell-allow.txt` or any list was edited.
Prompted by DECISIONS 330(7): "Drake" survived in two Tribunal lines only
because spell-allow.txt had a row for it.

## Method

- `scratchpad/allow_audit.py` imports `scripts/spell.py` and `scripts/align.py`
  and walks exactly what `just spell` checks: `align.load_src_dirs(src/*/ + ini)`,
  `spell.record_texts`, `spell.tokens`, `spell.fold` (case-insensitive,
  accent-sensitive). Records in `spell-nofix.txt` and the `id:` rows of
  spell-allow.txt are the skip set, as in `spell.py#main`.
- **Stale** = a word row with no occurrence outside the skip set. No stale
  row occurs only inside skipped records (0 found), so every stale row is
  plainly unused.
- For used rows: es_ES and en_US hunspell were asked about the most common
  surface form. Every used row is still rejected by es_ES (0 redundant rows).
  Every row in these sets was read; contexts were pulled for every row
  with a lower-case hit or a reason that does not name its records: the 423
  rows en_US accepts (English-word candidates), the 1045 lower-case rows
  en_US rejects, the 314 capitalized rows used in lower case, the 63 rows
  that are a dictionary word with other accents, and the 201 rows with no
  reason. The remaining ~5600 capitalized "English masters" rows were not
  read one by one; an English common word among them would be in the en_US
  set.
- Every occurrence of each flagged word, uncapped, is in the appendix at the
  end, with NOFIX / KEEP / IDSKIP tags.

Helper scripts (typed Python, session scratchpad):
`/private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/allow_audit.py`
`/private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/analyze.py`
`/private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/accent.py`
`/private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/idrows.py`
`/private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/kinds.py`
`/private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/dump.py`.

## Counts

| | rows |
|---|---|
| word rows in spell-allow.txt | 7954 |
| `id:` rows | 8 |
| word rows still used | 7595 |
| stale word rows | 359 |
| used rows es_ES now accepts | 0 |
| SUSPECT (fix proposed) | 11 items |
| owner calls (uncited loans, English interjections) | 2 groups |
| reason text wrong, word OK | 6 rows |

OK used rows by kind, counted once per folded key (case pairs such as
Dwemer/DWemer/dwemer count once; 7326 keys; flagged words left out):

| kind | keys |
|---|---|
| proper noun or lore word from the English masters (names, places, demonyms, creatures such as guar, kwama, netch) | 6099 |
| valid Spanish form hunspell lacks (enclitics, diminutives, superlatives, -mente, RAE/DLE words, Latin American forms) | 831 |
| invented lore word or project coinage (riscazor, andahuesos, triolito, temblequera ...) | 130 |
| interjection, onomatopoeia, stutter, dialect respelling | 108 |
| developer, engine or UI text (record ids, key captions, test cells) | 108 |
| abbreviation or truncation for the 31-character limit, single letters | 35 |
| accepted loan with a cited decision or a DLE entry (berserker DECISIONS 36, grizzly 154(8), hardware, collage, mesera, frijoles, Esperanto book) | 9 |
| other, read and OK (Esstúpido, Exbanquero, Hrelvsuu, Ná, Sip, Hawker) | 6 |

Cited loans and settled forms checked and left alone: grizzly (DECISIONS
154(8)), berserker (36), goblin (terms goblin-bruiser.creature,
goblin-handler.creature; DECISIONS 154), troll (term trollkin.spell
"Estirpe de troll", DECISIONS 152; the DLE spells it "trol", es_ES accepts
"trol/troles", but the form is settled, so it is not flagged), Oblivion (157),
Scuttle (28), muthsera (299), draque/draques (13, 330), Sanguine (the
prince's own name in 5 prose lines; "Sanguíneo" is only the item brand, see
GUIDELINES "Names").

## SUSPECT items

Ordered by severity. "Row after fix" says whether the allow row goes stale.

### 1. "Hand" -- English title left in five Tribunal Npc names (the Drake pattern)

Row `Hand  # internal object id in script text (Right_Hand_of_Zenithar)`. The
reason does not describe a single counted hit: the script id is not checked
text. All 5 hits are Npc names (Tribunal, `14_Npc.json`):

| record | EN | ES now | proposed |
|---|---|---|---|
| Npc:arnas therethi | Hand Arnas Therethi | Hand Arnas Therethi | Mano Arnas Therethi |
| Npc:drals indobar | Hand Drals Indobar | Hand Drals Indobar | Mano Drals Indobar |
| Npc:sadas mavandes | Hand Sadas Mavandes | Hand Sadas Mavandes | Mano Sadas Mavandes |
| Npc:savor hlan | Hand Savor Hlan | Hand Savor Hlan | Mano Savor Hlan |
| Npc:vonos veri | Hand Vonos Veri | Hand Vonos Veri | Mano Vonos Veri |

Evidence: the order is "Manos de Almalexia" (`tables/proper-nouns.tsv`,
Faction:Hands of Almalexia) in every prose line ("una de las Manos de
Almalexia", the topic "Mano desaparecida"). GUIDELINES "Names": an Npc name
that begins with its title keeps that capital as the first word of a label
("Duque Vedam Dren"). No prose line repeats these five names, so no sweep.
Rejected: keeping "Hand" (DECISIONS 13: English words are translated; the
only English titles kept are Lord/Lady/Armiger). The Faction record has no rank names (DECISIONS 219 has nothing to follow),
so the order's own noun is the title. Row after fix: stale.

### 2. "dead" -- English word in a player Choice

`DialogueInfo:953143582754326842` (Tribunal, topic Sotha Sil), script_text
Choice:
- EN: `I found Sotha Sil dead, and killed Almalexia.`
- ES: `He encontrado muerto a Sotha Sil dead, y maté a Almalexia.`
- Proposed: `Encontré muerto a Sotha Sil y maté a Almalexia.` (matches the
  sibling 175649058167116682; drops the calque comma before "y"; one tense).

Row after fix: stale (its reason already says "untranslated English").

Incidental, same Choice in the Almalexia topic (meaning errors, not
allow-list matters): 27854294722000614405 and 30990172302627631518 say
"Encontré muerta a Sotha Sil", 2066941002246624310 says "Encontré muertos a
Sotha Sil"; Sotha Sil is male, so "muerto". 51692265709314169 has "Encontré a
Sotha Sil muerto, y maté" (comma). Suggest one wording for all six:
"Encontré muerto a Sotha Sil y maté a Almalexia."

### 3. "Encandenados" -- typo hidden by the `id:Script:shrineBalUr` row

`id:Script:shrineBalUr  # script source, MessageBox text glued by \n` skips
the whole record because `scripts/spell.py#tokens` strips `\\r\\n` but not
`\\n`, so every line start reads "nAhora", "nColumnas". The skip hides a real
error in the player-visible shrine poem (Morrowind `08_Script.json`):
- EN: `Shackled, these wayward servants serve the land,`
- ES: `Encandenados, estos descarriados sirvientes sirven a la tierra,`
- Proposed: `Encadenados, estos descarriados sirvientes sirven a la tierra,`
  (es_ES accepts "Encadenados").

Pivot worth pitching: make `spell.py#tokens` also replace a literal `\\n`
(as it does `\\r\\n`) and drop the `id:` row, so the poem is checked like any
other text. The other `id:` rows are fine (developer or engine-id text);
Script:SoundTest also carries "Parardo" (developer script, low priority).

### 4. "eI" -- capital I for l, under the row "Ei"

`Script:BILL_FG_Nchurdamz02` Say subtitle:
- EN: `I can smell the stench of the Daedroth. It is here and I will find it!'`
- ES: `Puedo oler eI hedor del Daedroth. ¡Está aquí y le encontraré!'`
- Proposed: `Puedo oler el hedor del daedroth. ¡Está aquí y lo encontraré!'`
  ("el"; lower-case "daedroth" as in all prose; "lo" for "it", no leísmo).

Row after fix: stays (Haj-Ei, Jeed-Ei).

### 5. "vice-mariscal" -- hyphenated prefix, and the project already writes "vicemariscal"

`DialogueInfo:198632767870215793` (topic "deudas de reparación de armadura"):
- EN: `I am the Deputy Marshal of the Buoyant Armigers and much too busy ...`
- ES: `Soy el vice-mariscal de los Boyantes Armiger ...`
- Proposed: `Soy el vicemariscal de los Boyantes Armiger ...`

"Birer Indaram es el vicemariscal Boyante Armiger" (topic "alguien en
particular") already has the joined form, and spell-allow already has
`vicemariscal  # vice + mariscal, regular compound`. The terms entry
deputy (Delegado) excludes "Deputy Marshal" without naming a form, so
nothing settled competes. `just ctx`: the only link is "Boyantes Armiger",
untouched. Row "Vice" after fix: stale.

### 6. "sub-razas" -- hyphenated prefix

Two Khajiit race lines, `DialogueInfo:2993731638832213154` and
`DialogueInfo:17981307113088716827`:
- EN: `Though the race has a variety of sub-types, ...`
- ES: `Aunque la raza se divide en muchas sub-razas, ...`
- Proposed: `Aunque la raza se divide en muchas subrazas, ...` (RAE: a prefix
  joins a single word). es_ES rejects "subrazas", so the fix adds a row
  `subrazas  # sub- + razas, RAE spelling without hyphen`. Row "sub" after
  fix: stale. `just ctx`: no topic "raza" or "razas" exists, so no link
  is lost. Incidental twin drift: 2993731638832213154 says "lo sagrado de
  la propiedad personal", 17981307113088716827 "la santidad de la propiedad
  personal".

### 7. "Bristleback" -- English species word in an item name; two sources disagree

`Ingredient:ingred_boar_leather` (Bloodmoon): EN `Bristleback Leather`, ES
`Cuero de bristleback`. Proposed: `Cuero de jabalí`.

- For: DECISIONS 154(6) says a bristleback is Solstheim's boar, "so the plain
  word is faithful", and lists "the ingredient" among the holdouts it fixed.
  The creature is "Jabalí colmilludo", and the Frossel note renders
  "bristleback meat" as "la carne de jabalí".
- Against: the rationale of the terms entry for the Riekling Boarmaster
  (`terms/core/collection.json`, "domajabalíes") says "the species name
  Bristleback stays untranslated in the ingredient and book rows". No book
  row carries the word any more; this ingredient is the last one.

Recommend "Cuero de jabalí" and correcting that term rationale; owner to
confirm because the two texts conflict. Both rows (Bristleback,
bristleback) go stale.

### 8. "Discount" -- English word in a visible MessageBox

`Script:TGDiscountScript`:
- EN: `1. Discount set to CrimeGoldDiscount %.0f`
- ES: `1. Discount asignado el valor de CrimeGoldDiscount %.0f`
- Proposed: `1. Descuento fijado en CrimeGoldDiscount %.0f` (CrimeGoldDiscount
  is the variable name and stays).

A leftover debug message, but a MessageBox the engine shows. The two rows
claim "script id"/"English word in a script id"; after the fix both go
stale. "CrimeGoldDiscount" is one token with its own row, which stays.

### 9. "Dewmer" -- vanilla English typo copied

`MiscItem:misc_dwrv_goblet10_tgcp`: EN `Large Dewmer Goblet`, ES `Cáliz dewmer
grande`. `just ctx` shows no quest or prose that relies on the spelling; the
four sibling goblets are "Cáliz dwemer decorado". Proposed: `Cáliz dwemer
grande`. Row "Dewmer" after fix: stale.

### 10. "Ginko" -- English misspelling copied

`Book:bk_specialfloraoftamriel`: EN `The Ginko leaves which are found along
...`, ES `Las hojas de ginko que se encuentran a orillas ...`. Proposed:
`Las hojas de ginkgo ...` (DLE "ginkgo"). es_ES rejects "ginkgo" too, so the
row changes to `ginkgo  # DLE`. Row "Ginko" after fix: stale.

### 11. Hyphenated or split prefixes in the 36 Lessons (KEEP records, hand edit only)

All four records are in `variety-keep.txt`: hand edit only.

| record | EN | ES now | proposed |
|---|---|---|---|
| Book:BookSkill_Armorer4 | his pre-chimerical form | su forma pre-quimérica | su forma prequimérica |
| Book:BookSkill_Axe4 | all the days of his pre-life | todos los días de su pre-vida | todos los días de su previda |
| Book:BookSkill_Armorer4 | I become effortlessly trans-immortal | me convierto en trans-inmortal sin esfuerzo | me convierto en transinmortal sin esfuerzo |
| Book:bookskill_long blade5 | Instinct is not reflex action, but mini-miracles held in reserve. | El instinto no es una acción refleja, pero mantenía mini milagros en reserva. | El instinto no es una acción refleja, sino minimilagros guardados en reserva. |

The last one is also a meaning error: "not X but Y" is "no X, sino Y", and
"mantenía" invents a verb and a tense. Each new joined word needs its own
row (es_ES rejects all four). Rows "pre", "trans", "mini" go stale. "supra
numerantes" (bookskill_light armor5) mirrors the English "two supra
numerates" and is left as it is.

Checked, no change: "Praceptor" in `Book:bk_ArcanaRestored` (KEEP) copies
the English "Praceptor Emeritus" exactly (the "Emeritus" row reason says
"Praeceptor"; the English has no "e"). An in-fiction spelling.

## Owner calls

### A. English loans with no decision found

Each is an English word in Spanish text with no DECISIONS entry or term
behind it. DECISIONS 13 says such words are translated unless a decision
keeps them. Recommendation per word; every occurrence is in the appendix.

| word | hits | where | recommendation |
|---|---|---|---|
| ghoul / ghouls | 28 + 6 | creature "Ghoul de ceniza", ingredient "Corazón de ghoul", ~30 prose lines | keep and record it as a lore creature word in a decision (Spanish fantasy usage; "gul" is neither DLE nor es_ES). Rejected: "necrófago" (a real word for a different creature type) |
| golem / golems | 11 + 2 | books (Heavy Armor3, firmament, destruction2, medium armor1), one dialogue line | change to the DLE spelling "gólem" / "gólems", including bk_firmament's constellation "el Gólem"; rows change accordingly |
| khan / khanes | 12 + 3 | Ashlander titles, "Cinturón de khan" | keep; "khan" is the root of the Ashlander ranks "ashkhan" and "gulakhan", which the project keeps, so a Spanish respelling would split the family; record it in a decision |
| Milady / Milord | 37 + 24 | Real Barenziah books (several KEEP), bookskill_illusion1 | keep and cite it in a decision: Spanish fiction uses "milady"/"milord" for English-style nobility (es_ES accepts "milord", not "milady"; check the DLE entry before citing it), and GUIDELINES keeps Lord/Lady before names (DECISIONS 314, 317). Rejected: "mi señora" everywhere (loses the courtly register the books lean on) |
| master / Master, plugins / Plugin | 4 + 4 | GameSettings sLoadingMessage1, sChangedMastersMsg, sMissingMastersMsg | keep as the modding terms (file type names), and cite it in a DECISIONS entry |
| ecdisiasta | 10 | a joke loan (ecdysiast) | keep; it is a deliberate joke |

### B. English interjections in barks

Attack/Hit voice subtitles and short lines. The audio is the English actor's
grunt, so the onomatopoeia may follow the sound; still, Spanish has its own
forms. Recommend the Spanish ones for spelled words, keep pure noises:

| word | records | proposed |
|---|---|---|
| ¡Hiss! | DialogueInfo 1742543092014321222, 1291291182609921551 (Attack) | ¡Sss! |
| ¡Hah! | DialogueInfo 28931117591670927209 (Attack) | ¡Ja! |
| ¡Oomph! | DialogueInfo 2050291021535613459 (Hit) | ¡Uf! |
| Humph | 7 lines (Hello and others; see appendix) | ¡Hum! / ¡Bah! by context |
| gulp gulp gulp | DialogueInfo 17132252272294027848 (Holmar) | *glup glup glup* |
| um | 5 hits, two in the NOFIX record 2414351711554517395 | eh / em |

## Rows whose reason is wrong (word is OK)

| row | reason says | the hits are |
|---|---|---|
| Hand | internal id Right_Hand_of_Zenithar | five Npc names (SUSPECT 1) |
| Discount / discount | script identifier | a visible MessageBox word (SUSPECT 8) |
| Var | abbreviation "Var." in spell names | 6 of 7 hits are the Bloodmoon idle "Var var var." (English says the same); 1 is "var." |
| videncia | "used where evidencia was meant" | both hits are correct: "maestro de videncia", "el don de la Videncia" |
| Hawker | untranslated English (pass 2) | the name Jon Hawker |
| Am | person name | also the deliberate break "el permiso del am... de Karstaag" |

## Protected records touched by any finding

- KEEP (`variety-keep.txt`, hand edit only): BookSkill_Armorer4,
  BookSkill_Axe4, bookskill_long blade5 (SUSPECT 11); bk_ArcanaRestored
  (Praceptor, no change); bk_RealBarenziah1, bk_realbarenziah4 (Milady,
  owner call A); BookSkill_Blunt Weapon4, bookskill_light armor5 and others
  carry only proper nouns.
- NOFIX (`spell-nofix.txt`, skipped by spell): DialogueInfo
  2414351711554517395 ("um", owner call B); BookSkill_Acrobatics2,
  BookSkill_Athletics2 (Cathay-Raht, OK); the na' dialect lines (OK).
- IDSKIP: Script:shrineBalUr (SUSPECT 3).

## Stale rows (359)

`line  word  # reason`. None occurs in a skipped record either. Several are
case or accent twins of a live form (Adamantium/adamántium -> adamantio,
Argonian, Daedras, Vvardenfel, Psijiic, teleportación), confirming the
rewrites that left them behind.

- 46 `abastecerle` # valid Spanish word or inflection missing from hunspell
- 60 `abrumante` # valid Spanish word or inflection missing from hunspell
- 65 `aceptablemente` # valid adverb
- 83 `activador` # valid Spanish word or inflection missing from hunspell
- 84 `acuchillamiento` # valid Spanish word or inflection missing from hunspell
- 95 `adamantium` # English masters, 28x
- 96 `Adamantium` # English masters, 69x
- 97 `Adamántium` # fantasy material
- 98 `adamántium` # fantasy material
- 156 `agasajante` # valid Spanish word or inflection missing from hunspell
- 169 `agradecidamente` # valid Spanish word or inflection missing from hunspell
- 174 `agrónoma` # valid Spanish word or inflection missing from hunspell
- 249 `alardeos` # valid Spanish plural
- 284 `aletado` # valid Spanish word or inflection missing from hunspell
- 294 `Alimahera` # game-world proper name
- 321 `aloe` # RAE admits both áloe and aloe
- 328 `Altmeriana` # game demonym
- 329 `Altmerianas` # game demonym
- 330 `Altmeriano` # game-world proper name
- 331 `Altmerianos` # game demonym
- 350 `alzadores` # valid Spanish word or inflection missing from hunspell
- 354 `amancebamiento` # valid Spanish word or inflection missing from hunspell
- 361 `amedrentamiento` # valid Spanish word or inflection missing from hunspell
- 363 `amenazantemente` # valid Spanish word or inflection missing from hunspell
- 406 `Andarysis` # English masters, 1x
- 468 `antidiplomático` # valid Spanish derivation
- 487 `anárquicos` # valid Spanish adjective
- 491 `Apañándoselas` # valid Spanish word or inflection missing from hunspell
- 494 `aplastándole` # valid Spanish word or inflection missing from hunspell
- 506 `apreciablemente` # valid Spanish word or inflection missing from hunspell
- 510 `Aprésenla` # ustedes imperative + clitic (variety pass)
- 561 `Argonian` # English masters, 321x
- 587 `Arnesianos` # game-world proper name
- 599 `arquetípico` # valid Spanish word or inflection missing from hunspell
- 602 `arremolinantes` # valid Spanish word or inflection missing from hunspell
- 608 `arriesgadamente` # valid Spanish word or inflection missing from hunspell
- 647 `aseémonos` # valid Spanish word or inflection missing from hunspell
- 701 `aspic` # culinary loan, glossed in the text
- 763 `aséate` # valid Spanish word or inflection missing from hunspell
- 769 `atemorizante` # valid Spanish word or inflection missing from hunspell
- 786 `atinadamente` # valid Spanish word or inflection missing from hunspell
- 791 `atractivamente` # valid Spanish word or inflection missing from hunspell
- 799 `Atrápame` # valid Spanish word or inflection missing from hunspell
- 831 `austeramente` # valid adverb
- 835 `autoproclaman` # valid Spanish word or inflection missing from hunspell
- 836 `autoproclamó` # autoproclamarse, valid derivation
- 853 `Ayleids` # English masters, 5x
- 856 `ayudándole` # valid gerund with enclitic
- 871 `babeante` # valid Spanish word or inflection missing from hunspell
- 888 `bailiazgo` # valid Spanish word or inflection missing from hunspell
- 969 `Bearclaw` # English masters, 27x
- 995 `bellísimamente` # valid Spanish word or inflection missing from hunspell
- 1090 `Blackrose` # English masters, 3x
- 1104 `Bodrums` # English masters, 1x
- 1140 `Boriane` # English masters, 1x
- 1147 `Bosmeriano` # game demonym
- 1148 `Bosmerianos` # game demonym
- 1161 `bragado` # valid Spanish word or inflection missing from hunspell
- 1251 `bulba` # in-game plant name (raíz de bulba)
- 1298 `calología` # valid Spanish word or inflection missing from hunspell
- 1312 `canopia` # anglicism for canopy
- 1349 `cautivante` # valid Spanish word or inflection missing from hunspell
- 1350 `cavilantes` # valid Spanish word or inflection missing from hunspell
- 1370 `certes` # English masters, 3x
- 1396 `Chimeriana` # game-world proper name
- 1397 `Chimeriano` # game demonym
- 1414 `chupitos` # valid Spanish word or inflection missing from hunspell
- 1415 `Churri` # term of endearment used as nickname
- 1423 `cimmeriana` # lore demonym
- 1438 `clarificadores` # valid Spanish word or inflection missing from hunspell
- 1471 `coléricamente` # valid Spanish word or inflection missing from hunspell
- 1475 `complacientemente` # valid Spanish word or inflection missing from hunspell
- 1476 `complementándole` # valid Spanish word or inflection missing from hunspell
- 1479 `comprensiblemente` # valid adverb
- 1480 `comprensivamente` # valid adverb
- 1482 `confabulador` # valid Spanish agent noun
- 1483 `confabuladores` # valid Spanish agent noun
- 1484 `conferirla` # valid Spanish word or inflection missing from hunspell
- 1490 `conjurándola` # valid Spanish word or inflection missing from hunspell
- 1495 `conseguibles` # valid Spanish derivation
- 1519 `copulación` # valid Spanish word or inflection missing from hunspell
- 1535 `cortándole` # valid Spanish word or inflection missing from hunspell
- 1542 `craftlord` # English masters, 1x
- 1543 `Craftlord` # English masters, 8x
- 1550 `criaturita` # valid Spanish word or inflection missing from hunspell
- 1555 `criándolos` # valid gerund with enclitic
- 1565 `cuandoquiera` # valid Spanish adverb
- 1566 `Cuandoquiera` # valid Spanish adverb
- 1575 `culparles` # valid enclitic form
- 1601 `cómos` # valid Spanish word or inflection missing from hunspell
- 1620 `Daedras` # game creature plural
- 1621 `daedras` # game creature plural
- 1622 `daedron` # English masters, 1x
- 1623 `daedrons` # English masters, 1x
- 1643 `daimons` # English masters, 3x
- 1741 `dañarle` # valid enclitic form
- 1751 `debiluchos` # valid Spanish word or inflection missing from hunspell
- 1758 `deferencial` # transparent derivation of "deferencia"; RAE prefers "deferente"
- 1759 `deformarla` # transparent, valid Spanish derivation
- 1761 `Dejémoslo` # valid form with enclitics
- 1789 `denodadamente` # valid adverb
- 1797 `derrotarle` # valid enclitic form
- 1798 `desactivable` # valid Spanish word missing from the dictionary
- 1804 `desconcertadamente` # regular -mente adverb, valid formation
- 1806 `descoordinación` # valid Spanish word missing from the dictionary
- 1807 `descoordinado` # valid Spanish word missing from the dictionary
- 1808 `desecándola` # valid Spanish word missing from the dictionary
- 1813 `deshonrarla` # transparent, valid Spanish derivation
- 1814 `desigualmente` # valid adverb
- 1815 `desinvocación` # valid Spanish word missing from the dictionary
- 1816 `deslumbrarle` # transparent, valid Spanish derivation
- 1820 `despilfarros` # valid Spanish word missing from the dictionary
- 1822 `destacadamente` # regular -mente adverb, valid formation
- 1858 `diplomáticamente` # regular -mente adverb, valid formation
- 1872 `disonantemente` # regular -mente adverb, valid formation
- 1909 `dormitante` # regular present-participle adjective, valid formation
- 1927 `Dozsa` # English masters, 1x
- 2062 `dubitativamente` # regular -mente adverb, valid formation
- 2092 `Dunmeriana` # game demonym
- 2093 `Dunmerianas` # game-world proper name
- 2094 `Dunmeriano` # game-world proper name
- 2095 `Dunmerianos` # game demonym
- 2159 `efusividad` # valid Spanish word missing from the dictionary
- 2245 `empapándolos` # transparent, valid Spanish derivation
- 2247 `empuñador` # valid Spanish agent noun
- 2256 `encararlo` # transparent, valid Spanish derivation
- 2261 `encolerizadamente` # regular -mente adverb, valid formation
- 2298 `ensalzándola` # valid Spanish word missing from the dictionary
- 2303 `Entronizador` # valid Spanish word or inflection missing from hunspell
- 2384 `esclavismo` # valid Spanish word missing from the dictionary
- 2385 `esclavizadores` # valid Spanish word missing from the dictionary
- 2386 `Escondámonos` # valid Spanish word or inflection missing from hunspell
- 2387 `escrib` # game creature name (scrib)
- 2399 `espantosidad` # valid Spanish word missing from the dictionary
- 2402 `espoleándola` # valid Spanish word missing from the dictionary
- 2403 `esprintó` # valid Spanish word missing from the dictionary
- 2404 `espumajeante` # regular present-participle adjective, valid formation
- 2405 `espumeante` # regular present-participle adjective, valid formation
- 2420 `estrangulándome` # valid Spanish word missing from the dictionary
- 2445 `excitadamente` # regular -mente adverb, valid formation
- 2447 `exculpaciones` # valid Spanish word missing from the dictionary
- 2452 `exterminación` # valid Spanish noun
- 2454 `extrapolación` # valid Spanish word missing from the dictionary
- 2455 `extravagantemente` # regular -mente adverb, valid formation
- 2468 `facilitador` # valid Spanish word missing from the dictionary
- 2476 `Fadomay` # lore name (variant of Fadomai)
- 2553 `fatigadamente` # valid adverb
- 2570 `favorecimiento` # valid Spanish word missing from the dictionary
- 2643 `finústica` # valid Spanish word missing from the dictionary
- 2661 `flaqueándole` # valid Spanish word missing from the dictionary
- 2734 `furtividad` # valid Spanish word missing from the dictionary
- 2740 `g` # deliberate mid-word interruption in dialogue
- 2941 `Giovesse` # English masters, 1x
- 3016 `golpeteos` # valid Spanish word missing from the dictionary
- 3041 `Gorklith` # English masters, 7x
- 3062 `Grafisi` # English masters, 1x
- 3082 `graznante` # regular present-participle adjective, valid formation
- 3099 `Grivayne` # English masters, 1x
- 3158 `Gwilym` # English masters, 2x
- 3169 `góblin` # game-world name or term
- 3174 `habilidosamente` # transparent, valid Spanish derivation
- 3285 `hendirla` # transparent, valid Spanish derivation
- 3308 `Hetman` # English masters, 31x
- 3309 `hetman` # English masters, 4x
- 3318 `hij` # deliberate mid-word interruption in dialogue
- 3329 `hiperactiva` # valid Spanish word missing from the dictionary
- 3339 `histéricamente` # regular -mente adverb, valid formation
- 3488 `hágamelo` # valid imperative with enclitic pronoun
- 3546 `ilegalización` # valid Spanish derivation
- 3570 `ilógicamente` # regular -mente adverb, valid formation
- 3573 `Imagínanos` # valid Spanish word or inflection missing from hunspell
- 3578 `imbuirla` # transparent, valid Spanish derivation
- 3579 `imbuyéndolos` # valid Spanish word missing from the dictionary
- 3583 `Imperseguible` # coined epithet in a list of epithets
- 3584 `imperturbado` # valid Spanish word missing from the dictionary
- 3586 `impresionantemente` # regular -mente adverb, valid formation
- 3587 `impás` # valid Spanish word missing from the dictionary
- 3593 `incinerarle` # valid form, hunspell lacks it (Book:bookskill_illusion2)
- 3594 `incomprobables` # valid Spanish word missing from the dictionary
- 3595 `inconclusamente` # regular -mente adverb, valid formation
- 3597 `incontrolablemente` # regular -mente adverb, valid formation
- 3598 `incuantificable` # valid Spanish word missing from the dictionary
- 3599 `incuestionablemente` # regular -mente adverb, valid formation
- 3611 `indoblegable` # valid Spanish word missing from the dictionary
- 3614 `Indoriil` # English masters, 1x
- 3627 `inexplotada` # valid Spanish word missing from the dictionary
- 3628 `inexplotados` # valid Spanish word missing from the dictionary
- 3648 `inquietantemente` # regular -mente adverb, valid formation
- 3649 `inquisitivamente` # regular -mente adverb, valid formation
- 3651 `Insectoide` # valid Spanish word or inflection missing from hunspell
- 3654 `instigarles` # transparent, valid Spanish derivation
- 3668 `intrincante` # regular present-participle adjective, valid formation
- 3673 `Invítale` # valid Spanish word or inflection missing from hunspell
- 3691 `irrestricta` # valid Spanish adjective
- 3692 `irritablemente` # regular -mente adverb, valid formation
- 3734 `jadeantemente` # regular -mente adverb, valid formation
- 3989 `Knhaten` # English masters, 1x
- 4014 `Kragenac` # Dwemer name
- 4044 `kwaama` # English masters, 1x
- 4090 `latiente` # regular present-participle adjective, valid formation
- 4105 `lengüetazos` # valid Spanish word missing from the dictionary
- 4219 `llámales` # valid imperative with enclitic pronoun
- 4307 `madame` # valid Spanish word missing from the dictionary
- 4308 `Madame` # valid Spanish word or inflection missing from hunspell
- 4343 `malahierbas` # valid Spanish word missing from the dictionary
- 4352 `malhumoradamente` # regular -mente adverb, valid formation
- 4374 `malévolamente` # regular -mente adverb, valid formation
- 4384 `manchándolo` # valid Spanish word missing from the dictionary
- 4394 `manipulable` # valid Spanish adjective
- 4407 `mantenedlo` # transparent, valid Spanish derivation
- 4408 `manteniéndole` # transparent, valid Spanish derivation
- 4409 `manteniéndolo` # transparent, valid Spanish derivation
- 4501 `maullante` # regular present-participle adjective, valid formation
- 4533 `megalomaníacas` # valid Spanish word missing from the dictionary
- 4589 `mesmerizado` # valid Spanish word missing from the dictionary
- 4661 `mirársela` # transparent, valid Spanish derivation
- 4736 `mortificantes` # regular present-participle adjective, valid formation
- 4745 `mostrándole` # transparent, valid Spanish derivation
- 4746 `Mostrándole` # valid Spanish word or inflection missing from hunspell
- 4747 `Moth` # game-world proper name
- 4755 `Mournholdiano` # game demonym
- 4761 `muchachitas` # transparent, valid Spanish derivation
- 4775 `Mulvrulea` # English masters, 1x
- 4782 `munificentemente` # regular -mente adverb, valid formation
- 4798 `musitándolo` # valid Spanish word missing from the dictionary
- 4807 `mutilarle` # valid form, hunspell lacks it (Book:bk_poisonsong1)
- 4827 `Mándale` # valid form, hunspell lacks it (Book:bk_shalit_note)
- 4833 `mórbidamente` # regular -mente adverb, valid formation
- 4920 `Necromántico` # valid Spanish adjective
- 4925 `Nedic` # English masters, 6x
- 4930 `nefaria` # valid Spanish word missing from the dictionary
- 4954 `nematocitos` # valid Spanish word missing from the dictionary
- 4997 `NGasta` # English masters, 1x
- 5006 `Nigiliusis` # English masters, 1x
- 5007 `nigro` # slang clipping of "nigromante"; renders English "necro" in bk_Nerano
- 5050 `niñita` # transparent, valid Spanish derivation
- 5113 `oak` # part of the game term "graht-oak"
- 5116 `obedeciéndola` # valid Spanish word missing from the dictionary
- 5117 `obligarles` # transparent, valid Spanish derivation
- 5118 `obligándoles` # transparent, valid Spanish derivation
- 5126 `ocuparlo` # transparent, valid Spanish derivation
- 5232 `opíparamente` # regular -mente adverb, valid formation
- 5247 `Orichalc` # English masters, 1x
- 5248 `orichalc` # English masters, 1x
- 5258 `orografía` # valid Spanish word missing from the dictionary
- 5299 `palacial` # valid Spanish word missing from the dictionary
- 5300 `Palatinus` # English masters, 1x
- 5308 `palmadita` # transparent, valid Spanish derivation
- 5322 `paralizándole` # transparent, valid Spanish derivation
- 5323 `ParaMuelles` # translation of the shop-name pun "ParaDocks"
- 5326 `parecerles` # transparent, valid Spanish derivation
- 5329 `parirlos` # transparent, valid Spanish derivation
- 5340 `pasándole` # transparent, valid Spanish derivation
- 5342 `pataleante` # regular present-participle adjective, valid formation
- 5344 `paupérrimamente` # regular -mente adverb, valid formation
- 5348 `pececito` # valid Spanish word missing from the dictionary
- 5366 `penalizarte` # transparent, valid Spanish derivation
- 5368 `pensativamente` # valid adverb
- 5377 `Permítele` # valid imperative with enclitic
- 5448 `posteriori` # valid Spanish word missing from the dictionary
- 5449 `postrimerías` # valid Spanish word missing from the dictionary
- 5460 `predeciblemente` # valid adverb
- 5462 `Press` # part of a publisher name (Gwylim Press)
- 5474 `procurarla` # valid enclitic form
- 5477 `prometiéndole` # transparent, valid Spanish derivation
- 5479 `prominentemente` # regular -mente adverb, valid formation
- 5487 `proto` # English masters, 3x
- 5496 `pruébalo` # valid imperative with enclitic
- 5505 `Psijiic` # English masters, 2x
- 5535 `Pyandoneanas` # game-world proper name
- 5543 `Póstrate` # valid Spanish word or inflection missing from hunspell
- 5553 `quemándolo` # valid Spanish word missing from the dictionary
- 5556 `quincunx` # English masters, 1x
- 5560 `quitándosela` # transparent, valid Spanish derivation
- 5572 `Ra'athims` # English masters, 1x
- 5585 `racionadamente` # regular -mente adverb, valid formation
- 5599 `rafagazo` # valid Spanish word missing from the dictionary
- 5697 `readecuar` # valid Spanish word missing from the dictionary
- 5699 `realístico` # anglicism in wide use; "realista" preferred
- 5700 `rebanadores` # valid Spanish word missing from the dictionary
- 5702 `rebánenle` # ustedes imperative + clitic (variety pass)
- 5705 `recodos` # valid Spanish word missing from the dictionary
- 5707 `recomprar` # valid Spanish word missing from the dictionary
- 5708 `Reconfigurando` # valid Spanish word or inflection missing from hunspell
- 5709 `reconocidamente` # valid adverb
- 5710 `Reconocidamente` # valid Spanish word or inflection missing from hunspell
- 5711 `reconsagración` # valid Spanish word missing from the dictionary
- 5723 `rediseña` # valid Spanish word missing from the dictionary
- 5724 `rediseñó` # valid Spanish verb form
- 5726 `reducirle` # transparent, valid Spanish derivation
- 5727 `reducí` # valid Spanish word missing from the dictionary
- 5731 `reemprendieron` # valid Spanish word missing from the dictionary
- 5772 `remarcable` # gallicism, but attested in Spanish
- 5773 `remarcables` # valid Spanish word missing from the dictionary
- 5776 `remolineantes` # regular present-participle adjective, valid formation
- 5779 `reocupado` # valid Spanish word missing from the dictionary
- 5795 `responderle` # transparent, valid Spanish derivation
- 5807 `reunifiquen` # valid Spanish verb form
- 5828 `Riddle` # part of the Khajiit deity name Riddle'Thar
- 5874 `ritualizados` # valid Spanish word missing from the dictionary
- 5875 `ritualmente` # valid adverb
- 5882 `robóticos` # valid Spanish word missing from the dictionary
- 5988 `sacudiéndole` # transparent, valid Spanish derivation
- 5989 `sacándole` # transparent, valid Spanish derivation
- 6025 `saliéndose` # valid Spanish word missing from the dictionary
- 6038 `saltito` # valid diminutive
- 6145 `Scrye` # English masters, 1x
- 6173 `seguió` # valid Spanish word missing from the dictionary
- 6207 `semi` # prefix used loose or hyphenated
- 6209 `Semielfo` # valid Spanish compound
- 6248 `serpenteante` # valid Spanish adjective
- 6249 `serpenteantes` # regular present-participle adjective, valid formation
- 6385 `shuriken` # game-world name or term
- 6397 `significancia` # valid Spanish noun
- 6465 `sobrevalorado` # valid Spanish word missing from the dictionary
- 6470 `sofocadamente` # regular -mente adverb, valid formation
- 6487 `sonreírle` # valid Spanish word missing from the dictionary
- 6522 `Ssss` # onomatopoeia/interjection
- 6540 `status` # valid Spanish word missing from the dictionary
- 6557 `Stormcrown` # English masters, 6x
- 6572 `subacuática` # valid Spanish word missing from the dictionary
- 6602 `suplementar` # valid Spanish word missing from the dictionary
- 6631 `síncopa` # valid Spanish word missing from the dictionary
- 6634 `sórdidamente` # regular -mente adverb, valid formation
- 6636 `T'har` # English masters, 1x
- 6659 `Talosiana` # game-world proper name
- 6665 `Tamrielana` # game-world proper name
- 6666 `Tamrielanos` # valid form, hunspell lacks it (Book:bookskill_security2)
- 6711 `tediosamente` # regular -mente adverb, valid formation
- 6724 `teleportación` # valid Spanish word missing from the dictionary
- 6725 `teleportarse` # valid Spanish word missing from the dictionary
- 6739 `teletransportándose` # valid Spanish word missing from the dictionary
- 6771 `teosofía` # valid Spanish word missing from the dictionary
- 6915 `tiritante` # regular present-participle adjective, valid formation
- 6922 `tisú` # valid Spanish word; here a mistranslation of English "tissue" (should be "tejido")
- 6923 `Titilantes` # valid form, hunspell lacks it (Book:BookSkill_Short Blade2)
- 6949 `Torvali` # English masters, 1x
- 6954 `trabajito` # transparent, valid Spanish derivation
- 6970 `trapicheos` # valid Spanish plural
- 7003 `troche` # valid Spanish word missing from the dictionary
- 7012 `trémulamente` # valid adverb
- 7068 `Táchame` # valid Spanish word or inflection missing from hunspell
- 7161 `unificante` # regular present-participle adjective, valid formation
- 7268 `vaharada` # valid Spanish word missing from the dictionary
- 7291 `vampíricas` # valid Spanish word missing from the dictionary
- 7318 `Vardenfell` # English masters, 1x
- 7367 `Velothianas` # game-world proper name
- 7390 `verdeamargas` # valid Spanish word missing from the dictionary
- 7407 `vesánico` # valid Spanish word missing from the dictionary
- 7442 `villanería` # valid Spanish word missing from the dictionary
- 7497 `vulpina` # valid Spanish word missing from the dictionary
- 7505 `Vvardenfel` # English masters, 15x
- 7537 `Wellig` # English masters, 2x
- 7560 `Wrothgariana` # game demonym
- 7638 `Yokudan` # English masters, 16x
- 7642 `Yokunda` # English masters, 2x
- 7679 `zancadilleándole` # transparent, valid Spanish derivation
- 7714 `Zolic` # English masters, 2x
- 7859 `aférralas` # Grasping Fortune, "aférralas" (DECISIONS 157)

## Appendix: every occurrence of the flagged words

Tags: KEEP = variety-keep.txt, NOFIX = spell-nofix.txt, IDSKIP = an id: row of spell-allow.txt. The eI section also lists Haj-Ei and Jeed-Ei (one folded key). Encandenados shows 0 because its record is IDSKIP and the token reads nEncandenados; see SUSPECT 3.

### Hand (5 tokens)

- `Npc:arnas therethi` name  -- ...Hand Arnas Therethi...
- `Npc:drals indobar` name  -- ...Hand Drals Indobar...
- `Npc:sadas mavandes` name  -- ...Hand Sadas Mavandes...
- `Npc:savor hlan` name  -- ...Hand Savor Hlan...
- `Npc:vonos veri` name  -- ...Hand Vonos Veri...

### dead (1 tokens)

- `DialogueInfo:953143582754326842` script_text:script  -- ...He encontrado muerto a Sotha Sil dead, y maté a Almalexia....

### eI (17 tokens)

- `Script:BILL_FG_Nchurdamz02` text:script  -- ...Puedo oler eI hedor del Daedroth. ¡Está aquí y le encontraré!'...
- `Npc:jeed-ei` name  -- ...Jeed-Ei...
- `DialogueInfo:10478139722687331554` text  -- ...elle es cazarrecompensas, o lo era. Lleva meses tras la pista de un esclavo fugitivo, Haj-Ei. Pero el esclavo resultó más escurridizo de lo que creía: no ha podido atraparlo ni matar...
- `DialogueInfo:79275039248708715` text  -- ...Acepté intentar encontrar a Haj-Ei, aunque no sé si me irá mejor que al cazarrecompensas. Bielle dice que me dará una buena ...
- `DialogueInfo:79275039248708715` text  -- ... Bielle dice que me dará una buena gratificación: una parte de la recompensa. Oyó que Haj-Ei se escondía en algún punto de los alrededores del pueblo, pero no sabe bien dónde. Claro ...
- `DialogueInfo:1467129440176529977` text  -- ...Anduve preguntando en el pueblo por el paradero de Haj-Ei, pero nadie parece saberlo con certeza. O eso, o no me lo quieren decir....
- `DialogueInfo:9385314523065814700` text  -- ...Aunque la gente de Suran no parece saber mucho del paradero de Haj-Ei, algunos me sugirieron que hablara con Dranas Sarathram, el esclavista del lugar. Por lo ...
- `DialogueInfo:35958099246930257` text  -- ... la lengua argoniana, Dranas me dijo que Oculta Sus Ojos se traduce precisamente como Haj-Ei. Esto parece algo más que una simple coincidencia....
- `DialogueInfo:1440516282237523418` text  -- ...amás lo notaría, por bretón y por borracho: Oculta Sus Ojos se traduce casi igual que Haj-Ei, el nombre del guía al que lleva semanas pagando. Estos pieles blandas nunca lo entenderá...
- `DialogueInfo:187998731016228050` text  -- ... cabos con ese cerebro empapado en alcohol, Oculta Sus Ojos se traduce casi igual que Haj-Ei en la lengua argoniana. Recuerdo haber leído sobre las curiosas costumbres de los argonia...
- `DialogueInfo:2194327548654317806` text  -- ...Encaré a Oculta Sus Ojos, o Haj-Ei, y le dije que es el esclavo fugado que anda buscando Daric Bielle. Ni siquiera intentó n...
- `DialogueInfo:20701169412173113482` text  -- ...Le dije a Haj-Ei que el honor me obliga a contarle su secreto a Bielle. Dice que prefiere morir antes que ...
- `Dialogue:Oculta Sus Ojos es Haj-Ei` id  -- ...Oculta Sus Ojos es Haj-Ei...
- `DialogueInfo:378827494105215493` text  -- ...na traducción del argoniano. Vendría a ser algo así como Hajeekius, Hajesheeus, quizá Haj-Ei. Las traducciones literales a veces quedan un poco raras. Casi nadie se molesta en aprend...
- `DialogueInfo:68263808293265924` text  -- ...o encontrar. ¿Sabes a lo que me refiero? Claro que sí. Llevo meses buscando a este, a Haj-Ei, y no doy con él. Siempre corriendo y escondiéndose. Corriendo y escondiéndose. ¿Y cómo s...
- `Dialogue:Haj-Ei` id  -- ...Haj-Ei...
- `DialogueInfo:6269102991549629747` text  -- ...¿Haj-Ei? Sí, he oído hablar de él. Aunque no sabría decirte dónde encontrarlo. Pregúntale a Drana...

### vice (1 tokens)

- `DialogueInfo:198632767870215793` text  -- ...Soy el vice-mariscal de los Boyantes Armiger y estoy demasiado ocupado para tratar otra vez este asun...

### sub (2 tokens)

- `DialogueInfo:2993731638832213154` text  -- ...iitas son los hombres gato de la provincia de Elsweyr. Aunque la raza se divide en muchas sub-razas, cada una con su forma y sus costumbres, en Vvardenfell solo se ven los Suthay-raht...
- `DialogueInfo:17981307113088716827` text  -- ...iitas son los hombres gato de la provincia de Elsweyr. Aunque la raza se divide en muchas sub-razas, cada una con su forma y sus costumbres, en Vvardenfell solo se ven los Suthay-raht...

### Bristleback (1 tokens)

- `Ingredient:ingred_boar_leather` name  -- ...Cuero de bristleback...

### Dewmer (1 tokens)

- `MiscItem:misc_dwrv_goblet10_tgcp` name  -- ...Cáliz dewmer grande...

### Ginko (1 tokens)

- `Book:bk_specialfloraoftamriel` text  -- ...fuerza del aventurero capaz de romperle la cáscara y comérsela.  <BR>
 <BR>
 Las hojas de ginko que se encuentran a orillas de los ríos y lagos de Hammerfell pasan de lo más desapercibi...

### Discount (4 tokens)

- `Script:TGDiscountScript` text:script  -- ...1. Discount asignado el valor de CrimeGoldDiscount %.0f...
- `Script:TGDiscountScript` text:script  -- ...2. PCCrimeLevel asignado el valor de discount, discount debería seguir siendo %.0f...
- `Script:TGDiscountScript` text:script  -- ...2. PCCrimeLevel asignado el valor de discount, discount debería seguir siendo %.0f...
- `Script:TGDiscountScript` text:script  -- ...3. discount asignado de nuevo al valor de GetPCCrimeLevel, %.0f...

### pre (2 tokens)

- `Book:BookSkill_Armorer4` text KEEP -- ...luz disminuye, revelando el radiante y terrible ángel de Veloth. Se encuentra en su forma pre-quimérica, el demoniaco VEHK, huesudo, pálido y bello, con la piel distendida dolorosamen...
- `Book:BookSkill_Axe4` text KEEP -- ...ás tarde Almalexia.<BR>
 <BR>
 Vivec no había estado entre su pueblo todos los días de su pre-vida así que permaneció en silencio y dejó creer a los chimer de la caravana que la image...

### trans (1 tokens)

- `Book:BookSkill_Armorer4` text KEEP -- ...d a través de los labios de Dios.<BR>
 <BR>
 'Me agregan nuevas puertas y me convierto en trans-inmortal sin esfuerzo con las idas y venidas y el calor progresivo del mercado donde soy ...

### mini (1 tokens)

- `Book:bookskill_long blade5` text KEEP -- ...erza.'<BR>
 <BR>
 Quinto:<BR>
 <BR>
 'El instinto no es una acción refleja, pero mantenía mini milagros en reserva. Yo soy la prosperidad que decide qué guerrero emergerá. No roguéis p...

### Encandenados (0 tokens)



### troll (52 tokens)

- `DialogueInfo:27738127472033517228` text  -- ...s... Hrothmund era todo un... bueno... ¡tenía muchas amiguitas! Y era feo... ¡feo como un troll! Pero tenía una baratija mágica... la llevaba puesta. La llamaban amuleto del encanto con...
- `Spell:Troll Strength` name  -- ...Fuerza de troll...
- `Spell:troll's blood` name  -- ...Sangre de troll...
- `Spell:trollkin ability` name  -- ...Estirpe de troll...
- `Npc:greidil half-troll` name  -- ...Greidil Medio-Troll...
- `Npc:yngling half-troll` name  -- ...Yngling Medio-Troll...
- `Armor:trollbone_helm` name  -- ...Casco nórdico de hueso de troll...
- `Book:bk_arrilles_tradehouse` text  -- ...Nevena Ules<BR>
 maestro Dram Bero<BR>
 maestro Crassius Curio<BR>
 maestro Yngling Medio-Troll<BR>
 ...
- `Book:bk_guide_to_vivec` text  -- ...elyn el Sabio está en el nivel más alto de San Delyn, y el consejero Hlaalu Yngling Medio-Troll tiene un feudo en el nivel más alto de San Olms.<BR>
 <BR>
 Transporte<BR>
 <BR>
 Hay pue...
- `Book:bk_yellowbook426` text  -- ..., Vivec, distrito de Vvardenfell, provincia de Morrowind<BR>
 <BR>
 Maestro Yngling Medio-Troll, por la gracia de Almsivi, honorable consejero del Consejo Hlaalu, distrito de Vvardenfel...
- `Book:bk_ynglingledger` text  -- ...[Este libro de cuentas muestra cómo Yngling Medio-Troll desvió los fondos que debía gastar en restaurar el Templo del Complejo Redoran, en Vivec....
- `Cell:Dagon Fel, Casa de Greidil Medio-Troll` name  -- ...Dagon Fel, Casa de Greidil Medio-Troll...
- `DialogueInfo:2036621708180619508` text  -- ...Edryno Arethi me contó que Yngling Medio-Troll cría ratas de pelea para el Coliseo. Un competidor metió ratas enfermas entre las ratas d...
- `DialogueInfo:24483205232516713567` text  -- ...Le dije a Edryno Arethi que Yngling Medio-Troll está muerto....
- `DialogueInfo:582296111211724270` text  -- ...Yngling Medio-Troll se rió cuando le pregunté si me respaldaría como adalid de la Casa Hlaalu. Parecía conven...
- `DialogueInfo:14668268232967526133` text  -- ...Yngling Medio-Troll me dijo que no me nombraría adalid sin un soborno de 1000 de oro....
- `DialogueInfo:362315348496723521` text  -- ...Yngling Medio-Troll me dijo que no me nombraría adalid sin un soborno de 2000 de oro....
- `DialogueInfo:875011723246818542` text  -- ...Después de un soborno considerable, Yngling Medio-Troll me dio su voto para adalid de la Casa Hlaalu....
- `DialogueInfo:2423923105321431491` text  -- ...Maté al consejero Hlaalu Yngling Medio-Troll....
- `DialogueInfo:2522624934128846147` text  -- ...El gentilhombre Jim Stacey me pidió que le llevara el libro de cuentas de Yngling Medio-Troll, que está en el Feudo Yngling, en Vivec. Ese libro contiene la prueba de que Yngling Medi...
- `DialogueInfo:2522624934128846147` text  -- ...que está en el Feudo Yngling, en Vivec. Ese libro contiene la prueba de que Yngling Medio-Troll es corrupto....
- `DialogueInfo:2069718700882625801` text  -- ...Le di el libro de cuentas a Yngling Medio-Troll, que lo destruyó de inmediato....
- `DialogueInfo:902192141923723233` text  -- ... Jim Stacey me dio las gracias por llevarle las pruebas de la corrupción de Yngling Medio-Troll....
- `DialogueInfo:18029216303044414228` text  -- ...acey que habían destruido el libro de cuentas. No sabe que fui yo quien se lo dio a Medio-Troll....
- `DialogueInfo:2704318773113520394` text  -- ...edió a nombrarme adalid y me dio algún consejo: se puede sobornar o matar a Yngling Medio-Troll, y quizá se pueda manipular a Crassius Curio. Pero Velanda Omani y Nevena Ules no me resp...
- `DialogueInfo:1997316701148224721` text  -- ...stá en la planta central. Crassius Curio tiene un feudo en la Plaza Hlaalu. Yngling Medio-Troll vive en el Cantón de San Olms. Los sacerdotes del Templo, los escribanos y los ordenanzas...
- `DialogueInfo:57785304475526395` text  -- ...todo tipo de gente. Tres señores Hlaalu viven aquí también: Crassius Curio, Yngling Medio-Troll y Dram Bero. Varios señores y partidarios Hlaalu viven en el Complejo Hlaalu y en San Olm...
- `DialogueInfo:47352361552226768` text  -- ...elyn el Sabio está en el nivel más alto de San Delyn, y el consejero Hlaalu Yngling Medio-Troll tiene un feudo en el nivel más alto de San Olms....
- `Dialogue:Yngling Medio-Troll` id  -- ...Yngling Medio-Troll...
- `DialogueInfo:2262090252431214076` text  -- ...Yngling Medio-Troll es un extranjero como yo, pero no entiende a los dunmer como los entiendo yo. Si te deshi...
- `DialogueInfo:480416592535320249` text  -- ...Yngling Medio-Troll es uno de los consejeros de la Casa Hlaalu. Vive en el Feudo Yngling, en el Cantón de San...
- `DialogueInfo:220041172268756970` text  -- ...e una vuelta por la Plantación Dren antes de hablar con ellas. Y luego está Yngling Medio-Troll....
- `DialogueInfo:248323587274199287` text  -- ...e una vuelta por la Plantación Dren antes de hablar con ellas. Y luego está Yngling Medio-Troll....
- `DialogueInfo:7890181971676018509` text  -- ...elyn el Sabio está en el nivel más alto de San Delyn, y el consejero Hlaalu Yngling Medio-Troll tiene un feudo en el nivel más alto de San Olms....
- `DialogueInfo:31249114601316122882` text  -- ...e una vuelta por la Plantación Dren antes de hablar con ellas. Y luego está Yngling Medio-Troll....
- `DialogueInfo:20576310631896912755` text  -- ...Las ratas de pelea de Yngling Medio-Troll volvieron a ganar en el coliseo. ¿Cuándo aprenderán a dejar de apostar contra él?...
- `DialogueInfo:15147129031918618185` text  -- ...e una vuelta por la Plantación Dren antes de hablar con ellas. Y luego está Yngling Medio-Troll....
- `DialogueInfo:27472738513619092` text  -- ...Acabo de darte una llave. Ve al sótano de Yngling Medio-Troll y mata a las ratas infestadas por la plaga. Procura dejar en paz a las sanas....
- `DialogueInfo:17500308341805313254` text  -- ...Yngling Medio-Troll cría ratas de pelea en el Feudo Yngling, aquí en Vivec. Uno de sus rivales le metió a esc...
- `DialogueInfo:8219188282528413403` text  -- ...a siguiente aparición de la Bal Molagmer quiero pruebas de la corrupción de Yngling Medio-Troll....
- `DialogueInfo:31986210911442518986` text  -- ...Encuentra pruebas de la corrupción de Yngling Medio-Troll....
- `DialogueInfo:26537539884657320` text  -- ...La Bal Molagmer debe acabar con la corrupción de Yngling Medio-Troll. ¿Ya encontraste el libro de cuentas?...
- `DialogueInfo:8399251941497716120` text  -- ...Me trajiste la prueba de la corrupción de Yngling Medio-Troll....
- `DialogueInfo:3116115784294229235` text  -- ...que malversaba parte del dinero, pero parece que se llevó casi todo. ¡Vaya, Yngling Medio-Troll era más ladrón que cualquiera de nosotros!...
- `DialogueInfo:1230026433104975479` text  -- ...que malversaba parte del dinero, pero parece que se llevó casi todo. ¡Vaya, Yngling Medio-Troll es más ladrón que cualquiera de nosotros!...
- `DialogueInfo:739711990293969781` text  -- ...as ese libro de cuentas, no puedo mostrarle a todo el mundo la verdad sobre Yngling Medio-Troll....
- `DialogueInfo:1553515068270865908` text  -- ...ntas que buscaba. Dámelo ahora para que pueda hacer pública la verdad sobre Yngling Medio-Troll....
- `DialogueInfo:3056031756539929972` text  -- ...Mataste a Yngling Medio-Troll. No lo niegues; tengo mis fuentes. Tú y yo sabemos lo corrupto que era, pero la gente del...
- `DialogueInfo:1730620438234872797` text  -- ...Mataste a Yngling Medio-Troll. No lo niegues; tengo mis fuentes. Tú y yo sabemos lo corrupto que era, pero la gente del...
- `DialogueInfo:261112441171928989` text  -- ...Yngling Medio-Troll es corrupto. Muchos lo saben, pero nadie se atreve a actuar. La Bal Molagmer lleva la jus...
- `DialogueInfo:13253271791963615474` text  -- ...Yngling Medio-Troll es corrupto. Muchos lo saben, pero nadie se atreve a actuar. La Bal Molagmer lleva la jus...
- `DialogueInfo:22320224861140512191` text  -- ...El negocio de hoy tiene que ver con las preciadas ratas de pelea de Yngling Medio-Troll....

### trolls (5 tokens)

- `DialogueInfo:754124857179326027` text  -- ...dición de Karstaag. Krish me dejará pasar con él si lo ayudo a abrirse camino entre estos trolls. Una vez dentro podré interrogar a Dulk sobre los horkers muertos....
- `DialogueInfo:104973149118550661` text  -- ...Los trolls de hielo están derrotados. Ya debería poder entrar al castillo con Krish....
- `DialogueInfo:6370159011880117289` text  -- ... puede entrar al castillo sin la bendición del gigante Karstaag. Aun así, como maté a los trolls, Krish me acompañará hasta la puerta y escaleras arriba. Allí podré hablar con Dulk....
- `DialogueInfo:366228171040622388` text  -- ...¡Oye! ¡Mataste a todos los trolls! Déjame contarte lo que ha pasado aquí y luego hablamos de cómo puedo ayudarte ahora....
- `Book:bookskill_restoration2` text  -- ...reproductiva de los orcos se conoce mal por ahora, y lo mismo ocurre con los goblins, los trolls, las arpías, los dreugh, los tsaesci, los imga, varios daedra y muchos otros.  Es cierto ...

### ghoul (28 tokens)

- `DialogueInfo:387568142024226858` text  -- ...Gremio de Magos: El alma de un ghoul de ceniza...
- `Creature:ash_ghoul` name  -- ...Ghoul de ceniza...
- `Ingredient:ingred_ghoul_heart_01` name  -- ...Corazón de ghoul...
- `Book:bk_a1_4_sharnsnotes` text  -- ...rechaza la idea repugnante de que el Falso Encarnado vaya a caminar por la tierra como un ghoul.<BR>
 <BR>
 Nerevar<BR>
 <BR>
 El Templo honra a San Nerevar como el más grande de los ge...
- `DialogueInfo:15644201902054815589` text  -- ...Lagarto-en-la-Sombra-del-Árbol me pidió que le consiguiera el alma de un ghoul de ceniza. Lagarto me dijo que el más cercano estaba en Yakin, pero cualquier ghoul de ce...
- `DialogueInfo:15644201902054815589` text  -- ...de un ghoul de ceniza. Lagarto me dijo que el más cercano estaba en Yakin, pero cualquier ghoul de ceniza sirve. Yakin está en el continente, justo al noroeste de Tel Aruhn. Desde Tel A...
- `DialogueInfo:12240147321168714260` text  -- ...Le entregué el alma de un ghoul de ceniza a Lagarto-en-la-Sombra-del-Árbol....
- `DialogueInfo:2982532342149931276` text  -- ...Hrundi me pidió que matara al ghoul de ceniza Dagoth Velos en Sanit, que queda al noroeste de Tel Vos, justo antes de que emp...
- `DialogueInfo:2363974602738031516` text  -- ... de ceniza y el zombi de ceniza. Los mayores y más temidos sirvientes de Dagoth Ur son el ghoul de ceniza, los durmientes ascendidos y el vampiro de ceniza....
- `DialogueInfo:101215112437624640` text  -- ... de ceniza y el zombi de ceniza. Los mayores y más temidos sirvientes de Dagoth Ur son el ghoul de ceniza, los durmientes ascendidos y los vampiros de ceniza....
- `DialogueInfo:40275741867025900` text  -- ...piel de daedra, corazón de daedra, ectoplasma, sales de fuego, sales de hielo, corazón de ghoul, polvo de sepulcro, ébano en bruto, vidrio en bruto, piel de bribón, cenizas de vampiro y...
- `DialogueInfo:23430028821625820` text  -- ...piel de daedra, corazón de daedra, ectoplasma, sales de fuego, sales de hielo, corazón de ghoul, polvo de sepulcro, ébano en bruto, vidrio en bruto, piel de bribón, cenizas de vampiro y...
- `Dialogue:corazón de Ghoul` id  -- ...corazón de Ghoul...
- `DialogueInfo:18385475158415112` text  -- ...La sustancia llamada corazón de ghoul es tejido cardiaco recogido de los restos de un ghoul de ceniza....
- `DialogueInfo:18385475158415112` text  -- ...La sustancia llamada corazón de ghoul es tejido cardiaco recogido de los restos de un ghoul de ceniza....
- `DialogueInfo:274536345128229931` text  -- ...La sustancia llamada corazón de ghoul es tejido cardiaco recogido de los restos de un ghoul de ceniza....
- `DialogueInfo:274536345128229931` text  -- ...La sustancia llamada corazón de ghoul es tejido cardiaco recogido de los restos de un ghoul de ceniza....
- `Dialogue:ghoul de ceniza` id  -- ...ghoul de ceniza...
- `DialogueInfo:87519092730110623` text  -- ...Sí, gracias por traerme el alma de un ghoul de ceniza, %PCRank....
- `DialogueInfo:296718227730327448` text  -- ...El alma de cualquier ghoul de ceniza servirá. Creo que el ghoul de ceniza más cercano está en Yakin. Los pergaminos ...
- `DialogueInfo:296718227730327448` text  -- ...El alma de cualquier ghoul de ceniza servirá. Creo que el ghoul de ceniza más cercano está en Yakin. Los pergaminos son más confiables que los hechizos, ...
- `DialogueInfo:50787675809429573` text  -- ...El ghoul de ceniza es una criatura deforme, mitad humana y mitad bestia, a la que un poder misteri...
- `DialogueInfo:218151329596498534` text  -- ...El ghoul de ceniza es una criatura deforme, mitad humana y mitad bestia, a la que una fuerza miste...
- `DialogueInfo:2336830067279527337` text  -- ...de lava. Casi siempre se recogen de los restos de criaturas como el esclavo de ceniza, el ghoul de ceniza y el zombi de ceniza....
- `DialogueInfo:2800726255392627911` text  -- ...de lava. Casi siempre se recogen de los restos de criaturas como el esclavo de ceniza, el ghoul de ceniza y el zombi de ceniza....
- `DialogueInfo:8649247591719522533` text  -- ...¿Ya encontraste el alma de un ghoul de ceniza?...
- `DialogueInfo:996315521168817067` text  -- ...a. Quizá si tuviera el alma de una de ellas para estudiarla... ¿Me traerías el alma de un ghoul de ceniza?...
- `DialogueInfo:387568142024226858` text  -- ...Gremio de Magos: El alma de un ghoul de ceniza...

### ghouls (6 tokens)

- `Book:bk_vivec_murders` text KEEP -- ...ta y sus ojos, de fuego. "Que esta marca os recuerde lo que sois en verdad: quienes, como ghouls, se alimentaron de la nobleza, el heroísmo y la confianza de su rey". <BR>
 <BR>
 Y enton...
- `Book:bookskill_unarmored1` text  -- ...de tu primer esposo, ya sabes, ¿el que te dio el chamán?<BR>
 <BR>
 —Lo despedazaron unos ghouls de ceniza —sonrió Kepkajna, soñadora—. Fue más bien tristón.  Pero sé que a Wodworg no le...
- `Book:bookskill_unarmored1` text  -- ...de Wodworg la había tenido presa.  Su padre había muerto hacía mucho —otra víctima de los ghouls de ceniza—, pero el comandante de su prometido se ofreció a ocupar su lugar.  Por supuest...
- `DialogueInfo:15329229901077311093` text  -- ... está loco. Está muerto, pero sueña que vive. Oye risas y amor, pero engendra monstruos y ghouls. Corteja como un amante, pero apesta a miedo y a asco. No escuches. No vayas con él....
- `DialogueInfo:50787675809429573` text  -- ...ana y mitad bestia, a la que un poder misterioso convirtió en un poderoso ser mágico. Los ghouls de ceniza son muy inteligentes, agresivos y peligrosos, y de algún modo tienen relación c...
- `DialogueInfo:218151329596498534` text  -- ...a y mitad bestia, a la que una fuerza misteriosa convirtió en un poderoso ser mágico. Los ghouls de ceniza son muy inteligentes, agresivos y peligrosos, y de algún modo tienen relación c...

### golem (11 tokens)

- `Book:BookSkill_Heavy Armor3` text  -- ...if la Bestia.  A cambio de las Tierras Disputadas, Sthovin le entregó a Barif un poderoso golem que protegería el territorio chimer de las incursiones de los bárbaros del norte.<BR>
 <B...
- `Book:BookSkill_Heavy Armor3` text  -- ..., con los pies bien plantados en el suelo.  Siguió una andanada de bolas de fuego, que el golem esquivó con destreza: doblaba las rodillas y las piernas y giraba para sortear las explos...
- `Book:BookSkill_Heavy Armor3` text  -- ... Lo llamaron Chimarvamidium, la Esperanza de los chimer.<BR>
 <BR>
 Barif mandó llevar el golem a sus aposentos, junto con todos sus vasallos.  Allí siguieron poniendo a prueba a Chimar...
- `Book:BookSkill_Heavy Armor3` text  -- ...campamento dwemer.  Contaban con que Chimarvamidium encabezara la primera oleada, pero el golem se averió y empezó a atacar a las propias tropas chimer.  Para colmo, los dwemer estaban ...
- `Book:BookSkill_Heavy Armor3` text  -- ...de metal estaba Jnaggo, el armero.<BR>
 <BR>
 —Un niño dwemer de ocho años puede crear un golem —explicó—. Pero solo quien es de verdad un gran guerrero y un gran armero puede hacerse p...
- `Book:BookSkill_Heavy Armor3` text  -- ...ato original, como partes de la frase en Aldmeris: "Un dwemer de ocho años puede crear un golem, pero ocho dwemer pueden convertirse en uno".<BR>
 <BR>
 Otro aspecto de esta leyenda que...
- `Book:bk_firmament` text  -- ... en que los hombres usaron la magicka por primera vez. Sus protegidos son el Aprendiz, el Golem y el Ritual. Quienes nacen bajo el Mago tienen más magicka y más talento para toda clase ...
- `Book:bk_firmament` text  -- ...ás vulnerables a ella.<BR>
 <BR>
 El Atronach<BR>
 <BR>
 El Atronach (a menudo llamado el Golem) es uno de los protegidos del Mago. Su estación es Ocaso del Sol. Quienes nacen bajo este...
- `Book:bookskill_destruction2` text  -- ...nme rebatir primero estos supuestos hechos históricos.<BR>
 <BR>
 Zurin Arctus no creó el golem Numidium con hechizos de misticismo y conjuración, como afirma Bero.  Lo cierto es que no...
- `Book:bookskill_destruction2` text  -- ...ación, como afirma Bero.  Lo cierto es que no sabemos cómo se creó Numidium, ni si era un golem o un atronach en algún sentido tradicional de estas palabras.  Hethoth, el mago de combat...
- `DialogueInfo:1856324162712123337` text  -- ... en realidad de origen dwemer, pero este puede ser una excepción. Habla de una especie de golem o centurión. ¿Estarías dispuesto a "tomar prestado" este libro para mí?...

### golems (2 tokens)

- `Book:BookSkill_Heavy Armor3` text  -- ...ía de ser una novedad poco común, mientras que ya entonces las creaciones dwemer como los golems y los centuriones eran bien conocidas.<BR>
 <BR>
 En un raro alarde de erudición, Marobar...
- `Book:bookskill_medium armor1` text  -- ...n, pero Cherim ve que, para que fuera realista, las figuras le salían muy mecánicas, como golems de hierro o centuriones dwemer.  Conociendo a nuestros comandantes khajiitas, a Cherim no...

### khan (12 tokens)

- `Clothing:khan belt` name  -- ...Cinturón de khan...
- `Book:bk_A1_7_HuleeyaInformant` text  -- ... del Oeste vinieron a robar la tierra de los dunmer. En aquel tiempo, Nerevar era el gran khan y jefe de guerra de la gente de las Casas, pero honraba a los Antiguos Espíritus y la ley...
- `Book:bk_NerevarMoonandStar` text  -- ... del Oeste vinieron a robar la tierra de los dunmer. En aquel tiempo, Nerevar era el gran khan y jefe de guerra de la gente de las Casas, pero honraba a los Antiguos Espíritus y la ley...
- `DialogueInfo:8216221941621718921` text  -- ...a sin hablar con un ashlander. Si un ashlander te da permiso para entrar a la yurta de un khan o de una mujer sabia, eres bienvenido; pero si entras a la tienda de un khan o de una muj...
- `DialogueInfo:8216221941621718921` text  -- ... yurta de un khan o de una mujer sabia, eres bienvenido; pero si entras a la tienda de un khan o de una mujer sabia sin invitación, toda la tribu te atacará....
- `DialogueInfo:6578231932671831` text  -- ...a sin hablar con un ashlander. Si un ashlander te da permiso para entrar a la yurta de un khan o de una mujer sabia, eres bienvenido; pero si entras a la tienda de un khan o de una muj...
- `DialogueInfo:6578231932671831` text  -- ... yurta de un khan o de una mujer sabia, eres bienvenido; pero si entras a la tienda de un khan o de una mujer sabia sin invitación, toda la tribu te atacará....
- `DialogueInfo:1624636952117613763` text  -- ...Si un ashlander te da permiso para entrar a la yurta de un khan o de una mujer sabia, eres bienvenido; pero si entras a la tienda de un khan o de una muj...
- `DialogueInfo:1624636952117613763` text  -- ... yurta de un khan o de una mujer sabia, eres bienvenido; pero si entras a la tienda de un khan o de una mujer sabia sin invitación, puede que toda la tribu te ataque....
- `DialogueInfo:5963217283255811314` text  -- ...cargan sobre un guar cuando toca mudarse a nuevos pastos y terrenos de caza. La choza del khan no es más que una versión más grande y elaborada de una choza familiar....
- `DialogueInfo:22903198153257011313` text  -- ...cargan sobre un guar cuando toca mudarse a nuevos pastos y terrenos de caza. La choza del khan no es más que una versión más grande y elaborada de una choza familiar....
- `DialogueInfo:1346229569436726904` text  -- ... del Oeste vinieron a robar la tierra de los dunmer. En aquel tiempo, Nerevar era el gran khan y jefe de guerra de la gente de las Casas, pero honraba a los Antiguos Espíritus y la ley...

### khanes (3 tokens)

- `Book:bk_A1_7_HuleeyaInformant` text  -- ...ruida y se expulsó de la tierra a los forasteros. Pero después de esta gran victoria, los khanes de las Grandes Casas, sedientos de poder, mataron a Nerevar en secreto, se erigieron en d...
- `Book:bk_NerevarMoonandStar` text  -- ...ruida y se expulsó de la tierra a los forasteros. Pero después de esta gran victoria, los khanes de las Grandes Casas, sedientos de poder, mataron a Nerevar en secreto, se erigieron en d...
- `DialogueInfo:10517133522490326447` text  -- ...jer Sabia, Manirai, es prudente y razonable. Busca su consejo. No gastes palabras con los khanes de guerra....

### milady (37 tokens)

- `Book:bk_RealBarenziah1` text KEEP -- ...na—.  Nunca había visto un elfo oscuro antes.  <BR>
 <BR>
 —Yo tampoco sé mucho de ellos, Milady —dijo Hana—.  Pero esta tiene el pelo rojo y un genio a juego, se lo puedo asegurar.  Ten...
- `Book:bk_RealBarenziah5` text  -- ...a se quedó en blanco, o más en blanco aún, si eso era posible—.  En cuanto a su petición, Milady, la tomaremos en consideración y se lo haremos saber.  <BR>
 <BR>
 Barenziah hizo una rev...
- `Book:bk_RealBarenziah5` text  -- ...ano deslumbrado.  Levantó la vista, con el ceño fruncido, y uno de los guardias le dijo: —Milady, el chico dice que su señor espera su respuesta allá. —Ella miró hacia donde le indicaba ...
- `Book:bk_RealBarenziah5` text  -- ..., nunca más.  Al menos, no con vida.  <BR>
 <BR>
 Symmachus estaba muerto.  <BR>
 <BR>
 —¿Milady?  <BR>
 <BR>
 Barenziah dio un respingo, sobresaltada por la llegada de la criada. —¿Qué ...
- `Book:bk_RealBarenziah5` text  -- ...obresaltada por la llegada de la criada. —¿Qué ocurre?  <BR>
 <BR>
 —El bretón está aquí, Milady.  El rey Eadwyre —añadió la mujer, solícita, al notar que Barenziah no entendía.  Vaciló—...
- `Book:bk_RealBarenziah5` text  -- ...—añadió la mujer, solícita, al notar que Barenziah no entendía.  Vaciló—.  ¿Hay noticias, Milady? —preguntó, señalando con la cabeza al halcón nocturno.  <BR>
 <BR>
 —Nada que no pueda e...
- `Book:bk_RealBarenziah5` text  -- ...¿ha oído hablar, por casualidad, de alguien a quien llaman el Ruiseñor?  <BR>
 <BR>
 —Sí, Milady; de hecho, sí.  Mis aliados y yo creemos que él y el renegado Tharn son el mismo hombre. ...
- `Book:bk_RealBarenziah5` text  -- ...a la perfección!  ¡Symmachus, mi Symmachus...!  <BR>
 <BR>
 Eadwyre carraspeó, cohibido. —Milady, yo... nosotros... necesitamos su ayuda.  <BR>
 <BR>
 Barenziah sonrió con amargura ante ...
- `Book:bk_RealBarenziah5` text  -- ...os y a mí nos acaban de declarar traidores al Imperio.  <BR>
 <BR>
 —En Mournhold, quizá, Milady, y en Morrowind.  En la Ciudad Imperial y en la provincia imperial las cosas son distinta...
- `Book:bk_RealBarenziah5` text  -- ...legalmente ni la castigarán de ningún otro modo sin el debido proceso legal.  En su caso, Milady, y en el de sus hijos, su rango real refuerza aún más esa situación.  Como reina y herede...
- `Book:bk_RealBarenziah5` text  -- ...lables; sacrosantas, de hecho. —El rey sonrió de oreja a oreja—.  La burocracia imperial, Milady, es un mandoble de doble filo.  <BR>
 <BR>
 Vaya.  Al menos ella y los niños estaban a sa...
- `Book:bk_RealBarenziah5` text  -- ... tema, y volvió a sus planes. —Puede que nuestro elegido necesite unos días para escapar, Milady.  ¿Podría conseguirle un poco más de tiempo?  <BR>
 <BR>
 —¿Confía en mí para esto, Majes...
- `Book:bk_RealBarenziah5` text  -- ... <BR>
 —¿Confía en mí para esto, Majestad?  ¿Por qué?  <BR>
 <BR>
 —Estamos desesperados, Milady.  No tenemos elección.  Pero aunque la tuviéramos... pues sí.  Sí, confiaría en usted.  C...
- `Book:bk_RealBarenziah5` text  -- ...R>
 Barenziah le relató los últimos acontecimientos con rapidez y frialdad.  <BR>
 <BR>
 —Milady... Majestad... ¡pero qué horror!  Yo... lo siento muchísimo...  <BR>
 <BR>
 Por primera v...
- `Book:bk_RealBarenziah5` text  -- ...obró la compostura y se obligó a quedarse quieta.  <BR>
 <BR>
 —Dadas las circunstancias, Milady, mal podemos pedirle...  <BR>
 <BR>
 —No, buen Milord.  Dadas las circunstancias, debo ha...
- `Book:bk_realbarenziah2` text  -- ...a fama —dijo el hombre, encogiéndose de hombros con una sonrisa irónica—.  Soy Symmachus, Milady Barenziah.  El general Symmachus, del ejército imperial de Su Imponente y Terrible Majest...
- `Book:bk_realbarenziah2` text  -- ... —Ai.  Parece que tiene varias amistades poco convenientes, si me perdona que se lo diga, Milady.  <BR>
 <BR>
 —Deja de llamarme así. —Le irritaba el aparente sarcasmo del general.  Pero...
- `Book:bk_realbarenziah2` text  -- ...la vista con brusquedad—.  ¿Cómo, no lo sabía?  Tsk, tsk.  Vaya, qué imprudente es usted, Milady, aun para sus diecisiete años.  Siempre debe saber lo que hace, o en qué se mete.  <BR>
 ...
- `Book:bk_realbarenziah3` text  -- ...sta.  Están por debajo de usted.  En quien ejerce la autoridad es deseable la amabilidad, Milady.  La familiaridad, no.  Se mantendrá casta y recatada mientras esté en la Ciudad Imperial...
- `Book:bk_realbarenziah3` text  -- ...e recomiendo encarecidamente que tome como modelo de conducta a nuestra buena Drelliane.  Milady.  <BR>
 <BR>
 —¡Pues prefiero volver a Darkmoor! —le espetó Barenziah, resentida, ofendid...
- `Book:bk_realbarenziah4` text KEEP -- ...ompañía.  <BR>
 <BR>
 La mujer se encogió de hombros y dijo: —Se hace llamar el Ruiseñor, Milady.  Nadie parece saber nada de él.  <BR>
 <BR>
 —Dile que venga a hablar conmigo cuando hay...
- `Book:bk_realbarenziah4` text KEEP -- ...ntaba con tanto encanto que era imposible ofenderse.  <BR>
 <BR>
 —¿Mi verdadero nombre?  Milady, no soy nadie.  No, no, mis padres me llamaron Know Wan... ¿o era No Buddy?  ¿Qué importa...
- `Book:bk_realbarenziah4` text KEEP -- ...o menos... ¿o fue la semana pasada?  Toda mi memoria se va en canciones y relatos, ¿sabe, Milady?  No me queda nada para mí.  En realidad soy bastante aburrido.  ¿Dónde nací?  Pues en Kn...
- `Book:bk_realbarenziah4` text KEEP -- ... —Ya veo.  ¿Y entonces te casarás con Atallshur?  <BR>
 <BR>
 —Muy perspicaz de su parte, Milady.  Quizá, quizá.  Aunque a ratos Innhayst también me parece encantadora.  <BR>
 <BR>
 —Ah....
- `Book:bk_realbarenziah4` text KEEP -- ...ncantadora.  <BR>
 <BR>
 —Ah.  ¿Eres inconstante, entonces?  <BR>
 <BR>
 —Como el viento, Milady.  Soplo de aquí para allá, cálido o frío, según le venga en gana al azar.  El azar es mi ...
- `Book:bk_realbarenziah4` text KEEP -- ...on nosotros un tiempo, entonces... si quieres, Milord Erhatick.  <BR>
 <BR>
 —Como desee, Milady Bryte.<BR>
 <BR>
 ***<BR>
 <BR>
 Tras ese breve intercambio, Barenziah sintió que, de alg...
- `Book:bk_realbarenziah4` text KEEP -- ...o ella le preguntó por ello, él respondió: —¿Qué mayor elogio de su belleza podría pedir, Milady, que el que le ofrece su propio espejo?  Y si quiere palabras, ya tiene las de los más gr...
- `Book:bk_realbarenziah4` text KEEP -- ...lmara. —O eres perezoso y cobarde, sera, o no tengo ningún encanto para ti.  <BR>
 <BR>
 —Milady, para alabarla debo conocerla.  Nunca podré conocerla.  Está envuelta en misterio, en nub...
- `Book:bk_realbarenziah4` text KEEP -- ...arenziah conoce de verdad a Barenziah —susurró él con dulzura—, así que ¿cómo podría yo?  Milady, usted busca sin saberlo, y sin saber qué.  ¿Qué quiere tener que no tenga?  <BR>
 <BR>
 ...
- `Book:bk_realbarenziah4` text KEEP -- ...a Alta, y a sus espíritus, del odioso dominio de los nórdicos.  Si se usa como es debido, Milady, nada podrá hacerle frente, ni siquiera el poder que controla el emperador.  ¿Libertad, d...
- `Book:bk_realbarenziah4` text KEEP -- ...emperador.  ¿Libertad, dice?  Barenziah, la libera de las cadenas que la atan.  Piénselo, Milady. —La besó de nuevo, con suavidad, y se retiró.  <BR>
 <BR>
 —¿No te irás...? —gritó ella....
- `Book:bk_realbarenziah4` text KEEP -- ...llas fatigosas.  <BR>
 <BR>
 —¿Y el dios?  ¿Qué hay de Ephen?  <BR>
 <BR>
 —Confíe en mí, Milady de mi corazón.  Todo saldrá bien. —Riendo en voz baja, le lanzó un último beso y se fue.<...
- `Book:bk_realbarenziah4` text KEEP -- ...ien tenga el poder.  Siempre lo ha hecho y siempre lo hará.  Nosotros tendremos el poder, Milady, amor mío. —Sus labios eran el más dulce de los vinos; su roce, fuego y hielo a la vez.  ...
- `Book:bk_realbarenziah4` text KEEP -- ...nía en alto—.  ¡Espera, eso no es el Cuerno, es... es un bastón!  <BR>
 <BR>
 —En efecto, Milady.  ¡Por fin ve con claridad! —El Ruiseñor se rio en voz alta—.  Lo siento, mi dulce Milady...
- `Book:bk_realbarenziah4` text KEEP -- ...Milady.  ¡Por fin ve con claridad! —El Ruiseñor se rio en voz alta—.  Lo siento, mi dulce Milady, pero ahora debo dejarla.  Quizá volvamos a vernos algún día.  Hasta entonces... Ah, hast...
- `Book:bookskill_illusion1` text  -- ...pía.<BR>
 <BR>
 Se le ocurrió un plan.  —¿Está el príncipe en su estudio?<BR>
 <BR>
 —No, Milady.<BR>
 <BR>
 —¿Y tú puedes entrar?<BR>
 <BR>
 —Sí, Milady.<BR>
 <BR>
 Potema sonrió de ore...
- `Book:bookskill_illusion1` text  -- ...e en su estudio?<BR>
 <BR>
 —No, Milady.<BR>
 <BR>
 —¿Y tú puedes entrar?<BR>
 <BR>
 —Sí, Milady.<BR>
 <BR>
 Potema sonrió de oreja a oreja.  Ya lo tenía.  —Guíame.<BR>
 <BR>
 A la mañan...

### milord (24 tokens)

- `Book:BookSkill_Axe5` text KEEP -- ...o de la edad adulta y la muerte.<BR>
 <BR>
 Nerevar dijo, '¿Por qué estáis haciendo esto, milord?'<BR>
 <BR>
 Vivec dijo, 'Para hacer sitio al fuego.'<BR>
 <BR>
 Y el adalid pudo ver que...
- `Book:BookSkill_Axe5_open` text KEEP -- ...o de la edad adulta y la muerte.<BR>
 <BR>
 Nerevar dijo, '¿Por qué estáis haciendo esto, milord?'<BR>
 <BR>
 Vivec dijo, 'Para hacer sitio al fuego.'<BR>
 <BR>
 Y el adalid pudo ver que...
- `Book:BookSkill_Destruction5` text  -- ...ryl, el mago de combate real del palacio, salir de la oscuridad del callejón.<BR>
 <BR>
 —Milord —dijo Gnorbooth con una sonrisa agradable.<BR>
 <BR>
 —Me sorprende verte fuera esta noch...
- `Book:BookSkill_Destruction5` text  -- ...nto es en qué.<BR>
 <BR>
 —Proteger los intereses imperiales en Camlorn da mucho trabajo, milord.  Pero no me imagino que le interesen las minucias de la agenda del embajador.<BR>
 <BR>
...
- `Book:BookSkill_Destruction5` text  -- ...yna, ¿no es así?<BR>
 <BR>
 Gnorbooth se encogió de hombros: —Está enamorado, me imagino, milord.  Eso puede hacer que los hombres se comporten de forma muy extraña, como sin duda habrá ...
- `Book:BookSkill_Destruction5` text  -- ...ue se parece a la difunta princesa Talara?<BR>
 <BR>
 —Solo llevo quince años en Camlorn, milord.  Nunca vi a Su Alteza, que en paz descanse.<BR>
 <BR>
 —Lo entendería si le hubiera dado...
- `Book:BookSkill_Destruction5` text  -- ...o y el jinete que habían oído antes les salieron al paso en el camino.  Era Gnorbooth.  —¡Milord, es el mago de combate real!  ¡Descubrió que ustedes dos estaban en Umbington!<BR>
 <BR>
...
- `Book:BookSkill_Destruction5` text  -- ...oz del mago de combate parecía salir de todas partes y de ninguna.<BR>
 <BR>
 —Lo siento, milord —gimió Gnorbooth—.  Intenté avisarle en cuanto pude.<BR>
 <BR>
 —¡En tu próxima vida, qui...
- `Book:BookSkill_Destruction5_open` text  -- ...ryl, el mago de combate real del palacio, salir de la oscuridad del callejón.<BR>
 <BR>
 —Milord —dijo Gnorbooth con una sonrisa agradable.<BR>
 <BR>
 —Me sorprende verte fuera esta noch...
- `Book:BookSkill_Destruction5_open` text  -- ...nto es en qué.<BR>
 <BR>
 —Proteger los intereses imperiales en Camlorn da mucho trabajo, milord.  Pero no me imagino que le interesen las minucias de la agenda del embajador.<BR>
 <BR>
...
- `Book:BookSkill_Destruction5_open` text  -- ...yna, ¿no es así?<BR>
 <BR>
 Gnorbooth se encogió de hombros: —Está enamorado, me imagino, milord.  Eso puede hacer que los hombres se comporten de forma muy extraña, como sin duda habrá ...
- `Book:BookSkill_Destruction5_open` text  -- ...ue se parece a la difunta princesa Talara?<BR>
 <BR>
 —Solo llevo quince años en Camlorn, milord.  Nunca vi a Su Alteza, que en paz descanse.<BR>
 <BR>
 —Lo entendería si le hubiera dado...
- `Book:BookSkill_Destruction5_open` text  -- ...o y el jinete que habían oído antes les salieron al paso en el camino.  Era Gnorbooth.  —¡Milord, es el mago de combate real!  ¡Descubrió que ustedes dos estaban en Umbington!<BR>
 <BR>
...
- `Book:BookSkill_Destruction5_open` text  -- ...oz del mago de combate parecía salir de todas partes y de ninguna.<BR>
 <BR>
 —Lo siento, milord —gimió Gnorbooth—.  Intenté avisarle en cuanto pude.<BR>
 <BR>
 —¡En tu próxima vida, qui...
- `Book:bk_RealBarenziah1` text KEEP -- ...s del rito, hermano —dijo el sacerdote—, si tienes oro atenderé gustosamente a tu madre.  Milord ha ordenado que asistan todos los clérigos, y yo, por mi parte, no tengo deseo alguno de ...
- `Book:bk_RealBarenziah1` text KEEP -- ...do que asistan todos los clérigos, y yo, por mi parte, no tengo deseo alguno de ofender a Milord.  <BR>
 <BR>
 —Mi madre está muy enferma —imploró Symmachus—.  Sin duda Milord no extraña...
- `Book:bk_RealBarenziah1` text KEEP -- ... ofender a Milord.  <BR>
 <BR>
 —Mi madre está muy enferma —imploró Symmachus—.  Sin duda Milord no extrañará a un simple sacerdote.  <BR>
 <BR>
 —Cierto, pero el archicanónigo sí me ext...
- `Book:bk_RealBarenziah1` text KEEP -- ...bernantes de la ciudad se acercaba, Symmachus se salió de entre la muchedumbre y gritó: —¡Milord, Milord!  ¡Mi madre se está muriendo...!  <BR>
 <BR>
 —¡Le prohíbo hacer tal cosa esta gl...
- `Book:bk_RealBarenziah1` text KEEP -- ...s de la ciudad se acercaba, Symmachus se salió de entre la muchedumbre y gritó: —¡Milord, Milord!  ¡Mi madre se está muriendo...!  <BR>
 <BR>
 —¡Le prohíbo hacer tal cosa esta gloriosa n...
- `Book:bk_RealBarenziah5` text  -- ...endo la corriente a alguien a quien quizá toma por loco?  <BR>
 <BR>
 —Le aseguro que no, Milord. —Respiró hondo—.  ¿Y quién supone usted que se hace pasar por el emperador?  <BR>
 <BR>
...
- `Book:bk_RealBarenziah5` text  -- ...>
 <BR>
 —Dadas las circunstancias, Milady, mal podemos pedirle...  <BR>
 <BR>
 —No, buen Milord.  Dadas las circunstancias, debo hacer lo que pueda para vengarme del asesino del padre d...
- `Book:bk_realbarenziah4` text KEEP -- ....  <BR>
 <BR>
 Barenziah sonrió. —Quédate con nosotros un tiempo, entonces... si quieres, Milord Erhatick.  <BR>
 <BR>
 —Como desee, Milady Bryte.<BR>
 <BR>
 ***<BR>
 <BR>
 Tras ese brev...
- `Book:bk_realbarenziah4` text KEEP -- ...poder —dijo Symmachus—, cada cual a su manera.  <BR>
 <BR>
 —Yo no —respondió ella—.  Yo, Milord, he encontrado lo que buscaba.  <BR>
 <BR>
 ...
- `Book:bookskill_medium armor4` text KEEP -- ...
 <BR>
 El Rey de los Asesinos presentó a Vivec la Preciada Espada de Madera.<BR>
 <BR>
 'Milord,' dijo el Rey de los Asesinos. 'El príncipe de la Casa Mora os aprecia ahora, también. Le...

### master (4 tokens)

- `GameSetting:sChangedMastersMsg` value  -- ...Los archivos master y plugins pueden haber cambiado desde que esta partida guardada fue creada. Pueden produc...
- `GameSetting:sGeneralMastPlugMismatchMsg` value  -- ...Uno o más plugins no pudieron encontrar las versiones correctas de los archivos master de los que dependen. Pueden ocurrir errores al cargar o durante el juego. Consulta el arc...
- `GameSetting:sLoadingMessage1` value  -- ...Cargando archivos master/plugin...
- `GameSetting:sMissingMastersMsg` value  -- ...Los archivos master y plugins seleccionados actualmente no corresponden con los usados por esta partida guard...

### plugins (3 tokens)

- `GameSetting:sChangedMastersMsg` value  -- ...Los archivos master y plugins pueden haber cambiado desde que esta partida guardada fue creada. Pueden producirse error...
- `GameSetting:sGeneralMastPlugMismatchMsg` value  -- ...Uno o más plugins no pudieron encontrar las versiones correctas de los archivos master de los que dependen....
- `GameSetting:sMissingMastersMsg` value  -- ...Los archivos master y plugins seleccionados actualmente no corresponden con los usados por esta partida guardada. Puede...

### Plugin (1 tokens)

- `GameSetting:sLoadingMessage1` value  -- ...Cargando archivos master/plugin...

### Hiss (2 tokens)

- `DialogueInfo:1742543092014321222` text  -- ...¡Hiss!...
- `DialogueInfo:1291291182609921551` text  -- ...¡Hiss!...

### Hah (1 tokens)

- `DialogueInfo:28931117591670927209` text  -- ...¡Hah!...

### Oomph (1 tokens)

- `DialogueInfo:2050291021535613459` text  -- ...¡Oomph!...

### Humph (7 tokens)

- `DialogueInfo:157862560612014606` text  -- ...Humph, otro pobre desgraciado....
- `DialogueInfo:194858524165711468` text  -- ...¡Humph!...
- `DialogueInfo:205841100895388846` text  -- ...¡Humph!...
- `DialogueInfo:1476430174342724561` text  -- ...Humph, otro pobre desgraciado....
- `DialogueInfo:1331921972954511463` text  -- ...¡Humph!...
- `DialogueInfo:14593126262611527753` text  -- ...Humph....
- `DialogueInfo:31160374132074464` text  -- ...¡Humph!...

### gulp (3 tokens)

- `DialogueInfo:17132252272294027848` text  -- ...trago. ¡Tabernero! *hipo* ¡Dame otros dos sujamma! ¡Ya! Me gusta tener uno en cada mano. *gulp gulp gulp* Ah... eso sí que sssssienta bien... *hipo* [Holmar se echa los tragos. Sonríe ...
- `DialogueInfo:17132252272294027848` text  -- .... ¡Tabernero! *hipo* ¡Dame otros dos sujamma! ¡Ya! Me gusta tener uno en cada mano. *gulp gulp gulp* Ah... eso sí que sssssienta bien... *hipo* [Holmar se echa los tragos. Sonríe de or...
- `DialogueInfo:17132252272294027848` text  -- ...bernero! *hipo* ¡Dame otros dos sujamma! ¡Ya! Me gusta tener uno en cada mano. *gulp gulp gulp* Ah... eso sí que sssssienta bien... *hipo* [Holmar se echa los tragos. Sonríe de oreja a...

### um (5 tokens)

- `DialogueInfo:2414351711554517395` text NOFIX -- ...Oh... um... ho... hola... esto... encantado de... um... conocerte, %PCName. Por un segundo yo... y...
- `DialogueInfo:2414351711554517395` text NOFIX -- ...Oh... um... ho... hola... esto... encantado de... um... conocerte, %PCName. Por un segundo yo... yo pensé que eras el mensajero... con un... u...
- `DialogueInfo:2414351711554517395` text NOFIX -- ... yo... yo pensé que eras el mensajero... con un... un mensaje... esto, con noticias de... um, mi barco volador....
- `Book:bk_fragmentonartaeum` text  -- ...R>
 Por Taurce il-Anselma<BR><BR>
 <DIV ALIGN="LEFT"><BR><BR>
 La Isla de Artaeum (ar-TAY-um) es la tercera isla más grande del archipiélago de Summerset; está situada al sur de Pota...
- `DialogueInfo:17992260512256100` script_text:script  -- ...Bien, um, no exactamente....
