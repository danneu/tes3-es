# Calques and unnatural prose in BOOKS: pass 6 inventory

Read-only survey of the 635 `Book` records' `text` field, done on 2026-09-04
for the ROADMAP pass 6 items "Inventory of calques and English word order" and
"Books". Nothing under `src/` was touched.

Method: the English and Spanish of every book come from `tmp/aligned.tsv`
(635 name rows and 635 text rows, all matched by id, none missing). Machine
counts were taken with Python over the whole corpus; a stratified sample of 46
books was then read in full or in long excerpt against the English --
sermons and scripture, novels and short stories, letters and notes, manuals,
recipes and skill books, histories and treatises, verse and song, Tribunal and
Bloodmoon books, contracts and very short notes. The sample list is at the end.

Every count below is "occurrences / records" out of 635. The regexes are in
`scratch/20260904-calques-books.tsv`, one row per searchable pattern, in the
same word-edge convention as `variety-lexicon.tsv`. None of them is safe to
apply mechanically: they are hunting patterns, and each hit needs the English.

Two things to keep in mind while reading the numbers. First, the Bloodmoon and
Tribunal books are a visibly different and more neutral translation than the
Morrowind ones: nearly every count below concentrates in the 574 Morrowind
records. Second, pass 5 already migrated the whole corpus for variety, so what
is left is not vosotros and "coger" but sentence shape.

---

## 1. Searchable patterns

### 1.1 The three most damaging

**A. English quotation typography throughout the fiction.**
`2672 / 150` sentence marks parked inside the closing quote (`,”` `.”`), and
`1166 / 102` speech tags hung straight off the closing quote with no comma and
no raya. Every novel, short story and skill-book tale in the corpus is
punctuated like an English paperback. This is the single most visible
anglicism: it is on nearly every page of the long books.

- `bookskill_block3` -- EN `“I best not tell anyone that I managed to hold onto
  my notes,” whispered the poet Gryf Mallon.` / ES `“Mejor no contar a nadie
  que he logrado salvar las notas,” susurró el poeta Gryf Mallon.` /
  natural: `--Mejor no le cuento a nadie que logré salvar mis notas
  --susurró el poeta Gryf Mallon.`
- `bookskill_armorer1` -- EN `“I know a very clever armorer,” said Katariah,`
  / ES `“Conozco un armero muy bueno,” dijo Katariah,` / natural:
  `--Conozco a un armero muy bueno --dijo Katariah--,`
- `bookskill_conjuration3` -- EN `“Where are we?” he hissed.` / ES
  `“¿Dónde estamos?” siseó.` / natural: `--¿Dónde estamos? --siseó.`
- `bookskill_security1` -- EN `“This is the test for my advanced students,” he
  laughed behind the door.` / ES `“Esta es la prueba para mis estudiantes
  aventajados,” rió él detrás de la puerta.` / natural: `--Esta es la prueba
  de mis alumnos aventajados --rió al otro lado de la puerta.`

Rule: Spanish narrative dialogue takes the raya (`--` in this corpus's ASCII,
or a real em dash if the owner allows one), the speech tag goes after the raya
in lower case, and no sentence punctuation ever sits inside a quotation mark.
If the owner prefers to keep quotation marks, then at minimum the comma or
period moves outside and the tag gets its own comma. **This is one convention
decision that rewrites about 150 records; it should be settled before the
books batches start.** Related: 96 records use curly `“ ”`, 68 use straight
`"`, and 25 use both inside one record -- the glyph is inconsistent
corpus-wide (English is the same way, 123 curly / 614 straight, so the
upstream simply copied it).

**B. Adjective before the noun, English order.**
`647 / 222` on a closed adjective list, about `1050 / 268` on a wider one, plus
`311 / 157` where two adjectives are stacked before the noun straight out of an
English comma list. It reads translated on every line.

- `bookskill_armorer1` -- EN `The sodden swampland and the sweltering
  climate` / ES `La empapada tierra pantanosa y el sofocante clima` /
  natural: `La tierra pantanosa y empapada, y el clima sofocante`
- `bookskill_armorer1` -- EN `Minglumire gave a short, barking laugh` / ES
  `Minglumire pegó una corta y estruendosa risotada` / natural: `Minglumire
  soltó una risotada corta y seca`
- `bookskill_illusion4` -- EN `our hostess was reputed to be young, rich,
  unmarried orphan from Hammerfell` / ES `se suponía que nuestra anfitriona era
  una joven, rica y soltera huérfana de Hammerfell` / natural: `...era una
  huérfana de Hammerfell, joven, rica y soltera`
- `bk_words_of_the_wind` -- EN `In your cold, wild Wastes` / ES `En tus fríos,
  agrestes Desechos` / natural: `En tus yermos fríos y salvajes`
