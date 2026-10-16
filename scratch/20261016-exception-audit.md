# Term exception audit (2026-10-16)

Read-only audit of every `exceptions` row in `terms/core/collection.json`,
on the model of DECISIONS 329. The file holds 110 rows now (115 before
DECISIONS 329 removed five). Evidence comes from `tmp/aligned.tsv`, rebuilt
with `just align` at the start of the audit (HEAD 84bd72a6), plus `just ctx`
and full book reads where the sense was not obvious.

Counts:

| Class | Rows | Terms |
|---|---|---|
| INCONSISTENT | 9 | magister (2), mug (2), trama-shrub (2), daedra-lord (1), pickpocket (1), mercy-seat (1) |
| UNCLEAR | 3 | drake (2), reaver (1) |
| OK | 98 | the rest; 4 have a reason text that should be reworded, 2 an id with the wrong case |

Rows on the hand-edit lists (no script may edit them):

- `variety-keep.txt`: Book:bookskill_unarmored3 (mercy-seat, INCONSISTENT),
  Book:bookskill_armorer4 (river, OK), Book:bookskill_mysticism4
  (heartland, OK).
- `spell-nofix.txt`: Book:bk_Airship_Captains_Journal (berserk, OK).

None of the other INCONSISTENT or UNCLEAR records is on either list.

## INCONSISTENT

### 1. magister.legacy: the Palla books say "gran maestro" for the Mages Guild Magister

Exceptions: Book bookskill_illusion4 (Palla, Book One) and Book
bookskill_enchant3 (Palla, Book Two). Reason given: "Mages Guild teacher
title in the Palla story, not the Telvanni rank".

English: a Mages Guild title. "The Magister who taught us", "Magister
Tendixus", "Magister Ilther", "the Magisters of Restoration / of
Alteration", "I'm sorry, Magister", "Three of the Guild Magisters"
(illusion4); "the Magister was saying", "Magister Tendixus's office", "one
of the Magisters", "Magister Ilther" five times (enchant3). The same books
say "the masters" separately ("y con los maestros", illusion4), so Magister
is a title distinct from master.

Spanish now: every Magister is "gran maestro" / "grandes maestros" (illusion4:
7 + 3 spans; enchant3: 7 + 1).

Why this is the same sense: the term's sense note names only the Telvanni
rank, but the project already renders the word "Magister" as "magíster"
outside Telvanni whenever it is a mage's title:

- the Psijic "The Magister of the Isle, Iachesis" is "Iachesis, el magíster
  de la isla" (Morrowind 28_Book.json);
- the Mages Guild "Guildmagister" is "magíster del Gremio"
  (bk_OriginOfTheMagesGuild, DECISIONS 293);
- the Mages Guild "Archmagister" of the histories is "archimagíster"
  (DECISIONS 72(1), and DECISIONS 233, which swept "seis maestros supremos"
  to "archimagísteres").

So the exception does not mark another sense; it hides one more Spanish
rendering of the same title family. "gran maestro" also collides with the
Grandmaster tier on seven item names ("Retorta de gran maestro", "Ganzúa de
gran maestro", "Martillo de gran maestro armero", ...).

Proposed fix (both books, every span):

- "el gran maestro" -> "el magíster"; "del gran maestro" -> "del magíster";
  "el propio gran maestro Ilther" -> "el propio magíster Ilther";
- vocative "—Lo siento, gran maestro —balbuceé—." -> "—Lo siento, magíster
  —balbuceé—.";
- "los grandes maestros de restauración / de alteración" -> "los magísteres
  de restauración / de alteración"; "Tres grandes maestros del Gremio" ->
  "Tres magísteres del Gremio"; "alguno de los grandes maestros" -> "alguno
  de los magísteres".
- Lower case in running prose, per DECISIONS 233(2).
- Leave "los maestros" (English "the masters") alone.

Precedent: run B10 already aligned the Psijic Magister in
bk_galerionthemystic to "magíster" and removed that magister.legacy
exception as stale (STATUS B10). No decision or dispute ruling chose "gran
maestro" for Palla; the book runs that reviewed the two books (B15 for
enchant3, B16 for illusion4) left it under the exceptions.

