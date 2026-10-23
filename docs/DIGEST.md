# Digest

<!-- history-note -->
> This file holds only what is in force. Superseded entries and older
> wording are deleted; git keeps them. Find an entry with
> `git log -S DEC-0417`, a run with `git log --grep RUN-A385`, and old
> wording with `git log -S "<phrase>" -- <file>`. Commits before
> DEC-0447 spell these `## 417.`, `DECISIONS 417` and `A385`.
<!-- /history-note -->

The live rules of DECISIONS.md and TOOLING.md, by topic. Each line ends
with the entries it comes from, one `DEC-NNNN` or `TOOL-NNNN` token per
entry, no ranges; the logs hold the why. A new entry adds or updates its
line here in the same commit, and one that supersedes another deletes it
and its cite (DEC-0447). `just digest` (`tools/checks/digest_check.py`, in
the check set) fails when an entry has no cite here or a cite names none.

## Scope

- The target is vanilla Morrowind GOTY as GOG ships it, translated end to end; mods come only after vanilla, each as its own 1:1 plugin. Upstream was only a bootstrap. (DEC-0348)
- The plugins carry only the translation: every non-text value equals the GOG masters, save DEC-0348(3)'s exceptions. Info order is fixed only where a prev_id contradicts the English. (DEC-0348, DEC-0351)
- Base-game slips are rows of `corrections.tsv`, never core edits, built as `Correcciones (es).esp`. An Npc, Creature or Spell row takes only `objects.py`'s fields, one flag bit per row. Its check ties each old value to the master, refusing unknown ids and inert changes; no row changes text. (DEC-0431, TOOL-0476)
- A slip's evidence: its script comment, sibling run or other races' clips, read against the setting scripts and first-match rule; for an Npc, Creature or Spell leaf field, its id, name or mesh, siblings, a line naming it or an engine rule. No row makes a line unreachable; a repeated pattern goes to the owner. (DEC-0433, DEC-0475)
- A Spanish PfP layer is the fix path; the corrections plugin waits, its log and checks live. `pfp-leads.tsv` keeps each lead's version, hash and verdict, ruled by DEC-0473. (DEC-0473, DEC-0477, TOOL-0471)
- `corrections.py` copies each logged line from core, refusing text, identity, order and `flags`, save a script delimiter fix. A null was adds a quest flag or a tied filter in a free slot, a null now drops a flag; PcSex takes the top free slot. (DEC-0431, DEC-0434, DEC-0472, TOOL-0389, TOOL-0467, TOOL-0474)
- Strings English on purpose (engine ids, key captions, in-world languages, test records, opaque Argonian names) stay, each with a reason in a permanent section of `spell-allow.txt`, whose "untranslated" section holds only pending work. (DEC-0012)
- English slips are repaired by their evident intent, journals included; a slip that changes only a fact stays, unless it makes a sentence contradict itself or misdirects the player. (DEC-0067)
- Topic, Greeting, Persuasion and Voice lines that gender the player get a stored female twin after the male line (PcSex), gated so no half changes alone; a line only she hears (a twin or a PcSex 1 line) that loses a topic id carries `@word#`. (DEC-0388)
- To her: "la Encarnada", "la Elegida", "la Nerevarine", "señora", "hermana"; prophecy texts and %PCRank keep their form. Speaker-sex pairs split as four-way chains, and a six-filter line is reworded neutrally. (DEC-0388, DEC-0390)
- Her sex: a bait meant for her, a bark at her that does not name Nerevar, a comparison or group that counts her and advice with an adjective on "te" agree with her; nothing agrees across a rank tag or %PCRace, which becomes a form of address. (DEC-0393, DEC-0398, DEC-0443)
- Masculine stays for an "another" still to come, the speaker's mixed following and a task noun after "de" (it agrees after "como"); "una" before a masculine group is reworded away. (DEC-0398, DEC-0408, DEC-0443)
- A rank written out about her takes her sex with its article and adjectives, reworded where Spanish has no feminine (DEC-0445 lists the doubtful forms); "un %PCRank" meaning her counts; around the %PCRank tag the words are reworded. (DEC-0444, DEC-0445)
- A split male line takes `PcSex` 0 last, in the highest free slot, its twin `<M>F` 1 there; `player-sex-pairs.tsv` and the `player-sex` gate hold the halves by hash, a row `draft` until `sync` accepts it. Tools read markers through `tools/tree/markers.py`. (TOOL-0389)
- The gate fails an accepted twin equal to its male line (unless its note starts "identical:"), one that agrees across %PCRace or keeps a masculine article before a word it made feminine; the scan fails a twin whose Choice labels its verdict names went unchanged. (TOOL-0389)
- `split` and `unsplit` follow the engine's prev_id order, relinking only the male line's own file outside a renamed topic, and `split` refuses a shape a later plugin or the file order would break. (TOOL-0395)
- A female twin carries its male line's `variety-keep`, `spell-nofix` and `link-keep` rows; `split`, `reslot` and `batch-apply` refuse a listed line, even forced, unless `--allow-protected <id>` names it. (TOOL-0412)
- `player-sex-reviewed.tsv` holds one verdict per spoken line of a split kind, the scan's only source; an unreviewed line fails the check set, and only `player_sex_review` writes rows. (TOOL-0424)
- A noteless none verdict on a line with a comma-set phrase a split twin feminizes is unreviewed (`tools/checks/player_sex_scan.py#doubted_address`). (TOOL-0463)
- A pass that edits dialogue judges its spoken lines: its verifiers, like the sweep (`.claude/workflows/sweep-player-sex.js`), judge by `docs/briefs/player-sex-verdict.md`, and `just run finish` writes the verdicts after apply and names the run's lines still unreviewed. (TOOL-0429)
- Pass 6's done test counts only the required batches; the voice units are an optional backlog, and the regular text gets no full meaning reread. (DEC-0311)

## Process

