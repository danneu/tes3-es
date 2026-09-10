# Brief: book titles (pass 7, 2026-09-10)

ROADMAP pass 7 "Flavor and whimsy", item "Book titles". This brief covers
the `name` field of every Book record: lore books, skill books, scrolls,
notes, letters, ledgers, deeds and writs (635 rows). Read GUIDELINES.md
"Names", "No calques" and "Context before interpretation" first, then
DECISIONS 25 (31 characters: abbreviate, never re-word), 26 and 30
(sentence case), 33 (coinages), 38 (other translations are informative
only), 44 and 47(8) (a title cited in prose follows the name field
verbatim), 148(1) and (4) (the month names; an abbreviated name is expanded
in the title line inside the text), 152 (spell names: real word for real
word, coinage for coinage, one family one pattern) and 156 (items).

## The set

`tmp/pass7/books.tsv`: id, en, es, sorted by English so that series
("The Wolf Queen, Book I..VIII", the 36 sermons, the 21 Black/Grey/Red
scrolls) and twins (same English on several ids) sit together. Four
kinds of row:

- **Lore and skill books** (`bk_*`, `bookskill_*`): a real title. Read
  the book before deciding any title whose sense the title alone does not
  settle: `just en Book <id>` prints the English text, `just ctx Book
  <id>` the English and the Spanish with every line that cites the title.
  "Withershins", "Grasping Fortune", "Hanin's Wake", "Chance's Folly",
  "Realizations of Acrobacy", "A Less Rude Song", "Boethiah's Pillow
  Book", "The Rear Guard", "Tamrielic Lore", "Confessions of a
  Skooma-Eater", "On Oblivion" are titles whose current Spanish looks
  like a guess; check every one of that kind against the text.
- **Scrolls** (`sc_*` with "Scroll of"): the scroll carries a spell name.
  `tmp/pass7/scroll-spells.tsv` lists the 23 whose enchantment exists as
  a Spell record with the Spanish DECISIONS 152 settled; those follow the
  spell exactly ("Pergamino de sapo saltarín de Tinur", "Pergamino de
  cazahechizos de Tranasa"). The rest are rendered by the 152 rules: a
  real English word gets the real Spanish word (Windwalker, Mageweal,
  Heartwise, Leaguestep, Oathfast, Windform, Manarape, Soulrot,
  Spellmire, Spelltwist, Gem-Feeder, Beast Finder are coinages and get
  Spanish coinages on the model of "Cazahechizos", "Rompehechizos",
  "tragafuegos"); `just term <word>` shows what 152 chose for the same
  English word elsewhere (Flamebane, Frostguard, Sty, Panacea, Domination,
  Barrier, Despair...). The effect is in the record (`just ctx`).
- **Notes, letters, orders, ledgers, deeds** (`bk_note*`, `bk_letter*`,
  `writ_*`, ledgers, deeds, reports): descriptive titles. One pattern per
  kind: "Note from X" is "Nota de X", "Note to X" is "Nota para X",
  "Letter from/to" is "Carta de/para", "X's Journal" is "Diario de X",
  "Ledger" is "Libro de cuentas de X", "Land Deed" is one shape, "Writ of
  Execution" one shape ("Honorable Writ" and "Royal Writ" are the same
  document type; today one says "escrito" and the other "mandato").
- **Series**: one shape per series, and one convention across series: the
  title, a comma, then the numbering word in lower case as the English has
  it: "Chapter 1" is "cap. 1", "Volume 1"/"Volume II" is "volumen 1"/
  "volumen II", "v I" is "vol. I", "Part 1" is "parte 1", "Book I" is
  "libro I", "Sermon 1" is "sermón 1". Roman or arabic follows the
  English row. Today the 36 sermons have a comma on 1-9 and none on
  10-36; the Brief History volumes and the Corpse Preparation volumes use
  "v 1", "v. I", "tomo I" and no separator. The English number is the
  English number (do not "fix" "The Black Arrow, Volume 1" vs "Volume II").

## Rules

1. **Faithful sense.** The title says what the English title says, in
   the sense the book gives it. "On Oblivion" is about the plane
   Oblivion, not unconsciousness; "Legions of the Dead" are the dead, not
   death; "The Dragon Break Re-Examined" keeps its "Re-Examined".
   A title the English truncates with "..." stays truncated with "...".
2. **Register and whimsy.** A plain title stays plain. A pun, a joke or an
   archaism ("Withershins", "The Lusty Argonian Maid", "N'Gasta! Kvata!
   Kvakis!", "Capn's Guide to the Fishy Stick", "Boethiah's Pillow Book",
   "Private Notes -- DO NOT READ") gets Spanish of the same register.
   An invented word (Chimarvamidium, Feyfolken, Sithis, Palla, Ordo
   Legionis) stays. A person's or place's name follows the Npc/Cell record
   (`rg -i "<name>" tmp/aligned.tsv`): pass 155 renamed epithets and
   bynames ("Aevar Piedracantor", "Graff el blanco").
3. **No calques.** "Una hipotética traición", "Números acrobáticos" for
   a title that is not about circus numbers, "Sovngarde, una
   reexaminación" (not a Spanish word), "El retaguardia" (wrong gender
   for a soldier of the rearguard). Spanish word order for a Spanish
   title: "Diario del capitán del barco volador", not "Diario: capitán
   barco volador" unless 31 characters force it.
4. **31 characters.** The name field shows 31 characters. Rungs, in
   order: the full Spanish; drop the article; replace "Pergamino de X"
   with "Pergamino: X"; abbreviate a numbering word ("vol.", "cap.");
   abbreviate one word with a period ("Perg.", "Prínc.", "hist."). Never
   "d" for "de", never "Per.", never a mangled spell name. A family
   (the Black/Grey/Red rung, the nine Barriers, the two Interventions)
   takes the shape its longest member needs, so all members look alike.
   Note the full title in `note` when the name is abbreviated: the title
   line inside the book text carries the full form (DECISIONS 148(4)).
5. **Casing.** Sentence case: capital on the first word and on proper
   names only ("La reina loba, libro I", "Breve historia del Imperio,
   vol. 1"). Month names, Grandes Casas, Templo, Imperio, Tribunal keep
   their capitals as decided names; "dwemer", "daedra", "dunmer" and
   the other race words are lower case. Shouted titles keep their
   shouting ("¡¡¡AVISO!!!").
6. **Twins.** Same English, same Spanish, unless the texts differ in a
   way the title must show (say so in `note`).
7. **Terms.** Each changed title becomes a `.book` term; a Spanish title
   may not collide with another record's name. A title pinned by a
   `.legacy` term ("Honorable Writ of Execution", "The Horror of Castle
   Xyr") can still be proposed: set `family` to "legacy" and it is held
   for the owner instead of applied.
8. **Keep is a decision.** A row whose Spanish is right stays, with
   `es_new` equal to `es`. Do not change a good title for taste; do
   change every wrong sense, calque, mixed pattern and casing slip.

## Output

One JSON file `tmp/pass7/books-slice-<n>.json`: a list with one object
per row of the slice, in the slice's order, fields `id`, `type` ("Book"),
`en`, `es` (verbatim from the slice), `es_new`, `family` (a short label
shared by rows that follow one pattern: "sermon", "wolf-queen",
"scroll-black-grey-red", "note-from", "legacy", or "" for a one-off) and
`note` (one line: the evidence that settled the sense, the full title
when abbreviated, or the reason a row is flagged for the owner; empty
when nothing needs saying). Do not edit `src/`, `terms/` or any tracked
file; do not run git.