- `bk_corpsepreperation1_c` -- EN `As would be expected from such a backwards
  people` / ES `Como podía esperarse de tan atrasadas gentes` / natural:
  `Como cabe esperar de un pueblo tan atrasado`

Rule: the descriptive adjective goes after the noun. Front it only for a fixed
phrase (`gran casa`, `buena suerte`) or a deliberately evaluative reading, and
never front two of them.

**C. The dialogue and narration are full of meaning errors, not just calques.**
Not regex-findable, but it is the most damaging thing in the corpus and it
sits inside exactly the clauses a calque fix would touch. Roughly one
mistranslation per 300 words of narrative in the sample.

- `bk_cantatasofvivec` -- EN `The shattered hosts slumber in cradles of ash.`
  / ES `Los desbaratados anfitriones dormitan en cunas de cenizas.` /
  natural: `Las huestes deshechas duermen en cunas de ceniza.` ("host" read as
  anfitrión.)
- `bookskill_illusion4` -- EN `Intrigues ... were analyzed, gently mocked,
  fretted over, toasted, dismissed` / ES `Eran analizadas intrigas ..., con
  mofa, criticadas, torradas, desechadas` / natural: `Se analizaban las
  intrigas ..., se las tomaba a broma, se brindaba por ellas, se las
  descartaba` ("toasted" read as tostar.)
- `bk_ashland_hymns` -- EN `Weal and woe, wish and real,` / ES `Contusión y
  tristeza, anhelo y realidad,` / natural: `Dicha y desdicha, deseo y verdad,`
  ("weal" read as the welt.)
- `bk_redorancookingsecrets` -- EN `When the kwama egg is fully cooked and the
  scuttle has melted` / ES `Cuando el huevo de kwama esté totalmente cocinado y
  la banasta se haya derretido` / natural: `... y el scuttle se haya derretido`
  ("scuttle" the food read as the coal scuttle, in a record that spells it
  `scuttle` three lines above.)
- `bk_dispelrecipe_tgca` -- EN `Add pearl dust and remove from heat.` / ES
  `Añade el polvo de perla y agita mientras se calienta.` / natural:
  `Añade el polvo de perla y retira del fuego.` (Reversed instruction.)
- `bk_consolationsofprayer` -- EN `What benefits may be gained shall be listed
  herein for the edification of the worshipper` / ES `¿Qué beneficios posibles
  pueden ser enumerados en este punto para el afianzamiento de los creyentes?`
  / natural: `Aquí se enumeran los beneficios que pueden obtenerse, para
  edificación del fiel.` (A statement turned into a question.)

Rule: GUIDELINES "No calques" already says a meaning error is never out of
scope. For books that has to be stated as a positive instruction, because the
error rate is high enough that a writer told to "fix the calque" will leave
half the record wrong: **a books batch reads the English of the whole record,
not only the flagged sentences.**

### 1.2 The rest, by count

