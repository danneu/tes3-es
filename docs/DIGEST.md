# Digest

<!-- history-note -->
> This file holds only what is in force. Superseded entries and older
> wording are deleted; git keeps them. Find an entry with
> `git log -S DEC-0417`, a run with `git log --grep RUN-A385`, and old
> wording with `git log -S "<phrase>" -- <file>`. Commits before
> DEC-0447 spell these `## 417.`, `DECISIONS 417` and `A385`.
<!-- /history-note -->

The live rules of both logs by topic, each line citing its
entries; the logs hold the why. `just digest` checks the
cites.

## Scope

- Target: GOG's vanilla Morrowind GOTY, end to end; then mods, each its own 1:1 plugin. (DEC-0348)
- Plugins carry only the translation: non-text values equal the masters, save DEC-0348(3); info order changes only where a prev_id contradicts the English. (DEC-0348, DEC-0351)
- Base-game slips are `errata.tsv` rows built as erratas, never core edits. An Npc, Creature or Spell row changes one `objects.py` field, flag bit or added spell effect, a Cell row one interior reference's key, its old value tied to the master; unknown ids, no-ops and an NPC's mismatched sex, head and hair fail. (DEC-0431, DEC-0626, TOOL-0476)
- A slip needs evidence (script comment, siblings, other races' clips, an object's id, name or mesh, an engine rule), read against the setting scripts and the first-match rule. No row makes a line unreachable; a repeated pattern goes to the owner. (DEC-0433, DEC-0475)
- PfP object patterns ruled slips: service NPCs offer what their trade line promises; Ald Daedroth Ordinators; Sorkvild a Necromancer; siblings' disease scripts and sounds; nolore for lore-blind cultists and prisoners; factions an NPC's lines or peers need. (DEC-0552)
- Nude-player greetings a race's disposition-0 nude line shadows stay unreachable. (DEC-0553)
- Fixes go in a Spanish PfP layer. `pfp-leads.tsv` holds each lead's version, hash and verdict; `errata-build` checks each errata row's `pfp` column, its fate on PfP. (DEC-0473, DEC-0477, TOOL-0471, TOOL-0556)
- `pfp-leads` fails a note quoting Spanish its line no longer holds, save the topic id. (TOOL-0551)
- Each zip ships its errata, `<name> - correcciones extra (es)`, built on each record's last definition in its chain; a mod's re-carries core's records it defines. A record and its twin take the rest of their fix or all yield. (DEC-0534, TOOL-0645)
- `errata-base` rejudges each errata: a carried record changes only its rows' parts and bits, each holding its fix; exactly DEC-0534(2)'s records and twins are carried; each DIAL and cell head is the last definition's. (TOOL-0535, TOOL-0627)
- `errata.py` copies each logged line from core and changes no text, identity, order or `flags`, save a script delimiter fix. A null was adds a quest flag or a data-tied filter in a free slot; a null now drops a flag; PcSex takes the top slot. (DEC-0431, DEC-0434, DEC-0472, TOOL-0389, TOOL-0467, TOOL-0474)
- Deliberate English (engine ids, in-world languages) stays, its reason in a permanent `spell-allow.txt` section; "untranslated" holds only pending work. (DEC-0012)
- Repair English slips, journals included, by evident intent; a slip in a fact alone stays unless the sentence contradicts itself or misdirects the player. (DEC-0067)
- Topic, Greeting, Persuasion and Voice lines gendering the player get a female twin after the male line (PcSex), gated so no half changes alone; a line only she hears that loses a topic id carries `@word#`. (DEC-0388)
- To her: "la Encarnada", "la Elegida", "la Nerevarine", "señora", "hermana"; prophecy texts and %PCRank keep their form. Speaker-sex pairs split as four-way chains; a six-filter line is reworded neutrally, or `full-slots` on a mod's shared clip. (DEC-0388, DEC-0390)
- Agrees with her: a bait meant for her, a bark at her not naming Nerevar, a comparison or group counting her, an adjective on "te" in advice; nothing agrees across a rank tag or %PCRace, made a form of address. (DEC-0393, DEC-0398, DEC-0443)
- Stays masculine: an "another" still to come, the speaker's mixed following, a task noun after "de" (not "como"); "una" before a masculine group is reworded away. (DEC-0398, DEC-0408, DEC-0443)
- A rank written out about her takes her sex, reworded where Spanish lacks a feminine; "un %PCRank" meaning her counts; words around the tag are reworded. (DEC-0444, DEC-0445)
- A split male line takes `PcSex` 0 last, in the highest free slot, its twin `<M>F` PcSex 1 there; `player-sex-pairs.tsv` and the `player-sex` gate hold the halves by hash, a row `draft` until `sync`. (TOOL-0389)
- The gate fails an accepted twin equal to its male line (unless noted "identical:"), agreeing across %PCRace, or with a masculine article before a word it made feminine; the scan fails one whose verdict's Choice labels went unchanged. (TOOL-0389)
- `split` and `unsplit` follow the engine's prev_id order, relinking only the male line's file outside a renamed topic; `split` refuses a shape a later plugin or file order would break. (TOOL-0395)
- A female twin carries its male line's `variety-keep`, `spell-nofix` and `link-keep` rows; `split`, `reslot` and `batch-apply` refuse a listed line, even forced, unless `--allow-protected <id>` names it. (TOOL-0412)
- `player-sex-reviewed.tsv`, written only by `player_sex_review`, holds a verdict per spoken line of a split kind, the scan's only source; the checks fail an unreviewed line, and a noteless none verdict where a split twin feminizes a comma-set phrase. (TOOL-0424, TOOL-0463)
- A pass editing dialogue judges its spoken lines by `docs/briefs/player-sex-verdict.md`; `just run finish` writes verdicts after apply and names lines left unreviewed. (TOOL-0429)
- Every voiced line gets pass 6's review, in one run, with every line that must match it, before the rest of the banks are voiced; regular text gets no full meaning reread. (DEC-0544)

## Process

