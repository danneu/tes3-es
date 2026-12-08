# Tamriel_Data and Factions dialogue: brief (2026-12-08)

plan/261126-1044/C18: the dialogue no C17 wave took, by the unit plan
(TOOL-0714, TOOL-0715). It covers:

- the `tamriel-data` layer (Tamriel_Data.esm): its topic lines, its
  Voice lines, its greetings, and the 12 entries of its six `T_Rules_*`
  journals with the `rules` lines placed with them;
- the `tamriel-rebuilt-factions` layer (TR_Factions.esp): its topic
  units, and the quest groups C17 left (the B7 Hortator quests and
  B8_All_Nerevarine), which the owner folded into C18.

`python3 -m tools.mods.strings plan --layer <layer>` counts them, and no
unit waits for a topic id. Every item is new: `es` is empty, and you
translate the whole of it. This brief is the C17 brief
(`docs/briefs/20261202-c17-dialogue-brief.md`) with the owner's C17
rulings folded in and the rules Tamriel_Data needs added.

Read `docs/GUIDELINES.md` first, "No calques" and "Variety" before the
rest. Then read the "Register", "Names", "Topics and links", "Dialogue",
"Voice" and "Journal" sections of `docs/DIGEST.md`, and these sections
of `docs/briefs/20260904-prose-brief.md`: "Target", "What to change"
(the calques to avoid), "Register", "What must survive untouched" and
"Leísmo". Where that brief and the digest differ, the digest wins
(numbers: DEC-0076, DEC-0217). This brief adds only what those and the
run's prompts do not say.

## How to use an item

The prompts name the fields (TOOL-0703, TOOL-0704). Read the sidecar once,
before the first line. Then, for each line:

- **`speaker`** is an id, or the speaker's race, class, faction and cell
  when anyone who fits may say the line. Look the id up in the sidecar's
  `speakers`: its `sex` sets the speaker's agreement, its `race` and
  `class` the register, its `name_es` the name in prose. Most
  Tamriel_Data lines have no id: see "Generic lines". A Creature has no
  sex there: read its lines and its quest for it, and where they do not
  settle it, gender no speaker and say so in `note`.
