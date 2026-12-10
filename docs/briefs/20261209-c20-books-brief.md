# Tamriel Rebuilt books: brief (2026-12-09)

plan/261126-1044/C20: the book texts of the TR set, each translated
whole. A unit is one `Book` record's `text`, scroll or book, and a
chunk holds whole books, never part of one. It covers:

- the `tamriel-data` layer (Tamriel_Data.esm): its books, scrolls,
  newspapers, ledgers and notes;
- the `tamriel-rebuilt` layer (TR_Mainland.esm): its quest notes,
  letters, scrolls and books.

`python3 -m tools.mods.strings list --layer <layer> --kinds book --counts`
counts what is left; Factions has none (its four books are core's,
reviewed in C16). The books' names were settled in C14 and are not part
of this pass.
Every item is new: `es` is empty, and you write the whole Spanish text.

Read `docs/GUIDELINES.md` first, "No calques", "Variety" and the book
markup rules before the rest. Then read the "Register", "Names" and
"Books" sections of `docs/DIGEST.md`, and these sections of
`docs/briefs/20260924-books-brief-combined.md`: "Genres and their
register", "Address between characters (DEC-0042)", "Titles, headings and
citations", "Calendar and dates", "Terms, names and epithets",
"Punctuation reminders specific to books" and Part 1 of the addendum, up
to "Series set by run B03". Read the B03 to B17 series lists only when a
book of yours quotes or continues a core book. Part 2 and Part 3 are core's
queue: skip them. Where those texts and the digest differ, the digest
wins (numbers: DEC-0217, not "10.000"). This brief adds what a mod
layer's book needs.

## How to use an item

- **`en`** is the whole English text, markup included. Read all of it
  before you write a word: register, address and terms are decided for
  the record as a whole.
