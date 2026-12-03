# Tamriel Rebuilt dialogue: brief (2026-12-02)

plan/261126-1044/C17 and C18: the dialogue of the `tamriel-rebuilt` layer
(TR_Mainland), by the unit plan (TOOL-0714, TOOL-0715). A chunk holds
whole units, each line once: a quest group (its journal entries, its
quest names and the lines placed with it) or a topic (the lines no quest
claims). Every item is new: `es` is empty, and you translate the whole of
it. Derived from the pilot's brief
(`docs/briefs/20261201-c17-dialogue-pilot-brief.md`, RUN-A439).

Read `docs/GUIDELINES.md` first. Then read the "Register", "Names",
"Topics and links", "Dialogue", "Voice" and "Journal" sections of
`docs/DIGEST.md`, and these sections of `docs/briefs/20260904-prose-brief.md`:
"Target", "What to change" (the calques to avoid), "Register", "What must
survive untouched" and "Leísmo". Where that brief and the digest differ,
the digest wins (numbers: DEC-0076, DEC-0217). This brief adds only what
those and the run's prompts do not say.

## How to use an item

The prompts name the fields (TOOL-0703, TOOL-0704). Read the sidecar once,
before the first line. Then, for each line:

- **`speaker`** is an id, or the speaker's race, class, faction and cell
  when anyone who fits may say the line. Look the id up in the sidecar's
  `speakers`: its `sex` sets the speaker's agreement, its `race` and
  `class` the register, its `name_es` the name in prose. A line with no id
  and no sex is said by men and women: gender no speaker (DEC-0076). A
  Creature has no sex there: read its lines and its quest for it, and
  where they do not settle it, gender no speaker and say so in `note`.
- **`filters`** say when the line is heard. `the player picked choice ==
  N` means it answers the button numbered N in the script of another
  line, usually a neighbour: find that button and answer it. `global
  'PCRace' == 6` is a Khajiit player. A journal bound (`>= 10`, `< 35`)
  is a stage: read the entries of that index in the sidecar's `journals`.
- **`script`** shows the buttons the line leads to and the journal entry
  it writes. Only its literals are text, and each is an item of its own.
- **`quest_name`** marks the entry that is the quest's title, not a log
  entry. Write it by GUIDELINES "Context before interpretation" and
  DIGEST "Journal": read the quest's entries before you name it.
- **`journals`** are the names to look up. A journal of another quest is
  there for context and is no part of the batch.
- **`prev` and `next`** are neighbours in the topic's order, not turns of
  one conversation. Look the key up among the chunk's items, then in the
  sidecar's `lines`. In a topic unit each line is usually another
  speaker's answer to the same topic: read each line's own speaker.
- **`audience`** says who hears the line (DEC-0388, TOOL-0548). See
  "Gender".
- **`links`** is what the Spanish owes. See "Topic links".
- **A literal** (`context.line`) is a button, or a message the script
  shows. Translate it with its line, so that both read as one exchange.
- **`term_reasons`** match a word, not a sense. A term of another sense
  ("token of appreciation" under `token.object`, "member" of a house under
  a rank, a corridor "hall") does not bind: write what the line means,
  and say "term: <id>, another sense" in `note`.
- **`protect` is empty**, and no item carries cell rows. For a place, read
  its row in `layers/tamriel-rebuilt/tables/cell-names.tsv` (or core's or
  Tamriel_Data's) and use its words in prose order and contraction
  (DEC-0014, DEC-0697); for an NPC, creature or item, its row in the same
  folder's `names.tsv`. A name no row has is a "name:" note.

The unit plan puts a quest's buttons, their answers and its journal
entries in one unit, so most exchanges sit in the chunk or its sidecar.
When a button or a line you need is in neither, read it with one `just
ctx --layer tamriel-rebuilt DialogueInfo <id> ...` call, a type and an id
for each line you need. Do not translate it.

## Topic links

`docs/briefs/20261016-links-brief-paragraph.md` gives the mechanics,
"A mod layer's topics: markup (DEC-0720)" included: read it whole. The
topic ids are the owner's: keep each id's words and accents, and never a
synonym (DEC-0727). Each English topic's Spanish ids are in the item's
`links.english`; the line owes one of them. `links.english_prefix` are
topics the English links only through the start of a longer word: nothing
is owed for them. Do not look for a better name.

There are two kinds of topic, and the item says which:

- **A mod layer's topic** (Tamriel Data's, Tamriel Rebuilt's, its
  factions'), listed under `links.markup` with the forms a marker may
  write. It links only through a marker, `@form#` (DEC-0720): "una
  @bebida# fuerte", "@Bebidas#" at a sentence start. A plain mention links
  nothing and teaches nothing, so a Spanish word is never an accident of
  such a topic. An accidental English link to one ("good" in "for good",
  "work" as a verb) still takes its `en-accident` row, with no marker.
- **Core's topic** (Morrowind's, Tribunal's, Bloodmoon's), with no
  `markup` entry. It links by plain text, as in core: an inflection that
  starts with the id links too ("khajiitas" for "Khajiita"), and a word
  that starts with it by chance is an accident to reword or declare.

