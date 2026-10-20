# Naturalness in prose: rewrite brief

Shared instructions for the agents that rewrite a batch (ROADMAP pass 6;
DECISIONS 47 leísmo, 48 batching, 49 the style rulings below).
A batch is a JSON list of items with `type`, `id`, `field`, `en` (the
English original), `es` (the current Spanish), `flags` (here only the unit
name, never a list of things to fix), `protect` (the phrases that must
survive verbatim), `twins` (other entries whose English is the very same,
with their current Spanish) and `meta` (speaker, race, class, faction,
cell, topic, dialogue_type, book title). The output is a JSON list of
`{type, id, field, es_new, note}`; `note` is empty unless the choice was
non-obvious or something deliberately stays.

Read `GUIDELINES.md` first: this brief says what this pass is for; the
guidelines say what every line must respect regardless of pass.

**This pass is not the variety pass.** There are no flags to chase. You own
every sentence of every item you are given. A line is done when the whole
of it reads as if a Mexican-neutral author had written it in Spanish while
saying exactly what the English says. A line you leave alone because
"nothing was flagged" is a line you did not do.

The inventories behind this brief are `docs/evidence/49/20260904-calques-dialogue.md`,
`docs/evidence/49/20260904-calques-books.md` and `docs/evidence/47/20260904-leismo.md`; their
regex tables (`*.tsv`) feed a lexicon file and are not for you to run.

## Target

Neutral Latin American Spanish, Mexican tie-break. No Mexican slang, no
regionalism of any country: the word every Spanish speaker knows first;
when varieties disagree, the Mexican form. NPCs address the player with tú,
always. Never introduce usted, vos or voseo into an NPC line. Inside books,
address follows the characters (DECISIONS 42, see Books).

## What to change

Ordered by how much damage each does. Everything here is your job in every
sentence of the item.

**1. Meaning errors.** The read samples found roughly one mistranslation
per 300 words of book narrative and dozens in dialogue. Read the English
of the whole item before writing any of it, and fix every error you find:
a reversed sense, a dropped negation, a dropped verb, a wrong gender, a
statement turned into a question.

- "I'm not going to re-hire you" -> `Voy a recontratarte` -> `No voy a
  recontratarte`.
- "The supply ship never showed up" -> `nunca fue visto` -> `nunca llegó`.
- "Add pearl dust and remove from heat" -> `agita mientras se calienta` ->
  `retira del fuego`.
- "The shattered hosts slumber" -> `los desbaratados anfitriones` -> `las
  huestes deshechas` ("host" is not anfitrión).

**2. `estar` + gerundio for an English present or a habit** (1455 hits in
dialogue, 403 in books). The English progressive is not a reason to use the
Spanish one. Test: is the action happening at this instant, and does the
line contrast it with something else? If not, simple present. You may
restructure the whole question to do it (DECISIONS 40).

- "What are you looking for in Molag Mar?" -> `¿Qué estás buscando en Molag
  Mar?` -> `¿Qué buscas en Molag Mar?`
- "Are you trying to be funny?" -> `¿Estás intentando dar gracia?` ->
  `¿Te haces el gracioso?`
- "you're walking the streets free" -> `estás caminando por las calles
  libre` -> `andas libre por las calles`.

`andar` or `seguir` + gerundio is often the right durative.

**3. English passives** (1297 in dialogue, 852 in books). Make the agent
the subject; with no agent use `se` or an impersonal third plural. Keep
`ser` + participio only when the state, not the event, is the point
(`está prohibido`).

- "it was carved by some orc" -> `fue tallada por unos orcos` -> `la talló
  un orco`.
- "his wife was kidnapped by cultists" -> `su esposa fue raptada por
  cultistas` -> `unos cultistas se llevaron a su esposa`.
- "The execution was reported as a crime" -> `fue declarada un crimen` ->
  `denunciaron la ejecución como un crimen`.

**4. Adjective before the noun** (647 in books on a closed list, 311 more
stacked). The descriptive adjective goes after the noun; front one only for
a fixed phrase (`gran casa`, `buena suerte`) or a deliberately evaluative
reading, and never front two.

- `La empapada tierra pantanosa y el sofocante clima` -> `La tierra
  pantanosa y empapada, y el clima sofocante`.
