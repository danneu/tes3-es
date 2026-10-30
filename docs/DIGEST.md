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
its line in its commit; one superseding another deletes it and its cite
(DEC-0447), as `just digest` checks.

## Scope

- Target: GOG's vanilla Morrowind GOTY, translated end to end; mods only after, each its own 1:1 plugin. Upstream was only a bootstrap. (DEC-0348)
- The plugins carry only the translation: every non-text value equals the masters, save DEC-0348(3)'s exceptions; info order is fixed only where a prev_id contradicts the English. (DEC-0348, DEC-0351)
- Base-game slips are `errata.tsv` rows built as `Fe de erratas (es).esp`, never core edits. An Npc, Creature or Spell row takes only `objects.py`'s fields, one flag bit or appended spell effect per row, its old value tied to the master; unknown ids, inert changes and an NPC whose sex, head and hair disagree fail. (DEC-0431, TOOL-0476)
- A slip's evidence: its script comment, sibling run or other races' clips, read against the setting scripts and first-match rule; for an object field, its id, name, mesh, siblings, a naming line or engine rule. No row makes a line unreachable; a repeated pattern goes to the owner. (DEC-0433, DEC-0475)
- PfP object patterns the owner ruled slips: service NPCs offer what their trade line promises; Ald Daedroth Ordinators; Sorkvild a Necromancer; siblings' disease scripts and sounds; nolore for lore-blind cultists and prisoners; factions an NPC's lines or peers need. (DEC-0552)
- Nude-player greetings that a race's disposition-0 nude line shadows stay unreachable; no row moves them. (DEC-0553)
- The fix path is a Spanish PfP layer, the errata on top. `pfp-leads.tsv` keeps each lead's version, hash, verdict; `errata-build` checks each `errata.tsv` row's `pfp` column, its fate on core and PfP alone (`same`, `differs`, `ours`). (DEC-0473, DEC-0477, TOOL-0471, TOOL-0556)
- `pfp-leads` fails a note quoting Spanish ('...' with a Spanish-only character, or after "Spanish") its line's current text no longer holds, unless it is the Spanish topic id. (TOOL-0551)
- The errata is built after the mod builds on each record's and DIAL's last definition in the set; a record and its twin take the rest of their fix, or yield whole, listed, where a mod changed part of it otherwise. It masters the whole set, ships only in `tes3-es-completo`, and `just play` loads it last. (DEC-0534)
- `errata-base` rejudges the log without the build's judgment: a carried record changes only its rows' parts and bits, holds each fixed, adds filters in free slots; it carries exactly DEC-0534(2)'s records and twins; each DIAL is its last definition. (TOOL-0535)
- `tools/build/errata.py` copies each logged line from core, refusing text, identity, order and `flags` save a script delimiter fix. A null was adds a quest flag or tied filter in a free slot, a null now drops a flag; PcSex takes the top free slot. (DEC-0431, DEC-0434, DEC-0472, TOOL-0389, TOOL-0467, TOOL-0474)
- Deliberate English (engine ids, key captions, in-world languages, test records, opaque Argonian names) stays, its reason in a permanent `spell-allow.txt` section; "untranslated" holds only pending work. (DEC-0012)
- English slips are repaired by evident intent, journals included; a slip changing only a fact stays unless it makes a sentence contradict itself or misdirects the player. (DEC-0067)
- Topic, Greeting, Persuasion and Voice lines gendering the player get a female twin after the male line (PcSex), gated so no half changes alone; a line only she hears (a twin or PcSex 1 line) that loses a topic id carries `@word#`. (DEC-0388)
- To her: "la Encarnada", "la Elegida", "la Nerevarine", "señora", "hermana"; prophecy texts and %PCRank keep their form. Speaker-sex pairs split as four-way chains; a six-filter line is reworded neutrally. (DEC-0388, DEC-0390)
- Agreeing with her: a bait meant for her, a bark at her not naming Nerevar, a comparison or group counting her, advice with an adjective on "te"; nothing agrees across a rank tag or %PCRace, made a form of address. (DEC-0393, DEC-0398, DEC-0443)
- Masculine stays for an "another" still to come, the speaker's mixed following and a task noun after "de" (not after "como"); "una" before a masculine group is reworded away. (DEC-0398, DEC-0408, DEC-0443)
- A rank written out about her takes her sex, reworded where Spanish lacks a feminine (DEC-0445 lists doubtful forms); "un %PCRank" meaning her counts; words around the tag are reworded. (DEC-0444, DEC-0445)
- A split male line takes `PcSex` 0 last, in the highest free slot, its twin `<M>F` 1 there; `player-sex-pairs.tsv` and the `player-sex` gate hold the halves by hash, a row `draft` until `sync`. Tools read markers via `tools/tree/markers.py`. (TOOL-0389)
- The gate fails an accepted twin equal to its male line (unless its note starts "identical:"), agreeing across %PCRace, or with a masculine article before a word it made feminine; the scan fails one whose verdict's Choice labels went unchanged. (TOOL-0389)
- `split` and `unsplit` follow the engine's prev_id order, relinking only the male line's own file outside a renamed topic; `split` refuses a shape a later plugin or file order would break. (TOOL-0395)
- A female twin carries its male line's `variety-keep`, `spell-nofix` and `link-keep` rows; `split`, `reslot` and `batch-apply` refuse a listed line, even forced, unless named by `--allow-protected <id>`. (TOOL-0412)
- `player-sex-reviewed.tsv`, written only by `player_sex_review`, holds a verdict per spoken line of a split kind, the scan's only source; an unreviewed line fails the check set, as does a noteless none verdict where a split twin feminizes a comma-set phrase. (TOOL-0424, TOOL-0463)
- A pass editing dialogue judges its spoken lines: its verifiers, like the sweep's, follow `docs/briefs/player-sex-verdict.md`; `just run finish` writes verdicts after apply and names lines left unreviewed. (TOOL-0429)
- Every voiced line gets pass 6's review, in one run before the rest of the banks are voiced, with every line that must match it; regular text gets no full meaning reread. (DEC-0544)

## Process

