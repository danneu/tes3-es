# Inventory of calques and English word order in DIALOGUE (ROADMAP pass 6)

Read-only survey. Nothing under `src/` was touched.

## Method

- Corpus: the 31813 `DialogueInfo` rows of `tmp/aligned.tsv` (every dialogue
  record that has aligned English). Plugin was attached per record by scanning
  the `*_Dialogue/` directories: Morrowind 22566, Tribunal 3854, Bloodmoon
  3550, Correccion Quests 882+395, shared/twinned records the rest.
- Counts are over the whole dialogue corpus. `occ` is match occurrences, `recs`
  is records containing at least one match. Where a pattern is not searchable
  the rate comes from a read sample.
- Read sample: 330 aligned pairs drawn across strata (60 Morrowind greetings /
  Hello / Idle, 60 journal-quest lines, 60 Morrowind topics, 55 Tribunal, 55
  Bloodmoon, 40 persuasion / Attack / Service Refusal), plus roughly 300 more
  pairs read while checking the hits of the searches below. Total read: about
  650 lines.
- Regex convention matches `variety-lexicon.tsv`: word edges written
  `(?<![^\W\d_])` and `(?![^\W\d_])`, matched case-insensitively with `re.M`.
  `\\n` in a pattern is the literal escape the TSV uses for a newline, since
  `align.py` escapes newlines in the text column.

Data note: a handful of `tmp/aligned.tsv` rows carry an unescaped tab or
newline inside `text` and bleed into the next row (for example the Tribunal
record `8086198031651720636`). It affected fewer than ten rows and no count
above depends on them, but a script that consumes the file should be tolerant.

---

# Part 1. Searchable patterns

One row per pattern in `20260904-calques-dialogue.tsv`. Counts in this section
are the ones the writer's brief should quote.

## S1. English agent passive kept (`ser` + participle + `por`)

`occ=244 recs=243`. Wider form (any `ser` + participle, agentless included)
`occ=1297 recs=1211`, of which 1053 occurrences in 989 records name no agent,
and `serás/será` + participle alone is `occ=91 recs=91`.
Spanish prefers an active clause or `se`.

Regex: `(?<![^\W\d_])(?:fue|fueron|fui|fuiste|es|son|ser[áa]|ser[áa]n|ha sido|han sido|era|eran)\s+(?:\w+mente\s+)?\w+(?:ad[oa]s?|id[oa]s?)(?![^\W\d_])\s+por(?![^\W\d_])`

| id | English | current Spanish | natural |
| --- | --- | --- | --- |
| 7590169412547214474 (Punta Khartag) | And it was carved by some orc! | Y fue tallada por unos orcos! | ¡Y la talló un orco! |
| 23353264531065918250 (MV_CultistVictim) | his wife was kidnapped by cultists | su esposa fue raptada por cultistas | unos cultistas se llevaron a su esposa |
| 1960872102933012201 (TR_SothaSil) | The god's body has been ravaged by powerful forces. | El cuerpo del dios ha sido saqueado por poderosas fuerzas. | Fuerzas poderosas destrozaron el cuerpo del dios. |
| 127472892159423017 (Discurso Locuaz sanguíneo) | You will be blessed by Mephala's skill. | Serás bendecido con la habilidad de Mephala. | Mephala te bendecirá con su destreza. |
| 12229315522331121909 (MT_WritBrilnosu) | The execution was reported as a crime. | La ejecución fue declarada un crimen. | Denunciaron la ejecución como un crimen. |

Rule: turn the agent into the subject. When the English has no agent, use `se`
(`se denunció`, `se creó`) or an impersonal third plural (`lo mataron`). Keep
`ser` + participle only where the state, not the event, is the point
(`está prohibido`, `fue nombrado adalid` in a formal proclamation).

## S2. `estar` + gerund for an English present or a habit

`occ=1455 recs=1364` (4.3% of dialogue records). English progressive is not a
reason to use the Spanish progressive: Spanish uses the simple present for
habits, states and the question "are you looking for...?".

Regex: `(?<![^\W\d_])(?:estoy|est[áa]s|est[áa]|estamos|est[áa]n|estaba|estabas|estaban)\s+\w+(?:ando|iendo)(?![^\W\d_])`