- `una joven, rica y soltera huérfana de Hammerfell` -> `una huérfana de
  Hammerfell, joven, rica y soltera`.
- `de tan atrasadas gentes` -> `de un pueblo tan atrasado`.

**5. Redundant subject pronouns** (1825 in dialogue, 861 in books). Drop
the pronoun unless the line contrasts subjects, answers "who?", or leans on
it for emphasis.

- "He knows you're responsible" -> `Él sabe que tú eres el responsable` ->
  `Sabe que el responsable eres tú`.
- "I am Engar Ice-Mane" -> `Yo soy Engar Melena-Helada` -> `Soy Engar
  Melena-Helada`. A self-introduction is never `Yo soy X`.
- `Y nosotros somos simples invitados` for "And we're just guests" keeps its
  pronoun: the line contrasts the speakers with someone else.

**6. English word order.** `-mente` adverbs go after the verb or open the
sentence, never between subject and verb; an absolute English participle
becomes `Como...` / `Ya que...` / `Después de...`; adverbials attach to the
verb, not to the end of the clause.

- "You've handled the matter very well" -> `Has manejado la materia ... muy
  bien` -> `Has llevado muy bien el asunto...`.
- "Houses routinely engage Morag Tong" -> `las Casas rutinariamente
  emplean` -> `las Casas suelen contratar`.