- Git is the archive: the tree holds only what is in force; delete what is superseded, resolved, orphaned or done. One token per entry or run (`DEC-0447`, `RUN-A392`, sub-item `DEC-0399(3)`); a reason is written once, at its widest scope; an entry is Rule, Why, Rejected. (DEC-0447)
- Log headings read `## DEC-NNNN.` and `## TOOL-NNNN.`; live files cite entries and runs only by token. `just cites` fails a malformed or dead token, and a retired spelling outside a history-note block; `just digest` fails a log with no entry. (TOOL-0448)
- Moving or deleting an entry, plan, brief or evidence file rewrites its cites and deletes what it orphans (`just orphans`); `just sizes` caps STATUS, DIGEST and entries. (TOOL-0448)
- Keys starting with "_" are editor-only, stripped at build. A choice local to one record goes in its `"_note"` (only what the English and rules do not show) on the chain's original line; an item's `rationale` writes it; `just notes` checks them. (DEC-0006)
- A record id in several plugins carries one best Spanish in every copy; a fix is done when all agree; `just en <id>` shows them. (DEC-0011)
- No script edits a record in `spell-nofix.txt` or `variety-keep.txt`; a row protects only what its comment names, only the owner removes one, and listed records get hand review. (DEC-0003, DEC-0039, DEC-0313)
- Whoever rewrites a clause fixes its meaning errors and notes those elsewhere in the line; no meaning error is out of scope. (DEC-0041)
- A title or sense decision needs the whole quest or book read and the deciding mechanics checked; notes and disputes cite the decisive evidence. A sweep on an English word checks each hit's speaker and sense. (DEC-0055)
- Opus writes and verifies prose batches; Sonnet writes only flag-driven passes; the Codex CLI is no writer. Extract chunks right before their run; no two units of a run share a record. (DEC-0051, DEC-0068)
- A fix routed to a twin outside its batch goes in the batch's commit, by a script with an expected-before check that refuses a line with a Spanish clip. (DEC-0359)
- Restore a dropped placeholder (%PCName) by a checked direct edit, never by forcing the guard. Louis Beauchamp keeps his false starts and "barco volador"; everyone else says "aeronave". (DEC-0086)
- A layer keeps its parts under `layers/<id>/`, declared by `layer.toml`; `tools/layout.py` owns every path. `scratch/` is untracked, never cited; briefs, plans and evidence live under `docs/`, a brief committed before its run. `just doc-paths` fails a live doc citing an untracked path. `spell-skip.txt` lists what `just spell` skips; the inherited word list holds only words. (TOOL-0369)

## Terms

- `layers/<layer>/terms/collection.json` is a layer's one term store, with stable concept ids; a nonempty `rationale` documents a term; decision refs must be live. Run `just term` before disputing a rendering; many live only in term rows or record notes. (TOOL-0080)
- The English settles a term; a corpus count only breaks a tie. Other Spanish translations only inform, a rejected one in `rejected`. Whimsy is fine where a Spanish speaker gets it. (DEC-0028, DEC-0445)
- Every name change gets a term saying why, the old form in `rejected`; quoting lines are swept and a topic named after it renamed. A common word lint would match inside other names gets no term. (DEC-0159)
- A prose divergence from a term closes by taking the term, a scoped exception or the plural; an exception whose reason does not fit its line may hide a second rendering. (DEC-0214)
- A term's `matching` may carry `excluded_english` or `names_only`, each with a reason. Rules skip name fields, act both ways, beat an overlapping exception and fail stale when they excuse nothing; never widen a pattern for one record; forms must not match a kept name. (TOOL-0080, DEC-0159)
- An English word left in Spanish prose is translated, save DEC-0013's loans (Lord, Lady, ...) and "gólem". (DEC-0013)
- Prefixes join as the RAE writes them ("vicemariscal"); a typo copied from the English is fixed. (DEC-0331)
- An English item head takes one Spanish word in every family (Bonemold "de hueso", in prose "pasta de hueso"); a distinct English word keeps its own. (DEC-0016)
- Coined names: a real word becomes a real word, a transparent coinage a Spanish one on a native pattern, "X de Y" last; opaque coinages and proper names stay; match the register, prefer dialect-neutral words, never a real-world diagnosis. (DEC-0031)
- Spell, effect and item names are faithful first, one Spanish word per English family word; flame weapons say "de llamas" on every rung, Fire "de fuego". (DEC-0152, DEC-0154, DEC-0156)
- Spell, creature, NPC, item and book-title forms are their type's terms; prose names a creature as its record; "-lord" is "Señor" before the species. (DEC-0066, DEC-0154, DEC-0155, DEC-0156, DEC-0157)
- The iron/silver/steel "-slayer" family is `slayer-weapon-suffix.weapon` ("Mandoble"; "-cleaver" Partidora, "-mauler" Almaina).
- A later master's rewrite is the source; a blanked name stays blank. Two vanilla data bugs stay apart from their twins. (DEC-0152, DEC-0205)
- "Magicka" and its misspellings are "magicka" (feminine, no plural); "magia" is magic; archaic "magick" stays. (term `magicka.attribute`)
- Oblivion the plane is "Oblivion", never "la Inconsciencia"; the mental state may be "inconsciencia". (DEC-0157)
- Daedra Lord is "señor daedra", Daedric Prince "príncipe daedra", lower case in prose. (DEC-0046, DEC-0067)
- Distinct English ranks take distinct Spanish; no English word survives on a badge. Great House ladder: Secuaz, Servidor, Juramentado, Letrado, Vocal; "Master X" is "X maestro"; other ladders are terms. (DEC-0071, DEC-0072)
- Arch- titles take "archi-", save "arcipreste" and "arzobispo"; "supremo" renders only supreme, chief or High. (DEC-0072, DEC-0233)
- Magister is "magíster"/"magísteres", lower case in prose; "gran maestro" is only Grandmaster. A retainer is "servidor", never "vasallo"; kin "parientes"; "simpatizante" only for sympathizer. (DEC-0046, DEC-0071)
- The class Enforcer is "Matón", shared with the Camonna Tong Tough; Witchhunter is "Cazador de brujas". (terms `enforcer.class`, `witchhunter.class`)
- Outlander is "forastero/a", only for outlander/outland; foreigner "extranjero"; outsider "de fuera" or "ajeno"; a guild or House steward "administrador/a". (DEC-0065)
- Gold: a sum is "N de oro", never "monedas/piezas de oro", save book wordings DEC-0060 keeps; "draques" only for drake; septims stay "septims". (DEC-0060)
- Months are capitalized as the sMonth GameSettings show them; Frostfall is "Caída de la Escarcha". (DEC-0143)
- Killing: "murder" and "assassin" are asesinato/asesinar/asesino; kill "matar", formal "dar muerte"; a Morag Tong writ killing is an execution, never asesinato. (DEC-0189)
- "fetcher" is "recadero/a"; "s'wit" and "n'wah" stay, lower case mid-sentence; in-world words take no italics, asterisks or quotes. (DEC-0192)
- Places and lore: the Heartland "las Tierras Centrales"; a scathe "cenagal"; Nocturnal "Nocturna"; Coldharbour "Puerto-Helado"; Ebonheart never "Ciudad de Ébano". (DEC-0060, DEC-0297)
- Named things: "la Navaja", "el Tenedor", "la Melena" (feminine for any holder), "la Caza"; a named artifact or company with no record keeps the English capitals (a proper-noun row). (DEC-0156, DEC-0294, DEC-0304)
- Honor is "honrar" ("glorificar" only for glorify); "Rogue Telvanni" "Telvanni renegados"; Devil "diabólico", Fiend "maligno"; Rally "Envalentonar"; a Nord reaver "asolador"; "dios-rey". (DEC-0156, DEC-0185, DEC-0209, DEC-0214, DEC-0220, DEC-0222, DEC-0224)
- Phrases: "red de contrabando"; Skaal "atone" "compensar"; "Templo" only for the Tribunal Temple; "buscar un sanador"; Mephala "Tejedora de Telarañas", never bare; "Draque", "jarra grande", sneaking "moverme a escondidas" unless "sneak" links. (DEC-0059, DEC-0128, DEC-0214, DEC-0347, DEC-0364)
- Other single renderings, series forms and bynames live in their entries, terms, proper-noun rows and notes; follow a series' earlier book. (DEC-0009, DEC-0016, DEC-0031, DEC-0054, DEC-0066, DEC-0067, DEC-0075, DEC-0076, DEC-0139, DEC-0141, DEC-0291, DEC-0293, DEC-0294, DEC-0296, DEC-0298, DEC-0299, DEC-0302, DEC-0303, DEC-0304, DEC-0307, DEC-0309, DEC-0313, DEC-0331)