- **`filters`** say when the line is heard. `the player picked choice ==
  N` means it answers the button numbered N in the script of another
  line, usually a neighbour: find that button and answer it. `global
  'PCRace' == 6` is a Khajiit player. A journal bound (`>= 10`, `< 35`)
  is a stage: read the entries of that index in the sidecar's `journals`.
  Tamriel_Data's own filters: `T_Local_NPC == 0` marks a generic line
  (no named NPC says it); `T_Local_Khajiit == 1` makes the speaker a
  Khajiit; `T_Local_NoLore` keeps lore topics from an NPC; `TR_Map`,
  `PC_Map` and `Sky_Hold` put the line in a province (see "A shared
  master").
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
- **`twins`** shows core's lines of the same English. Take core's Spanish
  (DEC-0056, DEC-0258), unless this line's filters, speaker or links
  force a change; then say why in `note`. Many Tamriel_Data lines are
  vanilla lines given to its own classes and factions.
- **`term_reasons`** match a word, not a sense. A term of another sense
  ("token of appreciation" under `token.object`, "member" of a house under
  a rank, a corridor "hall") does not bind: write what the line means,
  and say "term: <id>, another sense" in `note`.
- **`protect` is empty**, and no item carries cell rows. For a place, read
  its row in the cell-names table of the layer that adds the cell
  (`layers/tamriel-rebuilt/tables/cell-names.tsv`, or core's) and use
  its words in prose order and contraction (DEC-0014, DEC-0697).
  Tamriel_Data has no cell-names table: its regions still show in
  English. For a place or a thing it names, run `just term <word>
  --layer tamriel-data` and read `layers/tamriel-data/tables/names.tsv`.
  For an NPC, creature or item, read the `names.tsv` of its layer. A name
  no row or term has is a "name:" note.

The unit plan puts a quest's buttons, their answers and its journal
entries in one unit, so most exchanges sit in the chunk or its sidecar.
When a button or a line you need is in neither, read it with one `just
ctx --layer <layer> DialogueInfo <id> ...` call, a type and an id for
each line you need. Do not translate it.

## A shared master

Tamriel_Data is the master of Tamriel Rebuilt and of other mods built on
it, set in other provinces (Cyrodiil, Skyrim, Hammerfell). A line no
filter places is heard in all of them. So:

- Add no place. A line that says "the town", "the province" or "the
  Empire" stays that general. Never add Morrowind, Vvardenfell, the
  Mainland, a Dunmer vocative ("sera", "muthsera") or a Temple reference
  the English does not have.
- A filter places a line: `TR_Map` is Tamriel Rebuilt's Morrowind,
  `PC_Map` Cyrodiil, `Sky_Hold` Skyrim, and a faction's prefix names its
  province (`T_Mw_` Morrowind, `T_Cyr_` Cyrodiil, `T_Sky_` Skyrim,
  `T_Ham_` Hammerfell). Read the line in that place, but still say only
  what the English says.
- A family whose English differs only in the place ("I can talk for hours
  about Morrowind lore", the same with Cyrodiil and Skyrim, in Greeting
  9) reads alike outside the name (DEC-0077). Where core has the
  Morrowind line, its Spanish sets the shape for the others ("las
  tradiciones de Morrowind").
- "Templo" with a capital names only the Tribunal Temple (DEC-0128). The
  Imperial Cult's own temples ("our many temples") are "templos".
- "Outlander" is "forastero" wherever the English says it (DEC-0065),
  in Cyrodiil and Skyrim too.

## Generic lines

About 2,200 Tamriel_Data topic and greeting lines, and nearly every Voice
line, have no speaker id. Any NPC who matches the filters can say one.

- A line with no id and no speaker-sex filter is said by men and women:
  it takes no gendered word about the speaker (DEC-0076). "Encantado de
  conocerte" becomes "Es un gusto conocerte"; "estoy seguro" becomes "no
  me cabe duda". Where the line sets the speaker's sex (the item's
  `speaker` or a sex filter), agree with it.
- Lines with no id whose filters are the same and pick their speakers (a
  race, class, faction, cell or Local variable) are one voice across
  topics (TOOL-0741): one English line among them is one Spanish line.
  The dry run fails a second wording.
- The same English across many filter sets (a lore text for each priest
  class, the same refusal for each guild) is one Spanish line (DEC-0056,
  DEC-0077). Write it once and copy it, punctuation included.
- A generic line keeps a plain, neutral voice. Give it no regional slang
  and no personality the English does not show. Where a filter gives it a
  race or class, follow that voice (see "Register and voices").
- "I'm not convinced yet" in a generic line is "Aún no me convence".
- `%Faction` in a line with no faction filter and no speaker id reads "la
  facción %Faction"; a faction filter or a speaker id makes it "del/de la
  %Faction" (DEC-0347).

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
  Many Tamriel_Data lines answer core's topics ("my trade",
  "Advancement", "little advice", "Background", "rules"): read core's
  lines of that topic (`just find`) and keep its recurring phrases.

Then:

- A link the line means must be carried, and declared in
  `links_new.link`: the new line starts with none. Build the sentence
  around the id. For a markup topic, mark the one word that carries the
  link, the first mention, in a form `markup` lists. A form it does not
  list needs a phrase-forms row in the layer's tables: write a listed
  form if the line reads as well, else write the form the line needs and
  say "tooling: phrase-forms <form> -> <id>" in `note`. The dry run fails
  that marker until the orchestrator adds the row, which goes in with the
  wave that first uses it (`phrase-forms` fails an unused row).
  Tamriel_Data has no phrase-forms table yet; its first row makes one.
  Two such forms are settled in Mainland: "our hetman" said of a woman is
  "@nuestra cacica#" (id "nuestro cacique"), and "retired" of a woman
  "@retirada#" (id "retirado").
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
  its quest offers (TOOL-0733). That English link is usually an
  accident: drop the marker and, in a spoken line, declare the
  `en-accident` row. If the line does mean that topic, keep the marker
  and give a `rationale` that names it (`@form#`) with the English
  evidence.
- A Spanish word that links a core topic the English does not ("guar" in
  "guardia") is reworded or declared. The dry run names it.
- The dry run prints a `batch: note` for a line whose English links a
  topic that has no Spanish id yet (TOOL-0718). Word the line so that the
  id can be carried later, put no marker, declare no row, and say
  "tooling: waits for <topic>" in `note`.

## Gender

- Dialogue to or about the player: choose wording that marks no gender
  where it is as natural as the marked one (DEC-0077, DEC-0265). Never pay
  for it with a calque, a limp line or a lost link. Never add a feminine
  to a line no filter splits.
- The split of the TR set's lines by player sex is deferred (STATUS.md,
  "Tamriel Rebuilt player-sex split"). It covers Tamriel_Data's lines as
  well as Tamriel Rebuilt's. Until it runs, where the Spanish
  must mark the player, write the masculine; the verifier's verdict is
  then "twin" (`docs/briefs/player-sex-verdict.md`), and the split pass
  gives her the feminine. This holds for a vocative that names the
  player by sex, rank or role: "sir" is "señor", "citizen" "ciudadano",
  "friend" "amigo", "Knight of the Imperial Dragon" the term's
  "Caballero del Dragón Imperial"; each is a twin.
