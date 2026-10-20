# Rank, office and member words in prose -- decision brief (pass 6)

ROADMAP pass 6: "Rank words in prose (Ordenanza 308x, Maestro, Adalid,
Apóstol) are still capitalized while names lowercase them; decide and run."

Corpus scanned: every DialogueInfo `text` (topics, greetings, journals) and
`script_text`, every Book `text`, and every quoted literal of Script --
51038 fields. Seed list: the rank names of all 22 Factions, the Class names,
and the words named in the pass item with their gender/number forms (190).

## 1. Inventory

Buckets per capitalized occurrence: `init` first word of a sentence
(untouchable), `phr` inside a phrase protected by
`layers/core/tables/proper-nouns.tsv`, `+Nm` before a personal name or
`%PCName`, `det` after an article/preposition/copula ("el Adalid"), `voc`
vocative, `oth` the rest. `voc` is a floor: the detector only fires on
comma-plus-punctuation, so many vocatives land in `oth`. `recs` = records.

    word           tot  init  phr  +Nm   det  voc  oth  recs
    Nerevarine     991    61    0   16   348   66  500   648
    Maestro        817    15    0  343   413    6   40   546
    Lord           778    71    0   63   392    4  248   436
    Adalid         739    37    0   49   444   22  187   426
    Emperador      614     2    0    0   550    0   62   307
    Magos          610     2  545    0    48    0   15   428
    Rey            478     2    0  174   269    1   32   228
    San            357    66    0   10   223    0   58   212
    Ordenanzas     308     0    0    0   197    0  111   235
    Mago           220     5    0    2   175    0   38   144
    Duque          215     0    0   62   130    0   23   133
    Príncipe       186     1    0   21   151    0   13    53
    Maestra        172     1    0  153    16    0    2   141
    Capitán        152     2    0   67    76    3    4   131
    Reina 179 (22 +Nm), Encarnado 155, Ashkhan 126 (28 init, 58 +Nm),
    Oráculo 113, Guerreros 111, Armiger 104, Guardia 103 (42 in phrases),
    Señora 100, Vocal 100, Señor 99, Lady 97, Ladrón 91, Espía 76,
    Campeón 68, Emperatriz 65, Consejeros 64, Boyantes 62, Consejero 59,
    Santa 58, Caballero 57, General 55, Guardias 45, Protector 43

The tail, 1 to 39 hits each (~900 occurrences over ~110 more forms): Boyante
39, Princesa 39, Señores 38, Sabio 37, Hechicero 35, Reyes 32, Gobernador/
Ordenanza/Peregrino 30, Hermano/Guerrero/Prefecto 28, Vidente 27, Duquesa 26,
Legionario 25, Apóstol/Cacique/Maestros/Mercader/Oficial 23, Brujo 22, Patrón
21, Sabia 20, Comandante 19, Concejal/Guía 18, then ~85 forms at 1-16. Never
capitalized in prose at all: Ordenador, Senescal, Emisario, Custodio,
Portavoz, Heraldo, Rufián, Ejecutor, Notario, Juez, Legado, Tribuno,
Archicanciller, Curandero, Vigilante, Camarero, Mayordomo.

The corpus is already mixed: the same word is more often lowercase than
capitalized for many ranks -- asesino 168l/7U, hermano 183l/28U, oficial
128l/23U, sabia 107l/20U, sabio 94l/37U, hechicero 92l/35U, campeón 108l/68U,
consejero 115l/59U, mago 353l/220U, ashkhan 149l/126U, general 69l/55U, señor
130l/99U; capitán 115l/152U, rey 187l/478U. Near-uniformly capitalized:
Nerevarine 991U/0l, Adalid 739U/1l, Duque 215U/1l, Ordenanza(s) 338U/4l,
Armiger 104U/0l, Apóstol 23U/0l, Emperador 614U/33l. The English masters are
inconsistent the same way (`the Ordinators` 133 / `the ordinator` 4, `wise
woman` 195 / `Wise Woman` 77, `the ashkhan` 52 / `the Ashkhan` 17), so
capitalization carries no upstream meaning: nothing is lost normalizing it.

