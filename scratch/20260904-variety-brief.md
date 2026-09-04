# Variety migration: rewrite brief

Shared instructions for the agents that rewrite a batch (ROADMAP pass 5,
DECISIONS 39). A batch is a JSON list of items with `type`, `id`, `field`,
`en` (the English original), `es` (the current Spanish), `flags` (the
peninsular usages found in `es`), `protect` (the phrases that must survive
verbatim), `twins` (other entries whose English is the very same, with
their current Spanish) and `meta` (speaker, topic, book title).
The output is a JSON list of `{type, id, field, es_new, note}`; `note` is
empty unless the choice was non-obvious or something deliberately stays.

Read `GUIDELINES.md` first: this brief says what to change in this pass;
the guidelines say what every line must respect regardless of pass.

## Target

Neutral Latin American Spanish, Mexican tie-break. No Mexican slang, no
regionalisms of any country: the word every Spanish speaker knows first;
when varieties disagree, the Mexican form. Tú stays as the informal
address (NPCs speak to the player with tú). Never introduce usted, vos or
voseo.

## What to change

- Every item in `flags`, and nothing else unless a flagged change forces it
  (agreement, a clitic, word order). Do not "improve" unflagged prose; that
  is pass 6. Do not touch names, proper nouns or the English.
- When `en` is empty (the English could not be aligned), when a pronoun's
  referent is unclear, or when a word could mean two things ("got" as
  received, understood or caught), run `just ctx DialogueInfo <id>` before
  deciding. It prints the speaker, the topic, the filters that make the
  line fire, the whole journal of any quest the filters name, the
  neighbouring lines and the candidate English lines for an unaligned
  entry. Work from the Spanish alone only after that still leaves the
  meaning open, and then preserve the meaning exactly.
- `twins` lists the other entries that say the very same thing in English.
  If their Spanish already reads well and neutral, match it; if you rewrite
  differently on purpose, say why in `note`.
- No calques (GUIDELINES "No calques", DECISIONS 40). A flagged fix may
  restructure the clause it sits in: turn an English passive active
  ("fuimos tomados por sorpresa" -> "nos tomaron por sorpresa"), reorder,
  drop a possessive or article Spanish would not use. Keeping the English
  shape is not "minimal", it is wrong. The unit you own is the whole
  sentence that carries the flag: fix every error in it (meaning, gender,
  a dropped word, a calque in another clause). Other sentences of the
  record are out of scope for judgment edits: note, do not fix. A
  mechanical error is fixed anywhere in the record, no note needed: a typo
  ("cn" for "con"), a missing accent, a doubled word, a stray punctuation
  mark.
- Buttons are not speech. A MessageBox dismiss button is "Aceptar" (the
  sOK setting); Choice buttons are short, infinitive or noun phrase; the
  vale/okay table above is for spoken lines only.
- Rewrite for the sentence, not word for word. Read the English and pick
  the verb or phrase a Latin American writer would use in that sentence.
  The tables below are defaults for when the context argues for nothing in
  particular; they keep the corpus consistent, they do not override the
  sentence.
- vosotros -> ustedes: pronoun, verb to third person plural, "os" ->
  los/las/les/se, "vuestro" -> su/sus, imperative "marchaos" ->
  "márchense", "mirad" -> "miren". If the English addresses one person and
  the upstream pluralized by mistake, use the singular tú form instead and
  say so in `note`.
- coger, by sense (read the English, then pick; tomar is NOT the default):
  something handed over ("Here, take this") -> bare "Toma" / "Ten", never
  "Toma, agarra X"; taking a thing off a person, or by threat -> quitarle;
  ore, goods, water out of a mine, ship or well -> sacar; carrying off,
  helping yourself, taking away -> llevarse; keeping what one is given or
  owed -> quedarse con; a physical grab -> agarrar; picking up from the
  ground -> recoger; catching a person or animal -> atrapar; catching
  someone in the act -> sorprender; catching an illness (plain speech) ->
  agarrar, (expository) -> contraer; a road, a bridge, a silt strider, a
  boat, payment -> tomar, or no verb at all ("ve a Gnisis en zancador");
  taking on an errand or a job ("you take the note", "take the contract")
  -> aceptar.
  "cogido" as caught -> atrapado.