| id | English | current Spanish | natural |
| --- | --- | --- | --- |
| 106028073320894389 (Greeting 9) | What are you looking for in Molag Mar? | ¿Qué estás buscando en Molag Mar? | ¿Qué buscas en Molag Mar? |
| 3470243601364710022 (pequeño consejo) | If you're thinking of trying to serve House Telvanni | Si estás pensando servir a la Casa Telvanni | Si piensas servir a la Casa Telvanni |
| 25032213412473545 (Marena Gilnith) | Are you trying to be funny? | ¿Estás intentando dar gracia? | ¿Te haces el gracioso? |
| 433412842268101273 (adalid Redoran) | I don't know why you're walking the streets free. | No sé por qué estás caminando por las calles libre. | No sé por qué andas libre por las calles. |
| 8339251032862721921 (Hello) | You're joking, right? | ¿Estás bromeando, verdad? | ¿Bromeas, verdad? |

Rule: default to the simple present. Keep `estar` + gerund only for an action
genuinely in progress right now and contrasted with something else
(`ahora mismo estoy trabajando`). `andar` / `seguir` + gerund is often the
better rendering of a durative.

## S3. Redundant subject pronouns

`occ=1825 recs=1670` (5.2%) for the explicit-pronoun forms
(`Yo`, `Nosotros`, `Ustedes`, `Ellos`, `Ellas` before a verb; `él`/`ella`
before a finite verb). Spanish drops the subject unless it is contrastive or
emphatic.

Regex: `(?<![^\W\d_])(?:Yo|Nosotros|Nosotras|Ustedes|Ellos|Ellas)\s+\w+` and
`(?<![^\W\d_])(?:Él|él|Ella|ella)\s+(?:es|era|est[áa]|fue|dijo|dice|tiene|ten[íi]a|puede|quiere|no)(?![^\W\d_])`

| id | English | current Spanish | natural |
| --- | --- | --- | --- |
| 1009816624940419026 (entregar a este esclavo) | He knows you're responsible. | Él sabe que tú eres el responsable. | Sabe que el responsable eres tú. |
| 2734131280317383911 (FG_Nchurdamz) | She seeks a "great beast" | Ella busca una "gran bestia" | Busca una "gran bestia" |
| 126783036830731334 (Town_Ald_Tiras) | and he paid me 25 drakes | y él me pagó 25 draques | y me pagó 25 draques |
| 718620172143564504 (bailar) | And we're just guests | Y nosotros somos simples invitados | Y nosotros no somos más que invitados (contrastive: keep) |
| 306653782154726669 (Engar Melena-Helada) | I am Engar Ice-Mane, warrior of the Skaal. | Yo soy Engar Melena-Helada, guerrero de los skaal. | Soy Engar Melena-Helada, guerrero de los skaal. |

Rule: delete the pronoun unless the line contrasts subjects (`yo no fui, fue
él`), answers "who?", or leans on the pronoun for emphasis. `Yo soy X` in a
self-introduction is always `Soy X`.

## S4. Missing inverted question and exclamation marks

Missing `¿`: `occ=121 recs=104`. Missing `¡`: `occ=126 recs=107`. GUIDELINES
"Text" already requires them, so these are outright bugs, not judgment calls.

Regex: `(?:^|\\n|(?<=[.!?]) )\s*(?![¿¡])[^.!?¡¿\n]{2,120}\?` and the same with
`!`.

| id | English | current Spanish | natural |
| --- | --- | --- | --- |
| 2767252842602931016 (Greeting 1, Tribunal) | Oh, my, what's going on? | Oh, qué está pasando? | Oh, ¿qué está pasando? |
| 325701801178181719 (Greeting 1, Bloodmoon) | You seek knowledge of the Stalhrim, yes? | ¿Buscas información sobre los Stalhrim, no? | correct already; other clause in the record opens without `¿` |
| 302631425188925509 (Hello, Bloodmoon) | So it's back to the workshop in the snow! | Así que ha vuelto al almacén de la nieve! | ¡Así que de vuelta al taller en la nieve! |
| 556564682548813776 (Greeting 9) | Are you new to Ald'ruhn? | ¿Eres nuevo en Ald'ruhn? estaría encantado... | ...en Ald'ruhn? Estaría encantado... (also a capital after `?`) |