Real examples:

    Book:BookSkill_Block1        "Era el comandante de los Ordenanzas del Templo"
    DialogueInfo:630416972280051055  "El Gran Maestro Berel Sala, Ordenanza en jefe de Vvardenfell"
    Book:BookSkill_Alteration4   "de los AMLSIVI y de su campeón el Adalid"
    DialogueInfo:300511688992916782 "hacer que me nombren Adalid Hlaalu"
    Book:BookSkill_Long Blade1   "los ejercicios que el Maestro A'kor me había enseñado"
    DialogueInfo:729727102223246358 "La desaparición del Capitán Carius"
    DialogueInfo:16236176453205128578 "La Mujer Sabia Manirai me ha dado ..."
    Script:CharGenClassNPC       "ve a ver al Capitán Gravius."

Item names went the other way in pass 4 (`Botas del apóstol`, `Anillo del
brujo`, `Retorta de gran maestro`, `Maestro de armas`) as did every
`rank_names` entry ("Maestro espía", "Gran maestro", "Mago supremo"). Prose
and topic ids are the only places left where these words are capitalized.

## 2. What standard Spanish and Bethesda's own localizations do

RAE (OLE 2010, 4.2.4.1.3): nouns naming titles, dignities, posts and ranks
are common nouns and go lowercase, *including before the name* -- "el rey
Helseth", "el capitán Carius", "el papa", "el general Darius". The capital
survives only in fixed treatment formulas (Su Majestad, Su Alteza), in
protocol or legal documents, and -- tolerated, not required -- in an absolute
use naming one holder ("el Rey" in an official text). Vocatives are lowercase:
"Sí, capitán." RAE also lowercases "san/santa" before a saint's name, keeping
the capital only in toponyms and building names ("Cantón de San Delyn");
DECISIONS 30 already decided the project keeps "San/Santa" capitalized
everywhere, and this brief does not reopen it.

Bethesda's Spanish localizations (from memory -- treat as indicative, I have
not re-verified any of it against the shipped strings):

- Skyrim ES writes "jarl" lowercase in prose and before the name ("el jarl
  Balgruuf") and keeps capitals for organizations (los Compañeros, la
  Cofradía Oscura). *Uncertain*: whether "Escuchante" and "archimago" are
  capitalized before a name in NPC-facing strings.
- Oblivion ES capitalizes "el Emperador" in main-quest prose (absolute use);
  I believe it lowercases "capitán", "condesa", "hermano". *Uncertain.*
- ESO ES is the closest parallel: ranks lowercase in dialogue and books
  ("el capitán", "la maestra del gremio"), capitalized only in the NPC
  display name ("Capitán Rana") -- a label convention, not a prose one.
  *Fairly confident, not verified.*

That split -- lowercase in prose, capital at the head of a label -- is what
this project already has after pass 4: an Npc name almost always carries its
title as the first word ("Duque Vedam Dren", "Cacique Abelmawia"), which
sentence case leaves capitalized for free. No Npc name has to change.

## 3. Special cases

- **Ordenanza / Ordenanzas** (338 hits, 262 records). A member noun of the
  Temple order, structurally identical to `legionario` and `armiger`
  (legionario is already 2 lowercase to 25 capitalized here). The homonyms
  ("ordenanza" = an orderly, a by-law) never occur in this corpus, and every
  hit is disambiguated by the masculine article on a feminine-looking noun
  ("los Ordenanzas"); the risk is theoretical. **Recommend lowercase**, which
  only carries out the "Ordenanza" AMBIGUOUS row DECISIONS 30 already
  resolved to lowercase "following the ranks".
- **Adalid** (739 hits, 426 records). A unique office (Hortator), never a
  surname; but so are "el papa" and "el emperador", and the English writes
  "the Hortator" with a definite article 120 times, i.e. as a common noun.
  **Recommend lowercase** ("el adalid", "adalid Hlaalu", "Sí, adalid").
  Note the topic ids `Adalid`, `Adalid Hlaalu/Redoran/Telvanni` and the
  literal in `Script:MoonAndStar` move with it.
- **Nerevarine** (991 hits, 648 records). Not a Spanish common noun, no
  Spanish reading, already a Faction name and already protected in
  `layers/core/tables/proper-nouns.tsv`. **Recommend keep the capital.**
- **Encarnado** (155 hits, 119 records). English "the Incarnate" is
  capitalized 127 times, and lowercase "encarnado" is a live adjective (red,
  flesh-coloured), so "el encarnado" reads as "the red one". **Recommend
  keep**, as an epithet beside Nerevarine. The case I am least sure of.
