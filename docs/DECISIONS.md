# Decisions

<!-- history-note -->
> This file holds only what is in force. Superseded entries and older
> wording are deleted; git keeps them. Find an entry with
> `git log -S DEC-0417`, a run with `git log --grep RUN-A385`, and old
> wording with `git log -S "<phrase>" -- <file>`. Commits before
> DEC-0447 spell these `## 417.`, `DECISIONS 417` and `A385`.
<!-- /history-note -->

The choices that shape the translation and are still in force, one entry
per decision, newest last (DEC-0447). Record a decision here when it
covers more than one record; a reason for one term goes in its term row
under `layers/core/terms/`, and a reason for one record in that record's
`"_note"`. A new decision that replaces an entry deletes it in the same
commit; git keeps the old text. Entries older than DEC-0447 keep their old
shape until the compaction of plan/261022-1259 rewrites them.
Tooling decisions live in TOOLING.md; the two files share one numbering
sequence, so a number missing here is there or was deleted. An entry is
cited by its token, `DEC-NNNN` (sub-item `DEC-NNNN(2)`), and `just cites`
fails any other spelling.

Template:

    ## DEC-NNNN. Title (YYYY-MM-DD)
    Rule: what holds, in one to three sentences.
    Why: the reason, in one to three sentences.
    Rejected: each option turned down, one line each.

## DEC-0003. Protected records are listed, skipped by every script and reviewed by hand (2026-09-03)

Rule: `spell-nofix.txt` lists deliberate misspellings, each with a `_note`, and `variety-keep.txt` the archaic-register records, each with a reason; no script edits a listed record, and only the owner removes a row. They are reviewed by hand: reviewers draft exact span edits, a read-only script checks each occurs once, the editor applies them, and added words are spell-checked apart, since `just spell` skips those records. A female twin shares its male line's rows, and a script splits a listed line only after the owner approves that id.

Why: a scripted pass would "correct" illiterate letters, slurring, hissing daedra, seseo or archaic vosotros. A twin is one line in two forms.

Rejected:
- Lifting the rows to run the batch workflow: they are what stops bulk tools.
- A hand row per twin: it only repeats the male line's.
- Leaving listed text unreviewed: the lists protect a register, not a review.

## DEC-0004. Topic renames (2026-09-03)

Rule: Rename a topic id only with `tools/edit/rename_topic.py`; filters naming a class, race or faction stay. A renamed topic deletes its English original with one DELETED Dialogue record, alone in its file, numbered after the last file of its `NN_Dialogue` directory, in the plugin translating the owning master, only once every English info sits under the Spanish topic and no Spanish plugin declares the id. A Spanish line that translates an English info takes that info's id, chain and filters.

Why: the engine links an id verbatim, so a text fix breaks a link unless the id moves with it. A live English original plays its lines twice, once untranslated. An INFO after a DELETED DIAL falls into the previous topic.

Rejected:
- Exception rows for a live original (a second live topic is a bug).
- Renumbering the Dialogue directories.
- Deleting English infos one by one.

## DEC-0006. A record's own reason lives in its "_note" (2026-09-03)

Rule: A record key starting with "_" is editor-only text that `just build` strips. A choice local to one record goes in its `_note`, at most 300 characters, on the original line of its copy chain (tools/tree/notes.py), pinned by `_note_pin` to the text of every line that shows it. A note says only what the English and the rules do not show: a departure from the literal, a choice between senses, an owner call or an accepted weakness.

Why: the reason sits beside the text it explains and travels with the record; the pin flags the note for a re-read when any line that shows it changes.

Rejected:
- Scratch files, commit messages or front matter: scattered, and nothing shows them with the record.
- A sidecar notes table: a second record identity, broken by INFO ids reused across topics.

## DEC-0009. "lords" as a common noun is "señores" (2026-09-03)

Rule: Where "lords" is a plural common noun, the Spanish says "señores" ("los señores daedra"). "Lord" as a title before a name stays ("Lord Vivec").

Why: Spanish has the plural noun; "los Lords Daédricos" left an English word inside Spanish grammar.

Rejected: "los Lord Daedra" and "los Lords", the English word carried into a Spanish plural.

## DEC-0011. Plugin copies of one record carry the same Spanish (2026-09-03)

Rule: When one record id exists in more than one plugin, every copy carries the same best Spanish, and a fix is done only when all copies agree. `just en <id>` without a type shows every copy.

Why: the Bloodmoon plugin loads last, so a stale or English copy there overrides the translated one in game.

Rejected:
- Fixing only the copy a search found: the last-loaded copy is the one the player sees.

## DEC-0012. Deliberately English strings are allowlisted with a reason, never translated (2026-09-03)

Rule: Strings that are English on purpose stay English: engine record ids such as the sMagicBound*ID and atronach-id GameSettings, key-name captions, in-world languages, developer test records and opaque Argonian names like On-Wan. Each sits in a permanent section of `spell-allow.txt` with a reason. The "untranslated" section holds only work still to do and is pruned after every batch.

Why: translating an engine id breaks the summon it names; the others are English inside the game's own fiction or tooling.

Rejected: none recorded.

## DEC-0013. English words in Spanish prose are translated, with named loans (2026-09-03)

Rule: An English word left inside Spanish prose is translated, by its term where one exists. Kept loans: "phenomena/noumena" (philosophical Latin); Lord, Lady and Armiger before a name; ghoul; khan, the root of "ashkhan" and "gulakhan"; Milady and Milord; "master" and "plugins" as the engine's file types; the joke loan "ecdisiasta". "golem" takes the DLE spelling "gólem", plural "gólems".

Why: an English word in a Spanish sentence reads as a leftover. Each kept loan is accepted Spanish usage or a register the text leans on.

Rejected: "gul" (not usage) and "necrófago" (another creature) for ghoul.
Rejected: a respelled khan (it splits the rank family).
Rejected: "mi señora" for every Milady (it loses the courtly register).

## DEC-0014. A place is named by its cell label (2026-09-03)

Rule: Prose, topic ids and signs naming a place use its cell label's words, the part after the town ("Feudo Sarethi", "Ocho Platos"); a sign also takes its capitals. One place, one name: when the label is wrong, edit its `cell-names.tsv` row and the rest follows. Prose and signs put a prefix-shaped id (DEC-0236) in natural order ("la Tesorería Hlaalu"), and prose naming the place as a common noun, as its English does, stays lower case ("el cuartel de la Legión Hawkmoth").

Why: The player reads the label on the door, the map and the sign, so any other wording reads as another place.

Rejected:
- One word per English noun whatever the cell says (Manor is "Feudo" in Ald-ruhn, "Mansión" in Mournhold).
- Sign wording that differs from its cell ("Barrio extranjero", "Sala de justicia").
- The cell id's prefix order in prose: not Spanish word order.

## DEC-0015. Potion and Sanguine names: the effect, and adjectives that agree (2026-09-04)

Rule: A potion is "Poción de" and its GMST effect ("Poción de escudo de fuego barata"; Lightning Shield is "escudo eléctrico"), and its grade adjective is feminine, agreeing with "Poción". A potion shows in no clipping list, so it keeps "Poción de" and its whole grade word (DEC-0025). A Sanguine item's adjective agrees with its effect, so the name holds the Spell name verbatim ("Zapatos de salto sanguíneo").

Why: The player meets the effect under its GMST name, and the grade qualifies the potion. The English gives the Sanguine adjective to the effect ("Belt of Sanguine Denial").

Rejected:
- A grade agreeing with the nearest noun ("Fortalecer agilidad barato").
- The Sanguine adjective agreeing with the item ("Zapatos de salto sanguíneos").
- Dropping "Poción de" family-wide, or abbreviating the effect or grade, for width: a potion has no width budget.

## DEC-0016. Each English item head takes one Spanish word (2026-09-04)

Rule: An English item head takes one Spanish word on every mesh, expansion, tier and family, chosen on the English: Chest "Cofre", Common "Común", Helm and Helmet "Casco", Greaves "Grebas", Gauntlet "Guantelete", Bracer "Brazal", Cuirass "Coraza", Claymore "Mandoble", Belt "Cinturón", Rusted "oxidado", Bolt "Virote", fur "piel", glass "vidrio", Dead "muerto/a". Bonemold is "de hueso" in names and "pasta de hueso" in prose. A distinct English word keeps its own Spanish: Chest of Drawers "Cómoda", Glove "Guante", Longsword "Espada larga", leather "cuero", Dart "Dardo", the potion grade "Normal". The forms and exceptions are the term rows.

Why: the English uses one word, so a split by mesh or by translator was invented, and a word owned by another head made one name mean two items.

Rejected: a word per mesh ("Baúl", "Arcón"); "Yelmo"; "Canilleras"; "Muñequera" (a sports wristband); "Herrumbrado"; "Saeta" (an arrow); "Cuero" for fur.

## DEC-0025. A name fits the narrowest list that shows it (2026-09-04)

Rule: A name a clipping list shows fits the narrowest one in shipped-font pixels: 273 px for spells, powers and cast-when-used or cast-once items; 277 px for armor, weapons with a condition and cast-on-strike items. Other names have no limit; a faction rank stops at 31 characters. Only a name over budget is shortened, by upstream's rungs (a dropped preposition, "Guant.", "vol."/"cap.", "Perg.") and, when those fail, a dropped weapon-class qualifier ("de guerra", "de batalla"), never by another head noun, "d" for "de", a cut word or a one-letter abbreviation.

Why: The quick-key magic, repair and recharge lists clip with no ellipsis; other views widen or wrap. The qualifier rung is the owner's (2026-12-09), for the TR set's war axes and hammers.

Rejected:
- A 31- or 38-character cap: it cut names no list clips.
- One shape per family, or budgeting the resizable magic menu.

## DEC-0026. Record names take sentence case (2026-09-04)

Rule: Record names use standard Spanish sentence case ("Zapato común", "Espada de hierro"). Proper nouns and decided names keep their capitals; `layers/core/tables/proper-nouns.tsv` lists them and `tools/edit/sentence_case.py` applies it.

Why: Upstream Title Case copies an English habit, and the prose passes quote item names, so names took their final case before any prose work.

Rejected: Upstream Title Case ("Zapato Común").

## DEC-0028. Terms are settled by the English, not by a majority or another game (2026-09-04)