Rule: every interrogative and exclamative clause opens its own mark, including
a second one inside the same sentence.

## S5. English punctuation carried over

- `--` used as a Spanish dash: `occ=112 recs=88`. Spanish uses `:` , `;` or a
  comma, or a real dash pair; the ASCII double hyphen is an English artifact.
- Double space between words: `occ=262 recs=256`. Nearly all are copied from
  the double-spaced Bethelda English, some from a stripped tag.
- Capital after a colon on a common word: `occ=377 recs=377`. Spanish
  lowercases after `:` unless a proper noun or a quotation follows. Almost all
  are the journal headers (`Gremio de Magos: Gema de Alma Falsa`).
- Single quotes `'...'` used as quotation marks: `occ=792 recs=579`. English
  scare quotes copied one for one; Spanish uses `"` (the project's existing
  convention) or comillas latinas.

Regexes: `--`; `\w  \w`; `:\s+[A-ZÁÉÍÓÚÑ]`; `'\w[^']{2,60}'`.

| id | English | current Spanish | natural |
| --- | --- | --- | --- |
| 274602822567571992 (Greeting 1, Tribunal) | beasts of burden -- or as tasty little morsels | bestias de carga -- o como bocados | bestias de carga, o como bocados |
| 28254127... (muerte del rey Llethan) | satisfactorily -- though it would be nice | satisfactoriamente -- aunque sería bueno | satisfactoriamente, aunque estaría bien |
| 344411946532220059 (Dwemer) | They call them 'Dwarves' in the West. | Les llaman 'enanos' en el Oeste. | Les dicen "enanos" en el Oeste. |
| 10526283812072123192 (MG_FakeSoulGem) | Mages Guild: Fake Soul Gem | Gremio de Magos: Gema de Alma Falsa | Gremio de Magos: gema de alma falsa |

Rule: `--` becomes a comma, a colon or a semicolon; collapse double spaces;
lowercase after a colon unless a proper noun follows; single quotes become the
double quotes used elsewhere in the corpus.

## S6. Carried English capitalization inside prose

`occ=6027 recs=3876`, measuring mid-sentence capitalized words whose lowercase
form appears at least 25 times lowercase elsewhere in dialogue and that are not
in `scratch/20260904-proper-nouns.tsv`. Top offenders: `Casas` 295, `Grandes`
221, `Extranjero` 178, `Plaga` 157, `Escrito` 122, `Justicia` 121, `Mina` 104,
`Prueba` 79, `Divinos` 78, `Curar` 64. Short journal titles are the densest
region (805 of 2285 title-shaped lines carry a mid-title capital).

Regex: `(?<=[a-záéíóúñ,;:'"] )([A-ZÁÉÍÓÚÑ][a-záéíóúñ]{2,})` plus a lexicon
filter; see the owner-decision list, this one is partly out of scope.

| id | English | current Spanish | natural |
| --- | --- | --- | --- |
| 9600280261484917080 (MS_ArenimTomb) | Search for Her Father's Amulet | Busca el Amuleto de Su Padre | Busca el amuleto de su padre |
| 1610102231687517643 (espía Telvanni) | advisor ... on Dunmer Issues | asesor especial ... en Cuestiones dunmer | asesor especial ... en asuntos dunmer |
| 29211189... (Plaga) | they don't die from the Blight so quickly | no mueren por la Plaga tan rápidamente | no mueren tan rápido por la plaga |
| 45958331... (TG journal) | Thieves Guild: Loot the Mages Guild | Gremio de Ladrones: Saquear el Gremio de Magos | Gremio de Ladrones: saquear el Gremio de Magos |

Rule: a common noun keeps a capital only as the first word of a sentence or a
title, or when the proper-noun table protects the phrase. Journal headers are
`Faccion: descripcion en minusculas`.

## S7. False friends and one-word-per-word verbs

All small, all mechanical, all worth a lexicon row.

