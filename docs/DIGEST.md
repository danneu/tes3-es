# Digest

<!-- history-note -->
> This file holds only what is in force. Superseded entries and older
> wording are deleted; git keeps them. Find an entry with
> `git log -S DEC-0417`, a run with `git log --grep RUN-A385`, and old
> wording with `git log -S "<phrase>" -- <file>`. Commits before
> DEC-0447 spell these `## 417.`, `DECISIONS 417` and `A385`.
<!-- /history-note -->

The live rules of DECISIONS.md and TOOLING.md by topic, each line citing
its entries by token, no ranges; the logs hold the why. A new entry updates
its line in the same commit; one superseding another deletes it and its
cite (DEC-0447). `just digest` checks the cites.

## Scope

- The target is vanilla Morrowind GOTY as GOG ships it, translated end to end; mods come after, each its own 1:1 plugin. The upstream translation has no authority. (DEC-0348)
- The plugins carry only the translation: every non-text value equals the GOG masters, save DEC-0348(3)'s exceptions; info order is fixed only where a prev_id contradicts the English. (DEC-0348, DEC-0351)
- Clear base-game mistakes are corrected outside core, as rows of `layers/core/tables/corrections.tsv` that `just build` turns into the droppable `Correcciones (es).esp`, loaded last, the naming rule's one exception. A check ties each old value to the English master; a correction changes no text. (DEC-0431, TOOL-0370)
- A slip's evidence is its script comment, sibling run or other races' clips, read against the setting scripts and the engine's first-match rule. A row may change a leaf value, filter or speaker field, never making a line unreachable; repeated patterns go to the owner (rulings in DEC-0434). (DEC-0433, DEC-0434)
- `tools/build/corrections.py` copies each logged line from the last core plugin defining it and refuses text, identity, order and flag fields, save a `script_text` row only closing with `"` a string the master closes with `'`. A null-was row adds a filter in a free slot only to bound an existing test; a split's PcSex takes the highest free slot. (DEC-0431, DEC-0434, TOOL-0389, TOOL-0467)
- Strings English on purpose (engine ids, key captions, in-world languages, test records, opaque Argonian names) stay, with a reason in a permanent `spell-allow.txt` section; its "untranslated" section is only pending work. (DEC-0012)
- English slips are repaired by their evident intent, journals included; a slip changing only a fact stays unless it makes a sentence contradict itself or misdirects the player. (DEC-0067)
- Topic, Greeting, Persuasion and Voice lines that gender the player get a stored female twin after the male line (PcSex), gated so no half changes alone; a line only she hears (twin or PcSex 1) that loses a topic id carries `@word#`. (DEC-0388)
- To her: "la Encarnada", "la Elegida", "la Nerevarine", "señora", "hermana"; prophecy texts and %PCRank keep their form. Speaker-sex pairs split as four-way chains; a six-filter line is reworded neutrally. (DEC-0388, DEC-0390)
- Agree with her: a bait meant for her, a bark at her not naming Nerevar, a comparison or group counting her, advice with an adjective on "te". Nothing agrees across a rank tag or %PCRace, which becomes a form of address. (DEC-0393, DEC-0398, DEC-0443)
- Masculine stays for an "another" still to come, the speaker's mixed following and a task noun after "de" (it agrees after "como"); "una" before a masculine group is reworded away. (DEC-0398, DEC-0408, DEC-0443)
- A rank written out about her takes her sex with its article and adjectives, reworded where Spanish has no feminine (doubtful forms in DEC-0445); "un %PCRank" meaning her counts; words around the %PCRank tag are reworded. (DEC-0444, DEC-0445)
- A split male line takes `PcSex` 0 last, in the highest free slot, its twin `<M>F` 1 there; `player-sex-pairs.tsv` and the `player-sex` gate hold the halves by hash, a row `draft` until `sync` accepts it. Tools read markers through `tools/tree/markers.py`. (TOOL-0389)
- The gate fails an accepted twin equal to its male line (unless its note starts "identical:"), agreeing across %PCRace or keeping a masculine article before a word it made feminine; the scan fails a twin whose verdict's Choice labels went unchanged (`tools/checks/player_sex_scan.py#twin_labels_unchanged`). (TOOL-0389)
- `split` and `unsplit` follow the engine's prev_id order, relinking only the male line's own file outside a renamed topic; `split` refuses a shape a later plugin or the file order would break. (TOOL-0395)
- A female twin carries its male line's `variety-keep`, `spell-nofix` and `link-keep` rows; `split`, `reslot` and `batch-apply` refuse a listed line, even forced, unless `--allow-protected <id>` names it. (TOOL-0412)
- `player-sex-reviewed.tsv` (only `player_sex_review` writes it) holds one verdict per spoken line of a split kind, the scan's only source. An unreviewed line fails the check set, as does a noteless none verdict on a line with a comma-set phrase a split twin feminizes (`tools/checks/player_sex_scan.py#doubted_address`). (TOOL-0424, TOOL-0463)
- A pass editing dialogue judges its spoken lines by `docs/briefs/player-sex-verdict.md`, as the sweep does (`.claude/workflows/sweep-player-sex.js`); `just run finish` writes the verdicts after apply and names the run's unreviewed lines. (TOOL-0429)
- Pass 6's done test counts only the required batches; the voice units are an optional backlog; the regular text gets no full meaning reread. (DEC-0311)

## Process