## Register

- The target is neutral Latin American Spanish, Mexican usage breaking ties: "ustedes" with third-person verbs for vosotros, `variety-lexicon.tsv` words replaced, informal tú. (DEC-0039)
- Vosotros and reverential vos only where the English marks an archaic or sacred register (`variety-keep.txt`), never for foreigners or Imperials; in the 36 Lessons a group takes vosotros, a god or lord an inferior addresses vos. Kept books keep `archaic` lexicon forms, never a peninsular word. (DEC-0039, DEC-0158, DEC-0506, TOOL-0505)
- NPC lines and letters to the player use tú, even after a rank vocative. Book characters' address follows the English relationship, one form per ordered pair per book; honorifics take the third person, "Vuestra Majestad" only archaic. (DEC-0041, DEC-0042)
- A calque (English order, passive, possessive, article, literal idiom, verb-for-verb) is an error even when each word is right; any pass may restructure a clause to remove one. (DEC-0040)
- Coger and vale go by sense; "tomar" only for routes and payment. (DEC-0041)
- Peninsular words are `variety-lexicon.tsv` rows or entry rulings; "tipos de mala pinta" and "yegua pinta" stay; "atracar" is no row. (DEC-0041, DEC-0042, DEC-0052, DEC-0078, DEC-0139, DEC-0143, DEC-0145, DEC-0268)
- "entrar a" a place; "often" is "a menudo" or "suele", never "seguido"; "report back" "ven a informarme"; unarmed "a mano limpia". (DEC-0073, DEC-0075, DEC-0076)
- No leísmo: direct objects take lo/la/los/las, indirect le/les, save DEC-0047's cases. (DEC-0047)
- "ya" + present perfect becomes preterite; a bare present perfect is not bulk-rewritten. "deber de" marks supposition, "deber" obligation. (DEC-0059, DEC-0194)
- "solo", demonstratives and the 2010 monosyllables ("rio", "guio") take no accent; each exclamative clause and tag question opens its own marks. (DEC-0049)
- "Culto Imperial" is capitalized as the organization; sewers are "alcantarillas"; a mistranslating topic id is renamed by sense; a description or binomial is lower case, a unique named thing capitalized; compounds take the RAE one-word form; "u"/"e" by sound. (DEC-0026, DEC-0384)
- Numbers: four digits or fewer take no separator; more group in threes with a plain space ("30 000"). Years, era dates, ids, colour codes and script code never change. (DEC-0076, DEC-0077, DEC-0217)
- Where a line cannot split by player sex (journals, scripts, settings), words about the player are masculine; a rewrite prefers equally natural unmarked wording, keeping every topic id; earlier neutral wordings stand. (DEC-0075, DEC-0077, DEC-0135, DEC-0139, DEC-0143, DEC-0265, DEC-0388)
- Greetings keep register: Hello "Hola", Greetings "Saludos", Hail "Salve". (DEC-0520)
- A Khajiit's bare "Khajiit" for itself is "Khajiita", its "it" for the player neuter "eso"; the race stays "los khajiitas". (DEC-0571, DEC-0573)
- No gender the English does not mark, and no English capital on a common noun. (DEC-0295, DEC-0306)
- "muthsera", "serjo", "kena", "sera" and "sedura" are lower case as vocatives and before a name mid-sentence, capitalized in a signature or at a sentence start. (DEC-0299, DEC-0378)

## Names

- Record names use sentence case; demonyms and race adjectives are lower case in names and prose, save in an organization's or place's name ("Legión Imperial"). (DEC-0026, DEC-0030)
- Ranks, classes, titles and member nouns are lower case in prose, before a name and in the vocative, save DEC-0046's list. A hyphen is no sentence boundary: "lord-mago". (DEC-0046, DEC-0233, DEC-0298)
- A rank greeting names the Faction record's rank, lower case after a comma; Morag Tong is feminine; Redoran's ranks are "Padre/Hermano/Primo de la Casa de Redoran". (DEC-0219)
- An NPC label keeps a leading title's capital ("Duque Vedam Dren"); prose lowers it. Generic labels are sentence case and follow the female flag. (DEC-0046, DEC-0155)
- "Lord X" and "Lady X" are titles with no article; "lord" as a common noun or house rank is lower case; "the Lord and Lady" alone is "el señor y la señora". (DEC-0009, DEC-0046, DEC-0313, DEC-0317)
- "The Most Blessed Lady Almalexia" is "La Santísima Almalexia"; "Bendita" before Almalexia is a capitalized title, with the article in running prose, not in a list or title. (DEC-0253, DEC-0317)
- A bare or possessive "Lord" for Dagoth Ur is "señor", the Awakened Lord "el señor despertado de la Sexta Casa"; "Lord Dagoth" keeps its capital. (DEC-0317, DEC-0347, DEC-0373)
- Case: one unique thing, or a byname standing for a name, is capitalized; a group member, rank or description is lower case; a one-word topic id keeps the English capital. A god's epithet in apposition is lower case ("Julianos, dios de la sabiduría"); only bynames are proper-noun rows. (DEC-0185, DEC-0244, DEC-0373)
- A name a clipping list shows fits the narrowest one in shipped-font pixels; faction ranks stop at 31. Only an over-budget name is shortened, by upstream's rungs, never by another head noun, "d" for "de", a cut word or a one-letter abbreviation. (DEC-0025)
- A potion is "Poción de" and its GMST effect, its grade feminine, never cut without a width budget. A Sanguine item's adjective agrees with its effect and holds the Spell name verbatim; "sanguíneo/a" is lower case. (DEC-0015, DEC-0030)
- An "X Slave Key" is "Llave de esclavos de X"; in prose, "la llave de los esclavos". (DEC-0458)
- Lower case in prose: compass points, Propylon, Santo, Ordenanza, Skaal, magic schools, devotional Maran/Merisan/Stendarran, "dinastía"/"familia" before a dynastic name, "el distrito de X", the prophecy's trials, and nouns the entries name. (DEC-0030, DEC-0049, DEC-0073, DEC-0077, DEC-0078, DEC-0250, DEC-0264, DEC-0290, DEC-0296, DEC-0373)
- Capitals kept: the proper-noun rows, "Casas", "Grandes Casas", "Tribunal", "Nueve Divinos", "el Gremio" for a named guild, "el Aquelarre" for the Coven, "las Siete Visiones". (DEC-0030, DEC-0066, DEC-0156, DEC-0264, DEC-0296)
- Bynames and epithets go by sense, Nord and Argonian ones as hyphenated compounds; a gang nickname follows the given name; a personal epithet keeps capitals and the article ("Bronrod el Rugiente"); Breech-Star stays. (DEC-0155, DEC-0335)
- A name cited in prose follows its record's current name field, even against the table, an English misspelling or an editor id; a name misspelled once in a series takes the series form. (DEC-0052, DEC-0058, DEC-0073, DEC-0299, DEC-0304)
- Kept in English, unglossed: Juicedaw, Straw, Darkmoor, Berry, the Barenziah 4 pun names; a pun that cannot carry over is lost, not replaced. "Miner" Arobar is a given name. (DEC-0133, DEC-0303, DEC-0313)
- "wise woman" follows the English case line by line; Class names stay "Mujer sabia". (DEC-0186)
- The seven graces are proper names, both content words capitalized ("la Gracia del Valor"); praise of the quality in the player stays lower case. (DEC-0318)
- `proper-nouns.tsv` holds protected phrases ("El Lord Loco", ...); "Viejo aleta azul" follows its record; "Club del Shalk Negro" may stay lower case in prose. (DEC-0133, DEC-0342)
- "tsaesci" the people is lower case, the land capitalized; "'Diez-Lenguas' Weerhat" keeps its quotes where the English has them; spoken lines write the topic id. (DEC-0030, DEC-0356)
- A letter writer repeating an English formula repeats one Spanish one ("Atentamente,"). (DEC-0302)
- The Tribunal "Hand X" NPCs are "Mano X", the order "Manos de Almalexia"; an Activator with the Hlaalu banner mesh is "Casa Hlaalu". (DEC-0331, DEC-0335)
- Hetman Abelmawia is "Cacique Abelmawia" as a bare signature, lower case in a phrase. (DEC-0298)

