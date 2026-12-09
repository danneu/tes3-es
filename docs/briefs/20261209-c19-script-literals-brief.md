# Tamriel Rebuilt script literals: brief (2026-12-09)

plan/261126-1044/C19: the player-visible literals of the Script records
of the three TR layers (`tamriel-data`, `tamriel-rebuilt`,
`tamriel-rebuilt-factions`). A literal is the message of a `MessageBox`,
each of its buttons, a `Choice` button, or the subtitle of a `Say`
(`tools/tree/literals.py`). The literals of a dialogue line's result
script are not part of this pass: C17 and C18 translated them with their
lines. `python3 -m tools.mods.strings list --layer <layer> --kinds
literal --types Script` lists the items. Every item is new: `es` is
empty, and you translate the whole of it.

Read `docs/GUIDELINES.md` first, "No calques" and "Variety" before the
rest, then its "Text" section (UI labels are not speech). Then read the
"Register", "Names", "Dialogue", "Voice" and "UI and l10n" sections of
`docs/DIGEST.md`, and these sections of
`docs/briefs/20260904-prose-brief.md`: "Target", "What to change" (the
calques to avoid), "What must survive untouched" and "Script literals".
Where that brief and the digest or GUIDELINES differ, the digest and
GUIDELINES win. This brief adds only what those and the run's prompts do
not say.

## How to use an item

- **`type`** is `Script`, **`id`** the script's id and **`field`**
  `text:literal`. **`en`** is one literal's English, without its quotes.
  One item stands for every place the script shows that same English: a
  button "Yes" used five times is one item.
- **`context.source`** names the script, `{type, id}` only. Its whole
  English text is in the chunk's sidecar, `<chunk>.context.json`, under
  `scripts` by id, once per chunk (TOOL-0754). Read it whole before the
  first item of that script: the comments, the conditions, the
  variables the message prints, the buttons a message offers and what
  each button does (`GetButtonPressed` and the branch after it). A
  script's items follow each other in the chunk; translate them as one
  exchange, message and buttons together. A script with more literals
  than a chunk holds (`T_ScTest_MoveTR`) runs on into the next chunk,
  whose sidecar holds the script again: keep its menu shapes plain and
  regular, so both halves agree.
- **`twins`** lists the parent's literals of the same English, as the
  build shows them: core's for Tamriel_Data, and the chain's for
  Mainland and Factions (TOOL-0753). It gives one entry per Spanish
  wording, the most common first, with `records` when more than one
  record shows it. The `twins` check holds this literal to them
  (DEC-0056, DEC-0258): take the first entry's Spanish as it stands,
  punctuation included, unless a ruling in "Rulings the twins do not
  give" below says otherwise, or this script's sense forbids it; then say
  why in `note`.
- **`term_reasons`** match a word, not a sense. A term of another sense
  does not bind: write what the literal means, and say "term: <id>,
  another sense" in `note`.
- For anything the script names (an item, an NPC, a cell, a spell), find
  what the chain shows: `just ctx --layer <layer> <type> <id> ...` for
  records, several pairs in one call; `just term <word> --layer <layer>`
  for terms; the layer's names and cell-names tables (`layers/<layer>/tables/`)
  (and those of its ancestors and core) for names. A name no row or term
  has is a "name:" note; never invent one.
