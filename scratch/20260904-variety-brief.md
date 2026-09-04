# Variety migration: rewrite brief

Shared instructions for the agents that rewrite a batch (ROADMAP pass 5,
DECISIONS 39). A batch is a JSON list of items with `type`, `id`, `field`,
`en` (the English original), `es` (the current Spanish), `flags` (the
peninsular usages found in `es`) and `meta` (speaker, topic, book title).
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
- When `en` is empty (the English could not be aligned), work from the
  Spanish alone and preserve its meaning exactly.
- No calques (GUIDELINES "No calques", DECISIONS 40). A flagged fix may
  restructure the clause it sits in: turn an English passive active
  ("fuimos tomados por sorpresa" -> "nos tomaron por sorpresa"), reorder,
  drop a possessive or article Spanish would not use. Keeping the English
  shape is not "minimal", it is wrong. Lines with no flag are still out of
  scope.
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
- coger: tomar (take an item, take a road or a silt strider, take payment),
  agarrar (grab, seize physically), llevarse (take away, help yourself),
  recoger (pick up from the ground), atrapar/capturar (catch), apoderarse
  de (seize power, seize goods by force), sorprender (catch someone doing
  something). "cogido" as caught -> atrapado. Sometimes the natural line has
  no verb at all ("coge el zancador a Gnisis" -> "ve a Gnisis en zancador"):
  that is allowed.
- vale (interjection) -> está bien, de acuerdo, bueno, bien; "¿vale?" ->
  "¿de acuerdo?" or "¿sí?"; "vale la pena" and "no vale nada" stay.
- venga (interjection) -> vamos, anda, ya ("ándale" is too Mexican);
  enfadar -> enojar, molestar; apetecer -> antojarse, tener
  ganas de; chaval -> muchacho, chico; tío/tía as address -> amigo,
  hombre, or drop it; echar de menos -> extrañar; pillar -> atrapar,
  agarrar, entender (as "get it"); pasta as money -> dinero, oro (only if
  it is money; the alchemical "pasta" stays); the rest of the list and its
  suggested replacements is `variety-lexicon.tsv`.
- Register: if `es` reads archaic on purpose (a prayer, a quoted scripture
  inside plain text), keep that passage's vosotros/vos and write
  "keeps archaic register: <why>" in `note`. Ordinary NPCs, guards,
  letters, notes and manuals are never archaic.

## What must survive untouched

- Placeholders: %PCName, %PCRace, %PCClass, %PCRank, %Name, %Race,
  %Class, %Faction, %Rank, %Cell, %NextPCRank and any other %Token, exactly
  as many as before.
- Topic links: every dialogue topic phrase present in `es` must remain in
  `es_new`, same spelling and accents, any case. If you are not sure whether
  a phrase is a topic, keep it verbatim. Typical topics: place names, item
  names, "un poco de consejo", "servicios", "trabajo", "pequeña secreta",
  "Nerevarine", faction and rank words.
- Markup in books: <BR>, <DIV>, <FONT>, <IMG>, \r\n, same count and order.
- Deliberate flavor: slurred, hissing or dialect speech, "sí?" tics of
  Khajiit and Argonian speakers, and in-fiction misspellings stay.
- Existing sentence case, accents on capitals, inverted marks.

## Output

`es_new` is the full field text, not a diff. Keep the JSON valid (escape
quotes and newlines). Use `note` sparingly: the non-obvious choice, a
kept archaic passage, a suspected upstream error (wrong number, wrong
meaning) that you did not fix because it is out of scope.