## Topics and links

- Rename a topic id only through `rename_topic.py`; filters naming a class, race or faction stay. One DELETED Dialogue record deletes the English original once all its infos sit under the Spanish topic. (DEC-0004)
- Spanish dialogue links exactly the topics its English links. `links.tsv` is the link manifest and the one list of per-line link exceptions, hand-edited from `check` output, never reseeded. (DEC-0173, TOOL-0301)
- Every topic the English makes learnable stays learnable through the line the English uses, never by an AddTopic or keep row; each AddTopic names a live topic. A topic with no English counterpart and no DEC-0348 exception is removed. (DEC-0300, DEC-0348, TOOL-0629)
- OpenMW links a topic id wherever it starts a word, whatever follows, only for an NPC answering it; painting teaches it. So an id in a longer word links half; a prefix id loses its link in a longer id. It folds only A-Z: an id takes its lines' case or `@Form#`. (DEC-0064, DEC-0075, DEC-0235, DEC-0639)
- An ordinary-word or misspelled id is renamed: a place or item to a qualified id, a verb or fragment to a noun phrase its responders say. An id linking its own concept or inflections stays, as does "salud" in "Saludos". (DEC-0054, DEC-0064)
- Every line the English links says a renamed id, the teaching line first; a journal uses it only where it says the same thing. An id the English over-links alike stays; a clash with an unrelated verb is fixed in the line; the id fixes the term over a better word. (DEC-0064, DEC-0075)
- A topic no speaker of the line answers has no phrase to keep. (DEC-0067, DEC-0076, DEC-0077, DEC-0128)
- Sanctioned drops: links born of mistranslations or typos, common-word accidents, ids a longer live topic subsumes. An accidental link never outranks fidelity, nor does a phrase only an upstream mistranslation brought in. (DEC-0054, DEC-0078, DEC-0133)
- Reword a Spanish-only stray link only when a real NPC can say the line and answer the topic. Pick no synonym that is an id the English does not link. (DEC-0235, DEC-0336)
- A topic that reached prose under another name takes the prose's settled form. (DEC-0224)
- Fix a topic an inverted mark blocks by rewording, never punctuation tricks; a homonym the English does not link gets a `link-keep.tsv` row; `just links` only diagnoses. (DEC-0150)
- Topic ids take sentence case after the English id's own first capital, title ids included. (DEC-0185, DEC-0356)
- One Spanish topic per English topic across masters; a Spanish info keeps its English id and prev/next. An untranslated or untaught duplicate folds into its partner; a split stays only if each is reachable and no NPC answers both, in each mod build and on each set's whole load order; a mod's new line or AddTopic of one takes its `split-topics` row. (DEC-0176, TOOL-0646, TOOL-0656)
- Books, quest names, DELETED topics and Voice lines carry no links; only Topic, Greeting and Persuasion lines do. (DEC-0042, DEC-0078, DEC-0133)
- A speaker-sex copy also uses the links.tsv rows of the lines it copies, down its chain; an info aligned by its own id needs its own. A twin's English is its male line's. (TOOL-0276)
- Settled topic ids live in their entries. (DEC-0064, DEC-0073, DEC-0141, DEC-0173, DEC-0300, DEC-0487)

## Dialogue

- A twin with the same English matches its siblings whole. All copies of a drifting line take one wording set by the English, terms and required topic ids, never by majority; copies that must differ get a `twins-keep.tsv` row. Voice lines too, sounds apart. (DEC-0056, DEC-0258, DEC-0364, DEC-0455)
- Fillers tracking English tokens (realmente, por supuesto, ...) thin to one per paragraph, never two in a row; a fussy speaker keeps the tic; a repeated emphatic is parallelism. (DEC-0049, DEC-0052)
- Keep what the English promises even if the script differs; add no specifics it does not state. A hedge stays a hedge; an agentless passive stays agentless. (DEC-0109, DEC-0128)
- "el Nerevarine" takes the article in third person, none in the vocative. Sotha Sil is male. (DEC-0049, DEC-0331)
- The vocative "stranger" is never "extraño" or "forastero": "viajero/a" by default, else a word DEC-0065 lists, or none; the noun stays "un extraño". (DEC-0065)
- A sex-Any line describing a speaker women voice splits: the original filtered Male, a Female copy changing only her words, every topic id kept; other word pairs go in `twins-sex-words.tsv`; other sex-Any lines gender no speaker. A mod, not core, fixes a line its records give a woman. (DEC-0076, DEC-0274, DEC-0277, DEC-0580)
- A Voice line whose filter fixes the player's sex follows it. (DEC-0359)
- A %Faction line with no faction filter reads "la facción %Faction"; filtered copies keep "del/de la %Faction". (DEC-0347)
- A Spanish line overriding a master info reuses its English id, else it adds a second line; a live twin beside a DELETED stub keeps its ids. A Tribunal info Bloodmoon re-saves has one id in both plugins. (DEC-0178, DEC-0351)
- A Choice button granting a spell names it in sentence case, save shrine cures; a title in a Choice literal takes single quotes; "Nevermind" is "Olvídalo." ("No me interesa." where its quest uses it); a button takes a period only where its English does. (DEC-0333, DEC-0339, DEC-0454)
- Blessings take the subjunctive ("Que los Nueve te concedan sabiduría"); "¿Dónde vas?" is accepted. (DEC-0342)
- Idioms: "sino que" for "but rather", "rumbo a" not "camino de", no Rioplatense "igual" or "te hablo"; "me agradeció que" and "me dio las gracias por" both fine. (DEC-0128, DEC-0139, DEC-0141)
- Fixed formulas and character lines are settled in their entries and hold in every copy. (DEC-0053, DEC-0055, DEC-0056, DEC-0062, DEC-0063, DEC-0066, DEC-0073, DEC-0074, DEC-0077, DEC-0078, DEC-0128, DEC-0258)

