# Topic links in a batch: brief paragraph (2026-10-16)

Paste the section below into any rewrite brief whose batch holds dialogue
lines (Topic, Greeting, Persuasion). It replaces the topic-id half of an
older brief's `protect` wording; cell names in `protect` still stay
verbatim. Tooling: TOOL-0325, `tools/edit/batch.py` (`apply`),
`tools/links/linkmap.py#check_rewrites`.

## Topic links

Each dialogue item carries `links`, the line's declared hyperlinks from
`layers/core/links.tsv`:

    "links": {"link": ["contrabando"],
              "en": [["smuggling", "en-drop", "<note>"]]}

- `link`: topics the line links on purpose. Every one must still link in
  `es_new`, and a topic links only where the line marks it (DEC-0720):
  `@contrabando#`, the topic's id in any case, or a form the layer's
  `phrase-forms.tsv` maps to it. The marks do not show in the dialogue
  window. A plain mention of a topic links nothing.
- `count`, only when the line marks a topic more than once: how many
  markers of it the line holds, as `{"contrabando": 2}`. Keep that many
  in `es_new`, or declare the new number in `links_new`:
  `"links_new": {"count": {"contrabando": 1}}` (rule M,
  docs/links.md#check). A topic not in `count` is marked once.
- `en`: English links the Spanish deliberately does not carry, with the
  reason. Read them; they need no action.
- `protect` now lists only cell names (and names that are both). Keep them
  verbatim.

`just ctx DialogueInfo <id>` prints the same `links` and `protect` for one
line, beside the speaker, filters and neighbours.

A new link is never added silently. A marker for a topic that is not in
`link` is either removed or declared in the item:

    "links_new": {"link": [["Contrabando", "the line is about smuggling"]]}

`link` entries are a topic or [topic, note]; a new link the English line
does not make needs the note. To remove a `link` on purpose (the line should not teach that
topic), name it in `"unprotect": ["topic"]`, and say why in the note.

When the Spanish cannot carry an English link, or the English link is an
accident, declare the en-* row instead, with or without a new text:

    "links_new": {"en": [["smuggling", "en-drop", "<why>"]]}

The kind is `en-drop` or `en-accident`, the topic the English one, and the
note required; apply refuses an English topic topics.tsv does not pair and
one a `link` of the line already carries. A `link` entry [topic, note] on
a link the line keeps gives that row its note (TOOL-0653).

Copy `links_new` and `unprotect` into the output item next to `es_new`;
`batch.py apply` reads them there, refuses the whole batch when a `link`
no longer links, when a new link is undeclared, when a line marks a topic
more or fewer times than its count says, or when a declared row is
not one the new text makes, and on success writes the rows into
`links.tsv` itself. The dry-run prints each planned row change as
"links.tsv: - <row>" or "+ <row>".

## Markers in a mod layer's batch (DEC-0720)

Every topic links only through a marker, core's as well as a mod layer's.
A mod layer's item (Tamriel Data, Tamriel Rebuilt and its factions) lists
in `links.markup` each of its `link` topics and of the Spanish ids its
English links, with the forms a marker may write:

    "links": {"link": ["bebida"], "markup": [["bebida", ["bebida", "bebidas"]]]}

- Write the word the line links as `@form#`, the form one of those listed,
  its first letter capitalised at a sentence start if need be: "una
  @bebida# fuerte". The marks do not show in the dialogue window.
- Declare it in `links_new.link` as any link; a marker with no `link`
  row fails the batch.
- Any other form ("bebidas" with no row) needs a `phrase-forms.tsv` row;
  say so in the note and write a listed form.
- A journal entry's item carries `links` too, with no rows (TOOL-0731):
  mark the first mention of a topic the entry means, as in a line, and
  declare nothing.
- No marker in a Voice line, a quest name, a script's or a result
  script's text (MessageBox, Choice) or a book: the player would see the
  marks.
