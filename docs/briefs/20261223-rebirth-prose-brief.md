# Morrowind Rebirth prose: brief (2026-12-23)

The prose of the `rebirth` layer (Morrowind Rebirth 7.2): dialogue, journal
entries, script and Choice literals, then books, effect descriptions and
settings. The names pass comes first (its brief is
`docs/briefs/20261222-rebirth-names-brief.md`); prose cites its rows.

Read `docs/GUIDELINES.md` first ("No calques", "Variety", "Context before
interpretation"), then the sections of `docs/DIGEST.md` that fit the item:
"Register", "Names", "Topics and links", "Dialogue", "Voice", "Journal",
"Books". Then read, for the item's kind:

- a `new` line, entry or literal: `docs/briefs/20261208-c18-dialogue-brief.md`,
  "How to use an item" to "Output". Its Tamriel_Data parts ("A shared
  master", the Mainland names) do not apply; its voices, gender rules, links
  and shared phrases do;
- a `changed` one: "What to write" of `docs/briefs/20261024-pfp-p5-brief.md`;
- a book: `docs/briefs/20260924-books-brief-combined.md`.

Where they differ from the digest, the digest wins. This brief adds only what
is Rebirth's own.

## A topic id

An item of kind `topics` names one of Rebirth's new topics. It follows
`docs/briefs/20261201-c17-topic-ids-brief.md` whole, with these changes:

- The rows go to `layers/rebirth/topics.tsv`; read `--layer rebirth` and
  `layers/rebirth/tables/names.tsv` wherever it names Mainland's.
- A topic that names a cell, person or thing with a row or a term takes that
  name, with no leading article. Here such topics do reach a chunk.
- Nothing waits for the owner tonight: answer every item, and still open
  `note` with "owner:" where that brief asks for it.

## The setting

Rebirth is set in vanilla's Morrowind: Vvardenfell, Mournhold and Solstheim.
It adds shops, taverns, tombs, houses for sale, bounties, guards and
commoners to vanilla's towns, and rebalances the rest. Its new speakers are
ordinary Morrowind people: write them in the voices core gives their race,
class and faction. A Rebirth player loads no Tamriel layer, no Patch for
Purists layer and no Expansion Delay layer. Their Spanish is precedent, never
a name or topic the line may count on.

## A changed text

1. `meta.core_en` is vanilla's English and `meta.core_es` core's Spanish.
   Compare the two English texts word by word. Keep core's Spanish wherever
   Rebirth kept vanilla's English, and change only what Rebirth changed.
2. Many changes only mend vanilla's English: a typo, a comma, "it's" for
   "its". Core's Spanish usually reads right already: return it as it is.
   Do not polish core's prose here.
3. A changed number, price, direction, place or person is the point of the
   change: check that the Spanish carries it. Directions follow Rebirth's
   new towns, not vanilla's.
4. A line core splits by the player's sex comes as two halves. Both get the
   change, each in its own forms.
5. The English is often careless. Translate what the line means, by its
   record, and name the slip in `note` (DEC-0058). Never carry a mistake
   over, and never add a fact to repair one: say "open:" in `note` when the
   record does not settle it.

## Names and places

- A person, item, creature, spell or sign takes the word of
  `layers/rebirth/tables/names.tsv`, else core's.
- A place takes its cell row, `layers/rebirth/tables/cell-names.tsv`, else
  core's, in prose order and contraction (DEC-0014, DEC-0697): "la Orilla
  del Río", "el Banco Petrocca", "la Puerta Espiritual".
- `layers/rebirth/terms/collection.json` settles recurring words.
- A name no row or term has is a "name:" note.

## Topics

- A Rebirth topic links through a marker, a core topic by plain text; the
  item's `links` says which. The ids are in
  `layers/rebirth/topics.tsv`. Never a synonym for an id.
- Rebirth deletes vanilla's topic "pack of nix-hounds". No line links it.

## Gender

Where the Spanish must mark the player and no filter or half settles it,
write the masculine; the verdict is then "twin". A wording that marks no sex
is better where it is as natural.

## Books

- A book's markup (`<DIV>`, `<FONT>`, `<BR>`, `<IMG>`) stays as it is, tag
  for tag, in its order. Only the text between tags is translated.
- A changed vanilla book keeps core's Spanish outside the change. A changed
  title follows its `names` row ("Part I" for "Volume 1").
- Letters, notes and logs speak in their writer's voice; `just ctx` shows
  who carries the note and which quest reads it.
- Deeds, contracts and the law books ("Crimen y castigo") take a plain legal
  register. Address inside a book follows its characters, usted upward in
  official letters included (GUIDELINES "Register", DEC-0042).
- A scroll's text follows core's scroll of the same kind.

## Settings and descriptions

An effect description follows core's text for the same effect. A setting is
an interface text: keep its `%` codes, their order and its length.

## Notes and output

As the run's prompt says, with `meta` copied unchanged. Open `note` with
"name:", "term:", "tooling:" or "open:" where those words apply.

## What the verifier checks

- A changed text differs from core's only where the English does, and every
  difference is carried.
- Every place, person and thing has its row's word.
- The speaker's sex, race and class; the button and its answer read as one
  exchange; the journal entry agrees with its lines.
- Links are carried or declared; no marker sits in a Voice line, a quest name
  or a literal.
- No calque, no English left, no fact added; an NPC says tú to the player.
- A book's markup is untouched.