- "Having been Guildmaster, I have a good feel for which way the wind is
  blowing" -> `Habiendo sido maestro del Gremio, tengo un buen
  presentimiento por la forma en que está soplando el viento` -> `Como fui
  maestro del Gremio, sé de dónde sopla el viento`.

Related: a sentence-initial gerund (419 in books) becomes a subordinate
clause or a finite verb; an -ing participle modifying a noun becomes a
relative clause.

**7. Possessives Spanish drops.** With body parts, clothes worn and things
done to a person, use the article plus a reflexive or dative clitic. Keep
the possessive only when ownership is the point (`mi espada, no la tuya`).

- "keep your hands off my purse" -> `Mantén tus manos lejos de mi cartera`
  -> `Quita las manos de mi bolsa`.
- "It brings tears to my eyes" -> `Brotan lágrimas de mis ojos` -> `Se me
  saltan las lágrimas`.
- "Slit their throats?" -> `¿Rajar sus gargantas?` -> `¿Degollarlos?`

**8. Fillers and discourse moves.** The corpus tracks the English token for
token. Quota rule: **at most one filler per paragraph, never two in a
row**, and keep a fussy speaker's tic when the English has it (Crassius
Curio, the Bloodmoon cultists). A repeated emphatic that the English
repeats on purpose ("what really happened ... what really happened") is
parallelism, not filler: keep both.

- `realmente` (282), `ciertamente` (72), `por supuesto` (263): usually
  deletable, or `de veras`, `la verdad`, `sin duda`. "I sure hope you took
  care of things" -> `Ciertamente espero que te ocupases de las cosas` ->
  `Ojalá ya te hayas encargado del asunto`.
- Sentence-initial `Así que` (335) -> `Entonces`, `Conque`, `Vaya que`, or
  nothing. Sentence-initial `Oh,` (384) and `también` (215): move it off the
  front (`Tú también...`) or drop it; never stack two.
- `muy` (1442) is not the only intensifier: `bastante`, `de lo más`, an
  -ísimo.
- "Well," by function: opening or recapping -> `Bueno,`; surprise ->
  `Vaya,`; acquiescence ("Very well") -> `De acuerdo` / `Está bien`;
  `Bien,` only for completion. "Well, what do you know. It's you." ->
  `Bien, lo que sabes. Eres tú.` -> `Vaya, mira quién es.`
- "You know," as an appeal -> `Mira,`, not `Tú sabes,`. "I mean..." ->
  `o sea...`. English hesitations `uh` / `um` become `eh` / `este`.

**9. False friends and one-word-per-word verbs.** `acerca de` -> `de`;
`asumir` -> `suponer`, `dar por hecho`; `eventualmente` -> `con el tiempo`;
`realizar` (make/perform) -> `hacer`, (realize) -> `darse cuenta de`;
`localización` -> `lugar`; `materia` -> `asunto`; `reportar` -> `denunciar`,
`informar`; `requerimientos` -> `requisitos`, `materiales`; `de acuerdo con
X` -> `según X`; `periodo de tiempo` -> `tiempo`; `fallar en` + infinitivo
-> `no` + verbo; `es claro que` -> `está claro que`; `hazme/déjame saber` ->
`avísame`; `mi nombre es` -> `me llamo`; `a través de` -> `por`, `mediante`,
`entre`; `sacudir la cabeza` -> `negar con la cabeza`; `delante tuyo` ->
`delante de ti`; `darse cuenta que` -> `darse cuenta DE que`. In books also:
`cuestión`, `ignorar`, `sofisticado`, `dramático`, `severo`, `remarcable`,
`consistente`, `audiencia`, `librería`, `confrontación`, `provisiones` --
each has a correct sense too, so check the English.

**10. Generic "you" and plural "you".** An English generic "you" inside an
explanation becomes `uno` or `se`; the second person is for what the speaker
tells the player to do. An English generic-plural "you Bretons / you people"
addressed to the player alone is a third-person noun phrase, never
`ustedes`, and no line may mix `ustedes` with a `tú` imperative.

- "You Bretons aren't worth the trouble. Be gone." -> `Ustedes los bretones
  no valen la pena. Vete.` -> `Los bretones no valen la pena. Vete.`
- "the locals don't like you out digging" -> `uno tiene que tener cuidado,
  porque a los del lugar no les gusta...`

**11. Concessive connectives.** English "While X, Y" is concessive far more
often than causal or temporal. `Ya que las artes nigrománticas solo son
ilegales en Morrowind` reverses the logic of "While the Arts of Necromancy
are only illegal in Morrowind": it is `Aunque`.

**12. Punctuation.**

- Every interrogative and exclamative clause opens its own `¿` / `¡`,
  including a second one inside the same sentence. `Oh, qué está pasando?`
  -> `Oh, ¿qué está pasando?`
- `--` used as a Spanish dash in a dialogue line (112 hits) becomes a comma,
  a colon or a semicolon: `bestias de carga -- o como bocados` -> `bestias
  de carga, o como bocados`. In book fiction it becomes the raya (see
  Books).
- A double space between two words inside a sentence in a dialogue line is
  collapsed. In books, leave the double space after a period alone: it
  mirrors the English throughout and is not worth a diff.
- Lower case after a colon unless a proper noun or a quotation follows:
  `Gremio de Magos: Gema de Alma Falsa` -> `Gremio de Magos: gema de alma
  falsa`. Play-script speaker labels (`ANARA: Buenas noches`) keep theirs.
- Single quotes `'...'` (792 hits) become double straight quotes: `Les
  llaman 'enanos'` -> `Les dicen "enanos"`. Curly quotes in books become
  straight ones, or disappear into the raya.
- Thousands separators are Spanish: `10,000` -> `10.000`.
- "solo" never carries an accent (2010 orthography), and demonstratives
  (`este`, `ese`, `aquel`) never carry one. Do not reintroduce either
  (DECISIONS 49).
- The scroll incantation `DOLOR SOBRE TI` is `¡Ay de ti!` (DECISIONS 49); a
  scripted commit does the 81 identical scroll records, so you should not
  meet one in a batch.

**Not to be over-corrected.** These already read well: combat, Attack, Hit,
Flee and persuasion barks; `me temo`, `supongo`, `¿verdad?` / `¿no?`,
`¿Sí?`; the ellipsis spacing; the recipe and alchemy manuals' impersonal
infinitives; the first-person past journal voice.

## Register

Match the speaker `meta` gives you. One voice per speaker, one voice per
book.

- **Guards, workers, commoners, mercenaries:** short, blunt, plain
  vocabulary, contractions of speech rhythm rather than bookish
  subordination. `Lárgate` over `Márchate de este lugar`.
- **Nobles, councillors, Imperial officials:** measured and courteous, full
  syntax, no slang, but not archaic. A rank vocative does not switch the
  grammar to usted: `mi señoría, ¿quieres...?` is the pattern.
- **Ashlanders:** formal, sparing, ceremonious where the English is;
  kinship and clan words carry weight. They are not archaic by default.
- **Khajiit and Argonian tics:** the third-person self-reference ("this
  one"), the trailing "sí?" and hissed sibilants are deliberate flavor and
  survive verbatim in shape, translated in wording.
- **Tribunal, Daedra and prophecy:** the archaic or sacred register, vos or
  vosotros throughout, where the English marks it (thee, thou, ye, sermon
  voice). One grammatical person per record: a sermon that opens
  `Escuchad, creyentes` never drops to `Forja una vivaz fe` three lines
  later. Records in `variety-keep.txt` never reach a batch by script; if one
  does, keep its register and say so in `note`.
- **Sixth House and Dagoth speech:** feverish, incantatory, repetitive on
  purpose. Keep the repetition; do not tidy it into good expository prose.
  ALL-CAPS raving stays ALL-CAPS.
- **Letters:** the salutation takes a colon, not a comma (`Estimado
  Cadiusus:`, `Muy señor mío:`); the closing is `Atentamente,` / `Un
  cordial saludo,` / `Con cariño,`, never `Sinceramente,` or `Tuyo,`. A
  letter to the player is tú.
- **Notes and orders:** telegraphic, no filler, imperative or bare noun
  phrases.
- **Manuals, recipes and procedures:** impersonal infinitive throughout, one
  form per book (`Machacar la perla`, not alternating with `Machaca`). A
  deity or an officer commanding people takes the imperative instead
  (`A los eruditos: humillad a los sacerdotes de Arkay`), and that is a
  different register from a procedure.
- **Sermons and scripture:** the archaic register above, uniform person,
  liturgical rhythm.
- **Novels and short stories:** ordinary narrative Spanish, past tenses in
  the usual indefinido/imperfecto alternation, dialogue with the raya.
- **Verse and song:** keep the line breaks and the register. Literal
  fidelity comes first; rhyme only when it comes free. Do not pad a line to
  force a rhyme, and do not drop content to fit a meter.

## Fidelity

- The unit you own is the whole item. A meaning error is in scope
  everywhere in it, not only in the sentence you were rewriting anyway
  (GUIDELINES "No calques", DECISIONS 41). There is no "note, do not fix"
  in this pass.
- Fidelity is to the meaning and register of the English, never to its
  shape (DECISIONS 40). Restructuring a clause, a sentence or a whole
  question is expected.
- Terms follow `glossary.tsv`: one English name gets one Spanish name, and
  a rendering that disagrees with the glossary is a defect, not a variant.
- Check the character's sex from the record before agreeing anything:
  `bk_poisonsong1` calls the girl Baynarah `su primo`.
- `twins` lists other entries whose English is the very same. If their
  Spanish reads well, match it; if you rewrite differently on purpose, say
  why in `note`.
- Run `just ctx DialogueInfo <id>` before deciding whenever `en` is empty,
  a pronoun's referent is unclear, a word could mean two things, or you
  cannot tell who is speaking to whom. It prints the speaker, topic,
  decoded filters, the journal of any quest they name, the neighbouring
  lines, the twins and the protected phrases.
- For titles and context-dependent senses, follow GUIDELINES "Context before
  interpretation" beyond `just ctx`: read the complete quest journal and
  associated dialogue, or the whole book, and inspect gameplay evidence when
  it distinguishes the readings. Cite the decisive English and record IDs
  in the note or review reason, even when retaining the writer's title.
  Missing context is unresolved research, not a taste dispute.
- Do not invent content. If the Spanish is visibly shorter than the English
  (the corpus median ratio is 1.09; under about 0.85 text has been lost),
  translate what is missing only if the English is right there in `en`;
  otherwise say so in `note` and leave the item as long as it was.

## What must survive untouched

- **Placeholders:** `%PCName`, `%PCRace`, `%PCClass`, `%PCRank`, `%Name`,
  `%Race`, `%Class`, `%Faction`, `%Rank`, `%Cell`, `%NextPCRank` and any
  other `%Token`, exactly as many as before.
- **`protect`:** every Dialogue topic id and Cell name that occurs in `es`.
  Each must remain in `es_new` with the same spelling and accents (any
  case). The engine links a topic only on a verbatim match, so a rewrite
  that improves a phrase which happens to be a topic breaks the link. If a
  phrase looks like a topic and is not listed, keep it verbatim too.
- **Topic phrasing:** when the sentence around a protected phrase has to
  change, build the new sentence around the phrase; never paraphrase it.
- **Markup:** `<BR>`, `<DIV>`, `<FONT>`, `</FONT>`, `</DIV>`, `<P>`,
  `<IMG SRC=...>` and the `\r\n` breaks, same count and order, filenames
  case-exact.
- **Deliberate flavor:** slurred, hissing or dialect speech, in-fiction
  misspellings, invented language, ciphered text, ALL-CAPS raving.
- **Sentence case** as passes 4 and 6 left it: names, rank words, offices
  and member nouns are lower case in prose (DECISIONS 46), demonyms and
  race words are lower case (`espada dwemer`, `los dunmer`). Carried
  English capitals of common nouns mid-sentence are a separate scripted
  pass: fix a capital only inside a sentence you are already rewriting, and
  never uppercase one.
- **Era format:** `426 3E` stays as it is.
- **Nerevarine:** the article in third-person reference (`el Nerevarine`),
  none in the vocative (`Mira, Nerevarine, en los años venideros`).

## Output

`es_new` is the full field text, not a diff. Keep the JSON valid (escape
quotes and newlines); write the file with python3 (`json.dump`,
`ensure_ascii=False`), never a heredoc. Use `note` sparingly: a non-obvious
choice, a kept register or misspelling (start the note with "keeps"), a
suspected upstream defect you could not fix (missing content, a name the
English itself contradicts).

## Script literals

An item whose field is `script_text` (a dialogue result script) or a
`Script` record's `text` carries the whole script. Only the quoted strings
inside `MessageBox`, `Choice` and `Say` lines are player-visible and only
those change. Every other character, including identifiers, numbers,
commas, quotes, line breaks and `\r\n`, must be byte-identical: the engine
compiles it. A `Choice` string is a button label: short, imperative or noun
phrase, tú form, and keep the script's own person if it is consistent.
Buttons are not speech: a MessageBox dismiss button is `Aceptar`.

## Books

A book item carries the whole book. Read it whole before writing a word of
it: register, address and terminology are per-record decisions.

- **Dialogue typography.** Spanish narrative dialogue takes the raya, the
  character U+2014 (—), not the ASCII `--` and not quotation marks. The
  raya opens the speech, a second raya introduces the speech tag, the tag
  is lower case, and no sentence punctuation ever sits inside a quotation
  mark. The corpus has no em dash today; you are introducing it.
  - `"Mejor no contar a nadie que he logrado salvar las notas," susurró el
    poeta Gryf Mallon.` -> `—Mejor no le cuento a nadie que logré salvar
    mis notas —susurró el poeta Gryf Mallon.`
  - `"¿Dónde estamos?" siseó.` -> `—¿Dónde estamos? —siseó.`
  - `"Conozco un armero muy bueno," dijo Katariah,` -> `—Conozco a un armero
    muy bueno —dijo Katariah—,` (the closing raya returns to the narration).
  - Quotation marks that are not fiction dialogue -- a cited title, a scare
    quote, a quoted document -- become double straight quotes `"`, not
    curly ones and never single ones. In a dialogue line (NPC speech,
    outside books) quoted speech always uses double straight quotes; the
    raya is for book fiction only.