| # | Pattern | Count | Rule |
|---|---|---|---|
| 1 | `caps_common_noun` -- common noun capitalized because English capitalizes it, mid-sentence | 2287 / 331 (high FP) | lower case unless the phrase is in `scratch/20260904-proper-nouns.tsv` |
| 2 | `punct_in_quote` (A above) | 2672 / 150 | see A |
| 3 | `speech_tag_after_quote` (A above) | 1166 / 102 | see A |
| 4 | `adj_before_noun` (B above) | 647 / 222 | see B |
| 5 | `subject_pronoun` -- English subject pronoun kept | 861 / 203, plus 58 line-initial | drop it unless it contrasts |
| 6 | `passive_ser` -- ser + participle | 852 / 281 | active voice, or impersonal `se` |
| 7 | `solo_accent` -- `sólo` with the pre-2010 accent | 535 / 224 | `solo`; same class as the `ésto/éso/éste` sweep already done |
| 8 | `poss_body` -- English possessive before a body part | 459 / 144 (about half FP) | article plus clitic: `abrió los ojos`, `se llevó la mano` |
| 9 | `gerund_sentence_initial` | 419 / 185 | subordinate clause or a finite verb |
| 10 | `estar_gerundio` | 403 / 151 | simple present or imperfect where English merely used be+-ing |
| 11 | `punct_double_hyphen` -- `--` for the em dash | 325 / 105 | comma, colon, parentheses, or a real raya (see A) |
| 12 | `adj_stack_before_noun` | 311 / 157 | recast with the noun first |
| 13 | `a_traves_de` | 180 / 101 | por, mediante, entre |
| 14 | `noun_gerund` -- -ing participle modifying a noun | 162 / 97 | relative clause |
| 15 | `false_friends_group` -- cuestión, ignorar, sofisticado, dramático, severo, remarcable, consistente, audiencia, librería, confrontación, provisiones | 126 / 89 | see the TSV row; every word has a correct sense too |
| 16 | `discourse_tics` -- por supuesto, de hecho, una vez más, más y más, no importa lo | 214 / 120 | over-frequency, not error; compare against the English |
| 17 | `era_suffix` -- `426 3E` where the English writes `3E 426` | 94 / 45 | pick one form; consistent today, so a convention question |
| 18 | `usted_in_books` | 90 / 41 | DECISIONS 42; most hits are legitimate, `bk_custom_armor` is a real bug (usted to the player) |
| 19 | `woe_upon` -- `DOLOR SOBRE TI` for "Woe upon you" | 81 records, all identical | `¡AY DE TI!`; one decision fixes 81 scroll records |
| 20 | `ff_asumir` | 30 / 25 | suponer, dar por hecho |
| 21 | `sacudir_la_cabeza` -- "shook his head" | 27 / 19 | `negó con la cabeza` |
| 22 | `queismo` -- `se dieron cuenta que` | 24 / 20 (44 / 36 looser) | `darse cuenta DE que` |
| 23 | `delante_tuyo` -- adverb + possessive | 20 / 16 | `delante de ti` |
| 24 | `ff_soportar/remover/introducir` | 18 / 18 | apoyar; quitar; presentar |
| 25 | `ff_realizar` | 17 / 15 | darse cuenta de; hacer, pagar |
| 26 | `ff_actualmente` | 13 / 12 | `en realidad` when the English is "actually" |
| 27 | `letter_open_comma` -- `Estimado X,` | 11 / 11 | Spanish salutation takes a colon |
| 28 | `letter_close_calque` -- `Sinceramente,` / `Tuyo,` | 5 / 5 | `Atentamente,` / `Un cordial saludo,` / `Con cariño,` |
| 29 | `missing_inverted_marks` | 2 `?`, 24 `!` in 6 records | add `¿` `¡`; pass 1 got nearly all of them |
| 30 | `thousand_comma` -- `10,000` | 2 / 2 | `10.000` (the corpus's other form) |

Punctuation checks that came back clean, worth recording so nobody re-runs
them: no em/en dash characters at all (0), no `…` character (0), no curly
apostrophes outside the English-mirrored quote glyphs, no English ordinals, no
capitalized month or weekday names (1 hit, `Domingo`), no `\n` without `\r`
(0). Capital after a colon looked bad at 285 / 59 but is almost entirely play
scripts (`ANARA: Buenas noches...`) and label lists; not worth a pattern.
Double spaces after a period are 7063 / 184, mirrored from the English; leave
them.

### 1.3 Markup: what a rewrite must not disturb

`17230` `<BR>` (624 records), `999` `<DIV ...>` (603), `635` `<FONT ...>` (609),
`138` closing `</FONT>`/`</DIV>` (136), `66` `<P>` (12, the scroll records),
`42` `<IMG SRC=...>` (31), `16639` `\r\n` (497 records; every book line ends
`\r\n`, there is not one bare `\n` in the corpus). Ten records have whitespace
before a closing tag.

Seven records are markup or blank only and must not be "translated":
`bk_bm_stonemap`, `bk_divinemetaphysics`, `bk_eggoftime`,
`bk_secretsdwemeranimunculi`, `sc_paper plain`, `sc_paper_plain_01_canodia`,
`text_paper_roll_01`. Three more have an empty `text` in both languages.
One markup slip found: `bk_secretsdwemeranimunculi` lowercased the filename
inside `<IMG SRC="Secret_Of_dwemer1.tga">` where the English has
`Secret_Of_Dwemer1.tga`; on a case-sensitive filesystem that is a broken image.

A batch dry-run for books should assert that the multiset of tags and of
`\r\n` is unchanged, and that `%PCName`-style placeholders survive.

---

## 2. Reader-only patterns

These need the English and the whole record; no regex finds them.

**2.1 Register: a sermon that mixes tú and vosotros in one breath.**
The 36 Lessons and the Temple books are in `variety-keep.txt` for the archaic
register, but several of them switch person mid-record.
`bk_saryonissermons` opens `Escuchad, creyentes, las palabras de Vivec` and
three lines later is on tú: `Forja una vivaz Fe`, `Graba en tu ojo`,
`Gracias por tu valor`. The English is uniformly `thy`/`your`. Sampled rate:
3 of the 6 sermon/scripture records read had a person switch.
Rule: one grammatical person per sermon; the archaic register means vos or
vosotros throughout, not alternating with tú.

**2.2 Register: an imperative list rendered as bare infinitives.**
`bk_arkaytheenemy` turns the god's commands into an instruction manual:
EN `To the Scholars: Humiliate the priests of Arkay. Reveal the primitive
burial customs...` / ES `A los Eruditos: Humillarse ante los sacerdotes de
Arkay. Revelar las primitivas costumbres...` -- which also reverses the sense
(humillarse = humble yourselves). Natural: `A los eruditos: humillad a los
sacerdotes de Arkay. Revelad...`. Conversely the recipes and alchemy manuals
(`bk_redorancookingsecrets`, `bk_alchemistsformulary`) correctly use the
infinitive, while `bk_dispelrecipe_tgca` and `bk_yagrum's_book` use tú
imperatives (`Machaca la perla`). Rule: a deity or officer commanding people
takes the imperative; a procedure takes the infinitive, and one book picks one.
7 records use the infinitive, 2 the tú imperative -- settle it.

**2.3 Letters open and close the English way.** 11 openings end in a comma
where Spanish uses a colon; 5 closings are calques. Beyond the punctuation:
`bk_a1_2_introtocadiusus` -- EN `My best regards and affection to you and
Pania,` / ES `Mis mejores saludos y afectuosidad hacia vos y Pania,` /
natural: `Un afectuoso saludo para ti y para Pania,` (and `vos` is wrong here
by DECISIONS 42 -- Hasphat writes to a friend). `bk_notetovalvius` -- EN
`Dear Sir,` / ES `Querido señor,` / natural: `Muy señor mío:`. The letter
corpus is about 60 records, of which 12 open with an English `Dear`.

**2.4 Verse translated as prose, rhyme and meter dropped.** Every rhyming
English poem in the sample lost its rhyme; the comic songs lost their joke too.
- `bk_istunondescosmology` ("A Less Rude Song") is an aabb comic song rendered
  as flat unrhymed lines. EN `But, pray, do not confuse Dunmer variety` / ES
  `Pero, reza, no confundas la diversidad dunmer` -- the parenthetical "pray"
  turned into the verb "reza". Natural: `Mas, te lo ruego, no confundas...`
- `sc_grandfatherfrost` / `sc_unclesweetshare`: the refrain survives but the
  couplets do not rhyme and lines are dropped (EN `Sugar warmed by the pale
  hearth light` / ES `El azúcar calentado por la luz`). These two also carry 18
  of the corpus's 24 missing `¡`.
- `bk_cantatasofvivec` and `bk_words_of_the_wind` are unrhymed in English too
  and survive better, but both carry mistranslations (see 1.1 C).
Rule: where the English rhymes, the Spanish rhymes, even at the cost of
literal fidelity; where it does not, keep the line breaks and the register.
Verse is the one place where a batch writer should be told to trade words for
form. About 20 records are verse or song.

**2.5 One name or term rendered two ways inside one book.**
- `bookskill_marksman1`: the title is `La cinta dorada de valía`, the text says
  `una cinta dorada del mérito`.
- `bk_redorancookingsecrets`: `scuttle` three times, `banasta` once.
- `bk_custom_armor`: `Coraza de Ébano` / `Hombrera de Ébano izquierda` in the
  ebony list, `Coraza de cristal` / `Hombrera de cristal izquierda` in the
  glass list, plus the typo `Casco ed Ébano`.
- `bk_indreledeed`: the seller is `Velando Omani` at the top and
  `Velanda Omani` in the signature (the English has the same slip; keep or fix
  is an owner call).
Rule: read the whole record before rewriting any of it, and make one term one
form. This is why books batch by record, never by line.

**2.6 Address between characters not yet settled (DECISIONS 42).**
`bk_realbarenziah3` still has five reverential `vos` inside a plain novel,
mixed with `Su Alteza` and third-person agreement, and one of them is
ungrammatical: `Si no es vos de utilidad para Tiber Septim`. The other
Barenziah volumes are on usted. `bk_custom_armor` addresses the player as
`Usted`, which the tú rule forbids. `bk_playscript` has one `tengáis` that the
pass-5 script skipped because the record is in `spell-nofix.txt`.

**2.7 Concessive connectives flattened.** English "While X, Y" repeatedly
became causal or temporal Spanish. `bk_corpsepreperation1_c`: EN `While the
Arts of Necromancy are only illegal in the province of Morrowind, few
citizens...` / ES `Ya que las Artes Necrománticas son ilegales sólo en la
provincia de Morrowind, pocos ciudadanos...` -- "ya que" reverses the logic;
natural `Aunque las artes nigrománticas solo son ilegales en Morrowind, pocos
ciudadanos...`. Same record, `While the Temple will investigate...` became
`Como el Templo investiga...`. Sampled rate: 4 of the 12 treatise records read
had at least one reversed connective.

**2.8 Dropped or truncated content.** `sc_elementalburstfire` keeps only its
title: 27 Spanish characters against 554 English, and the closing `</FONT>`
and `</DIV>` are gone with the body. `bk_briefhistoryempire1_oh` stops halfway
through the English (2442 chars against 5208; the Pelagius II and Antiochus
sections are missing). `bk_bm_stockcert` drops the "In Witness Whereof"
paragraph and mistranslates the financial terms (`non-assessable` ->
`no intercambiables`, `common stock` -> `masa común`, `provisions` ->
`provisiones`, `Articles of Incorporation` -> `Artículos del Incorporación`).
The two revised Thirsk histories run 21% short of the English. Rule: a books
batch should compare Spanish and English length; the corpus median ratio is
1.09, so anything under about 0.85 has lost text. Five records are under 0.85.

**2.9 Section headings inside books still Title Case.** DECISIONS 44
sentence-cased the title, part and chapter lines but explicitly left titles
cited inside prose, and it turns out it also left interior section headings.
`bk_ancestorsandthedunmer`: `Los Fantasmas Caminan Entre Ellos`, `El Santuario
Familiar`, `El Vallado Espiritual`, `Espíritus Locos`. `bk_artifacts_tamriel`:
`La Malla de Ébano`, `El Bastón de Magnus`, `El Anillo de Phynaster` (one
heading per artifact, about 20 in that record alone). `bk_a1_4_sharnsnotes`:
`El Culto Nerevarine`, `Profecías Perdidas`. `bk_alchemistsformulary`:
`Recetas para Aventureros`. A heading-shaped scan finds 522 candidate lines in
245 records, but the false-positive rate is high (bylines, personal names,
proper nouns), so a reader must confirm each; my estimate of real hits is
150 to 250 lines.

**2.10 Book titles cited inside prose, still Title Case.** Matching the 394
multi-word Spanish book names against every book text finds 46 citations in 26
records that carry more capitals than the name does. About 20 of those are
ALL-CAPS heading lines that DECISIONS 44 keeps (`LA LENGUA COMÚN` in
`bk_alen_note` and `bk_commontongue`, `SERMONES DE SARYONI`, `GUÍA DE
VVARDENFELL`, `PROVINCIAS DE TAMRIEL`, `EL PROGRESO DE LA VERDAD`,
`LA GUERRA DEL PRIMER CONSEJO`). The rest are genuine prose citations to
lowercase:

| Book | Cited as | Should be |
|---|---|---|
| `bk_oldways` (5x) | `los Viejos Caminos` | `Los viejos caminos` |
| `bookskill_alteration2` (4x) | `el Receso del Dragón` | `El receso del dragón` |
| `bk_a1_4_sharnsnotes` | `El Extraño`, `Las Siete Maldiciones` | `El extraño`, `Las siete maldiciones` |
| `bk_vivecs_plan` | `La Guerra del Primer Consejo` | `La guerra del Primer Consejo` |
| `bk_uleni's_papers` | `Certificado de Exorcización` | `Certificado de exorcización` |
| `bk_formygodsandemperor` | `Por mis Dioses y emperador` | `Por mis dioses y emperador` |
| `bk_realnerevar` | `El Auténtico Nerevar` | `El auténtico Nerevar` |
| `bookskill_armorer5` | `Las Anticipaciones` | `Las anticipaciones` |
| `bk_alchemistsformulary` | `Respirar bajo el Agua` | `Respirar bajo el agua` |
| `bk_fellowshiptemple` | `Compensaciones de la Oración`, `Vidas de los Santos` | sentence case |
| `bk_wildelves` | `Los elfos Salvajes` | `Los elfos salvajes` |
| `bk_ashland_hymns` | `Himnos Ashland` | `Himnos ashland` |
| `bk_postingofthehunt` | `Artículo sobre la Caza` | `Artículo sobre la caza` |
| `bookskill_security3` | `Azura y la Caja` | `Azura y la caja` |
| `bk_seydaneentaxrecord` | `Registro de Impuestos` | `Registro de impuestos` |
| `bk_ilhermit_page` | `"Una Breve Historia del Imperio"` | `"Una breve historia del Imperio"` |
| `bookskill_mysticism5` | heading `Las Cartas de Charwich y Koniinge, Libro III` | sentence case; the sibling `bookskill_unarmored2` is already `Las cartas de Charwich y Koniinge, libro I` |

Plus fictional titles with no Book record, found in quotes:
`Estatuto de Gremios` (`bk_charterfg`, `bk_chartermg`), `El Mítico Aurbis`,
`Oda de Shezarr`, `El Corazón del Mundo`, `La Compensación Psijiic`
(`bk_manyfacesmissinggod`), `Cuatro Pruebas` (`bk_guylainesarchitecture`),
`Antiguo Método` (`bk_fragmentonartaeum`), `Nuevo Mundo`
(`bk_frontierconquestaccommodat`). About 30 more of these, one reader pass.

**2.11 In-fiction misspellings and dialect that must survive.**
Six books are in `spell-nofix.txt`: `BookSkill_Athletics2`,
`BookSkill_Acrobatics2`, `BookSkill_Mysticism5` (illiterate or garbled
letters), `bk_Airship_Captains_Journal`, `bk_yellowbookofriddles`, and
`bk_playscript` (the elision `sargen'` for `sargento` in dialect speech). Two
more are invented language and are in `variety-keep.txt`:
`bk_ngastakvatakvakis_c` and `_o` (Esperanto pastiche). `bk_nemindasorders` is
Atbash-ciphered English and must stay letter for letter. `bk_6thhouseravings`
is deliberate ALL-CAPS raving. Note that being in `spell-nofix.txt` also means
the scripted passes skipped these records, so they carry pass-4 and pass-5
residue (the `Las Cartas ... Libro III` heading and the `tengáis` above).

**2.12 Gender and agreement slips on characters.** `bk_poisonsong1` calls the
girl Baynarah `su primo` and `Eres tan bueno imaginando`; `bookskill_armorer1`
calls Katariah `el primer y único dunmer en gobernar`. Rule: check the
character's sex from the record before agreeing anything.

---

## 3. What reads fine already

- **Variety.** Pass 5 held: outside `variety-keep.txt` there is exactly one
  leftover 2pl verb in the whole book corpus (`bk_playscript`, `tengáis`), and
  the twelve `vos` hits are the town of Vos ten times over.
- **Inverted marks.** 2 missing `¿` and 24 missing `¡`, the latter almost all
  in two Bloodmoon songs. Pass 1 did its job.
- **Markup.** Not one bare `\n`, not one dropped `<BR>` count mismatch found by
  eye; `<IMG>` blocks match the English in 30 of the 31 records that have them.
- **Recipes and procedures.** `bk_redorancookingsecrets`,
  `bk_alchemistsformulary`, `bk_auranefrernis1-3` use the impersonal
  infinitive, which is exactly what a Spanish manual does.
- **The Bloodmoon and Tribunal books** as a group read markedly more natural
  than the Morrowind ones: `bk_thirskhistory` uses `Luego de`, `se dieron
  cuenta`, plain LatAm word order. Their problem is dropped content, not
  calques.
- **Play scripts** (`bk_playscript`, `bookskill_destruction1`,
  `bookskill_destruction3`) handle speaker labels and stage directions
  correctly; the capital after the colon is right there.
- **Journal and diary books** (`bk_beramjournal1-5`, `bk_diary_sailor`) are
  first person past and read cleanly.
- **The 36 Lessons** are stylistically consistent within each volume even
  where they are wrong; ROADMAP pass 7 already owns raising the other 15.

---

## 4. Corpus numbers

**Records per plugin** (the `Book` group in each plugin's `*_Book.json`; no id
appears in two plugins):

| Plugin | Book records |
|---|---|
| Espanol - Morrowind | 574 |
| Espanol - Bloodmoon | 36 |
| Espanol - Tribunal | 25 |
| Espanol - Correccion Quests | 0 |
| **Total** | **635** |

**Text length** (Spanish `text`, 632 records with content, 3 empty):

| Measure | Chars |
|---|---|
| min | 34 |
| p25 | 223 |
| median | 1191 |
| p75 | 4293 |
| mean | 3276 |
| max | 44670 (`bk_realbarenziah5`) |

| Threshold | Below | Above |
|---|---|---|
| 200 | 152 | 480 |
| 400 | **217** | 414 |
| 1000 | 300 | 332 |
| 2000 | 358 | 274 |
| 4000 | 464 | 168 |
| 6000 | 507 | **125** |
| 10000 | 575 | 57 |
| 20000 | 626 | 6 |

Lines per record (`\r\n`-separated): median 13, p75 36, max 328.

So: **217 very short notes under 400 characters**, **125 long books over
6000**, and 6 monsters over 20000 (the five Barenziah volumes and
`bk_varietiesoffaithintheempire`). The long tail carries the work: the 125
books over 6000 chars are 67% of the corpus's characters.

**Identical Spanish text**, which should be edited once and copied: 14 clusters
covering 109 records. The big one is the 81 scroll records that all read
`DOLOR SOBRE TI`. The rest: `sc_paper plain` / `sc_paper_plain_01_canodia` /
`text_paper_roll_01`; `sc_summonskeletalservant` / `sc_supremedomination` /
`sc_taldamsscorcher`; and eleven pairs, including `bk_aedra_tarer_unique` /
`bk_aedraanddaedra`, `bk_annotatedanuad` / `bk_childrensanuad`,
`bk_houseoftroubles_c` / `_o`, `bk_ngastakvatakvakis_c` / `_o`,
`bookskill_axe5` / `bookskill_axe5_open`.

**Multi-volume series and other groups to batch together** (33 groups, 213
records):

| n | Series | Ids |
|---|---|---|
| 37 | 36 Lessons of Vivec | `bookskill_alchemy4/5`, `alteration4`, `armorer3/4/5`, `athletics3/4/5`, `axe4/5`, `axe5_open`, `block4/5`, `blunt weapon4/5`, `enchant4`, `heavy armor5`, `light armor4/5`, `long blade3/4/5`, `medium armor4/5`, `mysticism3/4`, `short blade4/5`, `sneak5`, `spear3/4/5`, `speechcraft5`, `unarmored3/4/5` |
| 16 | Honorable Writ of Execution | `writ_baladas`, `belvayn`, `bemis`, `bero`, `brilnosu`, `galasa`, `guril`, `mavon`, `navil`, `oran`, `sadus`, `saren`, `therana`, `varro`, `vendu`, `yasalmibaal` |
| 8 | The Wolf Queen I-VIII | `bookskill_enchant2`, `hand to hand2`, `illusion1`, `mercantile2`, `security2`, `sneak1`, `speechcraft2`, `speechcraft4` |
| 7 | Poison Song I-VII | `bk_poisonsong1` .. `7` |
| 7 | Old Dwemer Book | `book_dwe_boom00`, `cogs00`, `mach00`, `metal_fab00`, `pipe00`, `power_con00`, `water00` |
| 7 | A Dance in Fire ch. 1-7 | `bookskill_acrobatics2/3`, `athletics2`, `block3`, `marksman2`, `mercantile4/5` |
| 6 | Mystery of Talara 1-4 | `bookskill_acrobatics5`, `destruction5`, `destruction5_open`, `illusion5`, `mystery5`, `restoration5` |
| 5 | The Real Barenziah I-V | `bk_realbarenziah1` .. `5` |
| 5 | Beram Journal 1-5 | `bk_beramjournal1` .. `5` |
| 4 | Brief History of the Empire 1-4 | `bk_briefhistoryempire1` .. `4` |
| 4 | Odral's History of the Empire 1-4 | `bk_briefhistoryempire1_oh` .. `4_oh` |
| 4 | Corpse Preparation I-III | `bk_corpsepreperation1_c`, `1_o`, `2_c`, `3_c` |
| 4 | Charwich-Koniinge Letters I-IV | `bookskill_hand to hand3/4`, `mysticism5`, `unarmored2` |
| 3 | Biography of Barenziah I-III | `bk_biographybarenziah1/2/3` |
| 3 | Feyfolken I-III | `bookskill_conjuration1/2`, `enchant1` |
| 3 | Aurane Frernis' Recipes | `bk_auranefrernis1/2/3` |
| 3 | Royal Writ of Execution | `writ_alen`, `writ_berano`, `writ_hloggar` |
| 3 | Thirsk, a History (+ 2 revised) | `bk_thirskhistory`, `bk_thirskhistory_revised_f`, `_revised_m` |
| 2 each | The Annotated Anuad; Hanin's Wake; No-h's Picture Book of Wood; Custom Fur Armor; The House of Troubles; Letter From Llaalam Dredil; N'Gasta! Kvata! Kvakis!; Invoice; The Horror of Castle Xyr (`bk_playscript` / `bookskill_destruction1`); Vampires of Vvardenfell; The Black Arrow; Palla; Bone; Scroll of the Hidden Killer; Bloody Note; paper | |

Two more groupings a batcher wants: the **2920 calendar** (12 monthly volumes:
`bookskill_conjuration3/4`, `heavy armor2`, `long blade2`, `mercantile3`,
`mysticism2`, `restoration4`, `short blade2/3`, `sneak2`, `spear2`,
`speechcraft3`; note `2920, FrostFall` is rendered `2920, Deshielo`, a thaw,
where Frostfall is the fall of frost) and the
**~81 scroll incantations** (`sc_*`) that share one text.

**Excluded by `variety-keep.txt`**: 47 Book records, meaning the scripted
variety passes never touched them and pass 6 must read them by hand. They are
the 22 volumes of the 36 Lessons plus `BookSkill_Athletics1`,
`BookSkill_Sneak3`; the Temple and Daedric scripture (`bk_saryonissermons`,
`bk_saryonisermonsmanuscript`, `bk_HomiliesOfBlessedAlmalexia`,
`bk_BlasphemousRevenants`, `bk_DoorsOfTheSpirit`, `bk_ArkayTheEnemy`,
`bk_SpiritOfTheDaedra`, `bk_BookDawnAndDusk`, `bk_manyfacesmissinggod`,
`bk_ArcanaRestored`, `bk_redbookofriddles`, `bk_LegendaryScourge`,
`bk_hanginggardenswasten`, `bk_fivesongsofkingwulfharth`, `bk_BM_Aevar`);
Dagoth and Vivec's own writing (`bk_a2_2_dagoth_message`, `bk_vivec_murders`,
`bk_vivec_no_murder`, `bk_vivecs_plan`); and four one-offs
(`bk_RealBarenziah1` for the quoted blessing,
`sc_FiercelyRoastThyEnemy_unique`, `bk_NGastaKvataKvakis_c` and `_o`).
Six more are excluded from scripted spelling fixes by `spell-nofix.txt`
(section 2.11).