- **`es`** is empty. `es_new` is the whole Spanish text.
- **`twins`** lists core's records whose English has the same words,
  then the TR set's books of this English that already show Spanish,
  each with its `layer` (TOOL-0758). A TD book that copies a vanilla book
  (the HR, PC and SHOTN copies of the skill books, "The Arcturian
  Heresy") takes core's Spanish as it is, markup and line breaks adjusted
  to this record's English. Change only what this English changes, and
  say so in `note`. A TR-set twin is the same English text: take its
  Spanish byte for byte, as "Copies" below says.
- **`context.source`** is the mod's record without its text:
  `data.book_type` (`Book` or `Scroll`), `data.skill` (a skill book),
  `data.enchantment` and `script` (a spell scroll, or a book that starts
  something when read). It holds no name.
- **`context.name`** is the book's title: `en`, the mod's English name,
  and `es`, the Spanish the build shows for it, from the layer's own
  entry, a `names` row or core's (TOOL-0756). An empty `es` means the
  title has no Spanish yet: say "name:" in `note` and follow the English
  heading.
- **`meta.copies`** lists the other records whose text is this English,
  and `context.copies` gives each one's id, title and note (TOOL-0757).
  One item stands for all of them: see "Copies".
- **`term_reasons`** match a word, not a sense. A term of another sense
  does not bind: write what the book means, and say "term: <id>, another
  sense" in `note`.
- **`protect` is empty** and a book carries no `links`. The engine
  parses no topic in a book: no `@form#` marker, no link row.

## Markup

The dry run's `markup` check counts each kind of tag against the English.

- Keep every `<DIV ALIGN=...>`, `<FONT ...>`, `</FONT>`, `<BR>`, `<P>`
  and `<IMG SRC=...>`, in the English's count and order, and every `\r\n`.
  Move only words.
- `<IMG SRC=...>` stays byte for byte: newspaper mastheads
  (`TR\TR_bellman_512_256.dds`, `PC\pc_abmonitor.dds`), seals, maps and
  the Skyrim scroll art. English words inside an image stay (OOS5).
- A text with no words, only tags and images, gets `es_new` equal to
  `en`, with `note` "keeps: markup only". Many of TD's enchanted
  scrolls (`T_EnSc_*`) are such.
- `FACE="Daedric"` text is an incantation in the Daedric font: capitals,
  as core's ("¡AY DE TI!", DEC-0049). `FACE="Magic Cards"` is the plain
  book font.
- `FONT COLOR` spans keep their words inside them: translate the span,
  do not move words across its tags.

## Title page, headings and bylines

- The title line repeats the book's Spanish name (`context.name.es`) verbatim, in sentence
  case, unless the English heading is a different title (DEC-0294): "The
  Weight of Guilt" is named "El peso de la culpa", and its heading "Weight
  of Guilt" is the same title, so the line reads "El peso de la culpa".
  Where the English heading is fuller or different, keep its own words
  and say so in `note`.
- Bylines and datelines keep their shape: "By X" is "por X".
- Interior headings, parts and chapters take sentence case (DEC-0044).
  ALL-CAPS lines stay ALL CAPS: newspaper headlines ("NAVY PATROL
  ATTACKED, CAPTAIN KILLED" is "ATACAN UNA PATRULLA DE LA ARMADA Y MATAN
  A SU CAPITÁN"), signs, Daedric text.
- A volume line follows the series' name rows: "King Edward, Part II" is
  named "El rey Edward, parte II", so every volume says "parte".
- A cited book takes that book's name verbatim: core's Book name, or the
  `Book` row of the TR set's `names.tsv`.

## Scroll and book

`data.book_type` says which the game shows. A scroll is one page; a book
turns pages. The genre, not the type, sets the register:

- **Notes, orders, letters, lists and receipts**, most of Mainland's
  items: short and plain, in the writer's voice. A letter opens with a
  colon ("Estimado Varo:") and closes with a comma ("Atentamente,"). One
  writer repeats one formula (DEC-0302).
- **Spell and enchanted scrolls**: the incantation only, in capitals
  where it is Daedric font. Take core's twin where `twins` shows one.
- **Newspapers** (TD's `T_News_*`: the Bellman, the Abecean Monitor, the
  Echo): headline in capitals, then plain news prose. A ship keeps its
  prefix and its name by DEC-0674 ("TEM Brinerunner").
- **Ledgers, census and burial records, accounts** (`T_BkGen*`): item
  lines are no headings; names take their records' Spanish, the rest is
  sentence case (DEC-0188).
- **Histories, treatises, guides, novels, verse, sermons**: as the
  combined brief's "Genres and their register".

## A shared master

Tamriel_Data is the master of Tamriel Rebuilt and of mods set in
Cyrodiil, Skyrim and Hammerfell. Its books are translated whether or not
the TR set places them (DEC-0743): Project Cyrodiil's (`PC`), Skyrim:
Home of the Nords' (`SHOTN`, `Sky`) and Hammerfell's (`HR`) copies too.
Their `unseen:` placeholders (`<Placeholder>`) are not in the selection
(DEC-0662).

- Add no place. A Cyrodiil broadsheet gets no Morrowind word, no Dunmer
  vocative and no Temple the English does not have.
- "Templo" with a capital names only the Tribunal Temple (DEC-0128).
- Write each province's names by the tables: a Cyrodiil town's row in
  `layers/tamriel-data/tables/cell-names.tsv`, a person's in `names.tsv`.

## Copies

Identical English gives identical Spanish across books (DIGEST "Books",
DEC-0143). TD repeats many books: a closed and an open copy (`T_X` and
`T_XOpen`, `_o`, `_c`), and one book under each province's id
(`T_Bk_FoolsEbonyHR_V6`, `T_Bk_FoolsEbonyTR_V6`). Mainland repeats a few
of TD's ("Guar Herder's Art", "The Seasons"), and TD's generic notebooks,
ledgers and blank pages repeat each other.

- **One item per English text.** The extract gives a layer's books of one
  English text one item; the other records are in `meta.copies`, and the
  apply writes your one `es_new` to every record listed (TOOL-0757).
  Write it once; do not copy it anywhere by hand.
- **One text, one Spanish.** Where `context.copies` shows a copy whose
  title differs, the text still serves all of them: a heading that is
  the title follows the first record's `context.name`; name the other
  titles in `note`.
- **A copy in an earlier run or another layer** shows in `twins` with its
  `layer`: take its Spanish byte for byte. The dry run's copy gate and
  the `twins` check fail two Spanish texts of one English (TOOL-0758).
- **A deliberate difference** (a copy whose words must differ, say for a
  province the English names) is not yours to make inside the item: say
  "open: copy differs, <id>" and why in `note`. The orchestrator gives
  that record its own text and a `book` row in the layer's
  `keep/twins-keep.tsv` (who `any`; `docs/checks.md` gives the columns).
- A book that quotes another, or a dialogue line it repeats, takes that
  text's Spanish (DIGEST "Books").

## Series

A series' volumes sit next to each other, but a chunk may end inside
one. Before writing a later volume, read the earlier ones' Spanish in
the layer's store (`layers/<layer>/plugins/Book.json`) or in the chunk.
A name, a term, an epithet and each pair's form of address stay as the
first volume set them.

## Long books

A book is never cut: one item holds it whole, and one writer writes all
of it. The longest run to about 6,700 English words, and a chunk may
hold several.

- Read the whole English first. List the names, terms, forms of address
  and the narrator's sex before writing.
- Write the Spanish section by section into a Python script under
  `tmp/` (a list of strings, a few thousand words per edit), then join
  and dump the output once. Never write a whole long book in one tool
  call, and never summarize, skip or shorten a passage to save room.
- Before you finish, check each long book: the tag counts and `\r\n`
  match the English, the last sentence translates the English's last
  sentence, and the Spanish runs about 1.05 to 1.2 times the English
  length. A text much shorter has lost content.
- If a chunk is too long to finish, finish the books you can whole and
  say which you left in your report. Never return part of a book.

## Gender and address

- A book cannot split by player sex. A book that speaks to the player
  says tú and marks no gender where unmarked wording is as natural
  (DEC-0265, DEC-0388); where it cannot, the masculine, and say so in
  `note`.
- A first-person writer whose English gives a sex agrees with it. One
  whose sex the English does not give takes no gendered word about
  themself (DEC-0306).
- Characters address each other by their relationship, one form per
  ordered pair per book (DEC-0042). Vos and vosotros only where the
  English marks an archaic or sacred voice, one person per record
  (DEC-0039, DEC-0158).
- A Khajiit who writes of itself in the third person keeps it, as in
  C18 (DEC-0571).

## Terms and names

`just term <word> --layer <layer>` gives the settled rendering through
the layer's ancestry; Tamriel Data's and Tamriel Rebuilt's terms bind
as core's do, and `lint` holds the text to them. Terms books often meet:

- Peoples, lower case: "ayleid", "nédico", "atmorano", "alessiano",
  "nibenés", "padomaico", "aurorano", "ribereño" (Riverfolk), "elfo
  marino" (Sea Elf), "ynesai", "kvetchi"; Khajiit breeds "cathay",
  "suthay", "keptu", "quey", invariable.
- Lore: "welkynd", "varla" and "loria" stones, "Malahk", "Baalvayn",
  "Imperator", "Nacido de Dragón", "de Sithis", "de Julianos", "Trino"
  (the Triune, "trino/trina" as adjective), "Emperador Cero" (TD's
  proper-nouns row), "zelote" only for the Zealots of Sheogorath.
- Places and bodies: "Eldenroot", "Cruce de Brina" (it must appear in
  `T_News_AbMonitor_10`, `T_News_AbMonitor_13` and
  `T_Sc_GuideToAnvilPC`), "tierra firme" (the mainland), "Vieja
  Ebonheart", "Casa de la Medida" (Narsis's Measurehall), "Coliseo" for an
  arena, "Ermita de <dios>" (wayshrine), "Paso de <X>", "Marca de las
  <X>", "caravasar", "Armada" (the Navy), "Coronas", "Compañeros",
  "Clan del Oso", "Circuito <color>", "Parlamento de los Bichos",
  "Guardia del Cañón", "Guardia del Río", "Caballeros de la Búsqueda",
  "los Afilacolmillos", "Legión de Reman", "CRH" (the Ra-Habi Company).
- Titles and offices, lower case in prose: "factor" ("factora"),
  "castellano", "gran Hlaalu", "archimaga" for Narsis's Ysadora (her
  headline in TD), "cacica" for a hetwoman.
- The C14 rank and object rows (`names.tsv`) name every item, NPC and
  faction rank a book cites; a rank in prose is lower case (DEC-0046).

Names from C15 to C18 a book may repeat: "Hermana Mayor" and "Hermana
Menor" (TR proper-nouns rows), "Mordisquitos" (Nibbles), "Mataballenas"
(Rifskald Whalebane), "Doncella Atrevida" (Brazen Maiden), "Cuchillas
Vyper" (Vyper Blades), "el Salón Palma-lo" (the Hackle-Lounge),
"Ashlands de Armun", "el Confín Occidental", "Cédula del Valle de las
Tormentas", "el Potentado akaviriano", "lord-magos", "factorías" (the
East Empire Company's factories). The notes titled "WARNING!" are
"¡AVISO!", so `TR_i3-280_sc_WarningNote` and `TR_m4_UshuKurNote` say
"aviso" in their bodies.

Places: the cell-names table of the layer that adds the cell (Mainland's
`layers/tamriel-rebuilt/tables/cell-names.tsv`, TD's or core's), in prose
order and contraction (DEC-0014, DEC-0697). People and things: the
`names.tsv` of their layer. A name no row or term has is a "name:" note.

Words C17 and C18 settled that books share: "forastero" for outlander
(DEC-0065), "fuereño" for an outsider addressed, "cazarratas"
(ratcatcher), "alimañas" (vermin), "apotecario", "ropero", "servidor"
(retainer, DEC-0071), "sede" for a guild hall, "guerra(s) entre Casas"
(DEC-0742), "la Morag Tong" (feminine) and a writ killing as an
execution (DEC-0189), "marcado para morir", Dunmer "sera", "serjo",
"muthsera" lower case mid-sentence (DEC-0299), gold sums by DEC-0060,
in-world tongues letter for letter (DEC-0012), and an English slip or
misspelt name written right with a note (DEC-0058).

## Output

As the prompt says, with `meta` copied unchanged. `rationale` only where
a departure needs a stored note. Open `note` with "name:", "term:",
"keeps:" or "open:" where those words apply. Never write the
layer's plugins.

## What the verifier checks

- The whole English is in the Spanish: no passage dropped, summarized or
  added; the last sentence is there; the length ratio is plausible.
- Tags, `\r\n` and image paths as the English; a markup-only text equal
  to `en`.
- The title line against the book's name; headings in sentence case;
  ALL-CAPS lines in capitals.
- Names, places and terms as the tables and `just term`; a core twin's
  Spanish taken; a TR-set twin's Spanish byte for byte.
- One register and one form per ordered pair; no gender the English does
  not give; tú and unmarked wording for the player.
- No calque, no peninsular word, no place the English does not have.

## Running the pass (orchestrator)

1. Each run: `just run prepare <run> 1 999 --layer <layer> --kinds book
   --chunk 100 --words 11000 --brief <this file> --what "books"`, writer
   opus (DEC-0051), verifier opus. `--words` cuts a chunk at about 11,000
   English words and never inside a book (TOOL-0755). Prepare refuses a
   brief git does not track: commit this brief first.
2. The owner's order, by `--ids FILE` (TOOL-0759):
   - `c20-books-td-used`: the ~815 TD books that Mainland or Factions
     reference, first. `tmp/c20/td-used-by-tr.txt` lists them, but
     each id sits in double quotes and repeats once per reference
     (13,895 lines, 819 ids), and `--ids` reads a line as the id: write
     an unquoted, deduplicated copy first (`tr -d '"'` then `sort -u`).
   - `c20-books-tamriel-rebuilt`: Mainland's books, after the first TD
     run is applied, so its copies of TD's texts show their Spanish in
     `twins`.
   - `c20-books-td-rest`: the ~550 TD books only other projects use,
     last: TD's book ids from `python3 -m tools.mods.strings list --layer
     tamriel-data --kinds book`, less the first list.
3. Launch the first TD run in waves of about 40 chunks, each wave its own
   workflow run: `just run finish` reads tokens by journal (TOOL-0702).
   Launch the other runs the same way.
4. An Opus reviewer reads the verified files (owner, 2026-12-09: Opus
   suffices; Codex may sample for a second opinion); the owner decides the disputes and
   each "open: copy differs" note.
5. `just run finish` then each run (docs/DEVELOPMENT.md#a-batch-run), in
   the order above, one commit per run, each ending in its `RUN-A###`
   token. Add a `book` twins-keep row for each copy the owner let
   differ in the same commit.