- **Sabia / Mujer Sabia** (20 hits). "Mujer Sabia" renders the ashlander Wise
  Woman, a defined office; bare "sabia" is an adjective, so "la sabia
  Manirai" reads as "wise Manirai", not as her title. **Recommend protecting
  "Mujer(es) Sabia(s)" as a phrase** and lowercasing bare Sabia/Sabio
  elsewhere ("el sabio Erur-Dan").
- **Lord / Lady** (875 hits, 468 records). English loans the project keeps:
  DECISIONS 22 fixes "Señor Daedra" / "Príncipe Daedra", glossary line 138
  keeps "Lord" in Telvanni usage ("Lord Mago"). An English word in Spanish
  prose has no Spanish lowercase form. **Recommend keep**, before a name
  ("Lord Vanech") and in "Malla del Lord"; likewise the kept English
  "Armiger", with **"Boyante(s) Armiger" protected as a phrase** (Boyante
  precedes Armiger in 99 of its 101 hits).
- **San / Santa** -- settled by DECISIONS 30, keeps the capital. Untouched.
- **Deity and Tribunal titles** -- "la Señora de la Misericordia", "la Madre,
  el Lord y el Mago" (BookSkill_Block1) are god names, not ranks: **protect
  them as phrases**, not as bare words.
- **"el Emperador" in absolute use** (614 hits, 550 after an article). RAE
  tolerates the capital and Oblivion ES uses it, but the same tolerance drags
  "el Rey", "el Duque" and "el Adalid" along and the rule stops being
  mechanical. **Recommend lowercase**, "emperador Magnus" included.
- **Su Majestad / Su Alteza / Su Excelencia / Su Señoría** (51 hits).
  Fossilized treatment formulas; RAE keeps them capitalized. **Keep.**
- **`%PCRank`, `%NextPCRank`, `%Faction`, `%Class`** -- engine placeholders,
  never touched. The run skips any `%` token and must not lowercase a word
  the engine will fill from a rank_name.

## 4. Recommended rule

Paste into GUIDELINES.md, under "Names", after the demonym bullet:

> Ranks, offices, posts and member nouns are common nouns and go lower case
> in prose as well as in names, including before a personal name and in the
> vocative: "el adalid", "los ordenanzas del Templo", "el maestro Aryon",
> "la desaparición del capitán Carius", "el emperador Magnus", "Sí, capitán."
> This covers every faction rank name, every class name and the civil and
> military titles (rey, reina, duque, príncipe, emperador, general, señor,
> señora). The capital survives in four places only: the first word of a
> sentence; a word kept in English (Lord, Lady, Armiger); a fixed treatment
> formula (Su Majestad, Su Alteza, Su Excelencia, Su Señoría); and a phrase
> in `layers/core/tables/proper-nouns.tsv`, which protects organization names
> ("Gremio de Magos", "Guardia Real", "Boyante Armiger"), god names and
> epithets ("Señora de la Misericordia", "Príncipe Daedra"), the office
> phrase "Mujer Sabia", and the epithets Nerevarine and Encarnado. San and
> Santa keep their capital by DECISIONS 30. An Npc name that begins with its
> title keeps that capital as the first word of a label, so prose and label
> diverge on purpose: "Duque Vedam Dren" over his head, "el duque Vedam
> Dren" in what people say about him.

**Words the mechanical run lowercases** (every gender and number form; the
seed list -- all faction rank names and class names plus the civil titles --
minus the exceptions below): acólito, adalid, adepto, adivino, agente,
alcalde, alquimista, apóstol, aprendiz, archimago, asesino, bandido,
bandolero, bardo, barón, boyante (outside "Boyante Armiger"), bravucón,
brujo/bruja, cabecilla, caballero, cacique, campeón, canciller, capataz,
capitán, centinela, centurión, cerebro, chamán, clérigo, comandante, concejal,
conde, conjurador, consejero, defensor, discípulo, duque, duquesa, embajador,
emperador, emperatriz, escudero, esclavo, espadachín, espía, evocador,
explorador, general, gobernador, guardia, guardián, guerrero, guía, gulakhan,
hechicero, hermano/hermana, herrero, iniciado, inquisidor, invocador, ladrón,
lancero, legionario, maestro/maestra, mago/maga, magistrado, mariscal, matón,
mercader, monje, novicio, oficial, oráculo, ordenanza, paladín, pariente,
patriarca, patrón, peregrino, prefecto, primado, primo, príncipe, princesa,
profeta/profetisa, protector, ratero, recluta, redentor, regente, rey, reina,
sabio/sabia, sacerdote/sacerdotisa, salvador, secuaz, seglar, señor, señora,
simpatizante, sirviente, soldado, taumaturgo, verdugo, vidente, vigía,
visionario, vocal -- plus the never-capitalized tail listed in section 1,
harmless to include for completeness.