| pattern | occ / recs | example |
| --- | --- | --- |
| `acerca de` for "about" | 185 / 177 | `No sé nada acerca de una trampilla` -> `No sé nada de una trampilla` (2900014652149112553) |
| `asumir` for "assume/suppose" | 25 / 25 | `Asumo que eres nuevo en Sadrith Mora` -> `Supongo que eres nuevo` (270905104303655523) |
| `eventualmente` for "eventually" | 10 / 10 | `Eventualmente se rompen` -> `Con el tiempo se rompen` (12120279462739821455) |
| `actualmente` for "currently/at present" | 36 / 35 | acceptable, but 12 of them render "at present" where `ahora` reads better |
| `realizar` for "perform/make" | 78 / 78 | `no ha realizado el pago` -> `no ha hecho el pago` (1548867221327325540) |
| `localización` for "location" | 35 / 35 | `de una localización a otra` -> `de un lugar a otro` (10689201702225514679) |
| `materia` for "matter" | 44 / 44 | `Has manejado la materia del informante` -> `Has llevado bien el asunto del informante` (6068257361578052) |
| `reportar` for "report" | 18 / 18 | `fue reportada como un crimen` -> `la denunciaron como un crimen` (2768753002682224755) |
| `requerimientos` for "requirements" | 21 / 21 | `la lista con los requerimientos` -> `la lista de materiales` (305104200249264462) |
| `de acuerdo con X` for "according to X" | 46 / 46 | `De acuerdo con Almalexia` -> `Según Almalexia` (2742656352180510860) |
| `periodo de tiempo` | 12 / 12 | `un largo periodo de tiempo` -> `mucho tiempo` (1081644981771324441) |
| `fallar en` + infinitive | 7 / 7 | `he fallado en entregar el informe` -> `no entregué el informe` (402226405307389826) |
| `es claro que` for "clearly" | 2 / 2 | `Es claro que no puedo confiar en ti` -> `Está claro que no puedo confiar en ti` (172772789267724286) |
| `hazme/déjame saber` for "let me know" | 22 / 22 | `Hazme saber si quieres` -> `Avísame si quieres` (407016172065431206) |
| `mi nombre es` for "my name is" | 14 / 14 | -> `Me llamo ...` |
| `tú sabes` for the filler "you know" | 6 / 6 | `Muy interesantes, tú sabes` -> `Muy interesantes, ya sabes` (275292650848561429) |

Not found at all, so no lexicon row needed: `hacer sentido`, `tomar lugar`,
`en orden de/para`, `aplicar para`, `al final del día`, `remover` in the
"remove" sense (2 hits, both idiomatic `remover cielo y tierra`), `introducir`
in the "introduce a person" sense, `una cierta`, `tomar cuidado`,
`hacer una diferencia`, `chequear`. English thousands separators: 1 record
(`3,000 séptimos`, 1974421069140014268) against 16 in the English.

## S8. Filler adverbs pulled across one for one

The corpus tracks the English almost token for token, which is the tell:
Spanish drops most of these or replaces them with a particle.

| Spanish | occ / recs | English source | occ |
| --- | --- | --- | --- |
| `realmente` | 282 / 273 | really | 376 |
| `por supuesto` | 263 / 259 | of course | 337 |
| `ciertamente` | 72 / 70 | certainly | 117 |
| `aparentemente` | 63 / 62 | apparently / seemingly | - |
| `así que` sentence-initial | 335 / 333 | sentence-initial "So" | 608 |
| `Oh,` sentence-initial | 384 / 373 | "Oh," | - |
| `también` sentence-initial | 215 / 208 | sentence-initial "also/too" | - |
| `muy` | 1442 / 1299 | very | 1164 |
| `por favor` | 524 / 508 | please | 573 |

Examples: `Ciertamente espero que te ocupases de las cosas` (1009816624940419026,
"I sure hope you took care of things") reads better as `Ojalá te hayas
encargado de lo de Vorar Helas`. `Yo también honraré nuestra amistad`
(21337239..., "I shall honor our friendship too") is fine; `También has ganado
honor para la Casa Redoran. También debes ganarte el respaldo...`
(842920493251635073) stacks two sentence-initial `también` because the English
stacks two `also`, and the second should be `Ahora te falta ganarte...`.

Rule: `realmente` and `ciertamente` are usually deletable or become `de veras`,
`la verdad`, `sin duda`; sentence-initial `Así que` becomes `Entonces`,
`Conque`, `Vaya que` or nothing; `también` moves off the front of the sentence
(`Tú también...`, `Y has ganado también...`); `muy` is not the only intensifier
(`bastante`, `de lo más`, an -isimo).

