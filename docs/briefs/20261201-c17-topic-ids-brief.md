# Mainland topic ids: brief (2026-12-01)

plan/261126-1044/C14 and C17: a Spanish id for each topic TR_Mainland adds
that no core, Tamriel_Data (TD) or Mainland row of `topics.tsv` names. The
build refuses every line, script and topic record that names such a topic,
and a quest group's lines wait until every topic they need has an id
(owner, 2026-12-01). So this pass gates the whole dialogue pass. Each
answer becomes one row of `layers/tamriel-rebuilt/topics.tsv`
(`tools/mods/renames.py#Maps.own_rows`).

Read `docs/GUIDELINES.md` first: "No calques", "Context before
interpretation" and "Names". Then the "Topics and links", "Names" and
"Terms" sections of `docs/DIGEST.md`. This brief says what this pass
decides; those say what every id must respect.

## The input

One item per English topic. It carries:

- `en`, the English id exactly as the mod spells it.
- `answers`: the topic's own lines, with speaker and filters.
- `links`: the lines whose English links the topic as a whole word, by
  linkmap's speaker test (`tools/links/topic_graph.py#Side.link_sets`),
  with speaker; `prefix` the lines that link it only inside a longer word;
  `adds` the lines and scripts that AddTopic it.
- `settled`: what the chain already says for the same English: a `names`
  row of any kind (core, TD, Mainland), a cell-name part, a term, core's
  rendering of a name.
- `near`: parent topics whose English differs only by article or number
  ("household slaves" beside "household slave"), with their Spanish ids.

Long lists are capped in the item; the chunk's context file holds the
rest. Run `just ctx DialogueInfo <id> --layer tamriel-rebuilt` for a line,
`just term <word>` for a settled rendering, and `rg` on
`tmp/core/aligned.tsv` for core's usage.

## Out of scope

- A topic whose English is a `names` row, a cell name, a term or core's
  one rendering of a name. Its id is that name, drafted by script and
  approved by the owner as one list, as the first 233 rows were. It never
  reaches a chunk.
- The lines themselves: C17 and C18 write them. Write no line here.
- Core's split topic "business" (DEC-0176): its Mainland uses take a
  `split-topics` row (`tools/mods/split_topics.py`), not an id.

## What to write

### Read before you name

Read every answer and every linking line before you choose. The id names
what the answers are about, in the sense the linking lines use it
(GUIDELINES "Context before interpretation"). A quest-phrase topic
("delicate problem", "search the slaves") names the quest's matter: read
the journal its lines name.

### Form

- The layer's header rules hold: no leading article; lower case where the
  English id is; a name keeps its capitals (`topics.tsv` header, DEC-0185).
- A verb phrase is an infinitive with the pronoun the lines say ("unirte
  a", "mejorar el escondite"). A noun keeps the English number.
- A leading title is lower case ("capitana Maurrisha", "rey Orgnum";
  DEC-0046). Gender follows the person the topic names, which `just ctx`
  on the Npc shows.
- Proper nouns follow GUIDELINES "Names" and TD's place rule
  (`docs/briefs/20261129-c14-names-brief.md#proper-nouns-and-coined-names`):
  a person's name stays; a one-word place stays; a descriptive place
  translates its common nouns and keeps its proper element. A coinage
  follows DEC-0031. A ship follows DEC-0674; an article inside another
  name contracts (DEC-0697).
- One thing, one name: an id that names a thing the chain already names
  takes that name, as the applied names do (DEC-0224).

### What an id does to the lines

OpenMW links an id wherever a word starts with it, for any speaker who
answers it, and folds only A to Z (DEC-0064, DEC-0235, DEC-0639). So:

- Every line in `links` must later say the id, whole and in a form that
  starts with it. Choose an id those lines can say naturally; if most
  linking lines would need a reword, the id is wrong.
- An accented capital never folds: "Torre de Ébano" must be written with
  "É" in every line. Prefer an id whose first letter is unaccented when
  the lines may start a sentence with it.
- An id that is a common Spanish word links in core, TD and pfp lines for
  every speaker who answers it. Check the count before choosing (`rg -wi`
  on `tmp/core/aligned.tsv` and the layers' plugins). A short common word
  needs an `accident` row per line its answerers can say, as "bebida"
  did; a qualified phrase avoids them ("cosa buena", "malos tiempos").
- An id that begins a longer id loses to it; a longer id contains a
  shorter one and wins ("Vieja Ebonheart" over "Ebonheart").
- Two English topics never share a Spanish id: the build refuses a
  Spanish id a parent topic already holds (`Maps.own_problems`), and
  DEC-0176 forbids the merge. A `near` topic gets an id of its own, in its
  own number.

### Keep English

A person's name, a one-word place, an opaque coinage, a word core keeps
(DEC-0013) and a quoted in-world word. Every other English id is
translated. An answer left in English without one of these reasons is not
done.

### When to ask

Put a question in `note`, starting "owner:", and still answer, when:

- the id would be one Spanish word already a topic of another English
  (a `near` or a homonym);
- a common-word id would paint core lines by its answerers and no
  qualified phrase reads in the linking lines;
- the English is ambiguous and the answers and journal do not settle it;
  say which records you read.

## Output

One entry per item, in order: {"type", "id", "field", "es_new", "note"},
plus "rationale" when the id departs from `settled` or from the literal.
Copy the input's `meta` into each entry. `rationale` becomes the row's
note, at most 300 characters: the English evidence and record ids, never
a restated rule. Start a `note` with "coins: <English> = <Spanish>" for a
word that will recur.

## What the verifier checks

- Every item has an id, in the form above, and none is left in English
  without a reason this brief gives.
- The id fits the answers and reads in every linking line.
- No two ids of the run, or of the chain, fold the same.
- A name matches its applied name, cell or term, or says why.
- The common-word count was checked, and an "owner:" note is present
  where the rules above ask for one.
- The dry run passes.