---

## 5. What the owner has to decide

1. **Dialogue typography.** Raya (`--`) with the speech tag after it, or keep
   the quotation marks and just move the punctuation outside? This settles
   about 150 records and has to be decided before any books batch is written.
   Recommendation: raya, because it is what a Spanish novel does and because
   the corpus already carries `--` from the English, so the glyph is available;
   rejected: keeping `“...,” dijo X`, which is legible but reads as a
   translation on every page.
2. **Quote glyph.** 96 records use `“ ”`, 68 use `"`, 25 use both. If the raya
   wins, this mostly disappears; if not, pick one glyph.
3. **`sólo` -> `solo`.** 535 occurrences in 224 records, purely mechanical, the
   same class of fix as the `ésto/éso/éste` sweep already done (ROADMAP pass 6).
   Recommendation: do it as its own scripted commit before the books batches,
   not inside them.
4. **`DOLOR SOBRE TI` -> `¡AY DE TI!`** across 81 identical scroll records: one
   decision, one scripted commit.
5. **Era format.** `426 3E` (94 occurrences, 45 records, consistent) against
   the English `3E 426`. Recommendation: leave it; it reads naturally in
   Spanish and changing it buys nothing.
6. **Interior section headings** (2.9): DECISIONS 44 covered title, part and
   chapter lines only. Extend it to section headings inside the text, or leave
   them Title Case? Recommendation: extend, for the same reason as 44 -- but by
   hand, because the heading detector's false-positive rate is high.