- Git is the archive: the tree holds only what is in force, and whatever is superseded, resolved, orphaned or finished is deleted. One token per entry or run (`DEC-0447`, `RUN-A392`, sub-item `DEC-0399(3)`); a reason is written once at its widest scope; an entry is Rule, Why and Rejected. (DEC-0447)
- Log headings read `## DEC-NNNN.` and `## TOOL-NNNN.`; a live file cites an entry or run only by its token. `just cites` fails a malformed or dead token and a retired spelling outside a `<!-- history-note -->` block; `just digest` fails a log with no entry. (TOOL-0448)
- Each doc rule of DEC-0447 is a gate: a commit that deletes or moves an entry, plan, brief or evidence file rewrites its inbound cites and deletes what it orphans (`just orphans`), and `just sizes` fails STATUS, DIGEST or an entry over its fixed cap (`tools/checks/sizes.py#over_caps`). (TOOL-0448)
- A record key starting with "_" is editor-only text that the build strips. A choice local to one record goes in its `"_note"` (at most 300 characters, only what the English and rules do not show) on the chain's original line, pinned to the lines that show it. (DEC-0006)
- `just notes` fails a bad pin, a note on a copy, an over-long one or one repeating a keep reason; ctx and batch-extract show it, an item's `rationale` writes it. (DEC-0006)
- One record id in several plugins carries the same best Spanish in every copy; a fix is done when all agree. `just en <id>` without a type shows them all. (DEC-0011)
- No script edits a record in `spell-nofix.txt` (deliberate misspellings) or `variety-keep.txt` (archaic register); a row protects only what its comment names, only the owner removes one, and listed records get hand review. (DEC-0003, DEC-0039, DEC-0313)
- Whoever rewrites a clause fixes every meaning error in it and notes errors elsewhere in the line; a meaning error is never out of scope. (DEC-0041)
- A title or sense decision needs the whole relevant quest or book read first, mechanics checked where they decide it, to keep a rendering or change it; notes and disputes cite the decisive evidence. A sweep on an English word checks each hit's speaker and sense. (DEC-0055)
- Opus writes and verifies every prose batch; Sonnet writes only flag-driven passes. Extract chunks right before their run; no two units of a run carry one record. The Codex CLI is not a writer. (DEC-0051, DEC-0068)
- A fix routed to a twin outside its batch goes in the batch's commit, by a script with an expected-before check that refuses any line with a Spanish clip. (DEC-0359)
- Restore a dropped placeholder such as %PCName by a checked direct edit, never by forcing the placeholder guard. Louis Beauchamp keeps his false starts and "barco volador"; everyone else says "aeronave". (DEC-0086)
- Each layer keeps every part under `layers/<id>/`, declared by `layer.toml`; `tools/layout.py` owns every path. `scratch/` is untracked and never cited: briefs go in `docs/briefs/`, committed before a run, plans in `docs/plans/`, an entry's files in `docs/evidence/<entry>/`. (TOOL-0369)
- `just doc-paths` fails when a live doc cites a path git does not track, DECISIONS and TOOLING entries included. Record skips of `just spell` live in the layer's own `spell-skip.txt`; the inherited word list holds words only. (TOOL-0369)

## Terms