## S9. "Well," rendered as "Bien,"

`Bien,` sentence-initial `occ=189 recs=189`; of the 678 lines whose English
opens with "Well,", 170 open with `Bien,` and 119 with `Bueno,`. DECISIONS 41
already fixed the discourse table for "vale"; the same split applies here and
the corpus has not been swept for it.

| id | English | current Spanish | natural |
| --- | --- | --- | --- |
| 609927434176149788 (Secretos de Cocina Redoran) | Well, if you feel that strongly about it... | Bien, si lo crees tan importante... | Bueno, si tanto te importa... |
| 21063259111914917915 (cerámica enana) | Well, I suppose I shouldn't have expected your help. | Bien, supongo que no debía haber esperado tu ayuda. | Bueno, supongo que no debí esperar tu ayuda. |
| 316451701666578101 (Greeting 9) | Well, what do you know. It's you. | Bien, lo que sabes. Eres tú. | Vaya, mira quién es. |
| 66794353038430875 (bendición) | Very well. Stand still. | Muy bien. Estate quieto. | De acuerdo. No te muevas. |

Rule: opening or recapping "Well," is `Bueno,`; surprise is `Vaya,`;
acquiescence ("Very well") is `De acuerdo` / `Está bien`; `Bien,` is right only
for completion ("Right, that's done"). `Muy bien` (268 occurrences against 191
"Very well") should thin out the same way.

## S10. `ustedes` addressed to a single player

`recs=42`, and several mix number inside one line. Pass 5 replaced `vosotros`
with `ustedes` mechanically, and where the English "you" was singular the line
now addresses a crowd. `usted` in the singular: 0. Residual `vosotros/vuestro`:
6 records, all inside `variety-keep.txt` register or near it.

| id | English | current Spanish | natural |
| --- | --- | --- | --- |
| 338347072759332364 (Hello) | You Bretons aren't worth the trouble. Be gone. | Ustedes los bretones no valen la pena. Vete. | Los bretones no valen la pena. Vete. |
| 2901239213273929326 (Greeting 1) | You people and your stereotypes.... | Ustedes y sus estereotipos... | La gente como tú y sus prejuicios... |
| 32158230791649219284 (Hello) | You Bretons aren't worth the trouble. Be gone. | Ustedes los bretones no merecen las molestias. Vete. | same |
| 24463467... (Hello) | Why do you outlanders think you can bother anyone? | ¿Por qué ustedes los extranjeros piensan que pueden molestar a quien quieran? | ¿Por qué los extranjeros creen que pueden molestar a quien se les antoje? |

Rule: an English generic-plural "you Bretons / you people" addressed to the
player alone is a third-person noun phrase in Spanish, not `ustedes`; and no
line may mix `ustedes` with a `tú` imperative.

## S11. `el/la Nerevarine` and rank articles

`el|la Nerevarine`: `occ=185 recs=173`. Not wrong, but the corpus is split
between `el Nerevarine`, `Nerevarine` bare, and `la Nerevarine` for a female
player, and the English is almost always bare `Nerevarine` as a title.
Searchable, but the fix is a decision (below), not a rewrite rule.

---

# Part 2. Reader-only patterns

These have no reliable regex; a writer has to see the sentence.

## R1. Possessives Spanish drops

Sampled rate: roughly 1 line in 12 of the lines that mention a body part, a
garment or a kinsman carries an English possessive Spanish would replace with
an article or a dative. Searchable prefilters exist
(`(?:mis|tus|sus)\s+(?:manos|ojos|cabeza|...)` 359 records;
`(?:mi|tu|su)\s+(?:padre|madre|hermano|...)` 411 records) but most of their
hits are correct, so they are prefilters, not lexicon rows.

- 2970022611516814472 (Hello): "Just keep your hands off my purse" ->
  `Mantén tus manos lejos de mi cartera` -> `Quita las manos de mi bolsa`.
- 31148216112993327609 (documentos erróneos): "It brings tears to my eyes" ->
  `Brotan lágrimas de mis ojos` -> `Se me saltan las lágrimas`.
- 29789549... (últimos rumores): "Slit their throats?" ->
  `¿Rajar sus gargantas?` -> `¿Degollarlos?`.