## Voice

- A published clip never holds a line back: fix the text and list the line to voice again. Say branches playing one recording carry one wording. The owner makes every clip; when line and clip disagree, the text wins and the clip and its provenance entry go. (DEC-0341, DEC-0399)
- A voiced female twin plays its male line's path (Spanish clip, else English) until the owner voices its own `F` path; only a clip a line owns must say its text. (DEC-0399, DEC-0415)
- The plain, curt game opening sets the Spanish audio. A Say subtitle keeps one sentence per English sentence. (DEC-0135)
- A voiced line translates what its recording says, declared in `said.tsv`; every PfP rewrite on the master's recording is followed or kept with why; a cry is a short Spanish interjection, else bracketed ("[Gime]"), one form per description. (DEC-0538, DEC-0572)
- A subtitle writing a sound keeps a Spanish onomatopoeia; carried-over grunts stay. On an unvoiced line, English interjections take Spanish forms ("em"). (DEC-0194, DEC-0331)

## Books

- Book dialogue takes the raya with Spanish punctuation, tag outside; quoted speech in NPC lines takes straight double quotes, never single; speech after narration in a book paragraph may take either. (DEC-0049, DEC-0144)
- Headings follow names' sentence case; bylines, datelines and ALL-CAPS headings stay. A title line repeats its name field in full unless the English heading differs; Spanish titles drop the English article. (DEC-0044, DEC-0049, DEC-0143, DEC-0291, DEC-0294, DEC-0296, DEC-0298, DEC-0303)
- Book names: sentence case, sense from the book, one shape per document kind, a series with a comma and "vol."/"cap."; an over-budget name shortens by DEC-0157's rungs; a Spell scroll carries the spell's exact name; never "Per.". (DEC-0025, DEC-0157)
- A cited work title is sentence case in straight double quotes, a needed article outside; a thing in the world keeps capitals; laws and charters take capitals, unquoted; labels take no quotes. (DEC-0049, DEC-0356)
- Identical English gives identical Spanish across books; a gendered variant differs only by gender. A book quoting another record or reviewed line takes its Spanish and capitals; a dialogue twin differs only where links bind it. (DEC-0143, DEC-0291, DEC-0293, DEC-0294, DEC-0298, DEC-0299, DEC-0304)
- An invoice, contract or recipe list line is no heading: its item part follows the item record's name, the rest sentence case; materials the English lowers stay running text. (DEC-0188, DEC-0296, DEC-0309)
- Sermons close "El final de las palabras es ALMSIVI" (sermon 18 "El final del mundo"); the 36 Lessons keep one word per image; a sermon repeating another's English takes its wording; only hand edits touch sermons. (DEC-0144, DEC-0158, DEC-0186, DEC-0336)
- Verse stays literal, rhyming only when free; entertainers' ballad and jokes adapt. Daedric-font inscriptions are capitals; a vocative epithet in an incantation fronts its adjective. The era format "426 3E" stays; 2920 datelines read "10 de Caída de la Escarcha, 2920". (DEC-0049, DEC-0144, DEC-0283, DEC-0356, DEC-0628)
- Formula families (deeds, charters, city guides) are fixed in their entries and notes; a family's documents share their Spanish. (DEC-0296, DEC-0298, DEC-0299, DEC-0304, DEC-0309)
- `bk_Yagrum's_Book` and `bk_Artifacts_Tamriel` share one text from the artifact list on; the Saryoni grace texts and shrine MessageBoxes are edited together. (DEC-0316)
- Typography: a signature "-- Name" is "—Name"; an unpaired " -- " break is "..."; quoted thoughts take straight double quotes, period outside. (DEC-0313, DEC-0375)
- The Stranger prophecy reads alike in books and dialogue, subjunctive after a future "cuando". "pesado" for tedious; "la Morag Tong" is feminine. (DEC-0143, DEC-0144, DEC-0296)

## Journal

- Quest titles: an English gerund or imperative becomes an infinitive; "Hortator" is "Adalid" in titles too; grace quests read "Templo: Gracia de X". Journal events take the preterite, the present perfect only for a current state. (DEC-0133, DEC-0318)
- Journal flags differing from vanilla are deliberate; never add a second entry at a used index (the engine takes the first). (DEC-0208)
- Two DialogueInfo scripts keep a fixed journal index by `esm-drift-keep.tsv` rows, the only exception: a master write to a missing index. (DEC-0348, DEC-0350)
- Deval's "Thank you." plays Flw_DM004, the other Dark Elf male followers' clip, not the master's Hit clip Flw_DM003: an `esm-drift-keep.tsv` row in core, an override in each mod that keeps the slip, so every zip has it. (DEC-0609)

## UI and l10n

- Engine UI strings, in the l10n `es.yaml` files, take common Spanish software-menu forms, exempt from the plugins' LatAm target; file location draws the line. (DEC-0145)
- A malformed l10n file drops its context to English. `just l10n` checks the files against the pinned en.yaml; `just spell` and `lint` read their values, `variety` does not. (DEC-0145)
- A GMST-covered l10n key copies its GameSetting's Spanish, others take sentence case; other renderings are DEC-0147's. `sDifficulty`, `sEasy` and `sHard` must exist as GameSettings, else OpenMW shows English. (DEC-0145, DEC-0147)
- GameSetting strings take sentence case, a sentence ending in a period; `sKeyName_*` and the start-cell settings are kept; `sDefaultCellname` shows as "Tierra salvaje". (DEC-0184, DEC-0499)
- Persuasion and refusal titles ("s" + topic id) are Spanish. (DEC-0178)
- Engine-read values: `sMagicCreature01-03ID` and sMagicFabricantID keep creature ids; sLevelUpMenu1 is "Has subido al nivel", no trailing space. Summon effects say "Invocar"/"Llamar". (DEC-0200)
- Tutorials use LatAm input words ("presiona", "haz clic"); a controller is "control", never "mando"; the mouse "ratón". (DEC-0135, DEC-0335)
- The class quiz is a present-tense scene in tú; each answer stands alone, as OpenMW shuffles them; a question only where the English asks one. Levels 5 and 9 share one text. (DEC-0139)
- Labels: Enchant skill "Encantamiento", menu "Encantar"; Willpower "Fuerza de voluntad"; Armor Rating "clase de armadura"; abilities "Rasgos"; visible GameSettings are Spanish. (DEC-0186, DEC-0221, DEC-0335, DEC-0364)
- A description family shares one wording; DetectAnimal uses the Calm/Frenzy list words and "todos los tipos de monstruos". (DEC-0359, DEC-0364)
- Armor side labels are "izq."/"der."; gloves, artifact names, Choice menus and price lines spell it out. (DEC-0310)