Then:

- A link the line means must be carried, and declared in
  `links_new.link`: the new line starts with none. Build the sentence
  around the id. For a markup topic, mark the one word that carries the
  link, the first mention, in a form `markup` lists. A form it does not
  list needs a `layers/tamriel-rebuilt/tables/phrase-forms.tsv` row:
  write a listed form if the line reads as well, else write the form the
  line needs and say "tooling: phrase-forms <form> -> <id>" in `note`. The
  dry run fails that marker until the orchestrator adds the row, which
  goes in with the wave that first uses it (`phrase-forms` fails an
  unused row). Two such forms are settled: "our hetman" said of a woman is
  "@nuestra cacica#" (id "nuestro cacique"; Valosea Falden,
  1940328082917532081), and "retired" of a woman "@retirada#" (id
  "retirado").
- A journal entry (not a quest name) carries `links` too: its English
  links and their `markup`. Mark the first mention of a markup topic the
  entry means, by the same rule and forms as a line: the journal parses
  the marker and links the topic once the player has heard it, and a
  plain mention never links it. The entry declares nothing: `links_new`
  is a spoken line's, and no row is owed when the Spanish cannot carry
  the topic (say why in `note`). A core topic links there plainly, as in
  core.
- If Spanish truly cannot carry a link, an `en-drop` row says why.
- A link the English makes by accident takes an `en-accident` row with the
  evidence, unless the Spanish happens to carry a core topic plainly.
  Expect "good" ("for good"), "gone missing", "our ancient" ("our ancient
  tongue"), "roots", "Talk" as the plain verb, "work" as a verb, "busy".
  The list is a warning, not a ruling: read each line. Never bend a
  sentence, or add a marker, to make an accidental link.
- No marker in a Voice line, a quest name, or a literal (a button or a
  MessageBox): the engine does not parse them, and the player would see
  the marks. The dry run fails such a marker.
- The dry run fails a marker whose topic neither the line's speaker nor
  its quest offers (TOOL-0733): "@deuda#" in a casino line opens another
  quest's debt. That English link is usually an accident: drop the marker
  and, in a spoken line, declare the `en-accident` row. If the line does
  mean that topic, keep the marker and give a `rationale` that names it
  (`@form#`) with the English evidence.
- A Spanish word that links a core topic the English does not ("guar" in
  "guardia") is reworded or declared. The dry run names it.
- The dry run prints a `batch: note` for a line whose English links a
  topic that has no Spanish id yet (TOOL-0718): "haunting", "stalker",
  "my tale", "pilgrimage". Word the line so that the id can be carried
  later, put no marker, declare no row, and say "tooling: waits for
  <topic>" in `note`.

Known cases:

- "drink": publicans who answer no such topic still link it in the
  English, as the check reads filters alone. Carry "@bebida#" where the
  noun is natural, else declare the row.
- "the Fortuna" is the casino: the id is "casino Fortuna", "el @casino
  Fortuna#".
- "the city above", said of Old Ebonheart from its sewers
  (1113887382136313904, 3075012971680616575), is "Vieja Ebonheart" in
  sense and takes no "ciudad alta": that id is Necrom's "City Above".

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
- A Script item's message is no journal: the person and tense of its
  English (usually tú, present), with no gender for the player.
- The player's buttons speak for a player of either sex; their gender goes
  into the line's verdict. A literal is never judged as an item of its own.

## Register and voices

Follow the voices core settled for a race, class or guild; run `just
find "<words>"` for core lines of the same kind. NPCs say tú to the player
(GUIDELINES "Variety"). A player who addresses a noble says tú and a bare
vocative ("¿No tienes orgullo, Alteza?"), as the pilot's prince (owner,
2026-12-01).

- **Khajiit** name themselves in the third person with their own name
  (`%Name` or the name), as the English does, with a third-person verb
  and the speaker's sex. A bare "Khajiit" in their mouths is the people,
  "los khajiitas" (DEC-0571). Where the English slips into "I" or "we",
  the Spanish does too. A Khajiit who speaks of the player in the third
  person ("%PCName") keeps it. A Khajiit breed is lower case and
  invariable in running text ("los cathay-raht", "un alfiq"; Tamriel
  Data's term `cathay.people`).
- **In-world tongues** (Ta'agra, Daedric, Ashlander words the English
  leaves untranslated) stay letter for letter (DEC-0012), their own
  punctuation too: no "¡" a Ta'agra line does not have. If the whole line
  is such a tongue, `es_new` is `en` letter for letter, save the markers
  of the links it owes ("Khi tanja. @S'Khar-ra# vaba ..."), and `note`
  starts "keeps: in-world language".
- **Dunmer** say "sera", "serjo", "muthsera" in lower case. Publicans are
  curt or courteous as each English line is.
- **Guards and Legion soldiers** are brief and plain. Commoners are
  simple and spoken; a mocking or threatening speaker is lively, never
  archaic.
- **"outlander"** is "forastero" (DEC-0065); the vocative "stranger" takes
  DEC-0065's palette. Gold sums follow DEC-0060.
- Tag questions open only the tag (DEC-0049): "Hace frío, ¿no?".
- Bracketed stage directions keep the brackets and third person.
- A bracketed player action tag in a button takes the imperative, as
  core's "[Miente]": "[Paga 400 septims.]", "[Ofrécele una pizca]" (owner,
  2026-12-01).