After the fix both exceptions go stale and should be removed. Worth a short
DECISIONS entry and a widened sense note on magister.legacy ("also the
Mages Guild and Psijic title").

### 2. mug.legacy: the bartender's guide's "large mug" is the vessel

Exceptions: Book bk_bartendersguide and Book bk_bartendersguide_01. Reason
given: "mug as the drink or the verb to mug, not the Jarra item."

English (both copies, same text): "For a hot drink, strain contents through
Scamp Skin and mix with Flin in large mug, slowly stirring with a glass
rod." This is the drinking vessel, the sense of the Mug item (Jarra). It is
neither a drink nor the verb; the reason does not describe the line.

Spanish now: "mezclarlo con el flin en un tarro grande".

Proposed fix (both records): "en un tarro grande" -> "en una jarra grande".
Both exceptions then go stale and should be removed.

### 3. trama-shrub.legacy: "arbusto trama" in the raíz de trama topic

Exceptions: DialogueInfo 15618316922347218542 and 263807669600124810 (topic
"raíz de trama", identical twins). Reason given: "the Spanish names the
root and drops 'shrub'."

English: "...brewed from the thick, bitter-tasting root of the trama shrub.
The Trama shrub grows in the bitter, ashy soils..."

Spanish now: "...del arbusto trama se prepara un té... El arbusto trama
crece en los suelos...". The Spanish does not drop "shrub"; it says
"arbusto trama" twice. Every other place says "Arbusto de trama": the six
Container names in 15_Container.json and four book spans in 28_Book.json.
These four spans are the only "arbusto trama" in src/.

Proposed fix (both records, two spans each):
"del arbusto trama" -> "del arbusto de trama"; "El arbusto trama crece" ->
"El arbusto de trama crece". Both exceptions then go stale and should be
removed.

### 4. daedra-lord.legacy: Maar Gan drops Mehrunes Dagon's "Daedra Lord"

Exception: DialogueInfo 31295116372823213211 (topic Maar Gan). Reason given:
"the Maar Gan line is a paraphrase that never names Mehrunes Dagon's rank."

English: "...the Maar Gan Tower shrine where Lord Vivec outwitted the Bad
Daedra Lord Mehrunes Dagon." The English does name the rank; the reason is
wrong.

Spanish now: "...donde Lord Vivec burló a Mehrunes Dagon, uno de los Malos
Daedra."

The same referent in the dremora lines (31534296631286115283,
548311412319123281): "the Daedra Lord Mehrunes Dagon" -> "el señor daedra
Mehrunes Dagon".

Proposed fix: "burló a Mehrunes Dagon, uno de los Malos Daedra" -> "burló
al señor daedra Mehrunes Dagon, uno de los Malos Daedra". `just ctx`
lists the links "Malos Daedra" and "Mehrunes Dagon"; the new span keeps
both. No twins. The exception then goes stale and should be
removed.

### 5. pickpocket.legacy: the restoration skill book still says "roba bolsas"

Exception: Book bookskill_restoration3. Reason given: "skill book
paraphrases the pickpocket; book pass (DECISIONS 73)". DECISIONS 73(1)
parked this record "until the book pass"; it is a deferral, not another
sense.

English: "They say he is the greatest shield-blocker and pickpocket in
Morrowind." The noun, the person, the term's sense.

Spanish now: "Dicen que nadie en Morrowind bloquea mejor con el escudo ni
roba bolsas con más destreza." "robar bolsas" is the pattern DECISIONS 73
rejected as a calque ("robar bolsillos").

Proposed fix: "ni roba bolsas con más destreza" -> "ni es mejor
carterista" (one subject, "nadie", across the "ni"). The book pass
reviewed this record (run B17, plan units 385-408) and removed its
witch.legacy exception, but left this one and the paraphrase in place. The later "reveló que le había robado la bolsa" (English
"pickpocketed ... purse", the verb) stays. The exception then goes stale
and should be removed.

### 6. mercy-seat.lore: Sermon 30 says "en ellas reside la piedad" (variety-keep)

Exception: Book bookskill_unarmored3. Reason given: "Sermon 30 is one of the
22 kept volumes ...; 'en ellas reside la piedad' awaits a hand alignment."
The reason itself admits a parked divergence.

English: "The secret of weapons is this: they are the mercy seat."

Spanish now: "El secreto de las armas es este: en ellas reside la piedad."

The other sermon uses the term: "el secreto de las espadas es el asiento
de la misericordia. Es mi trono." and "Me siento en el asiento de la
misericordia y juzgo" (28_Book.json).

Proposed fix, by hand only (variety-keep.txt): "en ellas reside la piedad"
-> "son el asiento de la misericordia". The exception then goes stale and
should be removed.

## UNCLEAR

### 7. drake.legacy: two Imperial greetings keep the English word "Drake"

Exceptions: DialogueInfo 2642629656327448334 and 626620566947113538 (Tribunal
Hello; Imperial speakers in Mournhold). Reason given: "the Imperial dragon
standard or the 'drake for drake' idiom, not the coin Draque."

English: "Drake and Dragon, citizen." / "All hail under the Drake,
citizen."

Spanish now: "Drake y Dragón, ciudadano." / "Salve bajo el Drake,
ciudadano."

The exception is right about the sense: this is the Imperial dragon, not
the coin. The defect is a different one: the Spanish leaves an English
word in the line, which DECISIONS 13 forbids ("drakes" is one of the words it
names). The project already writes "draque" for a non-coin Drake:
"Robe of the Drake's Pride" is "Túnica del orgullo del draque". The coin is
itself the dragon coin, so "draque" carries both readings just as "drake"
does in the English. Other options are weaker: "Dragón" makes the first
line "Dragón y Dragón", and "draco" is a new word.

Proposed fix: "Drake y Dragón" -> "Draque y Dragón"; "Salve bajo el Drake"
-> "Salve bajo el Draque". Both exceptions then go stale and should be
removed. The word choice is a small owner call; the English leftover is a
defect either way. These are the only two lines in src/ that write
"Drake". `just spell` passes because spell-allow.txt has the row "Drake
# proper name (El Orgullo de Drake)", and that note is stale: the robe is
now "orgullo del draque" everywhere. No twins (`just ctx`).

### 8. reaver.npc: Ennbjof's "old reaver" is "viejo saqueador"

Exception: DialogueInfo 6404234940546818 (Greeting 5, speaker ennbjof, a
Morrowind Nord who also sets up MS_Nord_burial). Reason given: "'sea
reaver', the generic English word for a pirate, not the Bloodmoon faction."

English: "Eh, there, kipper? Buy an old reaver a jug of mazte, tell you a
little secret?" The line does not say "sea reaver"; the reason was copied
from the term's `excluded_english` rule and does not describe the line.

Spanish now: "...a un viejo saqueador...". "Saqueador" is the word of
another term, raider.legacy (the Riekling Raider), as the reaver.npc
rationale itself says.

Assessment: Ennbjof is not a Solstheim Reaver, but the English uses the
same word in the same sense the Bloodmoon bands are named for: a Nord sea
raider. Recommendation: "un viejo saqueador" -> "un viejo asolador". It
reads as a plain Spanish noun, matches the faction word, and stops
borrowing raider's Saqueador. The exception then goes stale. Option
rejected: keeping "saqueador" with a corrected reason. That is defensible,
but it keeps two English words on one Spanish word.

## OK

The English uses another sense, or a recorded decision covers the line.
Rows are grouped by term. "Reason stale" means the classification is right
but the reason text no longer describes the line and should be reworded.

- archmagister.legacy 313688206680526677: the English slips; Bolvyn Venim is
  the Redoran Archmaster, "archimaestro" (DECISIONS 72(4), 233).
- barrel.legacy bk_istunondescosmology: "to barrel around", verb.
- belt.legacy 17464242211199125163 (topic Saber Rojo sanguíneo) and
  327162818482521907 (topic Acecho sanguíneo): Bethesda reused one INFO id
  across five Sanguine topics. The copy in Saber Rojo names a ring
  ("anillo de saber rojo sanguíneo") and the copy in Acecho names shoes
  ("zapatos"); DECISIONS 258. The Tiro firme copies say "cinto", an
  accepted form (DECISIONS 20). Note: the aligned table keeps one row per id,
  so `just en` shows the Tiro firme copy, not the excused one.
- berserk.legacy bk_airship_captains_journal: "went berserk", adjective.
  On spell-nofix.txt.
- bolt.legacy (11 books): arrows shot from bows ("flecha"), a latch-bolt,
  a counter bolt or the bolt of a lock, and "green would bolt through the
  black" (verb). Spot-checked: bookskill_marksman1 says "flecha".
- common-amulet.legacy 25484240821277718665: "a common amulet" describes
  Julielle Aumine's Amulet ("Amuleto de Julielle Aumine"), not the Common
  Amulet item; "amuleto corriente".
- crate.legacy 20075696663035558: "a crate of gold", figure of quantity.
- dead-hero.legacy 2436419953283993854: "the long-dead hero Nerevar".
- diviner.legacy bookskill_conjuration1: a weather fortune-teller,
  "adivino" (DECISIONS 72(2) separates Augur from adivino).
- drake.legacy bk_6thhouseravings: "Drake! Liche! Theomen!", the dragon,
  "¡Dragón!".
- dreamer.legacy bookskill_conjuration3: simile.
- dwemer-coherer.legacy 40628024154631030: keeps the "los dwemer" topic id
  (DECISIONS 163, 214).
- gateway.legacy bookskill_illusion3: an opening, not the inn.
- glass.legacy bookskill_security5 ("glasses" on a feast table, plus
  "hourglass") and BookSkill_Alchemy1 ("raise a glass to his lips"):
  drinking glasses. Note: the alchemy row's id is written
  "BookSkill_Alchemy1" while the aligned table and src use
  "bookskill_alchemy1". The checker evidently folds case, since the row
  is not reported stale, but the spelling should match.
- helm.legacy bookskill_marksman2: a ship's helm.
- hide.legacy bk_specialfloraoftamriel: verb.
- keeper.legacy BookSkill_Acrobatics4: "gate-keeper", "portero". Same
  id-case note as the glass row: "bookskill_acrobatics4" in the data.
- magister: see INCONSISTENT 1.
- manor.legacy (2 books, 7 dialogue lines): manor houses as architecture or
  a lord's house ("casas señoriales", "señor de la casa", "su casa
  señorial"), not a named cell (DECISIONS 14). Reason for the two books is
  slightly stale: medium armor3 says "señor de la casa", mercantile5 "casa
  señorial".
- master.legacy bookskill_unarmored2 ("not his only master", one he
  serves) and 299342755425514106 ("master those gifts", verb).
- master.legacy GameSetting smaster: "General". OpenMW
  `files/data-mw/l10n/OMWEngine/gmst.yaml` maps `AudioMaster: "sMaster"`
  (references/openmw at f4bec41). This is the master volume slider, so
  "General" is right. Reason stale: it says "master as a common noun (jefe
  de seguridad, amo, experto)", boilerplate that names the very "jefe de
  seguridad" rendering DECISIONS 329 just removed. Reword to "the audio
  options' master volume label (OpenMW AudioMaster); 'General' as in
  'volumen general'".