- vale and other "okay/right" words, by what the line is doing: conceding
  or agreeing ("Okay, okay", "Fine") -> "está bien"; opening or recapping
  ("Okay, so here is the plan") -> "bueno"; marking something finished
  ("There.", "Right, done") -> "listo" / "bien"; resuming a condition
  ("Right. As I was saying") -> "bien"; the tag "right?" / "okay?" asking
  for confirmation -> "¿verdad?" / "¿no?", and only a real request for
  consent -> "¿de acuerdo?"; sarcastic "Yeah. Right." -> "Sí. Claro.";
  "vale la pena" and "no vale nada" stay.
- venga (interjection) -> vamos, anda, ya ("ándale" is too Mexican);
  "Go." as a dismissal -> "Anda" / "Ve", not "Vamos"; enfadar -> enojar,
  molestar; apetecer -> antojarse, tener ganas de; chaval -> muchacho,
  chico ("little buddy" said to a peer -> "amiguito", not "muchachito");
  tío/tía as address -> amigo, hombre, or drop it; "those guys" -> "esos
  tipos" ("tipa" for "gal"); echar de menos -> extrañar; pillar ->
  atrapar, agarrar, entender / captar (as "get it"); pasta as money ->
  dinero, oro (only if it is money; the alchemical "pasta" stays); the rest
  of the list and its suggested replacements is `variety-lexicon.tsv`.
- Register: if `es` reads archaic on purpose (a prayer, a quoted scripture
  inside plain text), keep that passage's vosotros/vos and write
  "keeps archaic register: <why>" in `note`. Ordinary NPCs, guards,
  letters, notes and manuals are never archaic.

## What must survive untouched

- Placeholders: %PCName, %PCRace, %PCClass, %PCRank, %Name, %Race,
  %Class, %Faction, %Rank, %Cell, %NextPCRank and any other %Token, exactly
  as many as before.
- Topic links and place names: the item's `protect` list holds every
  Dialogue topic id and Cell name that occurs in `es`. Each one must remain
  in `es_new` with the same spelling and accents (any case). The list is
  computed, not a hint: if it names a phrase, keep the phrase. Anything you
  suspect is a topic but is not listed, keep verbatim too. Typical topics:
  place names, item names, "un poco de consejo", "servicios", "trabajo",
  "pequeña secreta", "Nerevarine", faction and rank words.
- Markup in books: <BR>, <DIV>, <FONT>, <IMG>, \r\n, same count and order.
- Deliberate flavor: slurred, hissing or dialect speech, "sí?" tics of
  Khajiit and Argonian speakers, and in-fiction misspellings stay.
- Existing sentence case, accents on capitals, inverted marks.

## Output

`es_new` is the full field text, not a diff. Keep the JSON valid (escape
quotes and newlines). Use `note` sparingly: the non-obvious choice, a
kept archaic passage, a suspected upstream error (wrong number, wrong
meaning) that you did not fix because it is out of scope.

## Script literals

An item whose field is `script_text` (a dialogue result script) or a
`Script` record's `text` carries the whole script. Only the quoted strings
inside `MessageBox`, `Choice` and `Say` lines are player-visible text and
only those change. Every other character of the script, including
identifiers, numbers, commas, quotes, line breaks and `\r\n`, must be
byte-identical: the engine compiles it. A `Choice` string is a button
label: short, imperative or noun phrase, tú form. "Coges la nota" (a
Choice) -> "Tomar la nota" or "Tomas la nota"; keep the upstream's
person if it is consistent within the script.

## Books

A book item carries the whole book. Read it whole before writing: register
must be consistent across the book (a sermon, a letter, a manual, a novel
each have one voice), and a name or term must be rendered the same on every
page. Markup (`<BR>`, `<DIV>`, `<FONT>`, `<IMG>`, `\r\n`) stays in place
and count. Titles inside the text keep their current case. Verse keeps its
line breaks. A quoted prayer or scripture inside a plain book may keep
vosotros / vos; say so in the note ("keeps archaic register: quoted
prayer"). A book's forms of address are one unit: when a flagged fix changes how one
character addresses another, bring every other line between that pair
along in the same item, so the pair ends with one consistent form. A book
listed in `variety-keep.txt` never reaches a batch. Write
the output file with python3 (json.dump, ensure_ascii=False), never a
heredoc: books are long and full of quotes.