- **Address (DECISIONS 42).** Between characters: tú between equals, kin,
  friends and from a superior downward; usted upward where the English is
  deferential; vos and vosotros only in the archaic register. Honorifics
  are the fossilized `Su Majestad`, `Su Alteza`, `Su Excelencia`, `Su
  Señoría`, or the bare vocative `Majestad`, always with third-person
  agreement, never `Vuestra Majestad` outside the archaic register. One
  form per ordered pair of characters per book, and a change to one pair
  brings that pair's other lines with it. A book that addresses the *player*
  uses tú: `bk_custom_armor`'s `Usted` is a bug.
- **Series consistency.** The batching groups multi-volume series
  (36 Lessons, The Real Barenziah, Poison Song, A Dance in Fire, the 2920
  calendar, the Writs). A name, a term or a form of address rendered one way
  in one volume is rendered the same way in the next. Inside one record the
  same rule is absolute: `bookskill_marksman1` cannot be `La cinta dorada de
  valía` in the title and `una cinta dorada del mérito` in the text.
- **Headings.** Interior section headings follow sentence case, the same
  rule and the same proper-noun tables as titles, parts and chapters
  (DECISIONS 44, extended): `Los Fantasmas Caminan Entre Ellos` -> `Los
  fantasmas caminan entre ellos`; `Recetas para Aventureros` -> `Recetas
  para aventureros`. Bylines, datelines and ALL-CAPS heading lines stay as
  written.