- A typo or slip in the English (a misspelt name) is written right in
  Spanish (DEC-0058); say so in `note`.
- A stammer or hesitation ("H- Hi", "I- I guess") keeps its shape in
  Spanish letters.

## Kinds of unit

**Quest groups.** The journal entries and quest names come first in a
unit, then its lines block by block. Read a quest's entries before its
lines: they tell you who is who and what happens. The quest name follows
DIGEST "Journal" (an English gerund or imperative becomes an infinitive;
sentence case, names aside). A quest with several journals often shares
one title; write it alike.

**Topic units.** Lines no quest claims, grouped by their topic: "latest
rumors" ("últimos rumores"), "Background", "little secret", a person's or
a place's name. Each line is usually a different speaker's: write each in
its speaker's voice, and keep the topic's recurring phrases alike across
speakers where the English repeats them. Read core's lines of the same
topic (`just find`) for its settled phrases.

**Greetings, persuasion and Voice.** A greeting is the first line of a
talk: short, in the speaker's voice, and often filtered by race, faction,
rank or disposition; read the filters. Persuasion topics ("Admire
Success", "Bribe Fail") answer the player's attempt, as core's do. Voice
lines ("Hello", "Idle", "Hit", "Attack", "Flee", "Thief") are subtitles
of the English mod's sound files and carry no links and no markers: they
follow DIGEST "Voice" (an English interjection takes a Spanish form; a
cry is a short Spanish interjection).

## Lines that must agree across chunks

A chunk's writer cannot see another's, and `twins` shows core's lines only
(the `twins` gate later holds copies, and buttons against core's, to one
text). `just run finish`'s dry run holds each chunk's copies against the
other chunks' and the layer's (TOOL-0733); a chunk's own dry run sees
only the layer's. Use these, unless the line's own sense forbids it, and
then say so in `note`:

| English | Spanish | Source |
|---|---|---|
| Yes / No; Yes. / No. | Sí / No; Sí. / No. | DEC-0454: a period only where the English has one |
| Continue | Continúa. | core's button; DEC-0454: identical English buttons share one text |
| Not yet. | Aún no. | core's button |
| Okay. | Está bien. | core's button |
| I'm not interested. | No me interesa. | core's button |
| Nevermind. | Olvídalo. | DEC-0339: "No me interesa." where its quest uses it |
| No thanks. | No, gracias. | one button, one text (DEC-0454) |
| Alright. I'll take the room. | Está bien. Me quedo con la habitación. | core's "habitación" |
| The bed is yours. | La cama es tuya. | core |
| Enjoy your stay. | Que disfrutes tu estancia. | core |
| in the wild | en plena naturaleza | RUN-A439 ("en estado salvaje" reads as savagery) |
| Knock yourself out. | Adelante. | RUN-A439, not the dismissive "Allá tú" |

Words that must agree across chunks:

- "ratcatcher" is "cazarratas", invariable in the plural (Tamriel_Data's
  term `ratcatcher.class`), lower case in prose. "vermin" is "alimañas".
- A rank before a name is lower case ("el príncipe S'Khar-ra"); "his
  highness" of a third person is "Su Alteza", the fixed formula
  (GUIDELINES "Names").
- Run `just term <word>` for any word a term may hold; Tamriel Data's and
  Tamriel Rebuilt's terms bind as core's do.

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
  note gives this line's evidence; each markup topic is carried by a
  marker in a listed form, in a line that may carry one; each journal
  entry marks the first mention of a markup topic it means; no accident
  was bent into the prose; no marker sits in a Voice line, quest name or
  literal.
- No calque, no usted, no gender the English and the audience do not give;
  the place and person names are the tables' own.
- A choice, its answer and its literals read as one exchange.
- The table's lines read as the table says.
- The player-sex verdict goes on the line's `text` item and covers its
  literals' Spanish (the prompt's `script_text` item is, on a mod layer,
  the line's `script_text:literal` items).

## Running the pass (orchestrator)

1. The waves are `just run prepare c17-dlg-wNN 1 999 --layer
   tamriel-rebuilt --chunk 40 --unit <id> ...`, each a run of whole
   units, writer opus (DEC-0051), verifier opus. The unit lists are in
   `tmp/runs/c17-dlg-waves.json`. A unit that waits for a topic id is
   refused by prepare and stays out until the owner names its topic.
2. Launch each wave as its own workflow run: `just run finish` reads
   tokens by journal (TOOL-0702), and a shared journal would charge each
   wave for the other.
3. Fable reviews each wave's verified files before `just run finish
   --apply`; the owner decides the disputes and Fable's findings.
4. `just run finish` then each wave in turn (docs/DEVELOPMENT.md#a-batch-run),
   one commit per wave, each ending in its `RUN-A###` token. A wave
   whose run took all its chunks proves its units finished (TOOL-0716).