Rule: The English settles a term. A corpus count only breaks a tie between two renderings that are both defensible. Other Spanish translations (Bethesda's Online, Skyrim and Legends, the fandom wiki) are informative only: a term follows this project's rules, and a rejected official form goes in the term's `rejected` so nobody proposes it again.

Why: a majority count kept wrong renderings whenever the wrong one was the only one live. Another game's plain dictionary word often loses the English register or its coinage.

Rejected: settling a term on the majority form.
Rejected: taking an official form because a player may know it ("Asolador de acantilados" for Cliff Racer and "Rastrojo" for Roobrush stand below "Riscazor" and "Zarzarrú").

## DEC-0030. Demonyms are lower case in names and prose (2026-09-04)

Rule: Demonyms and race adjectives are lower case in names and in prose, also as nouns for a people ("espada dwemer", "los dunmer", "los tsaesci de Akavir"); a word that also names a land keeps its capital for the land, and "sanguíneo/a" goes lower case with them. A race word inside an organization's or place's name keeps its capital through that phrase ("Legión Imperial", "Ciudad Imperial"). Of the once ambiguous words, Norte/Sur/Este/Oeste, Propylon, Santo, Ordenanza and Skaal are lower case; San/Santa, Casa, Imperio, Gremio, Templo, Legión, Consejo, Almsivi, Armiger, Nerevarine, Nirn and the rest keep their capital as rows of `layers/core/tables/proper-nouns.tsv`.

Why: Spanish lowercases nationality words ("los daneses"), and the prose already wrote most so; deciding names alone would split the corpus.

Rejected:
- Capitals for Temple ranks used as adjectives (Apóstol, Templar, Inquisidor): ranks are common nouns.
- "Tsaesci" capitalized as a people: it copies the English capital.

## DEC-0031. Coined names use Spanish word formation and the English register (2026-09-04)

Rule: A real English word becomes the real Spanish word. A transparent coinage becomes a Spanish coinage on a native pattern: verb+noun ("Matalobos", "Bebehechizos", "Trituraenemigos") or the -era plant suffix ("Pantanera"). "X de Y" is the last resort, and opaque coinages and proper names stay. Glued English compounds in item names open into Spanish ("Colmillo de tormenta"); a glued place or ship name stays (DEC-0674). A coinage gets a term only when it recurs; a one-off keeps its reason in its row note. Match the English register, prefer words every dialect knows, and never swap in a real-world diagnosis.

Why: the English gets one-word coinages, and a gloss or a wrong real word made the Spanish flatter or wrong.

Rejected: "X de Y" glosses ("Perdición de lobos").
Rejected: a wrong real word ("Malvavisco", the candy; "Malaria" for Swamp Fever).
Rejected: a regional word ("Marismera").

## DEC-0039. Target variety is neutral Latin American Spanish, Mexican tie-break (2026-09-04)

Rule: The target is "español latino neutro", without regionalisms, Mexican usage breaking ties: "ustedes" with third-person verbs replaces vosotros, the peninsular words of `variety-lexicon.tsv` are replaced, and tú is the informal address. Vosotros and reverential vos appear only where the English marks the archaic or sacred register (thee and thou, sermons, Tribunal and Daedric speech, prophecies, ancient books), in `variety-keep.txt` records. Recent-past present perfect and leísmo change only where a line sounds off.

Why: the readers are Latin American, Mexican first, and naturalness depends on the dialect. They know the archaic vosotros from the Bible and dubbed period drama; one in a guard's line reads as a bug.

Rejected:
- Mexican slang: the standard is the neutral dubbing one.
- Vosotros or vos for foreigners or Imperials: it splits shared lines by race.
- A blanket rewrite of the present perfect or leísmo: both are understood everywhere.

## DEC-0040. Calques are errors; a fix may restructure its clause (2026-09-04)

Rule: A calque (English word order, passive, possessive, article, literal idiom or verb-for-verb rendering) is an error even when every word is correct. Any pass that touches a line may restructure the clause to remove one; "minimal change" never means keeping the English shape. A pass does not hunt calques in lines it does not edit.

Why: The owner made avoiding calques the top rule of all translation work, not a prose-pass nicety. A brief that said to change only what the flag forced had protected "Fuimos tomados totalmente por sorpresa".

Rejected: The minimal edit that keeps the English passive ("Fuimos tomados" over "Nos tomaron").

## DEC-0041. A meaning error is never out of scope; coger and vale by sense (2026-09-04)

Rule: Whoever rewrites a clause fixes every meaning error in it and notes errors elsewhere in the line. Coger goes by sense ("Toma"/"Ten" handed over, "quitarle" off a person, "sacar" ore or goods out, "llevarse"/"quedarse con" carried off or kept, "tomar" only routes and payment), and vale by function ("está bien" concession, "bueno" recap or opening, "bien"/"listo" completion, "¿verdad?"/"¿no?" the tag). `variety-lexicon.tsv` lists coste, camarero, cuneta, "ir a por", "hasta que no" and "una vez" without "que"; a rank vocative does not switch to usted.

Why: a full-line review of 38 disputes found 24 lines with a second error that both models saw and left, because the brief said to change only the flag.

Rejected:
- "Change the flag and nothing else": it leaves known errors in place.

## DEC-0042. Address inside books follows the characters; usted upward (2026-09-04)

Rule: NPC lines and letters to the player use tú. Between book characters, address follows the relationship the English marks: tú among equals, kin, friends and downward, usted upward where deferential, vos only in the archaic register; one form per ordered pair per book, so a fix brings the pair's other lines along; honorifics take the third person ("Su Majestad", "Su Alteza", "Su Excelencia", "Su Señoría", bare "Majestad"), and "Vuestra Majestad" is only archaic. Books are never hyperlinked, so the topic-link check skips them.

Why: The tú rule was written for NPCs speaking to the player. Applied inside novels it gave "su majestad, ¿estás en lo cierto?", a contradiction to a Mexican ear.

Rejected:
- Tú plus an honorific between book characters.
- An "atracar" -> "asaltar" lexicon row: the uses left are nautical, so it would flag only correct sentences.

## DEC-0044. Headings inside book text follow the names' sentence case (2026-09-04)

Rule: Every heading line inside a book's text (title, part, chapter, volume, and the part after a colon, which starts lower case) takes the sentence case of Book names, with the same proper-noun tables. Bylines, datelines and ALL-CAPS headings (scroll incantations, shouted titles) stay as written; `layers/core/tables/book-sections.tsv` holds the per-line rulings. A title cited inside prose is not a heading; DEC-0356 governs it.

Why: The inventory showed "Un baile en el fuego, cap. 1" while the open book read "Un Baile en el Fuego, Capítulo I"; one book should not carry two casings of its own title.

Rejected: Keeping the upstream Title Case inside the text: English capitalization, and it splits from the name field.

## DEC-0045. DialogueInfo records are keyed by topic; duplicated vanilla ids are real (2026-09-04)

Rule: Vanilla reuses some INFO ids under a second topic, and those ids stay as the ESM has them. Every tool identifies a DialogueInfo by (type, id, topic): `tools/tree/align.py` writes a `topic` column, `just en` and `just ctx` print every copy under its topic, and `tools/edit/batch.py` matches on `meta.topic` and refuses an ambiguous item without it.

Why: the engine and tes3conv key an INFO inside its DIAL group. Collapsing a reused id to one row showed one copy the other copy's English, and a line was mistranslated that way.

Rejected: splitting or renumbering the reused ids (an override keeps its master's id, DEC-0202).

## DEC-0046. Ranks, offices and member nouns are lower case in prose (2026-09-04)

Rule: Every faction rank, class name, civil, military or religious title and member noun is lower case in prose, before a name and in the vocative ("el maestro Aryon", "el emperador", "Sí, capitán"). Capitals stay at a sentence start; in the loans Lord, Lady and Armiger; in treatment formulas (Su Majestad, Su Alteza, Su Excelencia, Su Señoría, bare Majestad or Alteza); in San/Santa before a name; in Nerevarine and Encarnado; and in every proper-noun row (organizations, god names and epithets such as Príncipe Daedra, "los Tribunos"). A compound title is lower case mid-sentence, Lord included ("lord-mago", "lord-hechicero"). A label keeps its first-word title capital ("Duque Vedam Dren").

Why: standard Spanish and Bethesda's Spanish localizations write titles lower case; the corpus was split against itself.

Rejected: capitals as game flavor. A capital for "el Emperador" used absolutely: it cannot be mechanized without dragging Rey and Duque along.

## DEC-0047. Leísmo is normalized: lo/la for direct objects, le for the indirect (2026-09-04)

Rule: Direct objects take lo/la/los/las and indirect objects le/les in every record. Verbs that admit both (ayudar, seguir, obedecer, creer, escuchar, oír, llevar, dejar, hacer) take lo/la unless the English shows an indirect object. Le stays in true datives, possessive datives ("le salvó la vida"), impersonal "se le/se les", fixed phrases ("le va bien", "le tengo miedo"), llamar for naming ("se le llama Stalhrim"), and the courtesy "le" to a man addressed as usted ("ayudarle, Majestad").

Why: The corpus already wrote lo/la with these verbs about two times in three, and a Mexican reader hears "matarle" as bookish or peninsular. The RAE accepts the courtesy le.

Rejected: Fixing leísmo only "when it sounds off", which leaves the defect in every batch with no criterion.

## DEC-0049. Prose style rulings (2026-09-04)

Rule: Book dialogue takes the raya, Spanish punctuation, tag outside; NPC lines quote speech in straight double quotes, never single. "el Nerevarine" takes the article except as a vocative; fillers tracking the English (realmente, por supuesto, "Así que", "Oh,") stay at one per paragraph, never two in a row, unless the speaker is fussy; "Casas", "Grandes Casas", "Tribunal" and "Nueve Divinos" keep capitals; book headings and journal quest names take sentence case (a capital after a colon). "solo", the demonstratives and the 2010 monosyllables ("rio", "guio", "hui") take no accent; every exclamative clause and tag question opens its marks; Daedric-font inscriptions are capitals ("¡AY DE TI!"); "426 3E" stays; verse keeps its sense, rhyming only when free.

Why: Spanish usage wins over English habits.

Rejected:
- Quotation marks for book dialogue, the most visible anglicism.
- Deleting every filler; it flattens fussy speakers.
- Rhyme at the cost of meaning.

## DEC-0051. Opus writes the prose batches; Sonnet does not (2026-09-04)

Rule: Opus writes and verifies every prose batch, dialogue and books alike; Sonnet writes only flag-driven passes. Chunks are extracted right before their run, so twins the previous run rewrote are current, and no two units of a run carry one record (tools/runs/dedupe_units.py).

Why: a verifier's correction is text nobody checks. Sonnet writers left a third or more of their items for the verifier to rewrite, Opus about a tenth, for fewer tokens in all.

Rejected:
- Sonnet as the prose writer to save tokens: the verifier's rewrites cost more, and nobody checks them.
- Extracting chunks early: twins rewritten by the run before would be stale.

## DEC-0052. Cited names, a contracting topic id, repeated emphatics (2026-09-04)

Rule: A name cited in prose follows its record's current name field, even against the proper-noun table ("Corazón de fuego de Sanit-Kil"); an NPC the English names by editor id takes the name the player sees (the bandit "Herd" is "Grey"). A topic id does not begin with "el" where prose must contract it: the id is "Imperio", so lines say "al Imperio", "del Imperio". A repeated emphatic in the English ("what really happened ... what really happened") is parallelism, not filler, and stays.

Why: the player matches the name on screen; a link must not force "a el"; the filler quota targets tics, not rhetoric.

Rejected: "el Imperio" as the topic id; thinning a repeated emphatic under the filler quota.

## DEC-0053. Crassius Curio's pet names (2026-09-04)

Rule: Each of Curio's endearments takes one Spanish word, chosen by the English of the record: "dumpling" is "bomboncito", "pudding" is "pastelito" and "honey" is "cariño". His idles "Ummm... pudding!" mean food and keep "pudin".

Why: the English tic is saccharine, not grotesque, and one word per English word keeps it recognizable.

Rejected:
- "bola de carne" for dumpling or pudding (it reads as an insult).
- "miel" for honey (a calque).
- "masa de carne" and "budín" (each splits one English word into several renderings).

## DEC-0054. Misspelled ids, journal terms, accidental links (2026-09-05)

Rule: A misspelled topic id is a bug in the id: rename it with `tools/edit/rename_topic.py` ("Órdenes"); never misspell prose to keep a link. A quest-internal term follows the journal, which the player rereads (stronghold "stage" is "etapa" in dialogue too). "garrison" as a verb is "guarnecer"; the noun stays "guarnición". An accidental link (a common word that happens to be a topic id, "prueba", "suerte") never outranks fidelity: apply with `--force` and note it in the dispute file. Protect keeps the ids the English line links, not every id the old Spanish held.

Why: the engine matches ids verbatim, so one unaccented id forced about 245 misspellings.

Rejected: "fase" for the stronghold stage; "guarnicionar".

## DEC-0055. Read the context before deciding a sense (2026-09-05)

Rule: A title or sense decision needs the whole relevant quest dialogue and journal, or the whole book, read first, with mechanics checked where they decide it, for keeping a rendering as well as changing it; routine spelling, punctuation and grammar fixes stay local. Notes and disputes cite the decisive evidence and record ids, which a verifier checks independently; missing context is unresolved research, not taste. A sweep keyed on an English word checks the speaker and sense of every hit: Crassius Curio's pet names are only dumpling "bomboncito" and pudding "pastelito", and the mead and honey-jar lines keep "miel".

Why: a sweep that matched "honey" by the word made "vino de cariño"; a quest title chosen from five journal entries missed the luck motif the full dialogue shows.

Rejected:
- Deciding a sense from `just ctx` or the journal alone: it is a start, not the full context.

## DEC-0056. Fixed formulas, and a writer matches twins outside its batch (2026-09-05)

Rule: "I don't know what you're talking about" is "No sé de qué me hablas", the farewell "I'll be waiting" is "Aquí te espero", and the Widows and Orphans Fund is "Fondo de Viudas y Huérfanos". When an identical-English twin set outside the batch already reads well, the writer matches it, even where the brief maps the phrase another way ("Very well. Continue." stays "Muy bien. Continúa.").

Why: one English line must not read two ways, and matching a twin set that reads well is cheaper than sweeping it.

Rejected:
- Estar plus gerund ("de qué estás hablando"): the fixed formula is the idiom.

## DEC-0058. One person or thing, one name: the English's slips do not carry over (2026-09-05)

Rule: A line or book whose English misspells an NPC uses the NPC record's name. A name the English misspells once in a series takes the series form ("Castillo Giovese", "Gorkith"). Where a topic and the prose agree on an item's name, the item record follows them ("Manto de la tragedia", "Anillo de mago").

Why: The player has to find the NPC and the item by the name the rest of the game uses, and the English gives no reason for its one-off spellings.

Rejected:
- Keeping the English's one-off spellings: they break the series for nothing.
- Rewording many prose lines and a topic to match one record's name.

## DEC-0059. "Ya te di"; Mephala is the Tejedora de Telarañas (2026-09-05)

Rule: "ya" with a present perfect becomes the preterite ("Ya te di este escrito"); a present perfect without "ya" is not rewritten in bulk. Mephala's epithet is always "Tejedora de Telarañas", never a bare "Tejedora".

Why: "ya" with a present perfect is the peninsular pattern the variety pass targets; with "ya", Latin American Spanish uses the preterite. The proper-noun table names the epithet in full, and a bare "Tejedora" split it inside one topic.

Rejected:
- splitting the Morag Tong twins between "Ya te he dado" and "Ya te di".

## DEC-0060. Gold sums are "N de oro"; northeast is "noreste" (2026-09-05)

Rule: A numeric gold sum is "N de oro" in dialogue, journals, Choice text and books, never "N monedas de oro" or "N piezas de oro". A book whose English says "gold pieces" keeps "piezas de oro" ("3645 piezas de oro"), and the novels' narrative "cincuenta monedas de oro" may stay. "draques" renders only "drake"; septims stay "septims". "northeast" is "noreste".

Why: the corpus favored "N de oro" 289 to 111 but stayed split until swept twice; "noreste" is the Mexican tie-break.

Rejected: "N monedas de oro" for a bare "N gold". "nordeste".

## DEC-0062. "La Sexta Casa se ha alzado" and "su sentencia es la muerte" (2026-09-05)

Rule: The Dagoth greeting "The Sixth House has risen" is "La Sexta Casa se ha alzado", and "the verdict is death" is "su sentencia es la muerte", in every copy.

Why: "ha emergido" renders only the surface sense of "risen"; a verdict that kills is a sentence in Spanish.

Rejected: "ha emergido" (a calque of the surface sense); "el veredicto es la muerte", the upstream wording run 18 replaced (a verdict that kills is a sentence).

## DEC-0063. Two formulas: "Te expulsaron" and "Ve a expiar tus culpas" (2026-09-05)

Rule: The expulsion line "You have been expelled, but you may be able to rejoin" is "Te expulsaron, pero quizá puedas volver a unirte a..." in every twin. The bare imperative "Make amends" is "Ve a expiar tus culpas"; other English shapes ("until you make amends") keep their own wording.

Why: An agentless passive stays impersonal in Spanish, with no gender mark on the player.

Rejected: "Consigue expiar tus culpas": not a Spanish collocation.

## DEC-0065. Outlander is reserved; the stranger palette (2026-09-05)

Rule: "Outlander" and "outland" are "forastero/a", reserved for them: `reserved.tsv` lists it and lint reports any other use. "foreigner/foreign" is "extranjero"; "outsider" is "de fuera" or "ajeno", and as a vocative "fuereño/a" (owner, RUN-A449). The vocative "stranger" is never "extraño" or "forastero": "viajero/a" by default, "caminante" on roads and in the wild, "peregrino/a" near temples and shrines, "desconocido/a" for a wary speaker, "amigo/a" for a warm one, or none; twins with identical English and filters get identical Spanish. The third-person noun stays "un extraño" or "un desconocido".

Why: "extranjero" is a passport word that loses the Dunmer's suspicion; the vocative "extraño" is a dubbing calque whose adjective sense dominates, and no one addresses a person that way.

Rejected: "extranjero" for Outlander. "extraño" as a vocative.

## DEC-0066. Dialogue formulas, creature names in prose, "el Gremio" (2026-09-05)

Rule: Wherever the English recurs: "Start small" is "Empieza con poco"; the Thieves Guild's "Talk around" "Habla por ahí"; "Tone down your act" "Modérate un poco"; "Mephala's skill" "la destreza de Mephala"; "head of House X" "líder de la Casa X"; "well-spoken" "bien hablado"; "join a guild" "unirte a un gremio". Prose names a creature as its record does ("rata de los yermos", "rata de herrumbre"). "el Gremio" standing for one named guild keeps its capital ("los miembros del Gremio"); a guild in general is lower case.

Why: each phrase was split across twins and topics; a creature's record name and a named guild are proper nouns.

Rejected: "Empieza por poco" ("por poco" means almost). "Cálmate" for tone down (calm down). "habilidad" for Mephala's skill (the corpus said destreza 17 to 1). "de buen hablar" (not current). "entrar en un gremio" (peninsular).

## DEC-0067. The speaker test; English slips are repaired by intent (2026-09-05)

Rule: (1) Speaker test: a topic that no possible speaker of the line answers never links, so its phrase need not be kept. It covers dropped links as well as accidental ones: a topic whose every info needs a speaker, faction, cell or journal stage the line's speaker cannot meet, and a DELETED topic. (2) English slips: a copy-paste slip or malformed sentence is repaired by its evident intent, journals included. A slip that only changes a fact stays as the English has it. One that makes a sentence contradict itself, or misdirects the player against what the game itself shows, is corrected.

Why: a link that cannot paint protects nothing and forces stiff Spanish. The player reads what the writers meant, not a correction the English never makes.

Rejected: reproducing a vanilla copy-paste slip. Correcting a slip of fact ("un Dagoth Ur mortal" for "a mortal Kagrenac").

## DEC-0068. The Codex CLI is not a writer (2026-09-05)

Rule: Batch writers are Claude models; the Codex CLI does not write batches, even with the Opus verifier unchanged.

Why: Codex's output needed correcting three times as often as the Opus writer's (23% against 8%), mostly explicitation (naming withheld referents, adding causal links, flattening hedges) and trimmed carriers ("So", "aquí", modals). The owner retired it the same day.

Rejected: Codex as the writer to save Claude tokens, for the reason above.

## DEC-0071. The Great House rank ladder (2026-09-06)

Rule: Hlaalu, Redoran and Telvanni share the ladder Secuaz (Hireling), Servidor (Retainer), Juramentado (Oathman), Letrado (Lawman), Vocal (Mouth); prose and rank greetings use the same words, and a Telvanni or Redoran retainer in a book is "servidor". Where the English says kin the Spanish says "parientes"; "simpatizante" renders only sympathizer.

Why: Letrado is the Castilian word for a lord's law-learned counselor, and the rank is a member versed in House law; Vocal is a voting member of a board. The `retainer.legacy`, `oathman.legacy` and `lawman.legacy` rows hold their own rejections.

Rejected: Jornalero (a field hand) and Asalariado (flat) for Hireling. Portavoz for Mouth. Simpatizante for Retainer (it means sympathizer). "vasallos" for retainers.

## DEC-0072. Rank ladders: one Spanish rank per English rank, "X maestro" (2026-09-06)

Rule: Each English rank takes its own Spanish rank, and two different English ranks never share one (Rastreador for the Blades' Finder against the Census Inspector, Custodio for the Knights' Keeper against the Fighters' Guardian, Guía for the Ashlander Guide against the House Councilman, Artífice for the Telvanni Spellwright against the Magician and the Sorcerer class). No English word survives on a badge (the vampire Lord is "Señor"). "Master X" is "X maestro", like llave maestra (Mago maestro, Ladrón maestro). A rank label does not displace the common noun in prose. Reviewed and kept: Secuaz, Vocal, Esclavo, Segador, Clérigo, Patrón, Sicario, Fámulo. Each rank's reason is in its term row.

Why: a shared Spanish rank hides a distinction the English makes, and the upstream ladders carried no authority.

Rejected: "Siervo" for the Morag Tong Thrall: better, but it belongs to the vampires' Servant, and the owner kept "Esclavo".

## DEC-0073. Districts, "suele", the join lines (2026-09-06)

Rule: An administrative district is "el distrito de X", lower case mid-sentence; a sentence start and the topic label "Distrito de Vvardenfell" keep the capital, and cell names are untouched. "often" is "suele" or "a menudo". "You are now a member" is "Ahora eres miembro", "You are already a member" "Ya eres miembro". "levantar el campamento" is to break camp, so "build our camps" is "montamos nuestros campamentos". "the Mage's Oath" is "el Juramento del mago": rite capital, office lower, as its Choice button. "se torció" and "en horizontal" are peninsular.

Why: the head noun is generic and the name sits in the "de" complement (DEC-0046); links ignore case.

Rejected: "casi siempre" for often; "levantar el campamento" for setting one up.

## DEC-0074. Persuasion bark formulas (2026-09-06)

Rule: A blunt "Get lost" is "Lárgate."; "When we're better friends, ask again" is "Cuando seamos más amigos, vuelve a preguntar."; "I hear you" after a bribe is "Te escucho, %PCName."; the flirtation rejection at the top of the ladder is "¡Cómo! Y yo que creía que nos íbamos acercando."; "how artlessly self-serving" is "qué poco disimulan tu interés"; "Just take it easy" from an NPC backing down is "Cálmate".

Why: The bribe buys attention, which is what the line says, and the flirtation line is a romantic approach, not friendship. One English bark reads one way across its twins.

Rejected:
- "Piérdete." for "Get lost".
- "haya más amistad entre nosotros" (bookish) and "mejores amigos" (best friends).
- "Entiendo" for "I hear you", the flatter reading.
- The qué + -mente + adjective calque.

## DEC-0075. Neutral player insults and settled word choices (2026-09-06, updated 2026-12-11)

Rule: An insult aimed at the player takes no gender when a neutral wording is free. "scrib-sucking" is "chupascribs"; "Healer" is "sanador"; the Wood Elf slur is "elfitos del bosque"; "Oh, no" of dismay is "¡Ay, no!"; "often" is "a menudo". A topic id alone does not settle a linked line's wording: the line may write the better word or order, marked to the id with a `.top` row ("el mineral de ébano", "los tres buenos daedra"). MS_BadPets keeps its wording pending review against the English.

Why: the old prefix and word-order rules served plain matching; a marker names its topic whatever the words around it.

Rejected: "enanos" for Wood Elves (the dwemer); the Mexican "seguido"; renaming "ébano" or "ébano en bruto" (owner declined; ids stay, DEC-0727).

## DEC-0076. "desprenderse de", dropped links, speakerless lines (2026-09-06)

Rule: "to part with" a valued object is "desprenderse de". The speaker test covers a dropped link as well as an accidental one. A line with no speaker-sex filter takes no gendered adjective about the speaker. A glossary item name stands even when a protected topic word must also appear ("Espada de hielo del monarca" beside "sable"). "entrar a" a place (Mexican tie-break); "report back to me" is "ven a informarme"; unarmed is "a mano limpia"; "depths" is "profundidades".

Why: women say speakerless lines too; a phrase no speaker answers buys nothing.

Rejected: "deshacerse de" (to get rid of); "vuelve a informarme" (inform me again); "a manos limpias"; "honduras" (reads as the country).

## DEC-0077. Line families, fillers over untouched twins, neutral vocatives (2026-09-07)

Rule: An English line repeated across a family of records (the museum thief and donation lines, Denegor's bark, Bols Indalen's orders) is one Spanish line in every record. The filler rule (drop a sentence-initial "Oh,") beats the twins rule when the twins are untouched upstream. A vocative or adjective that genders the player is replaced when a neutral one is free: a priestess's "my child" is "criatura"; an item as subject ("Seguro que quedará a tu gusto") avoids the adjective. The oracle's "twilight wings" is "alas de penumbra" wherever it is quoted.

Why: the twins rule matches twins that have been through the pass, so an untouched twin carries no authority.

Rejected: "hijo mío"; the inherited "dejar que lo agreguemos" for the donation thanks.

## DEC-0078. Dead topics, mistranslation-born links, small formulas (2026-09-08)

Rule: A topic whose Dialogue record is DELETED carries no link, so its phrase need not be kept. A protected phrase that entered the Spanish only through an upstream mistranslation never outranks the English, even when the speaker answers the topic ("forasteros" for outlanders now links "forastero"). "Let me know if you want to..." is "Avísame si quieres..."; "That's me." is "Ese soy yo." or "Esa soy yo." by the speaker; "Fair enough" accepting a refusal is "Está bien"; mourning "for a while" is "por un buen tiempo". "el museo" is lower case, "Museo de los Artefactos" keeps its capitals; "Pandilla del dardo negro" is lower case. "algún que otro" is peninsular: "uno que otro".

Why: no speaker answers a topic that does not exist; keeping a mistranslated phrase costs invented content.

Rejected: "un buen rato" for mourning; capitalizing "el Museo".

## DEC-0086. Restore a dropped placeholder by a checked edit; Louis Beauchamp's voice (2026-09-08)

Rule: A dropped placeholder such as %PCName is restored by a separately checked direct edit, never by forcing the placeholder guard. Louis Beauchamp's lines keep his hesitations and false starts and say "barco volador", like his topic "mi barco volador". Everyone else says "aeronave" for airship, the quest included ("La aeronave de retazos"); a line whose English says "flying ship" keeps "barco volador" (term row `airship.vehicle`).

Why: forcing the guard would let any other dropped token through unseen. Louis stammers throughout the English; the stammer is his character. One English word gets one Spanish word everywhere else (the owner, 2026-10-22).

Rejected:
- Smoothing Louis's false starts into fluent Spanish: it loses the character the English draws.
- Taking his "barco volador" as the corpus term for airship: it is his own phrase.

## DEC-0109. A line keeps what its English promises, not what its script does (2026-09-08)

Rule: A line says what its English states even where the script implements it differently: Brynjolfr's "twenty-four hours" stays, though BrynjolfrScript counts day changes. Add no claim the English does not make.

Why: the translation renders the author's text, not the engine's mechanism; a line rewritten to describe its script, or given a claim the English lacks, is a new line, not a translation.

Rejected: rewording a promise to describe the script's timer or counter; keeping an upstream claim the English does not make (the "perfection" boast in Brynjolfr's refusals).

## DEC-0128. Bloodmoon quest phrases and filtered topics in the speaker test (2026-09-09)

Rule: A "smuggling ring" is "una red de contrabando". "atone" in the Skaal loyalty quest is "compensar", the verb of the topic "mucho que compensar". "Templo" names the Tribunal Temple and is not put into Imperial Cult prose; shrine services stay "servicios del santuario". The speaker test also clears a topic whose every info has a speaker, faction or cell filter the line's speaker cannot meet. Rulings: "rumbo a", not "camino de"; a drunk's "spirits of the gods" is "licores"; "cursed with" is "padecer la maldición de"; a hedge stays hedged, an agentless passive agentless; Engar's twins say "¿qué quieres de mí?".

Why: "anillo de contrabando" only linked Fargoth's ring topic. A term for "atone" or "shrine" would flag every guild "Do you wish to atone?" and every shrine.

Rejected:
- "anillo de contrabando".
- "pero igual te hablo": Rioplatense "igual", and Mexican "te hablo" is a phone call.

## DEC-0129. A cell word names what the room is and paints no wrong topic (2026-09-09)

Rule: A cell's head noun renders what the room is, and must not hold a topic id that would link a wrong topic in every line naming it. "Fort Frostmoth, Imperial Cult Shrine" is "Fuerte Frostmoth, Santuario del Culto Imperial"; "General Quarters" is where people sleep ("Sadrith Mora, Aposentos Comunes Tel Naga", "Fuerte Frostmoth, Barracones"); the Hawkmoth Legion Garrison is "Ebonheart, Cuartel de la Legión Hawkmoth", while the verb phrase "tiene guarnición" is not the place and stays.

Why: Lines that name a cell take its words (DEC-0014), so a wrong word spreads to them and links its topic; "santuario" is the corpus word for Imperial Cult shrines.

Rejected:
- "Templo del Culto Imperial": a shrine is no temple, and "Templo" links the Tribunal Temple topic.
- "Cuarteles Generales": a false friend (headquarters).
- "Guarnición": it paints the topic "guar" in Briring's lines.

## DEC-0133. Quest titles, journal tense, sanctioned link drops (2026-09-09)

Rule: An English gerund or imperative quest title is a Spanish infinitive ("Recoger jalea de scrib"); "Hortator" is "Adalid" in titles too; tribe titles are the bare "Nerevarine Urshilaku"; the Imperial Cult alms titles keep "Misión". A quest name never carries a link, so a protect failure on a Name record never keeps a mistranslated title. Journal events take the preterite ("Maté a X"); the present perfect only for a current state. Links born of mistranslations or typos, common-word accidents and ids subsumed by a longer live topic may be dropped. "retribution" in BM_Retribution is the wergild the player collects, "compensación".

Why: OpenMW renders quest names as plain strings and parses hypertext only in entry bodies.

Rejected: "Recolectando..."; "Nerevarine de los X"; "castigo" for the wergild.

## DEC-0135. The game opening speaks with one voice (2026-09-09)

Rule: The opening (Jiub, the prison-ship crew and guards, the census office, Sellus Gravius and the CharGen scripts) is plain and curt ("Levántate. Eso es. Estabas soñando. ¿Cómo te llamas?") and never genders the player ("¿Sí? ¿No entiendes algo?"). Its voiced lines are the reference for the Spanish audio. Tutorial messages use Latin American input words ("presiona", "haz clic", "gatillo", "palanca"). A Say subtitle keeps one sentence per English sentence. The "release fee" is money the player receives.

Why: it is the first Spanish every player hears; subtitle and audio must end together.

Rejected: "Aquí es donde te quieren" (reads as affection); "¿Sí, confundido?" (genders the player).

## DEC-0139. The Morrowind.ini strings: class quiz and level-up messages (2026-09-09)

Rule: Each quiz question is a present-tense scene in tú; each answer stands alone, a question where the English answer is one, a statement otherwise. The ini strings never gender the player: nouns, impersonals and common-gender words replace agreeing adjectives. Levels 5 and 9 share one text. "clawsnare" is "la trampa de un cazador"; "pitchfork" is "trinche", "Telepaths" "telépatas", "embarrassing" "vergonzoso", "but rather" "sino que", "bloody him" "lo harás sangrar", and "motivo de orgullo", not "timbre de honor".

Why: OpenMW shuffles the three answers (`apps/openmw/mwgui/charactercreation.cpp`); the strings address the player directly.

Rejected: "tridente" (another tool); "las prisas" (peninsular); a new pun for level 13's mysteries and masteries (it would invent content); an adjective for level 17's "meaner" (the noun "en crueldad" keeps it ungendered).

## DEC-0141. "me agradeció que" and "me dio las gracias por" are both fine (2026-09-09)

Rule: "me agradeció que" and "me dio las gracias por" are both idiomatic for "thanked me for"; neither is swept toward the other.

Why: both are current Spanish, so a sweep would change text for no gain.

Rejected: unifying the corpus on one of them.

## DEC-0143. The months, Frostfall and the first book rules (2026-09-09)

Rule: The twelve months are proper names capitalized as the sMonth GameSettings show them (Lucero del Alba ... Estrella Vespertina), in book names and datelines too; Frostfall is "Caída de la Escarcha". A book addressed to the player does not gender the player. A book name cut to fit its name field is written in full in the title line. Books with identical English get identical Spanish, and a gendered variant differs by gender alone. "tedious" is "pesado"; "al uso", "ni de lejos" and "las más de las veces" are peninsular; "welcome back" is "bien recibidos"; "la Isla Summerset" keeps its article.

Why: the game's date display capitalizes the months, and pass 4's sentence case had split the corpus.

Rejected: "Deshielo" for Frostfall (a thaw, the opposite season). "penoso" for tedious (reads as embarrassing). "bienvenidos de vuelta".

## DEC-0144. Incantations, speech in narration, the sermon closing (2026-09-09)

Rule: A vocative epithet in an incantation fronts its adjective ("¡TEMIDO LOBO, FUERA!"). In books the raya opens a speech, at a paragraph's start or after narration inside it ("Gyna suspiró: —Debes..."); straight double quotes there are also right, and neither is swept to the other. The sermons close "El final de las palabras es ALMSIVI" in every volume. "la Morag Tong" is feminine; "AETHER" is "ÉTER"; "gilled" is "branquias".

Why: the fronted adjective is the evaluative reading the prose brief exempts; one series takes one closing formula. A raya after narration is ordinary Spanish fiction, books add no paragraph break, and the books mix both forms.

Rejected: "agallas" for gilled; quotes only after narration (a sweep of about 230 book lines to no better Spanish).

## DEC-0145. The engine UI is not bound to the neutral LatAm target; the line is drawn by file location (2026-09-09)

Rule: Strings in `layers/core/assets/l10n/` take the forms most familiar in Spanish software and game menus, peninsular ones included; everything in `layers/core/plugins/` stays under GUIDELINES "Variety". "HUD" and "Shaders" stay English, and VSync and Post Processing are translated. A label shared across contexts agrees with the shared string (`OMWEngine:VSyncAdaptive` is "Adaptativo", beside "Activo"/"Inactivo"), and the renderings live in `docs/evidence/145/20260909-l10n-term-table.md`.

Why: A graphics menu is not game prose, and OpenMW ships no Spanish for its own bundles. All five shipped translations keep HUD and Shaders.

Rejected:
- Exempting UI strings wherever they live: GameSettings mix menu labels with prose and carry no marker.
- Engine terms in `layers/core/terms/`: engine vocabulary would compete with Morrowind's in `just term` lookups.
- A separate UI term collection: more machinery than a few dozen terms justify.

## DEC-0147. What the engine UI files say (2026-09-09)

Rule: A GMST-mapped key copies its GameSetting's Spanish, Title Case included, save its placeholder (`{save}` for `%s`); other keys take sentence case but match a mapped sibling beside them ("Invertir Eje X"). OMWControls uses Morrowind's key-binding words, triggers not yet dehardcoded get human labels, and `input.ACTIONS.<Name>` stays verbatim; the calendar uses the Tamrielic months and weekdays; Windowed Fullscreen is "Ventana sin bordes"; "N/D" and the unit abbreviations stay. `sDifficulty`, `sEasy` and `sHard` are Morrowind-plugin GameSettings; the release ships the l10n tree.

Why: Flipping "Strings From ESM Files Have Priority" must change no word. Without those three GameSettings, `esmfallbacks.lua` invents English that outranks `es.yaml`.

Rejected: "Pantalla completa en ventana" (28 characters in a 200px box; sitting near "Borde de la ventana" is an accepted cost, as in ru); Sunday..Saturday (no GameSetting reaches them; the books use the Tamrielic days); omitting the Difficulty GameSettings to keep the plugin a pure overlay.

## DEC-0150. Topics an inverted mark blocks are reached by rewording (2026-09-09)

Rule: A topic right after "¿" or "¡" never links, so the fix is wording:
- the verb first;
- a lead-in ("¿Hablas de...?", "¿Te refieres a...?");
- a moved vocative;
- a reported clause.

A question-shaped id keeps its plain form and is reached with a lead-in ("¿Y quién eres tú?"). A rewrite may not put another topic behind the mark. Two cases take a `link-keep.tsv` row instead: a homonym the English does not link, and a line whose own result script adds the topic.

Why: OpenMW starts a match only after a separator byte, and the player learns topics from what NPCs say, so a blocked link can stall a quest.

Rejected:
- Punctuation tricks (no space after the mark, a dropped mark, a zero-width character).
- Renaming a question-shaped id to carry the mark (other lines say it mid-sentence and would stop linking).

## DEC-0152. Spell names: faithful first, one word per family (2026-09-10)

Rule: A spell name renders the English sense, with flavor in the wording (coinages per DEC-0031). One English family word takes one Spanish word on every member: Wild "desatado/a", the Assured rung the bare family name, Masterful "magistral", Surpassing "insuperable", Dire "horrendo", Great and Greater "mayor" after the head, Grace "Gracia de X" against Blessing "Bendición", -bloom "Brote de X", Burden "Sobrecarga". Resist names drop the article, as the effect does ("Resistir fuego"); "Resist Corpus Disease" keeps the vanilla "corpus". Race words are adjectives ("Fuerza orca"); a birthsign power follows its birthsign's name. Two vanilla data bugs stay apart from their twins: "hand of azura" keeps "Mano de Azura", and the sureflight "Surpassing Sunlight" is "Tiro firme insuperable". Leading articles ("El beso de Vivec") are house style.

Why: the upstream split each family into several shapes.

Rejected: a real-world diagnosis for a game disease ("Malaria", "Fiebres").

## DEC-0154. Creature names: sense from the corpus, ladders from the spells (2026-09-10)

Rule: A creature name takes its sense from what the game says of it (Game Rat is "Rata de pelea": they are bred and bet on in the Arena). Ladders follow the spell families (DEC-0152): Greater "mayor" after the head, Dire "horrendo". The Ancestor family takes the adjective "ancestral". "-lord" is "Señor" before the species ("Señor dremora"), while a personal Lord title stays. One machine keeps one Spanish name whatever the English order (Spider Centurion and Centurion Spider, "Centurión araña"). Coinages follow DEC-0031 ("Grahl guardaluz"), and the register follows the English ("Netch vaca" beside "Netch toro"). Forms are the `.creature` terms.

Why: the upstream read words in the wrong sense, made the guardian the ancestor's attribute and broke family ladders.

Rejected: "Gran fantasma del ancestro" (breaks the family and the ladder).
Rejected: "plagado" (not an adjective in this corpus).

## DEC-0155. NPC labels, bynames and epithets (2026-09-10)

Rule: A generic NPC label is sentence case with the head noun first, and its gender follows the record's female flag ("Profeta soñadora", "Jefa de contrabandistas"). A Nord, Skaal or Argonian byname is translated by sense, hyphenated where the English hyphenates, each content word capitalized ("Nelix Aliento-de-Mosca"); a one-word English byname takes none ("Yrgjol Puño de Acero"), and one real Spanish word wins over any compound ("Rompeolas", "Trotamundos"). A gang nickname follows the personal name ("Adren Dardo Negro"); a personal epithet keeps its capitals and a lower-case article ("Bronrod el Rugiente"). A given name upstream misspelt goes back to the English ("Broder Garil"). Each label is a `.npc` term.

Why: upstream split bynames wrongly, misread epithets and kept English word order; the sentence-case pass skipped Npc records. One-word clause: owner, 2026-12-01.

Rejected: English word order ("Dardo Negro Adren"). A capital article ("Bronrod El Rugiente"). Abbreviating to fit ("Herm. Oscura").

## DEC-0156. Item names: sense from the record, families from the spells (2026-09-10)

Rule: A unique item's name takes its sense from the record: its enchantment, mesh, script and the dialogue about it (Sunder "Quebrantador"; Fork of Horripilation is a table fork, "Tenedor"). Rung and enchantment words follow the spell families (DEC-0152): Wild "desatado/a", Cruel "cruel", Wounds "de heridas". Flame weapons say "de llamas" on every rung while Fire stays "de fuego"; the spell Flamebolt "Llamarada" and its rings are another family. Family words hold across slots: Demon "demoniaco", Devil "diabólico", Ancient "antiguo/a", Horny Fist "puño córneo"; the devotional Maran, Merisan and Stendarran are lower case. A robe family is one coined word each ("Túnica tragafuegos"). Forms are the item terms.

Why: the English keeps these senses and families apart, and the upstream collapsed them.

Rejected: "Divisor" for Sunder (the arithmetic word).
Rejected: moving every Flame rung to "de fuego" (it erases the English's Flame/Fire split).

## DEC-0157. Book titles: sense from the book, one shape per kind; Oblivion is Oblivion (2026-09-10, amended 2026-12-11)

Rule: A title takes its sense from the book. A series mirrors its English numbering: a bare numeral stays bare, a comma only where the English has one; v, v. or Vol. is ", vol. N", Volume ", volumen N", another word lower case after a comma (", parte N"). Each series and document kind keeps one shape ("Nota de X"); a Spell scroll, its spell's name. Titles take sentence case, or the English's lower case. Only over its width budget (DEC-0025) does a title shorten, in order: "vol."/"cap.", no article, no comma, "Pergamino: X", one abbreviated word, no "de" before the owner. Oblivion the plane is "Oblivion"; the mental state, "inconsciencia".

Why: the English tells a series from volumes and "v" from "Volume" (owner); old titles mixed senses and calques.

Rejected: ", vol." on every series, or for "Volume" within budget; "la Inconsciencia"; coined non-words ("Contrasol").

## DEC-0158. The 36 Lessons speak in one voice; archaic address in other kept records (2026-09-10)

Rule: In the 36 Lessons a group addressed takes vosotros, a god or lord addressed by an inferior the reverential vos, and a superior or an equal tú; "thou" alone is no reason for vos. Outside the Lessons a kept record's archaic vos stays, and the faithful address the gods in the plural ("protegednos"). The series keeps one word per image ("Rostro de Agua", "el simulacro", "tablilla", "andahuesos", "Esquina de Dagon", "me refiero a"), a sermon repeating another's English takes its wording, and sermons are edited by hand only.

Why: The series spoke in two voices; outside it a keep row marks the archaic register.

Rejected:
- Vos between peers (Vivec and Ayem).
- Tú for sermon 26's insolent wizard; period drama pairs insolence with vos.
- Tú for the archaic vos of other kept books (Nerevar and Dumac, the frost atronach).
- "concesiones" for the cosmological "compromiso".

## DEC-0159. Every name change is a term; common words are named here (2026-09-10)

Rule: A renamed name gets a term whose rationale says why. Its retired form goes in `rejected`, prose quoting it is swept, and a topic named after it is renamed with `tools/edit/rename_topic.py`. A `.legacy` term changes like any other. Two terms never own one English form, and match forms never catch a kept name, since lint excuses no core name (TOOL-0693). So a common word lint would match inside other names gets no term and is listed here: Star and Herd (personal names kept in English), Reflect "Reflejo", Wither "Marchitez", Woe "Aflicción", Tower Key "Llave de la Torre", Duke's Guard "Guardia del duque".

Why: lint matches a term's English as a whole word inside every name and line.

Rejected: a second term beside a `.legacy` one (ambiguous matches).
Rejected: retiring the `.legacy` ids (exceptions reference them).
Rejected: core name exceptions for common words (the store forbids them).

## DEC-0173. Spanish dialogue links exactly the topics its English links (2026-09-10)

Rule: A dialogue line links in Spanish exactly the topics its English links. A missing or extra link is accepted one line at a time, with its reason, in `layers/core/links.tsv`: an English accident (a common word in another sense), an inflection no Spanish line can carry, or a link to the concept the line is about. A `*` row is only for a Spanish id narrowed on purpose (`docs/links.md`). "business" in the trade sense is "negocio" and does not link Tribunal's "asuntos".

Why: Painting a topic teaches it, so a stray link teaches the wrong topic and a missing one hides a topic the English offers.

Rejected: A wildcard rule per topic for the big accidents: a row per line is exact, and a rewritten line drops out as stale instead of hiding behind the wildcard.

## DEC-0176. One Spanish topic per English topic across the masters (2026-09-10)

Rule: Each English topic has one Spanish topic, and every master's infos sit under it. A Spanish info keeps its English id, and the prev/next ids the English gives it, so the merged topic plays in English order. A journal `Name` is overridden the same way. A duplicate that is untranslated, or that nothing teaches, folds into its partner. A split stays only when each topic is reachable and no NPC answers both: Tribunal's "asuntos" (Dovor Oren) beside "negocio", and Bloodmoon's "reclutar guardias" beside "contratar guardias".

Why: a DELETED English id erases every master's infos under it, and an empty prev_id puts an info first in the merged topic.

Rejected:
- Merging a reachable split for one name.
- An AddTopic, or a link written into a line, to rescue a split.
- Renaming a mangled journal id without restoring its info id (that adds a second Name).

## DEC-0178. A Spanish line overrides its master's info by reusing its id (2026-09-11)

Rule: A Spanish record that translates a master info carries the English info id, so it overrides that line; a new id adds a second line, and the player gets it twice, once in English. A live twin beside a DELETED stub of the master id is a plugin's correction shape and keeps its ids. A Voice grunt keeps its onomatopoeia and translates its stage direction.

Why: OpenMW merges a plugin's infos into the master's by id and drops deleted ones once loading ends, so only the live twin plays (tools/checks/dupes.py cites the loader). `just dupes` replays the loader and gates both shapes.

Rejected: exception rows for duplicated lines (a duplicate is a bug, not a note); keeping invented ids and translating only the lines the pairing missed.

## DEC-0184. GameSetting string values take sentence case (2026-09-11)

Rule: Interface labels in GameSettings follow the names rule: the first word of each sentence and proper nouns keep their capital, nothing else. Recasing never rewords. Two families keep their case (the `gmst` rows of `layers/core/tables/case-exceptions.tsv`): the `sKeyName_` key caps, and `sStartCellError`, which quotes the start cell's shown name verbatim. `sStartCell` and `sDefaultCellname` are cell names (DEC-0634); "Tierra salvaje", the default's shown name, is a common noun phrase.

Why: The labels are ordinary Spanish, like every other name (DEC-0026). A key cap is the text printed on a key, and a cell name is shown verbatim.

Rejected: rewording a label while recasing it, since each wording is its own call; recasing a topic id that quotes a label, which is a `rename_topic.py` decision and not a casing one.

## DEC-0185. Topic ids take sentence case (2026-09-11)

Rule: A topic id takes sentence case and follows the English id's own first capital ("pociones de restaurar salud", "Intervención divina", "Último enano vivo"); an id that names an item takes the item's name ("Lanza de la amarga piedad"). Every rename, case-only included, goes through `tools/edit/rename_topic.py`.

Why: ids that quoted a label in Title Case, or lacked accents, split from the prose that links them.

Rejected: recasing topic ids by hand.

## DEC-0186. Willpower, major and minor skills, wise women (2026-09-11)

Rule: Willpower is "Fuerza de voluntad"; Major and Minor Skills are "Habilidades mayores" and "Habilidades menores" on every label and slot message. "mujer sabia" follows the English's own case line by line (DEC-0063); the two Class records stay "Mujer sabia" as class names in sentence case.

Why: the effect descriptions already had the preposition; mayores and menores are the usual Spanish pair.

Rejected: "primarias/secundarias" (upstream's wording, not a decision); a one-word attribute for Willpower (nothing natural exists); "Fuerza voluntad".

## DEC-0187. A cell keeps a bare proper noun and takes title case (2026-09-11)

Rule: A cell whose English name is a bare proper noun (a Nordic barrow, a Dunmer ruin, a settlement) keeps it in Spanish; a name with a generic head noun is translated ("Solstheim, Túmulo Bloodskal"). Cell names are title case, and "de(l) + title-holder" keeps its capital ("Vivec, Oficinas del Canónigo").

Why: A cell name is a title the player reads on the door and the map, and the tree's cell names already follow this.

Rejected:
- "Vivec, Oficinas del canónigo" to match the prose: it puts a cell name on the prose register and breaks with every other title-holder cell.
- Recasing prose to the cell's capitals where the English prose is itself plural and lower case ("las oficinas del Censo e Impuestos"): the Spanish follows its original.

## DEC-0188. A list line in an invoice, contract or recipe is not a heading (2026-09-11)

Rule: In an invoice, contract or recipe, a list line's item part follows the item record's name verbatim, and the rest of the line is sentence case.

Why: The line names a record and then runs on as prose, so neither part takes heading case.

Rejected: Heading case for the whole line.

## DEC-0189. "kill" is matar; asesinato is for murder (2026-09-11)

Rule: "murder" and "assassin*" are asesinato, asesinar, asesino. A plain "kill", "slay" or "slain" is "matar" in the plain register, "dar muerte" in the formal one (councilors, priests, writ journals), and "murió" or "muerto a manos de" where the English is passive. A Morag Tong writ killing is an execution, never asesinato. Where the deed is plainly a criminal murder (the Vivec seven victims, the Black Dart Gang, Nerevar, Sotha Sil, Llethan) asesinato stays, and "asesino" renders "killer" when the speaker condemns the killing.

Why: the English keeps kill and murder apart, and the game's law turns on it: a legal duel, an honorable writ, the Redoran rule against murdering kin.

Rejected: "matar" for every "kill" (flattens the murder plots). Renaming the topic ids "Drerel fue asesinado", "asesinado por los de tu clase" and "alguien asesinado": they stay, and the lines that link them keep the word.

## DEC-0192. Dunmeris words stay verbatim; in-world words take no markers (2026-09-11)

Rule: Dunmeris vocabulary such as "n'wah" and "s'wit" stays verbatim, lower case mid-sentence. In-world vocabulary carries no italics, asterisks or quotes. The slur "fetcher" is `fetcher.slur`, "recadero".

Why: an untranslated in-world word reads as exotic, not as a gap. Nothing in the pipeline renders italics; asterisks show in the UI, and the voice synthesis speaks them.

Rejected: translating "s'wit" (it scattered into five Spanish insults). Marking in-world words with italics, asterisks or quotes.

## DEC-0194. Onomatopoeia is Spanish; "deber de" is supposition (2026-09-11)

Rule: A subtitle that writes a sound takes a Spanish onomatopoeia: laughter "ja", a hiss "fsss" or "sssss", the sneeze "¡Ah... ah... AH... ACHÍS!" in every twin, contempt "¡Bah!", assent "Ajá.", pain "¡Ay!"; grunts carried over as they are ("¡Ungh!", "¡Umph!") stay. "deber de" marks supposition and plain "deber" obligation. "achís" is on the vosotros stop list of `tools/checks/variety.py`, which reads the -ís ending as a verb.

Why: An English sound spelling means something else to a Spanish reader ("Ha" with a silent h, "Uh-huh" read as "Oh-oh").

Rejected:
- "¡Grrr!" for a Khajiit growl; the settled form is "Grrrr".
- "Venga" for "Come on then", which is peninsular; "Vamos".

## DEC-0200. The plugins carry every base-game record in its last expansion shape (2026-09-11)

Rule: An overridden record starts from the last-loaded master's version and adds only the translation. A non-text field that matches an earlier master is a revert, and the drift check fails on it. Compiled bytecode is never touched. The GameSettings Bloodmoon and Tribunal fill in keep their engine values: `sMagicCreature01-03ID` and `sMagicFabricantID` hold creature ids. Their effect names follow the file's "Invocar"/"Llamar" style ("Llamar al lobo", "Invocar fabricado").

Why: An ESP loads after every ESM. A pre-expansion copy silently undid Tribunal and Bloodmoon patches: silver flags, sounds, script fixes. OpenMW compiles scripts from source, and tes3conv never recompiles.

Rejected: dropping the reverted records (most carry a Spanish name); recompiling bytecode by hand; "correcting" Tribunal's duplicate `PCRaiseRank` in `treboniusScript` (vanilla runs it; faithfulness wins).

## DEC-0202. Which plugin overrides a record; journal ids and titles (2026-09-11)

Rule: Only the Morrowind plugin overrides a record that vanilla defines only in Morrowind.esm. It also keeps the expansion-only String GameSettings, which need no master. A live journal or info id never changes, and quest titles sit on the vanilla-id Name record in both the Tribunal and the Bloodmoon plugin. Records byte-identical to their last English master stay until coverage is settled (STATUS "No-op records"), except DEC-0634's and the number GameSettings: no plugin of core holds a Float or Integer one (owner, 2026-12-28).

Why: a second copy translates nothing and drifts. Saved games find a journal entry by its id, and the engine finds a title by its Name flag (references/openmw f4bec414, `apps/openmw/mwdialogue/quest.cpp`). `just coverage` pairs records field by field, so a deleted copy reads as untranslated. It never reads a number setting, and a copy of one undoes every mod that tunes it and loads above core, as Rebirth's Game Settings add-on does.

Rejected: titles in the Bloodmoon plugin only (a Tribunal-only install loses them).
Teaching `coverage.py` that a record identical to its master needs no override (it would miss an absent untranslated name).
A reviewed-identical list (thousands of rows restating the copies).

## DEC-0205. The last master is the source on the text side too (2026-09-11)

Rule: When a later master rewrites a text we translated, the rewrite is the source; when it blanks a name, our name is blank too. Exception: the two loading messages Bloodmoon collapses to "Loading Area" keep "Cargando interior" and "Cargando exterior", since OpenMW never reads them.

Why: a player with the expansions sees only the last master's text, so an older text translates something no player sees. An unnamed activator shows no tooltip, as Bethesda wanted for its script props.

Rejected: keeping a fuller older text that describes an effect wrongly (DetectAnimal). Keeping a blanked name as a courtesy tooltip.

## DEC-0208. The journal flags that differ from vanilla are deliberate (2026-09-11)

Rule: The quest flags that differ from vanilla stay: they close a decline branch Bethesda left open, or reopen it with Restart (EB_Bone, EB_Invisible, EB_Unrequited, HH_EggMine, MV_BountyHunter), drop a redundant title (HR_Shurinbaal), or add the title VA_VampChild lacked. A1_6_AddhiranirrInformant 45 and 60 carry the Finished flag Bloodmoon.esm gives them in every plugin, the Tribunal one included. The quests with no title or two titles are vanilla's own state and stay as they are. Never add a second journal entry at an index that already has one.

Why: The engine resolves a journal index to the first entry that carries it, so a second entry at that index never fires (references/openmw apps/openmw/mwdialogue/journalentry.cpp#JournalEntry::idFromIndex). The review is docs/evidence/208/20260911-journal-flags-review.md.

Rejected: reverting every flag to vanilla, since most are real fixes.
Rejected: keeping a duplicate entry at one index for save compatibility, since it never fired, so no save names it.

## DEC-0209. "honor" is honrar; glorificar only for glorify (2026-09-11)

Rule: Where the English says honor, honors or honored, the Spanish says honrar. "glorificar" renders only glorify, exalt or glory. "unmourned" is "no llorada".

Why: glorificar is to give glory to a god. In "He honors blood of the tribe unmourned" it inverts the sixth trial: the Incarnate pays a debt; the tribe is not glorified.

Rejected: keeping "glorificar" for honor in a line to match its neighbours.

## DEC-0214. A prose divergence from a term closes one way (2026-09-11)

Rule: A prose divergence from a term closes by one move, chosen on the English: take the term's form; add a scoped exception for another sense or for prose that spells out a width-shortened name (it may keep a preposition the name drops); or, when only number differs, add the plural to the term. An exception's reason must describe its line; one that does not may hide a second rendering, which then takes the term's form.

Why: lint gates divergences at zero.

Rejected: one exception per plural (it records nothing, goes stale).
Rejected: cutting prose to a width-shortened name (width is not translation).
Rejected: contracting a phrase to a name that drops a topic link ("el cohesor de los dwemer").
Rejected: widening an exception to give one title a second name ("gran maestro").
Rejected: a wrong word with a corrected reason (one Spanish word for two English).

## DEC-0217. Thousands follow the RAE rule, with a plain space (2026-09-23)

Rule: Up to four digits take no separator ("1000 septims"); five or more are grouped in threes with a plain space ("30 000 de oro"). Years and era dates ("3E 427"), ids, colour codes and script code never change.

Why: The point and the comma each mislead half of Latin America. The RAE prefers a no-break space, but OpenMW's bitmap-font loader cannot draw U+00A0 in the Morrowind fonts (`components/fontloader/fontloader.cpp`, f4bec41).

Rejected:
- The point ("30.000", Spain and the Southern Cone).
- The comma ("30,000", Mexico and Central America).
- U+00A0, which the font does not draw.

## DEC-0219. Rank greetings use the Faction record's rank (2026-09-23)

Rule: A greeting names the speaker's rank as the Faction record has it, lower case after a comma and capitalized only at a sentence start. The Morag Tong is feminine ("la Morag Tong") and its thralls are "esclavo", "esclavo blanco" and "esclavo ciego"; Redoran's House Father, Brother and Cousin are "Padre/Hermano/Primo de la Casa Redoran", the House's name as every other Redoran rank greeting says it (owner, 2026-12-26).

Why: The rank in a greeting must match the rank the faction gives.

Rejected:
- "Siervo" or another word for the thralls: the greeting would name a rank the faction does not have.
- "de la Casa de Redoran": its reason, a House Redoran topic link the plain name would make, ended with DEC-0720, where only markers link.

## DEC-0220. Devil is "diabólico", Fiend "maligno" (2026-09-23)

Rule: In item names and the prose that cites them, Devil is "diabólico", Fiend "maligno" and Demon "demoniaco", and the families never cross. The quest topic for Anareren's blade and its lines say "Tanto diabólico de Anareren", the English topic's spelling (the weapon devil_tanto_tgamg keeps its record's "Anarenen"); the generic "devil tanto" is "Tanto diabólico", "fiend tanto" "Tanto maligno". Owner's call.

Why: "Tanto maligno" is already the Fiend Tanto, so the owner's first choice put the Fiend word on a Devil weapon.

Rejected:
- "Tanto maligno de Anareren": the Fiend word on a Devil weapon.

## DEC-0221. The Enchant skill is "Encantamiento" (2026-09-23)

Rule: The skill (`sSkillEnchant`) is "Encantamiento", and prose that names the skill follows. The Enchanting menu title (`sEnchanting`) stays "Encantar", an action. Two exceptions keep the verb: where "encantar" is the link to the topic `encantar` (the skill lists in "Requisitos" and "disciplinas de mago"), and the "tu habilidad de encantar" lines.

Why: Every other skill name is a noun, and spells already said "encantamiento". In the exceptions, the noun would add a topic link the English lacks or break one, and the verb reads correctly there.

Rejected: changing the spells to "encantar" ("Fortalecer hab. encantar").

## DEC-0222. Rally is "Envalentonar" (2026-09-23)

Rule: The Rally effects are "Envalentonar criatura", "Envalentonar humanoide" and "Envalentonar bestia" in the GameSettings, spells and prose that list them, and the spell "Rallying Touch" is "Toque envalentonador". Owner's call.

Why: Rally lowers the target's flee rating, the opposite of Calm; the upstream "Tranquilizar" was a near synonym of Calm's "Calmar".

Rejected:
- "Tranquilizar": Calm's sense, for the opposite effect.
- "Enardecer": too close to Frenzy's "Enfurecer".

## DEC-0224. Rogue Telvanni are "Telvanni renegados"; a topic takes its prose's settled form (2026-09-23)

Rule: "Rogue Telvanni", the chartless settlements, is "Telvanni renegados" in topic and prose; a real rogue ("the most subtle rogue") stays "pícaro". A topic that reached its prose only under a different name takes the prose's settled form, renamed through `tools/edit/rename_topic.py`.

Why: "pícaro" reads as a trickster or the Rogue class; "renegado" is the project's word for that sense of rogue ("Nigromante renegado").

Rejected: "pícaros Telvanni".

## DEC-0233. Every arch- title takes "archi-" (2026-09-23)

Rule: An English "arch-" title takes "archi-", keeping Spanish's historical fused forms: archicanónigo, archimaestro (the Redoran rank "Archimaestro"), archiordenanza, arcipreste, arzobispo, archimago, Archimagíster (plural "archimagísteres"). They are lower case in running prose ("el archicanónigo Saryoni") and take no "señor". "supremo" renders only an English supreme, chief or High ("dios supremo", "gran consejero supremo" for Lord High Councilor). "Buoyant Armiger" keeps the corpus form "Boyantes Armiger".

Why: one English family had two Spanish shapes; keeping the family together counts for more than the upstream's familiar wording.

Rejected: "supremo" for arch-: an adjective of degree that reads "most exalted". "maestro supremo" for the Redoran Archmaster alone. "arzo-" coinages ("arzocanónigo"): a fossil that survives only in arzobispo.

## DEC-0235. A Spanish-only stray link is reworded only where it paints (2026-09-23)

Rule: A prefix link the English lacks ("Mara" in "maravilloso", "guar" in "guarnición") is reworded only when a real NPC can both say the line and answer the topic. Test the NPC's race, class, faction, sex and cell against the line's filters and every response's filters. The reword is a natural synonym ("magnífico", "tropas", "Mantén la distancia"). Three kinds of line stay as they are: lines that cannot paint, lines whose English links the same id as a prefix ("Maran", "guars"), and protected names.

Why: most strays never paint, and where they do not, the stray word is the right word.

Rejected:
- Rewording every Spanish-only stray.
- Renaming "Mara" or "guar" (they are the English names).
- Keep rows for prefix strays (`topic-graph` does not see them, so the rows would be stale).

## DEC-0236. A cell id keeps the English prefix coverage (2026-09-23)

Rule: When an English dialogue cell filter, GetPCCell or ShowMap literal covers a cell by prefix, the Spanish id starts with the Spanish of that prefix, then ", <Parte>" ("Vivec, Hlaalu, Tesorería", "Caldera, Mina", "Cueva Koal, Entrada"). A sub-room follows its parent, and a colon in the English stays a colon, siblings alike ("Mournhold, Templo: Sótano", "Mournhold, Palacio Real: Salón del Trono"). A Vivec interior whose English starts with no canton keeps its name; Dwemer ruin exteriors read "<Nombre>, Ruinas".

Why: Siblings share the prefix on the map and in prose, so a family of rooms reads as one place. Until C1 the prefix also kept the filters, GetPCCell and ShowMap covering the right cells (openmw f4bec414, apps/openmw/mwdialogue/filter.cpp). Ruins share one map label.

Rejected:
- "Vivec, Hlaalu Tesorería": not Spanish word order.
- A second ShowMap line for "Ruinas de Nchuleft": its map label would differ from its siblings.

## DEC-0244. A god's epithet in apposition is lower case; a byname keeps its capitals (2026-09-23)

Rule: An epithet in descriptive apposition, saying what a god is, is lower case: "Julianos, dios de la sabiduría y la lógica", "diosa del amor", and a list of them ("Boethiah, príncipe de las conspiraciones; ... Mehrunes Dagon, príncipe del desastre"). A byname that stands for the name keeps its capitals: "la Señora de la Misericordia", "el Poeta-Guerrero", "el llamado Príncipe de las Conspiraciones", "Almalexia la Guardiana". `layers/core/tables/proper-nouns.tsv` lists bynames only.

Why: The Ortografía (RAE, 2010, 4.2.4) capitalizes an epithet only when it stands for the name ("el Libertador", "Alfonso X el Sabio").

Rejected:
- The English title case in every epithet: a calque of English capitalization.
- Lower case for bynames too: the RAE keeps their capitals.

## DEC-0250. A magic school in prose is lower case (2026-09-23)

Rule: A magic school named in running text is lower case ("la escuela de alteración", "las escuelas de magia", "un maestro de la ilusión"). The capital stays where the word stands alone as a label (the skill list, menus, the MagicEffect school names, GMSTs) and at a sentence start.

Why: Every use names a discipline, not an institution, and the Ortografía (RAE and ASALE, 2010) writes branches of knowledge and schools of thought in lower case ("la física", "la escuela impresionista"). The spell topics are lower case too ("hechizos de alteración").

Rejected:
- "Escuela de Alteración" as a proper name: the schools are not institutions, and it clashes with the spell topics.
- "escuela de Alteración", the skill as a game term: no backing in the Ortografía.
- "Escuela de alteración": a half-capitalized shape Spanish does not use for names.

## DEC-0253. "Bendita" is Almalexia's devotional title (2026-09-23)

Rule: "Bendita" before Almalexia is capitalized as her title. In running prose it takes the article ("La Bendita Almalexia la Guardiana es...", "la voz de la Bendita Almalexia"); a list item or a title drops it ("Bendita Almalexia la Guardiana, San Nerevar el Capitán...", "Homilías de Bendita Almalexia").

Why: Spanish devotional usage writes such a title with a capital and the article ("la Santísima Virgen"), and the sibling lines read "Lord Sotha Sil el Mago" and "Lord Vivec el Poeta".

Rejected:
- A capital with no article everywhere, like "San" and "Lord": at a sentence start "Bendita Almalexia la Guardiana es..." reads as "Blessed be Almalexia".
- Lower-case "la bendita Almalexia": a plain adjective, which loses the title beside "San" and "Lord".

## DEC-0258. Twin copies of a drifting line take one wording (2026-09-23)

Rule: Every copy of one speaker's line with the same English takes one Spanish, chosen against the English, the terms and the topic ids each copy must keep. A copy that must say something the others must not (an item word a reused info gets wrong, a topic id only one plugin has) differs on purpose and gets a `twins-keep.tsv` row with the reason.

Why: a player who meets the line twice sees the drift, and an inherited majority wording has no authority of its own.

Rejected: choosing the wording by majority; forcing one wording on copies whose English needs different words (the terms or a topic id then fail in one copy).

## DEC-0264. The prophecy's trials are lower case (2026-09-23)

Rule: An ordinal trial of the prophecy is a numbered step, not a name, and is lower case: "la primera prueba", "la cuarta prueba", "las siete pruebas". The prophecy's own name keeps its capitals ("las Siete Visiones"), and the topic ids stay as they are, since links ignore case.

Why: Spanish writes a numbered series in lower case ("el séptimo sello", "la quinta plaga", "los doce trabajos de Hércules"); capitals read as English-style capitalization to a Mexican reader.

Rejected: "la Cuarta Prueba": it follows the English majority and the old proper-noun rows.

## DEC-0265. Unmarked wording for the player when a line is rewritten anyway (2026-09-23)

Rule: (1) When a line is rewritten for another reason, a wording that leaves the player's gender unmarked ("Eres de fuera", "Te damos la bienvenida") is preferred if it reads as naturally and keeps every topic id the line must keep. Otherwise a line that cannot be split by player sex (DEC-0388(7)) takes the masculine, the Spanish generic default. No pass seeks such lines out, and earlier unmarked wordings stand.

Why: an unmarked wording serves both sexes where no split is possible, but forcing one costs naturalness.

Rejected: putting the unmarked rewordings back to the masculine: each was needed anyway and reads naturally. A pass rewording lines to avoid gender: it cannot cover every line, and some rewordings come out stiffer.

## DEC-0268. "pinta" for appearance is rewritten; "tipos de mala pinta" stays (2026-09-23)

Rule: "pinta" meaning looks ("tener buena/mala pinta", "qué pinta") is rewritten line by line as "te ves", "se ve", "aspecto", "cara de" or a like wording the English supports. "tipos de mala pinta" and its forms stay, and so does "pinta" for a horse's coat. A `variety-lexicon.tsv` row flags the appearance sense.

Why: A Mexican reader understands the appearance sense but hears Spain in it. "tipos de mala pinta" is common across Latin America.

Rejected:
- Rewriting "tipos de mala pinta" too ("tipos sospechosos", "con mala facha").
- Leaving every use.

## DEC-0274. A line that describes its speaker is split into Male and Female copies (2026-09-24)

Rule: A line in any topic with no speaker-sex filter, whose words describe the speaker ("Soy herrero", "orgulloso") and which women say, becomes two infos: the original filtered Male, and right after it a Spanish-only Female copy, otherwise filtered the same, changing only the words about the speaker. Both keep every topic id; where the feminine would drop one, the Female copy is reworded (DEC-0277). A pair `gender_only` does not read as agreement ("este"/"esta") gets a `twins-sex-words.tsv` row.

Why: owner, 2026-09-24: the ideal rendering; a masculine label on a woman reads as an error in Spanish.

Rejected:
- Wording without gender ("Pertenezco al clero..."): roundabout, and some classes have no neutral form.
- The masculine as a generic label, or a mix.
- Leaving a line unsplit because its feminine drops a topic id or its link is nearly unreachable: the speakers decide it.

## DEC-0277. Wording of the Female copies of a speaker-sex split (2026-09-24)

Rule: A Female copy changes only the words about the speaker; words about the player (DEC-0388) and generic ones ("un buen bardo") stay. A class noun takes its regular feminine (herrera, caballera, barda, sacerdotisa); the Clothier is "costurera", the Merchant "una mercader", the Boyante Armiger epicene, the Redoran noble "caballera y campeona del clan". Where the feminine would drop a topic id, the copy is reworded so the id names the trade, not the speaker; each such pair is a `twins-sex-words.tsv` row.

Why: the regular feminines read naturally in context ("Soy barda" cannot be the Mexican wall there); the rewordings keep the link without a masculine noun for a woman.

Rejected: "ropera" (a wardrobe); "mercadera" (rare); "dama caballero" (archaic, a title); "guardiana" for the priestess (links "guardia"); "yo misma hago de armero" (masculine for her); "el trabajo de armero lo hago yo misma" ("trabajo" links the topic "work").

## DEC-0283. 2920 datelines read as Spanish dates (2026-09-24)

Rule: A dateline in the 2920 series reads as a Spanish date, "10 de Caída de la Escarcha, 2920", and every volume keeps the series line "2920, El último año de la Primera Era".

Why: A date in Spanish puts the day before the month with "de"; one series keeps one series line.

Rejected: "Día 10 de Caída de la Escarcha": not how Spanish writes a date.

## DEC-0290. "dinastía" and "familia" before a dynastic name are lower case (2026-09-24)

Rule: "dinastía" and "familia" are common nouns and lower case before a dynastic name, with an adjective or alone: "la dinastía Septim", "la familia Lariat", "la dinastía coloviana", "la familia real". A proper name keeps its capitals ("el Imperio Septim").

Why: An English capital on a common noun is not copied, as Spanish writes "la dinastía Tudor"; the dialogue already wrote "dinastía Septim".

Rejected:
- The English capitals ("la Dinastía Septim"): a calque of English title case.
- Leaving it to each book: one Brief History volume had both forms.

## DEC-0291. The Brief History series and the Tel Fyr beings (2026-09-24)

Rule: A Spanish title drops the English article: "Breve historia del Imperio" on every name and title line and in the dialogue that cites it; the next line reads "Primera parte" .. "Cuarta parte", and prose says "tomo" for Volume. "the Sage X" is "el sabio X"; "Golden Age" is "la Edad Dorada"; "Summurset Isle" is "Isla Summerset". Wrathmen, Bonemen and Mistmen are "hombres de ira / de hueso / de bruma", lower case as ranks of beings. "the Changed Ones" is "los Transmutados". "Boat Ack" stays verbatim.

Why: the English article is a calque in a Spanish title; nothing in the game explains "Ack".

Rejected: "Una breve historia del Imperio"; "volumen N" on the title line; "los Furias" (masculine article, drops "men"); "Esqueletos" for Bonemen; "los Transformados"; "Acuse de Recibo de Barca".

## DEC-0293. Forms the House of Troubles run fixed for the books (2026-09-24)

Rule: bk_HouseOfTroubles_c and _o carry one text, with the impersonal "se le / se les" of DEC-0047. These forms hold across the books: Tsaesci's "Snake Palace" is "Palacio de la Serpiente" and Tang Mo "Mil Islas de los Monos"; "Mount Dagoth-Ur" is "Monte Dagoth-Ur", "Mount of Dagoth-Ur" "el Monte de Dagoth-Ur"; Guildmagister is "magíster del Gremio", Palatinus "el palatino"; "alto señor artesano"; Nocturnal is "la Señora de la Noche", "mistress" "señora"; "Associate Scribe" is "escriba asociado".

Why: each follows the shape of the English, and a rank word stays one word across the corpus (associate.legacy).

Rejected:
- the _o copy as the pair's text: it has "se los" in impersonal use.
- "escriba adjunto": a second word for the same rank, and a term exception.

## DEC-0294. A title line that is another heading; named artifacts; the Hunt (2026-09-24)

Rule: When a book's English title line is a different heading from its English name, the Spanish title line follows that heading ("Artefactos tamriélicos" in bk_Yagrum's_Book); "the title line repeats the name" is for a line that drifted in translation. A named artifact with no record keeps the English capitals ("Anillo de los Antepasados", "Amuleto de los Reyes"). Hircine's Hunt is "la Caza", "la Caza Salvaje" ("Cazas Salvajes"), "la Piel del salvador"; the ritual roles keep capitals (Cazador, Liebre, Presa Inocente), and "el maestro de la Caza" is an office.

Why: the English capitalizes a named ring, and three books already did.

Rejected: "anillo de los antepasados" in lower case. The name "Sabiduría tamriélica" as Yagrum's title line, a title its heading does not say.

## DEC-0295. An English capital on a common noun is not copied: "nuestro arte" (2026-09-24)

Rule: An English capital on a common noun is not copied: the necromancer's Art is "las artes de la nigromancia", "nuestro arte", "nuestras artes". Where the lower case would read as the fine arts, the wording carries the sense ("el estudio de nuestro arte" for "the study of the Art").

Why: The capital is an English typographic habit. The corpus already writes "las artes necrománticas" and "las artes oscuras".

Rejected:
- "Arte"/"Artes" with the capital.
- "las Artes de la nigromancia", which mixes two cases in one phrase.

## DEC-0296. Recipes, the Stranger verses, the guild charters (2026-09-24)

Rule: "nigromantes" is lower case, a member noun. An item line in a recipe takes the item's record name verbatim; the running prose stays lower case. "Copa del Tránsito"; "frasco" for flask. A book quoting the Stranger prophecy repeats Nibani Maesa's reviewed lines word for word, with the subjunctive after a future "cuando" ("Cuando la tierra se quiebre"). The guild charters read "Ley de Gremios", "coliseos" for the arenas, "el potentado Versidue-Shaie", and title lines "Estatutos imperiales del Gremio de X". bk_a2_1_sevenvisions is "Las Siete Visiones".

Why: one prophecy takes one text; the project's arena is "Coliseo".

Rejected: two texts for one English; ingredient names lower case mid-line; "Estatuto de Gremios" (clashes with "Estatutos"); "las arenas" (reads as sand); the book's own fuller rendering of the verses.

## DEC-0297. Lore names with no term row: cenagal, Nocturna, Puerto-Helado, Ebonheart (2026-09-24)

Rule: A scathe is an ashmire and takes its noun, "cenagal": "los Grandes Cenagales" in bk_guide_to_vvardenfell, "el cenagal" beside "cenagal de cenizas" in bk_poisonsong6. Nocturnal is "Nocturna" and Coldharbour "Puerto-Helado" in every record; Azura's realm Moonshadow is "Sombra de la Luna" (the spell stays "Sombra lunar"). Ebonheart is the city's one Spanish name, as its topic id and cell prefix.

Why: bk_poisonsong6 defines the scathe as an ashmire, so one noun ties the book that defines the word to the one that uses it as a name. Ebonheart must match the topic id and the cells, and no term defines another name.

Rejected:
- "las Grandes Brasas": embers, a heat sense the English does not give.
- "ciénaga" for the scathe: two nouns for what the English says is one thing.
- "Nocturnal" left in English in a book.
- "Ciudad de Ébano": an upstream leftover no term defines.

## DEC-0298. The city guides are one series (2026-09-24)

Rule: The five guides share headings and terms: "Servicios", "Figuras notables", "Transporte" ("Viajes y transporte" for "Travel and Transportation"), "sede de distrito", "puerto de zancador de ciénagas", "por un módico precio", "Puerta Sur", "Puerta Oeste". Where the Vvardenfell guide repeats a city guide's English it repeats its Spanish. A book says "Cuartel Extranjero"; the dialogue twins keep "Cantón Extranjero", bound by their links. The University of Gwylim Press is "la Editorial de la Universidad de Gwylim". Hetman Abelmawia is "Cacique Abelmawia", as the NPC and topic.

Why: the guides drifted across parallel chunks, and a book carries no links to bind it.

Rejected: "Personajes destacados". "sede del distrito de la Casa X" (reads as the House's district). "Cantón Extranjero" in a book (no such place). "hogar del Consejo Telvanni" (a calque). "Universidad de Gwylim Press" (half-translated).

## DEC-0299. The deed formula, "muthsera", the licences (2026-09-24)

Rule: A deed opens "Por la gracia de los ALMSIVI, señores y soberanos de todo", then "Sepan todos los dunmer por la presente que"; seals read "Sello del comprador", "Sello del vendedor". A licence repeats the other licence's Spanish where the English repeats it. "muthsera" is lower case before a name and as a mid-sentence vocative; a signature line or sentence start keeps the capital. A category line that is no item record takes sentence case, and "Artefactos d." keeps the coy abbreviation. "abad de Holamayan" is lower case; "wraith" is "aparición"; Crassius Curio's "dumpling" is "mi bomboncito".

Why: the style is a descriptive apposition (DEC-0244); "sera" is lower case in over 100 lines, and an English capital on a title word is not copied (DEC-0290).

Rejected: "Señores y Soberanos de Todo"; "Gobernadores"; "Firma" for Seal; "por el presente documento"; "Muthsera" mid-sentence; expanding "D." to "dwemer".

## DEC-0300. Every topic the English makes learnable stays learnable (2026-09-24, updated 2026-12-11)

Rule: A topic the English teaches through a spoken line is taught in Spanish through that same line, by a marker on the word the line says: the id, or a form a `.top` row maps to it. Every AddTopic names a live Spanish topic.

Why: the player learns a topic only from an AddTopic or from a linked line spoken by an NPC who answers it.

Rejected:
- An AddTopic for a topic the English teaches through a line.
- The id in the topic's own response only (a self-echo teaches nothing).
- A keep row for a lost topic.
- Renaming an id to the number and gender a line says (old saves lose it, DEC-0727), or forcing the literal id into a line whose natural wording can carry the link.

## DEC-0302. One letter writer, one formula; "Estimado señor:" (2026-09-28)

Rule: A writer who repeats an English formula across books repeats one Spanish formula: both Irgola letters close "Atentamente, / Irgola el prestamista". "Dear Sir," is "Estimado señor:". Two notes that share a coinage share its Spanish: Bashuk and Bugrol both write "jefes de ciudad" for "townbosses".

Why: "Atentamente" is the plain equivalent of "Sincerely", and the English does not warm it for a friend. The colon is the usual Spanish business salutation.

Rejected:
- "Un cordial saludo," in one Irgola letter and "Atentamente," in the other: one signer, one English formula.
- "Sinceramente,": a calque.
- "Querido señor,": not a business salutation.

## DEC-0303. The Poison Song series forms (2026-09-28)

Rule: The seven Poison Song volumes share one set of forms. The title line is the name split over the heading's two lines: "Canción venenosa<BR>Libro N". The Dagoth ring is "legado"; "senior initiate" is "iniciado veterano"; the motif is "la Canción", in full "la Canción Venenosa de Morrowind"; kinship words are lower case ("la tía Ulliah"); "la señal de Retorno"; "blasón" for crest; "esfera de vidrio" for glass, "orbe/esfera de cristal" for crystal; the drawled "úl-ti-ma-men-te" stays.

Why: one series takes one wording, and the heading is the name's title in another shape.

Rejected:
- "La canción venenosa": the English article in a Spanish title.
- the name on one line: it breaks the heading's line count, which the apply guards.
- "herencia" beside "legado": two words for one ring.
- "iniciado de último año": a final-year student, not a rank.
- plain "últimamente": it drops the spelled-out voice.

## DEC-0304. The Imperial Society, quoted books, the stronghold deeds (2026-09-28)

Rule: "the Imperial Society", a named learned body, is "la Sociedad Imperial"; "sociedad imperial", society at large, stays lower case. A book quoting another reviewed book takes its wording and capitals and changes only what its own English drops. The stronghold deeds say "Su Excelencia, el duque de Vvardenfell", "En fe de lo cual firmo al pie", "Sello de la parte compradora" for the player as buyer and "Sello del vasallo" for the player as vassal. A book's misspelt NPC takes the record's name. "Old Knocker" is "el Viejo Noqueador"; "his Reverend Honor" "Su Reverendísima".

Why: one quoted line keeps one spelling; the deeds leave the player's sex unmarked where Spanish allows.

Rejected: "Sociedad imperial" (a named body read as a demonym). Lower case for the quoted oath and curse. "el Viejo Golpeador". "Sello del comprador" (marks the player's sex). "Sello de la parte vasalla" (not natural Spanish).

## DEC-0306. A gender the English does not mark is not added (2026-09-28)

Rule: A person or being the English names without marking sex takes a Spanish form with no gender, not a chosen one: bk_words_of_the_wind's "the wise one" is "el alma sabia" ("Ruego por el alma sabia / Que busca bajo la colina"). Words that address or describe the player follow the player-sex rules (DEC-0388) instead.

Why: the English gives no gender, so a gendered noun adds a fact it does not state.

Rejected:
- "el sabio" and "la sabia": a gender the English does not give.

## DEC-0307. The Charwich-Koniinge letters (2026-10-15)

Rule: The four Charwich-Koniinge letters (bookskill_unarmored2, BookSkill_Mysticism5, bookskill_hand to hand3 and 4) share their forms. The werewolf "caretaker" is "cuidador" ("el cuidador del cementerio", "el cuidador licántropo"). The letters write the dateline "13 de Última Semilla, 411 3E", the salutation "Mi querido Koniinge:" and the misspelled "Yr Frend" as "T amgo,".

Why: the English caretaker is the graveyard's keeper, an old man who shuffles, and the Tribunal class Caretaker is already "Cuidador". One series takes one set of forms.

Rejected:
- "vigilante": a watchman or guard, not a keeper.

## DEC-0309. The Dwemer manual frame; lower-case materials stay running text (2026-10-15)

Rule: The seven Dwemer manuals (book_dwe_*) share one opening frame: "Este libro está escrito en lo que parece una lengua dwemer desconocida. Por los esquemas parece ser un manual ...". Materials that the English writes in lower case, in its own words, stay lower-case running text ("30 unidades de ébano en bruto" in bk_custom_armor). DEC-0296's record names apply only where the English capitalizes the ingredient, as bk_bartendersguide does. Armor names stay verbatim as their records.

Why: six of the seven manuals already carried the frame, and it has no error. The record name would drop words such as "raw", and the sibling flyer bk_fur_armor and the dialogue already write the materials in lower case.

Rejected:
- a new frame for the manuals: a series-wide change with no error to fix.
- the record names with capitals for bk_custom_armor's materials: the English does not capitalize them, and "Ébano" drops "raw".

## DEC-0310. Armor side labels are "izq."/"der." in every family (2026-10-15)

Rule: An armor side label is "izq." or "der." in every family, pauldrons, bracers and gauntlets alike, even where the spelled-out word would fit. Gloves (Clothing), an artifact's own name ("Mano izquierda de Zenithar"), Choice menus and price lines are not armor side labels and spell the side out.

Why: DEC-0025's "undo the abbreviation where the name fits" covers the rest of a name, not the side. Applied to sides it would rename about a hundred records and still leave every family mixed, because the long members cannot spell it out.

Rejected: spelling the side out wherever it fits. Keeping the Gauntlet of Glory pair spelled out as an artifact: its name is a side label like any other.

## DEC-0313. The protected books: keep-row scope, house lords, puns, signatures (2026-10-15)

Rule: (1) A keep row protects what its comment names and nothing more (the vosotros/vos of scripture, liturgy and the Daedra, a quoted blessing or incantation, a letter's misspellings); the rest follows the normal rules. (2) The Lord and Lady of a Dunmer house, with no name, are "el señor y la señora". (3) A pun name that cannot carry over stays in English with no invented gloss; a riddle that would lose its pun keeps the literal answer ("plomo") rather than becoming a new riddle. (4) A signature "-- Name" is "—Name". Quoted thoughts and whispers in narration take straight double quotes, period outside; speech followed by narration in one paragraph keeps straight quotes.

Why: a broad keep row had shielded upstream meaning errors in books never reviewed.

Rejected: "la Lady" for a house's Lady. Coining Spanish pun names: a naming decision for its own pass.

## DEC-0316. The Saryoni graces reworded in the books and the shrine scripts together (2026-10-15)

Rule: The seven Saryoni graces have one Spanish wording, shared by the two sermon books and the seven shrine Script records; a change to one changes all. A script edit changes only `text`, since OpenMW compiles the source at load. Pride reads "los haré valer, a ellos y a mis antiguos derechos": "hacer valer" is the Spanish for insisting on rights.

Why: The books quote the MessageBox the player reads at the shrine, so two wordings would read as two prayers.

Rejected:
- The upstream wordings, each a fault of meaning: Pride "me mantendré junto a ellos", Valor "desalentaré", Humility "grandioso mundo", Courtesy "perniciosa", Justice "como fruto", Daring "evitaré".
- Pride "me afirmaré en ellos": with persons it reads "lean on them".
- Pride "los defenderé con firmeza": it adds "defend".
- Courtesy "aplacar la ira": "apartar" keeps the Proverbs echo.

## DEC-0317. "Lord X" and "Lady X" are titles, in prose and in names (2026-10-15)

Rule: "Lord" or "Lady" before a name is a capitalized title with no article, with or without the English "the", in prose and record names alike: "Lady Almalexia", "Lord Vivec, Lord Sotha Sil y Lady Almalexia", "Cenizas de Lord Brinne". "our Lady Almalexia" is the devotional "nuestra señora Almalexia", a bare "the Lady" "la señora", and "The Most Blessed Lady Almalexia" "La Santísima Almalexia". "lord" as a common noun or house rank and the address "mi lord Molag Bal" stay lower case.

Why: One goddess, queen or lord has one name in every plugin and field. "Santísimo" is the Spanish devotional "Most Blessed" ("el Santísimo Sacramento"); "Bendita" stays for "Blessed".

Rejected:
- "la señora Almalexia" everywhere: it breaks the triad with the Lords.
- Following the English article: one person would carry two names in one quest.
- Lower-case "lord" in names: one quest would spell one title two ways.

## DEC-0318. The seven graces are proper names (2026-10-15)

Rule: Each of the seven graces capitalizes both content words ("la Gracia del Valor", "la Gracia de la Generosidad"), like "las Siete Gracias", and the grace quest names read "Templo: Gracia de X" with no article. A line that praises the quality in the player stays lower case ("Tienes la gracia de la cortesía").

Why: Each grace is the name of a sermon and a shrine prayer, and the shrine scripts, journals and books already wrote it so. The English quest names have no article.

Rejected:
- Lower-case headings ("La gracia del valor"): they split the sermon books from the shrines and journals.
- "Templo: La gracia del valor": the English has no article.

## DEC-0331. Prefixes, copied typos, interjections and the Hand titles (2026-10-16)

Rule: A prefix joins its word as the RAE writes it ("vicemariscal", "subrazas", "prequimérica", "minimilagros"); "supra numerantes" mirrors the English "supra numerates". A typo copied from the English is fixed ("ginkgo", "Cáliz dwemer grande" for "Dewmer"). On a line with no voice clip an English interjection takes a Spanish form ("*glup*", "em"); a voice line keeps it. The Tribunal "Hand X" NPCs are "Mano X", after the order's "Manos de Almalexia". Sotha Sil is male ("muerto"). A `spell-allow.txt` row lives only while checked text uses it, with a reason that describes its hits.

Why: allow rows let English words and typos through `just spell`, and a subtitle must match the sound the player hears.

Rejected: keeping "Hand" (only Lord, Lady and Armiger stay English, DEC-0013).
Rejected: Spanish interjections on voice lines.
Rejected: keeping unused allow rows (they hide the next typo that matches).

## DEC-0333. Signs name their cells; spell buttons name their spells (2026-10-16)

Rule: A shop or tavern banner is a sign (DEC-0014): it names its cell's part after the town verbatim, with the cell's words and capitals ("Ocho Platos", "Meldor: Armero"); a Vivec canton sign takes natural order ("Mercancías Generales Hlaalu"), an enchanter's banner says "Encantador", a woman's banner and cell take the feminine ("Ropera"), and a banner whose English names its place another way keeps its form. A Choice button that grants a spell carries the spell's name in sentence case, except the shrine cures, which keep their short words ("Curar veneno"). A title inside a Choice literal takes single quotes.

Why: The player reads the sign, then the cell name on entering. A double quote would end the Choice literal.

Rejected:
- Sentence case for banners: the sign then differs from its cell.
- A keep row per banner: `tools/edit/sentence_case.py#sign_names` derives them from the cells, and rows go stale.

## DEC-0335. Fair Helas, the Hlaalu banners, visible GameSettings (2026-10-16)

Rule: The ship Fair Helas is "Bella Helas" in its three cells; the bare proper nouns Grytewake and Chun-Ook stay. An Activator with the Hlaalu banner mesh (lucan_scriptholder, active_nels_pelagiad) takes "Casa Hlaalu", the name of furn_banner_hlaalu_01. GameSettings that OpenMW shows are Spanish: "Preferencias" whole, "Desplazar arriba/abajo", "Información", "Habilitar control". A game controller is "control".

Why: "Fair" is an English epithet and the sibling ships are translated; OpenMW shows an Activator's name on hover (`apps/openmw/mwclass/activator.cpp#Activator::hasToolTip`); "mando" is peninsular; OpenMW's other locales use the full word and its tab bar sizes buttons to their text.

Rejected: keeping "Fair Helas"; "Portaguion de Lucan"; "Habilitar mando" (peninsular); "Habilitar joystick" (English); "Info".

## DEC-0336. Audit fixes are rechecked against the source (2026-10-16, updated 2026-12-11)

Rule: Each fix an audit proposes is checked again against the English, the quest or the whole book before it is made.

Why: several audit proposals were themselves wrong.

Rejected: applying an audit's wording without rechecking it.

## DEC-0339. A "Nevermind" button backs out of the choice (2026-10-16)

Rule: A "Nevermind" Choice button only withdraws. It says "Olvídalo." where it answers a question or sits beside a payment or an apology (the Thieves Guild expiar buttons, the forged land deed), and "No me interesa." where it declines an offer (a slave, a contract, the Beden Giladren ransom). It never says "No me importa." or "No te importa.". The buttons that must differ are rows in `twins-keep.tsv`.

Why: "No me importa." reads as contempt, refusing a fine or not caring about a hostage, and "No te importa." means "none of your business". The English says neither.

Rejected:
- "No me importa." and "No te importa." for Nevermind: a defiance the English lacks.

## DEC-0341. Say branches that play one recording say one wording (2026-10-16)

Rule: When two Say branches play the same recording, both carry the one wording that recording says, even where another wording would fit one branch better. CavernIncarnateDoor's 6-8 AM and 6-8 PM branches both say "En las horas de la aurora, bajo la Estrella de Azura, la puerta se abre.", as the English and vo\misc\A2-6_cave_open.mp3 do.

Why: clip provenance is keyed by sound path, so one Spanish clip for that path can match only one text.

Rejected:
- "crepúsculo" in the evening branch: true to the hour, not to the recording.
- one blended wording ("En la hora del alba o del ocaso"): neither the English nor the recording says it.

## DEC-0342. Small grammar calls from the audits (2026-10-16)

Rule: A blessing takes the subjunctive ("Que los dioses te concedan justicia", "Que los Nueve te concedan sabiduría"). "dónde" with a verb of motion is accepted ("¿Dónde vas?"). "¡Señor, Madre y Mago!" is the ALMSIVI oath "Lord, Mother, and Wizard", a phrase row of `layers/core/tables/proper-nouns.tsv` (owner, 2026-12-26).

Why: A wish takes the subjunctive in Spanish; "¿dónde vas?" is accepted usage, so changing it is a style preference. The oath names the same triad as the epithet "la Madre, el Señor y el Mago", so it takes the same "Señor".

Rejected:
- "¿Adónde vas?" as a correction.
- "¡Lord, Madre y Mago!": the loan reads as a title before a name, and the epithet already says "el Señor".
- A proper-nouns row to capitalize "Club del Shalk Negro" in prose: prose may name a place in lower case, and the name drift audit advised no edit.

## DEC-0347. "señor" for Dagoth Ur; "la facción %Faction" (2026-10-19)

Rule: (1) A bare or possessive "Lord" for Dagoth Ur is "señor" in lower case ("Sirve a tu señor, Dagoth Ur"), the way the Temple says "nuestra señora Almalexia"; "Lord Dagoth" before a name keeps its capital. (2) A %Faction line with no faction filter reads "la facción %Faction"; faction-filtered copies, and a line whose speaker id fixes the faction, keep "del/de la %Faction" (owner, RUN-A455).

Why: the bare word describes him, it is not a title before a name. %Faction expands to masculine and feminine names, so no bare article fits every speaker. A speaker id fixes one faction as a filter does, and "la facción Templo" from a Temple monk reads wrong.

Rejected: "tu lord". "de tu facción, %Faction".

## DEC-0348. The project's scope: vanilla GOTY on its own terms (2026-10-19)

Rule: (1) The target is vanilla Morrowind GOTY (Morrowind, Tribunal, Bloodmoon) as GOG ships it, translated end to end. (2) The upstream translation was a bootstrap with no authority, kept alive nowhere: any term may be replaced; upstream wording that passed review is the project's own. (3) The plugins carry only the translation: every non-text value equals the GOG masters, even in records one master alone defines, except renamed topics with their DELETED stubs, the ids of infos upstream re-created in renamed topics, speaker-sex splits and journal flags. The errata ships outside core (DEC-0431). (4) Mods come only after vanilla, one 1:1 plugin each.

Why: a translation differing from the masters only in text is auditable.

Rejected: (1) Third-party fixes with keep rows: core would become a partial Patch for Purists nobody can audit. (2) A full reread of upstream: only 4.5% was unchanged.

## DEC-0350. Two Bethesda journal slips stay fixed: 'compasión' and 'falso encarnado' (2026-10-19)

Rule: Where a master's DialogueInfo script writes a journal index that does not exist, the plugin keeps a write to the index the line means, with an `esm-drift-keep.tsv` row, as an exception to DEC-0348(3). Two lines qualify: 'compasión' 613064632292223605 writes TT_Compassion 100 (the master writes 110), and 'falso encarnado' 98417052332465 writes TT_FalseIncarnate 55 (the master writes TT_Compassion 55). The owner confirmed both.

Why: OpenMW throws "unknown journal index" on such a write (apps/openmw/mwdialogue/journalentry.cpp#idFromIndex), so the entry is never written and the rest of the script does not run; on 'compasión' that skips the Temple reputation too. TT_FalseIncarnate 55 is live in Morrowind.esm even though the last master re-saves the quest without it.

Rejected: restoring the master's value, which loses the journal entry and, on 'compasión', the reputation and disposition.

## DEC-0351. How the non-text drift is restored to the masters (2026-10-19)

Rule: (1) Info order is fixed only on a live record whose prev_id contradicts the English order (`components/esm3/infoorder.hpp#InfoOrder::insertInfo`). (2) A Tribunal.esm info that Bloodmoon.esm re-saves carries one id in both plugins: the Bloodmoon plugin's copy takes the Tribunal plugin's id and overrides it, as Bloodmoon.esm does, and each plugin keeps its copy for an install without the other.

Why: this is DEC-0348(3) applied to info order and the two expansions, neither of which masters the other.

Rejected: resetting prev_id and next_id from the masters wholesale: it detaches the female copies and points re-created infos at ids their topic lacks.

## DEC-0356. Cited work titles: sentence case in straight double quotes (2026-10-19)

Rule: A cited book, periodical, poem, song, sermon, scripture, prophecy verse or foreign title is sentence case in straight double quotes, a needed article outside (`las "Crónicas de Nchuleft"`). A thing in the world keeps its capitals ("las Siete Visiones"); laws and charters keep theirs, unquoted ("Ley de Gremios"); a label (a Book's name, quest name, title line) takes no quotes, and a name's own quote marks stay as in the English ("'Diez-Lenguas' Weerhat"; spoken lines write the topic id). Title words used descriptively are plain ("las siete maldiciones"). A title topic id is sentence case (DEC-0185).

Why: A bare sentence-case title reads as prose. Curly quotes and « are not separators in OpenMW's keyword search and break links.

Rejected:
- Title case inside the quotes: it copies the English.
- Quotes in quest names: they nest in journal headings.
- Bare foreign titles: they read as classics' names.

## DEC-0359. Out-of-batch twin fixes, Voice filters and description families (2026-10-20)

Rule: (1) A fix routed to a twin outside its batch goes in the batch's commit, by a script with an expected-before check that refuses any line with a Spanish clip. (2) A Voice line whose filter fixes the player's sex follows the filter, not the English: "Yes, sir?" under PcSex 1 is "¿Sí, señora?", and "Please, madame" under SameSex 1 from a man says "señor". (3) A description family has one wording: Drain, Damage and Fortify share "Se recalculan los atributos derivados", Restore the active "Si un ataque mágico ha reducido ...", Trollkin the birthsign pattern "Constelación del X, cuya faceta principal es Y".

Why: identical English must not split; the twins gate sees only same-speaker drift. The filter decides who hears a line.

Rejected:
- The passive for Restore: with an agent it is a calque.
- Changing only the batch items: their twins would split.

## DEC-0364. One English term, one Spanish term: "buscar un sanador", "clase de armadura" (2026-10-20)

Rule: "Find a healer" is "buscar un sanador" in every line, settled per sentence even against verified keeps; "Find healing" is "buscar a alguien que te cure" (the Redguard "curarte"), and the Nord "Get to a healer" is "Ve con un sanador". "Armor Rating" is "clase de armadura", as sArmorRating, lower case mid-sentence. A twin with the same English matches its siblings whole. DetectAnimal lists what counts in the Calm, Frenzy, Demoralize and Rally list words, and "all classes of monsters" is "todos los tipos de monstruos".

Why: one English term gets one Spanish term, and "encontrar un sanador" is a calque. "clase" alone is the game's word for a character Class.

Rejected:
- copying the verified voice chunks as they stand: it keeps the calque where verifiers missed it.
- changing only the flagged word of a twin.

## DEC-0373. Case by uniqueness: "el señor despertado", "un soñador" (2026-10-20)

Rule: A word that names one unique thing, or a byname standing for a name, is capitalized ("el Lord Loco", "Imsin la Soñadora", "el Falso Encarnado"). A member of a group, a rank or a description is lower case ("un soñador", "los durmientes", "el señor de la Sexta Casa"). A one-word topic id keeps the English capital. So "the Awakened Lord of the Sixth House" is "el señor despertado de la Sexta Casa", and "Dreamer" is "soñador" in prose; the Class "Soñador" and a label's first word keep the capital. Owner, 2026-10-20.

Why: "the Mad Lord" stands for Sheogorath's name and recurs; "Awakened Lord" appears once, as a description. "Dreamer" is a member noun of the Sixth House, like "Sleeper".

Rejected:
- "el Lord Despertado" as an epithet.
- a capital "Soñador" in prose: it splits "durmientes y soñadores".

## DEC-0375. An unpaired " -- " break is "..." where speech breaks off (2026-10-20)

Rule: An unpaired English " -- " becomes "..." where speech breaks off or pauses, as in the level-up texts. In dialogue, where it joins an explanation, a consequence or an afterthought, it takes the colon, semicolon or comma the sense needs (owner, RUN-A449). A paired dash takes the raya pair; a signature "-- Name" is "—Name" (DEC-0313). A deliberate "--" (a stutter, separator lines) is listed in `layers/core/keep/typography-keep.tsv`; the `typography` gate fails on any other.

Why: Spanish does not write a double hyphen.

Rejected:
- A lone raya "—": alone it reads as English.
- "..." for every dialogue dash: it adds a hesitation the English lacks.
- A colon or comma in the level-up texts: it loses their pause.

## DEC-0378. Honorifics are lower case before a name (2026-10-20)

Rule: "muthsera", "serjo", "kena", "sera", its male form "ser", and "sedura" are lower case as vocatives and before a name mid-sentence ("serjo Salyn Sarethi", "sedura Iachilla Xyr", "Sí, ser %PCName", "ser Ralen"; "ser" by the owner, 2026-12-26). A sentence start or a signature line keeps the capital. The `typography` gate's honorific rule enforces it; for "ser" it finds only a capital before a name, since the lower-case title reads as the verb.

Why: Spanish writes a title of address in lower case ("el señor García", "sir Lancelot").

Rejected: A capital before a name, which splits one word into two cases by position and copies the English title case.

## DEC-0384. Rulings from the release scans (2026-10-21)

Rule: Sewers are "alcantarillas", the cell labels' word, and a topic id that mistranslates its English is renamed by the English sense. A description or binomial is lower case ("Dioses vivientes", "Hypha facia", "los sacerdotes disidentes"), and a unique named thing takes capitals ("Tío Crassius", "el Arroz Salado", "el Caramillo Dorado"). The orc particle is lower case ("gro-Bagrat"); a female keeper's shop cell and its banner take the feminine trade word ("Herrera"), and a banner that matches no cell keeps its form; the generic topic "planta subterránea" stays; compounds take the RAE's one-word spelling ("cazarrecompensas"); "u" for "o" and "e" for "y" go by sound.

Why: The cells are the fixed reference for a place; casing and spelling follow the RAE, not drift or English capitals.

Rejected:
- "cloacas" with the cells renamed.
- Following a drifted majority over a ruling ("Caramillo dorado" to match one stray "Arroz salado").

## DEC-0388. Lines that gender the player are split by player sex (2026-10-21, updated 2026-12-11)

Rule: (1) A Topic, Greeting, Persuasion or Voice line gendering the player gets a female twin after it; the male line tests PcSex. (2) Where her feminine changes a linked word, a line only she hears (`PcSex == 1` too) writes `@form#` with a `.top` row (DEC-0720); not Voice, scripts, books or quest names. (3) A voiced twin plays its male clip until it has its own (DEC-0415). (4) Her prophecy titles: "la Encarnada", "la Elegida"; prophecy texts stay. (5) Twins are stored, reviewed records, gated so no half changes alone; substitution only drafts. (6) "sir", "brother" to her: "señora", "hermana". (7) What cannot split (journals, scripts, settings, six-filter lines) keeps the masculine or DEC-0265's unmarked wording.

Why: Spanish marks the gender English leaves open.

Rejected: a silent AddTopic; masculine Voice; build-time swaps (miss agreement).

## DEC-0390. Rulings from the player-sex pilot (2026-10-21, extends DEC-0388)

Rule: (1) A woman told she is or may be the Nerevarine is "la Nerevarine". (2) A writer may add a missing phrase-forms row; the gate catches unused or doubled rows. (3) Speaker-sex pairs split through four-way chains. (4) A six-slot line is reworded neutrally (DEC-0265), dropping a topic link only if a `links.tsv` row keeps it learnable on that path; a mod line on a published parent clip keeps its words, marked `full-slots` (TOOL-0536). (5) A feminine that is disputed or changes meaning ("orca") is the editor's call. (6) The rank a %PCRank tag prints keeps its one form in both halves (DEC-0444).

Why: the twin must read naturally to her without breaking links.

Rejected: a fixed "el Nerevarine": it clashes with "Bienvenida". An editor-only phrase-forms table: unseeded forms fail. Rewording four-way chains. "juntos" on a six-filter line. Freeing a slot by errata: it only bounds an existing test.

## DEC-0393. Rulings from the player-sex run ps-p1 (2026-10-21, extends DEC-0388)

Rule: (1) A bait line the player is meant to take for herself puts the bait in her sex: "¡Oye! Guapa... No, boba, tú no". (2) A question about "an outlander" that challenges her own claim is about her ("¿cómo puede una forastera ser la Nerevarine?"). (3) A bark aimed at the player that does not name Nerevar follows her sex, Dagoth Ur's included. (4) Where a feminine would agree with a rank tag kept masculine ("una de los %PCRanks"), the clause is reworded so nothing agrees across the tag ("Eres de los %PCRanks más prometedores").

Why: the gag works only if she turns around, and a word aimed at her should be hers.

Rejected: "Guapo" under the third-person rule: it leaves her nothing to mistake. "el Nerevarine" beside "La forastera". "una de los": it mixes genders in one phrase.

## DEC-0398. Rulings from the player-sex run ps-p3 (2026-10-21, extends DEC-0388 and DEC-0393)

Rule: (1) Nothing agrees across %PCRace. Each race prints one masculine name ("Argoniano", "Elfo oscuro"), so a twin that would put a feminine article or adjective on it is reworded, most simply with the race as a form of address ("tienes recursos, %PCRace"). (2) A comparison that counts the player among the people compared agrees with her ("otra mercader tan perspicaz como tú"); a third person she is not one of stays masculine.

Why: "una %PCRace" would print "una Argoniano", and "another" makes her one of the traders.

Rejected: the minimal twin "eres un %PCRace de recursos": it says "un Argoniano" to her. "otro mercader": it reads the trader as a stranger.

## DEC-0399. A clip that does not say its line's text is deleted; voiced twins get their own clip (2026-10-21)

Rule: (1) The owner makes every clip; agents never generate audio. A clip never holds a line back: fix the text and list it to voice again (owner, 2026-10-28). (2) When a voiced line and its clip disagree, the text wins: delete the clip and its provenance entry, not a keep row; the line plays the English, listed by `just voice-ui`. (3) A voiced female twin plays its male line's path (DEC-0415 says which clip) until the owner makes its own on the male path plus `F`; `voice-ui` lists it beside its male line.

Why: the reviewed text is the source, and a new take is cheap next to a worse line. A twin is the same NPC.

Rejected:
- Rewording a line to match its clip.
- Keeping stale clips: the player hears other words.
- A twin path before its clip: a woman hears nothing.

## DEC-0408. Rulings from the player-sex run ps-p4 (2026-10-21, extends DEC-0393 and DEC-0398)

Rule: (1) An "another" that names someone still to come is a third person and stays masculine ("Otro vendrá a sacarme de este lugar"). (2) A noun naming a kind of task after "de" keeps its form ("misión de sanador seglar"); the same noun said of her after "como" agrees ("tu cometido como sanadora seglar"). (3) A twin that would put "una" before a masculine group is reworded ("No pareces ser de estos cultistas").

Why: only what describes her takes her sex.

Rejected: "Otra vendrá": it makes the rescuer a woman. "misión de sanadora seglar": it reads the task type as her description. "No pareces una más de estos cultistas": a feminine partitive on a masculine group.

## DEC-0415. A voiced twin falls back to its male line's clip (2026-10-21, amends DEC-0399(3))

Rule: A line with no Spanish clip of its own falls back: a male or neutral line to the English recording, a female twin to its male line's clip (Spanish if it exists, else English). Only a clip a line owns must say its text, so `voice-text` holds a twin on its male line's path to nothing; `player-sex` holds its text to its male line. A woman hearing "Bienvenido" under "Bienvenida" until the twin's own `F` clip exists is the fallback, not a defect.

Why: holding a twin to its male clip's words would stop a voiced line from splitting.

Rejected: making each recording's male and female clips together: it ties every promote to a second clip. A twin on its own path that plays nothing until voiced: she would lose the bark. Holding Voice lines until they are voiced: she reads the masculine for no gain.

## DEC-0431. The errata ships as a separate generated plugin (2026-10-22, amends DEC-0348)

Rule: (1) Values the game's own data shows wrong (DEC-0433) are corrected; balance, taste and design are out. (2) Core stays a translation under DEC-0348(3). (3) A fix's only source is a log row beside core (record, field, old and new value, fault, evidence); a row on a split male line covers its twin. (4) The log builds a plugin per layer, loaded after its layer's and droppable (DEC-0534); git keeps no copied record. (5) A check proves each old value equals the English master, every row is used, and the plugin differs from core only in logged fields. (6) An errata row changes no text; a wrong English line is a translation matter (DEC-0067(2)).

Why: a correct game, with no fix forgotten.

Rejected: fixing core with the log as exception list: it mixes translation and gameplay. A child layer with committed JSON: copies go stale. Leaving the slips.

## DEC-0433. What counts as a base-game slip (2026-10-22, amends DEC-0431(1))

Rule: (1) A slip's evidence is the record's script comment, its run of siblings (same topic, speaker fields and disposition), or the same clip number's lines for other races, read against the setting scripts' values (RaceCheck: PCRace 1-10; Main: Random100 0-100) and the engine's first-match rule (`apps/openmw/mwdialogue/dialoguemanagerimp.cpp#DialogueManager::say`). (2) A row may change a leaf value, a whole filter or a speaker field. (3) No row may make another line unreachable; such a fix needs the owner. (4) A pattern repeated across many lines goes to the owner. (5) Random100 threshold variety is tuning. (6) A comment contradicting its filter is no evidence when the text agrees with the filter.

Why: most such comments are stale templates, and a repeated pattern reads as design.

Rejected: logging every comment disagreement. Swapping a shadowed ladder's values: it mismatches the text. A standing finder check: the masters never change, and `errata` proves every row.

## DEC-0434. The owner's rulings on repeated base-game slips (2026-10-22, extends DEC-0433)

Rule: (1) Hostile greetings testing ReactionLow or ReactionHigh `>= -2` test `ReactionLow <= -2`, as do FactionRankDifference lines whose comment or male clip line names a reaction. (2) "Heard of you" Hello lines on the speaker's Reputation, commented PCReputation, test PcReputation; the clothing lines stay. (3) A ladder whose milder rung comes first keeps its order and text; the mild rung gains an upper bound in an empty filter slot, which may only limit what the line already tests. (4) A wounds ladder about the player's wounds tests PcHealthPercent. (5) A run that matches a ruled one on the same clips takes the same fix.

Why: ReactionLow is 0 for a player in no rival faction, so `>= -2` fired for nearly everyone; the owner wants a correct game.

Rejected: leaving the patterns vanilla. Swapping a ladder's values. Capping a ladder whose text would then insult the better-dressed player harder.

## DEC-0443. A group said to the player counts her (2026-10-22, extends DEC-0388)

Rule: (1) A plural noun or adjective with "como tú" (or "como usted") said to the player counts her in the group and agrees with her, in a remark or an insult alike ("las forasteras como tú", "aventureras como tú"). (2) So does a group the line places her in ("de esas amantes del lagarto", "de las nuestras"), except "your kind" meaning her people as a whole, which stays "los de tu clase" (or "los de tu calaña"): the phrase names a people, and "las" reads as "women of your sort" (owner, 2026-12-26). (3) A line that adds her to the speaker's mixed following keeps the masculine ("te cuento entre los míos"). (4) Advice to the listener with an adjective on "te" ("te vuelve rápido y estúpido") gets a twin.

Why: a woman told "aventureros como tú" hears herself grouped as men.

Rejected: only insults agree: the line between insult and remark is a call each time. Always masculine: it reads wrong to her.

## DEC-0444. A rank written out about the player follows her sex (2026-10-22, extends DEC-0390 and DEC-0393)

Rule: (1) A rank name written out in a line and said of the player takes her sex, with its article and adjectives ("Una conjuradora del Gremio de Magos", "eres gran maestra"). A rank with one form for both sexes ("aprendiz", "archimagíster") changes only its article; where Spanish has no feminine, the clause is reworded (DEC-0445 lists the doubtful forms). (2) The %PCRank and %NextPCRank tags print the record's one name, so the words around them are reworded ("%PCName, %NextPCRank"). (3) A remark about "un %PCRank" that means her counts ("No tengo tareas para un %PCRank"); one about other holders of the rank does not.

Why: text can agree with her; a tag cannot change.

Rejected: rewording around every written-out rank to match the stats screen: some lines turn stiff. Treating a written-out rank like the tag.

## DEC-0445. The female forms of the ranks, and whimsy that lands (2026-10-22, extends DEC-0444)

Rule: (1) The doubtful rank feminines are: Patriarch "matriarca", Curate "clériga", Primate "primada", Factor "factora", "brujo" "bruja" (a title, not an insult), "padre de la Casa" "madre de la Casa", "caballero" "caballera" (DEC-0277). Every other rank takes its regular feminine. (2) With the rank agreeing, a twin keeps the male line's article and adjectives ("te nombro nueva maestra del Gremio"). (3) Whimsy is fine, since Morrowind's own English is odd and playful: a coinage, rank form or turn of phrase may be playful if a Spanish speaker gets it without stumbling.

Why: the feminines read fine in a world where women hold these offices.

Rejected: dropping the address for the doubtful ranks: it loses the English form of address. "sacerdotisa" for Curate, "dama" for knight: other words, not the rank's own. Sex-neutral rank records: one record serves both sexes, and renaming every rank costs more than the mismatch.

## DEC-0447. Git is the archive; the logs hold only live rules (2026-10-22)

Rule: (1) The tree holds only what is in force: a superseded entry, resolved board item, old run row, orphan evidence file, finished brief or finished plan is deleted, and numbers stay, gaps allowed. (2) Each entry and run has one token, `DEC-0447`, `TOOL-0325`, `RUN-A392` (sub-item `DEC-0399(3)`), the same everywhere. (3) A reason is written once, at its widest true scope: a rule over many records here, one term in its term row, one record in its `_note` (DEC-0006); an entry is Rule, Why and Rejected only.

Why: the append-only logs passed 1 MB and cost each session about 70k tokens. Git keeps every version, a token makes an entry searchable, and a reason stored once cannot drift.

Rejected:
- Freezing the logs as archives: grep keeps hitting them.
- Renumbering: it breaks every cite in old commits.
- Bare or one-letter ids: they collide with record ids and prose.

## DEC-0454. A Choice button ends as its English ends (2026-10-22)

Rule: A Choice button takes a final period only where its English has one ("No, not yet" is "No, aún no", like the shrines' "Sí" and "No"); identical English buttons share one text (TOOL-0453). "Olvídalo." keeps its period (DEC-0339). Deeds keep the short shape "Escritura de X", without "de tierras".

Why: the owner, 2026-10-22. Copies of one button had drifted only by a final period, and the English punctuation settles each one.

Rejected:
- A period on every sentence button: about 70 scripts would change for no reason the English gives.
- Restoring "de tierras" in the two short deed names.

## DEC-0455. Voice twins take one wording too (2026-10-22)

Rule: The twins rule (DEC-0258) holds in Voice topics: every copy of a Voice line with the same English takes one wording, chosen against the English, male and female halves together. Only a speaker's own gender and the player-sex words (`twins-sex-words.tsv`) differ between copies. Short sounds stay excused (`tools/checks/twin_drift.py#is_bark`).

Why: the owner, 2026-10-22. About 300 Voice groups had drifted ("Continúa"/"Adelante" for one "Go ahead"), and the female twins followed their male lines' drift. The English never varies, so the variety was an accident of separate passes, not flavor.

Rejected:
- Keeping sibling greetings varied on purpose: the English gives no such variety.
- Fixing only the female twins: their male lines would keep drifting.

## DEC-0458. A Slave Key is "Llave de esclavos de X" (2026-10-23)

Rule: An "X Slave Key" item is "Llave de esclavos de X", and a bare "Slave key" is "Llave de esclavos". In prose, "their slave key" is "la llave de los esclavos". Keys named otherwise in English ("Savile's Slavepod Key", "Slave Cell Key", cage and jail keys) keep their own wordings.

Why: one key opens the bracers of every slave at a place. The release-audit pilot found 27 "Llave del esclavo de X", which reads as one slave's key, beside 4 "Llave de esclavo de X".

Rejected:
- "Llave del esclavo de X": the majority, but it names one slave.
- "Llave de esclavo de X": reads as a key that belongs to a slave.

## DEC-0469. Release licence and credits (2026-10-23)

Rule: (1) The project's own Spanish text is CC BY-NC-SA 4.0 and its code MIT (`LICENSE`); Bethesda's data and the font keep their terms. (2) `layers/core/dist/LEEME.txt` names Bethesda's ownership and no affiliation. The Nexus description says most voices are AI-generated and some actors', naming no tool or actor. No player text credits the upstream translation. (3) A public release ships only the project's own art.

Why: the upstream maintainers cannot be reached, so their art does not ship; the tools redraw it (TOOL-0516, TOOL-0517). The owner judged the upstream text fully replaced (2026-10-27), so the credit went. NC matches Bethesda's ban on selling mods; MIT lets other projects reuse the tools. The owner holds ElevenLabs' rights to the cloned voices. Some voices are paid actors'; the page says so (owner, 2026-11-12).

Rejected: all rights reserved (nobody could continue the translation); CC BY-SA (commercial reuse Bethesda forbids anyway).


## DEC-0472. An errata row may add a filter the game's data ties to the line (2026-10-23, amends DEC-0433(2))

Rule: (1) A row may add a filter in a free slot when the game's data ties it to the line: the line already tests that variable (a cap); a line of the same topic tests it; the line's result script names it; the speaker's other lines set or test that journal; or, for an NPC test, the line's English names that NPC. `tools/build/errata.py#empty_slot_problem` checks the tie. (2) A tie admits a filter; DEC-0433's evidence still has to prove the slip, and DEC-0433(3) and (4) still hold.

Why: most dialogue slips are a missing condition: a confession heard after the quest ends, a line about Ajira that Ajira can say. Caps alone fix few of them.

Rejected: any new filter (a row could add a design condition); journal gates only (misses NPC and global tests the data shows).

## DEC-0473. The owner's rulings on the slips Patch for Purists points to (2026-10-23)

Rule: Fixed: (1) a line whose English a quest's end makes false, takes that quest's cap only when its speaker keeps another line on the topic or the topic a generic one; (2) a line that writes a journal stage or starts combat outside its quest takes the quest's bound; (3) Idle and Hit runs off their siblings' rungs are rewritten whole; (4) `Local NoLore = 0` becomes `NotLocal`, a lore line lacking its same-text sibling's NoLore test takes it, clan lore takes speaker rank 1; (5) a line naming its own possible speaker takes NotId; (6) a terminal journal stage nothing advances takes Finished, and a DEC-0208 decline that can still continue takes Restart. Left: the FFFF Imperial male greetings, Random100 caps on news rumors, and fixes that strand another line.

Why: each follows the game's siblings.

Rejected: capping lines with no fallback (a silent topic).

## DEC-0475. Errata rows reach NPC, creature and spell fields (2026-10-23, amends DEC-0431, DEC-0433)

Rule: (1) A row may change a leaf field of an Npc (services, class, faction, rank, script, head, hair, the PERSISTENT and FEMALE flags), a Creature (sound generator, soul, blood, type, script) or a Spell (cost, effects, one appended effect); the plugin carries core's whole record. Stats, AI values, autocalc, meshes, icons, prices, speeds and weights stay tuning. Item and spell lists, enchantments and travel wait. (2) An object's evidence is its own id, name or mesh; siblings of the same mesh or family; a dialogue line, script or quest naming it; or an engine rule cited from OpenMW's source. A change the engine ignores is no fix. DEC-0433(3) and (4) hold: a repeated pattern goes to the owner.

Why: PfP's object survey found about forty slips the game's data proves.

Rejected: dialogue only; sibling and dialogue evidence only (misses a spell whose effect contradicts its name).

## DEC-0477. Patch for Purists becomes the first layer; the errata waits (2026-10-23, amends DEC-0431, DEC-0433)

Rule: (1) A Spanish Patch for Purists layer is the first mod layer and the fix path. (2) The errata ships only as DEC-0534 says; its log, tables and checks stay live. (3) A lead relying on a record only PfP adds or changes is out of our log. (4) `layers/core/tables/pfp-leads.tsv` holds every judged lead with its PfP version, a fingerprint of the change and our verdict, and a log row from one is marked `pfp`; a new PfP version is diffed against it, and only new, changed or dropped leads are reviewed.

Why: as a layer, PfP's fixes ship in Spanish whole; two plugins replacing the same records cannot both load.

Rejected: shipping both and asking players to pick one; keeping our plugin as the fix path and PfP after release.

## DEC-0479. A mod layer ships a same-named replacement generated onto core (2026-10-23, amends TOOL-0370)

Rule: A mod layer pins an English mod by sha256 in `references/mods/<layer>/` (Git-ignored). The build generates a plugin, named and loaded as DEC-0612 says: the mod's logic, core's text or the layer's own records (its `plugins` part), ids, topics and cells mapped through core's renames. Its masters name core's plugins, so the engine refuses a wrong order. The author reads "<author>, traducido por danneu" and the description is Spanish. It ships as its own zip and version, pasted after tes3-es. Expansion Delay 1.3 is the first.

Why: the English plugin loaded after core brings back renamed English topics and text, and before core it is undone. Generation makes non-text drift impossible.

Rejected: one bundle with core; stored records.

## DEC-0487. "Empire" is "Imperio tamriélico" (2026-10-24)

Rule: The English topic "Empire" is "Imperio tamriélico"; "the Empire" keeps "Imperio". No Spanish text changes: the ten "Tamrielic Empire" lines, already "del Imperio tamriélico", teach the new id, and a line whose English links "Empire" through another name ("Third Empire", "western Empire", "Emperor and Empire") keeps its "Imperio" link and gets an `en-drop` row for "Empire".

Why: both topics were "Imperio", so OpenMW merged them, and the 20 "Empire" lines, inserted first, shadowed the "the Empire" lines of Sellus Gravius (chargen 2124530673720831903), Joncis Dalomax, Jeleen and Llaalam Dredil.

Rejected:
- "Imperio de Tamriel" for either topic: the Spanish says it in 5 of 28 or 1 of 25 lines the English links.
- "el Imperio" as an id (DEC-0052).
- Keeping the merge.

## DEC-0499. A setting that is a full sentence ends with a period (2026-10-24)

Rule: A GameSetting string that is a full sentence (a message, an error, a confirmation) ends with a period, even where vanilla's English has none; a label, a button or a tooltip fragment stays bare.

Why: vanilla leaves the period off some messages at random (54 of 222 sentence settings), and Patch for Purists adds it; core had already added it to four, so copying vanilla gave no consistent rule.

Rejected: copying vanilla's punctuation setting by setting (the four precedents already broke it).

## DEC-0506. Archaic books mark time, not place (2026-10-24)

Rule: A `variety-keep` record keeps the archaic register: vosotros, reverential vos, and literary forms old in every variety, such as "haber de" + infinitive ("los días que han de llegar"). Modern peninsular words are replaced there as everywhere ("nadie me extrañará", "uno que otro"). A lexicon rule that is such a form says so in its `register` column.

Why: Latin American readers know vosotros from scripture (the Reina-Valera Bible), so it reads as old and sacred, as "thee" and "thou" do. A modern peninsular word reads as a translator in Spain, the way British slang would in an English sermon; it marks place, not time, and would mean "ancient" in one book and "Spain" in another.

Rejected: a fully peninsular style in kept books, which reads foreign by region, not by age; replacing "haber de" there too, which loses an archaism no Latin American reader takes for Spain.

## DEC-0520. "Hail" as a greeting is "Salve" (2026-10-25)

Rule: "Hail" as a greeting is "Salve" ("Salve.", "Salve, bretón. ¿Necesitas algo?", "Salve y bienvenido, amigo. ¡Salve!"), with no exception by speaker. "Hello" stays "Hola" and "Greetings" "Saludos". Other senses keep their own forms: an acclamation "¡Gloria a…!", "Hail and well met" "salud… bien hallado".

Why: "Hail" is the formal, old-fashioned greeting, the one a faction member gives another (`DialogueInfo 1442319853313308606`), and "Hola" made it the same as "Hello". "Salve" is the literary greeting across Spanish (the Diccionario del español de México lists it), not a peninsular word, and fits any race, not only Imperials.

Rejected: "Hola" (loses the register); "Saludos" (merges "Hail" into "Greetings"); "Hola" for the warm Bosmer "Hail, friend." (an exception would bring the split back).

## DEC-0534. Each layer ships its own errata, built on its chain (2026-10-27, 2026-11-11, plan/261111-1730, amends DEC-0431(4), DEC-0477(2))

Rule: (1) A layer whose plugins define a logged record ships an errata, built after the mod builds from each record's and DIAL's last definition in its chain. (2) A record's rows are judged with its twin: where a mod changed any part otherwise, all yield, listed; else it takes the rest of its fix. Too few free slots fail unless `errata-keep.tsv` lets it yield. (3) Each masters its chain; a mod layer's also core's errata, re-carrying core's records its overlay defines. (4) Every zip ships its layer's. (5) Every row stays proved on core.

Why: holding rows off mod records shipped 29 of 723; PfP's own fix stands; per-row judging shipped half fixes (owner, 2026-10-27); fixes for any set of mods (owner, 2026-11-11).

Rejected: holding rows off mod records; ruling each mod-fixed row; overriding the mod's value; per-variable judging; one errata per set of mods; core's alone, loaded last.

## DEC-0538. A voiced line translates what its recording says (2026-10-27, amends DEC-0194, DEV-CORE-13)

Rule: (1) Where a voiced line's record says other words than its recording, core translates the recording's words, declared with its evidence in `layers/core/tables/said.tsv`. (2) Every PfP rewrite on the master's recording is followed there or kept in `layers/pfp/keep/said-keep.tsv` with why; logic, new lines, moved clips and unvoiced edits stay in pfp. (3) A cry is subtitled as DEC-0572 says.

Why: every player hears the same recording; core subtitled 296 lines with words the actor never says, and one "AAAYYYY." over many cries.

Rejected: leaving the fix to pfp; following every PfP text change; keeping vanilla's descriptions ("Gruñido." reads as a spoken word).

## DEC-0544. Voiced lines get the prose pass before they are voiced (2026-10-28)

Rule: (1) Every voiced line gets pass 6's review under GUIDELINES "No calques", as required work. (2) One run takes every voiced line not yet reviewed, before the other banks are voiced (TOOL-0545). (3) Regular text gets no full meaning reread.

Why: the project now voices these lines in Spanish, so every player hears a calque ("Vaya, hola" for "Well, hello there"; owner, 2026-10-28). Units by topic split a clip shared across topics. A run per bank rereads lines shared with banks already voiced. A seeded sample (docs/evidence/340/) found about one meaning error per 12,000 English words of regular dialogue.

Rejected: keeping them an optional backlog, on the grounds that only subtitles showed them; fixing calques by hand as voicing meets them; a full reread of about 880,000 words.

## DEC-0552. The owner's rulings on PfP's object patterns (2026-10-28, extends DEC-0433(4))

Rule: Errata rows fix these 5.0.7 object leads. (1) A Mage or Healer Service NPC gains the services its class "my trade" line promises. (2) Ald Daedroth's Temple Witchhunters become Ordinators, Sorkvild the Raven a Necromancer; Milyn Faram stays a Sorcerer, or two of his lines go unreachable. (3) A creature gains its siblings' disease* script, or the sound its blank field lacks; Dagoth Gares keeps his voice. (4) A Dreamer, cultist or Ministry prisoner whose script answers wrongly gets `nolore`. (5) An NPC lacking the faction its lines or peers need joins it.

Why: the game's own lines, comments or siblings prove each slip, and the owner wants a correct game. PfP made the same fixes; the evidence is the game's.

Rejected: reading each pattern as Bethesda's design, as DEC-0433 reads a repeated pattern.

## DEC-0553. Dead nude-player greetings stay dead (2026-10-28, extends DEC-0433(3))

Rule: The nude-player Hello lines (PcClothingModifier <= 0) at disposition 10, 30 or 90 that each race's disposition-0 nude line shadows stay as the masters have them. No errata row moves or caps them.

Why: the disposition-0 blocks read as deliberate. The Breton female block reuses a dead disposition-30 clip, and the Orc male block holds all three of its nude clips. No record gives another value (owner, 2026-10-28).

Rejected: moving the friendly *133 lines to disposition 90 on clip number and tone alone.

## DEC-0557. Invented names keep the English stress in the Spanish voice (2026-10-29)

Rule: (1) An invented name Spanish has not adapted keeps the stress and sounds of the English recordings, as Spanish does with an unadopted foreign place name (Michigan). (2) Where the plain Spanish reading differs, a row of `layers/core/voice/pronunciations.tsv` respells it for synthesis only, citing the English clips heard or the owner's ear; the record and subtitle keep the written form (TOOL-0558). (3) A name whose plain reading matches (Telvanni), or that no voiced line says, gets no row. Khajiit forms take the Spanish jota.

Why: ElevenLabs reads by Spanish rules: "Redoran" came out re-DO-ran, the English says re-do-RAN. A respelling typed per take slips across banks, and players would hear two pronunciations (owner, 2026-10-29).

Rejected: the plain Spanish reading for every name; respelling the record text (the subtitle would change); ElevenLabs pronunciation dictionaries (account state).

## DEC-0571. A Khajiit's "Khajiit" for itself is bare "Khajiita" (2026-11-03)

Rule: Where a Khajiit's "Khajiit" (no article) means the speaker, as in the generic greetings, the Spanish is capitalized, article-less singular "Khajiita" with a third-person singular verb, agreeing with the speaker's sex ("Eres un problema. Khajiita lo sabe."; "Khajiita no es una sanadora"). Where it means the people, it stays "los khajiitas": lore, non-Khajiit speakers, and named Khajiit, who speak of themselves by name ("Jobasha"), so their bare "Khajiit" is the race.

Why: the English speaker refers to itself in the third person, the way Elmo says "Elmo loves you"; "Los khajiitas lo saben" turned a speaker's claim about itself into a claim about its people (owner, 2026-11-03).

Rejected: "Este khajiita" (adds a demonstrative the English lacks); first person (loses the speech pattern).

## DEC-0572. A cry is a short Spanish interjection or a bracket (2026-11-03, amends DEC-0538)

Rule: A cry is spelled only as a short Spanish interjection, letters stretched as heard ("¡Agh!", "¡Arrgh!", "¡Ugh!", "¡Uf!", "¡Ja!"; "Grunt." stays "¡Ungh!", owner, 2026-10-27). English-only onomatopoeia takes its Spanish match: Oof and Oomph are "¡Uf!"; Hmph, Hmmph and Hrmph, one closed-mouth grunt, are "¡Hmpf!" alone and "Hmpf" opening a sentence (owner, 2026-11-05). A longer or mixed sound, or one no transcription confirms, takes a bracketed description ("[Gime]", "[Grita]", "[Gruñe]", "[Sisea]", "[Tose]"). A Spanish word for a sound stays ("Miau.", "Hmmm."). One English description takes one form.

Why: core had copied PfP's English transcriptions ("Sssgrrargh.") letter for letter, which a Spanish player reads as nonsense (owner, 2026-11-03).

Rejected: a bracket for every cry (it drops readable spellings and the "¡Ungh!" call); bracketing every growl that opens on H or R (combat subtitles would turn mostly into brackets).

## DEC-0573. A Khajiit calls the player "it" with neuter "eso" (2026-11-03)

Rule: Where a Khajiit speaks of the player it faces as "it", the Spanish names the player with neuter "eso" and its masculine agreement, which fits a player of either sex ("Eso tiene heridas.", "Eso está enfermo.", "¿Por qué se acerca eso?"). Pick a verb that cannot read as a remark about a situation: "It will leave. Now." is "Eso se larga. Ahora mismo."

Why: the English denies the player personhood; with the subject dropped the Spanish read as polite "usted" or as talk of someone else, and "Este" or "enfermo" alone assumed a male player (owner, 2026-11-03, after a second opinion).

Rejected: "esto" (points at something by the speaker); "esa cosa" or "el bicho" (add a noun the English lacks); "Eso se va" or "se irá" (heard as "that will pass"); subjectless lines (the insult is lost).

## DEC-0580. A layer owns the effects of its own records (2026-11-04)

Rule: Core translates vanilla, and its speaker-sex splits (DEC-0076) follow vanilla's speakers only. A mod layer answers for an inherited line whose speaker its records change: a mod that makes a vanilla man a woman, or lets a woman reach a line by race, faction, script or a removed line, fixes that line in its own layer, never in core.

Why: core split a line only where vanilla lets a woman say it; changing core for one mod's speaker would change it for every player without that mod (owner, 2026-11-04).

Rejected: a core split or a neutral core rewording for a line only a mod makes female.

## DEC-0609. Deval's "Thank you." plays the followers' thank-you clip (2026-11-09, amends DEC-0348(3))

Rule: Core's devalFollow says "Thank you." on `Vo\D\M\Flw_DM004.mp3`, the clip every other Dark Elf male follower's "Thank you." plays, not the master's Flw_DM003; the change is DEV-CORE-17, kept by an `esm-drift-keep.tsv` row.

Why: Flw_DM003 is the Hit clip "Careful with that, friend!", a slip every player of every zip would hear under "Gracias."; a player may drop the errata (DEC-0431(4)), and the owner wants the fix for every player (owner, 2026-11-09). Patch for Purists keeps the slip.

Rejected: an errata row (lost by a player who drops the errata); subtitling the clip's words (the owner kept "Gracias." in RUN-A424); leaving the slip.

## DEC-0612. A mod layer ships an `(es)` overlay on its English mod (2026-11-11, plan/261111-1152, amends DEC-0479)

Rule: A mod layer's plugin is the English mod's name plus " (es)" (TOOL-0370). It loads on top of the English mod, which stays installed, and masters it last at its pinned size. It writes every record it changes and every record a core plugin also writes, live or deleted, save the lines of a topic it deletes, and all its dialogue, each line twice, first with a `prev_id` no plugin holds. Any other record, and every cell, path grid, land and region, it leaves to the English mod. A plugin that would do nothing ships none (TOOL-0637). No release folder holds a file named as an English mod's plugin.

Why: a restated record undoes what a plugin between the two changed (plan/261113-0850).

Rejected: the same-named replacement; an `(es)` replacement; only the English mod before core; fixes from replayed orders; only records whose text differs (plan/261111-1152/RI1-RI5); restating every record.

## DEC-0626. An errata row may set the key of a cell reference (2026-11-12, extends DEC-0475)

Rule: (1) A Cell row names an interior as its last definition on core's chain spells it (core's, else the last master's) and one of its references by `refr_index`, and sets that reference's `key`. The errata carries the cell's name and DATA and that one reference whole. A reference's other fields (place, lock, trap, owner) and every exterior wait. (2) Its evidence is DEC-0475(2)'s; a key on a reference with neither lock nor trap is no fix.

Why: EBQ_Artifact restates three Suran pen doors as the master has them, which undoes the key Patch for Purists gives them. Logged once, the fix reaches every set of plugins; the owner wants it there, not in one mod layer (2026-11-12).

Rejected: an override row in the EBQ layer (it fixes only that mod's players); taking PfP's version of every record a mod restates unchanged (it would ship changes the leads ruled out).

## DEC-0628. The entertainers plugin's song and jokes are adapted (2026-11-12, an exception to DEC-0144)

Rule: (1) In `layers/entertainers/`, "The Battle of Molag Beran" is Spanish verse: eight-syllable lines with one assonance (e-a) on the even lines, each pair of lines keeping its English sense. (2) A joke of "I'm My Own Grandpa" may be reworded so it lands. (3) The song titles of "The Balladeer's Fakebook" are plain translations; nonsense words stay. (4) Core's verse stays under DEC-0144.

Why: the player performs these in a tavern and the lines praise the song; a ballad that does not scan reads as a list of facts. The owner ruled it on 2026-11-12.

Rejected: a literal ballad (it keeps the words and loses the song); free invention that drops a line's sense; rhyming core's verse to match (DEC-0144 still weighs meaning first there).

## DEC-0631. One English cell head takes one Spanish word (2026-11-12)

Rule: Across cells, an English head noun or modifier takes one Spanish word unless the places differ in kind. Dome is "Cúpula"; a Hall that is a room in a ruin is "Salón" (institutions keep "Sala"); Quarters where people live are "Aposentos", Guard Quarters "Cuarteles de la Guardia"; Vacant is "Desocupado/a"; Lair "Guarida"; a bare Underground "Subterráneos"; Hut "Cabaña", Shack "Choza"; a Vault that is no tomb or bank "Bóveda"; Weaponsmith "Forjador de Armas". An unnamed shop takes its trade noun in the keeper's gender. Each shipwreck adjective renders its own English. A cave, grotto or mine is head plus name, no "de" ("Mina Halit"). A Cave Dwelling is "Casa-Cueva".

Why: an audit found each split with no difference in the places; prose already said "cúpula" for a dome and "bóveda" for a strongroom.

Rejected: "Bóveda" and "Domo" for Dome; one word for every Hall; "Vacía"; "Cubil"; "Armero"; "Cueva-Morada".

## DEC-0634. A cell keeps its English name; the `.cel` shows the Spanish (2026-11-12)

Rule: Every Cell, path grid and Region, `sDefaultCellname`, `sStartCell` and every cell value (speaker cells, cell filters, script cell arguments, door, travel and AI targets) keeps the name the last English plugin gives it. Its Spanish name is a row in the `cell-names.tsv` of the layer translating that plugin; the build writes the layer's `.cel`. A rename edits the row. No clone, DELETED cell or stub, and no record that only restates its master.

Why: OpenMW shows a `.cel` row wherever it shows a cell name, and merges an English plugin's interior edits into the cell (research/2 F3, F6). A clone doubled every renamed interior under a mod that edits it (F10).

Rejected:
- Spanish clones beside DELETED records, the rule this replaces: doubled interiors.
- Region names kept Spanish in the records: a mod's English region filter stops matching (research/2 D3).
- A converter for clone-build saves (research/2 D2).

## DEC-0639. A topic id is spelled as its lines write it; a case difference OpenMW does not fold takes a `.top` row (2026-11-13, updated 2026-12-11)

Rule: (1) A topic id takes the case its lines write for a letter outside A to Z: "órdenes", "Columbrete-Élfico". (2) A line that links the topic in a case OpenMW does not fold, "Órdenes" at a sentence start, writes `@Órdenes#`, mapped by a `.top` row (`phrase-forms.tsv`). Voice, scripts, books and quest names take none.

Why: OpenMW lowers only A to Z to match a topic (tools/tree/fold.py#engine_fold). 0.0.9 had the id "Órdenes" while Caius's greeting said "órdenes": he never offered the topic and the main quest stopped.

Rejected: leaving the capitalised mentions unlinked (the English links them); "órdenes" after a full stop (DEC-0054).

## DEC-0662. A developer's name no player sees stays English (2026-11-27)

Rule: A mod layer keeps in English a developer's name no player sees: a template, placeholder or deprecated record no real cell places, nothing placed holds, no live script or line adds and no reachable NPC uses as class or faction; or one a cell places whose mesh is shown never drawn (editor markers, pinned notes). Each such name is an `unseen:` row of the layer's `names` table with its evidence, and its record's other text stays English. A reachable record is translated. A script naming one only in dead branches is pinned, with why, in the layer's `unseen-keep` file and re-read at each pin of the set.

Why: The owner's ruling of 2026-11-27, widened on 2026-11-30 after a Fable second opinion for TR's placed markers and notes. Translating text nobody sees wastes writer time.

Rejected: translating them for completeness; skipping them by record id; translating placed hidden markers.

## DEC-0664. A class keeps one name for both sexes, even a feminine one (2026-11-29)

Rule: A Class record keeps one Spanish name for all its holders. Core's are masculine and women wear them ("Cazador de brujas"); a class whose English means a woman's trade keeps its feminine word when men also hold it. Tamriel_Data's Courtesan is "Cortesana", and its five TR men say "Soy Adril, Cortesana." through the lines that print `%class`.

Why: The owner's ruling of 2026-11-29, after a Fable second opinion. "Cortesana" alone keeps the sense: core already uses "cortesanos" for courtiers. Five men in one region do not justify weakening the class and guild name for everyone, and core ships the mirror case.

Rejected: "Cortesano" (reads as courtier); "Acompañante" (loses the register, clashes with the guild rank "Companion" and core's plain "acompañante"); "Cortesano/a" (reads as a form); a sex split of the `%class` lines (needs a class filter, a change to the mod's logic).

## DEC-0665. "Of <abstract noun>" on a weapon: staves and uniques take the article, other weapons go bare (2026-11-29)

Rule: In a weapon name "X of <abstract noun>", a staff or a unique takes the article ("Bastón dreugh del castigo"); other weapons go bare ("Daga de acero de desarme"). An English "the" keeps its article ("Espada ancha de las punzadas"). This holds in every layer; an over-budget name may drop the article by DEC-0025's rungs.

Why: The owner's ruling, after a Fable second opinion. The article makes a title for one thing; bare "de" names a class. Core's other weapons were split, as were TD's wave 2 writers; one rule by kind ends that, and the bare form is shorter where budgets are tightest.

Rejected: the article everywhere (more names over budget); bare everywhere (breaks core's staves and uniques); following each core twin (core was split).

## DEC-0673. A pet named with an English word takes a Spanish nickname; a given name stays (2026-11-30)

Rule: An animal's name that is a plain English word becomes a natural Spanish nickname for it ("Aunty" is "Tiíta", "Goldy" "Orito", core's "Corky" "Corchito"); a given, lore or opaque name stays as written ("Winnie", "Dro'Zel", "Digby"). A trailing "the Guar" stays an apposition in lower case ("Conchita el guar"), as core's "Rollie el guar".

Why: The owner's ruling of 2026-11-30, after a Fable second opinion. DEC-0031 turns a real word into the real word; an English word left as a name says nothing to a Spanish player, and Corky's owner explains his name by the corkbulb he eats.

Rejected: keeping every pet name in English, as core first did with Corky; translating given names ("Pipino", "Wini").

## DEC-0674. A ship's name of real words is translated; a personal or made-up one stays (2026-11-30)

Rule: In every layer, a ship named with real English words takes Spanish words, capitalized as a proper name ("Glinting Moth" is "Polilla Centelleante", "Tremor March" "Marcha del Temblor"); a personal, lore or made-up name stays, a glued coinage included ("Grytewake", "Ghostrunner", "Chun-Ook", "Prince Helseth"). A prefix such as "TEM" stays. Its article is masculine, for the implied "barco" ("del Polilla Centelleante") or "casino" ("el Fortuna").

Why: The owner's ruling of 2026-11-30, widening DEC-0335's ships to the mods. Core already translates its word-named ships (Flecha, Conato de Falvillo), and an English word left as a name says nothing to a Spanish player. Core's prose is always masculine ("al Columbrete-Élfico", "a bordo del Chun-Ook"). Glued coinages: owner, 2026-12-01.

Rejected: keeping every mod ship name in English; "Marca del Temblor" (no record reads "March" as a borderland); "Porrón Albeola" (technical); an article that follows the name's own noun ("de la Polilla Centelleante").

## DEC-0697. A place's article contracts inside another name (2026-12-01)

Rule: In every layer, a name that cites a place called "El X" or "La X" lowers the article and contracts it ("Llave del Guar Sin Nombre", "Llave de la Emperatriz Katariah", "Libro de registro del Cangrejo de Fango Mágico"). The cell and its sign keep the capital article. A sign that no cell names takes sentence case ("Marcella: herrera experta"); a business with a proper name and no cell keeps its capitals by a `case-exceptions.tsv` row.

Why: The owner's rulings of 2026-12-01, after a Fable second opinion. Core's prose contracts ("del Guar Alado") and ships take "del" (DEC-0674), so a key now matches the line that names its place. DEC-0333 gives capitals only to a sign that names its cell.

Rejected: "Llave de El Guar Sin Nombre", the norm for an article that is part of a name; shop capitals on every banner.

## DEC-0720. Every layer's topics link by markup (2026-12-01, updated 2026-12-11)

Rule: Every topic of every layer links only by markup: each layer's `<plugin> (es).mrk` keys its topics by keywords no text holds. A linking line or journal entry writes `@form#` on each owed occurrence, through the end of the word; a form other than the id beyond A to Z case takes a `.top` row. Self-echo stays plain; a journal marks only what mirrors the English. Message boxes, Voice lines, books, quest names and scripts take no marker.

Why: Plain matching bent ids and lines; the owner wants every link chosen (2026-12-10). A core `.mrk` ends plain matching of core topics in every layer, so all move at once.

Rejected: mod layers only (keeps core's dodges); core only (mods lose links to core topics); common-word topics only, or shared ids plain for untranslated mods (two rules in one layer).

## DEC-0727. A topic keeps its plain id; a line marks its own word (2026-12-02, updated 2026-12-11)

Rule: No id is reworded, qualified, recased or swapped to dodge plain text (DEC-0720); a new topic takes the plain word ("mina"). A shipped id stays; its bent lines write the plain word marked to it ("@fe#" opens "fe verdadera"), and a calqued id's lines are revised together. A line never drops a link the English owes; a chance English match in an unrelated sense is not owed. When only gender, person or number differs, an alias marks the existing wording. No two topics share an id (DEC-0176). A note arguing only from a plain-text clash is stale; say why the word fits.

Why: The owner prefers `.mrk` to rewording (RUN-A441). Renaming a shipped id erases it from old saves.

Rejected: qualified ids ("cosa buena"); renaming "fe verdadera" without a migration.

## DEC-0742. "guerras entre Casas" is lower case everywhere (2026-12-08)

Rule: "House War(s)" is a common phrase, "guerra(s) entre Casas"; "Casas" keeps its capital as the Great Houses. This holds in core and every layer, copies of core lines included. Core's topic id is "guerras entre Casas" and the phrase has no proper-nouns row.

Why: The owner ruled TR prose lower case during C17 and on 2026-12-08 extended it to core. The phrase names recurring conflicts between the Houses, not one named war. One spelling keeps TR's copies of core lines equal to their source.

Rejected: core keeping the capital while TR prose is lower case (two spellings, and copies of core lines keep the capital).

## DEC-0743. TD's records for other projects are translated (2026-12-09)

Rule: A Tamriel_Data record made for another project that uses TD (a Cyrodiil saint shrine, a wayshrine, a Skyrim sign) is translated, though no record of the TR set places it. It is no developer's name, so DEC-0662's `unseen:` rows do not take it. "Wayshrine of <god>" is "Ermita de <dios>" (TD term `wayshrine.place`).

Why: The owner, 2026-12-09, for C14's TD Activators (584 of 803 placed by nothing in the TR set). TD is a shared master: a player of Project Cyrodiil or Skyrim: Home of the Nords on our layer sees these names.

Rejected: keeping them English as out of scope, which bends DEC-0662; "Santuario del camino de <dios>" (long, a doubled "de", next to the run's "Santuario de <dios>"); "humilladero" (rare, peninsular).

## DEC-0769. A place name's generic word and describing names are translated; a settlement's or person's name stays (2026-12-09)

Rule: A place name's generic word (Port, Fort, Mount, Lake, Isle, Cape, Old) is translated and its proper part kept, settlements included ("Puerto Mare", "Fuerte Frostmoth", "Vieja Ebonheart"). A name built only from plain words that describe the place is translated whole ("Torre de Ébano", "Puerta Esclusa", "la Ruta del Wasabi"). A settlement's name with no separate generic word stays (Firewatch, Glen Haven), as do person, family, made-up and lore names ("Plantación Nethril"). Core keeps the upstream's choices. A term or table row fixes each translated name.

Why: The owner, 2026-12-09 and 12-10. A mod has no upstream, and the cell tables already translate generic words (Monte Kand, Puerto Telvannis) and describing names, keeping settlement names, as Spanish treats real places (Puerto Moresby). DEC-0674 draws the same line for ships.

Rejected: keeping every mod place name English; translating settlement names whole; keeping "Port Mare" whole as a city's name.

## DEC-0814. The layer that owns a line's text marks a child layer's topic (2026-12-11)

Rule: The layer owning a line's text marks each mention the English links for a speaker the child gives the topic, even a child layer's topic, by direct id where it can, else a `.top` alias row in its `phrase-forms.tsv` (a DEL variant where the plain form is taken); the child keeps its `link` row. The marker resolves only to its topic, or to nothing where a child declares that line and topic and a supported order supplies it; there it shows plain. Pinned child copies still own their text. Where the parent alone links another topic on those words, it loses that link, kept as an `en-drop` row: an exception to DEC-0727.

Why: A child owns only records its pinned English holds; OpenMW 0.51 shows a marker naming no topic as plain text. Owner, 2026-12-11.

Rejected: child copies of unpinned lines; whole-line overrides; leaving it plain.

## DEC-0827. A six-slot line calls the player "de fuera", marked to "forastero" (2026-12-11, extends DEC-0390(4) and DEC-0727)

Rule: Where a line with all six filter slots used translates "outlander" said of the player, it uses a neutral "de fuera" ("eres de fuera", "a ti, que eres de fuera", "alguien de fuera") and marks it `@de fuera#`. A `phrase-forms.tsv` row in the lowest layer that uses the form maps it to "forastero". The alias is used for this word only. An English plural keeps "forasteros" unless it counts her (DEC-0443). Each line takes a forward exception to `outlander.person`.

Why: The line cannot split, and DEC-0727 keeps every owed link. DEC-0265 already gives "Eres de fuera" as neutral. Owner, 2026-12-11, with Codex agreeing.

Rejected: a generic plural remark ("Los forasteros no suelen traer otra cosa"), which adds claims. An `en-drop` row, since no check proves another line teaches the topic on that path. "de fuera" as a term form, which would allow it on every line.

## DEC-0840. A place's generic word before a name that stands alone is lower case (2026-12-13)

Rule: Mid-sentence, lago, río, monte, montaña, isla, bahía, mar, cabo, cueva, bosque, valle, costa and pantano before a name that stands alone are lower case ("el lago Andaram", "el monte Kand"). The capital stays at a sentence start, in labels (DEC-0187), topic ids, on signs (DEC-0014), after "de", and where the generic is part of the name: the next word describes and never stands alone ("Montaña Roja", "Islas Ascadian"), a province ("Isla Summerset"), a larger name ("Compañía del Río Bjoulsae") or no place ("Mar Bekorithi"). Links still work (DEC-0639). `typography` catches a new case and lists the kept names.

Why: The owner, 2026-12-13, with Codex agreeing. The RAE lowers the generic unless it is part of the name ("el lago Titicaca", "Selva Negra"). Every layer mixed both cases.

Rejected: a capital everywhere, which copies English title case (DEC-0290); lowering describing names too ("la montaña Roja").

## DEC-0841. "Ah," stays outside the question it opens (2026-12-13, extends DEC-0049)

Rule: An "Ah," that opens a question stands outside its marks: "Ah, ¿sí?", "Ah, ¿no?", "Ah, ¿ya lo sabías?", "Ah, ¿sí, forastero?", never "¿Ah, sí?". A tag question after a comma keeps its own marks as before ("¿Qué tal el frío?, ¿eh?"). `typography` catches a new "¿Ah,".

Why: The owner, 2026-12-13, with Codex agreeing. The interjection is no part of the question, and the RAE opens the mark where the question starts. DEC-0049 already opens each exclamative clause and tag question at its own start.

Rejected: "¿Ah, sí?", reading "Ah," as part of the question; the corpus wrote it so, but it was the one question shape left unruled.

## DEC-0850. A journal link is owed by the word's sense, not by its referent (2026-12-14, extends DEC-0727)

Rule: In a journal entry, an English link whose word has the topic's sense is owed even when it names another thing than the topic's answers do: another mine, glove, lighthouse or camp's wise woman. Mark it, or write an en-drop row where the Spanish lacks the word. Only an unrelated sense takes en-accident. In TR games a generic "slave" is owed, since TR's answers on that topic speak of slaves in general.

Why: The owner, 2026-12-14, with Codex agreeing. A journal entry has no speaker, and TR's own journals mark by sense ("mina" in about 100 entries across many mines). The G2 run's judges split on this.

Rejected: judging by referent, which contradicts TR's journals and unlinks about 105 entries; reading "slave" in TR as Falura Llervu's quest alone, as core's answers do.

## DEC-0862. "aedra" is lower case, and the art is "nigromancia" (2026-12-14, extends DEC-0030)

Rule: "aedra" is a class word in prose, lower case like "daedra" ("los aedra y los daedra"); a title or a quoted word keeps its capital. The art of the dead is "nigromancia" and "nigromántico", sharing the root of "nigromante"; "necromancia" is rejected, topics included.

Why: The owner, 2026-12-14. Codex agreed on "aedra"; the book "Aedra y daedra" treats the two as parallel classes, and DEC-0030 already lowers "daedra". On the art Codex preferred the corpus majority, "necromancia" (252 uses against 41), but the practitioner is "nigromante" in 442 uses, the RAE pairs nigromante with nigromancia, and every Spanish game localization found (Blizzard, D&D 5e) uses the nigro- forms. On 2026-12-15 the owner renamed the topic id release 0.0.10 shipped too, accepting that old saves lose the topic until an NPC says it again.

Rejected: keeping "Aedra" as a pantheon name, which leaves "los Aedra y los daedra" unequal; "necromancia", which splits the art and its practitioner across two roots.

## DEC-0883. A Khajiit's "this one" for itself is "este" or "esta" (2026-12-15, extends DEC-0571)

Rule: Where a Khajiit calls itself "this one", the Spanish is the demonstrative "este" or "esta" by the speaker's sex, as a third-person subject ("No hay que tenerle miedo a esta.", "Este te hará pagar por eso."). A line any Khajiit may say, man or woman, takes neutral "quien te habla" ("el pueblo de quien te habla"), or splits by speaker sex (DEC-0274). A Khajiit's "this one" for the player follows the player's sex like any word about the player, and "this one" for a thing stays a plain demonstrative.

Why: The owner, 2026-12-15. The English speaker points at itself in the third person, as with bare "Khajiit" (DEC-0571); "este"/"esta" keeps that pattern, and most Khajiit lines already said it. A scan of every Khajiit speaker's "this one" line found the speaker's sex followed everywhere but four core lines any Khajiit says ("curar al adicto al skooma"), which said "Este" in a woman's mouth too.

Rejected: "este khajiita" or "este que habla" (add words the English lacks, as DEC-0571 rejected); first person (loses the speech pattern).

## DEC-0888. A dialogue Choice is speech; a MessageBox button is a label (2026-12-15)

Rule: A Choice in a dialogue line, which the player says to the NPC, takes the form the speech needs, usually the imperative or a full sentence ("Continúa.", "Tómalo."). A button of a script's MessageBox on an object, and a GameSetting label, is a UI action and takes the infinitive or a noun phrase ("Continuar", "Tomarlo."). The two may share English; `twins` holds their literal pairs in its keep file.

Why: The owner, 2026-12-15. The release gate found "Continuar" (a MessageBox button) beside "Continúa" (about 1,000 dialogue Choices) for the same English. The dialogue Choices address a person, so an infinitive there reads as a menu, not as the player talking.

Rejected: the infinitive everywhere (about 1,000 lines change and the player stops sounding like a speaker); the imperative on MessageBox buttons (they label an action on an object, as GUIDELINES has said).

## DEC-0889. No article before a noun that only states a trade, race or station (2026-12-16)

Rule: After "ser" (and "seguir siendo", "volver a ser"), a noun that only states someone's trade, race, nationality or station takes no article: "Soy herrera.", "Es khajiita.", "volver a ser esclavo". A Great House is a station too ("Eres Telvanni"); "un durmiente" and "una mabrigash" name a kind of being and keep it (owner, 2026-12-16). "Un"/"una" stays when the noun judges, accuses or classifies ("eres un forastero", "es un ladrón", "para ser un elfo oscuro"), is modified ("Soy una mujer sabia", owner 2026-12-16), contrasts ("un noble, no un aventurero"), is denied with emphasis, or names a kind of being ("un vampiro"). The calque lexicon row `article-trade` catches the first- and second-person plain case.

Why: The owner, 2026-12-16. Spanish drops the article before a bare predicate noun of profession or origin; "Soy una herrera." copies the English "I am a smith". A read of all 1,122 article hits across the layers found about 130 plain cases; the 75 "eres un forastero" lines keep the article, which there adds the scornful classifying tone Mexican speech gives it.

Rejected: dropping the article in every hit (loses the evaluative tone of "un forastero"); no rule (leaves a steady calque).

## DEC-0890. A discourse "Now," is not "Ahora," (2026-12-16)

Rule: "Ahora," is for time: at this moment, from now on, as against before. A "Now," that opens a request, dismissal, hand-over or new topic takes the form its sense needs ("Y ahora,", "Bueno,", "Ahora bien,", "Pues bien,", "Así que", or nothing). No imperative follows "Ahora,": write "Ahora vete.", not "Ahora, vete.".

Why: The owner, 2026-12-16. A read of all 186 sentence-opening "Ahora," lines found about 134 discourse uses, where the Spanish read as a translated English marker. No pattern separates the two senses, so the rule is applied by reading and no lexicon row checks it.

Rejected: leaving "Ahora," as a discourse marker (it reads as a calque in most of these lines); a lexicon row (it would flag the temporal lines).

## DEC-0893. "Most" is a majority, not "casi todos" (2026-12-17)

Rule: English "most" in the majority sense ("most people", "most of them") is "la mayoría de" before a countable noun and "la mayor parte de" before a mass noun, or a wording of the same strength ("suelen", "en general"). "Casi" renders only "almost", "nearly" and "most everyone/anyone"; "most of the time" and "for the most part" stay "casi siempre" or "en general". The calque lexicon flags "casi" where the field's English has "most".

Why: The owner, 2026-12-17. "Casi todos" turns "more than half" into about nine in ten, which overstates laws, quest results and lore (DEC-0109). Core already used the majority form for 236 of 328 occurrences; TR split about evenly.

Rejected: keeping "casi todos" as an accepted variant (it states a fact the English does not); a blind regex replace (it would break agreement and the correct "casi todo el mundo").

## DEC-0894. A Choice that gives or keeps something narrates the act (2026-12-17)

Rule: A dialogue Choice that states what the player does with an item or person, rather than what the player says, is in the present indicative, second person: "Le das la poción.", "Te quedas con la poción.". DEC-0888 still governs a Choice that is speech.

Why: The owner, 2026-12-17. The give/keep Choices mixed this form with the infinitive ("Darle la poción"), and two of them read with the meaning reversed. The narrative form keeps the dialogue's second person; the infinitive reads as a menu label.

Rejected: the infinitive (a menu voice inside dialogue); leaving the mix.
