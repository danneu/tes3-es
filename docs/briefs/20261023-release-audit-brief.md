# Release audit fixes: rewrite brief

Shared instructions for the agents that write and verify a batch of the
release audit's fixes. Before the first release every spoken line and every
script with player-visible text was read against the English, and a second
reader tried to refute each finding. What survived is in this pass: a
meaning error, an omission, wrong gender or person, a tú/usted slip, a
calque, a typo that spell check allows.

Read `GUIDELINES.md` first. This brief says what to change in this pass;
the guidelines say what every line must respect.

## The batch

A batch is a JSON list of items with `type`, `id`, `field`, `en`, `es`,
`flags`, `protect`, `twins`, `meta`, `context` and `links`. Each flag is one
verified finding:

    "audit:<severity> <category>: «<faulty Spanish>» -> «<proposed fix>» (<why>)"

The output is a JSON list of `{type, id, field, es_new, note}`; `note` is
empty unless the choice was non-obvious or you leave a flag unfixed.

## What to change

- Fix every flag. The proposed fix was checked by a verifier, but it is a
  proposal: write the Spanish the sentence needs, which may differ from it.
  Restructure the clause when a word-for-word fix would read as a calque.
- If, after `just ctx DialogueInfo <id>` and reading the English, a flag is
  plainly wrong (the English says what the Spanish says), leave that part
  and write "audit flag refuted: <evidence>" in `note`. The verifier then
  judges it.
- Change nothing else in the record, except a mechanical error anywhere in
  it (a typo, a missing accent, a doubled word, stray punctuation), which
  you fix without a note.
- `twins` lists other entries with the same English. When a flag names an
  error a twin shares, the twin is in the batch with its own flag; make
  both read the same unless they differ on purpose (a player-sex pair, a
  different speaker).
- A line whose id ends in "F" is the female-player twin of the id without
  it (DEC-0274). Its pair must still differ only where the player's gender
  shows: if you change one half, the other half is in the batch too, and
  you change it the same way.

## Topic links

Each dialogue item carries `links`, the line's declared hyperlinks from
`layers/core/links.tsv`:

    "links": {"link": ["contrabando"], "accident": [["guar", "guarda"]],
              "en": [["smuggling", "en-drop", "<note>"]]}

- `link`: topics the line links on purpose. Every one must still link in
  `es_new`. Any wording does: the engine links a topic id wherever a word
  starts with it after a space, quote or bracket, case-insensitive, so
  "sanadora" still links "sanador". Keep the id's letters and accents.
- `accident`: topics the line links by accident, through the word given.
  An accident may disappear freely; do not keep a word to keep it.
- `en`: English links the Spanish deliberately does not carry, with the
  reason. Read them; they need no action.
- `protect` lists only cell names (and names that are both). Keep them
  verbatim.

A new link is never added silently. If `es_new` makes the engine link a
topic that is not in `link`, through a word that is not in `accident`,
either reword or declare it in the item:

    "links_new": {"link": [["Contrabando", "the line is about smuggling"]],
                  "accident": [["guar", "guardar"]]}

## What must survive untouched

- Placeholders: %PCName, %PCRace, %PCClass, %PCRank, %Name and any other
  %Token, exactly as many as before.
- Deliberate flavor: slurred, hissing or dialect speech, Khajiit and
  Argonian tics, in-fiction misspellings.
- Existing sentence case, accents on capitals, inverted marks.

## Script literals

An item whose field is `script_text` (a dialogue result script) or a
`Script` record's `text` carries the whole script. Only the quoted strings
inside `MessageBox`, `Choice` and `Say` lines change. Every other character,
including identifiers, numbers, commas, quotes, line breaks and `\r\n`,
must be byte-identical: the engine compiles it. A MessageBox keeps its
button count and its `%` format specifiers.

## Output

`es_new` is the full field text, not a diff. Write the output file with
python3 (json.dump, ensure_ascii=False), never a heredoc.
