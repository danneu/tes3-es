# Decisions

<!-- history-note -->
> Only what is in force; git keeps the rest. Find an entry with
> `git log -S DEC-0417`, a run with `git log --grep RUN-A385`, and old
> wording with `git log -S "<phrase>" -- <file>`. Commits before DEC-0447
> spell these `## 417.`, `DECISIONS 417` and `A385`.
<!-- /history-note -->

Decisions that cover more than one record, newest last. A reason for one
term goes in its term row under `layers/core/terms/`, and one for a single
record in its `"_note"`. A decision that replaces an entry deletes it in the same commit.
TOOLING.md shares the numbering. Cite an entry as `DEC-NNNN` (sub-item
`DEC-NNNN(2)`); `just cites` fails any other spelling.

Template:

    ## DEC-NNNN. Title (YYYY-MM-DD)
    Rule: what holds, in one to three sentences.
    Why: the reason, in one to three sentences.
    Rejected: each option turned down, one line each.

## DEC-0003. Protected records are listed, skipped by every script and reviewed by hand (2026-09-03)

Rule: `spell-nofix.txt` lists deliberate misspellings (each with a `_note`), and `variety-keep.txt` archaic-register records (each with a reason). No script edits a listed record; only the owner removes a row. They are reviewed and edited by hand, in exact spans, each checked by script to occur once, and spell-check added words apart: `just spell` skips these records. A female twin shares its male line's rows; a script splits a listed line only after the owner approves that id.

Why: a script would "correct" illiterate letters, slurring, hissing daedra, seseo or archaic vosotros.

Rejected:
- Lifting rows to run the batch workflow.
- Leaving listed text unreviewed: the lists protect a register, not a review.

## DEC-0004. Topic renames (2026-09-03)

Rule: Rename a topic id only with `tools/edit/rename_topic.py`; filters naming a class, race or faction stay. Once every English info sits under the Spanish topic and no Spanish plugin declares the id, delete the English original with one DELETED Dialogue record, alone in its file, numbered after the last file of its `NN_Dialogue` directory, in the plugin translating the owning master. A Spanish line translating an English info takes that info's id, chain and filters.

Why: a live English original plays its lines twice; an INFO after a DELETED DIAL joins the previous topic.

Rejected:
- Exception rows for a live original.
- Renumbering the Dialogue directories.
- Deleting English infos one by one.

## DEC-0006. A record's own reason lives in its "_note" (2026-09-03)

Rule: A key starting with "_" is editor-only text that `just build` strips. A reason local to one record goes in its `_note` (at most 300 characters) on the original line of its copy chain (tools/tree/notes.py), pinned by `_note_pin` to every line that shows it. A note says only what the English and the rules do not: a departure from the literal, a sense choice, an owner call or an accepted weakness.

Why: the note travels with the record, and the pin asks for a re-read when a shown line changes.

Rejected:
- A sidecar notes table: INFO ids repeat across topics.

## DEC-0009. "lords" as a common noun is "señores" (2026-09-03)

Rule: Where "lords" is a plural common noun, write "señores" ("los señores daedra"). "Lord" as a title before a name stays ("Lord Vivec").

Why: "los Lords Daédricos" left English inside Spanish grammar.

Rejected: "los Lord Daedra" and "los Lords".

## DEC-0011. Plugin copies of one record carry the same Spanish (2026-09-03)

Rule: Every plugin copy of one record id carries the same best Spanish; a fix is done only when all copies agree. `just en <id>` without a type shows every copy.

Why: Bloodmoon loads last, so its stale or English copy wins in game.

Rejected:
- Fixing only the copy a search found.

## DEC-0012. Deliberately English strings are allowlisted with a reason, never translated (2026-09-03)

Rule: Strings English on purpose stay English, each in a permanent section of `spell-allow.txt` with a reason: engine record ids such as the sMagicBound*ID and atronach-id GameSettings, key-name captions, in-world languages, developer test records and opaque Argonian names like On-Wan. The "untranslated" section holds only work still to do; prune it after every batch.

Why: translating an engine id breaks the summon it names.

Rejected: none recorded.

## DEC-0013. English words in Spanish prose are translated, with named loans (2026-09-03)

Rule: Translate an English word left in Spanish prose, by its term where one exists. Kept loans: "phenomena/noumena"; Lord, Lady and Armiger before a name; ghoul; khan, the root of "ashkhan" and "gulakhan"; Milady and Milord; "master" and "plugins" as the engine's file types; the joke loan "ecdisiasta". "golem" is "gólem", plural "gólems".

Why: an English word in Spanish reads as a leftover.

Rejected: "gul" and "necrófago" (another creature) for ghoul.
Rejected: a respelled khan: it splits the rank family.
Rejected: "mi señora" for every Milady: it loses the courtly register.

## DEC-0014. A place is named by its cell label (2026-09-03)

Rule: Prose, topic ids and signs name a place with its cell label's words after the town ("Feudo Sarethi", "Ocho Platos"); a sign also takes its capitals. Fix a wrong label in its `cell-names.tsv` row. Prose and signs put a prefix-shaped id (DEC-0236) in natural order ("la Tesorería Hlaalu"). Prose naming the place as a common noun, as the English does, stays lower case ("el cuartel de la Legión Hawkmoth").

Why: the player reads the label on door, map and sign.

Rejected:
- One word per English noun whatever the cell says (Manor is "Feudo" in Ald-ruhn, "Mansión" in Mournhold).
- Sign wording that differs from its cell ("Barrio extranjero", "Sala de justicia").

## DEC-0015. Potion and Sanguine names: the effect, and adjectives that agree (2026-09-04)

Rule: A potion is "Poción de" plus its GMST effect, with a feminine grade adjective ("Poción de escudo de fuego barata"; Lightning Shield is "escudo eléctrico"). No clipping list shows a potion, so it keeps "Poción de" and its whole grade word (DEC-0025). A Sanguine item's adjective agrees with its effect, so the name holds the Spell name verbatim ("Zapatos de salto sanguíneo").

Why: the English gives the Sanguine adjective to the effect ("Belt of Sanguine Denial").

Rejected:
- "Fortalecer agilidad barato" (grade agreeing with the nearest noun).
- "Zapatos de salto sanguíneos".
- Dropping "Poción de", or abbreviating the effect or grade, for width.

## DEC-0016. Each English item head takes one Spanish word (2026-09-04)

Rule: An English item head takes one Spanish word on every mesh, expansion, tier and family: Chest "Cofre", Common "Común", Helm and Helmet "Casco", Greaves "Grebas", Gauntlet "Guantelete", Bracer "Brazal", Cuirass "Coraza", Claymore "Mandoble", Belt "Cinturón", Rusted "oxidado", Bolt "Virote", fur "piel", glass "vidrio", Dead "muerto/a". Bonemold is "de hueso" in names and "pasta de hueso" in prose. A distinct English word keeps its own Spanish: Chest of Drawers "Cómoda", Glove "Guante", Longsword "Espada larga", leather "cuero", Dart "Dardo", the potion grade "Normal". The term rows hold the forms and exceptions.

Why: the English uses one word.

Rejected: a word per mesh ("Baúl", "Arcón"); "Yelmo"; "Canilleras"; "Muñequera" (a sports wristband); "Herrumbrado"; "Saeta" (an arrow); "Cuero" for fur.

## DEC-0025. A name fits the narrowest list that shows it (2026-09-04)

Rule: A name a clipping list shows fits the narrowest one in shipped-font pixels: 273 px for spells, powers, cast-when-used and cast-once items; 277 px for armor, weapons with a condition and cast-on-strike items. Other names have no limit; a faction rank stops at 31 characters. Shorten only a name over budget: first by upstream's rungs (a dropped preposition, "Guant.", "vol."/"cap.", "Perg."), then by the owner's rung, a dropped weapon-class qualifier ("de guerra", "de batalla"). Never by another head noun, "d" for "de", a cut word or a one-letter abbreviation.

Why: only the quick-key magic, repair and recharge lists clip.

Rejected:
- A 31- or 38-character cap.
- One shape per family, or budgeting the resizable magic menu.

## DEC-0026. Record names take sentence case (2026-09-04)

Rule: Record names use Spanish sentence case ("Zapato común", "Espada de hierro"). Proper nouns and decided names keep their capitals; `layers/core/tables/proper-nouns.tsv` lists them and `tools/edit/sentence_case.py` applies the rule.

Why: Title Case is an English habit.

Rejected: Upstream Title Case ("Zapato Común").

## DEC-0028. Terms are settled by the English, not by a majority or another game (2026-09-04)