## Cells

- Prose, topic ids and signs naming a place use its cell label's words, in natural order; fix a wrong label by its `cell-names.tsv` row, one place one name; a manor is named as its cell. (DEC-0014, DEC-0333, TOOL-0630, TOOL-0632)
- A cell whose English is a bare proper noun keeps it; a generic head noun is translated. Cell names are title case, "de(l) + title-holder" too. (DEC-0187)
- A cell id covered by an English filter, GetPCCell or ShowMap prefix starts with that prefix's Spanish, then ", <Parte>". Dwemer ruins read "<Nombre>, Ruinas". (DEC-0236)
- A sign or banner names its cell verbatim, capitals too; a Vivec canton sign takes natural order; enchanter banners say "Encantador", a woman's the feminine; banners naming the place otherwise keep their form. (DEC-0014, DEC-0333)
- A cell keeps its master's name in every record and cell value, a mod's own cell its mod's; its Spanish name is its layer's `cell-names.tsv` row the `.cel` shows. No clone, DELETED cell or stub. (DEC-0634, TOOL-0635)
- Cell forms are fixed in their entries and rows; a cell word must not paint a wrong topic. (DEC-0129, DEC-0333, DEC-0335, DEC-0631)
- A layer's cells show each English name part (split at ", ") as their chain does, a cell with no row its English; a difference in kind is a `cell-parts-keep` row; a cell split otherwise is not judged. (TOOL-0650)
## Build and tooling

- An overridden record starts from the last master's and changes only translatable text, never bytecode; a script edit changes only `Script.text` literals and names, each line within 512 bytes. Only the Morrowind plugin overrides a base-game record; live journal and info ids never change. (DEC-0200, DEC-0202, DEC-0316, TOOL-0560)
- `layers/core/plugins/` is the only source; git (fc08b69d) holds the upstream plugins; parity is with the GOG masters. (TOOL-0358)
- DialogueInfo identity is (type, id, topic); vanilla reuses some ids in a second topic. (DEC-0045)
- Core's `layer.toml` lists its Spanish plugins; a child layer declares one parent; a mod layer may sit on its English mod's master's layer; `[mod] bundle = false` heads a set the bundle and core's checks leave out; a changed field takes the child's term scope. (TOOL-0369, TOOL-0643, TOOL-0647)
- Filenames keep Spanish letters; ini text is core's `Ini` records; build outputs land whole; a mod's records and plugin stay current while their reads hold. (TOOL-0575, TOOL-0578, TOOL-0588, TOOL-0591, TOOL-0592)
- `align.py` writes atomically; ctx drops a stale candidates sidecar; rerun a cut align. Spell asks `hunspell -l`, never `-a`.
- One `voice-ui` for all layers voices by tone and direction and reviews clips; `voice-fill` and voice-ui's "Rebuild mods" rebuild stale mods; `voice-clone` clones a bank or tone; `v` lines borrow a race bank; `voice-stale` lists edits. (TOOL-0509, TOOL-0512, TOOL-0513, TOOL-0514, TOOL-0518, TOOL-0519, TOOL-0527, TOOL-0528, TOOL-0537, TOOL-0568, TOOL-0570, TOOL-0576, TOOL-0593, TOOL-0595)
- Characters own the voices: a group names a default character, a `voice-tones` or `videos.tsv` row may pick another, and a character may borrow another's voice IDs, one hop. (TOOL-0611)
- voice-ui reads core's lines again when its plugin files change, before a bank loads or a line is written. (TOOL-0597)
- A clip no record or Say line plays takes its English and Spanish from `voice-unscripted`, never a played clip; `unscripted` checks the rows and that every clip no record plays is voiced, a row or skipped, `just transcribe` writes a row's English. (TOOL-0598)
- A `voice-box-says` row makes a Say's clip speak the MessageBox above it in its block, not its subtitle: voice-ui, voice-text and voice-stale use the box's message; `box-says` checks the rows. (TOOL-0606)
- A video's spoken lines live in core's `video` part (`videos.tsv`), never as `Sound/Vo` clips, and nothing game-derived is committed; `videos` checks the rows. (TOOL-0599)
- voice-ui lists each video line in a `Video/<stem>` bank, its English cut from the video, and promotes its clip into the video part, refusing a take past its slot. (TOOL-0600)
- A character's `effect` (Azura's echoes, EQ and lower layer) shapes every take it makes; `voice-effect` remakes older takes from their raw files. (TOOL-0602)
- A voice's `effect` may add `tails`: delayed, quieter copies through one fixed reverb burst, a washed-out echo (the Glenmoril raven). (TOOL-0607)
- A subtitle that is wholly `Name: '…'` speaks only the quoted words: takes leave the label out, and clip comparisons ignore it. (TOOL-0608)
- `just build` makes a video once every line has a clip, deriving its stems with Demucs, the Spanish speech as loud in the mix as the English, and skips work while its inputs hold; an overrunning clip fails it; every release ships it loose. (TOOL-0601)
- voice-ui caches English lines by dump bytes and folder listings by mtime; align keeps a dump its master made and reuses its work while its inputs and code hold. (TOOL-0542, TOOL-0564, TOOL-0589, TOOL-0594)
- A `voice-tones` direction is written "gruff,slow" and sent as "[gruff, slow]". (TOOL-0541)
- A promote writes its take's direction into `voice-tones`; deleting a clip writes it back. (TOOL-0604)
- A promoted take's leading hints join the line's direction and its other hints stay in `voice-tones`' `hinted` column; voice-ui moves them onto reworded Spanish and warns of any it cannot place. (TOOL-0605)
- Invented names keep the English stress; `voice-pronunciations` respells sent words only. (DEC-0557, TOOL-0558)
- `voice-text` holds a voiced line to its own clip's text, a twin on its male's path to nothing, on its own to its `F` clip; twins of one recording, and lines on one path, save cries and no speech, read alike; a provenance entry is a mark or a `review`ed clip; mod clips sit on mod-only paths. (DEC-0399, DEC-0415, TOOL-0507, TOOL-0543, TOOL-0567)
- No take replaces an `actor` clip, a person's recording (`voice-actor`). (TOOL-0618)
- `align` writes `said.tsv`'s English into the `said` column, `en` staying the master's; translation checks and the mod build read it. `said` fails a bad, orphan or no-op row and a stale keep; a mod's unjudged rewrites are ratcheted `open`. (TOOL-0539)
- `voice-drop` deletes a clip not saying its line; `voice-prune` deletes takes of old words. Promoting a twin's clip moves it to its `F` path, deleting back; `player_sex unsplit` drops a removed twin's clip no other line plays. (DEC-0399, TOOL-0508, TOOL-0543)
- `rename_topic.py` writes the DELETED stub, refuses a live English id without `--force`, and rewrites every table that names the topic, in mod layers too; `--english` picks one of two sharing an id. (TOOL-0301, TOOL-0369, TOOL-0468, TOOL-0488, TOOL-0502)
- Batch round trip: `links.tsv` rules spoken links (`links_new`, `unprotect`; a mod layer drops parent rows by note, rows follow moved text), whole-word `protect` the rest; apply ignores ctx `context`. (TOOL-0325, TOOL-0327, TOOL-0493, TOOL-0496)
- A batch script item is never link-checked; its "en" is the English script, its `pair.other_es` the other half's.
- `batch-extract` takes a DialogueInfo as `<id>@<topic>` and skips an accepted female twin only scan rows name; `spell-batch` checks a Choice item's shown strings; `just run finish` fails, applying nothing, if it cannot run.
- Tools match ids as OpenMW (`link-oracle`, `id-case`); a reference text counts only whole-word links. (TOOL-0142, TOOL-0640, TOOL-0641, TOOL-0642)
- A mod layer's `linkmap` checks every spoken line of its game, the parent's included, against the English game with the mod; its `links.tsv` also declares what the mod makes of a parent's line, and only its own rows go stale. (TOOL-0652)
- A batch item's `links_new` also declares en-* rows and notes on links it keeps, judged with the batch in place; a mod layer's own row replaces the parent's row of its key. (TOOL-0653)
- A mod layer's batch apply writes only what changes: text the build already ships is a no-op, only files with a changed record are rewritten, and a reviewed string given own Spanish loses its format-reviewed row; like core's, it refuses a file with verdicts outside `just run finish`. (TOOL-0654)
- `just mod-pin` first compares the new file with the outgoing one in place: each string changed, added or removed, a change with its old English, outgoing Spanish and new English, and move candidates by type, field and English. `batch extract` puts that evidence on items as `repin` until own Spanish translates them, a move's Spanish only when unique; nothing is carried. (TOOL-0657)
- `just voice-unit` makes a voice run's chunks: a bank's lines and those that must read alike, each set whole in one chunk; no cries. A Script with a voiced Say is a line, its item the whole script; `scripts` takes them alone. (TOOL-0545, TOOL-0603)
- A run is `just run prepare`, the workflow, `finish`, then `finish --apply`, refused while a chunk is blocked, a dispute open or verdicts unwritable. `finish`, the only apply for a file with verdicts, accepts draft pairs and pairs it edited on both halves, and drafts the subject. (TOOL-0345, TOOL-0429, TOOL-0452, TOOL-0457)
- `just play` runs fresh builds in their own profiles. (TOOL-0515, TOOL-0516, TOOL-0517)
- `bookart` fails a map label leaving the original's canvas; drawing refuses one. (TOOL-0540)
- `nix develop` has each CLI. `flake.nix` pins danmw's commit; a bump reruns checks, not mods. danmw-inspect's stderr warnings go to the check's log, never failing it. (TOOL-0565, TOOL-0583)
- A variety lexicon row needs no code change; "achís" is on the vosotros stop list. (DEC-0194)
- An Activator named as its cell's sign is exempt from sentence case; a shortened sign takes a `name` row in `case-exceptions.tsv`; lint fails a `name` row matching no Spanish name. (DEC-0333, TOOL-0181)
- `batch-apply` skips the variety gate only under a note "keeps archaic register: <why>", and refuses a pair left alike unless a note starts "unsplit:" or "identical:". (TOOL-0465, TOOL-0466)

