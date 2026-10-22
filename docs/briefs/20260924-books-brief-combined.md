# Naturalness in prose, books: rewrite brief

Supplement to `docs/briefs/20260904-prose-brief.md` for the book units of pass 6
(ROADMAP pass 6 "Books"; DEC-0016, DEC-0042, DEC-0044, DEC-0049, DEC-0051, DEC-0066). Read the prose
brief in full first: everything in it applies to a book, above all "What to
change" 1-12, "Register", "Fidelity", "What must survive untouched",
"Output", "Books" and "Leísmo". This file adds what a whole book needs and
settles the calls the earlier book pass left open. Where the two disagree,
this file wins.

## The unit

A unit is one `Book` record and the item carries the whole `text` field:
`en` is the complete English, `es` the complete Spanish, `meta.name` the
book's Spanish title as the inventory shows it. There are no flags. You own
every sentence: read the English of the whole book before writing a word of
the Spanish, decide register, address and terminology for the record as a
whole, then write the whole `es_new`.

Books are never hyperlinked, so `protect` is empty and the apply check does
not test topic links on a book (DEC-0042). It does test placeholders,
markup and the `\r\n` breaks.

`just ctx Book <id>` prints the English and the Spanish side by side with the
name; `just en Book <id>` the English alone; `just term <word>` the settled
rendering of a term. Use them.

## Genres and their register

One voice per book, chosen from the English. The prose brief's "Register"
list covers most of these; the additions are marked.

- **Novels, short stories, skill-book tales** (the `bookskill_*` series,
  Barenziah, Poison Song, A Dance in Fire, the 2920 calendar): ordinary
  narrative Spanish, indefinido/imperfecto, dialogue with the raya (U+2014,
  the character itself, never `--`). Speech tags lower case after the raya.
  Address between characters per DEC-0042 (below).
- **Histories, treatises, guidebooks, essays** (`bk_briefhistoryempire*`,
  `bk_guide_to_*`, `bk_ancestorsandthedunmer`, the pocket guides): expository
  Spanish, present or past as the English, no chattiness added, no fillers.
  Interior headings in sentence case (below).
- **Sermons, scripture, prophecy, Daedric and Sixth House texts**: the
  archaic register (vos, vosotros) only where the English marks it (thee,
  thou, ye, sermon voice), and then one grammatical person for the whole
  record. Most such records sit in `variety-keep.txt` and do not reach a
  batch; if one does, keep its register and say so in `note`. Feverish
  Dagoth prose keeps its repetition and its ALL-CAPS.
- **Letters**: salutation with a colon (`Estimado Cadiusus:`, `Muy señor
  mío:`), closing `Atentamente,` / `Un cordial saludo,` / `Con cariño,`.
  Address follows the pair: tú to a friend or equal (Hasphat to Cadiusus),
  usted upward or to a stranger, tú to the player always.
- **Notes, orders, reports, invoices, ledgers, contracts, charters,
  certificates**: telegraphic where the English is; legal or commercial
  vocabulary rendered by sense, not word for word (`common stock` is
  `acciones ordinarias`, `non-assessable` is `liberadas`, `Articles of
  Incorporation` is `escritura de constitución`, `In Witness Whereof` is
  `En fe de lo cual`). A report to a superior keeps usted and `sus órdenes`.
- **Manuals, recipes, formularies, procedures** (`bk_redorancookingsecrets`,
  `bk_alchemistsformulary`, `bk_dispelrecipe_tgca`, `bk_yagrum's_book`,
  `bk_custom_armor`): impersonal infinitive throughout, one form per book.
  `bk_custom_armor` addresses the player and is tú, never usted. A deity or
  officer commanding people takes the imperative instead
  (`bk_arkaytheenemy`: `humillad a los sacerdotes de Arkay`, and note the
  English is "humiliate", not "humble yourselves").
- **Verse and song** (`bk_cantatasofvivec`, `bk_words_of_the_wind`,
  `bk_ashland_hymns`, `bk_istunondescosmology`'s song, `sc_grandfatherfrost`,
  `sc_unclesweetshare`): keep every line break and the register. Literal
  fidelity comes first; rhyme only when it comes free (DEC-0049). Do not
  pad a line to force a rhyme, do not drop a line, and translate every line
  the English has (the two Bloodmoon songs lost lines upstream). Every
  exclamative line opens its `¡`. The English parenthetical "pray" is `te lo
  ruego`, never the verb `reza`.
- **Play scripts** (`bk_playscript` and the like): speaker labels stay as
  written with their capital after the colon; stage directions in the
  present; the dialogue itself as narrative dialogue would read.
- **Diaries and journals** (`bk_fryssajournal`, `bk_leggejournal`,
  `bk_necrojournal`, `bk_diary_sailor`): first person, the tense the English
  uses, dated entries kept as dated entries.
- **Scrolls whose text is only the incantation**: `¡AY DE TI!` is already
  applied by script; return such a record unchanged.
- **Markup-only or blank records** (`bk_bm_stonemap`, `bk_divinemetaphysics`,
  `bk_eggoftime`, `bk_secretsdwemeranimunculi`, `sc_paper plain`,
  `sc_paper_plain_01_canodia`, `text_paper_roll_01`): nothing to translate.
  Return `es_new` equal to `es` with `note` "keeps: markup only". Do not
  invent a body. One exception: an `<IMG SRC=...>` filename follows the
  English case exactly (`Secret_Of_Dwemer1.tga`), because the file system
  may be case-sensitive.

## Address between characters (DEC-0042)

- tú between equals, kin, friends and from a superior downward; usted upward
  where the English is deferential; vos and vosotros only in the archaic
  register.
- Honorifics are the fossilized `Su Majestad`, `Su Alteza`, `Su Excelencia`,
  `Su Señoría`, `Su Impiedad`, or the bare vocative `Majestad`, always with
  third-person agreement. `Vuestra Majestad` only in the archaic register;
  `su Majestad` with a lower-case `su` is a residue to fix.
- One form per ordered pair of characters per book, and a change to one
  pair brings that pair's other lines with it. Rulings already made: the
  Helseth dinner letter (`BookSkill_Alchemy1`) is usted throughout with `Su
  Impiedad`; Barenziah's guests address her as usted with `Majestad`; the
  Potentate is addressed as usted, the Emperor addresses others as tú;
  Gyna and Prince Sylon stay tú; a castellan to his master is usted (`Véalo
  usted mismo`); a bandit to a lady is usted; a garrison report closes on
  `sus órdenes`.
- A book that addresses the player uses tú and never genders the player
  (DEC-0074, DEC-0075, DEC-0077, DEC-0135, DEC-0139, DEC-0143): nouns, impersonals
  and common-gender words replace agreeing adjectives (`Dices que sabes
  cazar`, not `Te haces llamar cazador`; `¿Serás tú quien lo consiga?`, not
  `el primero`). The flyers `bk_fur_armor`, `sc_fur_armor` and
  `bk_custom_armor` follow this.

## Titles, headings and citations

- **The title line inside the text** repeats the book's name (`meta.name`)
  verbatim: same words, same sentence case. If the name and the title line
  disagree, the name wins and the note says so; do not re-case a name.
  The one exception is a name abbreviated to fit the 31-character field
  (`Caída del Prínc. de las Nieves`): the title line writes the full title
  the dialogue cites (`Caída del Príncipe de las Nieves`).
- **Interior headings** (parts, chapters, sections, volume lines, the
  lower-case part after a colon) take sentence case with the proper-noun
  tables of GUIDELINES "Names" and `layers/core/tables/proper-nouns.tsv`
  (DEC-0044): `Los fantasmas caminan entre ellos`, `Recetas para
  aventureros`, `El santuario familiar`. Bylines, datelines, speaker
  attributions and ALL-CAPS heading lines stay as written. A heading that is
  an item name (`bk_artifacts_tamriel`, `bk_yagrum's_book`, `bk_custom_armor`)
  follows the item record's name verbatim (`just term`, or `rg` the name in
  `layers/core/plugins/*/`).
- **Another book cited inside prose** follows that book's `name` field
  verbatim, capitals included (`El receso del dragón`, `Los viejos caminos`,
  `La guerra del Primer Consejo`, `Las anticipaciones`). Find it with `rg
  -i '"name": "<title>' layers/core/plugins/*/*_Book.json`. A cited title with no Book record
  takes the same sentence case. A title cited in ALL-CAPS as a heading stays
  ALL-CAPS.
- **Series consistency.** Volumes of a series run in adjacent units and
  often in the same run. A name, a term, an epithet or a form of address
  rendered one way in one volume is rendered the same way in the next; when
  in doubt, `rg` the sibling volumes in `layers/core/plugins/*/*_Book.json` and match them.
  Inside one record the rule is absolute: the title's `La cinta dorada de
  valía` and the text's `cinta dorada del mérito` cannot both stand.
- **Two books with identical English** (`bk_Yagrum's_Book` and
  `bk_Artifacts_Tamriel`, the two `bk_commontongue*`, the Thirsk history
  pair, the corpse-preparation copies) get identical Spanish; `twins` lists
  the other copy. Write both the same way and say so in `note` if only one
  is in the batch.

## Calendar and dates