- `layers/<layer>/terms/collection.json` is the one term store, with stable concept ids; a nonempty `rationale` documents a term, and each decision ref is live. Run `just term` before disputing a rendering. (TOOL-0080)
- The English settles a term; a corpus count only breaks a tie. Other Spanish translations are informative only, a rejected one in the term's `rejected`. Whimsy is fine where a Spanish speaker gets it. (DEC-0028, DEC-0445)
- Every name change gets a term whose rationale says why, the retired form in `rejected`; quoting lines are swept and a topic named after it renamed. A common word lint would match inside other names gets no term; DEC-0159 lists them. (DEC-0159)
- A prose divergence from a term closes one way: take the term, add a scoped exception (another sense, or a spelled-out shortened name), or add the plural. An exception whose reason does not describe its line may hide a second rendering. (DEC-0214)
- A term's `matching` may carry `excluded_english` (`{pattern, reason}`) or `names_only: {reason}`. Rules never apply to name fields, act both ways, beat an overlapping exception and fail stale when they excuse nothing; never widen a pattern for one record; match forms must not catch a kept name. (TOOL-0080, DEC-0159)
- An English word left in Spanish prose is translated; DEC-0013 lists the kept loans (Lord, Lady, Armiger, ghoul, khan, Milady/Milord) and "gólem". (DEC-0013)
- Prefixes join as the RAE writes them ("vicemariscal"); a typo copied from the English is fixed. (DEC-0331)
- An English item head takes one Spanish word on every family ("Cofre", "Casco", "Mandoble"; Bonemold "de hueso", in prose "pasta de hueso"); a distinct English word keeps its own ("Cómoda"). (DEC-0016)
- Coined names: a real word becomes a real word, a transparent coinage a Spanish coinage on a native pattern, "X de Y" last; opaque coinages and proper names stay; match the English register and prefer dialect-neutral words; never a real-world diagnosis. (DEC-0031)
- Spell, effect and item names are faithful first, one Spanish word per English family word on every member; flame weapons say "de llamas" on every rung, Fire "de fuego". Forms are the `.spell` and item terms. (DEC-0152, DEC-0154, DEC-0156)
- Creature, NPC, item and book-title forms are their type's terms (`.creature`, `.npc`, `.weapon`, `.armor`, `.clothing`, `.book`); prose names a creature as its record does; "-lord" is "Señor" before the species. (DEC-0066, DEC-0154, DEC-0155, DEC-0156, DEC-0157)
- The iron/silver/steel "-slayer" family is `slayer-weapon-suffix.weapon` ("Mandoble"; "-cleaver" Partidora, "-mauler" Almaina).
- When a later master rewrites a text, the rewrite is the source; a blanked name stays blank. Two vanilla data bugs ("Mano de Azura", "Tiro firme insuperable") stay apart from their twins. (DEC-0152, DEC-0205)
- "Magicka" is "magicka" (feminine, no plural) wherever the English says or misspells it; "magia" is magic; archaic "magick" stays. (term `magicka.attribute`)
- Oblivion the plane is "Oblivion", never "la Inconsciencia"; the mental state may be "inconsciencia". (DEC-0157)
- Daedra Lord is "señor daedra" and Daedric Prince "príncipe daedra" (`daedra-lord.legacy`), lower case in prose. (DEC-0046, DEC-0067)
- Ranks: different English ranks take different Spanish and no English word survives on a badge. The Great House ladder is Secuaz, Servidor, Juramentado, Letrado, Vocal; "Master X" is "X maestro"; the other ladders are terms. (DEC-0071, DEC-0072)
- Every arch- title takes "archi-", save the fused "arcipreste" and "arzobispo"; "supremo" renders only supreme, chief or High. (DEC-0072, DEC-0233)
- Magister is "magíster", "magísteres", lower case in prose; "gran maestro" is only Grandmaster. A retainer is "servidor", never "vasallo"; kin is "parientes"; "simpatizante" only for sympathizer. (DEC-0046, DEC-0071)
- The class Enforcer is "Matón" (`enforcer.class`), shared with the Camonna Tong Tough; Witchhunter is "Cazador de brujas" (`witchhunter.class`).
- Outlander is "forastero/a", reserved for outlander/outland (lint reports other uses); foreigner "extranjero"; outsider "de fuera" or "ajeno". A guild or House steward is "administrador/a" (`steward.legacy`). (DEC-0065)
- Gold: a numeric sum is "N de oro", never "monedas/piezas de oro", save the book wordings DEC-0060 keeps; "draques" only for drake; septims stay "septims". (DEC-0060)
- The months are capitalized proper names as the sMonth GameSettings show them; Frostfall is "Caída de la Escarcha". (DEC-0143)
- Killing: "murder" and "assassin" are asesinato/asesinar/asesino; plain kill is "matar", formal "dar muerte"; a Morag Tong writ killing is an execution, never asesinato. (DEC-0189)
- "fetcher" is "recadero/a" (`fetcher.slur`); "s'wit" and "n'wah" stay, lower case mid-sentence; in-world words take no italics, asterisks or quotes. (DEC-0192)
- Places and lore: the Heartland "las Tierras Centrales"; a scathe "cenagal"; Nocturnal "Nocturna"; Coldharbour "Puerto-Helado"; Ebonheart never "Ciudad de Ébano". Terms hold the others and the reasons. (DEC-0060, DEC-0297)
- Named things: "la Navaja", "el Tenedor", "la Melena" (feminine whatever the holder's sex, `mane.title`); a named artifact or company with no record keeps the English capitals (`layers/core/tables/proper-nouns.tsv`); "la Caza". (DEC-0156, DEC-0294, DEC-0304)
- Honor is "honrar" ("glorificar" only for glorify); "Rogue Telvanni" "Telvanni renegados"; Devil "diabólico", Fiend "maligno"; Rally "Envalentonar"; a Nord reaver "asolador"; "dios-rey" (`god-king.legacy`). (DEC-0156, DEC-0185, DEC-0209, DEC-0214, DEC-0220, DEC-0222, DEC-0224)
- Phrases: "red de contrabando"; Skaal "atone" "compensar"; "Templo" only for the Tribunal Temple; "buscar un sanador"; Mephala "Tejedora de Telarañas", never bare; "Drake" "Draque", "large mug" "jarra grande", sneaking "moverme a escondidas" unless "sneak" links. (DEC-0059, DEC-0128, DEC-0214, DEC-0347, DEC-0364)
- Single-term rows: `chieftain.thirsk` "el líder", `snow-wolf.creature`, `master.legacy` "maestro de la seguridad", `dumac-dwarf-orc.epithet` "Enano-Orco". Per-record calls (the Lord birthsign "El Señor", the Seven Curses' "Desesperanza", "Berry") are record notes.
- Single renderings: "trigo de mecha", "Reina kwama", "Bretón", "asesinato vil", "gremio de oficios", "dioses-reyes", "jefes de ciudad", "cuidador", "Pasamuros", "Su Reverendísima", "Ciudadela Portón". (DEC-0016, DEC-0031, DEC-0066, DEC-0067, DEC-0141, DEC-0293, DEC-0302, DEC-0304, DEC-0307, DEC-0313, DEC-0331)
- Many renderings live in term rows only (yurta, "riscazor", Quemabuche, "autómata", "carterista", "Torre Adamantina", "Cilicio" and more): run `just term`.
- In their entries: "señores" for plural lords, "etapa", "guarnecer", "desprenderse de", "sanador", "los tres buenos daedra", "el sabio X", "los Transmutados", "aparición" for wraith; "Brea de tumba" is a record note. (DEC-0009, DEC-0054, DEC-0075, DEC-0076, DEC-0139, DEC-0291, DEC-0296, DEC-0299)
- Book series forms and bynames live in book entries, terms, proper-noun rows and book notes; follow a series' earlier book. (DEC-0293, DEC-0294, DEC-0298, DEC-0303, DEC-0304, DEC-0309)

## Register

- The target is neutral Latin American Spanish, Mexican usage breaking ties: "ustedes" with third-person verbs for vosotros, `variety-lexicon.tsv` words replaced, tú the informal address. (DEC-0039)
- Vosotros and reverential vos only where the English marks the archaic or sacred register (`variety-keep.txt`), never for foreigners or Imperials; in the 36 Lessons a group takes vosotros, a god or lord addressed by an inferior vos. Kept books also keep `archaic` lexicon forms, never a peninsular word. (DEC-0039, DEC-0158, DEC-0506, TOOL-0505)
- NPC lines and letters to the player use tú, and a rank vocative does not switch to usted. Between book characters address follows the relationship the English marks, one form per ordered pair per book; honorifics take the third person, "Vuestra Majestad" only archaic. (DEC-0041, DEC-0042)
- A calque (English order, passive, possessive, article, literal idiom, verb-for-verb) is an error even when each word is right; any pass may restructure the clause to remove one. (DEC-0040)
- Coger and vale go by sense, as DEC-0041 maps them; "tomar" only for routes and payment. (DEC-0041)
- Peninsular words are `variety-lexicon.tsv` rows (coste, camarero, ir a por, "pinta" for looks, ...); "tipos de mala pinta" and "yegua pinta" stay. Not a row: "atracar". (DEC-0041, DEC-0042, DEC-0268)
- Peninsular words met in review are lexicon rows or their entries' rulings (enhorabuena "Felicidades", algún que otro "uno que otro", al uso, ni de lejos, gamberros "vándalos"). (DEC-0052, DEC-0078, DEC-0139, DEC-0143, DEC-0145)
- "entrar a" a place, Mexican tie-break; "often" is "a menudo" or "suele", never "seguido"; "report back" is "ven a informarme"; unarmed "a mano limpia". (DEC-0073, DEC-0075, DEC-0076)
- No leísmo: direct objects take lo/la/los/las, indirect le/les; le stays only in the cases DEC-0047 lists. (DEC-0047)
- "ya" + present perfect becomes the preterite; a bare present perfect is not rewritten in bulk. "deber de" marks supposition, "deber" obligation. (DEC-0059, DEC-0194)
- "solo" and the demonstratives take no accent, nor do the 2010 monosyllables ("rio", "guio", "hui"); every exclamative clause and tag question opens its own marks. (DEC-0049)
- "Culto Imperial" is capitalized as the organization; sewers are "alcantarillas"; a mistranslating topic id is renamed by its sense; a description or binomial is lower case, a unique named thing capitalized; compounds take the RAE one-word form; "u"/"e" go by sound. (DEC-0026, DEC-0384)
- Numbers: up to four digits take no separator; five or more are grouped in threes with a plain space ("30 000 de oro"), never U+00A0, point or comma. Years, era dates, ids, colour codes and script code never change. (DEC-0076, DEC-0077, DEC-0217)
- Where a line cannot be split by player sex (journals, scripts, settings), a word about the player is masculine; a line rewritten anyway prefers unmarked wording when as natural, keeping every topic id. Earlier neutral wordings stand. (DEC-0075, DEC-0077, DEC-0135, DEC-0139, DEC-0143, DEC-0265, DEC-0388)
- A gender the English does not mark is not added ("el alma sabia"); an English capital on a common noun is not copied ("las artes de la necromancia", "nuestro arte"). (DEC-0295, DEC-0306)
- "muthsera", "serjo", "kena", "sera" and "sedura" are lower case as vocatives and before a name mid-sentence; a signature line or a sentence start keeps the capital; the `typography` gate enforces it. (DEC-0299, DEC-0378)

## Names

- Record names use sentence case; demonyms and race adjectives are lower case in names and prose ("los dunmer"), except inside an organization's or place's name ("Legión Imperial"); `layers/core/tables/proper-nouns.tsv` holds protected phrases. (DEC-0026, DEC-0030)
- Ranks, classes, titles and member nouns are lower case in prose, before a name and in the vocative ("el maestro Aryon"); DEC-0046 lists where capitals stay. A hyphen is no sentence boundary: "lord-mago". (DEC-0046, DEC-0233, DEC-0298)
- A rank greeting names the Faction record's rank, lower case after a comma; the Morag Tong is feminine; Redoran's ranks are "Padre/Hermano/Primo de la Casa de Redoran". (DEC-0219)
- An NPC label keeps a leading title's capital ("Duque Vedam Dren"), while prose lowers it. Generic labels are sentence case and follow the record's female flag ("Aventurera muerta"). (DEC-0046, DEC-0155)
- "Lord X" and "Lady X" are titles with no article, in prose and names ("Lady Almalexia"); "lord" as a common noun or house rank is lower case; "the Lord and Lady" alone is "el señor y la señora". (DEC-0009, DEC-0046, DEC-0313, DEC-0317)
- "The Most Blessed Lady Almalexia" is "La Santísima Almalexia"; "Bendita" before Almalexia is a capitalized title, with the article in running prose, without it in a list or title. (DEC-0253, DEC-0317)
- A bare or possessive "Lord" for Dagoth Ur is "señor", the Awakened Lord "el señor despertado de la Sexta Casa"; "Lord Dagoth" keeps the capital. (DEC-0317, DEC-0347, DEC-0373)
- Rule of thumb for case: a word naming one unique thing, or a byname standing for a name, is capitalized ("Imsin la Soñadora"); a member of a group, a rank or a description is lower case; a one-word topic id keeps the English capital. (DEC-0185, DEC-0373)
- A name a clipping list shows fits the narrowest one in shipped-font pixels; faction ranks stop at 31, other names have no limit. Only an over-budget name is shortened, by upstream's rungs, never by another head noun, "d" for "de", a cut word or a one-letter abbreviation. (DEC-0025)
- A potion is "Poción de" and its GMST effect, its grade feminine; with no width budget it never drops "Poción de" or abbreviates. A Sanguine item's adjective agrees with its effect, so it holds the Spell name verbatim; "sanguíneo/a" is lower case. (DEC-0015, DEC-0030)
- An "X Slave Key" is "Llave de esclavos de X"; in prose, "la llave de los esclavos". (DEC-0458)
- Lower case in prose: compass points, Propylon, Santo, Ordenanza, Skaal, magic schools, devotional Maran/Merisan/Stendarran, "dinastía"/"familia" before a dynastic name, "el distrito de X", the prophecy's trials, and the nouns the entries name. (DEC-0030, DEC-0049, DEC-0073, DEC-0077, DEC-0078, DEC-0250, DEC-0264, DEC-0290, DEC-0296, DEC-0373)
- Capitals kept: the proper-noun rows (San/Santa, Casa, Imperio, Gremio, Templo, Legión, Almsivi, Nerevarine, Nirn), "Casas", "Grandes Casas", "Tribunal", "Nueve Divinos", "el Gremio" for a named guild, "el Aquelarre" for the Coven, "las Siete Visiones". (DEC-0030, DEC-0066, DEC-0156, DEC-0264, DEC-0296)
- A god's epithet in descriptive apposition is lower case ("Julianos, dios de la sabiduría"); a byname standing for the name keeps capitals ("la Señora de la Misericordia"). The proper-noun table lists bynames, not appositions. (DEC-0244)
- Bynames and epithets go by sense, Nord and Argonian ones as hyphenated compounds; a gang nickname follows the personal name; a personal epithet keeps capitals and takes the article ("Bronrod el Rugiente"); Breech-Star stays. (DEC-0155, DEC-0335)
- A name cited in prose follows its record's current name field, even against the table; an English misspelling or an editor id gives way to the name the player sees, and a name misspelled once in a series takes the series form. (DEC-0052, DEC-0058, DEC-0073, DEC-0299, DEC-0304)
- Kept in English: Juicedaw, Straw, Darkmoor, Berry, the Barenziah 4 pun names (no glosses); a pun that cannot carry over is lost, not replaced. "Miner" Arobar is a given name. (DEC-0133, DEC-0303, DEC-0313)
- "wise woman" follows the English case line by line; Class names stay "Mujer sabia". (DEC-0186)
- The seven graces are proper names with both content words capitalized ("la Gracia del Valor"); praise of the quality in the player stays lower case. (DEC-0318)
- Proper-noun rows hold phrases such as "El Lord Loco" and "¡Lord, Madre y Mago!"; "Viejo aleta azul" follows its record; "Club del Shalk Negro" may stay lower case in prose. (DEC-0133, DEC-0342)
- "tsaesci" as a people is lower case, the land capitalized; "'Diez-Lenguas' Weerhat" keeps its quotes where the English has them, while spoken lines write the topic id. (DEC-0030, DEC-0356)
- One letter writer repeating an English formula repeats one Spanish formula ("Atentamente,"; "Dear Sir," "Estimado señor:"). (DEC-0302)
- The Tribunal "Hand X" NPCs are "Mano X", the order "Manos de Almalexia"; an Activator with the Hlaalu banner mesh is "Casa Hlaalu", since OpenMW shows its name on hover. (DEC-0331, DEC-0335)
- Hetman Abelmawia is "Cacique Abelmawia" as a bare signature, lower case in a phrase. (DEC-0298)

## Topics and links

- Rename a topic id only through `tools/edit/rename_topic.py`; filters naming a class, race or faction stay. One DELETED Dialogue record deletes the English original once every English info sits under the Spanish topic. (DEC-0004)
- Spanish dialogue links exactly the topics its English links. `layers/core/links.tsv` is the declared link manifest and the one list of link exceptions, per line, edited by hand from `check` output, never cleared by a reseed. (DEC-0173, TOOL-0301)
- Every topic the English makes learnable stays learnable, through the spoken line the English uses, never by an AddTopic or a keep row; every AddTopic names a live topic. A topic with no English counterpart that fits no DEC-0348 exception is removed. (DEC-0300, DEC-0348)
- OpenMW links a topic id wherever it starts a word, nothing checked after it, and only for an NPC who answers it; painting teaches it. So an id inside a longer word links half of it, and a prefix id loses its link inside a longer id. (DEC-0064, DEC-0075, DEC-0235)
- An ordinary-word id that is the problem is renamed: a place or item to a qualified id ("ruinas de Vas"), a verb or fragment to a noun phrase its responders say ("deberes"). An id linking its own concept or inflections stays, and so does "salud" inside "Saludos"; a misspelled id is renamed. (DEC-0054, DEC-0064)
- A renamed id is said by every line the English links, the teaching line first; a journal uses it only where it says the same thing. An id the English over-links alike stays, a clash with an unrelated verb is fixed in the line, and the id fixes the term over a better word. (DEC-0064, DEC-0075)
- Speaker test: a topic no possible speaker of the line answers never links, so its phrase need not be kept; it covers dropped and accidental links. (DEC-0067, DEC-0076, DEC-0077, DEC-0128)
- Sanctioned drops: links born of mistranslations or typos, common-word accidents, ids subsumed by a longer live topic. An accidental link never outranks fidelity, nor does a phrase that entered only through an upstream mistranslation. (DEC-0054, DEC-0078, DEC-0133)
- A Spanish-only stray link is reworded only when a real NPC can say the line and answer the topic. Do not pick a synonym that is a topic id the English does not link ("ancestros", not "antepasados"). (DEC-0235, DEC-0336)
- A topic that reached prose under another name takes the prose's settled form. (DEC-0224)
- Fix a topic an inverted mark blocks by rewording (verb first, a lead-in, a moved vocative, a reported clause), never by punctuation tricks; a homonym the English does not link gets a `link-keep.tsv` row. `just links` is the optional diagnostic. (DEC-0150)
- Topic ids take sentence case after the English id's own first capital, title ids included. (DEC-0185, DEC-0356)
- One Spanish topic per English topic across the masters: a Spanish info keeps its English id and prev/next. An untranslated or untaught duplicate folds into its partner; a split stays only when each topic is reachable and no NPC answers both. (DEC-0176)
- Books, quest names, DELETED topics and Voice lines (LINE_TYPES is Topic, Greeting, Persuasion) never carry links; `protect.links_text` and `Vocabulary.add` skip them. (DEC-0042, DEC-0078, DEC-0133)
- A speaker-sex copy also uses the links.tsv rows of the lines it copies, down its chain (`tools/links/topic_collisions.py#copy_owners`); an info aligned by its own id needs its own. A twin's English is its male line's, even after a look-alike of the other sex (`tools/tree/align.py#copy_source`). (TOOL-0276)
- Settled topic ids: "vampiros de ceniza" (term row), "centurión araña", "fe verdadera", "esclava" and "esclava fugitiva" (notes on their teaching lines), "Necio de Azura", "desvelo eterno", "mi única amiga", "lugares altos", "este asunto", "unirte a X", "las Manos", "Imperio tamriélico" ("Empire"). (DEC-0064, DEC-0073, DEC-0141, DEC-0173, DEC-0300, DEC-0487)

## Dialogue

- A twin with the same English matches its siblings whole. Every copy of a drifting line takes one wording chosen against the English, terms and required topic ids, never by majority; copies that must differ get a `twins-keep.tsv` row. Voice lines too, sounds apart. (DEC-0056, DEC-0258, DEC-0364, DEC-0455)
- Fillers that track English tokens (realmente, por supuesto, "Así que", "Oh,") are thinned to one per paragraph, never two in a row; a fussy speaker keeps the tic; a repeated emphatic is parallelism. (DEC-0049, DEC-0052)
- Keep what the English promises even if the script does it differently; add no specifics it does not state. A hedge stays a hedge; an agentless passive stays agentless. (DEC-0109, DEC-0128)
- "el Nerevarine" takes the article in third person, none in the vocative. Sotha Sil is male. (DEC-0049, DEC-0331)
- The vocative "stranger" is never "extraño" or "forastero": "viajero/a" by default, else a word for the setting or mood that DEC-0065 lists, or none; the third-person noun stays "un extraño". (DEC-0065)
- A sex-Any line where a speaker women voice describes themselves is split: the original filtered Male, a Female copy after it changing only the speaker's words, keeping every topic id; other word pairs go in `twins-sex-words.tsv`. Any other line with no speaker-sex filter takes no gendered word for its speaker. (DEC-0076, DEC-0274, DEC-0277)
- A Voice line whose filter fixes the player's sex follows it ("¿Sí, señora?"). (DEC-0359)
- A %Faction line with no faction filter reads "la facción %Faction"; filtered copies keep "del/de la %Faction". (DEC-0347)
- A Spanish line overriding a master info reuses the English info id, or it adds a second line; a live twin beside a DELETED stub keeps its ids. A Tribunal info that Bloodmoon re-saves carries one id in both plugins. (DEC-0178, DEC-0351)
- A Choice button granting a spell carries its name in sentence case, save shrine cures; a title inside a Choice literal takes single quotes; "Nevermind" is "Olvídalo." (or "No me interesa." where the quest uses it). Otherwise a button ends with a period only where its English does. (DEC-0333, DEC-0339, DEC-0454)
- Blessings take the subjunctive ("Que los Nueve te concedan sabiduría"); "¿Dónde vas?" is accepted. (DEC-0342)
- Fixed formulas ("No sé de qué me hablas", "La Sexta Casa se ha alzado", "Te expulsaron, pero quizá puedas volver a unirte a...", "¡A muerte!", ...) live in their entries and hold in every copy. (DEC-0056, DEC-0062, DEC-0063, DEC-0066, DEC-0073, DEC-0074, DEC-0078)
- Idiom rulings: "sino que" for "but rather", "rumbo a" not "camino de", no Rioplatense "igual" or "te hablo"; "me agradeció que" and "me dio las gracias por" are both fine. (DEC-0128, DEC-0139, DEC-0141)
- Character lines (Crassius Curio's "bomboncito" and "pastelito", the museum lines, Denegor's stutter, Bergljot's slur via a spell-allow row, Engar's "¿qué quieres de mí?", Eno Hlaalu's "cinto") are settled in their entries. (DEC-0053, DEC-0055, DEC-0077, DEC-0128, DEC-0258)

## Voice

- Never change the text of a line with a generated clip (a key in `layers/core/voice/provenance.json`); list it. Say branches playing one recording carry its one wording. The owner makes every clip; when a line and its clip disagree, the text wins; the clip and its provenance entry go. (DEC-0341, DEC-0399)
- A voiced female twin plays its male line's path (its Spanish clip, else the English) until the owner voices it on its own `F` path; only a clip a line owns must say its text. (DEC-0399, DEC-0415)
- The game opening is plain and curt ("Levántate. Eso es. Estabas soñando. ¿Cómo te llamas?") and is the reference for the Spanish audio. A Say subtitle keeps one sentence per English sentence. (DEC-0135)
- A subtitle that writes a sound keeps a Spanish onomatopoeia ("¡Ja!", "¡Bah!", "¡Ay!"), and carried-over grunts stay. A stage direction stays a direction, one Spanish form per English form. On a line with no clip, English interjections take Spanish forms ("em"). (DEC-0194, DEC-0331, DEC-0360)

## Books

- Dialogue inside books uses the raya with Spanish punctuation, tag outside; quoted speech in NPC lines takes straight double quotes, never single; a speech after narration in one book paragraph takes the raya or double quotes, both right. (DEC-0049, DEC-0144)
- Heading lines follow names' sentence case; bylines, datelines and ALL-CAPS headings stay. A title line repeats its name field in full, unless it is a different English heading; Spanish titles drop the English article. (DEC-0044, DEC-0049, DEC-0143, DEC-0291, DEC-0294, DEC-0296, DEC-0298, DEC-0303)
- Book names: sentence case, sense from the book, one shape per document kind, a series with a comma and "vol."/"cap."; a name over its width budget shortens by DEC-0157's rungs, per name; a Spell scroll carries the spell's name. Never "Per." or a mangled spell name. (DEC-0025, DEC-0157)
- A cited work title is sentence case in straight double quotes, needed article outside, never curly quotes or «»; a thing in the world keeps its capitals, laws and charters take capitals unquoted ("Ley de Gremios"), and labels take no quotes. (DEC-0049, DEC-0356)
- Identical English gives identical Spanish across books; a gendered variant differs by gender alone. A book quoting another record or reviewed line takes its Spanish and capitals; a dialogue twin may differ only where links bind it ("Cantón Extranjero"). (DEC-0143, DEC-0291, DEC-0293, DEC-0294, DEC-0298, DEC-0299, DEC-0304)
- A list line in an invoice, contract or recipe is not a heading: its item part follows the item record's name and the rest is sentence case; materials the English writes in lower case stay running text. (DEC-0188, DEC-0296, DEC-0309)
- Sermons close "El final de las palabras es ALMSIVI" (sermon 18 "El final del mundo"); the 36 Lessons keep one word per image, a sermon repeating another's English takes its wording, and sermon records are hand-edited only. (DEC-0144, DEC-0158, DEC-0186, DEC-0336)
- Verse keeps literal fidelity and rhymes only when it comes free. Daedric-font inscriptions are capitals ("¡AY DE TI!"); a vocative epithet in an incantation fronts its adjective. The era format "426 3E" stays. (DEC-0049, DEC-0144, DEC-0356)
- 2920 datelines read "10 de Caída de la Escarcha, 2920". (DEC-0283)
- Formula families (deeds, guild charters, city guides, the Dwemer manual frame) are fixed in their entries, the yearbook layout in bk_yellowbook426's note; a document of one family repeats the others' Spanish. (DEC-0296, DEC-0298, DEC-0299, DEC-0304, DEC-0309)
- `bk_Yagrum's_Book` and `bk_Artifacts_Tamriel` share one text from the artifact list on. The Saryoni grace texts and the shrine MessageBoxes are edited together. (DEC-0316)
- Typography: a signature "-- Name" is "—Name"; an unpaired " -- " break is "..."; quoted thoughts take straight double quotes with the period outside. (DEC-0313, DEC-0375)
- The Stranger prophecy reads the same in books and dialogue, with the subjunctive after a future "cuando". "pesado" for tedious; "la Morag Tong" is feminine. (DEC-0143, DEC-0144, DEC-0296)

## Journal

- Quest titles: an English gerund or imperative is a Spanish infinitive ("Recoger jalea de scrib"); "Hortator" is "Adalid" in titles too; grace quests read "Templo: Gracia de X". Journal events take the preterite, the present perfect only for a current state. (DEC-0133, DEC-0318)
- The journal flags that differ from vanilla are deliberate; never add a second entry at an index that has one (the engine takes the first). (DEC-0208)
- Two DialogueInfo scripts keep a fixed journal index (TT_Compassion 100, TT_FalseIncarnate 55) with `esm-drift-keep.tsv` rows: a master write to a missing index is the only such exception. (DEC-0348, DEC-0350)

## UI and l10n

- Engine UI strings, in `layers/core/assets/l10n/<Context>/es.yaml`, take the forms common in Spanish software menus, exempt from the LatAm target that binds `layers/core/plugins/`; file location draws the line. (DEC-0145)
- A malformed l10n file drops its context to English. `just l10n` checks the files against the pinned en.yaml (`tools/checks/l10n_check.py`); `just spell` and `lint` read their values, ICU syntax blanked, `variety` does not. (DEC-0145)
- A GMST-covered l10n key copies its GameSetting's Spanish; other keys are sentence case; the other renderings are DEC-0147's and `docs/evidence/145/20260909-l10n-term-table.md`'s. `sDifficulty`, `sEasy` and `sHard` must exist in the GameSettings, else OpenMW shows English. (DEC-0145, DEC-0147)
- GameSetting strings take sentence case, a sentence ending in a period; `sKeyName_*` and the start-cell settings are kept; `sDefaultCellname` is "Tierra salvaje". (DEC-0184, DEC-0499)
- Persuasion and refusal titles ("s" + topic id) are Spanish. (DEC-0178)
- Engine-read values: `sMagicCreature01-03ID` and sMagicFabricantID keep creature ids; sLevelUpMenu1 is "Has subido al nivel", no trailing space. Summon effects take the "Invocar"/"Llamar" style. (DEC-0200)
- Tutorial text uses LatAm input words ("presiona", "haz clic"); a controller is "control", never "mando"; the mouse is "ratón" (`mouse.ui`). (DEC-0135, DEC-0335)
- The class quiz is a present-tense scene in tú; each answer stands alone, as OpenMW shuffles them; a question where the English asks one. Levels 5 and 9 share one text. (DEC-0139)
- Labels: the Enchant skill "Encantamiento", the menu "Encantar"; Willpower "Fuerza de voluntad"; Armor Rating "clase de armadura"; abilities "Rasgos" (`abilities.ui`); visible GameSettings are Spanish ("Preferencias"). (DEC-0186, DEC-0221, DEC-0335, DEC-0364)
- A description family reads as one wording; DetectAnimal uses the Calm/Frenzy list words and "todos los tipos de monstruos". (DEC-0359, DEC-0364)
- Armor side labels are "izq."/"der."; gloves, artifact names, Choice menus and price lines spell the side out. (DEC-0310)

## Cells

- Prose, topic ids and signs naming a place use its cell label's words; a wrong label is fixed by renaming the cell with `rename_cell.py`, one place one name. Prose and signs keep natural word order ("la Tesorería Hlaalu"); a manor is named as its cell does. (DEC-0014, DEC-0333)
- A cell whose English is a bare proper noun keeps it; a generic head noun is translated. Cell names are title case, "de(l) + title-holder" keeps its capital. (DEC-0187)
- A cell id covered by an English filter, GetPCCell or ShowMap prefix starts with the Spanish of that prefix, then ", <Parte>" ("Vivec, Hlaalu, Tesorería"); a Spanish filter covers exactly the cells its English covers. Dwemer ruins read "<Nombre>, Ruinas". (DEC-0236)
- A sign or banner names its cell verbatim with the cell's capitals; a Vivec canton sign takes natural order; enchanter banners say "Encantador", a woman's banner the feminine. Banners naming the place another way keep their form. (DEC-0014, DEC-0333)
- Never delete an English-named cell file. DELETED records delete, by RefNum, every live vanilla reference of a renamed cell across plugins; an expansion's reference needs a stub in its own plugin, which re-declares the Spanish clone, compared as the union of every plugin's record. (DEC-0162, DEC-0351)
- Cell forms such as "Salón de la Compañía del Imperio del Este", "Fuerte Frostmoth, Santuario del Culto Imperial", "Barracones" or "Aposentos Comunes" by what the room is, and "Bella Helas" are fixed in their entries and rows; a cell word must not paint a wrong topic. (DEC-0129, DEC-0333, DEC-0335)

## Build and tooling

- OpenMW compiles scripts from source, so a script edit changes only `Script.text` literals and names (`docs/GUIDELINES.md#what-never-changes`). (DEC-0200, DEC-0316)
- `layers/core/plugins/` is the only source: git history (fc08b69d) holds the upstream plugins; parity is against the GOG masters. (TOOL-0358)
- Every overridden record starts from the last master's version and changes only translatable text, never bytecode; only the Morrowind plugin overrides a base-game record, and a live journal or info id never changes. (DEC-0200, DEC-0202)
- DialogueInfo identity is (type, id, topic); vanilla reuses some ids under a second topic. (DEC-0045)
- Layers: the Spanish plugins in `layers/core/layer.toml` are the core layer; a child layer declares one parent; a changed field takes the child's term scope (`tools/tree/provenance.py#resolve_fields`). (TOOL-0369)
- Source filenames keep Spanish letters (`tools/tree/split.py#safe_name`). The Morrowind.ini text is `Ini` records in `layers/core/ini/Morrowind.json`, packed back by the build (`tools/build/ini_text.py`).
- `align.py` publishes each file atomically and `ctx` drops a candidates sidecar from another snapshot: rerun alignment after an interruption.
- Spellchecking asks `hunspell -l`, never `-a` (`tools/checks/spell.py#ask`).
- `just voice-ui` voices lines by tone, proposes grunts; `just voice-clone` and `voice-fill` clone and fill banks to a credit floor (`tools/voice/`); `just voice-stale` follows voiced-line edits. (TOOL-0470, TOOL-0472, TOOL-0474, TOOL-0475)
- `voice-text` holds a voiced line to its own clip's text as `voice-stale` reads it, keeps in `voice-text-keep.tsv`; a twin on its male line's path to nothing, on its own to its `F` clip, twins of one recording to one text; each provenance entry a mark or a `review`ed clip (`tools/checks/voice_text.py`). (DEC-0399, DEC-0415, TOOL-0471)
- `just voice-drop` deletes a clip that does not say its line's text (`tools/voice/clips.py`). Promoting a twin's clip moves it to its `F` path, deleting it moves it back; `player_sex unsplit` drops a removed twin's own clip unless another line plays it. (DEC-0399, TOOL-0473)
- `rename_topic.py` writes the DELETED stub, refuses a live English id without `--force`, rewrites `topics.tsv`, `links.tsv` and keep rows (`rename_cell.py` too) and re-hashes synced pairs, in mod layers below too; `--english` renames one of two sharing an id. (TOOL-0301, TOOL-0369, TOOL-0468, TOOL-0488, TOOL-0502)
- Batch round trip: links.tsv rules spoken links (`links_new`, `unprotect`; a mod layer drops parent rows by note, rows follow moved text), whole-word `protect` the rest; apply ignores ctx `context`. (TOOL-0325, TOOL-0327, TOOL-0493, TOOL-0496)
- A batch script item is never link-checked, since OpenMW hyperlinks no Choice or MessageBox; its "en" is the English result script and its `pair.other_es` the other half's script (`tools/edit/batch.py#check_item`).
- `batch-extract` takes a DialogueInfo as `<id>@<topic>` and skips a female twin whose pair is accepted when only scan rows name it; `spell-batch` checks a Choice item's shown strings, and `just run finish` fails and applies nothing when it cannot run (`tools/runs/run_loop.py#spell_report`).
- Every link tool matches topic ids as OpenMW's KeywordSearch does (`tools/tree/protect.py#trie_matches`); a reference text counts only its whole-word links. (TOOL-0142)
- A run goes `just run prepare`, the workflow, `finish`, then `finish --apply`, refused while a chunk is blocked, a dispute open or verdicts unwritable. `finish`, the only apply for a file with verdicts, accepts the draft pairs and pairs it edited on both halves, and drafts the subject. (TOOL-0345, TOOL-0429, TOOL-0452, TOOL-0457)
- Nix pins the Rust CLIs; `nix develop` is the only setup step (`README.md#setup`).
- A variety lexicon row needs no code change: `tools/checks/variety.py#any_of` builds the prefilter from the rules themselves. "achís" is on the vosotros stop list. (DEC-0194)
- `tools/edit/sentence_case.py#sign_names` exempts an Activator named as its cell's sign; a shortened sign takes a `name` row in `layers/core/tables/case-exceptions.tsv`, and lint fails a `name` row no Spanish name equals. (DEC-0333, TOOL-0181)
- `batch-apply` skips the variety gate only under a note "keeps archaic register: <why>", and refuses a pair left alike unless a note starts "unsplit:" or "identical:". (TOOL-0465, TOOL-0466)

## Checks

- A check passes on its exit code and its summary counts at the runner's thresholds, and a later success does not erase a failure; `ratchet.tsv` pins counts not yet 0, failing above or below, and `just ratchet` writes them back. (TOOL-0087)
- Gates at 0: the thresholds of `tools/checks/runner.py#metrics`. `lint` also fails a lone "d" in a name and a name wider than its list's pixel budget in `layers/core/tables/font-widths.txt`; `glyphs` a character missing from the shipped font. (TOOL-0087, TOOL-0301, TOOL-0374)
- `typography` gates marks, spaces, invisible characters, quotes, "--", lowered capitals, numbers, gold, months, "Lord", placeholders (glued letters fail) and book tags; its name rules (label spellings, placeholder case, capital names) count apart, ratcheted in core. `topic-graph`, `topic-collisions` and `links` are diagnostics. (TOOL-0301, TOOL-0464, TOOL-0500)
- `tools/tree/keeps.py` reads every TSV exception file; a stale row fails; a row is for a finding that is no fault, never unfinished work; stale rows of `variety-keep.txt` and `spell-nofix.txt` do not fail. (TOOL-0181)
- The pre-commit hook runs no check: `tools/checks/runner.py#commit_gate` accepts a commit only with the tree equal to the index and a passing full receipt of it; `SKIP_CHECKS=1` bypasses. (TOOL-0369, TOOL-0391, TOOL-0440)
- `just check` aligns once and runs each check once (`tools/checks/runner.py#commands_for`): `align` and the unit tests first, the `BESIDE_ALIGN` checks beside them, the rest after, longest first, capped by cores and memory (`tools/checks/runner.py#jobs_for`); a new check waits for `align` by default.
- An interruption ends every live check; a failed one prints its logs (`tools/checks/runner.py#failure_lines`). Unit tests run a module per worker, longest first, and pass only if every module loaded and passed (`tools/checks/unit_tests.py`); a test writes only in its temp folder.
- Checks read English dumps and plugins by `tools/tree/english.py#load` and `tools/tree/shared.py#parsed`, never `json.load`; a speed-up changes no output; skips need exact tests. (TOOL-0405, TOOL-0494)
- Reuse never verifies a commit: `just check-quick` reuses for feedback only, and the commit gate and `--ratchet` refuse a receipt with a reused row; reuse needs every input byte-identical to a passing run. (TOOL-0440)
- Spelling: `just run finish` runs `just spell-batch` on a run's verified text before apply; add a researched allowance, never weaken accurate Spanish; a `spell-allow.txt` row lives while used, its reason describing its hits. `just spell` splits at a literal `\n` (`tools/checks/spell.py#tokens`). (DEC-0331)
- `coverage` reads a missing record as untranslated and gates every live field of either language; an English Script that shows the player text needs a Spanish override or a `coverage-keep.tsv` row saying why it is dead (`tools/checks/coverage.py`). (DEC-0178, DEC-0202)
- `esm-reverts` checks every non-text value against the masters, script ids included (only mapped topic and cell renames pass; drift and stale 0, rows in `esm-drift-keep.tsv`); `cell-stubs` requires 0 missing and 0 orphan deleted RefNums (TOOL-0478).
- `cell_refs.py` checks every cell argument, in live English records too, names a live cell (a bare multi-word one by its first word where the engine compiles it); `rename_cell.py --repair` fixes dead ones. `cell_parity.py` compares each Spanish cell value with its English per role and live copy, keyed through `topics.tsv`.
- `twin_drift.py` holds one English line said two ways at 0 (per speaker, else topic, Voice apart; literals by English), excusing gender agreement, Voice sounds, the %Faction article across factions, `twins-keep.tsv` rows (a variant count), `twins-sex-words.tsv` words of split halves; on shown text, female twins apart. (DEC-0258, TOOL-0453, TOOL-0456)
- A script literal also matches a Journal, GameSetting or Book that repeats its English as a line or quote (`tools/checks/twin_drift.py#record_pairs`); lines differing only by a race name agree outside it, only in format in words. (TOOL-0460, TOOL-0501, TOOL-0503)
- `lint` fails a word of a multi-word Npc name lowered in a name the English capitalizes; a `proper-nouns.tsv` row fixes it (`tools/terms/glossary.py#lowered_names`). (TOOL-0459)
- `speaker-sex` gates at 0 a spoken line a woman can say and reach that describes its speaker in the masculine; exceptions in `speaker-sex-keep.tsv` (`tools/checks/speaker_sex.py`); a Not- filter bars only a match. (TOOL-0462, TOOL-0492)

## Release

- `just release` ships loose files, no BSA, no `openmw.cfg`: `LEEME.txt` (OpenMW 0.51 minimum) and `pegar-en-openmw.cfg`, a marked block of `data=` (a placeholder path), `content=` and `fallback=` lines, pasted at the end of openmw.cfg; no `config=` chaining (README.md#players).
- `tools/build/fallback.py#TEXT_KEYS`: `fallback=` lines for the ini text keys only; a missing key fails the build.
- The release's default font is `layers/core/assets/Fonts/TES3ES_Cards.*` (`fallback=Fonts_Font_0,TES3ES_Cards`, last in the paste block), rebuilt byte for byte by `just font`; `just glyphs` requires every character of the text but Daedric-face spans in its cmap and Codes. Never drop "¿" or "¡". (TOOL-0374)
- The version lives in the layer's `layer.toml`; a release starts with a bump and writes `release/<release>-<version>.zip`, whose folder carries no version. (TOOL-0369)
- `just bsa` packs the tracked asset overrides for the custom engine only (`justfile#bsa`).
- A Spanish plugin is its English plugin's name plus " (es)" (`Morrowind (es).esp`), as are its directory and companions; `content=` lines are unquoted. Each masters the Spanish plugins before it, so a wrong order fails to load. (TOOL-0370, TOOL-0504)
- A mod layer's plugin is its pinned mod on core: logic less `overrides.tsv`; core's order, renames, clones, journal flags; sex splits, its own too; own text else core's (same English, reviewed format, clip). (DEC-0479, TOOL-0480, TOOL-0481, TOOL-0482, TOOL-0483, TOOL-0484, TOOL-0485, TOOL-0489, TOOL-0490, TOOL-0495, TOOL-0497, TOOL-0498)
- Mod layers load by `after`; layered checks gate at 0, drafts nothing; excuses cite `DEV-`s. (TOOL-0486, TOOL-0491, TOOL-0492)
- The release ships `layers/core/assets/l10n` (DEC-0147). Own text CC BY-NC-SA 4.0, code MIT; `LEEME.txt` credits the upstream text and AI voices; a public release ships only own art. (DEC-0469)