Rule: The English settles a term; a corpus count only breaks a tie between two defensible renderings. Other Spanish translations (Bethesda's Online, Skyrim and Legends, the fandom wiki) are informative only; put a rejected official form in the term's `rejected`.

Why: a majority count keeps a wrong rendering that is the only one live.

Rejected: the majority form.
Rejected: an official form a player may know ("Asolador de acantilados" for Cliff Racer and "Rastrojo" for Roobrush stand below "Riscazor" and "Zarzarrú").

## DEC-0030. Demonyms are lower case in names and prose (2026-09-04)

Rule: Demonyms and race adjectives are lower case in names and prose, also as nouns for a people ("espada dwemer", "los dunmer", "los tsaesci de Akavir"), and so is "sanguíneo/a". A word that also names a land keeps its capital for the land, and a race word keeps it inside an organization's or place's name ("Legión Imperial", "Ciudad Imperial"). Norte/Sur/Este/Oeste, Propylon, Santo, Ordenanza and Skaal are lower case; words that keep their capital are rows of `layers/core/tables/proper-nouns.tsv`.

Why: Spanish lowercases nationality words ("los daneses").

Rejected:
- Capitals for Temple ranks as adjectives (Apóstol, Templar, Inquisidor): ranks are common nouns.
- "Tsaesci" capitalized as a people.

## DEC-0031. Coined names use Spanish word formation and the English register (2026-09-04)

Rule: A real English word becomes the real Spanish word. A transparent coinage becomes a Spanish coinage on a native pattern: verb+noun ("Matalobos", "Bebehechizos", "Trituraenemigos") or the -era plant suffix ("Pantanera"); "X de Y" is the last resort. Opaque coinages and proper names stay. Glued English compounds in item names open up ("Colmillo de tormenta"); a glued place or ship name stays (DEC-0674). A coinage gets a term only when it recurs; a one-off keeps its reason in its row note. Match the English register, prefer words every dialect knows, and never swap in a real-world diagnosis.

Why: a gloss or a wrong real word flattens or breaks the Spanish.

Rejected: "Perdición de lobos" (a gloss).
Rejected: "Malvavisco" (the candy); "Malaria" for Swamp Fever.
Rejected: "Marismera" (a regional word).

## DEC-0039. Target variety is neutral Latin American Spanish, Mexican tie-break (2026-09-04)

Rule: The target is "español latino neutro", without regionalisms; Mexican usage breaks ties. "ustedes" with third-person verbs replaces vosotros, the peninsular words of `variety-lexicon.tsv` are replaced, and tú is the informal address. Vosotros and reverential vos appear only in `variety-keep.txt` records, where the English marks the archaic or sacred register (thee and thou, sermons, Tribunal and Daedric speech, prophecies, ancient books). Change recent-past present perfect and leísmo only where a line sounds off.

Why: the readers are Latin American, Mexican first.

Rejected:
- Mexican slang.
- Vosotros or vos for foreigners or Imperials: it splits shared lines by race.
- A blanket rewrite of the present perfect or leísmo.

## DEC-0040. Calques are errors; a fix may restructure its clause (2026-09-04)

Rule: A calque (English word order, passive, possessive, article, literal idiom or verb-for-verb rendering) is an error even when every word is correct. A pass that touches a line may restructure its clause to remove one; "minimal change" never means keeping the English shape. A pass does not hunt calques in lines it does not edit.

Why: the owner made avoiding calques the top rule of all translation work.

Rejected: keeping the English passive as a minimal edit ("Fuimos tomados" over "Nos tomaron").

## DEC-0041. A meaning error is never out of scope; coger and vale by sense (2026-09-04)

Rule: Whoever rewrites a clause fixes every meaning error in it and notes errors elsewhere in the line. Coger goes by sense ("Toma"/"Ten" handed over, "quitarle" off a person, "sacar" ore or goods out, "llevarse"/"quedarse con" carried off or kept, "tomar" only routes and payment), and vale by function ("está bien" concession, "bueno" recap or opening, "bien"/"listo" completion, "¿verdad?"/"¿no?" the tag). `variety-lexicon.tsv` lists coste, camarero, cuneta, "ir a por", "hasta que no" and "una vez" without "que"; a rank vocative does not switch to usted.

Why: a brief limited to the flag left known errors in place.

Rejected:
- Changing only the flag.

## DEC-0042. Address inside books follows the characters; usted upward (2026-09-04)

Rule: NPC lines and letters to the player use tú. Between book characters, address follows the relationship the English marks: tú among equals, kin, friends and downward, usted upward where deferential, vos only in the archaic register; one form per ordered pair per book, so a fix brings the pair's other lines along. Honorifics take the third person ("Su Majestad", "Su Alteza", "Su Excelencia", "Su Señoría", bare "Majestad"), and "Vuestra Majestad" is only archaic.

Why: the tú rule was written for NPCs addressing the player; inside novels it gave "su majestad, ¿estás en lo cierto?".

Rejected:
- Tú plus an honorific between book characters.
- An "atracar" -> "asaltar" lexicon row: the uses left are nautical, so it would flag only correct sentences.

## DEC-0044. Headings inside book text follow the names' sentence case (2026-09-04)

Rule: Every heading line inside a book's text (title, part, chapter, volume, and the part after a colon, which starts lower case) takes the sentence case of Book names, with the same proper-noun tables. Bylines, datelines and ALL-CAPS headings stay as written; `layers/core/tables/book-sections.tsv` holds the per-line rulings. A title cited inside prose is not a heading; DEC-0356 governs it.

Why: one book should not carry two casings of its own title.

Rejected: Keeping the upstream Title Case inside the text: English capitalization, and it splits from the name field.

## DEC-0045. DialogueInfo records are keyed by topic; duplicated vanilla ids are real (2026-09-04)

Rule: Vanilla reuses some INFO ids under a second topic, and those ids stay as the ESM has them. Every tool identifies a DialogueInfo by (type, id, topic); `tools/edit/batch.py` refuses an ambiguous item without `meta.topic`.

Why: the engine and tes3conv key an INFO inside its DIAL group; one row per id showed one copy the other copy's English.

Rejected: splitting or renumbering the reused ids (an override keeps its master's id, DEC-0202).

## DEC-0046. Ranks, offices and member nouns are lower case in prose (2026-09-04)

Rule: Every faction rank, class name, civil, military or religious title and member noun is lower case in prose, before a name and in the vocative ("el maestro Aryon", "el emperador", "Sí, capitán"). Capitals stay at a sentence start; in the loans Lord, Lady and Armiger; in treatment formulas (Su Majestad, Su Alteza, Su Excelencia, Su Señoría, bare Majestad or Alteza); in San/Santa before a name; in Nerevarine and Encarnado; and in every proper-noun row (organizations, god names and epithets such as Príncipe Daedra, "los Tribunos"). A compound title is lower case mid-sentence, Lord included ("lord-mago", "lord-hechicero"). A label keeps its first-word title capital ("Duque Vedam Dren").

Why: Spanish writes titles lower case.

Rejected: capitals as game flavor. A capital for "el Emperador" used absolutely: Rey and Duque would follow.

## DEC-0047. Leísmo is normalized: lo/la for direct objects, le for the indirect (2026-09-04)

Rule: Direct objects take lo/la/los/las and indirect objects le/les in every record. Verbs that admit both (ayudar, seguir, obedecer, creer, escuchar, oír, llevar, dejar, hacer) take lo/la unless the English shows an indirect object. Le stays in true datives, possessive datives ("le salvó la vida"), impersonal "se le/se les", fixed phrases ("le va bien", "le tengo miedo"), llamar for naming ("se le llama Stalhrim"), and the courtesy "le" to a man addressed as usted ("ayudarle, Majestad").

Why: a Mexican reader hears "matarle" as bookish or peninsular. The RAE accepts the courtesy le.

Rejected: Fixing leísmo only "when it sounds off": it gives no criterion.

## DEC-0049. Prose style rulings (2026-09-04)

Rule: Book dialogue takes the raya, Spanish punctuation, tag outside; NPC lines quote speech in straight double quotes, never single. "el Nerevarine" takes the article except as a vocative; fillers tracking the English (realmente, por supuesto, "Así que", "Oh,") stay at one per paragraph, never two in a row, unless the speaker is fussy; "Casas", "Grandes Casas", "Tribunal" and "Nueve Divinos" keep capitals; book headings and journal quest names take sentence case (a capital after a colon). "solo", the demonstratives and the 2010 monosyllables ("rio", "guio", "hui") take no accent; every exclamative clause and tag question opens its marks; Daedric-font inscriptions are capitals ("¡AY DE TI!"); "426 3E" stays; verse keeps its sense, rhyming only when free.

Why: Spanish usage wins.

Rejected:
- Deleting every filler: it flattens fussy speakers.

## DEC-0051. Opus writes the prose batches; Sonnet does not (2026-09-04)

Rule: Opus writes and verifies every prose batch, dialogue and books alike; Sonnet writes only flag-driven passes. Chunks are extracted right before their run, and no two units of a run carry one record (tools/runs/dedupe_units.py).

Why: a verifier's correction is text nobody checks, and Sonnet writers left far more for the verifier to rewrite than Opus did.

Rejected:
- Sonnet as the prose writer to save tokens: the verifier's rewrites cost more, and nobody checks them.
- Extracting chunks early: twins rewritten by the run before would be stale.

## DEC-0052. Cited names, a contracting topic id, repeated emphatics (2026-09-04)

Rule: A name cited in prose follows its record's current name field, even against the proper-noun table ("Corazón de fuego de Sanit-Kil"); an NPC the English names by editor id takes the name the player sees (the bandit "Herd" is "Grey"). A topic id does not begin with "el" where prose must contract it: the id is "Imperio", so lines say "al Imperio", "del Imperio". A repeated emphatic in the English ("what really happened ... what really happened") is parallelism, not filler, and stays.

Why: the player matches the name on screen, and a link must not force "a el".

Rejected: "el Imperio" as the topic id; thinning a repeated emphatic under the filler quota.

## DEC-0053. Crassius Curio's pet names (2026-09-04)

Rule: Each of Curio's endearments takes one Spanish word, chosen by the English of the record: "dumpling" is "bomboncito", "pudding" is "pastelito" and "honey" is "cariño". His idles "Ummm... pudding!" mean food and keep "pudin".

Why: the English tic is saccharine, not grotesque.

Rejected:
- "bola de carne" for dumpling or pudding (it reads as an insult).
- "miel" for honey (a calque).
- "masa de carne" and "budín" (each splits one English word into several renderings).

## DEC-0054. Misspelled ids, journal terms, accidental links (2026-09-05)

Rule: A misspelled topic id is a bug in the id: rename it with `tools/edit/rename_topic.py` ("Órdenes"); never misspell prose to keep a link. A quest-internal term follows the journal (stronghold "stage" is "etapa" in dialogue too). "garrison" as a verb is "guarnecer"; the noun stays "guarnición". An accidental link (a common word that is a topic id, "prueba", "suerte") never outranks fidelity: apply with `--force` and note it in the dispute file. Protect keeps the ids the English line links, not every id the old Spanish held.

Why: the engine matches ids verbatim, so a misspelled id forces misspelled prose.

Rejected: "fase" for the stronghold stage; "guarnicionar".

## DEC-0055. Read the context before deciding a sense (2026-09-05)

Rule: A title or sense decision, to keep a rendering or to change it, needs the whole relevant quest dialogue and journal, or the whole book, read first, with mechanics checked where they decide it; routine spelling, punctuation and grammar fixes stay local. Notes and disputes cite the decisive evidence and record ids, which a verifier checks independently; missing context is unresolved research, not taste. A sweep keyed on an English word checks the speaker and sense of every hit: Crassius Curio's pet names are only dumpling "bomboncito" and pudding "pastelito", and the mead and honey-jar lines keep "miel".

Why: a sweep that matched "honey" by the word made "vino de cariño".

Rejected:
- Deciding a sense from `just ctx` or the journal alone.

## DEC-0056. Fixed formulas, and a writer matches twins outside its batch (2026-09-05)

Rule: "I don't know what you're talking about" is "No sé de qué me hablas", the farewell "I'll be waiting" is "Aquí te espero", and the Widows and Orphans Fund is "Fondo de Viudas y Huérfanos". When an identical-English twin set outside the batch already reads well, the writer matches it, even where the brief maps the phrase another way ("Very well. Continue." stays "Muy bien. Continúa.").

Why: one English line must not read two ways.

Rejected:
- Estar plus gerund ("de qué estás hablando"): the fixed formula is the idiom.

## DEC-0058. One person or thing, one name: the English's slips do not carry over (2026-09-05)

Rule: A line or book whose English misspells an NPC uses the NPC record's name. A name the English misspells once in a series takes the series form ("Castillo Giovese", "Gorkith"). Where a topic and the prose agree on an item's name, the item record follows them ("Manto de la tragedia", "Anillo de mago").

Why: the player finds the NPC and the item by the name the rest of the game uses.

Rejected:
- Keeping the English's one-off spellings: they break the series for nothing.
- Rewording many prose lines and a topic to match one record's name.

## DEC-0059. "Ya te di"; Mephala is the Tejedora de Telarañas (2026-09-05)

Rule: "ya" with a present perfect becomes the preterite ("Ya te di este escrito"); a present perfect without "ya" is not rewritten in bulk. Mephala's epithet is always "Tejedora de Telarañas", never a bare "Tejedora".

Why: with "ya", Latin American Spanish uses the preterite. The proper-noun table names the epithet in full.

Rejected:
- splitting the Morag Tong twins between "Ya te he dado" and "Ya te di".

## DEC-0060. Gold sums are "N de oro"; northeast is "noreste" (2026-09-05)

Rule: A numeric gold sum is "N de oro" in dialogue, journals, Choice text and books, never "N monedas de oro" or "N piezas de oro". A book whose English says "gold pieces" keeps "piezas de oro" ("3645 piezas de oro"), and the novels' narrative "cincuenta monedas de oro" may stay. "draques" renders only "drake"; septims stay "septims". "northeast" is "noreste".

Why: the corpus mostly used "N de oro"; "noreste" is the Mexican tie-break.

Rejected: "N monedas de oro" for a bare "N gold". "nordeste".

## DEC-0062. "La Sexta Casa se ha alzado" and "su sentencia es la muerte" (2026-09-05)

Rule: The Dagoth greeting "The Sixth House has risen" is "La Sexta Casa se ha alzado", and "the verdict is death" is "su sentencia es la muerte", in every copy.

Why: "ha emergido" renders only the surface sense of "risen"; a verdict that kills is a sentence in Spanish.

Rejected: "ha emergido"; "el veredicto es la muerte", the upstream wording.

## DEC-0063. Two formulas: "Te expulsaron" and "Ve a expiar tus culpas" (2026-09-05)

Rule: The expulsion line "You have been expelled, but you may be able to rejoin" is "Te expulsaron, pero quizá puedas volver a unirte a..." in every twin. The bare imperative "Make amends" is "Ve a expiar tus culpas"; other English shapes ("until you make amends") keep their own wording.

Why: An agentless passive stays impersonal in Spanish, with no gender mark on the player.

Rejected: "Consigue expiar tus culpas": not a Spanish collocation.

## DEC-0065. Outlander is reserved; the stranger palette (2026-09-05)

Rule: "Outlander" and "outland" are "forastero/a", reserved for them: `reserved.tsv` lists it and lint reports any other use. "foreigner/foreign" is "extranjero"; "outsider" is "de fuera" or "ajeno", and as a vocative "fuereño/a" (owner, RUN-A449). The vocative "stranger" is never "extraño" or "forastero": "viajero/a" by default, "caminante" on roads and in the wild, "peregrino/a" near temples and shrines, "desconocido/a" for a wary speaker, "amigo/a" for a warm one, or none; twins with identical English and filters get identical Spanish. The third-person noun stays "un extraño" or "un desconocido".

Why: "extranjero" loses the Dunmer's suspicion; the vocative "extraño" is a dubbing calque.

Rejected: "extranjero" for Outlander. "extraño" as a vocative.

## DEC-0066. Dialogue formulas, creature names in prose, "el Gremio" (2026-09-05)

Rule: Wherever the English recurs: "Start small" is "Empieza con poco"; the Thieves Guild's "Talk around" "Habla por ahí"; "Tone down your act" "Modérate un poco"; "Mephala's skill" "la destreza de Mephala"; "head of House X" "líder de la Casa X"; "well-spoken" "bien hablado"; "join a guild" "unirte a un gremio". Prose names a creature as its record does ("rata de los yermos", "rata de herrumbre"). "el Gremio" standing for one named guild keeps its capital ("los miembros del Gremio"); a guild in general is lower case.

Why: a creature's record name and a named guild are proper nouns.

Rejected: "Empieza por poco" ("por poco" means almost). "Cálmate" for tone down (calm down). "habilidad" for Mephala's skill. "de buen hablar" (not current). "entrar en un gremio" (peninsular).

## DEC-0067. The speaker test; English slips are repaired by intent (2026-09-05)

Rule: (1) Speaker test: a topic that no possible speaker of the line answers never links, so its phrase need not be kept, whether the link was dropped or accidental. That includes a topic whose every info needs a speaker, faction, cell or journal stage the speaker cannot meet, and a DELETED topic. (2) English slips: a copy-paste slip or malformed sentence is repaired by its evident intent, journals included. A slip that only changes a fact stays; one that makes a sentence contradict itself, or misdirects the player against what the game shows, is corrected.

Why: a link that cannot paint protects nothing and forces stiff Spanish.

Rejected: reproducing a vanilla copy-paste slip; correcting a slip of fact ("un Dagoth Ur mortal" for "a mortal Kagrenac").

## DEC-0068. The Codex CLI is not a writer (2026-09-05)

Rule: Batch writers are Claude models; the Codex CLI does not write batches, even with the Opus verifier unchanged.

Why: the owner retired Codex because its output needed correcting three times as often as the Opus writer's, mostly for explicitation and trimmed carriers.

Rejected: Codex as the writer to save Claude tokens.

## DEC-0071. The Great House rank ladder (2026-09-06)

Rule: Hlaalu, Redoran and Telvanni share the ladder Secuaz (Hireling), Servidor (Retainer), Juramentado (Oathman), Letrado (Lawman), Vocal (Mouth); prose and rank greetings use the same words, and a Telvanni or Redoran retainer in a book is "servidor". Where the English says kin the Spanish says "parientes"; "simpatizante" renders only sympathizer.

Why: Letrado is a lord's law-learned counselor; Vocal is a voting member of a board.

Rejected: Jornalero (a field hand) and Asalariado (flat) for Hireling. Portavoz for Mouth. Simpatizante for Retainer. "vasallos" for retainers.

## DEC-0072. Rank ladders: one Spanish rank per English rank, "X maestro" (2026-09-06)

Rule: Two English ranks never share one Spanish rank (Rastreador for the Blades' Finder against the Census Inspector, Custodio for the Knights' Keeper against the Fighters' Guardian, Guía for the Ashlander Guide against the House Councilman, Artífice for the Telvanni Spellwright against the Magician and the Sorcerer class). No English word survives on a badge (the vampire Lord is "Señor"). "Master X" is "X maestro" (Mago maestro). A rank label does not displace the common noun in prose. Kept after review: Secuaz, Vocal, Esclavo, Segador, Clérigo, Patrón, Sicario, Fámulo.

Why: a shared Spanish rank hides a distinction the English makes.

Rejected: "Siervo" for the Morag Tong Thrall: it belongs to the vampires' Servant, and the owner kept "Esclavo".

## DEC-0073. Districts, "suele", the join lines (2026-09-06)

Rule: An administrative district is "el distrito de X", lower case mid-sentence; a sentence start and the topic label "Distrito de Vvardenfell" keep the capital; cell names are untouched. "often" is "suele" or "a menudo". "You are now a member" is "Ahora eres miembro", "You are already a member" "Ya eres miembro". "build our camps" is "montamos nuestros campamentos". "the Mage's Oath" is "el Juramento del mago", as its Choice button. "se torció" and "en horizontal" are peninsular.

Why: the head noun is generic and the name sits in the "de" complement; links ignore case.

Rejected: "casi siempre" for often; "levantar el campamento" for setting one up (it means to break camp).

## DEC-0074. Persuasion bark formulas (2026-09-06)

Rule: A blunt "Get lost" is "Lárgate."; "When we're better friends, ask again" is "Cuando seamos más amigos, vuelve a preguntar."; "I hear you" after a bribe is "Te escucho, %PCName."; the flirtation rejection at the top of the ladder is "¡Cómo! Y yo que creía que nos íbamos acercando."; "how artlessly self-serving" is "qué poco disimulan tu interés"; "Just take it easy" from an NPC backing down is "Cálmate". One English bark reads one way across its twins.

Why: the bribe buys attention, and the flirtation line is a romantic approach, not friendship.

Rejected:
- "Piérdete." for "Get lost".
- "haya más amistad entre nosotros" (bookish) and "mejores amigos" (best friends).
- "Entiendo" for "I hear you".
- The qué + -mente + adjective calque.

## DEC-0075. Neutral player insults and settled word choices (2026-09-06, updated 2026-12-11)

Rule: An insult aimed at the player takes no gender when a neutral wording is free. "scrib-sucking" is "chupascribs"; "Healer" is "sanador"; the Wood Elf slur is "elfitos del bosque"; "Oh, no" of dismay is "¡Ay, no!"; "often" is "a menudo". A topic id alone does not settle a linked line's wording: the line may use the better word or order, marked to the id with a `.top` row ("el mineral de ébano", "los tres buenos daedra"). MS_BadPets keeps its wording pending review against the English.

Why: a marker names its topic whatever the words around it.

Rejected: "enanos" for Wood Elves (the dwemer); the Mexican "seguido"; renaming "ébano" or "ébano en bruto" (owner declined; ids stay).

## DEC-0076. "desprenderse de", dropped links, speakerless lines (2026-09-06)

Rule: "to part with" a valued object is "desprenderse de". A line with no speaker-sex filter takes no gendered adjective about the speaker. A glossary item name stands even when a protected topic word must also appear ("Espada de hielo del monarca" beside "sable"). "entrar a" a place (Mexican tie-break); "report back to me" is "ven a informarme"; unarmed is "a mano limpia"; "depths" is "profundidades".

Why: women say speakerless lines too.

Rejected: "deshacerse de" (to get rid of); "vuelve a informarme" (inform me again); "a manos limpias"; "honduras" (reads as the country).

## DEC-0077. Line families, fillers over untouched twins, neutral vocatives (2026-09-07)

Rule: An English line repeated across a family of records is one Spanish line in every record. The filler rule (drop a sentence-initial "Oh,") beats the twins rule when the twins are untouched upstream. A vocative or adjective that genders the player is replaced when a neutral one is free: a priestess's "my child" is "criatura"; an item as subject ("Seguro que quedará a tu gusto") avoids the adjective. The oracle's "twilight wings" is "alas de penumbra" wherever it is quoted.

Why: an untouched twin has not been through the pass, so it carries no authority.

Rejected: "hijo mío"; the inherited "dejar que lo agreguemos" for the donation thanks.

## DEC-0078. Dead topics, mistranslation-born links, small formulas (2026-09-08)

Rule: A protected phrase that entered the Spanish only through an upstream mistranslation never outranks the English, even when the speaker answers the topic (outlanders is "forasteros", though it links "forastero"). "Let me know if you want to..." is "Avísame si quieres..."; "That's me." is "Ese soy yo." or "Esa soy yo." by the speaker; "Fair enough" accepting a refusal is "Está bien"; mourning "for a while" is "por un buen tiempo". "el museo" is lower case, "Museo de los Artefactos" keeps its capitals; "Pandilla del dardo negro" is lower case. "algún que otro" is peninsular: "uno que otro".

Why: keeping a mistranslated phrase costs invented content.

Rejected: "un buen rato" for mourning; capitalizing "el Museo".

## DEC-0086. Restore a dropped placeholder by a checked edit; Louis Beauchamp's voice (2026-09-08)

Rule: A dropped placeholder such as %PCName is restored by a separately checked direct edit, never by forcing the placeholder guard. Louis Beauchamp's lines keep his hesitations and false starts and say "barco volador", like his topic "mi barco volador". Everyone else says "aeronave" for airship, the quest included ("La aeronave de retazos"); a line whose English says "flying ship" keeps "barco volador" (term row `airship.vehicle`).

Why: forcing the guard would let any other dropped token through unseen. The stammer is Louis's character. Elsewhere one English word gets one Spanish word (the owner's decision).

Rejected:
- Taking his "barco volador" as the term for airship: it is his own phrase.

## DEC-0109. A line keeps what its English promises, not what its script does (2026-09-08)

Rule: A line says what its English states even where the script implements it differently: Brynjolfr's "twenty-four hours" stays, though BrynjolfrScript counts day changes. Add no claim the English does not make.

Why: the translation renders the author's text, not the engine's mechanism.

Rejected: rewording a promise to describe the script's timer or counter; keeping an upstream claim the English does not make (the "perfection" boast in Brynjolfr's refusals).

## DEC-0128. Bloodmoon quest phrases and filtered topics in the speaker test (2026-09-09)

Rule: A "smuggling ring" is "una red de contrabando". "atone" in the Skaal loyalty quest is "compensar", the verb of the topic "mucho que compensar". "Templo" names the Tribunal Temple and is not put into Imperial Cult prose; shrine services stay "servicios del santuario". "rumbo a", not "camino de"; a drunk's "spirits of the gods" is "licores"; "cursed with" is "padecer la maldición de"; a hedge stays hedged, an agentless passive agentless; Engar's twins say "¿qué quieres de mí?".

Why: "anillo de contrabando" linked Fargoth's ring topic.

Rejected:
- "anillo de contrabando".
- A term for "atone" or "shrine": it would flag every guild "Do you wish to atone?" and every shrine.
- "pero igual te hablo": Rioplatense "igual", and Mexican "te hablo" is a phone call.

## DEC-0129. A cell word names what the room is and paints no wrong topic (2026-09-09)

Rule: A cell's head noun renders what the room is, and must not hold a topic id that would link a wrong topic in every line naming it. "Fort Frostmoth, Imperial Cult Shrine" is "Fuerte Frostmoth, Santuario del Culto Imperial"; "General Quarters" is where people sleep ("Sadrith Mora, Aposentos Comunes Tel Naga", "Fuerte Frostmoth, Barracones"); the Hawkmoth Legion Garrison is "Ebonheart, Cuartel de la Legión Hawkmoth", while the verb phrase "tiene guarnición" is not the place and stays.

Why: lines that name a cell take its words, so a wrong word spreads to them.

Rejected:
- "Templo del Culto Imperial": a shrine is no temple, and "Templo" links the Tribunal Temple topic.
- "Cuarteles Generales": a false friend (headquarters).
- "Guarnición": it paints the topic "guar" in Briring's lines.

## DEC-0133. Quest titles, journal tense, sanctioned link drops (2026-09-09)

Rule: An English gerund or imperative quest title is a Spanish infinitive ("Recoger jalea de scrib"); "Hortator" is "Adalid" in titles too; tribe titles are the bare "Nerevarine Urshilaku"; the Imperial Cult alms titles keep "Misión". A quest name never carries a link, so a protect failure on a Name record never keeps a mistranslated title. Journal events take the preterite ("Maté a X"); the present perfect only for a current state. Links born of mistranslations or typos, common-word accidents and ids subsumed by a longer live topic may be dropped. "retribution" in BM_Retribution is the wergild the player collects, "compensación".

Why: OpenMW parses hypertext only in entry bodies, not in quest names.

Rejected: "Recolectando..."; "Nerevarine de los X"; "castigo" for the wergild.

## DEC-0135. The game opening speaks with one voice (2026-09-09)

Rule: The opening (Jiub, the prison-ship crew and guards, the census office, Sellus Gravius and the CharGen scripts) is plain and curt ("Levántate. Eso es. Estabas soñando. ¿Cómo te llamas?") and never genders the player ("¿Sí? ¿No entiendes algo?"). Its voiced lines are the reference for the Spanish audio. Tutorial messages use Latin American input words ("presiona", "haz clic", "gatillo", "palanca"). A Say subtitle keeps one sentence per English sentence. The "release fee" is money the player receives.

Why: every player hears it first; subtitle and audio must end together.

Rejected: "Aquí es donde te quieren" (reads as affection); "¿Sí, confundido?" (genders the player).

## DEC-0139. The Morrowind.ini strings: class quiz and level-up messages (2026-09-09)

Rule: Each quiz question is a present-tense scene in tú; each answer stands alone, a question where the English answer is one, a statement otherwise. The ini strings never gender the player: nouns, impersonals and common-gender words replace agreeing adjectives. Levels 5 and 9 share one text. "clawsnare" is "la trampa de un cazador"; "pitchfork" is "trinche", "Telepaths" "telépatas", "embarrassing" "vergonzoso", "but rather" "sino que", "bloody him" "lo harás sangrar", and "motivo de orgullo", not "timbre de honor".

Why: OpenMW shuffles the three answers (`apps/openmw/mwgui/charactercreation.cpp`).

Rejected: "tridente" (another tool); "las prisas" (peninsular); a new pun for level 13's mysteries and masteries (it would invent content); an adjective for level 17's "meaner" (the noun "en crueldad" stays ungendered).

## DEC-0141. "me agradeció que" and "me dio las gracias por" are both fine (2026-09-09)

Rule: "me agradeció que" and "me dio las gracias por" are both idiomatic for "thanked me for"; neither is swept toward the other.

Why: both are current Spanish.

Rejected: unifying the corpus on one of them.

## DEC-0143. The months, Frostfall and the first book rules (2026-09-09)

Rule: The twelve months are proper names capitalized as the sMonth GameSettings show them (Lucero del Alba ... Estrella Vespertina), in book names and datelines too; Frostfall is "Caída de la Escarcha". A book addressed to the player does not gender the player. A book name cut to fit its name field is written in full in the title line. Books with identical English get identical Spanish, and a gendered variant differs by gender alone. "tedious" is "pesado"; "al uso", "ni de lejos" and "las más de las veces" are peninsular; "welcome back" is "bien recibidos"; "la Isla Summerset" keeps its article.

Why: the game's date display capitalizes the months.

Rejected: "Deshielo" for Frostfall (a thaw, the opposite season). "penoso" for tedious (reads as embarrassing). "bienvenidos de vuelta".

## DEC-0144. Incantations, speech in narration, the sermon closing (2026-09-09)

Rule: An incantation's vocative epithet fronts its adjective ("¡TEMIDO LOBO, FUERA!"). In books a raya opens speech, at a paragraph's start or after narration ("Gyna suspiró: —Debes..."); straight double quotes are also right, and neither is swept to the other. Every sermon volume closes "El final de las palabras es ALMSIVI". "la Morag Tong" is feminine; "AETHER" is "ÉTER"; "gilled" is "branquias".

Rejected: "agallas" for gilled; quotes only after narration (a big sweep for no better Spanish).

## DEC-0145. The engine UI is not bound to the neutral LatAm target; the line is drawn by file location (2026-09-09)

Rule: Strings in `layers/core/assets/l10n/` take the forms common in Spanish software and game menus, peninsular ones included; `layers/core/plugins/` stays under GUIDELINES "Variety". "HUD" and "Shaders" stay English; VSync and Post Processing are translated. A shared label agrees with the shared string (`OMWEngine:VSyncAdaptive` is "Adaptativo", beside "Activo"/"Inactivo"). Renderings: `docs/evidence/145/20260909-l10n-term-table.md`.

Why: A graphics menu is not game prose.

Rejected:
- Exempting UI strings anywhere: GameSettings mix labels with prose, unmarked.
- Engine terms in `layers/core/terms/`: they would compete with Morrowind's in `just term`.
- A separate UI term collection: too much machinery.

## DEC-0147. What the engine UI files say (2026-09-09)

Rule: A GMST-mapped key copies its GameSetting's Spanish, Title Case included, except the placeholder (`{save}` for `%s`); other keys take sentence case but match a mapped sibling beside them ("Invertir Eje X"). OMWControls uses Morrowind's key-binding words, gives human labels to triggers not yet dehardcoded, and keeps `input.ACTIONS.<Name>` verbatim. The calendar uses Tamrielic months and weekdays. Windowed Fullscreen is "Ventana sin bordes". "N/D" and unit abbreviations stay. `sDifficulty`, `sEasy` and `sHard` are Morrowind-plugin GameSettings; the release ships the l10n tree.

Why: Flipping "Strings From ESM Files Have Priority" must change no word; without those three GameSettings, `esmfallbacks.lua` puts English over `es.yaml`.

Rejected: "Pantalla completa en ventana" (too long; nearness to "Borde de la ventana" is accepted); Sunday..Saturday (no GameSetting reaches them); dropping the Difficulty GameSettings for a pure-overlay plugin.

## DEC-0150. Topics an inverted mark blocks are reached by rewording (2026-09-09)

Rule: A topic right after "¿" or "¡" never links, so reword:
- the verb first;
- a lead-in ("¿Hablas de...?", "¿Te refieres a...?");
- a moved vocative;
- a reported clause.

A question-shaped id stays plain and takes a lead-in ("¿Y quién eres tú?"). A rewrite may not put another topic behind the mark. Two cases take a `link-keep.tsv` row instead: a homonym the English does not link, and a line whose own result script adds the topic.

Why: a blocked link can stall a quest.

Rejected:
- Punctuation tricks (no space after the mark, no mark, a zero-width character).
- Putting the mark in a question-shaped id (mid-sentence mentions stop linking).

## DEC-0152. Spell names: faithful first, one word per family (2026-09-10)

Rule: A spell name renders the English sense, with flavor in the wording (coinages per DEC-0031). Each English family word takes one Spanish word on every member: Wild "desatado/a", Assured the bare family name, Masterful "magistral", Surpassing "insuperable", Dire "horrendo", Great and Greater "mayor" after the head, Grace "Gracia de X" against Blessing "Bendición", -bloom "Brote de X", Burden "Sobrecarga". Resist names drop the article ("Resistir fuego"); "Resist Corpus Disease" keeps "corpus". Race words are adjectives ("Fuerza orca"); a birthsign power follows its birthsign. Two vanilla data bugs stay apart from their twins: "hand of azura" is "Mano de Azura", and the sureflight "Surpassing Sunlight" is "Tiro firme insuperable". Leading articles ("El beso de Vivec") are house style.

Rejected: a real-world diagnosis for a game disease ("Malaria", "Fiebres").

## DEC-0154. Creature names: sense from the corpus, ladders from the spells (2026-09-10)

Rule: A creature name takes its sense from what the game says of it (Game Rat is "Rata de pelea"). Ladders follow the spell families (DEC-0152): Greater "mayor" after the head, Dire "horrendo". The Ancestor family takes the adjective "ancestral". "-lord" is "Señor" before the species ("Señor dremora"); a personal Lord title stays. One machine has one Spanish name in either English order (Spider Centurion and Centurion Spider, "Centurión araña"). Coinages follow DEC-0031 ("Grahl guardaluz"); register follows the English ("Netch vaca", "Netch toro"). Forms are the `.creature` terms.

Rejected: "Gran fantasma del ancestro" (breaks the family and the ladder).
Rejected: "plagado" (not an adjective in this corpus).

## DEC-0155. NPC labels, bynames and epithets (2026-09-10)

Rule: A generic NPC label is sentence case, head noun first, gendered by the record's female flag ("Profeta soñadora", "Jefa de contrabandistas"). A Nord, Skaal or Argonian byname is translated by sense, hyphenated where the English is, each content word capitalized ("Nelix Aliento-de-Mosca"). A one-word English byname takes no hyphens ("Yrgjol Puño de Acero"), and one real Spanish word beats any compound ("Rompeolas", "Trotamundos"); this one-word clause is the owner's. A gang nickname follows the personal name ("Adren Dardo Negro"); a personal epithet keeps its capitals and a lower-case article ("Bronrod el Rugiente"). A misspelt given name returns to the English ("Broder Garil"). Each label is a `.npc` term.

Rejected: English word order ("Dardo Negro Adren"). A capital article ("Bronrod El Rugiente"). Abbreviating to fit ("Herm. Oscura").

## DEC-0156. Item names: sense from the record, families from the spells (2026-09-10)

Rule: A unique item's name takes its sense from the record: enchantment, mesh, script and dialogue (Sunder "Quebrantador"; Fork of Horripilation is a table fork, "Tenedor"). Rung and enchantment words follow the spell families (DEC-0152): Wild "desatado/a", Cruel "cruel", Wounds "de heridas". Flame weapons say "de llamas" on every rung, Fire "de fuego"; the spell Flamebolt "Llamarada" and its rings are another family. Family words hold across slots: Demon "demoniaco", Devil "diabólico", Ancient "antiguo/a", Horny Fist "puño córneo"; the devotional Maran, Merisan and Stendarran are lower case. Each robe family takes one coined word ("Túnica tragafuegos"). Forms are the item terms.

Rejected: "Divisor" for Sunder (the arithmetic word).
Rejected: "de fuego" on every Flame rung (erases the Flame/Fire split).

## DEC-0157. Book titles: sense from the book, one shape per kind; Oblivion is Oblivion (2026-09-10, amended 2026-12-11)

Rule: A title takes its sense from the book. A series mirrors its English numbering (owner): a bare numeral stays bare, a comma only where the English has one; v, v. or Vol. is ", vol. N", Volume ", volumen N", another word lower case after a comma (", parte N"). Each series and document kind keeps one shape ("Nota de X"); a Spell scroll takes its spell's name. Titles take sentence case or the English's lower case. Only a title over its width budget (DEC-0025) shortens, in order: "vol."/"cap.", no article, no comma, "Pergamino: X", one abbreviated word, no "de" before the owner. Oblivion the plane is "Oblivion"; the mental state, "inconsciencia".

Rejected: ", vol." on every series, or for "Volume" within budget; "la Inconsciencia"; coined non-words ("Contrasol").

## DEC-0158. The 36 Lessons speak in one voice; archaic address in other kept records (2026-09-10)

Rule: In the 36 Lessons a group addressed takes vosotros; a god or lord addressed by an inferior, the reverential vos; a superior or equal, tú. "thou" alone is no reason for vos. Outside the Lessons a kept record's archaic vos stays, and the faithful address the gods in the plural ("protegednos"). The series keeps one word per image ("Rostro de Agua", "el simulacro", "tablilla", "andahuesos", "Esquina de Dagon", "me refiero a"); a sermon repeating another's English takes its wording. Edit sermons by hand only.

Rejected:
- Vos between peers (Vivec and Ayem).
- Tú for sermon 26's insolent wizard: period drama pairs insolence with vos.
- Tú for the archaic vos of other kept books.
- "concesiones" for the cosmological "compromiso".

## DEC-0159. Every name change is a term; common words are named here (2026-09-10)

Rule: A renamed name gets a term giving the reason. Its retired form goes in `rejected`, prose quoting it is swept, and a topic named after it is renamed with `tools/edit/rename_topic.py`. A `.legacy` term changes like any other. No two terms own one English form, and match forms never catch a kept name. Lint matches a term's English as a whole word and excuses no core name, so these common words, which it would match inside names, get no term: Star and Herd (personal names, kept English), Reflect "Reflejo", Wither "Marchitez", Woe "Aflicción", Tower Key "Llave de la Torre", Duke's Guard "Guardia del duque".

Rejected: a second term beside a `.legacy` one (ambiguous matches); retiring `.legacy` ids (exceptions reference them); core name exceptions for common words (the store forbids them).

## DEC-0173. Spanish dialogue links exactly the topics its English links (2026-09-10)

Rule: A dialogue line links in Spanish exactly the topics its English links. Each missing or extra link is accepted per line, with its reason, in `layers/core/links.tsv`: an English accident (a common word in another sense), an inflection no Spanish line can carry, or a link to the concept the line is about. A `*` row is only for a Spanish id narrowed on purpose (`docs/links.md`). Trade "business" is "negocio" and does not link Tribunal's "asuntos".

Why: A link teaches its topic.

Rejected: A per-topic wildcard for the big accidents: a row per line is exact, and a rewritten line drops out as stale.

## DEC-0176. One Spanish topic per English topic across the masters (2026-09-10)

Rule: Each English topic has one Spanish topic, holding every master's infos. A Spanish info keeps its English id and its English prev/next ids; a journal `Name` is overridden the same way. A duplicate that is untranslated, or that nothing teaches, folds into its partner. A split stays only when each topic is reachable and no NPC answers both: Tribunal's "asuntos" (Dovor Oren) beside "negocio", Bloodmoon's "reclutar guardias" beside "contratar guardias".

Why: a DELETED English id erases every master's infos under it, and an empty prev_id puts an info first.

Rejected:
- Merging a reachable split for one name.
- An AddTopic, or a link written into a line, to rescue a split.
- Renaming a mangled journal id without restoring its info id (adds a second Name).

## DEC-0178. A Spanish line overrides its master's info by reusing its id (2026-09-11)

Rule: A Spanish record translating a master info carries the English info id, so it overrides that line; a new id makes the player get it twice, once in English. A live twin beside a DELETED stub of the master id is a plugin's correction and keeps its ids. A Voice grunt keeps its onomatopoeia and translates its stage direction.

Why: OpenMW merges infos by id. `just dupes` gates both shapes.

Rejected: exception rows for duplicates (a duplicate is a bug); keeping invented ids and translating only what the pairing missed.

## DEC-0184. GameSetting string values take sentence case (2026-09-11)

Rule: GameSetting interface labels follow the names rule: only a sentence's first word and proper nouns keep their capital. Recasing never rewords. Two families keep their case (the `gmst` rows of `layers/core/tables/case-exceptions.tsv`): the `sKeyName_` key caps, and `sStartCellError`, which quotes the start cell's shown name. `sStartCell` and `sDefaultCellname` are cell names (DEC-0634); "Tierra salvaje", the default's shown name, is a common noun phrase.

Rejected: rewording a label while recasing it (each wording is its own call); recasing a topic id that quotes a label (a `rename_topic.py` decision).

## DEC-0185. Topic ids take sentence case (2026-09-11)

Rule: A topic id takes sentence case, keeping the English id's own first capital ("pociones de restaurar salud", "Intervención divina", "Último enano vivo"); an id naming an item takes the item's name ("Lanza de la amarga piedad"). Every rename, case-only included, goes through `tools/edit/rename_topic.py`.

Why: ids in Title Case or without accents split from the prose that links them.

Rejected: recasing topic ids by hand.

## DEC-0186. Willpower, major and minor skills, wise women (2026-09-11)

Rule: Willpower is "Fuerza de voluntad"; Major and Minor Skills are "Habilidades mayores" and "Habilidades menores" on every label and slot message. "mujer sabia" follows the English's case line by line (DEC-0063); the two Class records stay "Mujer sabia", sentence-case class names.

Rejected: "primarias/secundarias" (upstream's wording, not a decision); a one-word attribute for Willpower (nothing natural exists); "Fuerza voluntad".

## DEC-0187. A cell keeps a bare proper noun and takes title case (2026-09-11)

Rule: A cell keeps a bare proper noun (a Nordic barrow, a Dunmer ruin, a settlement) in Spanish and translates a generic head noun ("Solstheim, Túmulo Bloodskal"). Cell names are title case; "de(l) + title-holder" keeps its capital ("Vivec, Oficinas del Canónigo").

Why: A cell name is a title on the door and the map.

Rejected:
- "Vivec, Oficinas del canónigo" to match the prose.
- Recasing prose to the cell's capitals where the English prose is plural and lower case ("las oficinas del Censo e Impuestos"): the Spanish follows its original.

## DEC-0188. A list line in an invoice, contract or recipe is not a heading (2026-09-11)

Rule: In an invoice, contract or recipe, a list line's item part follows the item record's name verbatim, and the rest of the line is sentence case.

Why: The line names a record, then runs on as prose.

Rejected: Heading case for the whole line.

## DEC-0189. "kill" is matar; asesinato is for murder (2026-09-11)

Rule: "murder" and "assassin*" are asesinato, asesinar, asesino. A plain "kill", "slay" or "slain" is "matar"; "dar muerte" in the formal register (councilors, priests, writ journals); "murió" or "muerto a manos de" where the English is passive. A Morag Tong writ killing is an execution, never asesinato. A plainly criminal murder (the Vivec seven victims, the Black Dart Gang, Nerevar, Sotha Sil, Llethan) keeps asesinato, and "asesino" renders "killer" when the speaker condemns the killing.

Why: The game's law turns on kill versus murder.

Rejected: "matar" for every "kill". Renaming the topic ids "Drerel fue asesinado", "asesinado por los de tu clase" and "alguien asesinado"; the lines that link them keep the word.

## DEC-0192. Dunmeris words stay verbatim; in-world words take no markers (2026-09-11)

Rule: Dunmeris vocabulary such as "n'wah" and "s'wit" stays verbatim, lower case mid-sentence. In-world vocabulary carries no italics, asterisks or quotes. The slur "fetcher" is `fetcher.slur`, "recadero".

Why: An untranslated in-world word reads as exotic; asterisks show in the UI, and the voice synthesis speaks them.

Rejected: translating "s'wit" (it scattered into five Spanish insults).

## DEC-0194. Onomatopoeia is Spanish; "deber de" is supposition (2026-09-11)

Rule: A subtitle that writes a sound takes a Spanish onomatopoeia: laughter "ja", a hiss "fsss" or "sssss", the sneeze "¡Ah... ah... AH... ACHÍS!" in every twin, contempt "¡Bah!", assent "Ajá.", pain "¡Ay!"; carried-over grunts ("¡Ungh!", "¡Umph!") stay. "deber de" marks supposition, plain "deber" obligation.

Why: An English sound spelling misreads in Spanish ("Ha" with a silent h).

Rejected:
- "¡Grrr!" for a Khajiit growl; the settled form is "Grrrr".
- "Venga" for "Come on then", which is peninsular; "Vamos".

## DEC-0200. The plugins carry every base-game record in its last expansion shape (2026-09-11)

Rule: An overridden record is the last-loaded master's version plus the translation. A non-text field that matches an earlier master is a revert; the drift check fails it. Never touch compiled bytecode. The Bloodmoon and Tribunal fill-in GameSettings keep their engine values (`sMagicCreature01-03ID` and `sMagicFabricantID` hold creature ids); their effect names follow the "Invocar"/"Llamar" style ("Llamar al lobo", "Invocar fabricado").

Why: An ESP loads after every ESM, so an older copy undoes expansion patches. OpenMW compiles scripts from source.

Rejected: dropping the reverted records (most carry a Spanish name); recompiling bytecode by hand; "correcting" Tribunal's duplicate `PCRaiseRank` in `treboniusScript` (vanilla runs it).

## DEC-0202. Which plugin overrides a record; journal ids and titles (2026-09-11)

Rule: Only the Morrowind plugin overrides a Morrowind.esm-only record; it also keeps the expansion-only String GameSettings. A live journal or info id never changes. Quest titles sit on the vanilla-id Name record in both expansion plugins. Records byte-identical to their last English master stay until coverage is settled (STATUS "No-op records"), except DEC-0634's and the number GameSettings: no core plugin holds a Float or Integer one (owner).

Why: A second copy translates nothing and drifts. Saves find a journal entry by its id. `just coverage` reads a deleted copy as untranslated. A number-setting copy undoes any mod above core that tunes it.

Rejected: titles in the Bloodmoon plugin only (a Tribunal-only install loses them).
`coverage.py` passing master-identical records (misses an absent untranslated name).
A reviewed-identical list.

## DEC-0205. The last master is the source on the text side too (2026-09-11)

Rule: When a later master rewrites a text we translated, the rewrite is the source; when it blanks a name, ours is blank too. Exception: the two loading messages Bloodmoon collapses to "Loading Area" keep "Cargando interior" and "Cargando exterior", since OpenMW never reads them.

Why: A player with the expansions sees only the last master's text.

Rejected: keeping a fuller older text that describes an effect wrongly (DetectAnimal). Keeping a blanked name as a courtesy tooltip.

## DEC-0208. The journal flags that differ from vanilla are deliberate (2026-09-11)

Rule: The quest flags that differ from vanilla stay: they close a decline branch Bethesda left open or reopen it with Restart (EB_Bone, EB_Invisible, EB_Unrequited, HH_EggMine, MV_BountyHunter), drop a redundant title (HR_Shurinbaal), or add the title VA_VampChild lacked. A1_6_AddhiranirrInformant 45 and 60 carry Bloodmoon.esm's Finished flag in every plugin, the Tribunal one included. Quests with no title or two titles are vanilla's and stay. Never add a second journal entry at an index that already has one.

Why: The engine resolves an index to its first entry, so a second never fires (references/openmw apps/openmw/mwdialogue/journalentry.cpp#JournalEntry::idFromIndex).

Rejected: reverting every flag to vanilla (most are real fixes).
Rejected: a duplicate entry for save compatibility (it never fired, so no save names it).

## DEC-0209. "honor" is honrar; glorificar only for glorify (2026-09-11)

Rule: Where the English says honor, honors or honored, the Spanish says honrar. "glorificar" renders only glorify, exalt or glory. "unmourned" is "no llorada".

Why: glorificar is to give glory to a god; in "He honors blood of the tribe unmourned" it inverts the sixth trial.

Rejected: keeping "glorificar" for honor to match neighbouring lines.

## DEC-0214. A prose divergence from a term closes one way (2026-09-11)

Rule: A prose divergence from a term closes one way, chosen on the English: take the term's form; add a scoped exception for another sense or for prose spelling out a width-shortened name (it may keep a preposition the name drops); or, when only number differs, add the plural to the term. An exception's reason must describe its line; one that does not may hide a second rendering, which takes the term's form.

Why: lint gates divergences at zero.

Rejected: one exception per plural.
Rejected: cutting prose to a width-shortened name.
Rejected: contracting a phrase to a name that drops a topic link ("el cohesor de los dwemer").
Rejected: widening an exception to give one title a second name ("gran maestro").
Rejected: a wrong word with a corrected reason.

## DEC-0217. Thousands follow the RAE rule, with a plain space (2026-09-23)

Rule: Up to four digits take no separator ("1000 septims"); five or more are grouped in threes with a plain space ("30 000 de oro"). Years and era dates ("3E 427"), ids, colour codes and script code never change.

Why: The point and the comma each mislead half of Latin America.

Rejected:
- The point ("30.000") and the comma ("30,000").
- U+00A0, the RAE's no-break space: OpenMW's bitmap-font loader cannot draw it in the Morrowind fonts (`components/fontloader/fontloader.cpp`).

## DEC-0219. Rank greetings use the Faction record's rank (2026-09-23)

Rule: A greeting names the speaker's rank as the Faction record has it, lower case except at a sentence start. The Morag Tong is feminine ("la Morag Tong"); its thralls are "esclavo", "esclavo blanco" and "esclavo ciego". Redoran's House Father, Brother and Cousin are "Padre/Hermano/Primo de la Casa Redoran", as every other Redoran rank greeting names the House (owner).

Why: The rank in a greeting must match the faction's.

Rejected:
- "Siervo" or another word for the thralls: the faction has no such rank.
- "de la Casa de Redoran": its reason, a topic link, ended with DEC-0720.

## DEC-0220. Devil is "diabólico", Fiend "maligno" (2026-09-23)

Rule: In item names and the prose that cites them, Devil is "diabólico", Fiend "maligno" and Demon "demoniaco"; the families never cross. The quest topic for Anareren's blade and its lines say "Tanto diabólico de Anareren", the English topic's spelling (the weapon devil_tanto_tgamg keeps its record's "Anarenen"). The generic "devil tanto" is "Tanto diabólico", "fiend tanto" "Tanto maligno". Owner's call.

Why: "Tanto maligno" is already the Fiend Tanto.

Rejected:
- "Tanto maligno de Anareren": the Fiend word on a Devil weapon.

## DEC-0221. The Enchant skill is "Encantamiento" (2026-09-23)

Rule: The skill (`sSkillEnchant`) is "Encantamiento", and prose that names the skill follows. The Enchanting menu title (`sEnchanting`) stays "Encantar". Two exceptions keep the verb: where "encantar" links the topic `encantar` (the skill lists in "Requisitos" and "disciplinas de mago"), and the "tu habilidad de encantar" lines.

Why: Every other skill name is a noun. In the exceptions the noun would add or break a topic link.

Rejected: changing the spells to "encantar" ("Fortalecer hab. encantar").

## DEC-0222. Rally is "Envalentonar" (2026-09-23)

Rule: The Rally effects are "Envalentonar criatura", "Envalentonar humanoide" and "Envalentonar bestia" in the GameSettings, spells and prose that list them; the spell "Rallying Touch" is "Toque envalentonador". Owner's call.

Why: Rally lowers the target's flee rating, the opposite of Calm.

Rejected:
- "Tranquilizar": Calm's sense, for the opposite effect.
- "Enardecer": too close to Frenzy's "Enfurecer".

## DEC-0224. Rogue Telvanni are "Telvanni renegados"; a topic takes its prose's settled form (2026-09-23)

Rule: "Rogue Telvanni", the chartless settlements, is "Telvanni renegados" in topic and prose; a real rogue ("the most subtle rogue") stays "pícaro". A topic that reached its prose only under a different name takes the prose's settled form, renamed through `tools/edit/rename_topic.py`.

Why: "pícaro" reads as a trickster or the Rogue class; "renegado" is the project's word for this sense.

Rejected: "pícaros Telvanni".

## DEC-0233. Every arch- title takes "archi-" (2026-09-23)

Rule: An English "arch-" title takes "archi-" or Spanish's historical fused form: archicanónigo, archimaestro (the Redoran rank "Archimaestro"), archiordenanza, arcipreste, arzobispo, archimago, Archimagíster (plural "archimagísteres"). They are lower case in running prose ("el archicanónigo Saryoni") and take no "señor". "supremo" renders only an English supreme, chief or High ("dios supremo", "gran consejero supremo" for Lord High Councilor). "Buoyant Armiger" keeps the corpus form "Boyantes Armiger".

Why: One English family keeps one Spanish shape.

Rejected: "supremo" for arch- (it reads "most exalted"). "maestro supremo" for the Redoran Archmaster alone. "arzo-" coinages ("arzocanónigo"): a fossil left only in arzobispo.

## DEC-0235. A Spanish-only stray link is reworded only where it paints (2026-09-23)

Rule: Reword a prefix link the English lacks ("Mara" in "maravilloso", "guar" in "guarnición") only when a real NPC can both say the line and answer the topic: test its race, class, faction, sex and cell against the filters of the line and of every response. Use a natural synonym ("magnífico", "tropas", "Mantén la distancia"). Protected names and lines whose English links the same id as a prefix ("Maran", "guars") stay.

Why: Where a stray never paints, the stray word is the right word.

Rejected:
- Renaming "Mara" or "guar" (they are the English names).
- Keep rows for prefix strays (`topic-graph` does not see them).

## DEC-0236. A cell id keeps the English prefix coverage (2026-09-23)

Rule: When an English dialogue cell filter, GetPCCell or ShowMap literal covers a cell by prefix, the Spanish id starts with that prefix in Spanish, then ", <Parte>" ("Vivec, Hlaalu, Tesorería", "Caldera, Mina", "Cueva Koal, Entrada"). A sub-room follows its parent; an English colon stays a colon, siblings alike ("Mournhold, Templo: Sótano", "Mournhold, Palacio Real: Salón del Trono"). A Vivec interior whose English starts with no canton keeps its name; Dwemer ruin exteriors read "<Nombre>, Ruinas".

Why: A family of rooms reads as one place on the map and in prose.

Rejected:
- "Vivec, Hlaalu Tesorería": not Spanish word order.
- A second ShowMap line for "Ruinas de Nchuleft": its map label would differ from its siblings.

## DEC-0244. A god's epithet in apposition is lower case; a byname keeps its capitals (2026-09-23)

Rule: An epithet in descriptive apposition is lower case ("Julianos, dios de la sabiduría y la lógica", "diosa del amor", "Mehrunes Dagon, príncipe del desastre"). A byname that stands for the name keeps its capitals ("la Señora de la Misericordia", "el Poeta-Guerrero", "el llamado Príncipe de las Conspiraciones", "Almalexia la Guardiana"). `layers/core/tables/proper-nouns.tsv` lists bynames only.

Why: The RAE Ortografía (4.2.4) capitalizes an epithet only when it stands for the name.

Rejected:
- English title case in every epithet: a calque.
- Lower case for bynames too.

## DEC-0250. A magic school in prose is lower case (2026-09-23)

Rule: A magic school named in running text is lower case ("la escuela de alteración", "un maestro de la ilusión"). It keeps the capital as a lone label (the skill list, menus, the MagicEffect school names, GMSTs) and at a sentence start.

Why: it names a discipline, and the Ortografía writes branches of knowledge in lower case.

Rejected:
- "Escuela de Alteración": the schools are not institutions, and it clashes with the spell topics ("hechizos de alteración").
- "escuela de Alteración": the Ortografía does not back it.
- "Escuela de alteración": Spanish does not half-capitalize names.

## DEC-0253. "Bendita" is Almalexia's devotional title (2026-09-23)

Rule: "Bendita" before Almalexia is capitalized as her title. Running prose gives it the article ("la voz de la Bendita Almalexia"); a list item or a title drops it ("Bendita Almalexia la Guardiana, San Nerevar el Capitán...", "Homilías de Bendita Almalexia").

Why: Spanish writes a devotional title with a capital and the article ("la Santísima Virgen").

Rejected:
- No article anywhere, like "San" and "Lord": "Bendita Almalexia la Guardiana es..." at a sentence start reads as "Blessed be Almalexia".
- "la bendita Almalexia": a plain adjective that loses the title.

## DEC-0258. Twin copies of a drifting line take one wording (2026-09-23)

Rule: Every copy of one speaker's line with the same English takes one Spanish, chosen against the English, the terms and the topic ids each copy must keep. A copy that must differ (an item word a reused info gets wrong, a topic id only one plugin has) gets a `twins-keep.tsv` row with the reason.

Why: a player who meets the line twice sees the drift.

Rejected: choosing by majority, which has no authority; forcing one wording on copies whose English needs different words.

## DEC-0264. The prophecy's trials are lower case (2026-09-23)

Rule: An ordinal trial of the prophecy is a numbered step and lower case: "la primera prueba", "la cuarta prueba", "las siete pruebas". The prophecy's own name keeps its capitals ("las Siete Visiones"). Topic ids stay as they are, since links ignore case.

Why: Spanish writes a numbered series in lower case ("el séptimo sello", "la quinta plaga").

Rejected: "la Cuarta Prueba": it follows the English majority.

## DEC-0265. Unmarked wording for the player when a line is rewritten anyway (2026-09-23)

Rule: (1) When a line is rewritten for another reason, prefer a wording that leaves the player's gender unmarked ("Eres de fuera", "Te damos la bienvenida") if it reads as naturally and keeps every topic id. Otherwise a line that cannot be split by player sex (DEC-0388(7)) takes the masculine. No pass seeks such lines out, and earlier unmarked wordings stand.

Why: an unmarked wording serves both sexes, but forcing one costs naturalness.

Rejected: putting the unmarked rewordings back to the masculine. A pass rewording lines to avoid gender: it cannot cover every line, and some come out stiffer.

## DEC-0268. "pinta" for appearance is rewritten; "tipos de mala pinta" stays (2026-09-23)

Rule: "pinta" meaning looks ("tener buena/mala pinta", "qué pinta") is rewritten line by line as "te ves", "se ve", "aspecto", "cara de" or a like wording the English supports. "tipos de mala pinta" and its forms stay, and so does "pinta" for a horse's coat. A `variety-lexicon.tsv` row flags the appearance sense.

Why: a Mexican reader hears Spain in the appearance sense; "tipos de mala pinta" is common across Latin America.

Rejected:
- Rewriting "tipos de mala pinta" too ("tipos sospechosos", "con mala facha").
- Leaving every use.

## DEC-0274. A line that describes its speaker is split into Male and Female copies (2026-09-24)

Rule: A line with no speaker-sex filter, whose words describe the speaker ("Soy herrero") and which women say, becomes two infos: the original filtered Male, and right after it a Spanish-only Female copy, otherwise filtered the same, changing only the words about the speaker. Both keep every topic id; where the feminine would drop one, the Female copy is reworded (DEC-0277). A pair that `gender_only` does not read as agreement ("este"/"esta") gets a `twins-sex-words.tsv` row.

Why: owner's decision: a masculine label on a woman reads as an error.

Rejected:
- Wording without gender ("Pertenezco al clero..."): roundabout; some classes have no neutral form.
- A generic masculine label, or a mix.
- Leaving a line unsplit because its feminine drops a topic id or its link is nearly unreachable.

## DEC-0277. Wording of the Female copies of a speaker-sex split (2026-09-24)

Rule: A Female copy changes only the words about the speaker; words about the player (DEC-0388) and generic ones ("un buen bardo") stay. A class noun takes its regular feminine (herrera, caballera, barda, sacerdotisa); the Clothier is "costurera", the Merchant "una mercader", the Boyante Armiger epicene, the Redoran noble "caballera y campeona del clan". Where the feminine would drop a topic id, the copy is reworded so the id names the trade, not the speaker; each such pair is a `twins-sex-words.tsv` row.

Why: the regular feminines read naturally in context.

Rejected: "ropera" (a wardrobe); "mercadera" (rare); "dama caballero" (archaic, a title); "guardiana" for the priestess (links "guardia"); "yo misma hago de armero" (masculine for her); "el trabajo de armero lo hago yo misma" ("trabajo" links the topic "work").

## DEC-0283. 2920 datelines read as Spanish dates (2026-09-24)

Rule: A dateline in the 2920 series reads as a Spanish date, "10 de Caída de la Escarcha, 2920", and every volume keeps the series line "2920, El último año de la Primera Era".

Why: Spanish puts the day before the month, with "de".

Rejected: "Día 10 de Caída de la Escarcha": not how Spanish writes a date.

## DEC-0290. "dinastía" and "familia" before a dynastic name are lower case (2026-09-24)

Rule: "dinastía" and "familia" are common nouns and lower case before a dynastic name, with an adjective or alone: "la dinastía Septim", "la familia Lariat", "la dinastía coloviana", "la familia real". A proper name keeps its capitals ("el Imperio Septim").

Why: Spanish writes "la dinastía Tudor".

Rejected:
- "la Dinastía Septim": a calque of English title case.
- Leaving it to each book: one volume had both forms.

## DEC-0291. The Brief History series and the Tel Fyr beings (2026-09-24)

Rule: A Spanish title drops the English article: "Breve historia del Imperio" on name and title lines and in dialogue that cites it. The next line reads "Primera parte" .. "Cuarta parte"; prose says "tomo" for Volume. "the Sage X" is "el sabio X"; "Golden Age" is "la Edad Dorada"; "Summurset Isle" is "Isla Summerset". Wrathmen, Bonemen and Mistmen are "hombres de ira / de hueso / de bruma", lower case as ranks of beings. "the Changed Ones" is "los Transmutados". "Boat Ack" stays verbatim.

Why: the article is a calque; nothing in the game explains "Ack".

Rejected: "Una breve historia del Imperio"; "volumen N" on the title line; "los Furias" (masculine article, drops "men"); "Esqueletos" for Bonemen; "los Transformados"; "Acuse de Recibo de Barca".

## DEC-0293. Forms the House of Troubles run fixed for the books (2026-09-24)

Rule: bk_HouseOfTroubles_c and _o carry one text, with the impersonal "se le / se les" of DEC-0047. Across the books: Tsaesci's "Snake Palace" is "Palacio de la Serpiente" and Tang Mo "Mil Islas de los Monos"; "Mount Dagoth-Ur" is "Monte Dagoth-Ur", "Mount of Dagoth-Ur" "el Monte de Dagoth-Ur"; Guildmagister is "magíster del Gremio", Palatinus "el palatino"; "alto señor artesano"; Nocturnal is "la Señora de la Noche", "mistress" "señora"; "Associate Scribe" is "escriba asociado".

Why: a rank word stays one word across the corpus (associate.legacy).

Rejected:
- the _o text: it uses "se los" as impersonal.
- "escriba adjunto": a second word for the rank, and a term exception.

## DEC-0294. A title line that is another heading; named artifacts; the Hunt (2026-09-24)

Rule: When a book's English title line is a different heading from its English name, the Spanish title line follows that heading ("Artefactos tamriélicos" in bk_Yagrum's_Book); "the title line repeats the name" is for a line that drifted in translation. A named artifact with no record keeps the English capitals ("Anillo de los Antepasados", "Amuleto de los Reyes"). Hircine's Hunt is "la Caza", "la Caza Salvaje" ("Cazas Salvajes"), "la Piel del salvador"; the ritual roles keep capitals (Cazador, Liebre, Presa Inocente), and "el maestro de la Caza" is an office.

Why: the English capitalizes a named ring.

Rejected: "anillo de los antepasados". "Sabiduría tamriélica" as Yagrum's title line: its heading does not say it.

## DEC-0295. An English capital on a common noun is not copied: "nuestro arte" (2026-09-24)

Rule: An English capital on a common noun is not copied: the necromancer's Art is "las artes de la nigromancia", "nuestro arte", "nuestras artes". Where the lower case would read as the fine arts, the wording carries the sense ("el estudio de nuestro arte" for "the study of the Art").

Why: the capital is an English typographic habit.

Rejected:
- "Arte"/"Artes" with the capital.
- "las Artes de la nigromancia": two cases in one phrase.

## DEC-0296. Recipes, the Stranger verses, the guild charters (2026-09-24)

Rule: "nigromantes" is lower case, a member noun. An item line in a recipe takes the item's record name verbatim; the running prose stays lower case. "Copa del Tránsito"; "frasco" for flask. A book quoting the Stranger prophecy repeats Nibani Maesa's reviewed lines word for word, with the subjunctive after a future "cuando" ("Cuando la tierra se quiebre"). The guild charters read "Ley de Gremios", "coliseos" for the arenas, "el potentado Versidue-Shaie", and title lines "Estatutos imperiales del Gremio de X". bk_a2_1_sevenvisions is "Las Siete Visiones".

Why: one prophecy takes one text; the project's arena is "Coliseo".

Rejected: ingredient names lower case mid-line; "Estatuto de Gremios" (clashes with "Estatutos"); "las arenas" (reads as sand); the book's own fuller rendering of the verses.

## DEC-0297. Lore names with no term row: cenagal, Nocturna, Puerto-Helado, Ebonheart (2026-09-24)

Rule: A scathe is an ashmire and takes its noun, "cenagal": "los Grandes Cenagales" in bk_guide_to_vvardenfell, "el cenagal" beside "cenagal de cenizas" in bk_poisonsong6. Nocturnal is "Nocturna" and Coldharbour "Puerto-Helado" in every record; Azura's realm Moonshadow is "Sombra de la Luna" (the spell stays "Sombra lunar"). Ebonheart is the city's one Spanish name, as its topic id and cell prefix.

Why: bk_poisonsong6 defines the scathe as an ashmire; Ebonheart must match its topic id and cells.

Rejected:
- "las Grandes Brasas": embers, a heat the English lacks.
- "ciénaga" for the scathe: two nouns for one thing.
- "Nocturnal" left in English in a book.
- "Ciudad de Ébano": an upstream leftover no term defines.

## DEC-0298. The city guides are one series (2026-09-24)

Rule: The guides share headings and terms: "Servicios", "Figuras notables", "Transporte" ("Viajes y transporte" for "Travel and Transportation"), "sede de distrito", "puerto de zancador de ciénagas", "por un módico precio", "Puerta Sur", "Puerta Oeste". Where the Vvardenfell guide repeats a city guide's English it repeats its Spanish. A book says "Cuartel Extranjero"; the dialogue twins keep "Cantón Extranjero", bound by their links. The University of Gwylim Press is "la Editorial de la Universidad de Gwylim". Hetman Abelmawia is "Cacique Abelmawia", as the NPC and topic.

Why: a book carries no links to bind it.

Rejected: "Personajes destacados". "sede del distrito de la Casa X" (reads as the House's district). "Cantón Extranjero" in a book (no such place). "hogar del Consejo Telvanni" (a calque). "Universidad de Gwylim Press" (half-translated).

## DEC-0299. The deed formula, "muthsera", the licences (2026-09-24)

Rule: A deed opens "Por la gracia de los ALMSIVI, señores y soberanos de todo", then "Sepan todos los dunmer por la presente que"; seals read "Sello del comprador", "Sello del vendedor". A licence repeats the other licence's Spanish where the English repeats it. "muthsera" is lower case before a name and as a mid-sentence vocative; a signature line or sentence start keeps the capital. A category line that is no item record takes sentence case, and "Artefactos d." keeps the coy abbreviation. "abad de Holamayan" is lower case; "wraith" is "aparición"; Crassius Curio's "dumpling" is "mi bomboncito".

Why: an English capital on a title word is not copied (DEC-0290).

Rejected: "Señores y Soberanos de Todo"; "Gobernadores"; "Firma" for Seal; "por el presente documento"; "Muthsera" mid-sentence; expanding "D." to "dwemer".

## DEC-0300. Every topic the English makes learnable stays learnable (2026-09-24, updated 2026-12-11)

Rule: A topic the English teaches through a spoken line is taught in Spanish through that same line, by a marker on the word the line says: the id, or a form a `.top` row maps to it. Every AddTopic names a live Spanish topic.

Why: the player learns a topic only from an AddTopic or from a linked line spoken by an NPC who answers it.

Rejected:
- An AddTopic for a topic the English teaches through a line.
- The id only in the topic's own response: it teaches nothing.
- A keep row for a lost topic.
- Renaming an id to the line's number and gender: old saves lose it (DEC-0727).
- Forcing the literal id into a line that can carry the link naturally.

## DEC-0302. One letter writer, one formula; "Estimado señor:" (2026-09-28)

Rule: A writer who repeats an English formula across books repeats one Spanish formula: both Irgola letters close "Atentamente, / Irgola el prestamista". "Dear Sir," is "Estimado señor:". Notes that share a coinage share its Spanish: Bashuk and Bugrol both write "jefes de ciudad" for "townbosses".

Why: the colon is the usual Spanish business salutation.

Rejected:
- "Un cordial saludo," in one Irgola letter: one signer, one formula.
- "Sinceramente,": a calque.
- "Querido señor,": not a business salutation.

## DEC-0303. The Poison Song series forms (2026-09-28)

Rule: The seven Poison Song volumes share these forms: the title "Canción venenosa<BR>Libro N", the name split over the heading's two lines; the Dagoth ring "legado"; "senior initiate" "iniciado veterano"; the motif "la Canción", in full "la Canción Venenosa de Morrowind"; lower-case kinship words ("la tía Ulliah"); "la señal de Retorno"; "blasón" for crest; "esfera de vidrio" for glass, "orbe/esfera de cristal" for crystal; the drawled "úl-ti-ma-men-te".

Why: one series, one wording.

Rejected:
- "La canción venenosa": the English article.
- the name on one line: the apply guards the heading's line count.
- "herencia": a second word for the ring.
- "iniciado de último año": a student, not a rank.
- plain "últimamente": it drops the drawl.

## DEC-0304. The Imperial Society, quoted books, the stronghold deeds (2026-09-28)

Rule: "the Imperial Society", the named learned body, is "la Sociedad Imperial"; society at large stays lower case ("sociedad imperial"). A book quoting a reviewed book takes its wording and capitals, changing only what its own English drops. The stronghold deeds say "Su Excelencia, el duque de Vvardenfell", "En fe de lo cual firmo al pie", "Sello de la parte compradora" (player as buyer) and "Sello del vasallo" (player as vassal). A book's misspelt NPC takes the record's name. "Old Knocker" is "el Viejo Noqueador"; "his Reverend Honor" "Su Reverendísima".

Why: the deeds leave the player's sex unmarked where Spanish allows.

Rejected: "Sociedad imperial" (reads as a demonym). Lower case for the quoted oath and curse. "el Viejo Golpeador". "Sello del comprador". "Sello de la parte vasalla" (not natural Spanish).

## DEC-0306. A gender the English does not mark is not added (2026-09-28)

Rule: A person or being the English names without marking sex takes a Spanish form with no gender: bk_words_of_the_wind's "the wise one" is "el alma sabia" ("Ruego por el alma sabia / Que busca bajo la colina"). Words that address or describe the player follow the player-sex rules (DEC-0388) instead.

Why: a gendered noun adds a fact the English does not state.

Rejected:
- "el sabio" and "la sabia".

## DEC-0307. The Charwich-Koniinge letters (2026-10-15)

Rule: The four Charwich-Koniinge letters (bookskill_unarmored2, BookSkill_Mysticism5, bookskill_hand to hand3 and 4) share their forms. The werewolf "caretaker" is "cuidador" ("el cuidador del cementerio", "el cuidador licántropo"). The dateline is "13 de Última Semilla, 411 3E", the salutation "Mi querido Koniinge:", and the misspelled "Yr Frend" "T amgo,".

Why: he keeps the graveyard, and the Tribunal class Caretaker is already "Cuidador".

Rejected:
- "vigilante": a watchman, not a keeper.

## DEC-0309. The Dwemer manual frame; lower-case materials stay running text (2026-10-15)

Rule: The seven Dwemer manuals (book_dwe_*) share one opening frame: "Este libro está escrito en lo que parece una lengua dwemer desconocida. Por los esquemas parece ser un manual ...". Materials the English writes in lower case, in its own words, stay lower-case running text ("30 unidades de ébano en bruto" in bk_custom_armor); DEC-0296's record names apply only where the English capitalizes the ingredient. Armor names match their records.

Why: a record name would drop words such as "raw".

Rejected:
- a new frame: a series-wide change with no error to fix.
- record names for bk_custom_armor's materials: "Ébano" drops "raw".

## DEC-0310. Armor side labels are "izq."/"der." in every family (2026-10-15)

Rule: An armor side label is "izq." or "der." in every family, even where the full word would fit. Gloves (Clothing), an artifact's own name ("Mano izquierda de Zenithar"), Choice menus and price lines spell the side out.

Why: long names cannot spell the side out, so doing it where it fits leaves every family mixed. DEC-0025's undoing of abbreviations covers the rest of a name, not the side.

Rejected: spelling the side out where it fits. The Gauntlet of Glory pair spelled out as an artifact: its name is a side label like any other.

## DEC-0313. The protected books: keep-row scope, house lords, puns, signatures (2026-10-15)

Rule: (1) A keep row protects only what its comment names. (2) A Dunmer house's unnamed Lord and Lady are "el señor y la señora". (3) A pun name that cannot carry over stays English with no invented gloss; a riddle that would lose its pun keeps the literal answer ("plomo"). (4) A signature "-- Name" is "—Name". Quoted thoughts and whispers in narration take straight double quotes, period outside; speech followed by narration in one paragraph keeps straight quotes.

Why: a broad keep row had shielded upstream meaning errors.

Rejected: "la Lady". Coined Spanish pun names: a naming decision for its own pass.

## DEC-0316. The Saryoni graces reworded in the books and the shrine scripts together (2026-10-15)

Rule: The seven Saryoni graces have one Spanish wording, shared by the two sermon books and the seven shrine Script records; change them together. A script edit changes only `text`, since OpenMW compiles the source at load. Pride reads "los haré valer, a ellos y a mis antiguos derechos".

Why: the books quote the shrine's MessageBox.

Rejected:
- the upstream misreadings: Pride "me mantendré junto a ellos", Valor "desalentaré", Humility "grandioso mundo", Courtesy "perniciosa", Justice "como fruto", Daring "evitaré".
- Pride "me afirmaré en ellos": it reads "lean on them".
- Pride "los defenderé con firmeza": it adds "defend".
- Courtesy "aplacar la ira": "apartar" keeps the Proverbs echo.

## DEC-0317. "Lord X" and "Lady X" are titles, in prose and in names (2026-10-15)

Rule: "Lord" or "Lady" before a name is a capitalized title with no article, whether or not the English has "the", in prose and record names: "Lady Almalexia", "Lord Vivec, Lord Sotha Sil y Lady Almalexia", "Cenizas de Lord Brinne". "our Lady Almalexia" is "nuestra señora Almalexia", a bare "the Lady" "la señora", "The Most Blessed Lady Almalexia" "La Santísima Almalexia"; "Bendita" stays for "Blessed". A common-noun or house-rank "lord" and the address "mi lord Molag Bal" stay lower case.

Why: one person keeps one name in every plugin and field.

Rejected:
- "la señora Almalexia" everywhere: it breaks the triad with the Lords.
- following the English article, or lower-case "lord" in names: one person, two spellings.

## DEC-0318. The seven graces are proper names (2026-10-15)

Rule: Each of the seven graces capitalizes both content words ("la Gracia del Valor", "la Gracia de la Generosidad"), like "las Siete Gracias"; the grace quest names read "Templo: Gracia de X", no article. Praise of the quality in the player stays lower case ("Tienes la gracia de la cortesía").

Why: each grace names a sermon and a shrine prayer.

Rejected:
- lower-case headings ("La gracia del valor"): the books would differ from the shrines and journals.
- "Templo: La gracia del valor": the English has no article.

## DEC-0331. Prefixes, copied typos, interjections and the Hand titles (2026-10-16)

Rule: A prefix joins its word as the RAE writes it ("vicemariscal", "subrazas", "prequimérica", "minimilagros"); "supra numerantes" mirrors the English "supra numerates". A typo copied from the English is fixed ("ginkgo", "Cáliz dwemer grande" for "Dewmer"). An English interjection takes a Spanish form ("*glup*", "em") only on a line with no voice clip. The Tribunal "Hand X" NPCs are "Mano X", after "Manos de Almalexia". Sotha Sil is male ("muerto"). A `spell-allow.txt` row lives only while checked text uses it, with a reason that describes its hits.

Why: a subtitle must match what the player hears.

Rejected: keeping "Hand" (only Lord, Lady and Armiger stay English, DEC-0013).
Rejected: keeping unused allow rows: they hide the next matching typo.

## DEC-0333. Signs name their cells; spell buttons name their spells (2026-10-16)

Rule: A shop or tavern banner is a sign (DEC-0014): it copies the part of its cell's name after the town, words and capitals ("Ocho Platos", "Meldor: Armero"). Except: a Vivec canton sign takes natural order ("Mercancías Generales Hlaalu"); an enchanter's banner says "Encantador"; a woman's banner and cell take the feminine ("Ropera"); a banner whose English names its place another way keeps its form. A Choice button that grants a spell carries the spell's name in sentence case, except the shrine cures' short words ("Curar veneno"). A title inside a Choice literal takes single quotes.

Why: the player reads the sign, then the same name on the cell. A double quote ends the literal.

Rejected:
- sentence case for banners.
- a keep row per banner: `tools/edit/sentence_case.py#sign_names` derives them.

## DEC-0335. Fair Helas, the Hlaalu banners, visible GameSettings (2026-10-16)

Rule: The ship Fair Helas is "Bella Helas" in its three cells; the bare names Grytewake and Chun-Ook stay. An Activator with the Hlaalu banner mesh (lucan_scriptholder, active_nels_pelagiad) takes "Casa Hlaalu", the name of furn_banner_hlaalu_01. GameSettings that OpenMW shows are Spanish: "Preferencias" whole, "Desplazar arriba/abajo", "Información", "Habilitar control". A game controller is "control".

Why: OpenMW shows an Activator's name on hover (`apps/openmw/mwclass/activator.cpp#Activator::hasToolTip`).

Rejected: keeping "Fair Helas" (the sibling ships are translated); "Portaguion de Lucan"; "Habilitar mando" (peninsular); "Habilitar joystick" (English); "Info" (OpenMW's other locales use the full word).

## DEC-0336. Audit fixes are rechecked against the source (2026-10-16, updated 2026-12-11)

Rule: Each fix an audit proposes is checked again against the English, the quest or the whole book before it is made.

Why: several audit proposals were themselves wrong.

Rejected: applying an audit's wording without rechecking it.

## DEC-0339. A "Nevermind" button backs out of the choice (2026-10-16)

Rule: A "Nevermind" Choice button only withdraws. It says "Olvídalo." where it answers a question or sits beside a payment or an apology (the Thieves Guild expiar buttons, the forged land deed), and "No me interesa." where it declines an offer (a slave, a contract, the Beden Giladren ransom). The buttons that must differ are rows in `twins-keep.tsv`.

Why: the English only withdraws.

Rejected:
- "No me importa.": it reads as contempt.
- "No te importa.": it means "none of your business".

## DEC-0341. Say branches that play one recording say one wording (2026-10-16)

Rule: Say branches that play the same recording carry the one wording it says, even where another would fit one branch better: CavernIncarnateDoor's 6-8 AM and 6-8 PM branches both say "En las horas de la aurora, bajo la Estrella de Azura, la puerta se abre.".

Why: clip provenance is keyed by sound path, so one clip matches only one text.

Rejected:
- "crepúsculo" in the evening branch: true to the hour, not to the recording.
- a blend ("En la hora del alba o del ocaso"): neither the English nor the recording says it.

## DEC-0342. Small grammar calls from the audits (2026-10-16)

Rule: A blessing takes the subjunctive ("Que los dioses te concedan justicia", "Que los Nueve te concedan sabiduría"). "dónde" with a verb of motion stands ("¿Dónde vas?"). The owner set "¡Señor, Madre y Mago!" for the ALMSIVI oath "Lord, Mother, and Wizard", a phrase row of `layers/core/tables/proper-nouns.tsv`.

Why: the oath names the triad of the epithet "la Madre, el Señor y el Mago", so it takes the same "Señor".

Rejected:
- "¿Adónde vas?" as a correction: "¿dónde vas?" is accepted usage.
- "¡Lord, Madre y Mago!": the loan reads as a title before a name.
- a proper-nouns row capitalizing "Club del Shalk Negro" in prose: prose may name a place in lower case.

## DEC-0347. "señor" for Dagoth Ur; "la facción %Faction" (2026-10-19)

Rule: (1) A bare or possessive "Lord" for Dagoth Ur is lower-case "señor" ("Sirve a tu señor, Dagoth Ur"); "Lord Dagoth" before a name keeps its capital. (2) By the owner's call, a %Faction line with no faction filter reads "la facción %Faction"; faction-filtered copies, and a line whose speaker id fixes the faction, keep "del/de la %Faction".

Why: the bare word describes him; it is no title. %Faction expands to masculine and feminine names, so no bare article fits every speaker.

Rejected: "tu lord". "de tu facción, %Faction".

## DEC-0348. The project's scope: vanilla GOTY on its own terms (2026-10-19)

Rule: (1) Translate vanilla Morrowind GOTY, as GOG ships it, end to end. (2) Upstream was a bootstrap with no authority: any term may be replaced; reviewed upstream wording is the project's own. (3) The plugins change only text: every other value equals the GOG masters, even in records one master alone defines. Exceptions: renamed topics and their DELETED stubs, ids of infos upstream re-created in renamed topics, speaker-sex splits, journal flags. The errata ships outside core (DEC-0431). (4) Mods come only after vanilla, one 1:1 plugin each.

Why: a translation that differs from the masters only in text is auditable.

Rejected: (1) Third-party fixes with keep rows: an unauditable partial Patch for Purists. (2) A full upstream reread: only 4.5% was unchanged.

## DEC-0350. Two Bethesda journal slips stay fixed: 'compasión' and 'falso encarnado' (2026-10-19)

Rule: Where a master's DialogueInfo script writes a journal index that does not exist, the plugin writes the index the line means, with an `esm-drift-keep.tsv` row (an exception to DEC-0348(3)). The owner confirmed two: 'compasión' 613064632292223605 writes TT_Compassion 100 (master: 110); 'falso encarnado' 98417052332465 writes TT_FalseIncarnate 55 (master: TT_Compassion 55), which Morrowind.esm defines though the last master drops it.

Why: OpenMW stops the script at an unknown journal index (apps/openmw/mwdialogue/journalentry.cpp#idFromIndex), losing the entry and the rest of the script.

Rejected: restoring the master's value.

## DEC-0351. How the non-text drift is restored to the masters (2026-10-19)

Rule: (1) Info order is fixed only where a live record's prev_id contradicts the English order (`components/esm3/infoorder.hpp#InfoOrder::insertInfo`). (2) A Tribunal.esm info that Bloodmoon.esm re-saves has one id in both plugins: the Bloodmoon plugin's copy takes the Tribunal plugin's id and overrides it. Each plugin keeps its copy for an install without the other.

Why: DEC-0348(3), applied to two expansions that do not master each other.

Rejected: resetting prev_id and next_id from the masters wholesale: it detaches the female copies and points re-created infos at missing ids.

## DEC-0356. Cited work titles: sentence case in straight double quotes (2026-10-19)

Rule: A cited book, periodical, poem, song, sermon, scripture, prophecy verse or foreign title is sentence case in straight double quotes, a needed article outside (`las "Crónicas de Nchuleft"`). Things in the world keep capitals ("las Siete Visiones"), as do laws and charters, unquoted ("Ley de Gremios"). Labels (Book name, quest name, title line) take no quotes. A name's own quotes follow the English ("'Diez-Lenguas' Weerhat"; spoken lines write the topic id). Descriptive title words are plain ("las siete maldiciones"). A title topic id is sentence case (DEC-0185).

Why: curly quotes and « break links in OpenMW's keyword search.

Rejected:
- Title case inside the quotes: it copies the English.
- Quotes in quest names: they nest in journal headings.
- Bare titles: they read as prose or as classics.

## DEC-0359. Out-of-batch twin fixes, Voice filters and description families (2026-10-20)

Rule: (1) A fix to a twin outside the batch goes in the batch's commit, by a script with an expected-before check that refuses lines with a Spanish clip. (2) A Voice line whose filter fixes the player's sex follows the filter: "Yes, sir?" under PcSex 1 is "¿Sí, señora?"; "Please, madame" under SameSex 1 from a man says "señor". (3) A description family has one wording: Drain, Damage and Fortify "Se recalculan los atributos derivados"; Restore the active "Si un ataque mágico ha reducido ..."; Trollkin "Constelación del X, cuya faceta principal es Y".

Why: identical English must not split; the twins gate sees only same-speaker drift.

Rejected:
- The passive for Restore: with an agent, a calque.
- Fixing only the batch items: their twins split.

## DEC-0364. One English term, one Spanish term: "buscar un sanador", "clase de armadura" (2026-10-20)

Rule: "Find a healer" is "buscar un sanador" in every line, even against verified keeps; "Find healing" is "buscar a alguien que te cure" (Redguard: "curarte"); the Nord "Get to a healer" is "Ve con un sanador". "Armor Rating" is "clase de armadura", like sArmorRating, lower case mid-sentence. A same-English twin matches its siblings whole. DetectAnimal lists what counts in the Calm, Frenzy, Demoralize and Rally list words; "all classes of monsters" is "todos los tipos de monstruos".

Why: one English term, one Spanish term. "encontrar un sanador" is a calque; "clase" alone means a character Class.

Rejected:
- Copying the verified voice chunks as they stand: they keep missed calques.
- Changing only a twin's flagged word.

## DEC-0373. Case by uniqueness: "el señor despertado", "un soñador" (2026-10-20)

Rule: A unique thing, or a byname standing for a name, is capitalized ("el Lord Loco", "Imsin la Soñadora", "el Falso Encarnado"). A group member, rank or description is lower case ("un soñador", "los durmientes", "el señor de la Sexta Casa"). A one-word topic id keeps the English capital. So "the Awakened Lord of the Sixth House" is "el señor despertado de la Sexta Casa", and "Dreamer" is "soñador" in prose; the Class "Soñador" and a label's first word keep the capital. Owner's ruling.

Why: "Awakened Lord" is a one-time description, not a name.

Rejected:
- "el Lord Despertado" as an epithet.
- "Soñador" in prose: it splits "durmientes y soñadores".

## DEC-0375. An unpaired " -- " break is "..." where speech breaks off (2026-10-20)

Rule: An unpaired " -- " is "..." where speech breaks off or pauses, as in the level-up texts. In dialogue, where it joins an explanation, consequence or afterthought, it takes the colon, semicolon or comma the sense needs (owner). A paired dash takes the raya pair; a signature "-- Name" is "—Name" (DEC-0313). A deliberate "--" (a stutter, separator lines) needs a row in `layers/core/keep/typography-keep.tsv`, or the `typography` gate fails.

Why: Spanish does not write a double hyphen.

Rejected:
- A lone raya "—": it reads as English.
- "..." for every dialogue dash: it adds a hesitation.
- A colon or comma in the level-up texts: it loses their pause.

## DEC-0378. Honorifics are lower case before a name (2026-10-20)

Rule: "muthsera", "serjo", "kena", "sera", its male form "ser" (owner), and "sedura" are lower case as vocatives and before a name mid-sentence ("serjo Salyn Sarethi", "Sí, ser %PCName"). A sentence start or signature line keeps the capital. The `typography` gate enforces it; for "ser" it flags only a capital before a name, since lower-case "ser" is also the verb.

Why: Spanish writes titles of address in lower case ("el señor García").

Rejected: A capital before a name: it copies English title case.

## DEC-0384. Rulings from the release scans (2026-10-21)

Rule: Sewers are "alcantarillas", as in the cells. A topic id that mistranslates its English is renamed by the English sense. Descriptions and binomials are lower case ("Dioses vivientes", "Hypha facia", "los sacerdotes disidentes"); unique named things take capitals ("Tío Crassius", "el Arroz Salado", "el Caramillo Dorado"). The orc particle is lower case ("gro-Bagrat"). A female keeper's shop cell and banner take the feminine trade word ("Herrera"); a banner matching no cell keeps its form. The generic topic "planta subterránea" stays. Compounds take the RAE one-word spelling ("cazarrecompensas"). "u" for "o" and "e" for "y" go by sound.

Why: cells fix place names; casing and spelling follow the RAE.

Rejected:
- "cloacas", renaming the cells.
- A drifted majority over a ruling ("Caramillo dorado" to match a stray "Arroz salado").

## DEC-0388. Lines that gender the player are split by player sex (2026-10-21, updated 2026-12-11)

Rule: (1) A Topic, Greeting, Persuasion or Voice line gendering the player gets a female twin after it; the male line tests PcSex. (2) Where her feminine changes a linked word, a line only she hears (`PcSex == 1` too) writes `@form#` with a `.top` row (DEC-0720); not Voice, scripts, books or quest names. (3) A voiced twin plays its male clip until voiced (DEC-0415). (4) Her prophecy titles: "la Encarnada", "la Elegida"; prophecy texts stay. (5) Twins are stored, reviewed records, gated: neither half changes alone; substitution only drafts. (6) "sir", "brother" to her: "señora", "hermana". (7) What cannot split (journals, scripts, settings, six-filter lines) keeps the masculine or DEC-0265's unmarked wording.

Why: Spanish marks gender English leaves unmarked.

Rejected: a silent AddTopic; masculine Voice; build-time swaps (miss agreement).

## DEC-0390. Rulings from the player-sex pilot (2026-10-21, extends DEC-0388)

Rule: (1) A woman told she is or may be the Nerevarine is "la Nerevarine". (2) Writers may add missing phrase-forms rows. (3) Speaker-sex pairs split through four-way chains. (4) A six-slot line is reworded neutrally (DEC-0265) and drops a topic link only if a `links.tsv` row keeps it learnable there. A mod line on a published parent clip keeps its words (`full-slots`). (5) A disputed or meaning-changing feminine ("orca") is the editor's call. (6) A %PCRank tag's rank keeps one form in both halves (DEC-0444).

Why: the twin must read naturally without breaking links.

Rejected: a fixed "el Nerevarine" (clashes with "Bienvenida"); an editor-only phrase-forms table (unseeded forms fail); rewording four-way chains; "juntos" on a six-filter line; freeing a slot by errata (it only bounds an existing test).

## DEC-0393. Rulings from the player-sex run ps-p1 (2026-10-21, extends DEC-0388)

Rule: (1) A bait line she is meant to take for herself baits in her sex: "¡Oye! Guapa... No, boba, tú no". (2) A question about "an outlander" that challenges her own claim is about her ("¿cómo puede una forastera ser la Nerevarine?"). (3) A bark aimed at her that does not name Nerevar follows her sex, Dagoth Ur's included. (4) Where a feminine would agree with a masculine rank tag ("una de los %PCRanks"), reword so nothing agrees across the tag ("Eres de los %PCRanks más prometedores").

Why: a word aimed at her should be hers.

Rejected: "Guapo": it leaves her nothing to mistake. "el Nerevarine" beside "La forastera". "una de los": it mixes genders.

## DEC-0398. Rulings from the player-sex run ps-p3 (2026-10-21, extends DEC-0388 and DEC-0393)

Rule: (1) Nothing agrees across %PCRace, which prints one masculine name ("Argoniano", "Elfo oscuro"). A twin that would put a feminine article or adjective on it is reworded, most simply with the race as a form of address ("tienes recursos, %PCRace"). (2) A comparison that counts her among the people compared agrees with her ("otra mercader tan perspicaz como tú"); a third person she is not one of stays masculine.

Why: "una %PCRace" would print "una Argoniano".

Rejected: "eres un %PCRace de recursos": it says "un Argoniano" to her. "otro mercader": it makes the trader a stranger.

## DEC-0399. A clip that does not say its line's text is deleted; voiced twins get their own clip (2026-10-21)

Rule: (1) The owner makes every clip; agents never generate audio. Never hold a line back for its clip: fix the text and relist it for voicing (owner). (2) If a voiced line and its clip disagree, the text wins: delete the clip and its provenance entry (no keep row); the line plays the English and `just voice-ui` lists it. (3) A voiced twin plays its male line's path (DEC-0415 says which clip) until the owner records its own at the male path plus `F`.

Why: the reviewed text is the source; a new take is cheap next to a worse line.

Rejected:
- Rewording a line to match its clip.
- Keeping stale clips: they say other words.
- A twin path before its clip: she hears nothing.

## DEC-0408. Rulings from the player-sex run ps-p4 (2026-10-21, extends DEC-0393 and DEC-0398)

Rule: (1) An "another" naming someone still to come is a third person and stays masculine ("Otro vendrá a sacarme de este lugar"). (2) A noun naming a kind of task after "de" keeps its form ("misión de sanador seglar"); said of her after "como" it agrees ("tu cometido como sanadora seglar"). (3) A twin that would put "una" before a masculine group is reworded ("No pareces ser de estos cultistas").

Why: only what describes her takes her sex.

Rejected: "Otra vendrá": it makes the rescuer a woman. "misión de sanadora seglar": it reads the task as her description. "No pareces una más de estos cultistas": a feminine partitive on a masculine group.

## DEC-0415. A voiced twin falls back to its male line's clip (2026-10-21, amends DEC-0399(3))

Rule: A line without its own Spanish clip falls back: a male or neutral line to the English recording, a female twin to its male line's clip (Spanish, else English). Only a line's own clip must say its text: `voice-text` skips a twin on its male line's clip; `player-sex` holds the twin's text to its male line. Hearing "Bienvenido" under "Bienvenida" until the `F` clip exists is not a defect.

Why: holding a twin to its male clip's words would block splitting voiced lines.

Rejected: recording male and female clips together: every promote would need a second clip. A silent twin path until voiced: she loses the bark. Holding Voice lines until voiced: she reads the masculine for no gain.

## DEC-0431. The errata ships as a separate generated plugin (2026-10-22, amends DEC-0348)

Rule: (1) Values the game's own data shows wrong (DEC-0433) are fixed; balance, taste and design are not. (2) Core stays a translation (DEC-0348(3)). (3) Each fix is a row in a log beside core; a row on a split male line covers its twin. (4) The log builds a droppable plugin per layer, loaded after the layer (DEC-0534). (5) A check proves each old value equals the English master, that every row is used, and that the plugin changes only logged fields. (6) A row changes no text; a wrong English line is a translation matter (DEC-0067(2)).

Why: a correct game, with no fix forgotten.

Rejected: fixing core directly: it mixes translation and gameplay. Committed JSON copies: they go stale.

## DEC-0433. What counts as a base-game slip (2026-10-22, amends DEC-0431(1))

Rule: (1) A slip's evidence is the record's script comment, its siblings (same topic, speaker fields and disposition), or the same clip's lines for other races, read against the setting scripts' values and the engine's first-match rule (`apps/openmw/mwdialogue/dialoguemanagerimp.cpp#DialogueManager::say`). (2) A row may change a leaf value, a whole filter or a speaker field. (3) No row may make another line unreachable without the owner. (4) A repeated pattern goes to the owner. (5) Random100 threshold variety is tuning. (6) A comment contradicting its filter is no evidence when the text agrees with the filter.

Why: most such comments are stale templates; a repeated pattern reads as design.

Rejected: swapping a shadowed ladder's values: it mismatches the text. A standing finder check: the masters never change.

## DEC-0434. The owner's rulings on repeated base-game slips (2026-10-22, extends DEC-0433)

Rule: (1) Hostile greetings testing ReactionLow or ReactionHigh `>= -2`, and FactionRankDifference lines whose comment or male clip line names a reaction, test `ReactionLow <= -2`. (2) "Heard of you" Hello lines on the speaker's Reputation, commented PCReputation, test PcReputation; the clothing lines stay. (3) A ladder whose milder rung comes first keeps its order and text; the mild rung gains an upper bound in an empty slot, limiting only what it already tests. (4) A ladder about the player's wounds tests PcHealthPercent. (5) A run matching a ruled one on the same clips takes the same fix.

Why: ReactionLow is 0 outside rival factions, so `>= -2` fired for nearly everyone.

Rejected: swapping a ladder's values; capping a ladder whose text then insults the better-dressed player harder.

## DEC-0443. A group said to the player counts her (2026-10-22, extends DEC-0388)

Rule: (1) A plural with "como tú" (or "como usted") said to the player counts her and agrees with her, remark or insult ("las forasteras como tú", "aventureras como tú"). (2) So does a group the line places her in ("de esas amantes del lagarto", "de las nuestras"), except "your kind" meaning her whole people: "los de tu clase" (or "los de tu calaña"), since "las" reads as "women of your sort" (owner). (3) Joining the speaker's mixed following stays masculine ("te cuento entre los míos"). (4) Advice with an adjective on "te" ("te vuelve rápido y estúpido") gets a twin.

Why: "aventureros como tú" groups her with men.

Rejected: only insults agree: insult versus remark is a call each time.

## DEC-0444. A rank written out about the player follows her sex (2026-10-22, extends DEC-0390 and DEC-0393)

Rule: (1) A rank written out and said of the player takes her sex, with its article and adjectives ("Una conjuradora del Gremio de Magos", "eres gran maestra"). A rank with one form ("aprendiz", "archimagíster") changes only its article; with no Spanish feminine, the clause is reworded (DEC-0445). (2) The %PCRank and %NextPCRank tags print one name, so the words around them are reworded ("%PCName, %NextPCRank"). (3) "un %PCRank" meaning her counts ("No tengo tareas para un %PCRank"); other holders of the rank do not.

Why: text can agree with her; a tag cannot.

Rejected: rewording around every written-out rank to match the stats screen: lines turn stiff.

## DEC-0445. The female forms of the ranks, and whimsy that lands (2026-10-22, extends DEC-0444)

Rule: (1) The doubtful rank feminines are Patriarch "matriarca", Curate "clériga", Primate "primada", Factor "factora", "brujo" "bruja" (a title, not an insult), "padre de la Casa" "madre de la Casa", "caballero" "caballera" (DEC-0277). Other ranks take their regular feminine. (2) A twin keeps the male line's article and adjectives, agreeing ("te nombro nueva maestra del Gremio"). (3) A coinage, rank form or phrase may be playful if a Spanish speaker gets it without stumbling.

Why: women hold these offices here, and Morrowind's English is playful.

Rejected: dropping the address: it loses the English address. "sacerdotisa" for Curate, "dama" for knight: other words. Sex-neutral rank records: renaming every rank costs more.

## DEC-0447. Git is the archive; the logs hold only live rules (2026-10-22)

Rule: (1) The tree holds only what is in force: a superseded entry, resolved board item, old run row, orphan evidence file, finished brief or plan is deleted; numbers stay, gaps allowed. (2) Each entry and run has one token (`DEC-0447`, `RUN-A392`, sub-item `DEC-0399(3)`), the same everywhere. (3) A reason is written once, at its widest true scope: many records here, one term in its term row, one record in its `_note` (DEC-0006); an entry is Rule, Why and Rejected only.

Why: the append-only logs cost each session about 70k tokens; git keeps every version.

Rejected:
- Freezing the logs as archives: grep keeps hitting them.
- Renumbering: it breaks cites in old commits.
- Bare or one-letter ids: they collide with record ids and prose.

## DEC-0454. A Choice button ends as its English ends (2026-10-22)

Rule: A Choice button takes a final period only where its English has one ("No, not yet" is "No, aún no", like the shrines' "Sí" and "No"); identical English buttons share one text (TOOL-0453). "Olvídalo." keeps its period (DEC-0339). Deeds keep "Escritura de X", without "de tierras".

Why: the owner's call; the English settles each button.

Rejected:
- A period on every sentence button: the English gives no reason.
- Restoring "de tierras" in the short deed names.

## DEC-0455. Voice twins take one wording too (2026-10-22)

Rule: The twins rule (DEC-0258) holds in Voice topics: every copy of a Voice line with the same English takes one wording, chosen against the English, male and female halves together. Only the speaker's gender and the player-sex words (`twins-sex-words.tsv`) differ. Short sounds stay excused (`tools/checks/twin_drift.py#is_bark`).

Why: the owner's call; the English never varies, so variety is an accident.

Rejected:
- Varying sibling greetings on purpose: the English has no such variety.
- Fixing only the female twins: the male lines keep drifting.

## DEC-0458. A Slave Key is "Llave de esclavos de X" (2026-10-23)

Rule: An "X Slave Key" item is "Llave de esclavos de X"; a bare "Slave key" is "Llave de esclavos". In prose, "their slave key" is "la llave de los esclavos". Keys named otherwise ("Savile's Slavepod Key", "Slave Cell Key", cage and jail keys) keep their own wordings.

Why: one key opens every slave's bracers at a place.

Rejected:
- "Llave del esclavo de X": it names one slave.
- "Llave de esclavo de X": a key a slave owns.

## DEC-0469. Release licence and credits (2026-10-23)

Rule: (1) The project's own Spanish text is CC BY-NC-SA 4.0 and its code MIT (`LICENSE`); Bethesda's data and the font keep their terms. (2) `layers/core/dist/LEEME.txt` names Bethesda's ownership and no affiliation. The Nexus description says most voices are AI-generated and some actors', naming no tool or actor. No player text credits the upstream translation. (3) A public release ships only the project's own art.

Why: the upstream maintainers cannot be reached, and the owner judged their text replaced. NC matches Bethesda's ban on selling mods.

Rejected: all rights reserved: nobody could continue. CC BY-SA: allows commercial reuse Bethesda forbids.


## DEC-0472. An errata row may add a filter the game's data ties to the line (2026-10-23, amends DEC-0433(2))

Rule: (1) A row may add a filter in a free slot when the game's data ties it to the line: the line already tests it (a cap); a same-topic line tests it; the line's result script names it; the speaker's other lines set or test that journal; or, for an NPC test, the line's English names that NPC (`tools/build/errata.py#empty_slot_problem`). (2) A tie only admits a filter; DEC-0433's evidence must still prove the slip, and DEC-0433(3) and (4) hold.

Why: most dialogue slips are a missing condition, which caps alone rarely fix.

Rejected: any new filter: it could add a design condition. Journal gates only: misses NPC and global tests.

## DEC-0473. The owner's rulings on the slips Patch for Purists points to (2026-10-23)

Rule: Fixed: (1) a line a quest's end makes false takes that quest's cap only if the speaker keeps another line on the topic or the topic is generic; (2) a line writing a journal stage or starting combat outside its quest takes its bound; (3) Idle and Hit runs off their siblings' rungs are rewritten whole; (4) `Local NoLore = 0` becomes `NotLocal`, a lore line gains its same-text sibling's NoLore test, clan lore takes speaker rank 1; (5) a line naming its own possible speaker takes NotId; (6) a terminal journal stage nothing advances takes Finished, and a DEC-0208 decline that can continue takes Restart. Left: FFFF Imperial male greetings, Random100 news-rumor caps, fixes stranding another line.

Why: each follows the game's siblings.

Rejected: capping without a fallback.

## DEC-0475. Errata rows reach NPC, creature and spell fields (2026-10-23, amends DEC-0431, DEC-0433)

Rule: (1) A row may change a leaf field of an Npc (services, class, faction, rank, script, head, hair, the PERSISTENT and FEMALE flags), a Creature (sound generator, soul, blood, type, script) or a Spell (cost, effects, one appended effect). Stats, AI, autocalc, meshes, icons, prices, speeds and weights are tuning; item and spell lists, enchantments and travel wait. (2) An object's evidence is its own id, name or mesh; siblings of its mesh or family; a line, script or quest naming it; or an engine rule cited from OpenMW's source. A change the engine ignores is no fix. DEC-0433(3) and (4) hold.

Why: the game's data proves slips in objects too.

Rejected: sibling and dialogue evidence only: misses a spell whose effect contradicts its name.

## DEC-0477. Patch for Purists becomes the first layer; the errata waits (2026-10-23, amends DEC-0431, DEC-0433)

Rule: (1) A Spanish Patch for Purists layer is the first mod layer and the fix path. (2) The errata ships only as DEC-0534 says; its log, tables and checks stay live. (3) A lead relying on a record only PfP adds or changes is out of our log. (4) `layers/core/tables/pfp-leads.tsv` holds every judged lead with its PfP version, a fingerprint and our verdict; a log row from one is marked `pfp`. A new PfP version gets only its new, changed or dropped leads reviewed.

Why: two plugins replacing the same records cannot both load.

Rejected: shipping both for players to pick; keeping our plugin as the fix path.

## DEC-0479. A mod layer ships a same-named replacement generated onto core (2026-10-23, amends TOOL-0370)

Rule: A mod layer pins an English mod by sha256 in `references/mods/<layer>/` (Git-ignored). The build generates its plugin, named and loaded as DEC-0612 says: the mod's logic with core's text or the layer's own records, ids, topics and cells mapped through core's renames. Its masters name core's plugins, so the engine refuses a wrong order. The author reads "<author>, traducido por danneu"; the description is Spanish. It ships as its own zip and version, pasted after tes3-es.

Why: the English plugin brings back English text after core and is undone before it. Generation makes non-text drift impossible.

Rejected: one bundle with core; stored records.

## DEC-0487. "Empire" is "Imperio tamriélico" (2026-10-24)

Rule: The English topic "Empire" is "Imperio tamriélico"; "the Empire" keeps "Imperio". No Spanish text changes: the "Tamrielic Empire" lines teach the new id, and a line linking "Empire" through another name ("Third Empire", "western Empire", "Emperor and Empire") keeps its "Imperio" link and gets an `en-drop` row for "Empire".

Why: as two "Imperio" topics, OpenMW merged them and the "Empire" lines shadowed the others.

Rejected:
- "Imperio de Tamriel": the Spanish rarely says it where the English links.
- "el Imperio" as an id (DEC-0052).

## DEC-0499. A setting that is a full sentence ends with a period (2026-10-24)

Rule: A GameSetting string that is a full sentence (a message, an error, a confirmation) ends with a period, even where vanilla's English has none. A label, a button or a tooltip fragment stays bare.

Why: vanilla drops the period at random.

Rejected: copying vanilla's punctuation setting by setting.

## DEC-0506. Archaic books mark time, not place (2026-10-24)

Rule: A `variety-keep` record keeps the archaic register: vosotros, reverential vos, and literary forms old in every variety, such as "haber de" + infinitive ("los días que han de llegar"). Modern peninsular words are replaced there as everywhere ("nadie me extrañará", "uno que otro"). A lexicon rule that is such a form says so in its `register` column.

Why: Latin American readers know vosotros from scripture, so it reads as old; a modern peninsular word reads as Spain.

Rejected: a fully peninsular style in kept books (reads foreign by region, not age); replacing "haber de" there too (no reader takes it for Spain).

## DEC-0520. "Hail" as a greeting is "Salve" (2026-10-25)

Rule: "Hail" as a greeting is "Salve" ("Salve.", "Salve, bretón. ¿Necesitas algo?", "Salve y bienvenido, amigo. ¡Salve!"), with no exception by speaker. "Hello" stays "Hola" and "Greetings" "Saludos". Other senses keep their own forms: an acclamation "¡Gloria a…!", "Hail and well met" "salud… bien hallado".

Why: "Hola" merged the formal "Hail" with "Hello". "Salve" is literary, not peninsular, and fits any race.

Rejected: "Hola" (loses the register); "Saludos" (merges "Hail" into "Greetings"); "Hola" for the warm Bosmer "Hail, friend." (an exception brings the split back).

## DEC-0534. Each layer ships its own errata, built on its chain (2026-10-27, 2026-11-11, plan/261111-1730, amends DEC-0431(4), DEC-0477(2))

Rule: (1) A layer whose plugins define a logged record ships an errata, built after the mod builds from each record's and DIAL's last definition in its chain. (2) A record's rows are judged with its twin: where a mod changed any part otherwise, all yield, listed; else it takes the rest of its fix. Too few free slots fail unless `errata-keep.tsv` lets it yield. (3) Each masters its chain; a mod layer's also core's errata, re-carrying core's records its overlay defines. (4) Every zip ships its layer's. (5) Every row stays proved on core.

Why: the owner wants whole fixes for any set of mods.

Rejected: holding rows off mod records; overriding the mod's value; per-row or per-variable judging; one errata per set of mods; core's alone, loaded last.

## DEC-0538. A voiced line translates what its recording says (2026-10-27, amends DEC-0194, DEV-CORE-13)

Rule: (1) Where a voiced line's record says other words than its recording, core translates the recording's words, declared with its evidence in `layers/core/tables/said.tsv`. (2) Every PfP rewrite on the master's recording is followed there or kept in `layers/pfp/keep/said-keep.tsv` with why; logic, new lines, moved clips and unvoiced edits stay in pfp. (3) A cry is subtitled as DEC-0572 says.

Why: every player hears the same recording.

Rejected: leaving the fix to pfp; following every PfP text change; vanilla's descriptions ("Gruñido." reads as a spoken word).

## DEC-0544. Voiced lines get the prose pass before they are voiced (2026-10-28)

Rule: (1) Every voiced line gets pass 6's review under GUIDELINES "No calques", as required work. (2) One run takes every voiced line not yet reviewed, before the other banks are voiced (TOOL-0545). (3) Regular text gets no full meaning reread.

Why: in the Spanish voice every player hears a calque (owner). One run, not one per topic or bank, keeps a shared clip whole and reads it once. Regular dialogue shows about one meaning error per 12,000 English words (docs/evidence/340/).

Rejected: an optional backlog; fixing calques by hand as voicing meets them.

## DEC-0552. The owner's rulings on PfP's object patterns (2026-10-28, extends DEC-0433(4))

Rule: Errata rows fix these 5.0.7 object leads. (1) A Mage or Healer Service NPC gains the services its class "my trade" line promises. (2) Ald Daedroth's Temple Witchhunters become Ordinators, Sorkvild the Raven a Necromancer; Milyn Faram stays a Sorcerer, or two of his lines go unreachable. (3) A creature gains its siblings' disease* script, or the sound its blank field lacks; Dagoth Gares keeps his voice. (4) A Dreamer, cultist or Ministry prisoner whose script answers wrongly gets `nolore`. (5) An NPC lacking the faction its lines or peers need joins it.

Why: the game itself proves each slip, and the owner wants a correct game.

Rejected: reading each pattern as Bethesda's design (DEC-0433).

## DEC-0553. Dead nude-player greetings stay dead (2026-10-28, extends DEC-0433(3))

Rule: The nude-player Hello lines (PcClothingModifier <= 0) at disposition 10, 30 or 90 that each race's disposition-0 nude line shadows stay as the masters have them. No errata row moves or caps them.

Why: the disposition-0 blocks read as deliberate, and no record gives another value (owner).

Rejected: moving the friendly *133 lines to disposition 90 on clip number and tone alone.

## DEC-0557. Invented names keep the English stress in the Spanish voice (2026-10-29)

Rule: (1) An invented name Spanish has not adapted keeps the stress and sounds of the English recordings, as with an unadopted foreign place name (Michigan). (2) Where the plain Spanish reading differs, a row of `layers/core/voice/pronunciations.tsv` respells it for synthesis only, citing the English clips or the owner's ear; record and subtitle keep the written form. (3) A name whose plain reading matches (Telvanni), or that no voiced line says, gets no row. Khajiit forms take the Spanish jota.

Why: ElevenLabs reads by Spanish rules ("Redoran" as re-DO-ran, not re-do-RAN), and a respelling typed per take slips, so players would hear two pronunciations (owner).

Rejected: the plain Spanish reading for every name; respelling the record (the subtitle would change); ElevenLabs pronunciation dictionaries (account state).

## DEC-0571. A Khajiit's "Khajiit" for itself is bare "Khajiita" (2026-11-03)

Rule: Where a Khajiit's "Khajiit" (no article) means the speaker, as in the generic greetings, the Spanish is capitalized, article-less singular "Khajiita" with a third-person singular verb, agreeing with the speaker's sex ("Eres un problema. Khajiita lo sabe."; "Khajiita no es una sanadora"). Where it means the people, it stays "los khajiitas": lore, non-Khajiit speakers, and named Khajiit, who speak of themselves by name ("Jobasha"), so their bare "Khajiit" is the race.

Why: the speaker talks of itself in the third person; "Los khajiitas lo saben" made it a claim about its people (owner).

Rejected: "Este khajiita" (adds a demonstrative); first person (loses the speech pattern).

## DEC-0572. A cry is a short Spanish interjection or a bracket (2026-11-03, amends DEC-0538)

Rule: A cry is spelled only as a short Spanish interjection, letters stretched as heard ("¡Agh!", "¡Arrgh!", "¡Ugh!", "¡Uf!", "¡Ja!"; "Grunt." stays "¡Ungh!", owner). English-only onomatopoeia takes its Spanish match: Oof and Oomph are "¡Uf!"; Hmph, Hmmph and Hrmph are "¡Hmpf!" alone and "Hmpf" opening a sentence (owner). A longer or mixed sound, or one no transcription confirms, takes a bracketed description ("[Gime]", "[Grita]", "[Gruñe]", "[Sisea]", "[Tose]"). A Spanish word for a sound stays ("Miau.", "Hmmm."). One English description takes one form.

Why: English transcriptions ("Sssgrrargh.") read as nonsense to a Spanish player (owner).

Rejected: a bracket for every cry (drops readable spellings); bracketing every growl that opens on H or R (combat subtitles would turn mostly into brackets).

## DEC-0573. A Khajiit calls the player "it" with neuter "eso" (2026-11-03)

Rule: Where a Khajiit speaks of the player it faces as "it", the Spanish names the player with neuter "eso" and its masculine agreement, which fits a player of either sex ("Eso tiene heridas.", "Eso está enfermo.", "¿Por qué se acerca eso?"). Pick a verb that cannot read as a remark about a situation: "It will leave. Now." is "Eso se larga. Ahora mismo."

Why: the English denies the player personhood; a dropped subject reads as "usted" or as someone else (owner).

Rejected: "esto" (points at something by the speaker); "esa cosa" or "el bicho" (add a noun); "Eso se va" or "se irá" (heard as "that will pass"); subjectless lines (the insult is lost).

## DEC-0580. A layer owns the effects of its own records (2026-11-04)

Rule: Core translates vanilla, and its speaker-sex splits (DEC-0076) follow vanilla's speakers only. A mod layer answers for an inherited line whose speaker its records change: a mod that makes a vanilla man a woman, or lets a woman reach a line by race, faction, script or a removed line, fixes that line in its own layer, never in core.

Why: a core change for one mod's speaker reaches every player without that mod (owner).

Rejected: a core split or a neutral core rewording for a line only a mod makes female.

## DEC-0609. Deval's "Thank you." plays the followers' thank-you clip (2026-11-09, amends DEC-0348(3))

Rule: Core's devalFollow says "Thank you." on `Vo\D\M\Flw_DM004.mp3`, the clip every other Dark Elf male follower's "Thank you." plays, not the master's Flw_DM003; the change is DEV-CORE-17, kept by an `esm-drift-keep.tsv` row.

Why: Flw_DM003 is the Hit clip "Careful with that, friend!", and the owner wants the fix for every player.

Rejected: an errata row (a player may drop the errata); subtitling the clip's words (the owner kept "Gracias.").

## DEC-0612. A mod layer ships an `(es)` overlay on its English mod (2026-11-11, plan/261111-1152, amends DEC-0479)

Rule: A mod layer's plugin, the English mod's name plus " (es)", loads on top of the English mod and masters it last at its pinned size. It writes every record it changes and every record a core plugin also writes, live or deleted, save the lines of a topic it deletes, and all its dialogue, each line twice, first with a `prev_id` no plugin holds. Any other record, and every cell, path grid, land and region, stays the English mod's. A plugin that would do nothing is not shipped. No release folder holds a file named as an English mod's plugin.

Why: a restated record undoes what a plugin between the two changed.

Rejected: a replacement, same-named or `(es)`; restating every record, or only those whose text differs.

## DEC-0626. An errata row may set the key of a cell reference (2026-11-12, extends DEC-0475)

Rule: (1) A Cell row names an interior as its last definition on core's chain spells it (core's, else the last master's) and one of its references by `refr_index`, and sets that reference's `key`. The errata carries the cell's name, DATA and that reference whole. A reference's other fields (place, lock, trap, owner) and every exterior wait. (2) Its evidence is DEC-0475(2)'s; a key on a reference with neither lock nor trap is no fix.

Why: a mod that restates a door as the master has it undoes PfP's key, and the owner wants the fix for every set of plugins.

Rejected: an override row in one mod layer (reaches only its players); taking PfP's version of every record a mod restates unchanged (ships changes the leads ruled out).

## DEC-0628. The entertainers plugin's song and jokes are adapted (2026-11-12, an exception to DEC-0144)

Rule: (1) In `layers/entertainers/`, "The Battle of Molag Beran" is Spanish verse: eight-syllable lines with one assonance (e-a) on the even lines, each pair of lines keeping its English sense. (2) A joke of "I'm My Own Grandpa" may be reworded so it lands. (3) The song titles of "The Balladeer's Fakebook" are plain translations; nonsense words stay. (4) Core's verse stays under DEC-0144.

Why: the player performs these in a tavern; a ballad that does not scan reads as a list of facts (owner).

Rejected: a literal ballad; free invention that drops a line's sense; rhyming core's verse to match.

## DEC-0631. One English cell head takes one Spanish word (2026-11-12)

Rule: Across cells, an English head noun or modifier takes one Spanish word unless the places differ in kind. Dome is "Cúpula"; a Hall that is a room in a ruin is "Salón" (institutions keep "Sala"); Quarters where people live are "Aposentos", Guard Quarters "Cuarteles de la Guardia"; Vacant is "Desocupado/a"; Lair "Guarida"; a bare Underground "Subterráneos"; Hut "Cabaña", Shack "Choza"; a Vault that is no tomb or bank "Bóveda"; Weaponsmith "Forjador de Armas". An unnamed shop takes its trade noun in the keeper's gender. Each shipwreck adjective renders its own English. A cave, grotto or mine is head plus name, no "de" ("Mina Halit"). A Cave Dwelling is "Casa-Cueva".

Rejected: "Bóveda" and "Domo" for Dome; one word for every Hall; "Vacía"; "Cubil"; "Armero"; "Cueva-Morada".

## DEC-0634. A cell keeps its English name; the `.cel` shows the Spanish (2026-11-12)

Rule: Every Cell, path grid and Region, `sDefaultCellname`, `sStartCell` and every cell value (speaker cells, cell filters, script cell arguments, door, travel and AI targets) keeps the name the last English plugin gives it. Its Spanish name is a row in that plugin's layer's `cell-names.tsv`, which the build writes to the `.cel`. No clone, DELETED cell or stub, and no record that only restates its master.

Why: OpenMW shows the `.cel` name wherever it shows a cell name.

Rejected:
- Spanish clones beside DELETED records: a mod that edits the interior doubles it.
- Spanish region names in the records: a mod's English region filter stops matching.
- A converter for clone-build saves.

## DEC-0639. A topic id is spelled as its lines write it; a case difference OpenMW does not fold takes a `.top` row (2026-11-13, updated 2026-12-11)

Rule: (1) A topic id takes the case its lines write for a letter outside A to Z: "órdenes", "Columbrete-Élfico". (2) A line that links the topic in a case OpenMW does not fold, "Órdenes" at a sentence start, writes `@Órdenes#`, mapped by a `.top` row (`phrase-forms.tsv`). Voice, scripts, books and quest names take none.

Why: OpenMW lowers only A to Z to match a topic (tools/tree/fold.py#engine_fold), so any other case difference breaks the link.

Rejected: leaving the capitalised mentions unlinked (the English links them); "órdenes" after a full stop (DEC-0054).

## DEC-0662. A developer's name no player sees stays English (2026-11-27)

Rule: A mod layer keeps in English a developer's name no player sees: a template, placeholder or deprecated record no real cell places, nothing placed holds, no live script or line adds, no reachable NPC uses as class or faction; or one a cell places whose mesh is shown to be never drawn (editor markers, pinned notes). Each is an `unseen:` row, with evidence, in the layer's `names` table; its record's other text stays English too. A reachable record is translated. A script naming one only in dead branches is pinned, with why, in the layer's `unseen-keep` file and re-read at each pin of the set.

Why: The owner's ruling: text nobody sees wastes writer time.

Rejected: translating them for completeness; skipping them by record id; translating placed hidden markers.

## DEC-0664. A class keeps one name for both sexes, even a feminine one (2026-11-29)

Rule: A Class record keeps one Spanish name for all its holders. Core's are masculine and women wear them ("Cazador de brujas"); a class whose English means a woman's trade keeps its feminine word when men also hold it. Tamriel_Data's Courtesan is "Cortesana", and TR's men say "Soy Adril, Cortesana." through the lines that print `%class`.

Why: The owner's ruling. Only "Cortesana" keeps the sense.

Rejected: "Cortesano" (reads as courtier); "Acompañante" (loses the register, clashes with the guild rank "Companion"); "Cortesano/a" (reads as a form); a sex split of the `%class` lines (needs a class filter, a change to the mod's logic).

## DEC-0665. "Of <abstract noun>" on a weapon: staves and uniques take the article, other weapons go bare (2026-11-29)

Rule: In a weapon name "X of <abstract noun>", a staff or a unique takes the article ("Bastón dreugh del castigo"); other weapons go bare ("Daga de acero de desarme"). An English "the" keeps its article ("Espada ancha de las punzadas"). This holds in every layer; an over-budget name may drop the article by DEC-0025's rungs.

Why: The owner's ruling. The article titles one thing; bare "de" names a class.

Rejected: the article everywhere (more names over budget); bare everywhere (breaks core's staves and uniques); following each core twin (core was split).

## DEC-0673. A pet named with an English word takes a Spanish nickname; a given name stays (2026-11-30)

Rule: An animal's name that is a plain English word becomes a natural Spanish nickname for it ("Aunty" is "Tiíta", "Goldy" "Orito", core's "Corky" "Corchito"); a given, lore or opaque name stays as written ("Winnie", "Dro'Zel", "Digby"). A trailing "the Guar" stays an apposition in lower case ("Conchita el guar"), as core's "Rollie el guar".

Why: The owner's ruling. An English word left as a name says nothing to a Spanish player (DEC-0031).

Rejected: keeping every pet name in English; translating given names ("Pipino", "Wini").

## DEC-0674. A ship's name of real words is translated; a personal or made-up one stays (2026-11-30)

Rule: In every layer, a ship named with real English words takes Spanish words, capitalized as a proper name ("Glinting Moth" is "Polilla Centelleante", "Tremor March" "Marcha del Temblor"); a personal, lore or made-up name stays, a glued coinage included ("Grytewake", "Ghostrunner", "Chun-Ook", "Prince Helseth"). A prefix such as "TEM" stays. Its article is masculine, for the implied "barco" ("del Polilla Centelleante") or "casino" ("el Fortuna").

Why: The owner's ruling, widening DEC-0335 to the mods.

Rejected: keeping every mod ship name in English; "Marca del Temblor" (no record reads "March" as a borderland); "Porrón Albeola" (technical); an article that follows the name's own noun ("de la Polilla Centelleante").

## DEC-0697. A place's article contracts inside another name (2026-12-01)

Rule: In every layer, a name that cites a place called "El X" or "La X" lowers the article and contracts it ("Llave del Guar Sin Nombre", "Llave de la Emperatriz Katariah", "Libro de registro del Cangrejo de Fango Mágico"). The cell and its sign keep the capital article. A sign that no cell names takes sentence case ("Marcella: herrera experta"); a business with a proper name and no cell keeps its capitals by a `case-exceptions.tsv` row.

Why: The owner's rulings. Core's prose contracts ("del Guar Alado"); only a sign that names its cell takes capitals (DEC-0333).

Rejected: "Llave de El Guar Sin Nombre", the norm for an article that is part of a name; shop capitals on every banner.

## DEC-0720. Every layer's topics link by markup (2026-12-01, updated 2026-12-11)

Rule: Every topic of every layer links only by markup: each layer's `<plugin> (es).mrk` keys its topics by keywords no text holds. A linking line or journal entry writes `@form#` on each owed occurrence, through the end of the word; a form other than the id beyond A to Z case takes a `.top` row. Self-echo stays plain; a journal marks only what mirrors the English. Message boxes, Voice lines, books, quest names and scripts take no marker.

Why: The owner wants every link chosen; plain matching bent ids and lines.

Rejected: mod layers only (keeps core's dodges); core only (mods lose links to core topics); common-word topics only, or shared ids plain for untranslated mods (two rules in one layer).

## DEC-0727. A topic keeps its plain id; a line marks its own word (2026-12-02, updated 2026-12-11)

Rule: No id is reworded, qualified, recased or swapped to dodge plain text (DEC-0720); a new topic takes the plain word ("mina"). A shipped id stays; its bent lines write the plain word marked to it ("@fe#" opens "fe verdadera"), and a calqued id's lines are revised together. A line never drops a link the English owes; a chance English match in an unrelated sense is not owed. When only gender, person or number differs, an alias marks the existing wording. No two topics share an id (DEC-0176). A note arguing only from a plain-text clash is stale; say why the word fits.

Why: The owner prefers `.mrk` to rewording. Renaming a shipped id erases it from old saves.

Rejected: qualified ids ("cosa buena").

## DEC-0742. "guerras entre Casas" is lower case everywhere (2026-12-08)

Rule: "House War(s)" is a common phrase, "guerra(s) entre Casas"; "Casas" keeps its capital as the Great Houses. This holds in core and every layer, copies of core lines included. Core's topic id is "guerras entre Casas" and the phrase has no proper-nouns row.

Why: The owner's ruling. The phrase names recurring conflicts between the Houses, not one named war.

Rejected: a capital in core only (copies of core lines would differ from their source).

## DEC-0743. TD's records for other projects are translated (2026-12-09)

Rule: A Tamriel_Data record made for another project that uses TD (a Cyrodiil saint shrine, a wayshrine, a Skyrim sign) is translated, though no record of the TR set places it. It is no developer's name, so DEC-0662's `unseen:` rows do not take it. "Wayshrine of <god>" is "Ermita de <dios>" (TD term `wayshrine.place`).

Why: The owner's ruling. TD is a shared master: a player of another TD project on our layer sees these names.

Rejected: keeping them English (bends DEC-0662); "Santuario del camino de <dios>" (long, a doubled "de"); "humilladero" (rare, peninsular).

## DEC-0769. A place name's generic word and describing names are translated; a settlement's or person's name stays (2026-12-09)

Rule: A place name's generic word (Port, Fort, Mount, Lake, Isle, Cape, Old) is translated and its proper part kept, settlements included ("Puerto Mare", "Fuerte Frostmoth", "Vieja Ebonheart"). A name built only from plain words that describe the place is translated whole ("Torre de Ébano", "Puerta Esclusa", "la Ruta del Wasabi"). A settlement's name with no separate generic word stays (Firewatch, Glen Haven), as do person, family, made-up and lore names ("Plantación Nethril"). Core keeps the upstream's choices. A term or table row fixes each translated name.

Why: The owner's ruling. Spanish treats real places so (Puerto Moresby).

Rejected: keeping every mod place name English; translating settlement names whole; keeping "Port Mare" whole as a city's name.

## DEC-0814. The layer that owns a line's text marks a child layer's topic (2026-12-11)

Rule: The layer owning a line's text marks each mention the English links for a speaker the child gives the topic, even a child layer's, by direct id if it can, else a `.top` alias row in its `phrase-forms.tsv` (a DEL variant if the plain form is taken); the child keeps its `link` row. The marker resolves only to its topic, or, where a child declares that line and topic and a supported order supplies it, to nothing, shown plain. Pinned child copies own their text. A topic only the parent links on those words loses that link, as an `en-drop` row (an exception to DEC-0727).

Why: The owner's ruling. A child owns only records its pinned English holds.

Rejected: child copies of unpinned lines; whole-line overrides; leaving it plain.

## DEC-0827. A six-slot line calls the player "de fuera", marked to "forastero" (2026-12-11, extends DEC-0390(4) and DEC-0727)

Rule: Where a line with all six filter slots used translates "outlander" said of the player, it uses a neutral "de fuera" ("eres de fuera", "a ti, que eres de fuera", "alguien de fuera") and marks it `@de fuera#`. A `phrase-forms.tsv` row in the lowest layer that uses the form maps it to "forastero". The alias is used for this word only. An English plural keeps "forasteros" unless it counts her (DEC-0443). Each line takes a forward exception to `outlander.person`.

Why: The owner's ruling. The line cannot split, and keeps its owed link (DEC-0727).

Rejected: a generic plural remark (adds claims); an `en-drop` row (nothing proves another line teaches the topic); "de fuera" as a term form (allows it on every line).

## DEC-0840. A place's generic word before a name that stands alone is lower case (2026-12-13)

Rule: Mid-sentence, lago, río, monte, montaña, isla, bahía, mar, cabo, cueva, bosque, valle, costa and pantano before a name that stands alone are lower case ("el lago Andaram", "el monte Kand"). The capital stays at a sentence start, in labels (DEC-0187), topic ids, on signs (DEC-0014), after "de", and where the generic is part of the name: the next word describes and never stands alone ("Montaña Roja", "Islas Ascadian"), a province ("Isla Summerset"), a larger name ("Compañía del Río Bjoulsae") or no place ("Mar Bekorithi"). `typography` catches a new case and lists the kept names.

Why: The owner's ruling, following the RAE.

Rejected: a capital everywhere, which copies English title case (DEC-0290); lowering describing names too ("la montaña Roja").

## DEC-0841. "Ah," stays outside the question it opens (2026-12-13, extends DEC-0049)

Rule: An "Ah," that opens a question stands outside its marks: "Ah, ¿sí?", "Ah, ¿no?", "Ah, ¿ya lo sabías?", "Ah, ¿sí, forastero?", never "¿Ah, sí?". A tag question after a comma keeps its own marks as before ("¿Qué tal el frío?, ¿eh?"). `typography` catches a new "¿Ah,".

Why: The owner's ruling. The interjection is no part of the question.

Rejected: "¿Ah, sí?", reading "Ah," as part of the question.

## DEC-0850. A journal link is owed by the word's sense, not by its referent (2026-12-14, extends DEC-0727)

Rule: In a journal entry, an English link is owed when its word has the topic's sense, even if it names another thing than the topic's answers do: another mine, glove, lighthouse or camp's wise woman. Mark it, or write an en-drop row where the Spanish lacks the word. Only an unrelated sense takes en-accident. In TR a generic "slave" is owed: TR's answers on that topic speak of slaves in general.

Why: The owner's decision. A journal entry has no speaker, and TR's own journals mark by sense.

Rejected: judging by referent (contradicts TR's journals); reading TR's "slave" as Falura Llervu's quest alone, as core's answers do.

## DEC-0862. "aedra" is lower case, and the art is "nigromancia" (2026-12-14, extends DEC-0030)

Rule: "aedra" is a class word in prose, lower case like "daedra" ("los aedra y los daedra"); a title or a quoted word keeps its capital. The art of the dead is "nigromancia" and "nigromántico", sharing the root of "nigromante"; "necromancia" is rejected, topics included.

Why: The owner's decision: the art and its practitioner share one root, as the RAE pairs them. The owner also renamed the topic id release 0.0.10 shipped; old saves lose the topic until an NPC says it again.

Rejected: "Aedra" as a pantheon name (leaves "los Aedra y los daedra" unequal); "necromancia", the corpus majority (splits art and practitioner across two roots).

## DEC-0883. A Khajiit's "this one" for itself is "este" or "esta" (2026-12-15, extends DEC-0571)

Rule: A Khajiit's "this one" for itself is the demonstrative "este" or "esta" by the speaker's sex, as a third-person subject ("No hay que tenerle miedo a esta.", "Este te hará pagar por eso."). A line any Khajiit may say, man or woman, takes neutral "quien te habla" ("el pueblo de quien te habla"), or splits by speaker sex (DEC-0274). "This one" for the player follows the player's sex; for a thing it stays a plain demonstrative.

Why: The owner's decision. It keeps the third-person self-reference of bare "Khajiit" (DEC-0571).

Rejected: "este khajiita" or "este que habla" (add words the English lacks); first person (loses the speech pattern).

## DEC-0888. A dialogue Choice is speech; a MessageBox button is a label (2026-12-15)

Rule: A dialogue Choice is what the player says to the NPC, so it takes the form speech needs, usually the imperative or a full sentence ("Continúa.", "Tómalo."). A button of a script's MessageBox on an object, or a GameSetting label, is a UI action and takes the infinitive or a noun phrase ("Continuar", "Tomarlo."). The two may share English; `twins` holds their literal pairs in its keep file.

Why: The owner's decision. An infinitive in dialogue reads as a menu, not as the player talking.

Rejected: the infinitive everywhere (same reason); the imperative on MessageBox buttons (they label an action on an object).

## DEC-0889. No article before a noun that only states a trade, race or station (2026-12-16)

Rule: After "ser" ("seguir siendo", "volver a ser"), a noun that only states a trade, race, nationality or station takes no article: "Soy herrera.", "Es khajiita.", "volver a ser esclavo", "Eres Telvanni" (a Great House is a station). "Un"/"una" stays when the noun judges, accuses or classifies ("eres un forastero", "es un ladrón", "para ser un elfo oscuro"), is modified ("Soy una mujer sabia"), contrasts ("un noble, no un aventurero"), is denied with emphasis, or names a kind of being ("un vampiro"; by the owner, "un durmiente", "una mabrigash"). The calque lexicon row `article-trade` catches the plain first- and second-person case.

Why: The owner's decision. "Soy una herrera." copies "I am a smith".

Rejected: dropping every article (loses the scorn of "eres un forastero"); no rule (a steady calque).

## DEC-0890. A discourse "Now," is not "Ahora," (2026-12-16)

Rule: "Ahora," is for time: at this moment, from now on, as against before. A "Now," that opens a request, dismissal, hand-over or new topic takes the form its sense needs ("Y ahora,", "Bueno,", "Ahora bien,", "Pues bien,", "Así que", or nothing). No imperative follows "Ahora,": write "Ahora vete.", not "Ahora, vete.".

Why: The owner's decision. A discourse "Ahora," reads as a calque. No pattern separates the two senses, so the rule is applied by reading.

Rejected: a lexicon row (it would flag the temporal lines).

## DEC-0893. "Most" is a majority, not "casi todos" (2026-12-17)

Rule: English "most" as a majority ("most people", "most of them") is "la mayoría de" before a countable noun, "la mayor parte de" before a mass noun, or a wording as strong ("suelen", "en general"). "Casi" renders only "almost", "nearly" and "most everyone/anyone"; "most of the time" and "for the most part" stay "casi siempre" or "en general". The calque lexicon flags "casi" where the field's English has "most".

Why: The owner's decision. "Casi todos" turns "more than half" into nine in ten.

Rejected: "casi todos" as a variant (overstates the English); a blind regex replace (breaks agreement and the correct "casi todo el mundo").

## DEC-0894. A Choice that gives or keeps something narrates the act (2026-12-17)

Rule: A dialogue Choice that states what the player does with an item or person, rather than what the player says, is in the present indicative, second person: "Le das la poción.", "Te quedas con la poción.". DEC-0888 still governs a Choice that is speech.

Why: The owner's decision. The narrative form keeps the dialogue's second person.

Rejected: the infinitive (a menu voice inside dialogue); leaving a mix of both forms.

## DEC-0925. Salyn Sarethi's riddle answers rhyme (2026-12-28)

Rule: The right answers in Salyn's contest (topic "acertijo") and in `bk_redbookofriddles` rhyme with their riddle's second line, as in English: "un draque reluciente" with "serpiente", "un golpe sonado" with "lados", "¿De poesía? ¡No lo es!" with "ya ves". Other verse still follows DEC-0049.

Why: The owner's decision. Salyn demands a rhyme, so an answer without one breaks the contest's own rule.

Rejected: "¡Vaya golpe me has dado!" (Spain's perfect, and it loses the pun: a "great hit" is a blow and a success); rhyming the riddles' other lines, which nothing in the scene asks for.

## DEC-0926. A few repeated Choice menus stay labels (2026-12-28)

Rule: The arrest menus, unlocking or freeing a slave and the spell menu "Restaurar ..., por favor" (info 29834119271760117125) keep the infinitive. Every other Choice follows DEC-0888 (speech: "Quiero unirme al Templo") or DEC-0894 (an act: "Pagas 500 de oro."). `typography`'s `choice-infinitive` lists the kept menus.

Why: The owner's decision. The player meets these menus over and over, as fixed labels; a one-off button reads as part of the talk.

Rejected: rewording the menus too (hundreds of buttons for no gain); leaving the one-offs (they read as a menu, DEC-0888).

## DEC-0927. The shared quality words are "Bajo", "Medio", "Alto" (2026-12-28)

Rule: `sLow`, `sMedium` and `sHigh` read "Bajo", "Medio" and "Alto", and OpenMW's water setting is "Tamaño de las texturas".

Why: The owner's decision. One word serves every menu, and "Medio" is also the armor class, so it cannot turn feminine. The setting is the size of the reflection textures. "Campo de visión" now agrees; "Sensibilidad" does not, and the owner accepted that.

Rejected: "Baja/Medio/Alta" under "Calidad de las texturas", which never agreed.

## DEC-0928. A place inside a town is "en el lado oeste de la ciudad" (2026-12-28)

Rule: "On the western side of the city" of a place within it is "en el lado oeste de la ciudad". "Al oeste de la ciudad" is for a place outside.

Why: The owner's decision. "Al oeste de" sends the player out of town.

Rejected: a check, for the reason TOOL-0923 gives.

## DEC-0931. One building keeps the name its cell shows; an inn's article is lower case in prose (2026-12-28)

Rule: (1) Where the English names one building two ways, the Spanish uses the cell's name: Balmora's "Hlaalu Council Hall" is "Feudo del Consejo Hlaalu", as the cell "Hlaalu Council Manor" is. (2) The article of a sign or cell name is lower case in running prose ("en la Última Gota"); the cell and the sign keep "La".

Why: A player sent to a "Sala" finds no such door on the map. DEC-0697 already writes "del Guar Alado" for the cell "El Guar Alado".

Rejected: following the English split; "en La Última Gota".
