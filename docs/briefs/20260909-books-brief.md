# Naturalness in prose, books: rewrite brief

Supplement to `docs/briefs/20260904-prose-brief.md` for the book units of pass 6
(ROADMAP pass 6 "Books"; DECISIONS 42, 44, 49, 50, 51, 66). Read the prose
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
not test topic links on a book (DECISIONS 42). It does test placeholders,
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
  Address between characters per DECISIONS 42 (below).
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
  fidelity comes first; rhyme only when it comes free (DECISIONS 49). Do not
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

## Address between characters (DECISIONS 42)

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
  (DECISIONS 74, 75(6), 77(7), 135(3), 139(2), 143): nouns, impersonals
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
  (DECISIONS 44): `Los fantasmas caminan entre ellos`, `Recetas para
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
  `espectro del Corazón` (DECISIONS 66), "glass" the material is `vidrio`
  (DECISIONS 50), "Nerevarine" takes the article in third person and none in
  the vocative, "outlander" is `forastero/a` and reserved for it (DECISIONS
  65).
- Ranks, offices, member nouns, demonyms and race words are lower case in
  prose (DECISIONS 46, GUIDELINES "Names"): `el emperador Uriel`, `los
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
  "heartwights": both become `espectros del Corazón` (DECISIONS 66). The
  record carries a deferred `layers/core/terms/legacy/prose-ok.tsv` allowance that this
  closes.
- **`bk_a1_1_packagedecoded`** is rank-pass residue: six lower-case
  `su Majestad` and `caballero-Errante de la Orden imperial` (DECISIONS 46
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
  today. Under DECISIONS 50 the two intro paragraphs stay different (the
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
