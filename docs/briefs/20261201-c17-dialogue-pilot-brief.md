# Tamriel Rebuilt dialogue pilot: brief (2026-12-01)

plan/261126-1044/C17, the first dialogue run of the `tamriel-rebuilt`
layer (TR_Mainland): two quests, their topics and the topic "Beds". Every
item is new: `es` is empty, and you translate the whole of it.

Read `docs/GUIDELINES.md` first. Then read the "Register", "Names",
"Topics and links", "Dialogue" and "Journal" sections of `docs/DIGEST.md`,
and these sections of `docs/briefs/20260904-prose-brief.md`: "Target",
"What to change" (the calques to avoid), "Register", "What must survive
untouched" and "Leísmo". Where that brief and the digest differ, the
digest wins (numbers: DEC-0076, DEC-0217). This brief adds only what those
and the run's prompts do not say.

## How to use an item

The prompts name the fields (TOOL-0703, TOOL-0704). Read the sidecar once,
before the first line. Then, for each line:

- **`speaker`** is an id, or the speaker's race, class, faction and cell
  when anyone who fits may say the line. Look the id up in the sidecar's
  `speakers`: its `sex` sets the speaker's agreement, its `race` and
  `class` the register, its `name_es` the name in prose. A line with no id
  and no sex is said by men and women: gender no speaker (DEC-0076). A
  Creature has no sex there; see the quest notes.
- **`filters`** say when the line is heard. `the player picked choice ==
  N` means it answers the button numbered N in the script of another
  line, usually a neighbour: find that button and answer it. `global
  'PCRace' == 6` is a Khajiit player. A journal bound (`>= 10`, `< 35`)
  is a stage: read the entries of that index in the sidecar's `journals`.
- **`script`** shows the buttons the line leads to and the journal entry
  it writes. Only its literals are text, and each is an item of its own.
- **`quest_name`** marks the entry that is the quest's title, not a log
  entry. Write it by GUIDELINES "Context before interpretation".
- **`journals`** are the names to look up. A journal of another quest
  (most "Beds" lines) is there for context and is no part of the batch.
- **`prev` and `next`** are neighbours in the topic's order, not turns of
  one conversation. Look the key up among the chunk's items, then in the
  sidecar's `lines`.
- **`audience`** says who hears the line (DEC-0388, TOOL-0548). See
  "Gender".
- **`links.english`** is what the Spanish owes. See "Topic links".
- **A literal** (`context.line`) is a button, or a message the script
  shows. Translate it with its line, so that both read as one exchange.
- **`term_reasons`** match a word, not a sense. A term of another sense
  ("token of appreciation" under `token.object`, "member" of a house under
  a rank) does not bind: write what the line means, and say "term: <id>,
  another sense" in `note`.