- Git is the archive: the tree holds only what is in force; the rest is deleted. One token per entry or run (sub-item `DEC-0399(3)`); a reason is written once at its widest scope; an entry is Rule, Why and Rejected. (DEC-0447)
- Log headings read `## DEC-NNNN.` and `## TOOL-NNNN.`; a live file cites an entry or run only by its token. `just cites` fails a malformed or dead token and a retired spelling outside a `<!-- history-note -->` block; `just digest` fails a log with no entry. (TOOL-0448)
- Each doc rule of DEC-0447 is a gate: a commit deleting or moving an entry, plan, brief or evidence file rewrites its inbound cites and deletes what it orphans (`just orphans`); `just sizes` fails STATUS, DIGEST or an entry over its cap (`tools/checks/sizes.py#over_caps`). (TOOL-0448)
- The build strips a key starting with "_". A choice local to one record goes in the `"_note"` of the chain's original line (only what the English and rules do not show), pinned to the lines that show it; `just notes` fails a bad pin, a note on a copy, an over-long note or one repeating a keep reason. ctx and batch-extract show notes; a batch item's `rationale` writes one. (DEC-0006)
- One record id in several plugins carries the same best Spanish in every copy; a fix is done when all agree. `just en <id>` without a type shows them all. (DEC-0011)
- No script edits a record in `spell-nofix.txt` (deliberate misspellings) or `variety-keep.txt` (archaic register); a row protects only what its comment names and only the owner removes one; listed records get hand review. (DEC-0003, DEC-0039, DEC-0313)
- Whoever rewrites a clause fixes every meaning error in it and notes those elsewhere in the line; no meaning error is out of scope. (DEC-0041)
- A title or sense decision needs the whole relevant quest or book read first, and the mechanics checked where they decide it; notes and disputes cite the decisive evidence. A sweep on an English word checks each hit's speaker and sense. (DEC-0055)
- Opus writes and verifies every prose batch; Sonnet writes only flag-driven passes; the Codex CLI is not a writer. Extract chunks right before their run; no two units of a run carry one record. (DEC-0051, DEC-0068)
- A fix routed to a twin outside its batch goes in the batch's commit, by a script with an expected-before check refusing any line with a Spanish clip. (DEC-0359)
- Restore a dropped placeholder (%PCName) by a checked direct edit, never by forcing the guard. Louis Beauchamp keeps his false starts and "barco volador"; everyone else says "aeronave". (DEC-0086)
- Each layer keeps every part under `layers/<id>/`, declared by `layer.toml`; `tools/layout.py` owns every path. `scratch/` is untracked and never cited: briefs go in `docs/briefs/` (committed before a run), plans in `docs/plans/`, an entry's files in `docs/evidence/<entry>/`. (TOOL-0369)
- `just doc-paths` fails a live doc, log entries included, that cites a path git does not track. `just spell` skips live in the layer's `spell-skip.txt`; the inherited word list holds words only. (TOOL-0369)

## Terms