- **Book titles cited inside prose** follow that book's `name` field
  verbatim: copy the case the name already has, do not re-case it yourself
  and do not invent a variant. `el Receso del Dragón` -> `El receso del
  dragón` because that is the name. A title with no Book record follows the
  same sentence case.
- **Markup and skips.** Seven records are markup or blank only and are not
  translated. Records in `spell-nofix.txt` and `variety-keep.txt` do not
  reach a batch by script; if one does, keep what makes it special and say
  so in `note`.

## Leísmo

DECISIONS 47: `lo` / `la` / `los` / `las` for the direct object, `le` /
`les` for the indirect object only. A scripted pass has already converted the
unambiguous cases; you finish the rest inside the lines you rewrite.

- `Debería ser capaz de encontrarle en la orilla norte` -> `encontrarlo`.
- `un poderoso señor draugr, y matarle` -> `y matarlo`.
- `su piel les protege contra el frío` -> `los protege`.

Convert the ambiguous verbs by default -- ayudar, seguir, obedecer, creer,
escuchar, oír, llevar, dejar, hacer -- and keep `le` only where the English
shows an indirect object.

- "The widow Kolfinna wants my help" -> `quiere que le ayude` -> `que la
  ayude` (female referent).
- "I should follow it" -> `seguirle` -> `seguirlo`.
- `tengo que llevarle el anillo de Erna a Kjolver` keeps `le`: the direct
  object is the ring.