- **`protect` is empty** on every item here, and no item carries cell
  rows. For a place, read its row in
  `layers/tamriel-rebuilt/tables/cell-names.tsv` (or core's or
  Tamriel_Data's) and use its words in prose order and contraction
  (DEC-0014, DEC-0697); for an NPC, creature or item, its row in the same
  folder's `names.tsv`. A name no row has is a "name:" note.

Lines that answer a button but name no journal are outside this batch, and
may be in no sidecar. When a button or a line depends on one, read it with
one `just ctx --layer tamriel-rebuilt DialogueInfo <id> ...` call, a type
and an id for each line you need: Urkhu's 14075287991984917724,
2788591301095527809 and 13858182711564219381; S'Khar-ra's
25386128002900811660, 1496916721997019938, 4200307241271713051,
17722240463270729375, 3780287771960115327, 713329558310558950,
2388510884232227824 and 92752184754126946; Ashvubabi's
27900301122100026546, 183009704542331684 and 2202327339151961938. Do not
translate them.

## Topic links

`docs/briefs/20261016-links-brief-paragraph.md` gives the mechanics. The
topic ids are the owner's: keep each id's words and accents, and never a
synonym. Case is the sentence's own for A to Z, which OpenMW folds; an
accented letter must have the id's case too (DEC-0639). So a Khajiit breed
is lower case and invariable in running text ("los cathay-raht", "un
alfiq"; Tamriel_Data's term `cathay.people`), and links still.
Each English topic's Spanish id is in the item. Do not look for a better
name.

- A link the line means must be carried, and declared in
  `links_new.link`: the new line starts with none. Build the sentence
  around the id. An inflection that starts with the id links too
  ("khajiitas" for "Khajiita"). If Spanish truly cannot carry it, an
  `en-drop` row says why.
- A link the English makes by accident takes an `en-accident` row with the
  evidence, unless the plain Spanish happens to carry it. Expect these:
  "good" ("for good"), "gone missing", "our ancient" ("our ancient
  tongue"), "roots", "Talk" wherever it is the plain verb, "work" as a
  verb, "busy". The list is a warning, not a ruling: read each line.
- Never bend a sentence to make an accidental link.
- "drink": the publicans of 1516823749207353311, 872948213170830440 and
  2142324517854523509 answer no such topic, but the check reads filters
  alone and asks for the link. Carry "bebida" where the noun is natural
  (the two offers), else declare the row.
- "the Fortuna" is the casino: the id is "casino Fortuna", so
  1379626642301573291 says "el casino Fortuna".
- "City Above" in 13754260542368130597 is Necrom's, the id "ciudad alta".
  Two later lines, 1113887382136313904 and 3075012971680616575, say "the
  city above" of Old Ebonheart from its sewers: there it is "Vieja
  Ebonheart" in sense and takes no "ciudad alta". They are outside this
  batch; the rule is here for the run that reaches them.
- A Spanish word that links what the English does not ("bebida" in another
  sense, "trabajo", "comida") is reworded or declared. The dry run names
  them.

## Gender

- Dialogue to or about the player: choose wording that marks no gender
  where it is as natural as the marked one (DEC-0077, DEC-0265). Never pay
  for it with a calque, a limp line or a lost link. Where the Spanish must
  mark it ("forastero", which links), write the masculine; the verifier's
  verdict is then "twin" (`docs/briefs/player-sex-verdict.md`). Never add
  a feminine to a line no filter splits. Where `audience` says `female` or
  `male`, agree with it.
- %PCRace, %PCClass and %PCRank keep their printed form: no article or
  adjective may agree with the player across the tag (DEC-0393).
- Journals are masculine for the player (DEC-0388(7)), first person, past.
- The message of the Script item (`TR_m4_q_mm_AshvuCurseSC`) is no journal:
  second person (tú), present, as its English. Its sentence needs no
  gender for the player.
- The player's buttons speak for a player of either sex; their gender goes
  into the line's verdict. A literal is never judged as an item of its own.

## Register and voices

Follow the voices core settled for a race, class or guild; run `just
find "<words>"` for core lines of the same kind. NPCs say tú to the player
(GUIDELINES "Variety"). How a character speaks to the prince is open: see
"Open questions".

- **Khajiit** name themselves in the third person with their own name
  (`%Name`, "Urkhu", "Ji'Morashu-ri", "Polanna"), as the English does, with
  a third-person verb and the speaker's sex. A bare "Khajiit" in their
  mouths is the people, "los khajiitas" (DEC-0571). Where the English
  slips into "I" or "we", the Spanish does too. Polanna also speaks of
  the player in the third person ("%PCName"); keep it.
- **Dunmer publicans** are curt or courteous as each English line is;
  "sera", "serjo", "muthsera" stay lower case.
- **Guards and Legion soldiers** are brief and plain. **Velmu and Rothur**
  (she and he, by the sidecar) are poor ratcatchers: simple, warm, spoken. **Ashvubabi**, the
  mabrigash, mocks and threatens: lively, never archaic.
- **"outlander"** is "forastero" (DEC-0065); the vocative "stranger" takes
  DEC-0065's palette. Gold sums follow DEC-0060.
- Bracketed stage directions keep the brackets and third person.

## Quest notes

**Atriban's Metamorphosis** (`TR_m4_Arv_Metamorphosis`, then `_a`). The
title of both journals is "La metamorfosis de Atriban": Atriban "just woke
up" as a many-legged bug overnight (20628238091306122292), which is
Kafka's story, and that is its Spanish title's word. Atriban is a man
(sidecar `TR_m4_Atriban Deras`); `TR_m4_q_mm_AtribanBug`, the Creature, is
him as a shalk, so his words agree in the masculine. The mabrigash is a
woman ("la mabrigash"). "Atriban Delas" in a button is a slip for Deras
(DEC-0058). A bug's hesitant speech ("H- Hi", "I- I guess") keeps its
stammer in Spanish letters.

**The Prince of Rats** (`TR_m3_OE_AbductedAmbassador`). The title is "El
príncipe de las ratas", lower case as a rank (GUIDELINES "Names"). S'Khar-ra, a
Creature, is male: Ji'Morashu-ri's elder brother. He is an alfiq, a
Khajiit who looks like a house cat, and Dunmer who do not know it call him
"gato". Some lines hide his sex with "they" or "it": let the noun ("el
alfiq", "el gato") carry it. His lines in his own tongue
("Khi tanja. S'Khar-ra vaba hirsinith mibeka.") stay letter for letter
(DEC-0012): `es_new` equals `en`, and `note` starts "keeps: in-world
language". The lines under `PCRace` 6 say the same thing in Spanish to a
Khajiit player. He hunts mice, Urkhu and the others say rats: keep both.
Prefixed buttons ("Urkhu: ...") are Urkhu's translation shown as a
message: keep the prefix, and his third person. "brother" and "sister" are
the player's; the filter says which.

**Beds** is core's topic "Camas". Each line is one innkeeper's. Read
core's lines of the topic for the usual phrases.

## Lines that must agree across chunks

A chunk's writer cannot see another's, and `twins` shows core's lines only
(the `twins` gate later holds copies, and buttons against core's, to one
text). Use these, unless the
line's own sense forbids it, and then say so in `note`:

| English | Spanish | Source |
|---|---|---|
| Atriban's Metamorphosis | La metamorfosis de Atriban | above |
| Yes / No; Yes. / No. | Sí / No; Sí. / No. | DEC-0454: a period only where the English has one |
| Continue | Continúa. | core's button; DEC-0454: identical English buttons share one text |
| Not yet. | Aún no. | core's button |
| Okay. | Está bien. | core's button |
| I'm not interested. | No me interesa. | core's button |
| Nevermind. | Olvídalo. | DEC-0339: beside a payment |
| No thanks. | No, gracias. | one button, one text (DEC-0454) |
| Alright. I'll take the room. | Está bien. Me quedo con la habitación. | core's "habitación" |
| [Pay 400 septims.] Purchase the beds. | [Pagar 400 septims.] Compra las camas. | Shei buys them: "I'll purchase the beds." (177553167419182913). Bracket: open (a) |
| Fine, stay here and hunt these vermin. | Está bien, quédate aquí a cazar estas alimañas. | this brief; tú: open (b) |
| Surely you're better than this. Have you got no pride, your highness? | Seguro que vales más que esto. ¿No tienes orgullo, Alteza? | open (b) and (c) |
| You'd rather hunt diseased vermin in a damp sewer? It is warm at the Mission, and you can hunt there too. | ¿Prefieres cazar alimañas enfermas en una alcantarilla húmeda? En la Misión no hace frío, y ahí también puedes cazar. | open (b) and (d) |
| Don't you miss moon sugar, your highness? [Offer him a pinch] | ¿No extrañas el azúcar lunar, Alteza? [Ofrecerle una pizca] | term `moon-sugar.item`; open (a) and (b) |
| The bed is yours. | La cama es tuya. | core |
| Enjoy your stay. | Que disfrutes tu estancia. | core |
| Great. The bed is yours. Your room is just up the stairs. Enjoy your stay. | Perfecto. La cama es tuya. Tu habitación está justo al subir las escaleras. Que disfrutes tu estancia. | core's sentences |
| You'll find your room on the second floor. First door after the stairs. | Tu habitación está en el segundo piso, la primera puerta después de las escaleras. | this brief |

Words that must agree across chunks:

- "ratcatcher" is "cazarratas", invariable in the plural (Tamriel_Data's
  term `ratcatcher.class`), lower case in prose. "ratter", said of the
  cat, is "cazador de ratas": 30381199072003027186 has both words. "vermin"
  is "alimañas", as in core's mead line (117993379990920445).
- The place is "la Misión de Elsweyr", and "the Mission" alone "la
  Misión"; where the English writes "mission" in lower case, so does the
  Spanish. Core does both for the Argonian one (31291289872766515883,
  278501773929576858).
- "the Prince" and "Prince S'Khar-ra" are "el príncipe" and "el príncipe
  S'Khar-ra", Urkhu's messages included (GUIDELINES "Names"); "his
  highness" of a third person is "Su Alteza", the fixed formula.

### Open questions

The owner settles these, and the orchestrator puts the answers in the
table, before a launch. The texts above are provisional.

- (a) The mood of a bracket tag: "[Pay 400 septims.]", "[Offer him a
  pinch]" and the "[Lie]" of 35832449838224020, which begins "[Miente]"
  meanwhile. Core prints "[Lie]" as "[Miente]".
- (b) How the prince is addressed: "Alteza" with tú or "Su Alteza" with
  third-person agreement. GUIDELINES "Variety" settles the player and the
  characters inside books, not this. Urkhu's "Come, my prince"
  (1412714053331731888) goes with the answer.
- (c) The wording of "Surely you're better than this."
- (d) The wording of "It is warm at the Mission".

### Copies inside a chunk

An item with a `twins` entry of the same English takes that Spanish
(DEC-0056, DEC-0258). Repeats inside a chunk read alike, punctuation
included.

## Output

As the prompt says, with `meta` copied unchanged: several items here share
an id, and only `meta` tells a literal from its line. `rationale` only
where a departure needs a stored note. Open `note` with "name:", "term:",
"keeps:" or "tooling:" where those words apply.

## What the verifier checks

- Each item against the sidecar: the right speaker, sex, stage and button.
- Each `links.english` topic is carried and declared, or has a row whose
  note gives this line's evidence; no accident was bent into the prose.
- No calque, no usted, no gender the English and the audience do not give;
  the place and person names are the tables' own.
- A choice, its answer and its literals read as one exchange.
- The table's lines read as the table says.
- The player-sex verdict goes on the line's `text` item and covers its
  literals' Spanish (the prompt's `script_text` item is, on a mod layer,
  the line's `script_text:literal` items).

## Running the pilot (orchestrator)

1. The selection is `--journal TR_m4_Arv_Metamorphosis --journal
   TR_m4_Arv_Metamorphosis_a --journal TR_m3_OE_AbductedAmbassador --topic
   "Atriban Deras" --topic shalk --topic "S'Khar-ra" --topic Beds`, passed
   to `just run prepare c17-p20 1 999 ... --chunk 20` and `c17-p40 ...
   --chunk 40`. Each prepares every line, so apply at most one of the two.
   `just batch-extract` splits a quoted id with a space; use `just run`.
2. The sizes are compared on split lines, never on the same lines twice:
   the 40-item chunks alternate within each part (Metamorphosis, the
   ambassador, Beds). Arm B keeps its share as they are; arm A's share is
   cut again at 20 from a `strings list` TSV of its rows. No line is in
   both arms. Launch each arm as its own workflow run: `just run finish`
   reads tokens by journal (TOOL-0702), and a shared journal would charge
   each arm for both.
3. Both arms use this brief, writer opus, the same effort. Record per
   chunk the lines, literals, English words, bytes, turns, the four token
   classes by phase, minutes, accepted, corrected and disputed, and the
   dry-run failures; later the owner's edits. Compare cost per accepted
   line and per thousand English words, within a part, with the corrected
   rate beside it. One run shows only a large difference.
4. `just run finish` then each arm in turn (docs/DEVELOPMENT.md#a-batch-run).
