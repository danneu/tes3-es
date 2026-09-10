# Topic-graph rewrite brief (2026-09-10), DECISIONS 163(2)-(3)

The Spanish dialogue must offer the player the same hyperlinks the English
does: no missing link, no stray link. `just topic-graph` (TOOLING 167)
lists every difference; each batch item is one dialogue line with one or
more graph rows in its "graph" list:

- kind "missing": the English links topic_en in this line, the Spanish
  does not link topic_es.
- kind "stray": the Spanish links topic_es, the English does not link
  topic_en.

The engine links a topic id wherever it appears whole-word and
case-insensitively in a line a speaker who answers that topic can say
(TOOLING 142). "protect" lists the Spanish ids the line must keep;
"unprotect" the stray ids this line is allowed to lose; an id listed in
both is unprotected, "unprotect" overrides "protect".

## For each graph row, one of three outcomes

1. Rewrite so the Spanish links what the English links. A missing row:
   the Spanish id (topic_es) appears verbatim, as a whole word, in the
   line. A stray row: the Spanish id no longer appears as a whole word
   (a synonym, an inflection the id does not match, or a restructured
   clause). The line must stay natural neutral Latin American Spanish with
   the meaning of the English; no calques (GUIDELINES.md). Where the
   English capitalizes a proper-noun topic, keep the capital.
2. Keep, English accident (missing rows only): the English links the topic
   because a common word happens to be the topic id in another sense
   ("need" in "you need to rest", "Talk" in "talk to the guard", "business"
   in "none of your business", "Mouth" in "the river's mouth", "bounty" in
   "bounty hunter"). The Spanish rightly does not link. Leave es_new equal
   to es and write the note "keeps: English accident, <the sense>".
3. Keep, same concept (stray rows only): the Spanish links the very thing
   the line talks about, and the English fails to link it only through an
   inflection or a synonym (English "the Great Houses" against the topic
   "Great House"; "a pilgrim's journey" against "pilgrimage"). Leave es_new
   equal to es and write the note "keeps: same concept, <what the English
   says>". This is narrow: a line about magic in general that links the
   magicka stat, or "por favor" linking a favor, is outcome 1, not 3.

When a line carries several rows, handle each; the note names each
outcome. An item whose rows are all keeps is returned unchanged with the
notes. Never change anything outside the rows' words: this pass edits the
link, not the sentence's style. If the Spanish line's own rendering is
wrong in a way the row exposes ("pulpa" for the ingredient Bloat, an
inflected race name), fix the rendering in that line and say so.

## Judgment aids

- `just ctx DialogueInfo <id>` prints the speaker, the topic, the filters,
  the neighbours and the twins. Read it whenever the sense of the linked
  topic is not obvious from the line.
- `just en Dialogue <topic_en>` shows what the English topic answers; if
  the line's use of the word is what that topic explains, the English link
  is meaningful and a missing row is outcome 1.
- Race and creature names: the topic id is the singular masculine ("Nórdico",
  "Bretón", "Orco"); "la nórdica" does not link. When the English links
  "Nord" in "a Nord woman", write the line so the id appears ("una mujer
  nórdico" is wrong Spanish; "una nórdica" does not link; "una mujer del
  pueblo nórdico" or "una Nórdico" is not acceptable either). In those cases
  outcome 2 applies with the note "keeps: inflection, feminine"; the fix
  is a topic-level decision, not a line rewrite.
- "guardia" inside "Guardia rojo" (the race name) is outcome 3 with the
  note "keeps: race name"; do not reword the race.
- Twins: entries with identical English take the same treatment.

## Output

es_new per item as the workflow says; the note is mandatory for every
keep and optional for a rewrite. The dry-run must pass: a rewrite that
drops a protected id or keeps an unprotected stray id fails it.