- A filter on the player's sex decides who hears the line, not the
  English (DEC-0359): under `PcSex`, or `SameSex` with a known speaker
  sex, agree with the sex the filter lets through. "Something for the
  lady today?" under PcSex 1 speaks to a woman. Where the English
  contradicts its filter ("Out with it, woman!" under SameSex 1 from a
  man, 23808187261583816844), follow the filter, and take core's twin
  where it has one ("¡Suéltalo ya!"). Where `audience` says `female` or
  `male`, agree with it.
- "Welcome" is "Bienvenido" only where another word of the line already
  marks the player ("Bienvenido, forastero"); else "Te doy la
  bienvenida" (DEC-0077).
- %PCRace, %PCClass and %PCRank keep their printed form: no article or
  adjective may agree with the player across the tag, and no article
  stands before it (DEC-0393).
- Journals are masculine for the player (DEC-0388(7)), first person, past.
  A `T_Rules_*` entry states rules in the present, as its English does
  ("Como miembro de la Casa Indoril, debo vivir con fe..."), with no
  gender for the player where the wording allows.
- A Script item's message is no journal: the person and tense of its
  English (usually tú, present), with no gender for the player.
- The player's buttons speak for a player of either sex; their gender goes
  into the line's verdict. A literal is never judged as an item of its own.
- All journals of one quest share one title, and a title that marks no
  player sex beats one that does.

## Register and voices

Follow the voices core settled for a race, class or guild; run `just
find "<words>"` for core lines of the same kind. NPCs say tú to the player
(GUIDELINES "Variety"). A player who addresses a noble says tú and a bare
vocative ("¿No tienes orgullo, Alteza?").

- **Khajiit.** A named Khajiit names itself in the third person by its
  name (`%Name` or the name), as the English does, with a third-person
  verb and the speaker's sex; its bare "Khajiit" is the people, "los
  khajiitas". A generic Khajiit (a `T_Local_Khajiit` line, no id) that
  says "Khajiit" for itself is "Khajiita", capitalized, with no article
  and a third-person verb agreeing with the speaker's sex ("Khajiita no
  tiene tiempo para ti"; DEC-0571). A Khajiit that calls the player "it"
  uses neuter "eso" with masculine agreement ("¿Eso necesita pociones?";
  DEC-0573). Where the English slips into "I" or "we", the Spanish does
  too. A Khajiit breed is lower case and invariable in running text ("los
  cathay-raht", "un alfiq"; Tamriel Data's term `cathay.people`).
- **A Khajiit's "this one" for the player.** Where a Khajiit calls the
  player "this one", the Spanish says "este" and keeps the Khajiit's third
  person: "Welcome. This one will buy from us, yes?" is "Este nos
  comprará algo, ¿sí?" (Hello 144944242171184960, 204601609775881822,
  12932381082910801795 and lines like them). "este" marks the player, so
  the line's verdict is "twin" and the deferred split gives her "esta".
  Never "esta persona" or a plain tú.