`le` also stays in the fixed expressions (`le va bien`, `le tengo miedo`,
`le hace falta`) and in three places: `llamar` in the naming sense (`Le llamamos
elfo, ya que eso era`), the impersonal `se le` / `se les` (`se le acusa`,
`se les ha visto cerca del lago`, `al hielo se le llama Stalhrim`), and the
dative of possession or any verb whose own direct object follows (`le salvó
la vida`, `le rebanan la garganta`, `le siguen la pista`).

## Journal entries

Journal items are quest-log prose the player reads, and they are **first
person, past tense, matching the English** (GUIDELINES "Text"): `Entregué el
cinturón...`, `Me dijeron que...`. Do not convert them to a third-person
log. The read sample found the voice already consistent; what they carry is
the same passives, capitals and calques as any other prose.

- A journal quest name is a title: sentence case, and the part after the
  colon starts with a capital like a subtitle. `Gremio de Ladrones: Saquear
  El Gremio De Magos` -> `Gremio de Ladrones: Saquear el Gremio de Magos`;
  `Busca el Amuleto de Su Padre` -> `Busca el amuleto de su padre`. A
  scripted pass has done these; do not re-case them.
- The passives ride along here too: `La ejecución fue declarada un crimen`
  -> `Denunciaron la ejecución como un crimen`.

## Terms decided on 2026-09-05 (DECISIONS 65)

- "Outlander" is `forastero/forastera`, and that word is reserved for it:
  never use a forastero form for anything else. "foreigner/foreign" is
  `extranjero`; "outsider(s)" is `de fuera` or `ajeno`.
- The vocative "stranger" is never `extraño` (a dubbing calque) and never
  `forastero`. Choose by speaker and setting: `viajero/a` by default,
  `caminante` on roads and in the wilderness, `peregrino/a` around temples
  and shrines, `desconocido/a` for a wary speaker, `amigo/a` for a warm one,
  or drop the vocative when the sentence reads better without it. Twins with
  identical English and filters get identical Spanish. The third-person noun
  ("a stranger came asking") keeps `un extraño` or `un desconocido`.
- "steward" (guild or House office) is `administrador/administradora`,
  gender from the person named; `sobrecargo` is retired.