- 81793221... (Idle): "I'm losing my woolens again" ->
  `Estoy perdiendo mis prendas de lana` -> `Se me caen los calzones otra vez`.

Rule: with body parts, clothes worn and things done to a person, use the
article plus a reflexive or dative clitic. Keep the possessive only when
ownership is the point (`mi espada, no la tuya`).

## R2. English word order kept

Sampled rate: about 1 line in 8 of the multi-clause lines. Adverbs sit where
the English put them, the subject leads even when Spanish would postpose it,
and adjective order is copied.

- 1009816624940419026: "I sure hope you took care of things" ->
  `Ciertamente espero que te ocupases de las cosas` -> `Ojalá ya te hayas
  encargado del asunto`.
- 6068257361578052: "You've handled the matter very well" ->
  `Has manejado la materia del informante del Templo muy bien` ->
  `Has llevado muy bien el asunto del informante del Templo`.
- 2556827756858326485 (Guerras entre Casas): "Houses routinely engage Morag
  Tong" -> `las Casas rutinariamente emplean a la Morag Tong` ->
  `las Casas suelen contratar a la Morag Tong`.
- 1970531301361320172 (algún consejo): "Having been Guildmaster, I have a good
  feel for which way the wind is blowing" -> `Habiendo sido maestro del Gremio,
  tengo un buen presentimiento por la forma en que está soplando el viento` ->
  `Como fui maestro del Gremio, sé de dónde sopla el viento`.

Rule: `-mente` adverbs go after the verb or open the sentence, never between
subject and verb; an absolute English participle (`Having done X,...`) becomes
`Como...` / `Ya que...` / `Después de...`; `muy bien` and friends attach to the
verb, not to the end of the clause.

## R3. Literal renderings of English discourse moves

Small individually, systematic together. Not one regex, but a checklist:
"Get out" (`Fuera de aquí` / `Sal de aquí` / `Lárgate`, 168 records, mostly
fine, a few flat), "Come on" (`Vamos,` 37), "You know" (`ya sabes` 64 for 359
English "you know", `tú sabes` 6, so mostly already handled), "I mean"
(`Quiero decir` 57), "Look," (`Mira,` 48), "I see" (`Ya veo` 44), "okay?"
(`¿de acuerdo?` 143). The failures are the ones where the English move has no
Spanish equivalent in that slot:

- 213581728523616536 (Puerta Espiritual): "You know, Nerevarine, in years to
  come..." -> `Tú sabes, Nerevarine, en los años venideros` -> `Mira,
  Nerevarine, en los años venideros`.
- 278420003126820238 (Lámparas Gemelas): "They...uh...brighten the way" ->
  `Ellos... uh ... iluminan el camino` -> `Pues... eh... iluminan el camino`
  (also an English `uh` left untranslated; `um`/`uh` appear in Bloodmoon lines).
- 2343294341535712731 (Greeting 1, Bloodmoon): "I mean...that is to say..." ->
  `me refiero a... quiero decir...` -> `o sea... quiero decir...`.
- 316451701666578101 (Greeting 9): "Well, what do you know." ->
  `Bien, lo que sabes.` (a mistranslation as well as a calque) -> `Vaya, mira
  tú por dónde.`

## R4. Generic "you" read as the player

Sampled at roughly 20 lines in the 650 read. The English uses "you" for
"anyone"; Spanish prefers `uno`, `se` or a plural.

- 5120133021792918467 (pequeño consejo): "you have to be careful, because the
  locals don't like you out digging" -> a `uno tiene que tener cuidado` reading
  is more natural than the current second person, which makes a general remark
  sound like an order to the player.
- 21446928123531935 (reparación de armadura): "anyone can do it really badly,
  too" is already generic in Spanish and reads fine; the neighbouring
  6507218652457231978 turns "you don't literally use the hammer" into the
  imperative `no uses literalmente el martillo`, which changes the sense.

Rule: an English generic "you" inside an explanation becomes `uno` or `se`; the
second person is reserved for what the speaker is telling the player to do.

## R5. Sentence-level meaning errors riding along with calques

Not a calque category, but the read sample turned up enough of these that the
brief must repeat the DECISIONS 41 rule (fix every error in the clause you
touch):

- 172772789267724286 (recontratar): "I'm not going to re-hire you" ->
  `Voy a recontratarte` (negation dropped, reverses the line).
- 26729143... (CO_3, Bloodmoon): "The supply ship never showed up" ->
  `El barco de suministros nunca fue visto` (never arrived, not never seen).
- 45542249... (MS_HolyElf): "Holmar was drunk and belligerent" ->
  `Holmar borracho y beligerante` (verb dropped).
- 22892236... (Idle, Tribunal): "Mother said there'd be days like this" ->
  `habrían días como este` (concordance error on `haber`).
- 25914974... (Idle, Bloodmoon): opening quote mark lost, `Come más verduras,'
  me dijo`.

---

# Part 3. What reads fine already

Do not let the brief over-correct these.

- Combat, Attack, Hit, Flee, Thief and persuasion barks. Forty read, all
  idiomatic and short: `¡Muere!`, `¡Socorro!`, `¡Mira con quién peleas!`,
  `Estás perdido.` No pattern to fix here.
- `tú` as the player's address: universal, no `usted` leakage at all (0
  singular `usted`), and rank vocatives already follow DECISIONS 39.
- Peninsular lexicon: pass 5 did its job. `vosotros/vuestro` is down to 6
  records, all register-justified or adjacent.
- Journal voice: first person past, matching the English, consistently
  (`Entregué el cinturón...`, `Me dijeron que...`). The calques there are the
  header capitalization (S6) and the odd passive (S1), not the voice.
- `me temo` for "I'm afraid" (183), `supongo` for "I suppose" (262),
  `¿verdad?` / `¿no?` for the English tag "right?" (344), `¿Sí?` for a bare
  "Yes?" (92): all correct and idiomatic, leave them.
- Placeholders (`%PCName`, `%Faction`, ...) survive intact in every line read.
- Ellipsis: only 8 records put a space before `...`; the rest follow the
  English spacing, which is fine.
- Numbers: 1 record uses an English thousands comma against 16 in the English,
  so this was already handled.

---

# Part 4. What the owner must decide

1. **`el Nerevarine` vs bare `Nerevarine`** (173 records). The English is a
   bare title in most lines and an article-less vocative in the rest. Options:
   normalize to bare `Nerevarine` where the English is bare, or keep the
   article as the Spanish habit for epithets (`el Nerevarine`, like
   `el Encarnado`). Recommendation: keep the article in third-person reference
   and drop it in the vocative, which is the one reading that is wrong today
   (`Tú sabes, Nerevarine` is right; `Saludos, el Nerevarine` does not occur,
   so the fix is small). Rejected: a blanket strip, which would flatten a
   natural Spanish epithet.

2. **Quotation marks** (579 records with `'...'`). Single quotes are an English
   habit; the corpus also uses `"` (342 records). Options: normalize everything
   to `"`, or adopt comillas latinas. Recommendation: normalize to `"` because
   it is already the majority convention in books and needs no font decision.
   Rejected: comillas latinas, which would touch every book too and is a
   typography decision, not a calque fix.