- Git is the archive: the tree holds only what is in force; anything superseded, resolved, orphaned or done is deleted. One token per entry or run (`DEC-0447`, `RUN-A392`, sub-item `DEC-0399(3)`); a reason is written once, at its widest scope; an entry is Rule, Why, Rejected. (DEC-0447)
- Log headings read `## DEC-NNNN.` and `## TOOL-NNNN.`; live files cite entries and runs only by token. `just cites` fails a malformed or dead token and a retired spelling outside a `<!-- history-note -->` block; `just digest` fails a log with no entry. (TOOL-0448)
- Each DEC-0447 doc rule is a gate: deleting or moving an entry, plan, brief or evidence file rewrites its inbound cites and deletes what it orphans (`just orphans`); `just sizes` caps STATUS, DIGEST and entries. (TOOL-0448)
- Keys starting with "_" are editor-only, stripped at build. A choice local to one record goes in its `"_note"` (300 characters at most, only what the English and rules do not show) on the chain's original line, pinned to lines showing it; an item's `rationale` writes it. `just notes` checks pins, copies, length and repeated keep reasons. (DEC-0006)
- A record id in several plugins carries one best Spanish in every copy; a fix is done when all agree; `just en <id>` with no type shows them. (DEC-0011)
- No script edits a record in `spell-nofix.txt` or `variety-keep.txt`; a row protects only what its comment names, only the owner removes one, and listed records get hand review. (DEC-0003, DEC-0039, DEC-0313)
- Whoever rewrites a clause fixes its meaning errors and notes those elsewhere in the line; no meaning error is out of scope. (DEC-0041)
- A title or sense decision first needs the whole quest or book read and deciding mechanics checked; notes and disputes cite the decisive evidence. A sweep on an English word checks each hit's speaker and sense. (DEC-0055)
- Opus writes and verifies prose batches; Sonnet writes only flag-driven passes; the Codex CLI is no writer. Extract chunks right before their run; no two units of a run share a record. (DEC-0051, DEC-0068)
- A fix routed to a twin outside its batch goes in the batch's commit, by a script with an expected-before check that refuses a line with a Spanish clip. (DEC-0359)
- Restore a dropped placeholder (%PCName) by a checked direct edit, never by forcing the guard. Louis Beauchamp keeps his false starts and "barco volador"; everyone else says "aeronave". (DEC-0086)
- A layer keeps all its parts under `layers/<id>/`, declared by `layer.toml`; `tools/layout.py` owns every path. `scratch/` is untracked, never cited: briefs go in `docs/briefs/` (committed before a run), plans in `docs/plans/`, evidence in `docs/evidence/<entry>/`. (TOOL-0369)
- `just doc-paths` fails a live doc, log entries included, citing an untracked path. `just spell` skips live in the layer's `spell-skip.txt`; the inherited word list holds only words. (TOOL-0369)

## Terms