- `layers/<layer>/terms/collection.json` is the one term store, with stable concept ids; a nonempty `rationale` documents a term; each decision ref is live. (TOOL-0080)
- The English settles a term; a corpus count only breaks a tie. Other translations are informative only; a rejected one goes in `rejected`. Whimsy is fine where a Spanish speaker gets it. (DEC-0028, DEC-0445)
- Every name change gets a term whose rationale says why, the retired form in `rejected`; quoting lines are swept and a topic named after it renamed. A common word lint would match inside other names gets no term. (DEC-0159)
- A prose divergence from a term closes one way: take the term, add a scoped exception (another sense, or a spelled-out shortened name), or add the plural. An exception whose reason does not describe its line may hide a second rendering. (DEC-0214)
- A term's `matching` may carry `excluded_english` (`{pattern, reason}`) or `names_only: {reason}`. Rules skip name fields, act both ways, beat an overlapping exception and fail as stale when they excuse nothing; never widen a pattern for one record; match forms must not catch a kept name. (TOOL-0080, DEC-0159)
- An English word left in Spanish prose is translated, save the loans DEC-0013 keeps (Lord, Lady, ghoul, ...) and "gólem". Prefixes join as the RAE writes them ("vicemariscal"); a typo copied from the English is fixed. (DEC-0013, DEC-0331)
- An English item head takes one Spanish word on every family ("Cofre", "Casco"; Bonemold "de hueso", in prose "pasta de hueso"); a distinct English word keeps its own ("Cómoda"). (DEC-0016)
- Coined names: a real word becomes a real word, a transparent coinage a Spanish coinage on a native pattern, "X de Y" last; opaque coinages and proper names stay; match the English register and prefer dialect-neutral words; never a real-world diagnosis. (DEC-0031)
- Spell, effect and item names are faithful first, one Spanish word per English family word on every member; flame weapons say "de llamas" on every rung, Fire "de fuego". (DEC-0152, DEC-0154, DEC-0156)
- Spell, item, creature, NPC and book-title forms are their type's terms; prose names a creature as its record does; "-lord" is "Señor" before the species; the "-slayer" family is `slayer-weapon-suffix.weapon`. (DEC-0066, DEC-0154, DEC-0155, DEC-0156, DEC-0157)
- When a later master rewrites a text, the rewrite is the source; a blanked name stays blank. Two vanilla data bugs ("Mano de Azura", "Tiro firme insuperable") stay apart from their twins. (DEC-0152, DEC-0205)
- "Magicka" is "magicka" (feminine, no plural) wherever the English says or misspells it; "magia" is magic; archaic "magick" stays. (term `magicka.attribute`)
- Oblivion the plane is "Oblivion", never "la Inconsciencia"; the mental state may be "inconsciencia". Daedra Lord is "señor daedra", Daedric Prince "príncipe daedra" (`daedra-lord.legacy`), lower case in prose. (DEC-0046, DEC-0067, DEC-0157)
- Ranks: different English ranks take different Spanish; no English word survives on a badge. The Great House ladder is Secuaz, Servidor, Juramentado, Letrado, Vocal; "Master X" is "X maestro"; other ladders are terms. (DEC-0071, DEC-0072)
- Every arch- title takes "archi-", save "arcipreste" and "arzobispo"; "supremo" renders only supreme, chief or High. (DEC-0072, DEC-0233)
- Magister is "magíster", "magísteres", lower case in prose; "gran maestro" is only Grandmaster. A retainer is "servidor", never "vasallo"; kin is "parientes"; "simpatizante" only for sympathizer. (DEC-0046, DEC-0071)
- Enforcer is "Matón" (`enforcer.class`), shared with the Camonna Tong Tough; Witchhunter "Cazador de brujas" (`witchhunter.class`).
- Outlander is "forastero/a", only for outlander/outland (lint reports other uses); foreigner "extranjero"; outsider "de fuera" or "ajeno". A guild or House steward is "administrador/a" (`steward.legacy`). (DEC-0065)
- Gold: a numeric sum is "N de oro", never "monedas/piezas de oro", save book wordings DEC-0060 keeps; "draques" only for drake; septims stay "septims". (DEC-0060)
- The months are capitalized proper names as the sMonth GameSettings show them; Frostfall is "Caída de la Escarcha". (DEC-0143)
- Killing: "murder" and "assassin" are asesinato/asesinar/asesino; plain kill is "matar", formal "dar muerte"; a Morag Tong writ killing is an execution, never asesinato. (DEC-0189)
- "fetcher" is "recadero/a" (`fetcher.slur`); "s'wit" and "n'wah" stay, lower case mid-sentence; in-world words take no italics, asterisks or quotes. (DEC-0192)
- Places and lore: the Heartland "las Tierras Centrales"; a scathe "cenagal"; Nocturnal "Nocturna"; Coldharbour "Puerto-Helado"; Ebonheart never "Ciudad de Ébano"; terms hold the rest. (DEC-0060, DEC-0297)
- Named things: "la Navaja", "el Tenedor", "la Melena" (feminine whatever the holder's sex, `mane.title`), "la Caza"; a named artifact or company with no record keeps the English capitals (`layers/core/tables/proper-nouns.tsv`). (DEC-0156, DEC-0294, DEC-0304)
- Honor is "honrar" ("glorificar" only for glorify); "Rogue Telvanni" "Telvanni renegados"; Devil "diabólico", Fiend "maligno"; Rally "Envalentonar"; a Nord reaver "asolador"; "dios-rey" (`god-king.legacy`). (DEC-0156, DEC-0185, DEC-0209, DEC-0214, DEC-0220, DEC-0222, DEC-0224)
- Phrases: "red de contrabando"; Skaal "atone" "compensar"; "Templo" only for the Tribunal Temple; "buscar un sanador"; Mephala "Tejedora de Telarañas", never bare; "Drake" "Draque", "large mug" "jarra grande", sneaking "moverme a escondidas" unless "sneak" links. (DEC-0059, DEC-0128, DEC-0214, DEC-0347, DEC-0364)
- Many renderings live in term rows only (`chieftain.thirsk` "el líder", `master.legacy`, yurta, "riscazor" and more): run `just term`, also before disputing a rendering. Per-record calls (the Lord birthsign, "Desesperanza", "Berry") are record notes.
- Single renderings: "trigo de mecha", "Reina kwama", "Bretón", "asesinato vil", "gremio de oficios", "dioses-reyes", "jefes de ciudad", "cuidador", "Pasamuros", "Su Reverendísima", "Ciudadela Portón". (DEC-0016, DEC-0031, DEC-0066, DEC-0067, DEC-0141, DEC-0293, DEC-0302, DEC-0304, DEC-0307, DEC-0313, DEC-0331)
- In their entries: "señores" for plural lords, "etapa", "guarnecer", "desprenderse de", "sanador", "los tres buenos daedra", "el sabio X", "los Transmutados", "aparición" for wraith; "Brea de tumba" is a record note. (DEC-0009, DEC-0054, DEC-0075, DEC-0076, DEC-0139, DEC-0291, DEC-0296, DEC-0299)
- Book series forms and bynames live in book entries, terms, proper-noun rows and book notes; follow a series' earlier book. (DEC-0293, DEC-0294, DEC-0298, DEC-0303, DEC-0304, DEC-0309)

## Register

- The target is neutral Latin American Spanish, Mexican usage breaking ties: "ustedes" with third-person verbs for vosotros, the `variety-lexicon.tsv` peninsular words replaced, tú the informal address to the player. (DEC-0039)
- Vosotros and reverential vos only where the English marks the archaic or sacred register (`variety-keep.txt`), never for foreigners or Imperials; in the 36 Lessons a group takes vosotros, a god or lord addressed by an inferior vos. (DEC-0039, DEC-0158)
- NPC lines and letters to the player use tú; a rank vocative does not switch to usted. Between book characters address follows the relationship the English marks, one form per ordered pair per book; honorifics take the third person, "Vuestra Majestad" only archaic. (DEC-0041, DEC-0042)
- A calque (English order, passive, possessive, article, literal idiom, verb-for-verb) is an error even when each word is right; any pass may restructure the clause to remove one. (DEC-0040)
- Coger and vale go by sense, as DEC-0041 maps them; "tomar" only for routes and payment. (DEC-0041)
- Peninsular words are `variety-lexicon.tsv` rows or their entries' rulings (coste, "pinta" for looks, enhorabuena "Felicidades", algún que otro "uno que otro", gamberros "vándalos", ...); "tipos de mala pinta" and "yegua pinta" stay; "atracar" is no row. (DEC-0041, DEC-0042, DEC-0052, DEC-0078, DEC-0139, DEC-0143, DEC-0145, DEC-0268)
- "entrar a" a place, Mexican tie-break; "often" is "a menudo" or "suele", never "seguido"; "report back" is "ven a informarme"; unarmed "a mano limpia". (DEC-0073, DEC-0075, DEC-0076)
- No leísmo: direct objects take lo/la/los/las, indirect le/les; le stays only where DEC-0047 says. (DEC-0047)
- "ya" + present perfect becomes the preterite; a bare present perfect is not rewritten in bulk. "deber de" marks supposition, "deber" obligation. (DEC-0059, DEC-0194)
- "solo" and the demonstratives take no accent, nor do the 2010 monosyllables ("guio"); every exclamative clause and tag question opens its own marks. (DEC-0049)
- "Culto Imperial" is capitalized as the organization; sewers are "alcantarillas"; a mistranslating topic id is renamed by its sense; a description or binomial is lower case, a unique named thing capitalized; compounds take the RAE one-word form; "u"/"e" go by sound. (DEC-0026, DEC-0384)
- Numbers: up to four digits take no separator; five or more are grouped in threes with a plain space ("30 000 de oro"), never U+00A0, point or comma. Years, era dates, ids, colour codes and script code never change. (DEC-0076, DEC-0077, DEC-0217)
- Where a line cannot be split by player sex (journals, scripts, settings), a word about the player is masculine; a line rewritten anyway prefers unmarked wording when as natural, keeping every topic id. Earlier neutral wordings stand. (DEC-0075, DEC-0077, DEC-0135, DEC-0139, DEC-0143, DEC-0265, DEC-0388)
- A gender the English does not mark is not added ("el alma sabia"); an English capital on a common noun is not copied ("nuestro arte"). (DEC-0295, DEC-0306)
- "muthsera", "serjo", "kena", "sera" and "sedura" are lower case as vocatives and before a name mid-sentence; a signature line or sentence start keeps the capital; the `typography` gate enforces it. (DEC-0299, DEC-0378)

## Names

- Record names use sentence case; demonyms and race adjectives are lower case in names and prose ("los dunmer"), except inside an organization's or place's name ("Legión Imperial"); `layers/core/tables/proper-nouns.tsv` holds protected phrases. (DEC-0026, DEC-0030)
- Ranks, classes, titles and member nouns are lower case in prose, before a name and in the vocative ("el maestro Aryon"); DEC-0046 lists where capitals stay. A hyphen is no sentence boundary: "lord-mago". (DEC-0046, DEC-0233, DEC-0298)
- A rank greeting names the Faction record's rank, lower case after a comma; the Morag Tong is feminine; Redoran's ranks are "Padre/Hermano/Primo de la Casa de Redoran". (DEC-0219)
- An NPC label keeps a leading title's capital ("Duque Vedam Dren"), while prose lowers it. Generic labels are sentence case and follow the record's female flag ("Aventurera muerta"). (DEC-0046, DEC-0155)
- "Lord X" and "Lady X" are titles with no article, in prose and names; "lord" as a common noun or house rank is lower case; "the Lord and Lady" alone is "el señor y la señora". A bare or possessive "Lord" for Dagoth Ur is "señor", the Awakened Lord "el señor despertado de la Sexta Casa"; "Lord Dagoth" keeps the capital. (DEC-0009, DEC-0046, DEC-0313, DEC-0317, DEC-0347, DEC-0373)
- "The Most Blessed Lady Almalexia" is "La Santísima Almalexia"; "Bendita" before Almalexia is a capitalized title, with the article in running prose, without it in a list or title. (DEC-0253, DEC-0317)
- Case: a word naming one unique thing, or a byname standing for a name, is capitalized ("Imsin la Soñadora"); a group member, rank or description is lower case; a one-word topic id keeps the English capital. (DEC-0185, DEC-0373)
- A name a clipping list shows fits the narrowest one in shipped-font pixels; faction ranks stop at 31, other names have no limit. Only an over-budget name is shortened, by upstream's rungs, never by another head noun, "d" for "de", a cut word or a one-letter abbreviation. (DEC-0025)
- A potion is "Poción de" and its GMST effect, its grade feminine; with no width budget it never drops "Poción de" or abbreviates. A Sanguine item's adjective agrees with its effect, so it holds the Spell name verbatim; "sanguíneo/a" is lower case. (DEC-0015, DEC-0030)
- An "X Slave Key" is "Llave de esclavos de X"; in prose, "la llave de los esclavos". (DEC-0458)
- Lower case in prose: compass points, Propylon, Santo, Ordenanza, Skaal, magic schools, devotional Maran/Merisan/Stendarran, "dinastía"/"familia" before a dynastic name, "el distrito de X", the prophecy's trials, and the nouns the entries name. (DEC-0030, DEC-0049, DEC-0073, DEC-0077, DEC-0078, DEC-0250, DEC-0264, DEC-0290, DEC-0296, DEC-0373)
- Capitals kept: the proper-noun rows (San/Santa, Casa, ...), "Casas", "Grandes Casas", "Tribunal", "Nueve Divinos", "el Gremio" for a named guild, "el Aquelarre" for the Coven, "las Siete Visiones". (DEC-0030, DEC-0066, DEC-0156, DEC-0264, DEC-0296)
- A god's epithet in descriptive apposition is lower case ("Julianos, dios de la sabiduría"); a byname standing for the name keeps capitals ("la Señora de la Misericordia"). The proper-noun table lists bynames, not appositions. (DEC-0244)
- Bynames and epithets go by sense, Nord and Argonian ones as hyphenated compounds; a gang nickname follows the personal name; a personal epithet keeps capitals and takes the article ("Bronrod el Rugiente"); Breech-Star stays. (DEC-0155, DEC-0335)
- A name cited in prose follows its record's current name field, even against the table; an English misspelling or editor id gives way to the name the player sees; a name misspelled once in a series takes the series form. (DEC-0052, DEC-0058, DEC-0073, DEC-0299, DEC-0304)
- Kept in English: Juicedaw, Straw, Darkmoor, Berry, the Barenziah 4 pun names (no glosses); a pun that cannot carry over is lost, not replaced. "Miner" Arobar is a given name. (DEC-0133, DEC-0303, DEC-0313)
- "wise woman" follows the English case line by line; Class names stay "Mujer sabia". The seven graces are proper names with both content words capitalized ("la Gracia del Valor"); praise of the quality in the player stays lower case. (DEC-0186, DEC-0318)
- Proper-noun rows hold phrases such as "El Lord Loco" and "¡Lord, Madre y Mago!"; "Viejo aleta azul" follows its record; "Club del Shalk Negro" may stay lower case in prose. (DEC-0133, DEC-0342)
- "tsaesci" as a people is lower case, the land capitalized; "'Diez-Lenguas' Weerhat" keeps its quotes where the English has them, while spoken lines write the topic id. (DEC-0030, DEC-0356)
- One letter writer repeating an English formula repeats one Spanish formula ("Atentamente,"; "Dear Sir," "Estimado señor:"). (DEC-0302)
- The Tribunal "Hand X" NPCs are "Mano X", the order "Manos de Almalexia"; an Activator with the Hlaalu banner mesh is "Casa Hlaalu". Hetman Abelmawia is "Cacique Abelmawia" as a bare signature, lower case in a phrase. (DEC-0298, DEC-0331, DEC-0335)

## Topics and links

- Rename a topic id only with `tools/edit/rename_topic.py`; class, race and faction filters stay. Once every English info sits under the Spanish topic, one DELETED Dialogue record, placed as DEC-0004 says, deletes the English original. (DEC-0004)
- Spanish dialogue links exactly the topics its English links. `layers/core/links.tsv` is the link manifest and the one list of link exceptions, per line, hand-edited from `check` output, never cleared by a reseed. (DEC-0173, TOOL-0301)
- Every topic the English makes learnable stays so through the spoken line the English uses, never by an AddTopic or a keep row; every AddTopic names a live topic. A topic with no English counterpart that fits no DEC-0348 exception is removed. (DEC-0300, DEC-0348)
- OpenMW links a topic id wherever it starts a word, nothing checked after it, and only for an NPC who answers it; painting teaches it. So an id inside a longer word links half of it, and a prefix id loses its link inside a longer id. (DEC-0064, DEC-0075, DEC-0235)
- A problem ordinary-word id is renamed: a place or item to a qualified id ("ruinas de Vas"), a verb or fragment to a noun phrase its responders say ("deberes"), as is a misspelled id. An id linking its own concept or inflections stays, as does "salud" inside "Saludos". (DEC-0054, DEC-0064)
- A renamed id is said by every line the English links, the teaching line first; a journal only where it says the same thing. An id the English over-links alike stays; a clash with an unrelated verb is fixed in the line; the id fixes the term over a better word. (DEC-0064, DEC-0075)
- Speaker test: a topic no possible speaker of the line answers never links, so its phrase need not be kept. Sanctioned drops: links born of mistranslations or typos, common-word accidents, ids a longer live topic subsumes; an accidental or upstream-mistranslation link never outranks fidelity. (DEC-0054, DEC-0067, DEC-0076, DEC-0077, DEC-0078, DEC-0128, DEC-0133)
- A Spanish-only stray link is reworded only if a real NPC can say the line and answer the topic; pick no synonym that is an id the English does not link ("ancestros", not "antepasados"). A topic that reached prose under another name takes the prose's form. (DEC-0224, DEC-0235, DEC-0336)
- Fix a topic an inverted mark blocks by rewording (verb first, a lead-in, a moved vocative), never by punctuation tricks; a homonym the English does not link gets a `link-keep.tsv` row. `just links` is the optional diagnostic. (DEC-0150)
- Topic ids take sentence case after the English id's own first capital, title ids included. (DEC-0185, DEC-0356)
- One Spanish topic per English topic across the masters; a Spanish info keeps its English id and prev/next. An untranslated or untaught duplicate folds into its partner; a split stays only if each topic is reachable and no NPC answers both. (DEC-0176)
- Books, quest names, DELETED topics and Voice lines never carry links; `protect.links_text` and `Vocabulary.add` skip them. (DEC-0042, DEC-0078, DEC-0133)
- A speaker-sex copy also uses the links.tsv rows of the line it copies, down its chain (`tools/links/topic_collisions.py#copy_owners`); an info aligned by its own id needs its own. A twin's English is its male line's even after a look-alike neighbour of the other speaker sex (`tools/tree/align.py#copy_source`). (TOOL-0276)
- Settled topic ids: "vampiros de ceniza" (term row), "centurión araña", "fe verdadera", "esclava" and "esclava fugitiva" (teaching-line notes), "Necio de Azura", "desvelo eterno", "mi única amiga", "lugares altos", "este asunto", "unirte a X", "las Manos". (DEC-0064, DEC-0073, DEC-0141, DEC-0173, DEC-0300)

## Dialogue

- Twins with the same English match whole: every copy of a drifting line takes one wording chosen against the English, terms and required topic ids, never by majority; copies that must differ get a `twins-keep.tsv` row. Voice lines too, sounds apart. (DEC-0056, DEC-0258, DEC-0364, DEC-0455)
- Fillers that track English tokens (realmente, "Oh,") are thinned to one per paragraph, never two in a row, save a fussy speaker's tic; a repeated emphatic is parallelism. (DEC-0049, DEC-0052)
- Keep what the English promises even if the script does it differently; add no specifics it does not state. A hedge stays a hedge; an agentless passive stays agentless. (DEC-0109, DEC-0128)
- "el Nerevarine" takes the article in third person, none in the vocative. Sotha Sil is male. (DEC-0049, DEC-0331)
- The vocative "stranger" is never "extraño" or "forastero": "viajero/a" by default, else a DEC-0065 word for the setting or mood, or none; the third-person noun stays "un extraño". (DEC-0065)
- A sex-Any line in which the speaker describes themselves and women say it is split: the original filtered Male, then a Spanish-only Female copy changing only the words about the speaker, every topic id kept; other word pairs go in `twins-sex-words.tsv`. Any other line without a speaker-sex filter takes no gendered word about the speaker. (DEC-0076, DEC-0274, DEC-0277)
- A Voice line whose filter fixes the player's sex follows it ("¿Sí, señora?"). (DEC-0359)
- A %Faction line with no faction filter reads "la facción %Faction"; filtered copies keep "del/de la %Faction". (DEC-0347)
- A Spanish line overriding a master info reuses its id, or adds a second line; a live twin beside a DELETED stub keeps its ids; a Tribunal info Bloodmoon re-saves carries one id in both. (DEC-0178, DEC-0351)
- A Choice button granting a spell carries its name in sentence case, save shrine cures; a title inside a Choice literal takes single quotes; "Nevermind" is "Olvídalo." (or "No me interesa." where the quest uses it); other buttons end with a period only where the English does. (DEC-0333, DEC-0339, DEC-0454)
- Blessings take the subjunctive ("Que los Nueve te concedan sabiduría"); "¿Dónde vas?" is accepted. (DEC-0342)
- Fixed formulas ("No sé de qué me hablas", ...) live in their entries and hold in every copy. (DEC-0056, DEC-0062, DEC-0063, DEC-0066, DEC-0073, DEC-0074, DEC-0078)
- Idiom rulings: "sino que" for "but rather", "rumbo a" not "camino de", no Rioplatense "igual" or "te hablo"; "me agradeció que" and "me dio las gracias por" are both fine. (DEC-0128, DEC-0139, DEC-0141)
- Character lines (Crassius Curio, the museum, Denegor's stutter, Bergljot's slur via a spell-allow row, Engar, Eno Hlaalu's "cinto") are settled in their entries. (DEC-0053, DEC-0055, DEC-0077, DEC-0128, DEC-0258)

## Voice

- Never change the text of a line with a generated Spanish clip (a key in `layers/core/voice/provenance.json`); list it. Say branches playing one recording share its wording. The owner makes every clip; when a line and its clip disagree, the text wins and the clip and its provenance entry go. (DEC-0341, DEC-0399)
- A voiced female twin plays its male line's path (its Spanish clip, else the English) until the owner voices it on its own `F` path; only a clip a line owns must say its text. (DEC-0399, DEC-0415)
- The game opening is plain and curt ("Levántate. Eso es. Estabas soñando. ¿Cómo te llamas?") and is the reference for the Spanish audio. A Say subtitle keeps one sentence per English sentence. (DEC-0135)
- A subtitle that writes a sound keeps a Spanish onomatopoeia ("¡Bah!"), and carried-over grunts stay. A stage direction stays a direction, one Spanish form per English form. On a line with no clip, English interjections take Spanish forms ("em"). (DEC-0194, DEC-0331, DEC-0360)

## Books

- Book dialogue uses the raya with Spanish punctuation, tag outside; quoted speech in NPC lines takes straight double quotes, never single; speech after narration in a book paragraph takes the raya or double quotes. (DEC-0049, DEC-0144)
- Heading lines follow names' sentence case; bylines, datelines and ALL-CAPS headings stay. A title line repeats its name field in full unless the English heading differs; Spanish titles drop the English article. (DEC-0044, DEC-0049, DEC-0143, DEC-0291, DEC-0294, DEC-0296, DEC-0298, DEC-0303)
- Book names: sentence case, sense from the book, one shape per document kind, a series with a comma and "vol."/"cap."; a name over its width budget shortens by DEC-0157's rungs, per name; a Spell scroll carries the spell's name. Never "Per." or a mangled spell name. (DEC-0025, DEC-0157)
- A cited work title is sentence case in straight double quotes (never curly or «»), needed article outside; a thing in the world keeps its capitals, laws and charters take capitals unquoted ("Ley de Gremios"), and labels take no quotes. (DEC-0049, DEC-0356)
- Identical English gives identical Spanish across books; a gendered variant differs by gender alone. A book quoting another record or reviewed line takes its Spanish and capitals; a dialogue twin may differ only where links bind it ("Cantón Extranjero"). (DEC-0143, DEC-0291, DEC-0293, DEC-0294, DEC-0298, DEC-0299, DEC-0304)
- A list line in an invoice, contract or recipe is no heading: its item part follows the item record's name, the rest sentence case; materials the English writes in lower case stay running text. (DEC-0188, DEC-0296, DEC-0309)
- Sermons close "El final de las palabras es ALMSIVI" (sermon 18 "El final del mundo"); the 36 Lessons keep one word per image, a sermon repeating another's English takes its wording, and sermon records are hand-edited only. (DEC-0144, DEC-0158, DEC-0186, DEC-0336)
- Verse keeps literal fidelity, rhyming only when it comes free. Daedric-font inscriptions are capitals ("¡AY DE TI!"); a vocative epithet in an incantation fronts its adjective. The era format "426 3E" stays; 2920 datelines read "10 de Caída de la Escarcha, 2920". (DEC-0049, DEC-0144, DEC-0283, DEC-0356)
- Formula families (deeds, guild charters, city guides, the Dwemer manual frame) are fixed in their entries, the yearbook layout in bk_yellowbook426's note; a document of one family repeats the others' Spanish. (DEC-0296, DEC-0298, DEC-0299, DEC-0304, DEC-0309)
- `bk_Yagrum's_Book` and `bk_Artifacts_Tamriel` share one text from the artifact list on. The Saryoni grace texts and the shrine MessageBoxes are edited together. (DEC-0316)
- Typography: a signature "-- Name" is "—Name"; an unpaired " -- " break is "..."; quoted thoughts take straight double quotes with the period outside. (DEC-0313, DEC-0375)
- The Stranger prophecy reads alike in books and dialogue, subjunctive after a future "cuando". "pesado" for tedious; "la Morag Tong" is feminine. (DEC-0143, DEC-0144, DEC-0296)

## Journal

- Quest titles: an English gerund or imperative is a Spanish infinitive ("Recoger jalea de scrib"); "Hortator" is "Adalid" in titles too; grace quests read "Templo: Gracia de X". Journal events take the preterite, the present perfect only for a current state. (DEC-0133, DEC-0318)
- Journal flags differing from vanilla are deliberate; never add a second entry at a used index. (DEC-0208)
- Two DialogueInfo scripts (TT_Compassion, TT_FalseIncarnate) keep a fixed journal index with `esm-drift-keep.tsv` rows, the only exception: a master write to a missing index. (DEC-0348, DEC-0350)

## UI and l10n

- Engine UI strings, in `layers/core/assets/l10n/<Context>/es.yaml`, take the forms common in Spanish software menus, exempt from the LatAm target that binds `layers/core/plugins/`. (DEC-0145)
- `just l10n` checks the files against the pinned en.yaml (`tools/checks/l10n_check.py`); `just spell` and `lint` read their values, ICU syntax blanked, `variety` does not. (DEC-0145)
- A GMST-covered l10n key copies its GameSetting's Spanish, other keys sentence case; other renderings are in DEC-0147 and `docs/evidence/145/20260909-l10n-term-table.md`. `sDifficulty`, `sEasy` and `sHard` must exist in the GameSettings. (DEC-0145, DEC-0147)
- GameSetting strings take sentence case; `sKeyName_*` and the start-cell settings are kept; `sDefaultCellname` is "Tierra salvaje". Persuasion and refusal titles ("s" + topic id) are translated. (DEC-0178, DEC-0184)
- Engine-read values: `sMagicCreature01-03ID` and sMagicFabricantID keep creature ids; sLevelUpMenu1 is "Has subido al nivel" with no trailing space. Summon effects take the "Invocar"/"Llamar" style. (DEC-0200)
- Tutorial text uses LatAm input words ("presiona", "haz clic"); a controller is "control", never "mando"; the mouse is "ratón" (`mouse.ui`). (DEC-0135, DEC-0335)
- The class quiz is a present-tense scene in tú; each answer stands alone (OpenMW shuffles them), a question where the English asks one. Levels 5 and 9 share one text. (DEC-0139)
- Labels: the Enchant skill "Encantamiento", the menu "Encantar"; Willpower "Fuerza de voluntad"; Armor Rating "clase de armadura"; abilities "Rasgos" (`abilities.ui`); visible GameSettings are Spanish ("Preferencias"). (DEC-0186, DEC-0221, DEC-0335, DEC-0364)
- A description family reads as one wording; DetectAnimal uses the Calm/Frenzy list words and "todos los tipos de monstruos". (DEC-0359, DEC-0364)
- Armor side labels are "izq."/"der."; gloves, artifact names, Choice menus and price lines spell the side out. (DEC-0310)

## Cells

- Prose, topic ids and signs naming a place use its cell label's words; a wrong label is fixed by renaming the cell (`rename_cell.py`), one place one name. Prose and signs keep natural word order ("la Tesorería Hlaalu"); a manor is named as its cell does. (DEC-0014, DEC-0333)
- A cell whose English is a bare proper noun keeps it; a generic head noun is translated. Cell names are title case, "de(l) + title-holder" keeps its capital. (DEC-0187)
- A cell id covered by an English filter, GetPCCell or ShowMap prefix starts with the Spanish of that prefix, then ", <Parte>" ("Vivec, Hlaalu, Tesorería"); a Spanish filter covers exactly the cells its English covers. Dwemer ruins read "<Nombre>, Ruinas". (DEC-0236)
- A sign or banner names its cell verbatim with the cell's capitals; a Vivec canton sign takes natural order; enchanter banners say "Encantador", a woman's banner the feminine. Banners naming the place another way keep their form. (DEC-0014, DEC-0333)
- Never delete an English-named cell file. DELETED records delete, by RefNum, every live vanilla reference of a renamed cell across plugins; an expansion's reference needs a stub in its own plugin re-declaring the Spanish clone, compared as the union of every plugin's record. (DEC-0162, DEC-0351)
- Cell forms such as "Salón de la Compañía del Imperio del Este", "Barracones" or "Aposentos Comunes" by what the room is, and "Bella Helas" are fixed in their entries and rows; a cell word must not paint a wrong topic. (DEC-0129, DEC-0333, DEC-0335)

## Build and tooling

- `layers/core/plugins/` is the only source; git history (fc08b69d) holds the upstream plugins; parity is against the GOG masters. (TOOL-0358)
- An overridden record starts from the last master's version and changes only translatable text, in a script only `Script.text` literals and names (`docs/GUIDELINES.md#what-never-changes`). Only the Morrowind plugin overrides a base-game record; no live journal or info id changes. DialogueInfo identity is (type, id, topic). (DEC-0045, DEC-0200, DEC-0202, DEC-0316)
- Layers: the Spanish plugins in `layers/core/layer.toml` are the core layer; a child layer declares one parent; a changed field takes the child's term scope (`tools/tree/provenance.py#resolve_fields`). (TOOL-0369)
- Source filenames keep Spanish letters (`tools/tree/split.py#safe_name`). The Morrowind.ini text is `Ini` records in `layers/core/ini/Morrowind.json`, packed back by the build (`tools/build/ini_text.py`).
- `align.py` publishes each file atomically and `ctx` drops a candidates sidecar from another snapshot: rerun alignment after an interruption.
- `just voice-ui` voices lines by tone, reviews unheard clips and the grunts fill marks, plays a voice's training audio; `just voice-clone` and `voice-fill` clone banks (a tone may get its own voice) and fill them to a credit floor (`tools/voice/`); `voice-stale` follows voiced-line edits. (TOOL-0470, TOOL-0474, TOOL-0475, TOOL-0476, TOOL-0477, TOOL-0478, TOOL-0479)
- `voice-text` holds a voiced line to its own clip's text as `voice-stale` reads it, keeps in `voice-text-keep.tsv`; a twin on its male line's path to nothing, on its own to its `F` clip, twins of one recording to one text; each provenance entry a mark or a `review`ed clip (`tools/checks/voice_text.py`). (DEC-0399, DEC-0415, TOOL-0471)
- `just voice-drop` deletes a clip not saying its line's text. Promoting a twin's clip moves it to its `F` path, deleting it moves it back; `player_sex unsplit` drops a removed twin's own clip unless another line plays it. (DEC-0399, TOOL-0473)
- `rename_topic.py` writes the DELETED stub, refuses a live English id without `--force`, rewrites `topics.tsv`, `links.tsv` and keep rows (`rename_cell.py` too) and re-hashes synced pairs, in mod layers below too; `--english` renames one of two sharing an id. (TOOL-0301, TOOL-0369, TOOL-0468, TOOL-0488, TOOL-0502)
- Batch round trip: links.tsv rules spoken links (`links_new`, `unprotect`; a mod layer drops parent rows by note, rows follow moved text), whole-word `protect` the rest; apply ignores ctx `context`. (TOOL-0325, TOOL-0327, TOOL-0493, TOOL-0496)
- `batch-extract` takes a DialogueInfo as `<id>@<topic>` and skips a female twin whose pair is accepted when only scan rows name it; `spell-batch` checks a Choice item's shown strings; `just run finish` fails and applies nothing when it cannot run (`tools/edit/batch.py`, `tools/runs/run_loop.py#spell_report`).
- Every link tool matches topic ids as OpenMW's KeywordSearch does (`tools/tree/protect.py#trie_matches`); a reference text counts only its whole-word links. (TOOL-0142)
- A run is `just run prepare`, the workflow, `finish`, then `finish --apply`, refused while a chunk is blocked, a dispute open or verdicts unwritable. `finish` is the only apply for a file with verdicts, accepts the draft pairs and the pairs it edited on both halves, and drafts the `(RUN-A###)` subject. (TOOL-0345, TOOL-0429, TOOL-0452, TOOL-0457)
- Spellchecking asks `hunspell -l`, never `-a` (`tools/checks/spell.py#ask`).
- Nix pins the Rust CLIs; `nix develop` is the only setup step (`README.md#setup`).
- A variety lexicon row needs no code change: `tools/checks/variety.py#any_of` builds the prefilter from the rules. "achís" is on the vosotros stop list. (DEC-0194)
- `tools/edit/sentence_case.py#sign_names` exempts an Activator named as its cell's sign; a shortened sign takes a `name` row in `layers/core/tables/case-exceptions.tsv`, and lint fails a `name` row no Spanish name equals. (DEC-0333, TOOL-0181)
- `batch-apply` skips the variety gate only under a note "keeps archaic register: <why>", and refuses a pair left alike unless a note starts "unsplit:" or "identical:". (TOOL-0465, TOOL-0466)

## Checks

- A check passes on its exit code and its summary counts at the runner's thresholds; a later success erases no failure. `ratchet.tsv` pins counts not yet 0, failing above or below; `just ratchet` rewrites them. (TOOL-0087)
- Gates at 0: the thresholds of `tools/checks/runner.py#metrics`. `lint` also fails a lone "d" in a name and a name over its list's pixel budget (`layers/core/tables/font-widths.txt`, pinned to the shipped TTF's hash); `glyphs` a character the shipped font lacks. (TOOL-0087, TOOL-0301, TOOL-0374)
- `typography` (`tools/checks/typography.py`) gates marks, spaces, quotes, capitals, numbers, placeholders and the other forms it lists. `topic-graph` (links both ways against the English), `topic-collisions` (accidental Spanish links, minus links.tsv) and `links` are diagnostics. (TOOL-0301, TOOL-0464)
- `tools/tree/keeps.py` reads every TSV exception file; a stale row fails, save in `variety-keep.txt` and `spell-nofix.txt`. A row is for a finding that is no fault, never for unfinished work. (TOOL-0181)
- The pre-commit hook runs no check: `tools/checks/runner.py#commit_gate` accepts a commit only if the tree equals the index and has a passing full receipt; `SKIP_CHECKS=1` bypasses. (TOOL-0369, TOOL-0391, TOOL-0440)
- `just check` aligns once and runs each check once, in the order and parallelism of `tools/checks/runner.py#commands_for` and `tools/checks/runner.py#jobs_for`; public recipes align alone; a new check waits for `align` by default.
- An interruption ends every live check. A failed check prints its two logs, player-sex-scan also its lines (`tools/checks/runner.py#failure_lines`). Unit tests run one module per worker, longest first (`tools/checks/unit_tests.py`), passing only if every module loads and passes; a test writes only in its temp folder.
- Checks read English dumps and plugins through `tools/tree/english.py#load` and `tools/tree/shared.py#parsed`, never `json.load`; a speed-up changes no metric, ratchet row, log or report. (TOOL-0405)
- Reuse never verifies a commit: `just check-quick` reuses for feedback only; the commit gate and `--ratchet` refuse a receipt with a reused row; a reused row needs every input byte-identical to a passing executed run (`tools/checks/cache.py`). (TOOL-0440)
- `just run finish` runs `just spell-batch` on a run's verified text before apply; add a researched allowance, never weaken accurate Spanish; a `spell-allow.txt` row lives only while used, its reason describing its hits. `just spell` splits at a literal `\n` (`tools/checks/spell.py#tokens`). (DEC-0331)
- `coverage` reads a missing record as untranslated and gates every live field of either language; an English Script showing the player text needs a Spanish override or a `coverage-keep.tsv` row saying why it is dead (`tools/checks/coverage.py`). (DEC-0178, DEC-0202)
- `esm-reverts` checks every non-text value against the masters (keeps in `esm-drift-keep.tsv`); `cell-stubs` fails missing and orphan deleted RefNums (`tools/checks/check_esm_reverts.py`, `tools/checks/check_cell_stubs.py`).
- `cell_refs.py` checks every cell argument names a live cell (a bare multi-word one by its first word only where the engine compiles it), running English records included; `rename_cell.py --repair` fixes dead names. `cell_parity.py` compares each Spanish cell value with its English per role and live copy, keyed through `topics.tsv` (`tools/checks/`).
- `twin_drift.py` holds one English line said two ways at 0 (per speaker, per topic if speakerless, Voice apart, script literals by English), excusing gender agreement, Voice sounds (`#is_bark`), the %Faction article, `twins-keep.tsv` rows, `twins-sex-words.tsv` words between sex-split halves; on shown text, female twins apart. (DEC-0258, TOOL-0453, TOOL-0456)
- A script literal also matches a Journal, GameSetting or Book that repeats its English as a line or quote (`tools/checks/twin_drift.py#record_pairs`). `lint` fails a word of a multi-word Npc name lowered where the English capitalizes it; a `proper-nouns.tsv` row fixes it (`tools/terms/glossary.py#lowered_names`). (TOOL-0459, TOOL-0460)
- `speaker-sex` fails a spoken line a woman can say and reach that describes its speaker in the masculine ("soy el", "-o" words, ...); exceptions in `speaker-sex-keep.tsv` (`tools/checks/speaker_sex.py`). (TOOL-0462)

## Release

- `just release` ships loose files, no BSA or `openmw.cfg`: `LEEME.txt` (OpenMW 0.51 minimum) and `pegar-en-openmw.cfg`, a marked block to paste at the end of openmw.cfg with a `data=` placeholder and the `content=` and `fallback=` lines (`tools/build/fallback.py#TEXT_KEYS`: ini text keys only, a missing key failing the build); no `config=` chaining (README.md#players).
- The default font is `layers/core/assets/Fonts/TES3ES_Cards.*` (the paste block's last `fallback=`), rebuilt byte for byte by `just font`; `just glyphs` requires every character of the text, Daedric-face spans aside, in its cmap and Codes. Never drop "¿" or "¡". (TOOL-0374)
- The version lives in `layer.toml`; a release starts with a bump and writes `release/<release>-<version>.zip`, its folder unversioned. `just bsa` packs the tracked asset overrides for the custom engine only (`justfile#bsa`). (TOOL-0369)
- A Spanish plugin is its English plugin's name plus " (es)" (`Morrowind (es).esp`), as are its directory and companions; `content=` lines are unquoted. (TOOL-0370)
- The release ships `layers/core/assets/l10n` (DEC-0147). Own text CC BY-NC-SA 4.0, code MIT; `LEEME.txt` credits the upstream text and AI voices; a public release ships only own art. (DEC-0469)