7. **`bk_briefhistoryempire1_oh` and `sc_elementalburstfire`** have lost half
   and nearly all of their English respectively. Restoring them is translation
   work, not a prose fix: does it belong in the books pass or in a correctness
   follow-up?
8. **Verse** (2.4): is a books batch allowed to trade literal fidelity for
   rhyme and meter? Recommendation: yes, and say so in the brief, otherwise a
   writer will produce another set of flat lines.
9. **`bk_realbarenziah3`'s five `vos`** and `bk_custom_armor`'s `Usted` to the
   player are DECISIONS 42 violations that can be fixed now or inside the
   batch.

---

## 6. The sample read

Sermons and scripture: `bk_saryonissermons`, `bk_arkaytheenemy`,
`bk_consolationsofprayer`, `bk_a2_1_sevenvisions`, `bk_bm_aevar` (excerpt),
`bk_ancestorsandthedunmer`.
Novels and short stories: `bookskill_block3`, `bookskill_armorer1`,
`bookskill_security1`, `bookskill_marksman1`, `bookskill_illusion4`,
`bookskill_conjuration3`, `bookskill_security2`, `bk_poisonsong1`,
`bk_realbarenziah3` (targeted), `bookskill_destruction3` (excerpt).
Letters and notes: `bk_a1_2_introtocadiusus`, `bk_letterfromgadayn`,
`bk_notefromirgola`, `bk_notetovalvius`, `bk_notefromnelos`, `bk_alen_note`,
`sc_rumornote_bm`, `bk_letterfromjzhirr`, `bk_letterfromllaalam2`, `sc_erna`.
Manuals, recipes, skill books: `bk_corpsepreperation1_c`,
`bk_redorancookingsecrets`, `bk_dispelrecipe_tgca`, `bk_alchemistsformulary`
(headings).
Histories, treatises, legal: `bk_thirskhistory`, `bk_briefhistoryempire1_oh`,
`bk_hospitality_papers`, `bk_contract_ralen`, `bk_indreledeed`,
`bk_bm_stockcert`, `bk_fortpelagiadprisonerlog`, `writ_oran`,
`bk_artifacts_tamriel` (headings).
Verse and song: `bk_ashland_hymns`, `bk_words_of_the_wind`,
`bk_cantatasofvivec`, `bk_istunondescosmology`, `sc_grandfatherfrost`,
`sc_cureblight_ranged`.
Tribunal and Bloodmoon: `bk_thirskhistory`, `bk_bm_stockcert`,
`bk_bm_stonemap`, `bk_custom_armor`, `sc_rumornote_bm`.
Very short notes and markup-only: `sc_greyweakness`, `sc_blackmind`,
`sc_mindfeeder`, `bk_ilhermit_page`, `bk_nemindasorders`,
`bk_secretsdwemeranimunculi`, `bk_eggoftime`, `sc_elementalburstfire`,
`bk_6thhouseravings`.