- A Tamriel_Data script may run in any province its mods build (see "A
  shared master" in `docs/briefs/20261208-c18-dialogue-brief.md`): add no
  place, Dunmer word or Temple the English does not have.

## What must survive untouched

A literal sits inside double quotes in a compiled line. The apply fails
an item that breaks one of these, but write them right the first time:

- **Format specifiers.** A `MessageBox` message may print variables:
  `%g`, `%G`, `%f`, `%.0f`, `%.2f`, `%d`, `%s`. The engine fills them
  from the variables that follow the message, in order. Keep every
  specifier exactly as it is written (precision included: `%.0f` stays
  `%.0f`), exactly as many, and **in the same order**: the `typography`
  check counts them but cannot see their order, and a swap prints one
  variable in the other's place. Build the Spanish sentence around that
  order. A literal `%%` stays `%%`; write "por ciento" rather than add a
  bare `%` the English lacks.
- **Engine placeholders**: `%PCName`, `%PCRace`, `%PCClass`, `%PCRank`,
  `%Name`, `%Faction`, `%Cell` and the rest, unglued (no Spanish ending
  after them; DIGEST "Checks", `glued`). A `^` code stays.
- **No double quote and no line break** in a literal. Quoted speech
  inside a message takes single quotes, as core's do ("Una voz resuena
  en tu cabeza: 'Nunca la empuñarás, ser maligno.'"); a title inside a
  button takes single quotes too (DEC-0333).
- **Windows-1252 only**: Spanish letters, `¿`, `¡` and `—` are fine; no
  curly quotes, no ellipsis character (write `...`).
- **Escapes and spacing.** A `\t` or other backslash sequence, and the
  leading and trailing spaces of a padded literal ("    1    "), stay as
  they are.
- **Line length.** The Construction Set compiles only the first 512
  bytes of a script line (DIGEST "Build and tooling", TOOL-0560), and a
  `MessageBox` line holds its message and all its buttons. Where the
  English line is already long (count `context.source`'s line), keep the
  Spanish message as short as the sense allows and say "long line" in
  `note`. No check reads a mod layer's script lines yet.
- **Blank literals.** A `" "` subtitle is no text and never an item
  (TOOL-0737).

## Messages

- A message addressed to the player says tú, in the present, as its
  English does ("You feel your strength fade" is "Sientes que..."); it
  is no journal, so it marks no gender for the player where the wording
  allows (DEC-0077). Where it must mark the player, write the masculine
  and say "player sex" in `note`: Script literals get no split and no
  player-sex verdict in this pass.
- A message that reads a sign, a note or an inscription follows what it
  shows: a sign names its cell verbatim (DEC-0014, DEC-0333); a quoted
  book title takes its book's Spanish name.
- A message that repeats a line, a journal entry or a book of the chain
  takes that Spanish (TOOL-0460: a script literal binds a record that
  repeats its English). Run `just find "<words>"` (core) or `just ctx` on
  the record when the script names one.
- A message that speaks for a character (a voice in the player's head, a
  ghost, a Daedra) keeps that speaker's register, tú to the player.
- Debug and developer messages are translated like the rest, as core
  translates its own ("1. Descuento fijado en CrimeGoldDiscount %.0f");
  the identifiers they name stay in English, as code. A literal that is
  only variable names and specifiers (`T_ScSpeech_SkillCheck`'s
  "npcPower %.3f \tpcPower %.3f ...") is returned as it is, with
  "keeps: identifiers" in `note`.
- Tamriel_Data's `T_ScTest_*` scripts are the developers' test menus:
  a teleport menu of cells and a character toolbox. Translate them
  plainly. A menu entry naming a real cell takes that cell's Spanish
  name from the chain's `cell-names.tsv`; a developer's test cell ("Ken's
  test hole", "Todd") is translated as a plain phrase, its people's
  names kept. "You are sent to X!" reads "¡Te envían a X!" or the like,
  one shape for the whole menu. All 272 of their literals are
  translated, none kept in English: C21 needs full coverage
  (plan/261126-1044/C21).
- No topic markers (`@...#`) and no link work: the engine parses no
  literal (DIGEST "Topics and links").

## Families

Many scripts are one script copied per object: a shrine per god or
saint, a spell book per spell, the bank's deposit and withdraw scripts.
A family's literals differ only in the name; they read alike outside it,
punctuation and brackets included (DEC-0077). A chunk's writer cannot
see another chunk's members; the dry run holds identical English
together across chunks (TOOL-0733), but not near-identical ones, so
follow these shapes:

- Shrine and statue menus take core's shrine words, which `twins` shows.
  A wayshrine is "Ermita de
  <dios>" (DEC-0743). A blessing message keeps one shape for every god:
  "You have received the blessing of Mara. ..." "Has recibido la
  bendición de Mara. ...".
- Spell books: "You have learned the spell X from this book." and "There
  is a spell to be learned from this book, but you cannot decipher it."
  each read one way in every book, "book" and "scroll" apart; the spell
  takes its Spanish name (`just ctx --layer tamriel-data Spell <id>` or
  names.tsv).
- Bank messages keep their square brackets, and `%G` is a sum of gold
  (DEC-0060).

## Buttons

- A button is a UI label, not speech (GUIDELINES "Text"). An action the
  player picks takes the **infinitive**, as core's script buttons do:
  "Take the scroll." "Recoger el pergamino.", "Read it again" "Leer de
  nuevo", "Pour a cup." "Derramar una taza.". A noun phrase stays a noun
  phrase.
- A button that is the player's own words (first person: "I wish to
  prove my worth.", "I'm not interested.") keeps the person of its
  English: "Deseo probar mi valía.", "No me interesa.". It speaks for a
  player of either sex: no gendered word where an unmarked one is as
  natural; where none is, the masculine, and "player sex" in `note`.
- A button whose English `twins` shows takes that Spanish first, even
  where it breaks the rules above: "Take it." is core's "Tómalo.",
  "Continue" "Continúa.". The rules above are for a button with no twin.
  The one exception is "Leave" ("Rulings the twins do not give").
- The dismiss button of a one-button message ("Ok", "OK", "Okay") is
  "Aceptar", the word of `sOK`; "Okay." with its period is core's "Está
  bien."; "Cancel" is "Cancelar" (`sCancel`).
- A button ends with a period only where its English does (DEC-0454),
  and identical English buttons share one text across scripts and with
  core: "Yes" "Sí", "No" "No", "Yes." "Sí.", "No." "No.", "Nevermind"
  "Olvídalo." by DEC-0339 (or "No me interesa." where it declines an
  offer).
- A button that grants a spell names the spell in sentence case, by its
  Spanish name (DEC-0333); a button naming an item, a place or a god
  takes the chain's name for it.
- Keep a button short. The message box sizes each button to its text;
  where the English is a word or two, the Spanish should be too. A
  button whose English names a list entry (a number, a direction, a
  menu option) keeps the list's shape across its siblings: one verb form
  for the whole menu (GUIDELINES "Text": a sibling family shares one
  verb).
- Bracketed action tags keep their brackets.

## Say subtitles

A `Say` line plays a sound file; its second quoted string is the
subtitle, and only that is an item. Read the sound path in
`context.source`. Follow DIGEST "Voice": one Spanish sentence for each
English one, short and spoken, the speaker's register; a cry is a short
interjection or a bracket (DEC-0572). Where a Say plays a vanilla clip
whose line core already translated (`twins`, or the line's Spanish
through `just ctx`), take core's Spanish (DEC-0341: one clip,
one wording).

## Terms and names

- Run `just term <word> --layer <layer>` for every word a term may hold:
  an item, a guild rank, a title, a creature, a currency ("septim"), a
  place. Core's, Tamriel Data's and Tamriel Rebuilt's terms bind as they
  do in dialogue. Gold sums follow DEC-0060.
- Names (NPCs, items, spells, cells) are the chain's: names.tsv,
  cell-names.tsv, proper-nouns.tsv, then core's records. A name the
  English mod spells wrong is written right (DEC-0058); say so in `note`.
- The C18 brief's table of words that must agree across chunks
  (`docs/briefs/20261208-c18-dialogue-brief.md#lines-that-must-agree-across-chunks`)
  holds here too, buttons included.

## Rulings the twins do not give

`twins` shows what the parent says; these rulings decide where it shows
more than one wording, or where the parent's wording does not bind:

- **"Leave"** takes the infinitive its script needs ("Salir",
  "Marcharse"), not core's "Te vas": the owner's ruling of 2026-12-09.
  Core's own Leave button changes to match in a separate fix, so until
  then its `twins` entry may still read "Te vas", and the `twins` check
  may report the difference. Write the infinitive anyway, with "open:
  core Leave" in `note`.
- **"Nevermind."** is "Olvídalo.", or "No me interesa." where it
  declines an offer (DEC-0339): read the branch, not only the first twin.
- **"aquejado" and "envenenado"** in core's disease and poison messages
  are core's masculine words for the player: keep them and say "player
  sex" in `note`.
- **Core's vampire dreams** ("I dreamt of a blond maiden...", "You dream
  of long days spent basking...") copy core's Spanish of that dream.
  Where `twins` does not show it, find it with `just find "Soñé con una
  doncella rubia"` or `just find "Sueñas con largos días"`.

## Copies

Identical English literals read alike, punctuation included: inside a
chunk, across chunks (the dry run holds them, TOOL-0733), and with
`twins`. A Mainland or Factions literal whose English Tamriel_Data also
shows (a Tamriel_Data helper's "Yes"/"No", a shared container or bed
menu) finds Tamriel_Data's Spanish in `twins` once that run is applied,
so prepare the child layers after it.

## Output

As the prompt says, with `meta` copied unchanged. `rationale` only where
a departure needs a stored note. Open `note` with "name:", "term:",
"keeps:", "tooling:", "player sex", "long line" or "open:" where those
words apply.

## What the verifier checks

- Each literal against its script: the right message for the branch,
  buttons that answer it, the script's own name for each thing.
- Every format specifier and placeholder kept, in order, unglued; no
  double quote, no line break, no character outside Windows-1252.
- Buttons in the infinitive or a noun phrase, or the English's own
  person for the player's words; "Aceptar" for a lone dismiss; a period
  only where the English has one; one text per English button.
- Messages in tú, present, no player gender where an unmarked wording
  is as natural, no place the English does not name.
- No calque, no usted; terms and names the chain's; the twin taken, save
  where a ruling above departs from it ("Leave" in the infinitive).

## Running the pass (orchestrator)

1. One run per layer with Script literals: `just run prepare
   c19-lit-<layer> 1 999 --layer <layer> --kinds literal --types Script
   --chunk 40 --brief docs/briefs/20261209-c19-script-literals-brief.md
   --what "script literals"`, writer opus (DEC-0051), verifier opus.
   Prepare after this brief is committed: it refuses an untracked brief.
2. Launch each run as its own workflow run (TOOL-0702).
3. The owner decides the disputes; `just run finish` each run in turn
   (docs/DEVELOPMENT.md#a-batch-run), Tamriel_Data first. Prepare
   Mainland's run only after Tamriel_Data's is applied, and Factions'
   after Mainland's, so each item's `twins` show its parent's Spanish
   (TOOL-0753). One commit per run, each ending in its `RUN-A###` token.
