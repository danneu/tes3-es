# Translation guidelines

<!-- history-note -->
> This file holds only what is in force. Superseded entries and older
> wording are deleted; git keeps them. Find an entry with
> `git log -S DEC-0417`, a run with `git log --grep RUN-A385`, and old
> wording with `git log -S "<phrase>" -- <file>`. Commits before
> DEC-0447 spell these `## 417.`, `DECISIONS 417` and `A385`.
<!-- /history-note -->

These are the conventions of this translation. The upstream Spanish text
was one person's forum work and only where the project started: it carries
no authority, and no pass is anchored to it. Every term and line is open to
a better ideal, judged against the English and against what a Mexican
reader would say, and settled in DECISIONS.md and `layers/core/terms/`. Run
`just term <English or Spanish form>` before disputing a settled rendering;
it shows qualifications and missing provenance as well as the preferred
form. Majority usage in `layers/core/plugins/` settles nothing; it only
shows what a change has to sweep. Consistency is owed to the project's own
decisions, not to the inherited text. `rg` on `tmp/core/aligned.tsv` (from
`just align`) shows how a term is used elsewhere.

## No calques

The first rule of every pass: write what a Spanish speaker would say, not
the English sentence with Spanish words. English word order, English
passives ("fuimos tomados por sorpresa" for "nos tomaron por sorpresa"),
English possessives and articles, literal idioms ("hacer sentido") and
one-word-per-word verbs are calques, and a calque is an error even when
every word is correct. A fix may restructure the clause it sits in; a
minimal edit that leaves a calque standing is not finished. Fidelity is to
the meaning and the register of the English, never to its shape
(DEC-0040).

A meaning error is never out of scope. Whatever a pass is for, an agent
that rewrites a clause fixes every error in that clause: a mistranslated
word ("I'll remember you" is "me acordaré de ti", not "te lo recordaré"),
a reversed sense ("spare" is "prescindir de", not "reponer"), a gender
slip, a dropped "please" or "as well", a wrong tense. The unit is the sentence
that carries the flag, whichever clause the flag sits in. Judgment edits in other
sentences of the record are noted, not fixed, so the pass stays reviewable
(DEC-0041). A mechanical error needs no judgment and is fixed wherever
it is: a typo ("cn" for "con"), a missing accent, a doubled word, a stray
or missing punctuation mark. Scope limits opinions, not corrections.

## Context before interpretation

Before choosing or recommending a title, an ambiguous sense, a recurring
epithet or a thematic translation, establish what the complete source is
doing. A dictionary meaning, neighboring lines or the current batch alone
cannot settle a choice whose meaning depends on the story.

- For a quest title or quest-dependent sense, read the full English journal
  and the associated dialogue, including alternate outcomes and the relevant
  characters' lines that have no quest filter. Start with `just ctx`, then
  follow its quest and speaker references into the English masters. Its
  neighbors and filter-selected journal are not the complete quest.
- For a book title or literary allusion, read the whole book. For an object
  name or epithet, inspect the named record and its relevant descriptions and
  uses. Consult `just term` for an existing decision before reopening it.
- When a reading depends on what happens in the game, check the relevant
  filters, result scripts, item effects or NPC abilities. If the English
  journal contradicts the quest dialogue, investigate the actual branch
  before either preserving the error or proposing a correction.
- Record the decisive English evidence, source record IDs and fields in the
  translation note or review reason. Distinguish observed evidence from an
  inferred pun or allusion. A verifier checks those sources independently;
  an unsupported claim that context was checked is not evidence.
- Present an owner choice only after that research: explain what supports
  the recommendation and why the other reading is weaker. If evidence is
  unavailable, state exactly what is missing and keep the interpretation
  unresolved; do not label incomplete research a matter of taste.

This applies equally when keeping an inherited title or accepting a writer's
choice. Routine spelling, punctuation and unambiguous grammar fixes do not
require rereading a whole quest. Research may leave the batch; edits still
respect the batch's scope.

## Variety

- Neutral Latin American Spanish ("español latino neutro"), with Mexican
  usage as the tie-breaker when varieties disagree. Not Mexican slang:
  prefer the word every dialect knows; when none exists, the Mexican one.
  The upstream was castellano (DEC-0039); `just variety` lists any
  vosotros or peninsular word left.