**Exceptions (untouched):** the first word of any sentence; Nerevarine;
Encarnado/Encarnada; San/Santa/Santo; Lord/Lady/Lords; Armiger/Armigers;
Su Majestad / Su Alteza / Su Excelencia / Su Señoría; anything inside a phrase
in `layers/core/tables/proper-nouns.tsv`, adding these rows before the run: "Boyante(s)
Armiger", "Mujer(es) Sabia(s)", "Señora de la Misericordia", "Príncipe(s)
Daedra", "Señor(es)/Señora Daedra", "Guardia Imperial" ("Guardia Real" is
already there), plus Encarnado and Nerevarine as words. Any `%` token, and
`variety-keep.txt` / `spell-nofix.txt` records, are skipped as usual.

**Estimated size of the run:** 6274 occurrences in 3124 records (1929 Book
fields, 4345 DialogueInfo text/script_text fields, 25 Script records with
quoted literals). About 1319 are the before-a-name shape, 3942 follow an
article or preposition, ~1000 are appositions and vocatives; 246 first-word
and 589 protected-phrase occurrences are excluded. A `demonyms.py` (retired, TOOLING 213)
-shaped script on the same table does it all; no judgment past the
first-word and phrase tests.

**Rejected alternative: keep the capitals as game flavor.** It loses on four
counts. (1) The corpus does not follow it -- the same word is more often
lowercase than capitalized for 14 of the commonest ranks, so "keep" means
"keep the inconsistency". (2) The English does not follow it either
(`the Ordinators` 133 vs `the ordinator` 4, `wise woman` 195 vs `Wise Woman`
77), so there is no upstream intent to preserve, and AGENTS.md says the
English settles the question. (3) Pass 4 already lowercased these words in
every item name and `rank_names` entry, so keeping prose capitals gives
"Botas del apóstol" in the inventory and "las Botas del Apóstol" in the line
that hands them to you. (4) It contradicts the demonym rule (DECISIONS 30),
decided on the same ground: common nouns are lower case.

**Topic ids that would need renaming** (through `tools/edit/rename_topic.py`,
which also fixes the `AddTopic` literals in Script records; the engine
matches topic ids case-insensitively, so nothing breaks either way -- this is
cosmetic consistency with the prose, like the 126 demonym topics DECISIONS 30
left open): Adalid, Adalid Hlaalu, Adalid Redoran, Adalid Telvanni, Adalid y
Nerevarine, deber del Adalid, elegir un Adalid, Capitán Carius, encontrar al
Capitán, Ashkhan Kaushad, Cacique Abelmawia, Ordenanzas, Ordenanzas han
fallado, controlar a los Ordenanzas, vigilada por Ordenanzas, Maestro Aryon,
Maestro Barelo, Maestro Neloth, Maestro Supremo Gothren, Maestra Dratha,
Maestra Therana, Maestro del Gremio, Maestro Mayor, Gran Maestro, Maestro se
ha ido, Mago Supremo, Vocal, Reina Madre, muerte del Rey Llethan, complot
contra el Emperador, pobre y viejo Emperador, deslealtad entre los Guardias,
Búsquedas del Oráculo, Protector de Morrowind, Aprendiz de los Espadas
("Falso Encarnado" keeps its capital).

Item-name topics whose Spanish name is already lowercase but whose id is not:
`Botas del Apóstol`, `Anillo del Brujo`, `Retorta de Gran Maestro`,
`Bastón de Mago`, `Casco de Maestro Redoran`, `Coraza del Señor`,
`Coraza de la piel del Salvador`, `Cangrejo Emperador` -- same cosmetic job,
same commit. Left alone: `Gremio de Magos*`, `Guardia Real`,
`Boyantes Armiger`, `Nerevarine*`, `San/Santa *`, `Lord Irarak`,
`Señores Daedra`, `Señora de la Misericordia`, `Malla del Lord`.