- **Month names** are the twelve the game's own date display uses (the
  `sMonth*` GameSettings), capitalized as proper names of the Tamrielic
  calendar, one form each: Lucero del Alba (Morning Star), Aurora del Sol
  (Sun's Dawn), Primera Semilla (First Seed), Mano de la Lluvia (Rain's
  Hand), Segunda Semilla (Second Seed), Año Medio (Mid Year, Midyear),
  Apogeo del Sol (Sun's Height), Última Semilla (Last Seed), Fuego del Hogar
  (Hearthfire, Heartfire), Caída de la Escarcha (Frostfall, Frost Fall),
  Ocaso del Sol (Sun's Dusk), Estrella Vespertina (Evening Star). The
  lower-case corpus variants (`Aurora del sol`, `Primera semilla`) and the
  wrong `Deshielo` (a thaw is not a frost fall) are replaced wherever a book
  names a month, headings included (`2920, Lucero del Alba, primera parte`).
- **Era and year** keep the corpus form `426 3E`; `3E 426` is not
  introduced.
- **Days and dates** read as Spanish dates: `7 de Caída de la Escarcha`,
  `el 12 de Última Semilla de 3E 427` becomes `el 12 de Última Semilla de
  427 3E`.
- **Weekdays** are the corpus's Spanish ones, lower case (`domingo`); Tamriel
  weekday names (Morndas, Tirdas...) stay untranslated as the corpus has
  them.

## Terms, names and epithets

- `terms/` and `just term` settle a rendering; `just lint` runs after the
  batch and a divergence is a defect, not a variant. "Heartwight" is
  `espectro del Corazón` (DEC-0066), "glass" the material is `vidrio`
  (DEC-0016), "Nerevarine" takes the article in third person and none in
  the vocative, "outlander" is `forastero/a` and reserved for it (DEC-0065).
- Ranks, offices, member nouns, demonyms and race words are lower case in
  prose (DEC-0046, GUIDELINES "Names"): `el emperador Uriel`, `los
  ordenadores`, `una espada dwemer`. Organizations, gods, places, holy days
  and the entries of `layers/core/tables/proper-nouns.tsv` keep their capitals.
- **Epithets** (`Ojo-Blanco`, `Melena-Helada`, `el Lobo Cruel`, `el Dios de
  los Gusanos`) are proper names and keep their capitals; a rank word inside
  one is still a rank (`el rey Harald`). One book, one spelling.
- A name the English itself misspells twice (`Velando`/`Velanda Omani` in
  `bk_indreledeed`) is corrected to the form the rest of the corpus uses,
  and the note says so.
- Untranslated English words left in a Spanish text (`Daedric`, `Dragonbone`,
  `scuttle` beside `banasta`) are translated to the settled term.

## Lost and doubled text

- Compare the length of `es` and `en`. The corpus median ratio is 1.09; a
  Spanish text under about 0.85 of the English has lost content. Translate
  what is missing from `en`, in place, and say what was restored in `note`.
  Known cases: `sc_elementalburstfire` (body and closing tags gone),
  `bk_briefhistoryempire1_oh` (stops halfway), `bk_bm_stockcert` (the
  witness paragraph), the two revised Thirsk histories.
- A paragraph the Spanish repeats that the English does not is deleted.
- Never invent content the English does not have.

## Punctuation reminders specific to books

- Raya `—` for narrative dialogue, straight double quotes `"` for cited
  titles, scare quotes and quoted documents; no curly quotes, no single
  quotes, no sentence punctuation inside a closing quote.
- `--` inside narration becomes a raya pair for a parenthetical, or a comma,
  colon or semicolon; `--` never survives in a book.
- Double spaces after a period mirror the English and stay.
- Every `¿` and `¡`, including a second clause inside one sentence.
- `solo` and the demonstratives never carry an accent.
- Thousands take a point: `10.000`.

## Carried over from the September 4 pass

Open items the earlier book pass recorded and left for this one
(`docs/evidence/42/20260904-book-disputes.md`, `docs/evidence/188/20260904-book-oneoffs.md`,
triaged in `docs/evidence/188/20260911-book-notes-triage.md`). Each names the record
that carries it; fix it when that record comes up in a run.

- **Item lines in invoices, contracts, recipes and shopping lists** are not
  headings and the 2026-09-04 heading script deliberately skipped them:
  `bk_clientlist`, `bk_contract_ralen`, `bk_bartendersguide`,
  `bk_bartendersguide_01`, `bk_letterfromllaalam`, `bk_letterfromllaalam2`,
  `bk_notefrombildren`, `bk_notefromferele`, `bk_pillowinvoice`. They still
  carry the English Title Case (`Espada Centella de Acero`, `2 Partes de
  Sangre de Traidores`). Each line takes the item's own record name verbatim
  where the item exists (`just term`, or `rg` the name in `layers/core/plugins/*/`); the rest
  of the line is ordinary sentence case (`2 partes de sangre de traidores`).
- **`bk_Dagoth_Urs_Plans`** writes `seres del corazón` twice for
  "heartwights": both become `espectros del Corazón` (DEC-0066). The
  record carries a deferred `layers/core/terms/legacy/prose-ok.tsv` allowance that this
  closes.
- **`bk_a1_1_packagedecoded`** is rank-pass residue: six lower-case
  `su Majestad` and `caballero-Errante de la Orden imperial` (DEC-0046
  gives `Su Majestad`, a lower-case rank and a capitalized organization).
- **`bk_InvocationOfAzura`** is the last month-name residue in the books:
  `el 3 del Fuego de la Chimenea` is `Fuego del Hogar`.
- **Defects the September 4 pass recorded and could not fix in scope**, to
  fix now: `bk_RealBarenziah5`, `Puso los ojos en blanco` for English "His
  eyes turned blank" (he did not roll his eyes) and `¿Sentimientos?  Si.
  Sentimiento.` for "Regret? Yes. Regret."; `BookSkill_Destruction5_open`,
  `un simple camiseta` (agreement) and `Sus caballos` for English "Their
  horse".
- **`bk_Artifacts_Tamriel` and `bk_Yagrum's_Book`** are 15 characters apart
  today. Under DEC-0188 the two intro paragraphs stay different (the
  English intros differ) and everything from the artifact list on is one
  text: whichever comes up second copies the first from the list on.

## Output and checks

Same as the prose brief: `es_new` is the full text; one entry per item; JSON
written with python3; `note` only for a non-obvious choice, something kept
(start with "keeps"), a restored passage, or an upstream defect you could
not fix. Then

    python3 tools/edit/batch.py apply <file> layers/core/plugins/*/ --dry-run

must pass: placeholders, markup tags and `\r\n` count unchanged. Never write
`layers/core/plugins/`.
# Books brief, addendum of 2026-09-24

Supplement to `docs/briefs/20260909-books-brief.md` for the resumed book pass
(ROADMAP 6 "Books": the book queue is folded into the runs).
Everything below was decided after that brief was written. Where this file
and the brief (or the prose brief) disagree, this file wins. GUIDELINES.md
already carries some of these rules; they are repeated here because a book
unit is where the old wording survives.

## Part 1. Rules a writer and a verifier must now apply

### Corrections to the two briefs

- **Thousands** (DEC-0217, replaces the prose brief's "10,000 ->
  10.000" and the books brief's "Thousands take a point"): up to four
  digits no separator ("1000 septims", "2000 años"); five or more grouped
  in threes with a plain space ("10 000", "24 500"). Never a point, never
  U+00A0. Years and era dates ("3E 427"), ids and codes are untouched.
- **Magicka** (term magicka.attribute, replaces DEC-0143's "magicka is magia"): the
  pool/attribute is "magicka" (feminine, "la magicka", no plural) wherever
  the English says Magicka; "magia" only where the English says magic.
- **Proper-noun table** is `layers/core/tables/proper-nouns.tsv` (the brief's
  `layers/core/tables/proper-nouns.tsv` no longer exists).
- **Ordinators** are "ordenanzas" (the brief's "los ordenadores" is a slip).
- **Stale brief items, already done:** `bk_Dagoth_Urs_Plans` "espectros del
  Corazón" (DEC-0209, run W01); `sc_elementalburstfire` body restored
  (RUN-A58); `bk_briefhistoryempire1_oh` full text (RUN-A16). Check, do not redo.

### Player and speaker gender

- **The player** (DEC-0143, DEC-0388, DEC-0265(1)): a book that addresses or
  describes the player prefers wording that leaves the player's gender
  unmarked ("Dices que sabes cazar", "¿Serás tú quien lo consiga?"). Only
  where no unmarked wording reads naturally does the masculine generic of
  243 apply; say so in `note`. The player is always tú.
- **The narrator or letter writer** (DEC-0076, DEC-0274, by analogy): a
  first-person text whose English establishes the writer's sex agrees with
  it ("estoy segura" for a woman). Where the book gives no sex (an
  anonymous note, a notice), self-descriptions take no gendered adjective:
  reword ("tengo la certeza", "me consta"). A book cannot be split by sex
  the way DEC-0274 splits dialogue.

### Capitals: epithets, schools, titles

- **God epithets** (DEC-0244; GUIDELINES "Names"): descriptive
  apposition, saying what the god is, is lower case ("Julianos, dios de la
  sabiduría y la lógica", "Dibella, diosa de la belleza", "Zenithar, dios
  del trabajo y el comercio, dios mercader"); a byname standing for the name
  keeps its capitals ("la Señora de la Misericordia", "el Dragón del
  Norte", "el Poeta-Guerrero", "Almalexia la Guardiana", "San Nerevar el
  Capitán", "San Veloth el Peregrino"). "the Dragonborn" as Tiber Septim's
  byname is "el Nacido de Dragón" (RUN-A105); the Lost Prophecy's descriptive
  "un nacido de Dragón" stays (its dialogue quote 1900326399200225427 must
  change with it if ever touched).
- **Magic schools** (DEC-0250): lower case in running text ("la
  escuela de alteración", "un maestro de la ilusión", "estudiamos
  restauración y alquimia"); capital only as a standalone label or at a
  sentence start. Check the sense: "Escuela de Julianos" (an institution),
  "Escuela Rodante" (36 Lessons) and the historical "la Restauración"
  (bk_BiographyBarenziah3) keep their capitals.
- **"Bendita Almalexia"** (DEC-0253): capital; with the article in
  prose ("la voz de la Bendita Almalexia"), without it in a list or title
  ("Homilías de Bendita Almalexia").
- **Seven Visions** (DEC-0264): numbered trials lower case ("la cuarta
  prueba", "las siete pruebas"); the prophecy's name keeps capitals ("las
  Siete Visiones").
- **Arch- titles** (DEC-0233): archicanónigo, archimaestro,
  archiordenanza, arcipreste; arzobispo, archimago, archimagíster
  (archimagísteres) stay. Lower case in prose, no "señor". "supremo" only
  for an English supreme/chief/High. "Buoyant Armigers" is "Boyantes
  Armiger" (DEC-0233).
- **The Lord birthsign** is "el Señor" (note on Birthsign Trollkin); a rank "Lord" is
  untouched.
- **Places in prose** keep natural word order and are not cell ids
  (DEC-0236(4), DEC-0239(4), DEC-0242(4), DEC-0246(2)): "la Tesorería Hlaalu", "las
  ruinas de Mzuleft", "el cuartel de la Legión Hawkmoth" (lower case).
  "General Quarters" is where people sleep: "barracones", "aposentos
  comunes" (DEC-0227).

### Vocabulary settled since 2026-09-10 (check with `just term`)

- **kill / murder** (DEC-0189): "murder", "assassin*" is asesinato /
  asesinar / asesino; plain "kill, slay" is matar, "dar muerte" in formal
  register, "murió / muerto a manos de" for an English passive with an
  incidental agent. A Morag Tong writ killing is an execution ("mandato
  honorable de ejecución", DEC-0163), never asesinato. A plainly
  criminal killing may keep asesinato; "killer" condemned is asesino. Run
  K01 left 37 whole books unread for this: check every asesin* against the
  English.
- **honor** is honrar; glorificar only for glorify/exalt (DEC-0209).
  "Unmourned" is "no llorada".
- **fetcher** is "recadero/a" (the insult, inflected); **s'wit** stays
  verbatim, lower case (DEC-0192). No italics, asterisks or quotes on
  in-world words.
- **Devil** "diabólico", **Fiend** "maligno" (DEC-0220). **Enchant**
  skill "Encantamiento" (221). **Rally** "Envalentonar" (222). **Rogue
  Telvanni** "Telvanni renegados"; a real rogue is "pícaro" (DEC-0224).
  **Reavers** (Bloodmoon faction) "Asoladores" (185). **Enforcer**
  "matón/matones" (247, 249). **Writ** "mandato" (163). **close combat**
  "combate cercano" (173). **Willpower** "fuerza de voluntad", **major/minor
  skills** "habilidades mayores/menores", **el cilicio** masculine (186).
- **Pass 7 names** (DEC-0152, DEC-0154, DEC-0155, DEC-0156, DEC-0157, DEC-0158, DEC-0159, TOOL-0160): a book that names a spell, disease,
  creature, NPC, artifact or another book uses the record's current name
  (Sorbeseso, Articulación pétrea, Fantasma ancestral, Centurión araña,
  Andahuesos, Señor de los huesos, Sabueso nix, Tizona Dorada, Quebrantador,
  "El fuego y la fe de Nchunak", "La proclamación de la Caza"...). `just
  lint` reports a divergence; DEC-0214 lists the right exceptions.
- **Gold sums** (DEC-0060): a bare English "N gold" is
  "N de oro"; "N gold pieces" keeps "N piezas de oro"; "monedas" only where
  the English says coins.
- **Tradehouse** is "taberna" (term tradehouse.legacy); **la Morag Tong** is feminine
  (DEC-0144, 219); **Argonian** in prose is "argoniano/a" lower case (237).

### Variety rows added since the brief (the batch apply refuses a hit)

- **"pinta" for appearance** (DEC-0268): "te ves", "se ve", "aspecto",
  "cara de", "parece". "tipos de mala pinta" and "yegua pinta" stay.
- **"de qué va / iba"** (RUN-A133): "de qué se trata", "qué pasa aquí".
- **"se trata" takes no subject** (RUN-A141): "¿De qué se trata?", but "¿Qué
  es todo esto?" / "¿Qué significa todo esto?", never "¿De qué se trata
  todo esto?".
- **Exclamative "menudo/a"** before a noun (RUN-A133): "¡Qué banquete!". "a
  menudo" is fine.
- **"cuanto antes..., antes..."** correlative (its `variety-lexicon.tsv` row): "entre más
  pronto..., más pronto...".
- **"tío/tía"** for guy/gal (RUN-A38): "tipo", "sujeto"; kinship stays.
  **cotilleo** -> chisme. **"Gamberros"** -> "Vándalos" (RUN-A141). "al uso",
  "ni de lejos", "las más de las veces" (DEC-0143) are peninsular.

### Calques the 2026-09-23 audit counted in books (class 4)

The Book rows of `docs/evidence/232/20260923-audit-parts/work/calq.tsv`; the list by
book is in Part 2.

- **English passive "ser + participio + por"** (94 books): active voice or
  "se" ("fuimos sorprendidos por una terrible tormenta" -> "nos sorprendió
  una terrible tormenta", bk_diary_sailor). A passive stays where Spanish
  itself would put the agent in the news (DEC-0248(2), "fui expulsado").
- **"asumir que"** for assume/suppose (10): "suponer", "dar por hecho".
  "asumir" stays for taking on a role or a responsibility.
- **"tomar lugar"** (7): "tener lugar", "ocurrir". **"ir a ser capaz de"**
  (3): "podrá". **"mirar como"** for "look like" (1): "parecer".
  **Pleonastic "yo"** (3): drop it unless it is contrastive.

### Sermon and archaic register (DEC-0158)

A book that reaches a batch in the archaic register follows the 36 Lessons
convention: a group addressed directly takes vosotros; a god or lord
addressed by an inferior takes the reverential vos; a superior to a mortal
and equals keep tú. "Thou" alone is not a reason for vos. The Lessons
themselves are in `variety-keep.txt` and yield no batch.

### Twins and copies

Books with identical English get identical Spanish (DEC-0143,
brief). `twins` is empty for books, so the pair must be matched by hand:
when both copies are in one run they are in different chunks written in
parallel, and the dispute review unifies them after the workflow (the
verifier of each says in `note` that the other copy exists). When the
other copy was already reviewed, copy its text and change only what the
English changes.

### Series set by run B03 (draft DEC-0283)

- **"the Great Sage"** (the Feyfolken teacher, Enchant1, Conjuration1-2,
  bookskill_enchant5) is "el gran sabio", never "gran vidente".
- **"the Potentate"** is an office: "el potentado Versidue-Shaie", lower
  case (GUIDELINES Names), in the 2920 volumes and every book that names
  him.
- **2920 datelines** are "10 de Caída de la Escarcha, 2920" (Calendar
  above), not "Día 10 de"; the series line stays "2920, El último año de
  la Primera Era".
- **"Crimson Plague"** is "la plaga carmesí", lower case, as the Tribunal
  spell "Plaga carmesí" and its dialogue.
- **"Old Barbyn's Farm"** is "la granja del viejo Barbyn".

### Series/terms set after B03 (terms heartland.place, hist.lore)

- **"the Hist"** is "los Hist" (plural agreement: "los Hist son",
  "de los Hist"; "el Hist" for one tree, "el árbol Hist" for "the
  Hist tree"), never "la Arboleda" or "los Arboleda". A real grove
  stays "arboleda". layers/core/terms `hist.lore`.
- **"the Heartland"** (Cyrodiil's central region) is "las Tierras
  Centrales", with capitals and agreement: "en las Tierras Centrales",
  "de las Tierras Centrales", "las Tierras Centrales del Este" (Eastern
  Heartland). Never "el Área Central". A lower-case "heartland" of
  another land ("the heartland of Morrowind") is a plain noun.
  layers/core/terms `heartland.place`.
- Both were swept through every record on 2026-09-24 (writer 27), so a
  unit's current Spanish already carries them.

### Series set by run B04 (DEC-0058; term prince-of-plots.epithet)

- **"Prince of Plots"** (Boethiah) is "Príncipe de las Conspiraciones",
  never "Intrigas" ("Father of Plots": "Padre de las Conspiraciones").
  Case by DEC-0244: a byname standing for the name keeps its
  capitals ("el llamado Príncipe de las Conspiraciones", "Boethiah
  (Príncipe de las Conspiraciones)"); in a list of descriptive
  appositions it is lower case, as Restoration4's council of princes
  ("Boethiah, príncipe de las conspiraciones; ... Molag Bal, príncipe de
  la ira").
- **2920 series**: "Castillo Giovese" (Long Blade2's English "Giovesse"
  is a one-off slip); "Paso Dorsza" (Speechcraft3's English "Dozsa");
  "Welleg" (Restoration4's "Wellig" twice); "Rijja" (Mercantile3's
  "Raja" once); the Emperor's line "ustedes los akavirianos tienen muchos
  movimientos vistosos, pero basta con que uno solo de nuestros golpes dé
  en el blanco para que todo se acabe para ustedes" (Long Blade2) is
  quoted verbatim in Short Blade3; the closing line is "El año continúa
  en <mes>." ("El año concluye en Estrella Vespertina." in Short Blade2);
  Short Blade3's datelines are Estrella Vespertina although its English
  says Sun's Dusk (upstream slip).
- **tsaesci** as a people is lower case, a race word ("los tsaesci de
  Akavir"; Spear2, Short Blade3); Tsaesci the land (bk_MysteriousAkavir
  "Tsaesci es 'Palacio de Víbora'") keeps its capital.
- **"Bone" (Medium Armor2-3)**: the armorer is Gorkith (the English
  alternates Gorkith/Gorklith; Gorkith is the form it gives when naming
  him); bonemold is "pasta de hueso" (DEC-0016).
- **"Earth Bones"** is "Huesos de la Tierra"; bk_AedraAndDaedra and
  bk_Aedra_Tarer_Unique carry one text.

### Series set by run B05 (terms stormcrown.epithet, straw.npc, darkmoor.place)

- **Stormcrown** (the Nords' name for Hjalti, glossing "Talos") is
  "Corona de Tormenta": bk_ArcturianHeresy "Talos, o Corona de Tormenta",
  the dialogue "Talos Corona de Tormenta" (Botas del apóstol, Morrowind
  and Tribunal). Never "Trueno-de-Tormenta", "Cúspide de Tormenta" or the
  English word.
- **Straw** (Barenziah's stable boy) and **Darkmoor** (Count Sven's
  county in Skyrim) stay in English in the Biography and the Real
  Barenziah books alike; never "Popote" (a drinking straw in Mexico) or
  "Páramo Oscuro".
- **Biography of Queen Barenziah**: each volume's title line repeats its
  name ("Biografía de Barenziah vol. I", "vol. II", "vol. III"); the
  byline is "por Stern Gamboge, Escriba imperial".
- **Ajira's reports**: both headings read "Informe de Ajira para ascender
  a oficial" ("Journeyman Report").
- **Beram's journals**: "rumblings" is "retumbos", the bugs are
  "sabandijas", the signature "capataz".
- **bk_ArcturianHeresy** set: "el Rey Sombrío", "Ysmir Hacedor de Reyes"
  (Kingmaker), "el Viento Gris", "el Gran Hrothgar" (as
  bk_fivesongsofkingwulfharth), "el Antiguo Consejo" (Elder Council, as
  the Brief History volumes).

### Series set by run B06 (draft DEC-0290, DEC-0291)

- **"dinastía", "familia"** before a dynastic name are common nouns, lower
  case: "la dinastía Septim", "la familia Septim", "la familia Lariat",
  "la dinastía coloviana", "la dinastía Anaquinine", "la familia real"
  (Royal Family). Never the English capitals. "el Imperio Septim" keeps its
  capital (a name). Swept through every record on 2026-09-24 (B06).
- **A Brief History of the Empire**: every volume and its _oh copy carry
  one text; the title line is "Breve historia del Imperio" in all eight
  (no "Una"), followed by "Primera parte" .. "Cuarta parte"; the prose says
  "tomo" for Volume ("el tomo I de esta serie", "el tercer tomo"); "the
  Sage X" is "el sabio X" (Montalius, Eraintine, Ugaridge); "la Edad
  Dorada"; "Isla Summerset"; "el Antiguo Consejo".
- **Wrathmen, Bonemen, Mistmen** (the Tel Fyr books) are "hombres de ira",
  "hombres de hueso", "hombres de bruma", lower case; "Blessed are the X"
  is "Bienaventurados los X".
- **"the Changed Ones"** is "los Transmutados", the name of bk_ChangedOnes
  ("Los transmutados"), in both Anuad books.
- **No-h's picture book** keeps "Boat Ack" verbatim; both copies one text.
- **bk_ChangedOnes**: "el Empeño Psijic" for "Psijic Endeavor".

### Series set by run B07 (draft DEC-0292, DEC-0293)

- **"Sobre Morrowind, la provincia imperial"**: the subtitle is a
  descriptive apposition, lower case, in the book and in every dialogue
  citation. Only Cyrodiil's byname is "la Provincia Imperial".
- **"La Casa de los Problemas"** is the name field and title line of both
  House of Troubles copies (a protected proper name inside a sentence-case
  title). The two copies carry one text. "god-king" is "dios-rey"
  ("dioses-reyes"), never "rey-dios".
- **"Breve historia del Imperio"** is how every other book cites the
  Brief History (bk_ILHermit_Page), never "Una breve".
- **bk_MysteriousAkavir**: "Palacio de la Serpiente" (Snake Palace), "Mil
  Islas de los Monos" (Thousand Monkey Isles), "hombres serpiente/mono"
  lower case.
- **Mount Dagoth-Ur** is "Monte Dagoth-Ur"; "el Monte de Dagoth-Ur" only
  where the English says "Mount of" (bk_RealBarenziah5).
- **Mages Guild ranks in bk_OriginOfTheMagesGuild**: Guildmagister is
  "magíster del Gremio", Palatinus is "el palatino", and Master of the
  Scrye is "maestro de videncia". The Imperial University's "Associate
  Scribe" is "escriba asociado" (associate.legacy).
- **Nocturnal** is "Nocturna" without an article, and "the Night Mistress"
  is "la Señora de la Noche". A Daedric "mistress" is "señora", not
  "maestra" (bk_InvocationOfAzura).

### Series set by run B08 (draft DEC-0294)

- **The Real Barenziah**: each volume's title line repeats its name, "La
  auténtica Barenziah vol. I" .. "vol. V" (the English "Part N" line is
  the same title, as the Biography does). "Milady" and
  "Milord" stay as vocatives with the capital; "Milady Queen" / "Milord
  King" are "Majestad"; Straw and Darkmoor in English; "Isla Summerset".
- **"Ring of the Ancestors"** is "Anillo de los Antepasados", capitalized
  as the English, before "Un-Clan-Bajo-Luna-y-Estrella", in books and
  dialogue alike. "House People" is "la gente de las Casas".
- **The Hunt books** (bk_PostingOfTheHunt, bk_TalMarogKersResearches):
  "la Caza", "la Caza Salvaje" (plural "Cazas Salvajes"), "la Lanza de la
  amarga piedad" (the item), "la Piel del salvador"; the ritual roles keep
  their capitals (Cazador, Liebre, Presa Inocente); "el maestro de la Caza"
  (an office, lower case).
- **bk_Yagrum's_Book** and **bk_Artifacts_Tamriel**: the title line of both
  is "Artefactos tamriélicos", following the English heading "Tamrielic
  Artifacts", which differs from both English names (a different title,
  not a translation drift); from "Cota de malla del señor" on, the Tribunal
  copy takes the B08 text. "resistir magicka" without the article (the
  spell term).
- **A title line that is a different English heading** keeps its own
  words (bk_a1_1_elone_to_Balmora "De Seyda Neen a Balmora por el
  camino"); the name wins only when the two are the same title.
- **Caius's package** (bk_a1_1_packagedecoded,
  bk_a1_1_directionscaiuscosades): "Su Majestad", "Su Soberanísima
  Majestad", "caballero andante", "Orden Imperial de los Espadas", the
  Blades rank "novato"; the letter keeps usted to Caius.

### Series set by run B09 (draft DEC-0295, DEC-0296)

- **The necromancer's Art** (the Corpse Preparation books) is lower case:
  "las artes de la necromancia", "nuestro arte", "nuestras artes", "el
  estudio de nuestro arte" (not "del Arte"); "nigromante(s)" lower case
  (a member noun). No English capital is copied onto a common noun
  (DEC-0290).
- **Corpse Preparation**: vol. I's _c and _o copies carry one text; the
  title lines are "Sobre la preparación del cadáver" / "Tomo uno", "Tomo
  dos", "Tomo tres" (words, not digits), against the short names
  "Preparación de cadáver vol. N" (a different English heading, DEC-0294).
- **Item lines take the record name verbatim**, capital included, even
  mid-line ("1 parte de Corazón de daedra", "Pétalos de verdeamarga",
  "Sales vacuas", "Azúcar lunar", "Flin"); the running prose around them
  is ordinary lower case. The ingredient is "Pétalos de verdeamarga"
  (ingred_bittergreen_petals_01 renamed in B09). "frasco" for flask
  (flask.legacy), never "matraz".
- **"El extraño"**: every copy of the prophecy (bk_a2_1_thestranger,
  bk_a1_4_sharnsnotes, Nibani Maesa's lines in topic "el Extraño") reads
  word for word the same, and a future "cuando" takes the subjunctive
  ("Cuando la tierra se quiebre, y los cielos se vuelvan negros, / Y los
  durmientes sirvan a las siete maldiciones"). "El extraño enfrenta muchas
  piedras de toque" keeps the topic link.
- **The Guild charters** (bk_charterFG, bk_charterMG): "Ley de Gremios"
  for the Guilds Act, "coliseos" for arenas, "el potentado
  Versidue-Shaie", title lines "Estatutos imperiales del Gremio de X",
  "Normas y procedimientos", "Requisitos de ingreso", "Solicitudes de
  ingreso", "provincia de Morrowind" lower case, magic schools lower case.
- **"Las Siete Visiones"** is the name of bk_a2_1_sevenvisions and the
  prophecy's title; the full heading "Las Siete Visiones de las siete
  pruebas del Encarnado".
- **"Breve historia de Morrowind"** (no "Una") is the book's name, title
  line and how every citation names it, as "Breve historia del Imperio"
  (layers/core/terms short-history-of-morrowind.book).
- **"Padre de las Conspiraciones"** for "Father of Plots"
  (bk_darkestdarkness; term prince-of-plots.epithet).

### Series set by run B10 (draft DEC-0297, DEC-0298)

- **The guides** (bk_guide_to_ald_ruhn, _balmora, _sadrithmora, _vivec,
  _vvardenfell) are one series: headings "Servicios", "Figuras notables",
  "Transporte" ("Viajes y transporte" where the English says "Travel and
  Transportation"); "sede de distrito" for "district seat"; "puerto de
  zancador de ciénagas"; "por un módico precio" for "for a modest fee";
  "Puerta Sur", "Puerta Oeste"; "administrador(a)" for a guild steward;
  "servidores" for retainers (retainer.legacy, never "vasallos"). Where
  the Vvardenfell guide repeats a city guide's English, it repeats its
  Spanish ("la población más grande", "alberga el Consejo Telvanni",
  "Cuartel Extranjero" for the English slip "Foreign Canton", "el
  Palacio de Vivec"). A book names the place; the dialogue twins keep
  "Cantón Extranjero" and "el palacio de Vivec" because of their
  hyperlinks (DEC-0163).
- **A scathe is an ashmire**: "cenagal" ("cenagal de cenizas" for
  ashmire); the Great Scathes of Molag Amur are "los Grandes Cenagales"
  (not "Brasas"). bk_poisonsong6 says "un enorme cenagal sin nombre",
  "rodear el cenagal".
- **Rank words after a hyphen** are lower case mid-sentence:
  "lord-hechicero", "lord-mago" (DEC-0046).
- **"Editorial de la Universidad de Gwylim"** for the University of
  Gwylim Press (bk_frontierconquestaccommodat, BookSkill_Athletics1).
- **A title line fuller than the name keeps its words**:
  bk_galur_rithari's_papers "Escritos privados de Galur Rithari, Boyante
  Armiger" against the name "Escritos de Galur Rithari" (DEC-0294).
- **Hetman Abelmawia** is "Cacique Abelmawia" (the NPC name; topic
  "cacique Abelmawia"), a signature capital included.
- **Prefixes join in lower case**: "protocyrodílicos", "protonórdicos";
  "nédicos" for Nedic.

### Series set by run B11 (draft DEC-0299)

- **The deeds** (bk_landdeed_hhrd, bk_landdeedfake_hhrd, bk_indreledeed;
  later bk_stronghold_c_hlaalu, bk_stronghold_ld_hlaalu, bk_widowdeed)
  share one formula: "Por la gracia de los ALMSIVI, señores y soberanos
  de todo" (lower case: "gracia" is a common noun and the style a
  descriptive apposition, DEC-0244; never "Gobernadores");
  "Sepan todos los dunmer por la presente que" for "Know all Dunmer by
  these words that"; "Sello del comprador", "Sello del vendedor", "Sello
  de los compradores" for Seal (never "Firma"). Where two deeds share
  English they share Spanish.
- **"muthsera"** is an honorific like "sera", lower case before a name
  ("el muthsera Rovone Arvel", "yo, muthsera Hlaalu Velanda Omani") and
  as a vocative mid-sentence ("¿Qué pasa, muthsera?"); a
  signature line keeps its initial capital.
- **Licences** (bk_arrilles_tradehouse, bk_hospitality_papers) repeat each
  other's legal sentences where the English repeats them: "por la gracia
  de todos los dioses rey de Morrowind, duque de Mournhold ...; defensor
  del pueblo y de la ley; leal servidor del ...", "ha otorgado fianza con
  sus fiadores ante nosotros, magistrados de paz de Su Majestad en dicho
  distrito, cuyos nombres se escriben más abajo", "Por tanto, nosotros,
  dichos magistrados de Su Majestad, por la presente autorizamos y
  permitimos a", "durante tres años completos contados desde hoy, o hasta
  la fecha que fijemos nosotros o alguno de nuestros colegas magistrados
  designados para ello", "con la condición de que, si ... no observa fiel
  y cabalmente ..., esta licencia cesará de inmediato y quedará del todo
  nula". Mouths are "vocales", Mage-Lords "lord-magos".
- **Kagrenac's books**: the two _excl copies carry one bracket sentence
  ("Este diario manuscrito está redactado en una escritura desconocida y
  en una lengua ignota...", "La portada, sin embargo, está rotulada con
  claridad en Aldmeris/Ald Aldmeris"); "Diarios de Kagrenac" is the title
  page (the topic). "abad de Holamayan" lower case in the Apographa
  brackets; "Sacerdotes Disidentes" keeps its capitals; "artífice de la
  magia" for Magecrafter, "sumo sacerdote" for High Priest; the Tools
  take the article ("el Guardamano Espectral", "el Quebrantador", "el
  Lamento").
- **Undead kinds** (bk_legionsofthedead): "espirituales, con carne y sin
  carne"; wraith "aparición", dwarven ghost "fantasma enano", as the
  undead topic lines; "Boyantes Armiger".
- **"mi bomboncito"** for Crassius Curio's "dumpling" (his dialogue), also
  in his play bk_lustyargonianmaid (the only volume).
- **Price and category lines** that are not item records take plain
  sentence case ("Bienes duraderos", "Productos de papel"); "Artefactos
  d." keeps the English abbreviation unexpanded.

### Series set by run B12 (draft DEC-0302)

- **One writer, one formula**: a letter writer who repeats an English
  formula in two books repeats one Spanish one. Irgola's "Sincerely, /
  Irgola the Pawnbroker" is "Atentamente, / Irgola el prestamista" in
  bk_notefromirgola and bk_notetovalvius.
- **"Dear Sir,"** is "Estimado señor:" (bk_notefromberwen,
  bk_notetovalvius); every salutation takes the colon, the closing line
  its comma.
- **Bashuk and Bugrol** (bk_notefrombashuk, bk_notefrombugrol): "jefes de
  ciudad" for "townbosses"; Bashuk "Te busco allá" (singular, as her
  dialogue), Bugrol "junto al árbol cerca de una roca y otra roca".
- **Confirmed forms**: "un pícaro como yo" (Nelos, as his dialogue);
  Taheritae's "la fuerza sin centro ni origen" as the Monomyth quotes it;
  "el sabio Taheritae", "Celarus el Sabio"; the kagouti title line
  "Notas - hábitos de apareamiento kagouti" (label plus the name).

### Series set by run B13 (draft DEC-0303)

- **Poison Song** (bk_poisonsong1-7): the title line of every volume is
  "Canción venenosa" / "Libro N", the name's words (the English heading
  "The Poison Song / Book N" is the same title as the name "Poison Song
  N"; DEC-0294). Series forms: kinship words lower case
  ("la tía Ulliah", "el tío Triffith"); "la Canción" with the capital
  (the motif), "la Canción Venenosa de Morrowind" as its full name
  (vol. VII); "Serjo" before a name, "serjo" and "kena" as
  vocatives ("Disculpe, kena", DEC-0299); "legado" for
  the ring Edebah calls Tay's "inheritance" (vols. III-V; "me había
  robado mi legado"); "iniciado veterano" for "senior initiate";
  "vivienda" for tenement; "blasón" for crest; "esfera de vidrio" for
  the glass globe, "esfera/orbe de cristal" where the English says
  crystal; "la señal de Retorno" for "the sign of Recall"; "cenagal"
  (DEC-0297); "Kena Gafrisi" (the English slip "Grafisi" once).
- **A book paragraph with a reviewed dialogue line's English takes that
  line's Spanish**: bk_provinces_of_tamriel (the province topic lines),
  bk_ordolegionis ("La Legión Imperial, el ejército más disciplinado y
  eficaz de la historia, se encarga de preservar la paz y de hacer
  respetar la ley en el Imperio.", 1620192062361913125).
- **The council yearbooks** (bk_redbook426, bk_BrownBook426; later
  bk_yellowbook426): the shared intro sentence "También da cuenta de los
  acontecimientos importantes del año y de las resoluciones que tomó el
  consejo."; "por la gracia de Almsivi" lower case (DEC-0299);
  "provincia de Morrowind", "distrito de Vvardenfell" lower case.
- **Daedra names**: "Nocturna" (bk_onoblivion; bk_BookOfDaedra and
  bk_Yagrum's_Book changed by hand); "Puerto-Helado" (Coldharbour, as
  BookSkill_Restoration4); "Sombra de la Luna"; "el Padre de los Hombres
  Bestia" (bk_BookOfDaedra).
- **Berry** (Barenziah's alias) stays in English like Straw, in
  bk_realbarenziah2 and bk_RealBarenziah1 (by hand; "Churri" dropped).
- **Confirmed forms**: "Mapa de la Montaña Roja de un Boyante Armiger"
  (the fuller heading); "Ciudadela X"; "el Numidium, el falso autómata";
  "Heirographa" as bk_progressoftruth spells it; "Taberna de Vos";
  "Gran Bretonia" for the book's "Greater Bretony" (the dialogue's
  "Betony" keeps "Gran Betania").

### Series set by run B14 (draft DEC-0304)

- **"la Sociedad Imperial"** (Rolard Nordssen's "the Imperial Society",
  "the Society") keeps its capitals: a named learned body
  (layers/core/tables/proper-nouns.tsv phrase row). The dialogue's "sociedad
  imperial" (1805, 3167) is a common noun and stays lower case.
- **A book that quotes another reviewed book** takes its wording and
  capitals and changes only what its own English drops:
  bk_truenatureoforcs "cuyo dominio es el amparo de los despreciados y
  los marginados, el Juramento Solemne y la Maldición Sangrienta" (no
  "guardián de", as the English has no "keeper of"), as
  bk_BookOfDaedra. "Old Knocker" is "el Viejo Noqueador"
  (bk_fivesongsofkingwulfharth, bk_varietiesoffaithintheempire). The
  title line keeps "La verdadera naturaleza de los orcos" against the
  31-character name (DEC-0214).
- **The stronghold deeds** (bk_stronghold_c_hlaalu,
  bk_stronghold_ld_hlaalu) extend the DEC-0299 formula: "Su
  Excelencia, el duque de Vvardenfell" for "His Grace", "En fe de lo
  cual firmo al pie" for "Witness my hand below", "Sello de la parte
  compradora" where the buyer is the player (unmarked, DEC-0265(1)),
  "Sello del vasallo" (masculine generic, 243: no natural
  unmarked form), "nulo y sin efecto", "hombres de armas y servidores".
- **A misspelt NPC name in a book's English** takes the NPC record's
  name: "Muvrulea" (bk_shalitjournal_deal's "Mulvrulea"), "Teruise
  Girvayne" (bk_seydaneentaxrecord's "Terurise Grivayne").
- **bk_uleni's_papers** parodies bk_hospitality_papers and takes its
  legal frame ("Por cuanto", "la muthsera maestra", "lady-maga" beside
  "lord-mago", "prefecto de hospitalidad", "antedicha ciudad",
  "Firmado:"); "Lord alta inspectora de posadas" keeps the joke.
- **Vampires of Vvardenfell**: "Tomo I" / "Tomo II" under the title
  line "Vampiros de Vvardenfell"; "Clan Berne", "vampiros Aundae",
  "linaje Quarra" (the faction names), "no-muertos".
- **Confirmed forms**: "Pasamuros" (the lost spell Passwall, no
  record); "Su Reverendísima" for "his Reverend Honor"; "gran
  archiordenanza supremo" for "Lord High Archordinator" (DEC-0233);
  "la Orden de los Espadas"; "piedad" in the Redoran triad
  "deber, seriedad y piedad"; "dulcamara" for Nightshade beside
  Bloodmoon's "belladona"; "la Falla de Vvardenfell" (Vvardenfell
  Rift); "Diez Peniques" (Tuen Panai's nickname).

### Series set by run B15 (term mane.title; layers/core/tables/proper-nouns.tsv)

- **"the Mane"** (the Khajiit spiritual leader) is **"la Melena"**
  (owner, 2026-09-28): the feminine noun with its article whatever the
  holder's sex, feminine agreement ("la mismísima Melena" for "the Mane
  itself"), capital as a title. Never "el Melenas" or "Mane". layers/core/terms
  `mane.title`.
- **The catalogue of gods** (bk_varietiesoffaithintheempire): "God of X"
  parentheticals lower case ("dios dragón del tiempo", "el dios
  bandido"); bynames keep capitals and are table rows: "el Dios Ausente"
  (the Missing God), "Madre Morrowind", "Devorador del Mundo",
  "Matadioses", "Papá Alto" (Tall Papa; never "Alto Papa"), "el Nacido
  de Dragón", "Pueblo Transmutado", "el Empeño Psijic", "las Lejanas
  Costas", "Heredero del Trono de los Reyes Cercenados", "dioses-reyes".
  "la anticipación de X" lower case, as bk_anticipations. "el Conflicto
  akaviriano" (the Akaviri Trouble).
- **"Amuleto de los Reyes"** (the Amulet of Kings) with capitals, a named
  artifact with no record (DEC-0294).
- **"Danza de las Dos Lunas"** for "Two-Moons Dance" (the Riddle'Thar,
  and the hand-to-hand school of bookskill_hand to hand5).
- **"Cuentos y Velas"** for the holiday "Tales and Tallows" (Palla I and
  II).
- **Deeds**: bk_widowdeed takes the DEC-0299/304 formula; "Sello del
  cacique Abelmawia" lower case (a rank before a name; only a bare
  signature line keeps "Cacique"); "Con el refrendo de" for "Attested
  by"; "Lord de Gnisis" as the loan title.
- **Yearbooks**: bk_yellowbook426 follows bk_redbook426's layout and its
  twin line "El rey Hlaalu Athyn Llethan, alto consejero y Lord de
  Morrowind"; a landed lordship keeps the loan title ("Lady de Maar Gan",
  "Lady de la plantación Omani").
- **Gender the English does not give stays unmarked**: "Ruego por el alma
  sabia" (bk_words_of_the_wind, "the wise one").
- **A named spell with no record** takes sentence case with its capital:
  "la Nube vampírica" (bookskill_destruction2); an effect or a generic
  spell stays lower case ("la levitación", "rayo eléctrico").
- **Confirmed forms**: "Vampiros de Vvardenfell / Tomo II"; "Mephala de
  las Manos Negras"; "la Celosía Lunar"; Azurah "el anochecer y el
  amanecer"; "Madre Fadomai"; "Editorial de la Universidad de Gwylim"
  (the English "Gwilym"); "brujas de la Frontera" (Reachmen, as "hombres
  de la Frontera"); "el Rey Sombrío"; "Eldengrove" kept in English;
  "homunculosos" (Schiavas's malapropism); "piel blanda" (smoothskin).

### Series set by run B16 (draft DEC-0307)

- **"caretaker"** in the Charwich-Koniinge letters (bookskill_unarmored2,
  BookSkill_Mysticism5, bookskill_hand to hand3 and 4) is **"cuidador"**
  ("el cuidador del cementerio", "el cuidador licántropo"), as the
  Tribunal class Caretaker; never "vigilante" (a watchman).
- **bookskill_illusion1** "unhatch whatever other plots you have": an
  order to call them off, "deshaz cualquier otra conspiración que hayas
  urdido"; not "urde" (a dare, the sense reversed).

### Series set by run B17 (proper-noun rows Comisión de la Construcción, Voz del Pueblo; DEC-0307 for the letters)

- **"the Building Commission"** of A Dance in Fire is a named company:
  "la Comisión de la Construcción de Atrius", "la Comisión de la
  Construcción de Lord Vanech", "la Comisión" for the company; generic,
  indefinite or plural uses ("una comisión de construcción imperial")
  stay lower case. proper-nouns row "Comisión de la Construcción".
- **"the Voice of the People"** (the Silvenar's byname) is "la Voz del
  Pueblo"; proper-nouns row.
- **sc_Indie** "my trusty leather" is "mi fiel armadura de cuero": leather
  is an armor class in Tamriel; never bare "cuero" (Mexican slang for an
  attractive person), "chamarra" or "chaqueta".

## Part 2. Queued fixes by book (STATUS since 2026-09-10)

Plan row and run are for `sh tools/runs/make_book_units.sh` (24 plan
rows per run; run B03 is rows 49-72). "(calq)" marks the class-4 audit
flag; the classes are in Part 1. The English settles every item below.

### Run B03 (rows 49-72)

- **BookSkill_Armorer2** (49): calq passive.
- **BookSkill_Block1** (56): calq "tomar lugar". Keep "ordenanzas y
  Boyantes Armiger" (RUN-A66, DEC-0233) and the verse lines RUN-A58 fixed.
- **BookSkill_Conjuration1** (60): magic schools lower case (DEC-0250);
  calq "asumir que". "arcipreste" is already in (RUN-A70).
- **BookSkill_Conjuration3** (62): calq passive.
- **BookSkill_Destruction5** (64) and **BookSkill_Destruction5_open** (65):
  identical English, Spanish differs (audit class 2): both end with one
  text. Brief item for _open: "un simple camiseta" (agreement) and "Sus
  caballos" for "Their horse". Both calq passive.
- **BookSkill_Enchant1** (66): magic schools; calq passive.
- **BookSkill_Enchant2** (67): magic schools.
- **BookSkill_Heavy Armor2** (68): magic schools; calq passive.
- **BookSkill_Light Armor1** (70): calq passive.
- **BookSkill_Long Blade1** (72): calq "ir a ser capaz", passive.
- No batch (variety-keep, 36 Lessons): Armorer3 (50), Armorer4 (51),
  Armorer5 (52), Athletics3 (53), Blunt Weapon5 (59).

### Run B04 (rows 73-96), done

- **BookSkill_Marksman2** (74, B04): Scotti's "¡Gamberros!" -> "¡Vándalos!"
  (RUN-A141); calq "mirar como", passive.
- **BookSkill_Mysticism2** (78, B04), **BookSkill_Restoration5** (82, B04):
  magic schools.
- **BookSkill_Speechcraft3** (89, B04): "¡No sé de qué se trata todo esto,
  pero yo no he hecho nada!" -> "¡No sé qué es todo esto, pero yo no he
  hecho nada!"; calq passive.
- **bk_aedraanddaedra** (94, B04) and **bk_aedra_tarer_unique** (95, B04):
  copies that differ; one text.
- **bk_affairsofwizards** (96, B04): calq "asumir que".

### Run B05 (rows 97-120), done

- **bk_AnnotatedAnuad** (101, B05): "los tsaesci de Akavir" lower case.
- **bk_BiographyBarenziah3** (114, B05): "la Restauración" (historical)
  keeps its capital; calq passive.

### Run B06 (rows 121-144), done

- **bk_briefhistoryempire1-4** and **_oh** (123-130, B06): one text per
  pair; "habían hecho estragos sin que nadie les hiciera frente" for "had
  raged unchallenged" (vol. 4); "glorificar Tamriel" kept (W01).
- **bk_briefhistoryofwood** and **_01** (131-132, B06): one text.
- **bk_ChangedOnes** (139, B06): "Príncipe de las Conspiraciones".
- **bk_ChildrensAnuad** (141, B06): bk_AnnotatedAnuad's text, "los tsaesci
  de Akavir".

### Run B07 (rows 145-168), done

- **bk_houseoftroubles_c** and **_o** (151-152, B07): one text; the
  queued meaning fixes, "pone a prueba" x3, "la Prueba", "dios-rey".
- **bk_InvocationOfAzura** (155, B07): "Fuego del Hogar".
- **bk_LivesOfTheSaints** (156, B07): "el Capitán", "el Peregrino", and
  the patronage lists in lower case with articles.
- **bk_Mysticism** (159, B07): magic schools lower case.
- **bk_NerevarMoonandStar** (161, B07): "la gente de las Casas".

### Run B08 (rows 169-192), done

- **bk_PilgrimsPath** (169, B08): "aceptará una espada larga de plata
  común".
- **bk_RealBarenziah5** (171, B08): "Su mirada se quedó en blanco", "¿Pesar?
  Sí. Pesar."; Straw kept.
- **bk_Yagrum's_Book** (185, B08): calq passive; first of the pair.
- **bk_a1_1_packagedecoded** (190, B08): "Su Majestad", "caballero andante".

### Run B09 (rows 193-216), done

- **bk_a1_4_sharnsnotes** (193, B09): "Las siguientes son notas" gone;
  "Las Siete Visiones de las siete pruebas del Encarnado"; "dan por hecho"
  for assume; the three "honrar" of W01 kept; the Stranger verses as the
  dialogue.
- **bk_a2_1_sevenvisions** (195, B09): heading and quote "Las Siete
  Visiones de las siete pruebas del Encarnado"; name "Las Siete Visiones";
  the sixth trial as dialogue 15906308612994716580.
- **bk_bartendersguide** (200) and **_01** (201, B09): one text; item lines
  with record names.
- **bk_charterMG** (203, B09): magic schools lower case.
- **bk_clientlist** (204), **bk_contract_ralen** (205, B09): item lines
  with record names.
- **bk_corpsepreperation1_c** (206) and **_o** (207, B09): one text.
- **bk_darkestdarkness** (210, B09): "Padre de las Conspiraciones".

### Run B10 (rows 217-240), done

- **bk_formygodsandemperor** (224, B10): magic schools lower case;
  "glorificar" kept (W01); "las Búsquedas del oráculo" (the topic).
- **bk_great_houses** (234, B10): "tabernas y gremios de artesanos".
- **bk_frontierconquestaccommodat** (227, B10): "suponer" for assume.

### Run B11 (rows 241-264), done

- **bk_letterfromllaalam** (257) and **bk_letterfromllaalam2** (258, B11):
  one text; category lines in sentence case.
- **bk_madnessofpelagius** (260, B11): calques; "la dinastía Septim".
- **bk_indreledeed** (244, B11): "Velando" -> Velanda (brief).

### Run B12 (rows 265-288), done

- **bk_notefrombildren** (269) and **bk_notefromferele** (272, B12): item
  lines "Liquen verde", "Cieno".
- **bk_notefromberwen** (268, B12): calq "asumir que".

### Run B13 (rows 289-312), done

- **bk_pillowinvoice** (293, B13): item line "Almohada".
- **bk_realbarenziah2** (305, B13): "les encontró" -> "los encontraba";
  calq passive.
- **bk_poisonsong6** (299, B13): "cenagal", "cenagal de cenizas".
- **bk_realbarenziah2-3** (305-306, B13): Straw and Darkmoor in English;
  bk_realbarenziah4 (307) is keep-listed and already has them.
- **bk_onoblivion** (289, B13): "el Padre de los Hombres Bestia", as
  bk_BookOfDaedra; calq.
- Calq rows 295 bk_poisonsong2, 296 bk_poisonsong3, 298 bk_poisonsong5,
  303 bk_provinces_of_tamriel, 306 bk_realbarenziah3.

### Run B14 (rows 313-336), done

- **bk_shalitjournal_deal** (317, B14): "entrometidos" for "meddlesome
  folk".
- **bk_sharnslegionsofthedead** (318, B14): bk_legionsofthedead's B11
  text plus the bracket line.
- **bk_stronghold_c_hlaalu** (324), **bk_stronghold_ld_hlaalu** (325,
  B14): the deed formula.
- **bk_thelostprophecy** (328), **bk_thesevencurses** (329, B14): "abad
  de Holamayan" lower case; the Lost Prophecy verse as its dialogue quote.
- **bk_truenatureoforcs** (333, B14): Malacath's line as bk_BookOfDaedra.
- Calq rows 321 bk_specialfloraoftamriel, 333 bk_truenatureoforcs.

### Run B15 (rows 337-360), done

- **bk_vampiresofvvardenfell2** (337, B15): vol. I's forms ("Tomo II").
- **bk_varietiesoffaithintheempire** (338, B15): descriptive epithets lower
  case, "dioses-reyes", "el Empeño Psijic", "el Nacido de Dragón",
  "Reyes Cercenados" (proper-nouns row "Reyes Divididos" removed), "la
  Melena"; the god-king.legacy exception removed.
- **bk_wherewereyoudragonbroke** (341, B15): "los nigromantes" lower case
  in the speaker label; "la Melena", "Amuleto de los Reyes".
- **bk_widowdeed** (342, B15): the deed formula, "Sello del cacique
  Abelmawia".
- **bk_yellowbook426** (346, B15): "por la gracia de Almsivi", redbook's
  layout and Llethan line.
- **bookskill_destruction1** (355), **bookskill_destruction2** (356),
  **bookskill_enchant3** (359, B15): magic schools lower case, "Es
  destrucción."
- Calq rows 337, 350 axe2, 351 block2, 353 blunt weapon3, 356
  destruction2, 358 destruction4.

### Run B16 (rows 361-384), done

- **bookskill_hand to hand1** (362): "el Peregrino", "el Capitán".
- **bookskill_hand to hand3** (364), **bookskill_hand to hand4** (365):
  "cuidador"; BookSkill_Mysticism5 (spell-nofix) by hand likewise.
- **bookskill_hand to hand5** (366): "la mismísima Melena", "Danza de las
  Dos Lunas"; BookSkill_Athletics2 (spell-nofix) "la cólera de la Melena"
  by hand; both `mane.title` exceptions removed.
- **bookskill_illusion1** to **5** (370-374): magic schools; illusion4
  "Cuentos y Velas"; illusion5 "¿Qué significa todo esto, señor?".
- **bookskill_long blade3** (376, keep-listed): "rey Tsaesci",
  "serpientes Tsaesci" were already lower case in src.
- **bookskill_mercantile2** (384): "Uriel, dándose cuenta" gone.
- Calq rows 365, 366, 378, 380, 383.

### Run B17 (rows 385-408), done

- **bookskill_mercantile4** (385), **bookskill_mercantile5** (386): A
  Dance in Fire ch. 6 and 7; "Comisión de la Construcción de Lord Vanech"
  with capitals; "Voz del Pueblo".
- **bookskill_mysticism1** (388), **bookskill_sneak1** (397),
  **bookskill_speechcraft2** (401), **bookskill_unarmored2** (404): the
  queued items. BookSkill_Athletics2 (ch. 3, by hand) and
  BookSkill_Marksman2 (ch. 5): "Comisión de la Construcción".
- **sc_Indie** (408): "mi fiel armadura de cuero".
- **bookskill_restoration1** (389): deferred, see "Later runs".
- Calq rows 385, 387, 393, 394, 403, 407.

### Run B18 (rows 409-432), done

- Scrolls only, nothing queued. **sc_daerirsmiracle** (430) and its twin
  **sc_cureblight_ranged** (429) share every line but the heading and
  "me/te purifico": "Por quien estuvo primero en las aguas profundas".
  "una que otra" (sc_Tyronius), "Debes saber" (sc_Malaki).

### Run B19 (rows 433-456), done

- Scrolls only, nothing queued; all 24 accepted. Their texts are
  arbitrary in the English (sc_firstbarrier, fourthbarrier, flamebane,
  frostbane, flameguard and frostguard all say "WOE UNTO YOU"), not a
  series. **sc_elementalburstfire** (440) repeats the Morag Tong writ
  text, now "Queda señalada para su ejecución honorable la persona arriba
  mencionada, conforme a la tradición y la práctica legítimas del gremio
  de la Morag Tong. El portador de este documento inapelable tiene
  licencia oficial para dar muerte a dicha persona." The writs (writ_*,
  later in the plan) still read "ha sido
  condenada a honorable ejecución..." and take this form in their run.

### Run B20 (rows 457-480), done

- Scrolls only, nothing queued; all 24 accepted, one changed:
  **sc_icarianflight** (469) "DE LA TIERRA AL ÉTER... Y DE REGRESO."
  ("AETHER"). The grey* scrolls are "WOE UPON YOU", "¡AY DE TI!".

### Run B21 (rows 481-504), done

- Scrolls only, nothing queued; all 24 accepted unchanged.

### Run B22 (rows 505-528), done

- Scrolls only, nothing queued; all 24 accepted, 5 changed: "BEHOLD!" is
  "¡CONTEMPLA!" (no vosotros; sc_summonflameatronach,
  sc_summongoldensaint), "¡EL POLVO ME SERVIRÁ!" takes its accent
  (sc_summonskeletalservant, sc_supremedomination, sc_taldamsscorcher).

### Run B23 (rows 529-552), done

- **writ_baladas** .. **writ_therana** (540-552): the B19 writ body,
  verbatim. **writ_navil** is plural ("Quedan señaladas ... las personas
  arriba mencionadas ... dichas personas") and its header is "Navil y
  Ranes Ienith" (the English "Ranis" is a slip; DEC-0304).
  **writ_varro**, **writ_vendu**, **writ_yasalmibaal** (B24) and
  **writ_alen**, **writ_berano**, **writ_hloggar** (later) take the same
  body; the target-name header is the only line that varies.

### Run B24 (rows 553-579), done, the last required run

- Writs as in B23; writ_vendu plural; the three Tribunal writs say "en
  nombre del rey Hlaalu Helseth" (their English). book_dwe_* keep one
  frame. bk_custom_armor: materials lower case, armor names verbatim.
  bk_commontongue and bk_commontongue_irano: one text, "exenciones a la
  importación". "Ebonheart", never "Ciudad de Ébano". bk_artifacts_tamriel
  "la sabiduría tamriélica" (DEC-0297; term tamrielic-lore.book).

### Later runs

- **Found in run B17** (series above): **bookskill_restoration1** (389,
  done by hand in B25): a safety classifier stopped both its writer and its
  verifier, so B17 left it unchanged. Known defects: "Estás bastante loco"
  reverses "You're quite sane"; the curly quotes need the raya; the "Y."
  line drops "until"; Siyasat is female but is "su vecino". Each English
  dialogue line opens with the next letter of the alphabet; keep that where
  Spanish allows. Title "A contrapelo" (DEC-0157).
- **Found in run B16** (series above): **bookskill_unarmored2** (404,
  done in B17): "cuidador" at its 8 "caretaker" sites.
  **BookSkill_Mysticism5** (spell-nofix, by hand, done in B17): the series
  forms "13 de Última Semilla", "Mi querido Koniinge:", "T amgo,". B17
  was re-extracted and re-run; its 2026-09-28 batches are kept in
  tmp/batches-b17-20260928/ and were not applied.

- **Found in run B15** (series above): **bookskill_hand to hand5** (366,
  done in B16): "El mismo Mane" -> "la mismísima Melena" (owner;
  term mane.title), and "Two-Moons Dance" -> "Danza de las Dos Lunas" in every use
  (the temple in Torval, its masters, "the Two-Moons"); remove the
  layers/core/terms `mane.title` exception for this record in the same commit
  (lint reports it stale once fixed). **BookSkill_Athletics2**
  (spell-nofix, by hand, done in B16): "la cólera de Mane" -> "la cólera de la
  Melena", and remove its `mane.title` exception likewise.
  **bookskill_illusion4** (373, done in B16): "Cuentos y Sebos" (twice) ->
  "Cuentos y Velas", as Palla II. **bk_manyfacesmissinggod**
  (variety-keep, Part 3): copies bk_varietiesoffaithintheempire's B15
  text where the English is the same, not the reverse.

- **Found in run B14** (series above): **bk_vampiresofvvardenfell2**
  (337, done in B15): vol. I's forms ("Tomo II", "Clan Berne", "vampiros
  Aundae", "linaje Quarra", "no-muertos"). **bk_widowdeed** (342, done in B15):
  the stronghold deeds' forms where its English matches them. Seen, not
  changed: the topic "Las Siete Maldiciones" and the dialogue that cites
  the book so keep the capitals (the topic id); the book's name is "Las
  siete maldiciones".

- **Found in run B13** (series above): **bk_yellowbook426** (346, done in B15):
  "por la gracia de Almsivi" lower case, as bk_redbook426 (not "Gracia");
  its list layout follows bk_redbook426 and bk_BrownBook426.
  **bk_Artifacts_Tamriel** (558, B24): "la daedra Nocturna" (was
  "Nocturnal"), as bk_Yagrum's_Book. **bk_truenatureoforcs** (333, B14):
  its quote of Malacath takes bk_BookOfDaedra's current wording ("cuyo
  dominio es el amparo de los despreciados y los marginados", "el
  Juramento Solemne", "la Maldición Sangrienta"; done in B14); the B05 item below
  quotes truenatureoforcs's own old text, not bk_BookOfDaedra.
- **Found in run B11** (series above): **bk_sharnslegionsofthedead**
  (318, done in B14): the same English as bk_legionsofthedead plus the line
  "[Sharn gra-Muzgob's personal copy.]"; copy bk_legionsofthedead's B11
  text and translate only that line. **bk_stronghold_c_hlaalu** (324),
  **bk_stronghold_ld_hlaalu** (325, done in B14) and **bk_widowdeed** (342, done in B15):
  the deed formula ("Por la gracia de los ALMSIVI, señores y soberanos de
  todo", "Sepan todos los dunmer por la presente que", "Sello del
  vendedor/comprador"). **bk_thelostprophecy** (328) and
  **bk_thesevencurses** (329, done in B14): the Apographa bracket "abad de
  Holamayan" lower case, as bk_kagrenac'stools.
- **Found in run B10** (series above): **bk_poisonsong6** (299, done in B13):
  its scathe is already "cenagal" (changed in B10); keep "cenagal de
  cenizas" and "cenagal". **bk_widowdeed** (342, done in B15): "Firma de Hetman
  Abelmawia" -> "Cacique Abelmawia".
- **Found in run B09** (series above): **bk_wherewereyoudragonbroke**
  (341, done in B15) writes the speaker label "Mannimarco, Dios de los Gusanos,
  los Nigromantes:" with the capital; check it against the lower-case
  "nigromantes" rule (bk_ArkayTheEnemy, variety-keep, has "los
  Nigromantes" too, by hand).
- **Found in run B07** (series above): **bk_varietiesoffaithintheempire**
  (338, done in B15): "reyes-dioses" -> "dioses-reyes" (god-king.legacy; its
  god-king.legacy exception in layers/core/terms goes when it is fixed).
- **Found in run B06** (series above): **bk_varietiesoffaithintheempire**
  (338, done in B15): "el Propósito Psijiic" -> "el Empeño Psijic" ("Psijic
  Endeavor", as bk_ChangedOnes).
- **Found in run B05** (series above): **bk_realbarenziah5** (171, done in B08), **bk_realbarenziah2-4**
  (305-307, done in B13): keep Straw and Darkmoor in English. **bk_onoblivion**
  (289, done in B13) "el Padre de los Hombres-bestia" and **bk_truenatureoforcs**
  (333, done in B14), which quotes Malacath's line of bk_BookOfDaedra ("el voto
  del juramento, y la maldición de la sangre"): both follow
  bk_BookOfDaedra's reviewed wording.
- **Found in run B04** (series above): **bk_a1_4_sharnsnotes**
  (193, done in B09): the calque "Las siguientes son notas" (Huleeya's notes now
  open without it). **bk_darkestdarkness** (210, done in B09): "Padre de las
  Intrigas" -> "Padre de las Conspiraciones". **bookskill_long blade3**
  (376, done by B16): "rey Tsaesci", "serpientes Tsaesci" lower case.
  **bookskill_speechcraft2** (401, done in B17): Potema's speech repeats
  Speechcraft1's; match its reviewed wording ("Es creencia popular" for
  "is popularly believed").
- **bk_notefrombildren** (269), **bk_notefromferele** (272, done in B12),
  **bk_pillowinvoice** (293, done in B13): item lines (brief).
- **bk_realbarenziah2** (305, done in B13): "les encontró" left by RUN-A56 (referents
  unclear; lo/los if direct object); calq passive.
- **bk_shalitjournal_deal** (317, done in B14): "lugareños curiosos" for
  "meddlesome folk".
- **bk_thelostprophecy** (328, done in B14): "Sino un nacido de Dragón y marcado por
  la estrella" stays (descriptive); quoted verbatim by dialogue
  1900326399200225427, so any change goes to both. Calq passive.
- **bk_varietiesoffaithintheempire** (338, done in B15): descriptive epithets lower
  case ("Dibella (diosa de la belleza)", "dios de la sabiduría y la
  lógica", "Zenithar (dios del trabajo y el comercio, dios mercader)");
  "(Talos, el Hijo del Dragón)" -> "el Nacido de Dragón"; "Heredero del
  Trono de los Reyes Divididos" -> "Reyes Cercenados" ("Sundered Kings"),
  and in the same commit remove the `layers/core/tables/proper-nouns.tsv` row "Reyes
  Divididos" (orchestrator). Calq passive.
- **bookskill_destruction1** (355, done in B15): "Es Destrucción." (Vides's line, a
  discipline) lower case. **bookskill_destruction2** (356, done in B15): magic
  schools (26, the Bero rebuttal); calq passive.
- **bookskill_enchant3** (359, done in B15): magic schools.
- **bookskill_hand to hand1** (362, done in B16): "San Veloth el peregrino
  apareció", "San Nerevar el capitán apareció" -> "el Peregrino", "el
  Capitán"; calq passive.
- **bookskill_illusion1** to **4** (370-373, done in B16): magic schools; 2 and 3
  calq passive.
- **bookskill_illusion5** (374, done in B16): "¿De qué se trata todo esto, señor?"
  -> "¿Qué significa todo esto, señor?" ("What is this all about, sir?");
  the quote marks follow the brief (raya or straight quotes, no curly).
- **bookskill_mercantile2** (384, done in B16): "Uriel, dándose cuenta" for "Uriel,
  on cue".
- **bookskill_mysticism1** (388, done in B17): magic schools.
- **bookskill_sneak1** (397, done in B17): "los castigados y deshojados árboles del
  invierno" for "the haunted, leafless trees of winter" -> "embrujados" /
  "fantasmales".
- **bookskill_speechcraft2** (401, done in B17): "una llamada de atención" (a
  rebuke) for "a call to action"; "Es popularmente conocido" for "is
  popularly believed".
- **sc_icarianflight** (469, B20): takes the reviewed text of its twin
  sc_savagetyranny (run B02, Bloodmoon 21_Book.json): heading "DE LA TIERRA
  AL ÉTER... Y DE REGRESO.", not "DESDE LA TIERRA HASTA EL AIRE...Y
  VOLVER.".
- **bk_Artifacts_Tamriel** (558, B24): copy bk_Yagrum's_Book's B08 text
  from "Cota de malla del señor" on (brief); title line "Artefactos
  tamriélicos"; calq passive.
- **bk_diary_sailor** (566, B24): calq passive ("fuimos sorprendidos por una
  terrible tormenta" -> "nos sorprendió una terrible tormenta").
- **Calq-only books** (no other queued fix), by plan row: 75 medium armor2,
  76 medium armor3, 85 short blade3, 86 sneak2 (asumir), 87 spear2, 88
  speechcraft1, 100 bk_ancestorsandthedunmer, 101 bk_annotatedanuad, 103
  bk_anticipations, 104 bk_arcturianheresy, 113 bk_biographybarenziah2,
  170 bk_postingofthehunt, 177 bk_shorthistorymorrowind, 209
  bk_corpsepreperation3_c, 221 bk_firmament, 227
  bk_frontierconquestaccommodat (asumir), 233 bk_graspingfortune (ir a ser
  capaz, passive), 239 bk_guide_to_vvardenfell, 260 bk_madnessofpelagius (done in B11),
  268 bk_notefromberwen (asumir, done in B12), 289 bk_onoblivion (done in B13), 295 bk_poisonsong2
  (tomar lugar, done in B13), 296 bk_poisonsong3 (done in B13), 298 bk_poisonsong5 (done in B13), 303
  bk_provinces_of_tamriel (done in B13), 306 bk_realbarenziah3 (done in B13), 321
  bk_specialfloraoftamriel (done in B14), 333 bk_truenatureoforcs (done in B14), 337
  bk_vampiresofvvardenfell2 (done in B15), 350 axe2 ("Pero tío" is Torik's uncle and
  stays, RUN-A38; done in B15), 351 block2 (done in B15), 353 blunt weapon3 (done in B15), 358 destruction4 (done in B15), 365 hand to
  hand4 (asumir, done in B16), 366 hand to hand5 (tomar lugar, done in B16), 378 marksman3 and 380
  marksman5 (passive, tomar lugar, done in B16), 383 mercantile1 (asumir, done in B16), 385
  mercantile4, 387 mystery5, 393 security2, 394 security4, 403 unarmored1,
  407 note_peke_utchoo (ir a ser capaz) (385-407 done in B17). All "passive" unless marked;
  bookskill_* ids written without the prefix.

## Part 3. Queued books the remaining plan will not reach

These need a separate small sweep by hand (the keep-listed ones are never
edited by a script; DEC-0047/158 keep their register):

- **Done units (plan rows 1-48):** BookSkill_Alchemy1 (38) and
  BookSkill_Alteration1 (43): magic schools lower case.
- **variety-keep or spell-nofix, with a specific queued fix:**
  bk_varietiesoffaithintheempire is in the plan, but its sibling
  **bk_manyfacesmissinggod** is keep-listed: descriptive epithets lower case
  (DEC-0244), calq passive; since run B15 it copies
  bk_varietiesoffaithintheempire's reviewed text where the English is the
  same (the Lorkhan paragraph, "Tantán de la Perdición", "Espíritus
  Primigenios", "Lejanas Costas") and writes "Papá Alto" for every "Alto
  Papa" (proper-noun row Papá Alto). **bookskill_sneak3**: epithets (RUN-A95), calq
  passive. **bookskill_blunt weapon4**: "y parece que consume demasiado
  tiempo" for "and looks that linger too long" (miradas). **bookskill_speechcraft5**:
  "Por la palabra sugiero la muerte" for "By the word I mean the dead".
  **bk_SaryonisSermons** and **bk_saryonisermonsmanuscript** (same text):
  "incluso a mis enemigos" -> "incluso de mis enemigos"; the Grace of
  Generosity -> "Ni atesoraré ni robaré, ni me cargaré de tesoros sin
  provecho, sino que compartiré con largueza entre casa y hogar" (the
  Tribunal greeting 5378100243758524, the shrine scripts and Ienas Sarandas
  already say it). **bk_airship_captains_journal** (spell-nofix): "la nave
  había virado hacia Solstheim" for "had drifted over Solstheim" -> a drift
  word ("la nave ya había derivado sobre Solstheim"); calq "asumir que".
  **bookskill_spear5**: "el número del límite de su mundo" -> "de este
  mundo"; calq passive. **bookskill_medium armor5** (plan row 382, but
  keep-listed so no batch): "visión infrarroja" for "red sight"; calq
  passive.
- **Keep-listed, calq flag only** (judge each against the register the
  keep row protects; the sermon passives may be deliberate): bk_arkaytheenemy,
  bk_bm_aevar, bk_fivesongsofkingwulfharth, bk_hanginggardenswasten,
  bk_realbarenziah1, bk_realbarenziah4 ("yegua pinta" stays), bk_vivec_murders,
  bk_vivecs_plan (also tomar lugar), BookSkill_Acrobatics2 and
  BookSkill_Athletics2 (spell-nofix), and the 36 Lessons volumes Armorer3,
  Axe4 (yo), Axe5, Axe5_open, Block4, Blunt Weapon5, Long Blade4, Long
  Blade5 (also yo), Mysticism3 (also yo), Mysticism4, Spear4, Unarmored3,
  Unarmored5.