- `layers/<layer>/terms/collection.json` is the one term store, with stable concept ids; a nonempty `rationale` documents a term; decision refs must be live. Run `just term` before disputing a rendering; many live only in term rows or record notes. (TOOL-0080)
- The English settles a term; a corpus count only breaks a tie. Other Spanish translations only inform, a rejected one in `rejected`. Whimsy is fine where a Spanish speaker gets it. (DEC-0028, DEC-0445)
- Every name change gets a term saying why, the retired form in `rejected`; quoting lines are swept, a topic named after it renamed. A common word lint would match inside other names gets no term (DEC-0159's list). (DEC-0159)
- A prose divergence from a term closes by taking the term, a scoped exception (another sense, or a spelled-out shortened name) or the plural; an exception whose reason does not fit its line may hide a second rendering. (DEC-0214)
- A term's `matching` may carry `excluded_english` (`{pattern, reason}`) or `names_only: {reason}`. Rules skip name fields, act both ways, beat an overlapping exception and fail stale when they excuse nothing; never widen a pattern for one record; forms must not match a kept name. (TOOL-0080, DEC-0159)
- An English word left in Spanish prose is translated, save DEC-0013's loans (Lord, Lady, Armiger, ghoul, ...) and "gólem". (DEC-0013)
- Prefixes join as the RAE writes them ("vicemariscal"); a typo copied from the English is fixed. (DEC-0331)
- An English item head takes one Spanish word in every family ("Mandoble"; Bonemold "de hueso", in prose "pasta de hueso"); a distinct English word keeps its own ("Cómoda"). (DEC-0016)
- Coined names: a real word becomes a real word, a transparent coinage a Spanish one on a native pattern, "X de Y" last; opaque coinages and proper names stay; match the register, prefer dialect-neutral words, never a real-world diagnosis. (DEC-0031)
- Spell, effect and item names are faithful first, one Spanish word per English family word throughout; flame weapons say "de llamas" on every rung, Fire "de fuego". (DEC-0152, DEC-0154, DEC-0156)
- Spell, creature, NPC, item and book-title forms are their type's terms; prose names a creature as its record; "-lord" is "Señor" before the species. (DEC-0066, DEC-0154, DEC-0155, DEC-0156, DEC-0157)
- The iron/silver/steel "-slayer" family is `slayer-weapon-suffix.weapon` ("Mandoble"; "-cleaver" Partidora, "-mauler" Almaina).
- A later master's rewrite is the source; a blanked name stays blank. Two vanilla data bugs ("Mano de Azura", ...) stay apart from their twins. (DEC-0152, DEC-0205)
- "Magicka" and its misspellings are "magicka" (feminine, no plural); "magia" is magic; archaic "magick" stays. (term `magicka.attribute`)
- Oblivion the plane is "Oblivion", never "la Inconsciencia"; the mental state may be "inconsciencia". (DEC-0157)
- Daedra Lord is "señor daedra", Daedric Prince "príncipe daedra" (`daedra-lord.legacy`), lower case in prose. (DEC-0046, DEC-0067)
- Distinct English ranks take distinct Spanish; no English word survives on a badge. The Great House ladder: Secuaz, Servidor, Juramentado, Letrado, Vocal; "Master X" is "X maestro"; other ladders are terms. (DEC-0071, DEC-0072)
- Arch- titles take "archi-", save "arcipreste" and "arzobispo"; "supremo" renders only supreme, chief or High. (DEC-0072, DEC-0233)
- Magister is "magíster"/"magísteres", lower case in prose; "gran maestro" is only Grandmaster. A retainer is "servidor", never "vasallo"; kin "parientes"; "simpatizante" only for sympathizer. (DEC-0046, DEC-0071)
- The class Enforcer is "Matón" (`enforcer.class`), shared with the Camonna Tong Tough; Witchhunter is "Cazador de brujas" (`witchhunter.class`).
- Outlander is "forastero/a", only for outlander/outland; foreigner "extranjero"; outsider "de fuera" or "ajeno"; a guild or House steward "administrador/a". (DEC-0065)
- Gold: a sum is "N de oro", never "monedas/piezas de oro", save book wordings DEC-0060 keeps; "draques" only for drake; septims stay "septims". (DEC-0060)
- Months are capitalized as the sMonth GameSettings show them; Frostfall is "Caída de la Escarcha". (DEC-0143)
- Killing: "murder" and "assassin" are asesinato/asesinar/asesino; kill "matar", formal "dar muerte"; a Morag Tong writ killing is an execution, never asesinato. (DEC-0189)
- "fetcher" is "recadero/a"; "s'wit" and "n'wah" stay, lower case mid-sentence; in-world words take no italics, asterisks or quotes. (DEC-0192)
- Places and lore: the Heartland "las Tierras Centrales"; a scathe "cenagal"; Nocturnal "Nocturna"; Coldharbour "Puerto-Helado"; Ebonheart never "Ciudad de Ébano". (DEC-0060, DEC-0297)
- Named things: "la Navaja", "el Tenedor", "la Melena" (feminine for any holder), "la Caza"; a named artifact or company with no record keeps the English capitals (a proper-noun row). (DEC-0156, DEC-0294, DEC-0304)
- Honor is "honrar" ("glorificar" only for glorify); "Rogue Telvanni" "Telvanni renegados"; Devil "diabólico", Fiend "maligno"; Rally "Envalentonar"; a Nord reaver "asolador"; "dios-rey". (DEC-0156, DEC-0185, DEC-0209, DEC-0214, DEC-0220, DEC-0222, DEC-0224)
- Phrases: "red de contrabando"; Skaal "atone" "compensar"; "Templo" only for the Tribunal Temple; "buscar un sanador"; Mephala "Tejedora de Telarañas", never bare; "Draque", "jarra grande", sneaking "moverme a escondidas" unless "sneak" links. (DEC-0059, DEC-0128, DEC-0214, DEC-0347, DEC-0364)
- Single renderings live in their entries ("Pasamuros", "señores" for plural lords, ...). (DEC-0009, DEC-0016, DEC-0031, DEC-0054, DEC-0066, DEC-0067, DEC-0075, DEC-0076, DEC-0139, DEC-0141, DEC-0291, DEC-0293, DEC-0296, DEC-0299, DEC-0302, DEC-0304, DEC-0307, DEC-0313, DEC-0331)
- Series forms and bynames live in book entries, terms, proper-noun rows and notes; follow a series' earlier book. (DEC-0293, DEC-0294, DEC-0298, DEC-0303, DEC-0304, DEC-0309)

## Register

- The target is neutral Latin American Spanish, Mexican usage breaking ties: "ustedes" with third-person verbs for vosotros, `variety-lexicon.tsv` words replaced, informal tú. (DEC-0039)
- Vosotros and reverential vos only where the English marks an archaic or sacred register (`variety-keep.txt`), never for foreigners or Imperials; in the 36 Lessons a group takes vosotros, a god or lord an inferior addresses vos. Kept books keep `archaic` lexicon forms, never a peninsular word. (DEC-0039, DEC-0158, DEC-0506, TOOL-0505)
- NPC lines and letters to the player use tú, even after a rank vocative. Book characters' address follows the English relationship, one form per ordered pair per book; honorifics take the third person, "Vuestra Majestad" only archaic. (DEC-0041, DEC-0042)
- A calque (English order, passive, possessive, article, literal idiom, verb-for-verb) is an error even when each word is right; any pass may restructure a clause to remove one. (DEC-0040)
- Coger and vale go by sense; "tomar" only for routes and payment. (DEC-0041)
- Peninsular words are `variety-lexicon.tsv` rows (coste, ir a por, "pinta" for looks, ...) or entry rulings (enhorabuena, al uso, ...); "tipos de mala pinta" and "yegua pinta" stay; "atracar" is no row. (DEC-0041, DEC-0042, DEC-0052, DEC-0078, DEC-0139, DEC-0143, DEC-0145, DEC-0268)
- "entrar a" a place; "often" is "a menudo" or "suele", never "seguido"; "report back" "ven a informarme"; unarmed "a mano limpia". (DEC-0073, DEC-0075, DEC-0076)
- No leísmo: direct objects take lo/la/los/las, indirect le/les, save DEC-0047's cases. (DEC-0047)
- "ya" + present perfect becomes preterite; a bare present perfect is not bulk-rewritten. "deber de" marks supposition, "deber" obligation. (DEC-0059, DEC-0194)
- "solo", demonstratives and the 2010 monosyllables ("rio", "guio", "hui") take no accent; each exclamative clause and tag question opens its own marks. (DEC-0049)
- "Culto Imperial" is capitalized as the organization; sewers are "alcantarillas"; a mistranslating topic id is renamed by sense; a description or binomial is lower case, a unique named thing capitalized; compounds take the RAE one-word form; "u"/"e" by sound. (DEC-0026, DEC-0384)
- Numbers: four digits or fewer take no separator; more group in threes with a plain space ("30 000"), never U+00A0, point or comma. Years, era dates, ids, colour codes and script code never change. (DEC-0076, DEC-0077, DEC-0217)
- Where a line cannot split by player sex (journals, scripts, settings), words about the player are masculine; a rewrite prefers equally natural unmarked wording, keeping every topic id; earlier neutral wordings stand. (DEC-0075, DEC-0077, DEC-0135, DEC-0139, DEC-0143, DEC-0265, DEC-0388)
- Greetings keep register: Hello "Hola", Greetings "Saludos", Hail "Salve". (DEC-0520)
- No gender the English does not mark ("el alma sabia"); no English capital on a common noun ("las artes de la necromancia"). (DEC-0295, DEC-0306)
- "muthsera", "serjo", "kena", "sera" and "sedura" are lower case as vocatives and before a name mid-sentence, capitalized in a signature or at a sentence start. (DEC-0299, DEC-0378)

## Names

- Record names use sentence case; demonyms and race adjectives are lower case in names and prose ("los dunmer"), save in an organization's or place's name ("Legión Imperial"). (DEC-0026, DEC-0030)
- Ranks, classes, titles and member nouns are lower case in prose, before a name and in the vocative ("el maestro Aryon"), save DEC-0046's list. A hyphen is no sentence boundary: "lord-mago". (DEC-0046, DEC-0233, DEC-0298)
- A rank greeting names the Faction record's rank, lower case after a comma; Morag Tong is feminine; Redoran's ranks are "Padre/Hermano/Primo de la Casa de Redoran". (DEC-0219)
- An NPC label keeps a leading title's capital ("Duque Vedam Dren"); prose lowers it. Generic labels are sentence case, following the female flag ("Aventurera muerta"). (DEC-0046, DEC-0155)
- "Lord X" and "Lady X" are titles with no article; "lord" as a common noun or house rank is lower case; "the Lord and Lady" alone is "el señor y la señora". (DEC-0009, DEC-0046, DEC-0313, DEC-0317)
- "The Most Blessed Lady Almalexia" is "La Santísima Almalexia"; "Bendita" before Almalexia is a capitalized title, with the article in running prose, not in a list or title. (DEC-0253, DEC-0317)
- A bare or possessive "Lord" for Dagoth Ur is "señor", the Awakened Lord "el señor despertado de la Sexta Casa"; "Lord Dagoth" keeps its capital. (DEC-0317, DEC-0347, DEC-0373)
- Case rule of thumb: one unique thing, or a byname standing for a name, is capitalized ("Imsin la Soñadora"); a group member, rank or description is lower case; a one-word topic id keeps the English capital. (DEC-0185, DEC-0373)
- A name a clipping list shows fits the narrowest one in shipped-font pixels; faction ranks stop at 31, other names have no limit. Only an over-budget name is shortened, by upstream's rungs, never by another head noun, "d" for "de", a cut word or one-letter abbreviation. (DEC-0025)
- A potion is "Poción de" and its GMST effect, its grade feminine, never cut without a width budget. A Sanguine item's adjective agrees with its effect, holding the Spell name verbatim; "sanguíneo/a" is lower case. (DEC-0015, DEC-0030)
- An "X Slave Key" is "Llave de esclavos de X"; in prose, "la llave de los esclavos". (DEC-0458)
- Lower case in prose: compass points, Propylon, Santo, Ordenanza, Skaal, magic schools, devotional Maran/Merisan/Stendarran, "dinastía"/"familia" before a dynastic name, "el distrito de X", the prophecy's trials, and nouns the entries name. (DEC-0030, DEC-0049, DEC-0073, DEC-0077, DEC-0078, DEC-0250, DEC-0264, DEC-0290, DEC-0296, DEC-0373)
- Capitals kept: the proper-noun rows (San/Santa, Casa, Templo, ...), "Casas", "Grandes Casas", "Tribunal", "Nueve Divinos", "el Gremio" for a named guild, "el Aquelarre" for the Coven, "las Siete Visiones". (DEC-0030, DEC-0066, DEC-0156, DEC-0264, DEC-0296)
- A god's epithet in apposition is lower case ("Julianos, dios de la sabiduría"); a byname standing for the name keeps capitals ("la Señora de la Misericordia"); only bynames are proper-noun rows. (DEC-0244)
- Bynames and epithets go by sense, Nord and Argonian ones as hyphenated compounds; a gang nickname follows the given name; a personal epithet keeps capitals and the article ("Bronrod el Rugiente"); Breech-Star stays. (DEC-0155, DEC-0335)
- A name cited in prose follows its record's current name field, even against the table, an English misspelling or editor id; a name misspelled once in a series takes the series form. (DEC-0052, DEC-0058, DEC-0073, DEC-0299, DEC-0304)
- Kept in English, unglossed: Juicedaw, Straw, Darkmoor, Berry, the Barenziah 4 pun names; a pun that cannot carry over is lost, not replaced. "Miner" Arobar is a given name. (DEC-0133, DEC-0303, DEC-0313)
- "wise woman" follows the English case line by line; Class names stay "Mujer sabia". (DEC-0186)
- The seven graces are proper names, both content words capitalized ("la Gracia del Valor"); praise of the quality in the player stays lower case. (DEC-0318)
- `proper-nouns.tsv` holds protected phrases like "El Lord Loco" and "¡Lord, Madre y Mago!"; "Viejo aleta azul" follows its record; "Club del Shalk Negro" may stay lower case in prose. (DEC-0133, DEC-0342)
- "tsaesci" the people is lower case, the land capitalized; "'Diez-Lenguas' Weerhat" keeps its quotes where the English has them; spoken lines write the topic id. (DEC-0030, DEC-0356)
- A letter writer repeating an English formula repeats one Spanish one ("Atentamente,"; "Estimado señor:"). (DEC-0302)
- The Tribunal "Hand X" NPCs are "Mano X", the order "Manos de Almalexia"; an Activator with the Hlaalu banner mesh is "Casa Hlaalu" (OpenMW shows it on hover). (DEC-0331, DEC-0335)
- Hetman Abelmawia is "Cacique Abelmawia" as a bare signature, lower case in a phrase. (DEC-0298)

## Topics and links

- Rename a topic id only through `rename_topic.py`; filters naming a class, race or faction stay. One DELETED Dialogue record deletes the English original once all its infos sit under the Spanish topic. (DEC-0004)
- Spanish dialogue links exactly the topics its English links. `layers/core/links.tsv` is the link manifest and the one list of per-line link exceptions, hand-edited from `check` output, never cleared by a reseed. (DEC-0173, TOOL-0301)
- Every topic the English makes learnable stays learnable through the line the English uses, never by an AddTopic or keep row; every AddTopic names a live topic. A topic with no English counterpart that fits no DEC-0348 exception is removed. (DEC-0300, DEC-0348)
- OpenMW links a topic id wherever it starts a word, nothing checked after it, only for an NPC who answers it; painting teaches it. So an id inside a longer word links half of it; a prefix id loses its link inside a longer id. (DEC-0064, DEC-0075, DEC-0235)
- An ordinary-word id at fault is renamed: a place or item to a qualified id ("ruinas de Vas"), a verb or fragment to a noun phrase its responders say ("deberes"); so is a misspelled id. An id linking its own concept or inflections stays, as does "salud" in "Saludos". (DEC-0054, DEC-0064)
- Every line the English links says a renamed id, the teaching line first; a journal uses it only where it says the same thing. An id the English over-links alike stays; a clash with an unrelated verb is fixed in the line; the id fixes the term over a better word. (DEC-0064, DEC-0075)
- Speaker test: a topic no possible speaker of the line answers never links, so its phrase need not be kept, whether dropped or accidental. (DEC-0067, DEC-0076, DEC-0077, DEC-0128)
- Sanctioned drops: links born of mistranslations or typos, common-word accidents, ids a longer live topic subsumes. An accidental link never outranks fidelity, nor does a phrase that only an upstream mistranslation brought in. (DEC-0054, DEC-0078, DEC-0133)
- Reword a Spanish-only stray link only when a real NPC can say the line and answer the topic. Pick no synonym that is a topic id the English does not link ("ancestros", not "antepasados"). (DEC-0235, DEC-0336)
- A topic that reached prose under another name takes the prose's settled form. (DEC-0224)
- Fix a topic an inverted mark blocks by rewording (verb first, lead-in, moved vocative, reported clause), never punctuation tricks; a homonym the English does not link gets a `link-keep.tsv` row; `just links` is the optional diagnostic. (DEC-0150)
- Topic ids take sentence case after the English id's own first capital, title ids included. (DEC-0185, DEC-0356)
- One Spanish topic per English topic across masters; a Spanish info keeps its English id and prev/next. An untranslated or untaught duplicate folds into its partner; a split stays only if each topic is reachable and no NPC answers both. (DEC-0176)
- Books, quest names, DELETED topics and Voice lines carry no links (LINE_TYPES is Topic, Greeting, Persuasion); `protect.links_text` and `Vocabulary.add` skip them. (DEC-0042, DEC-0078, DEC-0133)
- A speaker-sex copy also uses the links.tsv rows of the lines it copies, down its chain; an info aligned by its own id needs its own. A twin's English is its male line's, even after an other-sex look-alike. (TOOL-0276)
- Settled topic ids live in their entries ("vampiros de ceniza", "esclava fugitiva", "Imperio tamriélico" for "Empire", ...). (DEC-0064, DEC-0073, DEC-0141, DEC-0173, DEC-0300, DEC-0487)

## Dialogue

- A twin with the same English matches its siblings whole. All copies of a drifting line take one wording set by the English, terms and required topic ids, never by majority; copies that must differ get a `twins-keep.tsv` row. Voice lines too, sounds apart. (DEC-0056, DEC-0258, DEC-0364, DEC-0455)
- Fillers tracking English tokens (realmente, por supuesto, "Así que", "Oh,") thin to one per paragraph, never two in a row; a fussy speaker keeps the tic; a repeated emphatic is parallelism. (DEC-0049, DEC-0052)
- Keep what the English promises even if the script differs; add no specifics it does not state. A hedge stays a hedge; an agentless passive stays agentless. (DEC-0109, DEC-0128)
- "el Nerevarine" takes the article in third person, none in the vocative. Sotha Sil is male. (DEC-0049, DEC-0331)
- The vocative "stranger" is never "extraño" or "forastero": "viajero/a" by default, else a setting or mood word DEC-0065 lists, or none; the noun stays "un extraño". (DEC-0065)
- A sex-Any line where a speaker women voice describes themselves splits: the original filtered Male, then a Female copy changing only the speaker's words, keeping every topic id; other word pairs go in `twins-sex-words.tsv`. Other lines without a speaker-sex filter gender no speaker word. (DEC-0076, DEC-0274, DEC-0277)
- A Voice line whose filter fixes the player's sex follows it. (DEC-0359)
- A %Faction line with no faction filter reads "la facción %Faction"; filtered copies keep "del/de la %Faction". (DEC-0347)
- A Spanish line overriding a master info reuses its English id, else it adds a second line; a live twin beside a DELETED stub keeps its ids. A Tribunal info Bloodmoon re-saves has one id in both plugins. (DEC-0178, DEC-0351)
- A Choice button granting a spell names it in sentence case, save shrine cures; a title in a Choice literal takes single quotes; "Nevermind" is "Olvídalo." ("No me interesa." where its quest uses it); a button takes a period only where its English does. (DEC-0333, DEC-0339, DEC-0454)
- Blessings take the subjunctive ("Que los Nueve te concedan sabiduría"); "¿Dónde vas?" is accepted. (DEC-0342)
- Fixed formulas ("¡A muerte!", ...) live in their entries and hold in every copy. (DEC-0056, DEC-0062, DEC-0063, DEC-0066, DEC-0073, DEC-0074, DEC-0078)
- Idioms: "sino que" for "but rather", "rumbo a" not "camino de", no Rioplatense "igual" or "te hablo"; "me agradeció que" and "me dio las gracias por" both fine. (DEC-0128, DEC-0139, DEC-0141)
- Character lines (Crassius Curio, Denegor, Bergljot, ...) are settled in their entries. (DEC-0053, DEC-0055, DEC-0077, DEC-0128, DEC-0258)

## Voice

- A published clip never holds a line back: fix the text and list the line to voice again. Say branches playing one recording carry one wording. The owner makes every clip; when line and clip disagree, the text wins and the clip and its provenance entry go. (DEC-0341, DEC-0399)
- A voiced female twin plays its male line's path (Spanish clip, else English) until the owner voices its own `F` path; only a clip a line owns must say its text. (DEC-0399, DEC-0415)
- The plain, curt game opening ("Levántate. Eso es.") sets the Spanish audio. A Say subtitle keeps one sentence per English sentence. (DEC-0135)
- A voiced line translates what its recording says, declared in `said.tsv` (pfp, comment or ear); every PfP rewrite on the master's recording is followed or kept with why; a cry or stage direction is spelled as its recording's Spanish sound, one spelling per description, and an unspellable or unheard sound is bracketed ("[Gruñe]", "[Silba]"). (DEC-0538)
- A subtitle writing a sound keeps a Spanish onomatopoeia ("¡Bah!"); carried-over grunts stay. On an unvoiced line, English interjections take Spanish forms ("em"). (DEC-0194, DEC-0331)

## Books

- Book dialogue takes the raya with Spanish punctuation, tag outside; quoted speech in NPC lines takes straight double quotes, never single; speech after narration in a book paragraph may take either. (DEC-0049, DEC-0144)
- Headings follow names' sentence case; bylines, datelines and ALL-CAPS headings stay. A title line repeats its name field in full unless the English heading differs; Spanish titles drop the English article. (DEC-0044, DEC-0049, DEC-0143, DEC-0291, DEC-0294, DEC-0296, DEC-0298, DEC-0303)
- Book names: sentence case, sense from the book, one shape per document kind, a series with a comma and "vol."/"cap."; an over-budget name shortens by DEC-0157's rungs; a Spell scroll carries the spell's exact name; never "Per.". (DEC-0025, DEC-0157)
- A cited work title is sentence case in straight double quotes, needed article outside, never curly or «»; a thing in the world keeps capitals; laws and charters take capitals, unquoted ("Ley de Gremios"); labels take no quotes. (DEC-0049, DEC-0356)
- Identical English gives identical Spanish across books; a gendered variant differs only by gender. A book quoting another record or reviewed line takes its Spanish and capitals; a dialogue twin differs only where links bind it. (DEC-0143, DEC-0291, DEC-0293, DEC-0294, DEC-0298, DEC-0299, DEC-0304)
- An invoice, contract or recipe list line is no heading: its item part follows the item record's name, the rest sentence case; materials the English lowers stay running text. (DEC-0188, DEC-0296, DEC-0309)
- Sermons close "El final de las palabras es ALMSIVI" (sermon 18 "El final del mundo"); the 36 Lessons keep one word per image; a sermon repeating another's English takes its wording; only hand edits touch sermons. (DEC-0144, DEC-0158, DEC-0186, DEC-0336)
- Verse stays literal, rhyming only when it comes free. Daedric-font inscriptions are capitals; a vocative epithet in an incantation fronts its adjective. The era format "426 3E" stays; 2920 datelines read "10 de Caída de la Escarcha, 2920". (DEC-0049, DEC-0144, DEC-0283, DEC-0356)
- Formula families (deeds, guild charters, city guides, the Dwemer manual frame) are fixed in their entries, the yearbook layout in bk_yellowbook426's note; a family's documents share their Spanish. (DEC-0296, DEC-0298, DEC-0299, DEC-0304, DEC-0309)
- `bk_Yagrum's_Book` and `bk_Artifacts_Tamriel` share one text from the artifact list on; the Saryoni grace texts and shrine MessageBoxes are edited together. (DEC-0316)
- Typography: a signature "-- Name" is "—Name"; an unpaired " -- " break is "..."; quoted thoughts take straight double quotes, period outside. (DEC-0313, DEC-0375)
- The Stranger prophecy reads alike in books and dialogue, subjunctive after a future "cuando". "pesado" for tedious; "la Morag Tong" is feminine. (DEC-0143, DEC-0144, DEC-0296)

## Journal

- Quest titles: an English gerund or imperative becomes an infinitive ("Recoger jalea de scrib"); "Hortator" is "Adalid" in titles too; grace quests read "Templo: Gracia de X". Journal events take the preterite, the present perfect only for a current state. (DEC-0133, DEC-0318)
- Journal flags differing from vanilla are deliberate; never add a second entry at a used index (the engine takes the first). (DEC-0208)
- Two DialogueInfo scripts keep a fixed journal index (TT_Compassion 100, TT_FalseIncarnate 55) by `esm-drift-keep.tsv` rows, the only exception: a master write to a missing index. (DEC-0348, DEC-0350)

## UI and l10n

- Engine UI strings, in `layers/core/assets/l10n/<Context>/es.yaml`, take common Spanish software-menu forms, exempt from the plugins' LatAm target; file location draws the line. (DEC-0145)
- A malformed l10n file drops its context to English. `just l10n` checks the files against the pinned en.yaml; `just spell` and `lint` read their values, ICU syntax blanked, `variety` not. (DEC-0145)
- A GMST-covered l10n key copies its GameSetting's Spanish, others take sentence case; other renderings are DEC-0147's and `docs/evidence/145/20260909-l10n-term-table.md`'s. `sDifficulty`, `sEasy` and `sHard` must exist as GameSettings, else OpenMW shows English. (DEC-0145, DEC-0147)
- GameSetting strings take sentence case, a sentence ending in a period; `sKeyName_*` and the start-cell settings are kept; `sDefaultCellname` is "Tierra salvaje". (DEC-0184, DEC-0499)
- Persuasion and refusal titles ("s" + topic id) are Spanish. (DEC-0178)
- Engine-read values: `sMagicCreature01-03ID` and sMagicFabricantID keep creature ids; sLevelUpMenu1 is "Has subido al nivel", no trailing space. Summon effects say "Invocar"/"Llamar". (DEC-0200)
- Tutorials use LatAm input words ("presiona", "haz clic"); a controller is "control", never "mando"; the mouse "ratón". (DEC-0135, DEC-0335)
- The class quiz is a present-tense scene in tú; each answer stands alone, as OpenMW shuffles them; a question only where the English asks one. Levels 5 and 9 share one text. (DEC-0139)
- Labels: Enchant skill "Encantamiento", menu "Encantar"; Willpower "Fuerza de voluntad"; Armor Rating "clase de armadura"; abilities "Rasgos"; visible GameSettings are Spanish ("Preferencias"). (DEC-0186, DEC-0221, DEC-0335, DEC-0364)
- A description family shares one wording; DetectAnimal uses the Calm/Frenzy list words and "todos los tipos de monstruos". (DEC-0359, DEC-0364)
- Armor side labels are "izq."/"der."; gloves, artifact names, Choice menus and price lines spell it out. (DEC-0310)

## Cells

- Prose, topic ids and signs naming a place use its cell label's words, in natural order ("la Tesorería Hlaalu"); fix a wrong label by renaming the cell with `rename_cell.py`, one place one name; a manor is named as its cell. (DEC-0014, DEC-0333)
- A cell whose English is a bare proper noun keeps it; a generic head noun is translated. Cell names are title case; "de(l) + title-holder" keeps its capital. (DEC-0187)
- A cell id covered by an English filter, GetPCCell or ShowMap prefix starts with that prefix's Spanish, then ", <Parte>" ("Vivec, Hlaalu, Tesorería"); a Spanish filter covers exactly its English's cells. Dwemer ruins read "<Nombre>, Ruinas". (DEC-0236)
- A sign or banner names its cell verbatim with its capitals; a Vivec canton sign takes natural order; enchanter banners say "Encantador", a woman's the feminine; banners naming the place otherwise keep their form. (DEC-0014, DEC-0333)
- Never delete an English-named cell file. DELETED records delete by RefNum every live vanilla reference of a renamed cell across plugins; an expansion's reference needs a stub in its own plugin re-declaring the Spanish clone, compared as the union of all plugins' records. (DEC-0162, DEC-0351)
- Cell forms ("Barracones" by what the room is, ...) are fixed in their entries and rows; a cell word must not paint a wrong topic. (DEC-0129, DEC-0333, DEC-0335)

## Build and tooling

- An overridden record starts from the last master's and changes only translatable text, never bytecode; a script edit changes only `Script.text` literals and names, each line within 512 bytes. Only the Morrowind plugin overrides a base-game record; live journal and info ids never change. (DEC-0200, DEC-0202, DEC-0316, TOOL-0560)
- `layers/core/plugins/` is the only source; git (fc08b69d) holds the upstream plugins; parity is with the GOG masters. (TOOL-0358)
- DialogueInfo identity is (type, id, topic); vanilla reuses some ids under a second topic. (DEC-0045)
- The Spanish plugins in `layers/core/layer.toml` are the core layer; a child layer declares one parent; a changed field takes the child's term scope. (TOOL-0369)
- Source filenames keep Spanish letters (`tools/tree/split.py#safe_name`); the Morrowind.ini text is `Ini` records in `layers/core/ini/Morrowind.json`, packed back by the build (`tools/build/ini_text.py`).
- `align.py` writes atomically and `ctx` drops a stale candidates sidecar: rerun alignment after an interruption. Spellchecking asks `hunspell -l`, never `-a` (`tools/checks/spell.py#ask`).
- `just voice-ui` voices lines by tone (a direction is the line's own) and reviews clips, marks and past decisions; `voice-clone` clones a bank or tone, `voice-fill` makes candidates to review (only a used take is published), `voice-stale` tracks edits; a mod's other words show under the English. (TOOL-0509, TOOL-0512, TOOL-0513, TOOL-0514, TOOL-0518, TOOL-0519, TOOL-0527, TOOL-0528, TOOL-0537)
- The voice UI caches English voiced lines; a Spanish edit rebuilds its catalog without masters. (TOOL-0542)
- A `voice-tones` direction is written "gruff,slow" (each write rewrites rows so), sent as "[gruff, slow]". (TOOL-0541)
- Invented names keep the English stress; `voice-pronunciations` respells sent words only. (DEC-0557, TOOL-0558)
- `voice-text` holds a voiced line to its own clip's text (keeps: `voice-text-keep.tsv`), a twin on its male line's path to nothing, on its own to its `F` clip, twins of one recording, and lines of any topic on one sound path unless cries or no speech, to one text; a provenance entry is a mark or `review`ed clip. (DEC-0399, DEC-0415, TOOL-0507, TOOL-0543)
- `align` writes `said.tsv`'s English into the `said` column, `en` staying the master's; translation checks and the mod build read it. `said` fails a bad, orphan or no-op row and a stale keep; a mod's unjudged rewrites are ratcheted `open`. (TOOL-0539)
- `just voice-drop` deletes a clip not saying its line's text; `just voice-prune`, after any edit of voiced lines, the unpromoted takes saying old words (TOOL-0543). Promoting a twin's clip moves it to its `F` path, deleting back; `player_sex unsplit` drops a removed twin's clip no other line plays. (DEC-0399, TOOL-0508)
- `rename_topic.py` writes the DELETED stub, refuses a live English id without `--force`, and rewrites `topics.tsv`, `links.tsv`, keep rows (as `rename_cell.py` does), errata rows and synced pair hashes, in mod layers below too; `--english` picks one of two sharing an id. (TOOL-0301, TOOL-0369, TOOL-0468, TOOL-0488, TOOL-0502)
- Batch round trip: links.tsv rules spoken links (`links_new`, `unprotect`; a mod layer drops parent rows by note, rows follow moved text), whole-word `protect` the rest; apply ignores ctx `context`. (TOOL-0325, TOOL-0327, TOOL-0493, TOOL-0496)
- A batch script item is never link-checked (OpenMW links no Choice or MessageBox); its "en" is the English script, its `pair.other_es` the other half's (`tools/edit/batch.py#check_item`).
- `batch-extract` takes a DialogueInfo as `<id>@<topic>` and skips an accepted female twin that only scan rows name; `spell-batch` checks a Choice item's shown strings; `just run finish` fails, applying nothing, if it cannot run (`tools/runs/run_loop.py#spell_report`).
- Every link tool matches topic ids as OpenMW's KeywordSearch does; a reference text counts only its whole-word links. (TOOL-0142)
- A voice run's chunks come from `just voice-unit <bank|all> <name> [--skip <bank>]`: the bank's lines and every line that must read the same, each such set whole in one chunk; cries are left out. (TOOL-0545)
- A run is `just run prepare`, the workflow, `finish`, then `finish --apply`, refused while a chunk is blocked, a dispute open or verdicts unwritable. `finish`, the only apply for a file with verdicts, accepts draft pairs and pairs it edited on both halves, and drafts the subject. (TOOL-0345, TOOL-0429, TOOL-0452, TOOL-0457)
- `just play` runs fresh builds in its own profile, buttons and maps redrawn in our font. (TOOL-0515, TOOL-0516, TOOL-0517)
- `bookart` fails a map label whose letters leave the original's canvas; drawing refuses one. (TOOL-0540)
- Nix pins the Rust CLIs; `nix develop` is the only setup step (`docs/DEVELOPMENT.md#setup`).
- A variety lexicon row needs no code change (`tools/checks/literals.py#required` derives each prefilter); "achís" is on the vosotros stop list. (DEC-0194)
- `tools/edit/sentence_case.py#sign_names` exempts an Activator named as its cell's sign; a shortened sign takes a `name` row in `layers/core/tables/case-exceptions.tsv`; lint fails a `name` row matching no Spanish name. (DEC-0333, TOOL-0181)
- `batch-apply` skips the variety gate only under a note "keeps archaic register: <why>" and refuses a pair left alike unless a note starts "unsplit:" or "identical:". (TOOL-0465, TOOL-0466)

## Checks

- A check passes on its exit code and summary counts at the runner's thresholds (`tools/checks/runner.py#metrics`, 0 for gates); a later success erases no failure. `ratchet.tsv` pins counts not yet 0, failing on any change; `just ratchet` writes them back. (TOOL-0087)
- `lint` also fails a lone "d" in a name and a name over its list's pixel budget (`layers/core/tables/font-widths.txt`). (TOOL-0087, TOOL-0301, TOOL-0374)
- `typography` gates marks, spaces, invisible characters, quotes, "--", lowered capitals, numbers, gold, months, "Lord", placeholders (glued letters fail) and book tags; its name rules count apart, core ratcheted. `topic-graph`, `topic-collisions` and `links` are diagnostics. (TOOL-0301, TOOL-0464, TOOL-0500)
- `tools/tree/keeps.py` reads every TSV exception file; a stale row fails, save in `variety-keep.txt` and `spell-nofix.txt`; `reasons` fails a keep, errata or lead row with no reason; a row marks a finding that is no fault, never unfinished work. (TOOL-0181, TOOL-0555)
- A keep row's pinned column holds the exact text it judged (`Keeps.key`): `audience-keep` and `speaker-sex-keep` spanish, `twins-keep` variants (sorted wordings); an edit leaves the row stale and the finding judged afresh. (TOOL-0550)
- No git hook: the committer runs a full `just check` before a commit; unit tests run git with no `GIT_*` variable. (TOOL-0526)
- `just changed [ref]` lists each player-visible text the working tree changes against HEAD (or ref) in every layer's plugins, stores and ini: plugin, record, old, new; `just precommit` runs `just check`, then it, before a commit. (TOOL-0549)
- `docs/checks.md` gives each check of the set its guard, report, fix tool, keep file and entry; a unit test holds it to `commands_for`; a new check, tool or keep file updates it in its commit. (TOOL-0529)
- `just check` aligns once and runs each check once: `align` and unit tests first, `BESIDE_ALIGN` checks beside them, then the rest, longest first, capped by cores and memory; a new check waits for `align` by default (`tools/checks/runner.py#commands_for`, `#jobs_for`).
- An interruption ends every live check; a failed one prints its logs. Unit tests run a module per worker on all cores but one, longest first, passing only if all load and pass; a test writes only its temp dir and reads no real table. (TOOL-0523)
- Checks read dumps and plugins once, via `tools/tree/english.py#load`/`tools/tree/shared.py#parsed`, never `json.load`; speed-ups change no output; skips need exact tests; runner hashing is serial; the end rescan skips files whose lstat held. (TOOL-0405, TOOL-0494, TOOL-0521, TOOL-0524, TOOL-0525)
- Reuse (`just check-quick`) never verifies: only a full `just check` does, and `--ratchet` refuses a receipt with a reused row; reuse needs every input, traced or declared, unchanged since a passing run. (TOOL-0440, TOOL-0522)
- Spelling: `just run finish` runs `just spell-batch` on a run's verified text before apply; add a researched allowance, never weaken accurate Spanish; a `spell-allow.txt` row lives while used, its reason fitting its hits. `just spell` splits at a literal `\n`. (DEC-0331)
- `coverage` reads a missing record as untranslated and gates every live field in either language; an English Script showing the player text needs a Spanish override or a `coverage-keep.tsv` row saying why it is dead. (DEC-0178, DEC-0202)
- `esm-reverts` checks each non-text value against the masters, script ids too (mapped renames pass; keep rows in `esm-drift-keep.tsv`), and each info link names an info; `cell-stubs` needs 0 missing and 0 orphan deleted RefNums. (TOOL-0478, TOOL-0562)
- `cell_refs.py` checks that every cell argument, live English records included, names a live cell (a bare multi-word one by its first word where the engine compiles it); `rename_cell.py --repair` fixes dead ones. `cell_parity.py` compares each Spanish cell value with its English per role and live copy, via `topics.tsv`.
- `twin_drift.py` holds at 0 one English line said two ways (per speaker, else topic, Voice apart; literals by English), excusing agreement, Voice sounds, the cross-faction %Faction article, `twins-keep.tsv` rows (their accepted wordings, pinned) and split halves' `twins-sex-words.tsv` words; on shown text, female twins apart. (DEC-0258, TOOL-0453, TOOL-0456, TOOL-0550)
- A script literal also matches a Journal, GameSetting or Book that repeats its English as a line or quote; lines differing only by a race name agree outside it, only in format in words. (TOOL-0460, TOOL-0501, TOOL-0503)
- `lint` fails a multi-word Npc name's word lowered in a name the English capitalizes; a `proper-nouns.tsv` row fixes it. (TOOL-0459)
- `speaker-sex` gates at 0 a spoken line a woman can say and reach that describes its speaker in the masculine, save `speaker-sex-keep.tsv` rows; a Not- filter bars only a match. (TOOL-0462, TOOL-0492)
- `audience` gates at 0 a spoken line (one a mod or the errata defines, or whose speaker an Npc of one turns to another sex) two shipped builds (core, core with each mod layer, the bundle) give one text but another player-sex audience; an `audience-keep.tsv` row excuses only the exact Spanish it judged. (TOOL-0547)
- `just ctx` and batch items show a record's errata, lead and keep rows and their cites, and a spoken line's `audience` in each shipped build (`tools/checks/audience.py#Hearing`; a mod layer's line is seen from its own builds, core's too where it keeps core's Spanish); where builds differ, the Spanish names neither sex, and briefs judge by it, not filters alone. (TOOL-0548, TOOL-0554)

## Release

- `just release` ships loose files, no BSA or `openmw.cfg`: `LEEME.txt` (OpenMW 0.51 minimum) and `pegar-en-openmw.cfg`, a marked `data=`, `content=` and `fallback=` block pasted at openmw.cfg's end, no `config=` chaining (docs/DEVELOPMENT.md#the-release-folder). `fallback=` lines cover only the ini text keys (`tools/build/fallback.py#TEXT_KEYS`); a missing one fails the build.
- The release's default font is `layers/core/assets/Fonts/TES3ES_Cards.*` (the paste block's last `fallback=`), rebuilt byte for byte by `just font`; `just glyphs` requires every text character outside Daedric-face spans in its cmap and Codes. Never drop "¿" or "¡". (TOOL-0374)
- The version lives in the layer's `layer.toml`; a release starts with a bump and writes `release/<release>-<version>.zip`, its folder unversioned. (TOOL-0369)
- Bare `just release` releases every layer and the bundle. A version's first release from a clean tree writes its zip and a row of core's `releases.tsv` (folder hash); a matching row is `unchanged`; other content or a dirty tree is refused, or with `--dirty` zipped as `-dirty`, no row. One refusal writes nothing. Every layer shares core's version. (TOOL-0532)
- Each release's notes come from the commits since the last `v*` tag, Spanish then English. `just publish --notes-file` makes a GitHub draft `v<version>` of the clean zips, the bundle's included, only when rows, zip hashes, the commit on `origin/master` and tags agree; the owner publishes it. (TOOL-0533)
- `just bsa` packs the tracked asset overrides for the custom engine only (`justfile#bsa`).
- A Spanish plugin, its directory and companions take the English plugin's name plus " (es)" (`Morrowind (es).esp`); `content=` lines are unquoted. Each is a master file listing every plugin before it at built size. (TOOL-0370, TOOL-0559, TOOL-0561)
- A mod layer's plugin is its pinned mod on core: logic less `overrides.tsv`; core's order, renames, clones, journal flags; sex splits, its own too; own text else core's (same English, reviewed format, clip); a voiced line's own text must say the clip. (DEC-0479, TOOL-0480, TOOL-0481, TOOL-0482, TOOL-0483, TOOL-0484, TOOL-0485, TOOL-0489, TOOL-0490, TOOL-0495, TOOL-0497, TOOL-0498, TOOL-0536)
- A twin whose line a mod moves to another recording plays that path plus F when that is a Spanish clip, and says its text. (TOOL-0546)
- Mod layers load by `after`; layered checks gate at 0, drafts nothing; excuses cite `DEV-`s. (TOOL-0486, TOOL-0491, TOOL-0492)
- The release ships `layers/core/assets/l10n` (DEC-0147). Own text CC BY-NC-SA 4.0, code MIT; `LEEME.txt` names Bethesda and the AI voices and credits no upstream translation; a public release ships only own art. (DEC-0469)