## Checks

- A check passes on its exit code and summary counts at the runner's thresholds (0 for gates); a later success erases no failure. `ratchet.tsv` pins counts not yet 0, failing on any change; `just ratchet` rewrites them. (TOOL-0087)
- `lint` also fails a lone "d" in a name, a name over its list's pixel budget, and an Npc name's word lowered where the English capitalizes it (a `proper-nouns.tsv` row fixes that). (TOOL-0087, TOOL-0301, TOOL-0374, TOOL-0459)
- A mod layer's `lint` holds its own Spanish, literals apart, to every ancestor's terms and its own; its exceptions take its scope, those of a layer beneath on the same record cover it too, a name only by its own `<DEV id>: <why>` exception, and each run judges stale or absent only its own layers' exceptions, rules and forms. (TOOL-0651)
- `typography` gates marks, spaces, quotes, capitals, numbers, placeholders, book tags; its name rules count apart, core ratcheted. `topic-graph`, `topic-collisions` and `links` are diagnostics. (TOOL-0301, TOOL-0464, TOOL-0500)
- `keeps.py` reads every TSV exception file; a stale row fails, save in `variety-keep.txt` and `spell-nofix.txt`; `reasons` fails a keep, errata or lead row with no reason; a row marks a no-fault finding, never unfinished work. (TOOL-0181, TOOL-0555)
- A keep row pins exactly what it judged (`Keeps.key`), any change stales it: `audience-keep` and `speaker-sex-keep` pin the Spanish, `twins-keep` the sorted variants, `clash-keep` both mods' changes to its record and its `also` records. (TOOL-0550, TOOL-0579, TOOL-0587)
- No git hook: for a change a check reads (not plain docs) the committer runs `just precommit`, `just check-quick` then `just changed [ref]`, listing each visible text any layer changed from HEAD; unit tests run git with no `GIT_*` set. (TOOL-0526, TOOL-0549)
- `docs/checks.md` gives each check its guard, report, fix, keep and entry; a unit test holds it to `commands_for`; a new check, tool or keep file updates it. (TOOL-0529)
- `just check` runs `align`, unit tests and `BESIDE_ALIGN` checks first, then the rest, longest first, capped by cores, memory; it rebuilds and seals stale mods, a mod parent's chain first; a job behind a failed one is not run. (TOOL-0582, TOOL-0644)
- An interrupt ends every live check; a failed one prints logs. Unit tests run a module per worker (a slow one split), passing only if all load and pass; a test writes only its temp dir, reads no real table, needs no other test. (TOOL-0523, TOOL-0622)
- Checks read dumps and plugins once, via `english.py#load`/`shared.py#parsed`, never `json.load`; parses are kept by content; speed-ups change no output; skips need exact tests; runner hashing is serial; the end rescan skips files whose lstat held. (TOOL-0405, TOOL-0494, TOOL-0521, TOOL-0524, TOOL-0525, TOOL-0590)
- A commit passes on reuse (`just check-quick`); a release runs a full `just check`; `--ratchet` refuses a reused row. Reuse needs every input, traced or declared, unchanged since a pass. (TOOL-0440, TOOL-0522)
- Spelling: `just run finish` runs `just spell-batch` on a run's verified text before apply; add a researched allowance, never weaken accurate Spanish; a `spell-allow.txt` row lives while used, its reason fitting its hits. `just spell` splits at a literal `\n`. (DEC-0331)
- `coverage` reads a missing record as untranslated and gates every live field in either language; an English Script showing the player text needs a Spanish override or a `coverage-keep.tsv` row saying why it is dead. (DEC-0178, DEC-0202)
- `esm-reverts` checks each non-text value, script ids and cell values too, against the masters (topic renames pass, counted), and that each info link names an info; core holds no cell, path grid, landscape, region or cell setting; `errata` fails a row's cell value that starts no master or chain cell name. (TOOL-0478, TOOL-0562, TOOL-0633)
- `script-compile` fails a winning Script or result that danmw refuses where its traced English source compiles; English refusals are listed. (TOOL-0584)
- `merge-order`: our merge's topics and live line order equal `danmw-inspect`'s. (TOOL-0586)
- `twin_drift.py` holds at 0 one English line said two ways (per speaker, else topic; Voice apart; literals by English), excusing agreement, Voice sounds, the cross-faction %Faction article, `twins-keep.tsv` rows and `twins-sex-words.tsv` words; on shown text, female twins apart. (DEC-0258, TOOL-0453, TOOL-0456, TOOL-0550)
- A script literal also binds a Journal, GameSetting or Book that repeats its English; lines differing only by a race name agree outside it, lines differing only in format agree in words. (TOOL-0460, TOOL-0501, TOOL-0503)
- `speaker-sex` gates at 0 a spoken line a woman can say and reach calling its speaker masculine, save `speaker-sex-keep.tsv` rows; it reads filters and locals as OpenMW does; on a mod layer, it also judges a parent line the mod newly lets her reach. (TOOL-0462, TOOL-0492, TOOL-0581, TOOL-0585)
- `audience` gates at 0 a spoken line (one a mod or an errata defines, or whose speaker one re-sexes) that two shipped builds give one text but another player-sex audience, save `audience-keep.tsv` rows. (TOOL-0547)
- `just ctx` and batch items show a record's errata, lead and keep rows and cites, and a spoken line's `audience` per shipped build; where they differ the Spanish names neither sex. (TOOL-0548, TOOL-0554)