- Ustedes, not vosotros, with the verb in third person plural ("marchaos"
  -> "márchense", "vuestro" -> "su"). "Coger" -> tomar, agarrar; "vale" ->
  está bien, de acuerdo; the rest of the list is `variety-lexicon.tsv`.
- Do not rewrite the present perfect ("he visto") globally; it is
  understood everywhere. Change a line only when it sounds off.
- Direct objects take lo/la/los/las, indirect objects le/les ("matarlo",
  "la vi", "los ayudé"; "le di", "le salvó la vida", "se le llama").
  Verbs that admit both (ayudar, seguir, creer, escuchar, obedecer) take
  lo/la unless the English shows an indirect object (DEC-0047).
- NPCs address the player with tú. "Usted" appears only a handful of times;
  do not introduce it as a default. A rank vocative ("mi señor", "mi
  señoría", "sera") does not switch the grammar to usted: "mi señoría,
  ¿quieres...?" is the pattern.
- A word that addresses or describes the player is masculine, the Spanish
  generic default, where the line cannot be split (DEC-0388(7)). A line rewritten for another reason
  may take a wording with no gender ("criatura" for "my child", the item
  as subject instead of an adjective; DEC-0077, DEC-0265), but there is
  no neutral-rewording pass. Lines that gender the player are split by
  player sex (DEC-0388).
- Forms of address inside books follow the characters, not the player
  rule. Between characters: tú between equals, kin, friends and from a
  superior downward; usted upward where the English is deferential (a
  courtier to a monarch, a soldier to an officer, a servant to a master,
  official correspondence); vos and vosotros only in the archaic register.
  Honorifics are the fossilized "Su Majestad", "Su Alteza", "Su
  Excelencia", "Su Señoría", or bare "Majestad" as a vocative, always with
  third-person agreement ("Su Majestad debe ser valiente"), never "Vuestra
  Majestad" outside the archaic register. One form per ordered pair of
  characters per book; asymmetry is normal. A fix that changes one pair's
  address brings the pair's other lines with it (DEC-0042).
- Vosotros and the reverential vos ("vos sois", "vuestra merced") survive
  only as an archaic or sacred register, where the English itself marks one
  (thee, thou, ye, sermon voice): the 36 Lessons, Tribunal and Daedric
  speech, prophecies, ancient books. Never for foreigners or Imperials. A
  record that keeps them is listed in `variety-keep.txt` with a reason;
  scripted passes skip it. A vosotros outside that list is a bug.
- Placeholders must survive untouched: `%PCName`, `%PCRace`, `%PCClass`,
  `%PCRank`, `%Name`, `%Race`, `%Class`, `%Faction`, `%Rank`, `%Cell`,
  `%NextPCRank` and the like. The engine replaces them at run time.

## Names

- Names use standard Spanish sentence case: only the first word and proper
  nouns take a capital ("Cofre de madera", "Túnica común", "Espada de
  hierro"), as Bethesda's own Spanish localizations do. This covers item,
  container, door, creature, spell, class and faction rank names, and book
  titles. The upstream's Title Case was converted in one pass
  (DEC-0026 and DEC-0030, `tools/edit/sentence_case.py`).
- Faction, Region and Birthsign names keep their capitals: they are proper
  names of organizations, places and constellations. So do the five coined
  artifact names and any name carrying an `_`, both listed in
  `layers/core/tables/case-exceptions.tsv`, and every word and phrase in
  `layers/core/tables/proper-nouns.tsv` ("Sexta Casa", "Legión Imperial",
  "Ciudad Imperial"). A proper noun the tables do not know is added there,
  never special-cased in a script.
- Demonyms and race adjectives are lower case, in names and in prose:
  "espada dwemer", "casco nórdico", "una maga dunmer", "los altos elfos",
  "elfo oscuro". Spanish lowercases nationality nouns too ("los daneses"),
  so a race name used as the name of a people follows the same rule ("los
  dunmer", "un nórdico"). "Sanguíneo/a" goes with them: it is the Daedric
  Prince's name used as a brand, not a title. A race word capitalized as
  part of an organization's name is protected by that phrase, not by the
  word ("Legión Imperial", but "la ley imperial"). The pass-4 demonym sweep
  never touched the first word of a sentence.
- Ranks, offices, posts and member nouns are common nouns and go lower case
  in prose as well as in names, including before a personal name and in the
  vocative: "el adalid", "los ordenanzas del Templo", "el maestro Aryon",
  "la desaparición del capitán Carius", "el emperador Magnus", "Sí, capitán."
  This covers every faction rank name, every class name and the civil and
  military titles (rey, reina, duque, príncipe, emperador, general, señor,
  señora). The capital survives in four places only: the first word of a
  sentence; a word kept in English (Lord, Lady, Armiger); a fixed treatment
  formula (Su Majestad, Su Alteza, Su Excelencia, Su Señoría); and a phrase
  in `layers/core/tables/proper-nouns.tsv`, which protects organization names
  ("Gremio de Magos", "Guardia Real", "Boyante Armiger"), god names and
  bynames ("Señora de la Misericordia", "Príncipe Daedra", "Rey Sombrío"),
  the office phrase "Mujer Sabia", and the epithets Nerevarine and Encarnado.
  An epithet in descriptive apposition, saying what a god is, is lower case:
  "Julianos, dios de la sabiduría y la lógica" (DEC-0244). A magic
  school in running text is a branch of knowledge and is lower case: "la
  escuela de alteración", "un maestro de la ilusión"; a skill or school
  standing alone as a label keeps its capital (DEC-0250).
  San and Santa keep their capital by DEC-0030. "Bendita" before
  Almalexia is her devotional title: capital, with the article in prose ("la
  voz de la Bendita Almalexia"), without it in a list or a book title
  (DEC-0253). The prophecy trials are numbered steps and lower case,
  the prophecy's name is not: "la cuarta prueba de las Siete Visiones"
  (DEC-0264). An Npc name that begins
  with its title keeps that capital as the first word of a label, so prose and
  label diverge on purpose: "Duque Vedam Dren" over his head, "el duque Vedam
  Dren" in what people say about him (the pass-6 rank sweep, `docs/briefs/rank-words.md`).
  Lord and Lady before a name stay titles, with no article, whether or not
  the English has "the": "Lord Vivec", "Lord Symmachus", "Lady Almalexia",
  "Lady Barenziah" (DEC-0317). The devotional "our Lady
  Almalexia" is "nuestra señora Almalexia", and a bare "the Lord and Lady"
  with no name is "el señor y la señora". A hyphenated byname capitalizes
  each content word and takes no article: "Fanar Barba-Partida", "Dumac
  Enano-Orco" (DEC-0155; term dumac-dwarf-orc.epithet). The seven graces are proper names: "la
  Gracia del Valor" (DEC-0318).
- One English name gets one Spanish name within its terminology scope.
  `layers/core/terms/` is the authoritative store of decided concepts; `just term`
  retrieves them and `just lint` reports fields that disagree. Different
  senses can share an English spelling; unresolved senses are labeled, not
  silently combined into one new rule.
- Coined names follow Spanish word formation, not English compounding.
  In order: a real English word gets the real Spanish word (Wolfsbane ->
  Matalobos, Heartwood -> Corazón de madera); a transparent coinage gets a
  Spanish coinage by a native pattern, verb+noun (Rompehechizos) or a plant
  suffix like -era (Marshmerrow -> Pantanera); "X de Y" only when no pattern
  reads naturally or the English is itself descriptive; an opaque coinage
  or proper name stays as it is (Scuttle, Kwama, Stalhrim). Prefer words
  every dialect knows (pantano over marisma).
- Other Spanish translations (Elder Scrolls Online, Skyrim, the Spanish
  fandom wiki) are worth checking to see how a term was read, but they
  are informative only. Where the English has a unique or playful word,
  coin one rather than borrowing a plain dictionary word from them
  (DEC-0028).
- Whimsy is fine: Morrowind's own English is odd and playful, and a
  coinage, a form or a turn of phrase may be too. It must land for a
  Spanish speaker, who gets the joke or the flavor without stumbling over
  it (DEC-0445(3)).
- Names of people, settlements and made-up or lore places are kept as in
  English, but a place name's generic word (Port, Fort, Mount, Old...) is
  translated around its proper part ("Puerto Mare", "Fuerte Frostmoth"). A
  place name made only of plain words that describe the place is
  translated as a Spanish proper name ("Torre de Ébano", "Los Susurros"),
  and a term or table row fixes it (DEC-0769). In core, the upstream's
  choices stand ("Sexta Casa" for Sixth House, Ebonheart kept). Check
  `tmp/core/aligned.tsv` before translating a name that looks English:
  about a third of names are identical in both languages on purpose.
- Gendered NPC names follow the NPC's sex: "Vampiro" / "Vampiresa",
  "Devoto" / "Devota". Both forms are listed in `layers/core/terms/` as
  variants.

## Text

- Accents are written on capitals too: "Ébano", "Índice".
- Inverted marks always open questions and exclamations.
- Journal entries are first person, past tense, matching the English.
- After "ser", a noun that only states a trade, race, nationality or station
  takes no article ("Soy herrera.", "Es khajiita."); "un"/"una" stays when the
  noun judges, classifies or contrasts ("eres un forastero") (DEC-0889).
- "Ahora," is for time only. A discourse "Now," takes the form its sense
  needs ("Bueno,", "Ahora bien,", "Y ahora,", or nothing), and no imperative
  follows "Ahora," (DEC-0890).
- UI labels are not speech. A MessageBox with one dismiss button uses
  "Aceptar", the word of the sOK setting; script MessageBox buttons and
  GameSetting labels are short, in the infinitive or a noun phrase, and a
  sibling family (sTake, sTakeAll, sPickUp) shares one verb. A dialogue
  Choice the player says to an NPC is speech, not a label: it takes the
  form the speech needs ("Continúa.", "Tómalo.") (DEC-0888). The dialogue tables
  for "vale" and "okay" never apply to a button.
- A pass's target overrides a decided glossary term when they conflict
  (melocotón was decided before the variety target; it became durazno).
  The term definition changes in the same commit, never later.
- Book text is HTML-ish markup from the original. Edit only the words; keep
  every `<BR>`, `<DIV>`, `<FONT>` tag and the `\r\n` sequences exactly.
- Dialogue "text" fields are shown verbatim in the dialogue window. Keep
  paragraph breaks where the English has them.
- Quoted speech inside an NPC line uses double straight quotes ("..."),
  never single quotes. Dialogue inside a book uses the raya (U+2014) with
  Spanish placement of the punctuation and the speech tag outside the
  quote (DEC-0049).
- "solo" and the demonstratives carry no accent (2010 orthography).
- Fillers that track the English word for word (realmente, por supuesto,
  a sentence-initial "Así que", "Oh,") are thinned to one per paragraph at
  most; a speaker whose English is fussy keeps the tic.

## What never changes

- Record ids, script names, mesh and icon paths, sound paths.
- Dialogue topic ids are the topic names players see, and the Spanish
  plugins already renamed them. The engine links a topic when its id appears
  verbatim (accent-sensitive, case-insensitive) in dialogue text, so a topic
  id and the text that mentions it must be spelled identically apart from
  case: a casing pass over prose does not break a link, a spelling or accent
  fix does. Rename topics only with `tools/edit/rename_topic.py`, which also
  updates every AddTopic reference.
- Cell names are ids too: doors, path grids, AI packages, dialogue filters
  and scripts name a cell by its English name, as the masters and mods do.
  A cell's Spanish name is its row in its layer's
  `layers/<layer>/tables/cell-names.tsv` (core's for the masters' cells),
  which the `.cel` files show; edit the row, never a record (DEC-0634).
- Records listed in `spell-nofix.txt` contain deliberate misspellings
  (illiterate letters, drunk or hissing speech). Scripted passes skip them;
  edit them by hand only.
- Anything inside a dialogue result script (the `script_text` field) other
  than string literals shown to the player via MessageBox. The same holds
  for `Script.text`. OpenMW compiles it from source at load time and ignores
  the bytecode tes3conv keeps, so a `text` edit is authoritative (only the
  vanilla engine would need a Construction Set recompile).

## Workflow for a fix

1. `just find "phrase seen in game"` to locate the record.
2. `just en <type> <id>` to read the English before changing a line.
3. Edit the Spanish field in `layers/core/plugins/`. Leave a `"_note"` on the record when the
   choice is not obvious from the text; `just build` strips it. If the choice
   affects more than one record or will come up again, add an entry to
   `DECISIONS.md` instead.
4. If the change is a term choice, update its stable concept in `layers/core/terms/`,
   append the supporting decision, and run `just lint` to find the other
   records that use the old form. Keep contextual qualifications distinct
   from the forms the current matching policy actually enforces. Mod term
   overrides require a complete definition, reason, and decision reference.
5. `just build`, relaunch OpenMW, verify.
6. Commit with a message naming the record type and id or topic.