- old-chest.legacy 2643824700587330182: scenery chest.
- old-man.legacy 56702710573105654: common noun.
- outlander.person bk_affairsofwizards: "outlander-hating" ->
  "xenófobo". This is the same notion, compressed into an idiomatic
  adjective that means exactly "hating outsiders". Acceptable, borderline.
  If the owner wants the Dunmer word kept: "aislacionista y xenófobo" ->
  "aislacionista y hostil a los forasteros".
- poison.legacy 1747630713341527327 and 561418860136416777: verb
  ("envenenarlo", "envenene").
- pot.legacy bookskill_alchemy3 (the alchemist's pot in a comic poem) and
  3086214851272582207 (cooking pot, "olla").
- puzzle.legacy 27652291822051931595: verb.
- recall.legacy (7 rows): the verb (remember, call back the Legions, bring
  someone home), and Caius's recall ("la llamada"). Not the Mark/Recall
  spell.
- retainer.legacy bk_talmarogkersresearches: the Direnni retainer, not a
  Great House rank (DECISIONS 71(8)). Reason stale: it says "miembro is
  right" but the Spanish says "vasallo de los Direnni". Reword.
- river.legacy bookskill_armorer4: poem image. On variety-keep.txt.
- rusted.legacy (3 books): verb or plain adjective.
- staff.legacy (3 books, 6 dialogue lines): personnel. The two High Fane
  copies (bk_guide_to_vivec, 981920252127013607) agree: "un nutrido cuerpo
  de sacerdotes".
- steward.legacy (5 books): household steward, "mayordomo", which the term's
  own rationale keeps.
- thug.legacy bookskill_mystery5: generic hired thug, "el secuaz". Note:
  "Secuaz" is also the Great House Hireling rank (DECISIONS 71(1)); "el
  matón" would avoid that echo. Not a term inconsistency; optional.
- warlock.legacy 3081607236926473335: female copy, "bruja" (DECISIONS 274).
- witch.legacy 141846805108466748 ("prophet or witch") and
  361921234262745713 ("witch-wizards"): generic, not the Class.
- worshipper.legacy (3 rows): verbal "adora (en secreto) a"; no other line
  names these worshippers with a noun.
- sweetroll.item 27477236391621315910: pet name (DECISIONS 140).
- chills.spell 13878525333612325: verb.
- lady-almalexia.title 27775206891496915092: DECISIONS 317(3).
- guard-captain.npc 1823552023185513431: possessive (DECISIONS 214).
- ship-captain.npc bk_seniliasreport: the writer's own hire.
- sunder.weapon (2 books): verb.
- great-houses-of-morrowind.book (2 dialogue lines): plain prose, not the
  book title.
- writ.concept (2 books): archaic participle of write.
- fetcher.slur 221546470299811993: herder (DECISIONS 508(6)).
- heartland.place (3 books): lower-case heartland, not the region
  (DECISIONS 285). bookskill_mysticism4 is on variety-keep.txt.
- straw.npc bookskill_acrobatics3: the material.

## Summary of proposed record edits

| # | Records | Old -> new | Exceptions removed |
|---|---|---|---|
| 1 | Book bookskill_illusion4, bookskill_enchant3 | "gran maestro" -> "magíster", "grandes maestros" -> "magísteres" (all spans) | 2 |
| 2 | Book bk_bartendersguide, bk_bartendersguide_01 | "en un tarro grande" -> "en una jarra grande" | 2 |
| 3 | DialogueInfo 15618316922347218542, 263807669600124810 | "arbusto trama" -> "arbusto de trama" (2 spans each) | 2 |
| 4 | DialogueInfo 31295116372823213211 | "burló a Mehrunes Dagon, uno de" -> "burló al señor daedra Mehrunes Dagon, uno de" | 1 |
| 5 | Book bookskill_restoration3 | "ni roba bolsas con más destreza" -> "ni es mejor carterista" | 1 |
| 6 | Book bookskill_unarmored3 (variety-keep, by hand) | "en ellas reside la piedad" -> "son el asiento de la misericordia" | 1 |
| 7 (unclear) | DialogueInfo 2642629656327448334, 626620566947113538 | "Drake" -> "Draque" | 2 |
| 8 (unclear) | DialogueInfo 6404234940546818 | "viejo saqueador" -> "viejo asolador" | 1 |

Twin check: `just ctx` found no other copies of these lines except the
trama pair, which is already listed; no fixed book has a sibling id
(`_open` or similar) besides the bartender pair.

Reason rewording only, no record change: master.legacy smaster,
retainer.legacy bk_talmarogkersresearches, manor.legacy (two books).
Id-case cleanup: glass.legacy BookSkill_Alchemy1, keeper.legacy
BookSkill_Acrobatics4.