3. **Scope of S6 (carried capitalization, 3876 records)**. This overlaps
   ROADMAP pass 6's already-done rank-words and book-heading items and the
   proper-noun table. It is not really a calque, but it is the single largest
   English-shaped residue in dialogue. Options: fold it into the prose batches
   (a writer decides each one), or run it as a separate scripted pass against
   an extended `20260904-proper-nouns.tsv`. Recommendation: separate scripted
   pass, because the top 30 words are 40% of the occurrences and are decidable
   as a list; leave only the long tail to the writers.

4. **How hard to thin the fillers (S8)**. Deleting `realmente`, `por supuesto`
   and `Oh,` at the English rate would change voice in about 1200 records. A
   flat "delete when deletable" rule risks flattening characters who are
   fussy in English too (Crassius Curio, the Bloodmoon Cult NPCs). Recommend a
   quota rule instead: at most one filler per paragraph, and never two in a
   row.

5. **`estar` + gerund (1364 records)** is the largest genuine calque and is
   also sometimes right. A blanket rewrite is not safe; the brief needs the
   test written into it ("is the action happening at this instant, and does the
   line contrast it with something else?"). Confirm that the writers may
   restructure the whole question (`¿Qué estás buscando?` -> `¿Qué buscas?`)
   under DECISIONS 40.