## Release

- `just release` ships loose files: `LEEME.txt` (OpenMW 0.51+), `pegar-en-openmw.cfg`, pasted at openmw.cfg's end; core's `pegar-textos-y-fuente.cfg` for the launcher (TOOL-0638); no BSA, `openmw.cfg` or `config=` chaining; a mod's clips ship with its plugin (TOOL-0569). `fallback=` covers only the ini text keys, each required.
- The default font is `TES3ES_Cards.*` (last pasted `fallback=`) and its vanilla bitmap `*_Vanilla.*`, rebuilt by `just font`; `just glyphs` needs each text character outside Daedric spans in cmap and Codes. Never drop "¿" or "¡". (TOOL-0374, TOOL-0563)
- Every layer takes the version in core's `layer.toml`; a release starts with a bump, writing `release/<release>-<version>.zip`, folder unversioned. (TOOL-0369)
- Bare `just release` releases every layer and the bundle; an `in_parent` mod layer ships switched off in its parent's. A version's first clean release writes its zip and `releases.tsv` row; a matching row is `unchanged`; other content or a dirty tree is refused, or `--dirty` zips it as `-dirty`. A refusal writes nothing; a dirty layer dirties all. (TOOL-0532, TOOL-0620)
- No release ships a draft mod layer or a layer on one: bare `just release` skips and names each, a named one is refused. (TOOL-0648)
- Release notes cover commits since the last `v*` tag, Spanish first. `just publish` drafts the clean zips on GitHub only when rows, zip hashes, the commit on `origin/master` and tags agree; the owner publishes. (TOOL-0533)
- `just bsa` packs asset overrides for the custom engine.
- A Spanish plugin, its directory and companions take the English plugin's name plus " (es)"; `content=` lines unquoted. Each is a master file listing every plugin before it at built size. (TOOL-0370, TOOL-0559, TOOL-0561)
- Mod plugin: mod on core less `overrides.tsv`, with core's order, renames, quest flags and sex splits; own text, else core's (same English, format twin, clip); a voiced line says its clip, or its own if moved in one voice. (DEC-0479, TOOL-0480, TOOL-0481, TOOL-0482, TOOL-0483, TOOL-0484, TOOL-0485, TOOL-0490, TOOL-0495, TOOL-0497, TOOL-0498, TOOL-0536, TOOL-0566, TOOL-0574)
- A mod plugin is `<mod> (es).esp`, loaded on its English mod, mastered last at the pinned size. It writes what it changes or core also writes, live or deleted, and all its dialogue, each line twice; no cell, path grid, land or region. The build keeps a copy under the English name beside the shipped ones. No release folder holds an English mod's file. (DEC-0612, TOOL-0613, TOOL-0624, TOOL-0636)
- A mod plugin with no record, no `.cel` rows and no errata ships nowhere. (TOOL-0637)
- A mod object's name neither its own entry nor its partner gives takes its `names` row, a mod ancestor's, or core's one rendering of that kind (an Npc's by sex); a row departing from those says why; an unnoted entry gives what its record would take without it. (TOOL-0649)
- A mod layer's batch gives a shared name one `names` item per English name and kind, with all its records; apply writes it as the layer's row, nothing when it equals what the name shows without one, and a record that must differ as an `own` entry with its reason. (TOOL-0659)
- A mod layer's batch chunk stops at its item count or `CHUNK_BYTES` of file, whichever comes first; a larger item is a chunk alone, whole, and extract names it. `units` extracts the whole selection before it cuts chunks first..last. (TOOL-0660)
- `load-order` replays each English mod anywhere before its overlay, alone and as a set (together if sharing a record): each ends as the declared one where our files write, bar order across named speakers. Overlay lines keep prev_id order. Each layer and the set, with every errata, end as the log judged. (TOOL-0614, TOOL-0617, TOOL-0621, TOOL-0625)
- Notes take each mod's English version from its pin (`@MOD_VERSION:<layer>@`); `mod-source` checks README and Nexus; `just release` checks Nexus's example load order. (TOOL-0615, TOOL-0616)
- A mod's Say plays another file only by a `say-sound <N> <path>` row of `overrides.tsv`, pinned to the file its Say N plays. (TOOL-0610)
- A twin of a line a mod moves plays the new path, plus F if that clip is Spanish. (TOOL-0546)
- Mod layers load by `after`; layered checks gate at 0, drafts nothing; excuses cite `DEV-`s or core's. (TOOL-0486, TOOL-0491, TOOL-0492, TOOL-0619)
- A set's head names in `before` the bundle's layers that load after its set; a layer loads after what its mod ancestors load after. `layer-clash` judges a layer against each installed layer before it outside its chain, of any parent, and each bundle layer after its set; a run builds what its replays and clash check read. (TOOL-0655)
- One install order serves the paste blocks, `just play` and every order-dependent check: the bundle's layers in tree order, riders last, and core's zip notes put the riders below the zips that load before them; another set's install moves its head's late layers below the set. A set's head judges each bundle pair its install reverses, its row naming `<earlier>><later>`. (TOOL-0658)
- The release ships the l10n files (DEC-0147). Own text CC BY-NC-SA 4.0, code MIT; `LEEME.txt` names Bethesda, the Nexus page mostly-AI voices; no upstream credit; a public release ships only own art. (DEC-0469)