- **Broken English as a race's speech.** Where an Argonian or Khajiit
  merchant speaks in clipped grammar ("Knowledge you need? I have for
  right price.", Hello 18456189891585320581), the Spanish stays lightly
  broken: odd word order or a dropped article, always clear. That line is
  "¿Conocimiento necesitas? Yo tengo, por precio justo." Invent no dialect
  and never smooth it into correct Spanish. Keep one wording per English
  line.
- **In-world tongues** (Ta'agra, Daedric, Ashlander words the English
  leaves untranslated) stay letter for letter (DEC-0012), their own
  punctuation too: no "¡" a Ta'agra line does not have. If the whole line
  is such a tongue, `es_new` is `en` letter for letter, save the markers
  of the links it owes, and `note` starts "keeps: in-world language".
- **Dunmer** say "sera", "serjo", "muthsera" in lower case. "serjo"
  takes no article before a name ("con serjo Athyn Sarethi"). Publicans
  are curt or courteous as each English line is.
- **Guards and Legion soldiers** are brief and plain. Commoners are
  simple and spoken; a mocking or threatening speaker is lively, never
  archaic.
- **Scamps** call the player "mortalillo" for "manling" and "mankin",
  shouted as the English shouts ("MORTALillo"); it marks no player sex.
  The creature is "bribón".
- **"outlander"** is "forastero" (DEC-0065); the vocative "stranger" takes
  DEC-0065's palette; the vocative "outsider" is "fuereño". Gold sums
  follow DEC-0060.
- Tag questions open only the tag (DEC-0049): "Hace frío, ¿no?".
- An unpaired " -- " takes the colon, semicolon or comma the sense needs;
  "..." only where speech breaks off (DEC-0375).
- Bracketed stage directions keep the brackets and third person.
- A bracketed player action tag in a button takes the imperative, as
  core's "[Miente]": "[Paga 400 septims.]", "[Ofrécele una pizca]".
- A typo or slip in the English (a misspelt name, "excelent") is written
  right in Spanish (DEC-0058); say so in `note`.
- A stammer or hesitation ("H- Hi", "I- I guess") keeps its shape in
  Spanish letters.
- One character with two NPC records is one speaker for wording.

## Voice lines

Hello, Idle, Attack, Hit, Flee, Thief and Intruder lines are subtitles
of the English mod's sound files, and a Spanish clip will be made from
the text. They follow DIGEST "Voice".

- Keep them short and spoken: one Spanish sentence for each English one,
  no longer than the English needs (DEC-0135). A bark is what someone
  says in a shop doorway or a fight, not a written sentence.
- No links and no markers.
- Greetings keep their register: "Hello" "Hola", "Greetings" "Saludos",
  "Hail" "Salve" (DEC-0520).
- A cry is a short Spanish interjection, else a bracket ("[Gime]"), one
  form per English description (DEC-0572): "Grunt." is "¡Ungh!". An
  English interjection takes a Spanish form (DEC-0331).
- A family (the same English for many races and classes) is one Spanish
  line in every record (DEC-0077, DEC-0455); only the speaker's sex, where
  a filter sets it, or the player's sex, where a filter fixes it, may
  change a word. Take core's twin where `twins` shows one.
- Vocatives stay neutral where a neutral word is as natural, and follow
  "Gender" where none is: "friend" is "amigo", "sir" "señor", "citizen"
  "ciudadano", each a twin verdict. A pair split by the English filter
  ("good sir" / "madame", "the gentleman" / "the lady") follows its
  filter.
- The speaker's sex: most Voice lines carry a sex filter; agree with it.
  A line with none takes no gendered word about the speaker (DEC-0076).

## Greetings

A greeting (Greeting 0 to 9) is the first line of a talk: short, in the
speaker's voice, and often filtered by race, faction, rank, crime,
disease or disposition; read the filters before you write. Greetings
carry links and markers as topic lines do. Many are vanilla greetings
given to Tamriel_Data's factions and classes: take core's twin. A
family that differs only in its faction or place reads alike outside
that name ("Your troubles with the law are none of my business..." for
each guild and House). Persuasion topics ("Admire Success", "Bribe
Fail", "Service Refusal") answer the player's attempt or request, as
core's do.

## Kinds of unit

**Quest groups.** The journal entries and quest names come first in a
unit, then its lines block by block. Read a quest's entries before its
lines: they tell you who is who and what happens. The quest name follows
DIGEST "Journal" (an English gerund or imperative becomes an infinitive;
sentence case, names aside; "Hortator" is "Adalid", DEC-0133). A quest
with several journals shares one title. Factions' B7 quests repeat core's
("Telvanni Hortator" is core's "Adalid Telvanni"), and many of their
lines repeat core's B7 lines: take core's Spanish. A bounty quest title
reads "Recompensa por X".

**Topic units.** Lines no quest claims, grouped by their topic: "latest
rumors" ("últimos rumores"), "Background", "my trade", a person's or a
place's name, Tamriel_Data's banking and stock topics. Each line is
usually a different speaker's: write each in its speaker's voice, and
keep the topic's recurring phrases alike across speakers where the
English repeats them. Read core's lines of the same topic (`just find`)
for its settled phrases.

## Lines that must agree across chunks

A chunk's writer cannot see another's, and `twins` shows core's lines only
(the `twins` gate later holds copies, and buttons against core's, to one
text). `just run finish`'s dry run holds each chunk's copies against the
other chunks' and the layer's (TOOL-0733, TOOL-0735, TOOL-0741); a
chunk's own dry run sees only the layer's. Use these, unless the line's
own sense forbids it, and then say so in `note`:

| English | Spanish | Source |
|---|---|---|
| Yes / No; Yes. / No. | Sí / No; Sí. / No. | DEC-0454: a period only where the English has one |
| Continue | Continúa. | core's button; DEC-0454: identical English buttons share one text |
| Not yet. | Aún no. | core's button |
| Okay. | Está bien. | core's button |
| I'm not interested. | No me interesa. | core's button |
| Nevermind. | Olvídalo. | DEC-0339: "No me interesa." where its quest uses it |
| No thanks. | No, gracias. | one button, one text (DEC-0454) |
| I'm not convinced yet. | Aún no me convence. | owner, C17, for a generic line |
| Alright. I'll take the room. | Está bien. Me quedo con la habitación. | core's "habitación" |
| The bed is yours. | La cama es tuya. | core |
| Enjoy your stay. | Que disfrutes tu estancia. | core |
| in the wild | en plena naturaleza | RUN-A439 ("en estado salvaje" reads as savagery) |
| Knock yourself out. | Adelante. | RUN-A439, not the dismissive "Allá tú" |

Words that must agree across chunks:

- "ratcatcher" is "cazarratas", invariable in the plural (Tamriel_Data's
  term `ratcatcher.class`), lower case in prose. "vermin" is "alimañas".
- Trades: an apothecary is "apotecario" ("apotecaria" for a woman), a
  clothier "ropero", a lighthouse keeper "farero", a hired retainer
  "servidor" (DEC-0071). A Mages Guild hall is "sede", and so is a
  Fighters Guild guildhall ("sede del Gremio").
- A rank before a name is lower case ("el príncipe S'Khar-ra"); "his
  highness" of a third person is "Su Alteza", the fixed formula
  (GUIDELINES "Names"). "emperador" is lower case in prose; Talos's
  byname "Emperador Eterno" keeps it.
- Lower case in prose: ranks, districts ("@distrito de Telvannis#"), a
  river mid-sentence ("@río Thirr#"), a March council ("@consejo#"),
  "guerra(s) entre Casas" (DEC-0742), "los daedra", "ashlanders" and the
  Breton groups ("boullard"). Capitals kept: the house adjective ("mago
  Telvanni"), Ashlander and Dunmer clan names ("Urshilaku", "Shinathi"),
  the Grand Council, a named House council ("Consejo", DEC-0030), and
  "@Bendición de Mephala#".
- Articles: "the Indoril X" keeps its article where the English has it;
  "la Israg Tong", "la Morag Tong" (feminine), "la Puerta Espiritual".
- Names and phrases from Mainland a line here may repeat: "Whet-Fang" is
  "los Afilacolmillos"; "Knights Questing" "los Caballeros de la
  Búsqueda"; "magelords" "lord-magos"; "Armun Wastes" "yermos de Armun";
  "West Reach" "el Confín Occidental"; "Valley of Storms Charter"
  "Cédula del Valle de las Tormentas"; the Akaviri Potentate as an era
  "el Potentado akaviriano" (DEC-0046); Hlan Oek's districts "Barrio
  Alto" and "Barrio del Río"; "the Elder Sister" and "the Little Sister"
  "Hermana Mayor" and "Hermana Menor"; the Triune "el Trino" and its
  adjective "trino/trina" (term `triune.lore`); the compass point
  "noreste" (DEC-0060).
- The East Empire Company: its "factories" are "factorías"; a woman
  Factor is "factora" (term `factor.title`).
- Morag Tong: "marked for death" is "marcado para morir"; a writ killing
  is an execution (DEC-0189). A writ journal reads "Di muerte a @X#
  según la doctrina tradicional y honorable de la Morag Tong.", and a
  writ line "Debes informar de este mandato a los maestros de ...".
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
"keeps:", "tooling:" or "open:" where those words apply.

## What the verifier checks

- Each item against the sidecar: the right speaker, sex, stage and button.
- A line with no speaker id and no sex filter genders no speaker; one
  filter set's lines say one English line one way.
- No place, Dunmer word or Temple the English does not have, in a line no
  filter places.
- A Voice line is short and spoken, a family one line, a core twin taken.
- Each `links.english` topic is carried and declared, or has a row whose
  note gives this line's evidence; each markup topic is carried by a
  marker in a listed form, in a line that may carry one; each journal
  entry marks the first mention of a markup topic it means; no accident
  was bent into the prose; no marker sits in a Voice line, quest name or
  literal.
- No calque, no usted, no gender the English, the filters and the
  audience do not give; the place and person names are the tables' own.
- A choice, its answer and its literals read as one exchange.
- The table's lines read as the table says.
- The player-sex verdict goes on the line's `text` item and covers its
  literals' Spanish (the prompt's `script_text` item is, on a mod layer,
  the line's `script_text:literal` items). A masculine word that names
  the player is a twin.

## Running the pass (orchestrator)

1. The waves are `just run prepare c18-dlg-<layer>-wNN 1 999 --layer
   <layer> --chunk 40 --unit <id> ...`, each a run of whole units, writer
   opus (DEC-0051), verifier opus, half-waves as C17's. Factions' units
   make one small wave of their own: its layer differs. Keep a Voice or
   greeting topic's units in as few waves as the plan allows, so its
   families meet in one dry run.
2. Launch each wave as its own workflow run: `just run finish` reads
   tokens by journal (TOOL-0702), and a shared journal would charge each
   wave for the other.
3. Fable reviews each wave's verified files before `just run finish
   --apply`; the owner decides the disputes and Fable's findings.
4. `just run finish` then each wave in turn (docs/DEVELOPMENT.md#a-batch-run),
   one commit per wave, each ending in its `RUN-A###` token. A wave
   whose run took all its chunks proves its units finished (TOOL-0716).
5. Tamriel_Data has no player-sex table yet (TOOL-0738 rejected one
   while its lines were English): its first wave's finish writes it, as
   TOOL-0738 sets up; confirm it does. The deferred split covers that
   table's twin rows too. Tamriel Rebuilt's Voice lines that play Tamriel_Data's text then
   take its verdicts, so run `just check-quick tamriel-rebuilt` after
   each Tamriel_Data wave.
