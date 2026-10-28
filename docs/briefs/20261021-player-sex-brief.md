# Player-sex split: rewrite brief

Shared instructions for the agents that write and verify a batch of the
player-sex split (DEC-0388, TOOL-0389). A Spanish line that
addresses or describes the player has to pick a gender, and today every
such line is masculine. The split gives the line a female twin: the male
line M keeps its id and fires for a male player, and the twin `<M>F`
follows it and fires for a female player. Your job is the twin's text.

Read `GUIDELINES.md` first. This brief says what to change in this pass;
the guidelines say what every line must respect. DEC-0393 settles
cases the first run raised: a bait line the player is meant to take for
herself, a question about "an outlander" that challenges her own claim, a
bark that does not name Nerevar, and a feminine word that would agree
with a rank name kept masculine.

## The batch

Each item is one field of a female twin: its `text`, or its `script_text`
when a Choice label genders the player. The id ends in "F". Before the run
the orchestrator made each twin from its male line, so `es` is the male
line's text (or result script) as it stands: you write every change. A
line whose male text put an article or adjective on `%PCRace` holds a
provisional reword instead (see "What not to touch"); review it.

Beside the usual fields (`en`, `es`, `flags`, `protect`, `twins`, `meta`,
`context`, `links`), every item carries `pair`:

    "pair": {"half": "female", "other_id": "<M>", "other_es": "<M's text>"}

`other_es` is the male line as it stands. It is your reference and it is
read-only: the male line is never in a batch, and no item may change it.

- `flags` carry the line's verdict from `player-sex-reviewed.tsv`, the
  reader's finding that the line genders the player:
  "player-sex:verdict:<words> [<shape>] why: <reason>", for example
  "player-sex:verdict:Bienvenido, forastero [address] why: Hello said to
  the player.". The words are the pieces that change, separated by commas
  or semicolons, "(x2)" for a piece said twice. They are a start, not a
  limit: every word in the line that genders the player is in scope, named
  or not, and a named word that turns out not to be the player stays.
- `twins` lists the other lines with the very same English. The male half
  appears there; it is not a twin to unify with. Other female twins with
  the same English (their ids end in "F") should read the same as yours
  unless the context differs.
- `en` is the male line's English. The English is the same for both
  halves.

## Which lines the split is for

A line qualifies when it addresses or describes the player, and Spanish
has to mark the gender where English does not:

- a vocative: "Bienvenido, forastero", "Sí, señor", "No tengo nada que
  decirte, asesino";
- a predicate about the player: "estás herido", "eres un forastero",
  "pareces cansado", "procura ser curado", "tú mismo";
- a third-person mention that means the player: "el forastero que ayudó a
  los Urshilaku";
- the player's own words in a Choice label: "Sí, soy digno".

These stay masculine:

- the speaker describing themself (a speaker-sex matter, DEC-0274,
  not this pass);
- anyone else: a third person who is not the player, a generic rule
  ("Va contra nuestras costumbres que un forastero hable con un ashkhan"),
  a plural group ("los forasteros");
- words that address Nerevar as Nerevar: Dagoth Ur's "Luna-y-Estrella"
  lines;
- a speaker who mistakes the player for someone else (Tymvaul's mother
  calling the player "hijo").

If the whole line is one of these, the twin should not exist. Return
`es_new` equal to `pair.other_es` exactly, with a note that starts
"unsplit:" and says why. The orchestrator removes those pairs.

## What to change in the twin

Change every word that genders the player, and the whole chain that agrees
with it:

- articles and determiners: "un forastero" -> "una forastera", "el
  elegido" -> "la elegida", "uno de los nuestros" -> "una de las
  nuestras", "todo un héroe" -> "toda una heroína";
- adjectives and participles: "estás herido" -> "estás herida", "eres
  educado y cortés" -> "eres educada y cortés", "bienvenido" ->
  "bienvenida";
- "mismo", "solo" (as "alone", not "only"), "listo", "seguro" and the like
  when they describe the player;
- nouns with a feminine form: amigo/amiga, hermano/hermana,
  hijo/hija, muchacho/muchacha, compañero/compañera, viajero/viajera,
  extranjero/extranjera, forastero/forastera, héroe/heroína;
- "sir" and "brother" to a woman are "señora" and "hermana" (DEC-0388(6)),
  even when the English says "sir";
- the prophecy titles, where the line calls the player by them: "la
  Encarnada", "la Elegida" (DEC-0388(4)), and "la Nerevarine": the
  word stays and the article agrees (DEC-0390(1));
- the title the game gives the player, "campeón de los cacharros" ->
  "campeona de los cacharros", in any person (the term
  `champion-of-clutter.title` lists the feminine form);
- a comparison that counts the player among the people compared: "otra
  mercader tan perspicaz como tú" for "another trader as sharp as you"
  (DEC-0398(2)). A third person she is not one of stays masculine.

## What not to touch

- The male line. Not in this batch, not in a note's suggestion that you
  then apply.
- Anything in the twin that is not about the player's gender. The twin
  must equal the male line apart from gender, or the halves drift. If
  `other_es` has a defect of another kind (a calque, a typo, a wrong
  meaning), leave it in the twin as well and describe it in `note`; a
  later pass fixes both halves together.
- The prophecy texts. A quoted verse of the Nerevarine prophecies or the
  Seven Visions keeps its wording, even where the speaker applies it to
  the player.
- A faction rank name, which is a record name shared with `%PCRank`. It
  keeps the rank record's form (DEC-0390(6)); a word that would agree
  with it is reworded away (DEC-0393(4)). This holds where the line names the
  player's rank ("eres el archimaestro de la Casa Redoran", "consejero").
  A rank-like word the speaker uses to address her or to describe her
  ("hermano", "amigo del clan" as a form of address or a bond) is not a
  rank name: it follows her sex, as "@amiga del clan#" did in the pilot.
  The editor's rulings from the run ps-p2 (RUN-A343) show the shapes:
  - a rank before a feminine predicate drops its article: "Como ya eres
    archimaestro de la Casa Redoran, serás la adalid";
  - a rank and a feminine noun do not share one predicate: "consejero
    como yo y amiga de Athyn Sarethi" becomes "Formas parte del consejo,
    como yo, y eres amiga de Athyn Sarethi";
  - two separate "eres" clauses are fine: "Eres consejero y eres nuestra
    adalid".
- A fixed insult noun whose feminine is a slur or another word: the noun
  stays masculine, and only the words around it agree ("Eres un perro.
  Te desprecio por extranjera"; ruling of ps-p2).
- "miembro", which has one form for both sexes: "un miembro joven" stays
  as it is.
- Placeholders (`%PCName`, `%PCRace`, `%PCRank` and the rest), markup,
  cell names in `protect`, deliberate flavor. Nothing agrees across
  `%PCRace`, which prints one masculine race name: a twin that would put an
  article or adjective on it ("una %PCRace", "%PCRace lista") is reworded,
  most simply with the race as a form of address ("es obvio que tienes
  recursos, %PCRace."; DEC-0398(1)). The `player-sex` gate fails such a
  twin.

A voiced line whose sound file has a Spanish clip splits like any other.
Its twin falls back to the male line's clip until the owner makes the
twin's own, so a woman may hear "Bienvenido" under "Bienvenida"; that is
the fallback, not a defect (DEC-0415). The `voice-text` gate holds
only a twin on its own `F` path to its clip (`tools/checks/voice_text.py`). To check a line by hand, look its `sound_path` up in the
layer's voice provenance (`layers/core/voice/provenance.json`): the key is the path with the `vo\`
prefix stripped and `/` for `\` (`tools/voice/voice_stale.py#clip_key`),
compared lowercased, since the keys keep the files' case. The scan's
`clip` column does the same (`tools/checks/player_sex_scan.py#read_clips`). A Voice twin in a batch plays the English audio and gets a
feminine subtitle like any other line.

## Voice lines

A Voice item (`meta.dialogue_type` Voice: Hello, Idle, Attack, Hit and the
rest) is a short bark the NPC says on sight. The same rules apply, with
these additions:

- A bark aimed at the player follows her sex, unless it names Nerevar
  (DEC-0393(3)): "Bienvenida, forastera", "Estás herida, amiga",
  "Que seas bendecida". "Bienvenido, Nerevar" stays and is not in a batch.
  The same holds outside Voice: Peakstar's "tú ERES Nerevar Renacido, el
  Encarnado profetizado" (1561421557898423058) keeps "Nerevar Renacido",
  which names Nerevar, and makes the title agree: "la Encarnada
  profetizada" (DEC-0388(4)).
- The twin's text is what the owner's own clip for the twin will say
  later (DEC-0399(3)). Write plain speech: no marker, nothing a voice cannot
  read aloud.
- Several lines can share one recording (one sound path), and their twins
  then share one future clip. The voice UI refuses one clip for twins of
  the same file that say different things
  (`tools/voice/ui/server.py#refuse_split_twins`), and the
  `voice-text` gate fails such a group at commit (`tools/checks/voice_text.py`). So in a
  Voice batch, twins whose male lines say the same thing read exactly the
  same, with no exception for context; the orchestrator keeps them in one
  chunk. The verifier checks it across the chunk.
- A race word said to her agrees with her where Spanish has a feminine:
  "Bienvenida, argoniana", "bretona", "nórdica", "guardia roja";
  "dunmer", "altmer", "bosmer", "khajiita" and "imperial" do not change.
  "Orca" is a word whose feminine has another meaning (DEC-0390(5)); write
  "orca", which a female orc already says of herself in the game ("Soy una
  orca", `layers/core/plugins/Morrowind (es)/31_Dialogue/1642_Chancro_de_ceniza.json`).
  The editor has ruled for "orca" (ps-p6); no note is needed.
- "Knight" said to her is "caballera" (DEC-0277), never "dama
  caballero": "¿Su petición, caballera?".
- A Khajiit speaker's "este" for "this one" can mean the player ("This one
  is sickly, unclean", said to a sick player): it then agrees with her.
  Read the English and the filters (the `context` lists them).
- The speaker's own words stay: "Estoy preparada", "Estoy seguro",
  "Estoy bendecido por estar a tu servicio" describe the speaker.

## Natural wording

Write the twin as a Mexican writer would address a woman, not as a word
swap. The feminine is usually the masculine with each agreeing word
changed. Where a swap reads badly, adjust the clause around it, inside
these limits: keep the male line's meaning, register and sentence order,
and change nothing a male player would read differently. "Bienvenida,
forastera" is right; a rewording that avoids the gender ("Te damos la
bienvenida") is not this pass: the point of the split is that a woman is
addressed as a woman.

## Topic links

Each dialogue item carries `links`, the line's declared hyperlinks from
`layers/core/links.tsv`:

    "links": {"link": ["contrabando"], "accident": [["guar", "guarda"]],
              "en": [["smuggling", "en-drop", "<note>"]]}

A female twin shares its male line's rows (TOOL-0276, TOOL-0389), so `links`
is the male line's.

- `link`: topics the line links on purpose. Every one must still link in
  `es_new`. Any wording does: the engine links a topic id wherever a word
  starts with it after a space, quote or bracket, case-insensitive, so
  "sanadora" still links "sanador". Keep the id's letters and accents.
- `accident`: topics the line links by accident, through the word given.
  An accident may disappear freely; do not keep a word to keep it.
- `en`: English links the Spanish deliberately does not carry, with the
  reason. Read them; they need no action.
- `protect` now lists only cell names (and names that are both). Keep them
  verbatim.

`just ctx DialogueInfo <id>` prints the same `links` and `protect` for one
line, beside the speaker, filters and neighbours.

A new link is never added silently. If `es_new` makes the engine link a
topic that is not in `link`, through a word that is not in `accident`
(for example a new "guarda" or "guardar" for the topic "guar", "lanzado"
for "lanza", "maravilla" for "Mara"), either reword or declare it in the
item:

    "links_new": {"link": [["Contrabando", "the line is about smuggling"]],
                  "accident": [["guar", "guardar"]]}

`link` entries are a topic or [topic, note]; a new link the English line
does not make needs the note. `accident` entries are [topic, word] or
[topic, word, note], the word lowercased and run on to the end of the word
it sits in. To remove a `link` on purpose (the line should not teach that
topic), name it in `"unprotect": ["topic"]`, and say why in the note.

Copy `links_new` and `unprotect` into the output item next to `es_new`;
`batch.py apply` reads them there, refuses the whole batch when a `link`
no longer links, when a new link is undeclared or when a declared row is
not one the new text makes, and on success writes the rows into
`links.tsv` itself. The dry-run prints each planned row change as
"links.tsv: - <row>" or "+ <row>".

### Explicit links `@word#` (this pass only)

A feminine word often no longer contains the topic id the masculine one
was: "forastera" does not start with "forastero", "amiga del clan" does
not contain "amigo del clan". The twin then carries the word as an
explicit link, `@forastera#`. The engine shows "forastera", and the
layer's `phrase-forms.tsv` maps the shown form to the topic, so the word
links and teaches "forastero" exactly as the male line does (DEC-0388(2);
`tools/tree/markers.py`).

- Use a marker only where the feminine wording loses a topic in `link`:
  the id no longer starts a word of `es_new`. "sanadora" keeps
  "sanador", and "señora" keeps "señor": no marker.
- Mark every occurrence that replaces a word the male line links, so the
  twin paints the same words as the male line. A masculine word you keep
  (a generic "un forastero") still links by itself and takes no marker.
- The marker spans the whole shown form, letter for letter and case
  included: `@forastera#`, `@Forastera#` at a sentence start, `@amiga
  del clan#`, `@eres la Elegida#` (the topic "eres el elegido"), `@ser
  curada#` (the topic "ser curado"). Punctuation stays outside it.
- Only in a female twin, and only in a Topic, Greeting or Persuasion line.
  Never in a Voice line (`meta.dialogue_type` Voice): its subtitle would
  show the marks. Write the plain feminine word there. Never in a Choice
  label or any other script literal.
- An accident lost to the feminine needs nothing: no marker.
- Every shown form needs a row in `layers/core/tables/phrase-forms.tsv`
  (phrase, topic, note), or the dry-run fails with "unreachable ... an
  explicit link names it only through phrase-forms.tsv". Many forms have a
  row from earlier runs; the orchestrator seeds none for this run. If you
  need a form that has no row, first check that no other writer added it
  meanwhile (`rg -n '^<form>\t'
  layers/core/tables/phrase-forms.tsv`); a phrase twice in the table
  breaks every dry-run. Only if nothing matches, append exactly one row
  with a single shell append (`printf '%s\t%s\t%s\n' '<form>' '<topic id>'
  '<why>' >> layers/core/tables/phrase-forms.tsv`), never edit or remove
  another row, and say so in `note` ("phrase-form: Forastera ->
  forastero"). The topic is the Spanish topic id as `links` writes it.
  Unused rows are removed after the run.

## Choice labels

An item whose field is `script_text` carries the whole result script.
Only the quoted Choice, MessageBox and Say strings are shown, and only
those change; every other character must stay byte-identical, since the
engine compiles it. A label in the player's first person follows the same
rules: "Sí, soy digno." -> "Sí, soy digna.". The labels' follow-up lines
are selected by the Choice number and are shared by both halves; a
follow-up that genders the player is a candidate of its own.

## Output

Write `<chunk>.out.json`, a JSON list of `{"type", "id", "field",
"es_new", "note"}`, one entry per input item and in the same order, with
python3 (`json.dump(..., ensure_ascii=False)`), never a heredoc. `es_new`
is the full field text of the twin, markers included. Add `links_new` or
`unprotect` only as the Topic links section says. `note` is empty unless
something deliberately stays masculine ("keeps "un forastero": a generic
rule"), a word sense was hard, the male line has a defect you left in
both halves, you appended a phrase-forms row, or the line should not be
split ("unsplit: ...").

Bethesda reused a few INFO ids in two topics, so a batch can hold two
items with the same id, each with its own `meta.topic`. Such an output
entry also carries `"meta": {"topic": "<the input's meta.topic>"}`:
apply names the record by it and refuses the bare id. The verifier keeps
it.

The spell check knows the masculine of most words but not always the
feminine. If `es_new` uses a correct feminine the check does not know,
and its masculine is already in `layers/core/keep/spell-allow.txt`,
add the feminine there beside it, in the file's shape (`grandota\t#
feminine of grandote (player-sex twin)`, the row the run ps-p2 added),
and say so in `note`. Never add a word for any other reason.

Run `just batch-apply-dry core <chunk>.out.json` and make it pass.

## Verifying

The verifier checks each twin against `pair.other_es`, word by word:

1. Every difference is forced by gender. Any other change (a better word,
   a fixed typo, a reordering) is a defect: revert it and move it to the
   note.
2. Every masculine form that refers to the player is feminine, and so is
   its whole agreement chain: article, determiner, adjective, participle,
   "mismo", "solo" as "alone", "uno de los" -> "una de las". Read the
   English to settle who a word refers to; read the neighbours and the
   journals in `context` when a line's addressee is unclear.
3. Nothing that is not the player turned feminine: a generic rule, a
   plural group, the speaker, a third person, a quoted prophecy verse.
4. "sir"/"brother" -> "señora"/"hermana", and the prophecy titles take
   their feminine forms.
5. Each marker: it replaces a word that loses a `link` topic; it spans
   the shown form exactly; its form has a phrase-forms row whose topic is
   that `link` topic; it is not in a Voice line or a script. A `link`
   topic with no marker still links in plain text.
6. Twins with the same English agree, and the Spanish reads naturally to a
   Mexican reader.

A dispute is a real judgment call: whether a line addresses the player at
all, a title the rules above do not settle, or a word whose feminine
changes its meaning ("orco"/"orca" for a female orc).

## Running the pass (orchestrator)

`just run prepare` builds its chunks from the prose plan, so this pass
prepares a run by hand. A run is one or more topics; split topic by topic.

1. `just align`, then the candidates of the run's topics:
   `python3 -m tools.checks.player_sex_scan --topics "<topic>,<topic>" --out tmp/core/ps/<run>.tsv --report tmp/core/ps/<run>.report.tsv`.
   A candidate is an unsplit line with a current twin verdict in
   `layers/core/tables/player-sex-reviewed.tsv`; nothing else makes one.
   The script's docstring (`tools/checks/player_sex_scan.py`) defines
   every column; `words`, `shape`, `why` and `source` are the verdict, and
   the report's `match` carries words, shape and why into each item's
   `flags`. Running it without `--topics` lists every line still to
   split, with the counts.
2. Screen the list, and delete from both files the rows that stay out of
   this run: `filters` 6 (no slot for PcSex; reword the line neutrally
   by hand instead, DEC-0390(4)), a `protected` line (see step 3),
   and a verdict you find wrong. A wrong verdict is not left in the
   table: `python3 -m tools.checks.player_sex_review none --ids
   '<id>@<topic>' --source editor --note "<why>"` replaces it with a none
   row from the line as it stands, and the line is no longer a candidate.
   To add a twin verdict the sweeps missed, run `python3 -m
   tools.checks.player_sex_review twin --ids '<id>@<topic>' --words
   "<words>" --shape "<shape>" --source editor --note "<why>"` and scan
   again; never type or slice a row by hand. A `speaker_sex` "pair" row
   (a DEC-0274 copy, which aligned.tsv matches as `sex-copy`, or its
   sibling) is split like any other line, into the chain of four
   (DEC-0390(3)): split both halves of the pair in the same run, and
   the female speaker's twin starts from her own line, so it keeps what
   she says of herself ("Soy plebeya"). The scan's summary lists the lines
   with a twin verdict that a `SameSex` filter already gives to a female
   player only; those are fixed in place, not split, unless `just ctx`
   shows an `audience` whose builds differ: then the line names neither
   sex (TOOL-0548).
3. Make the twins: `cut -f1-3 tmp/core/ps/<run>.tsv > tmp/core/ps/<run>.split.tsv`,
   then `python3 -m tools.checks.player_sex split tmp/core/ps/<run>.split.tsv`.
   A row with no text column starts the twin as its male line's text,
   which the writers then change; the item's `flags` tell them what the
   verdict found. `split` refuses a twin text that puts an article or
   adjective on `%PCRace`, so a male line that does needs its row's
   fourth column, `text`, filled with a provisional reword (DEC-0398(1); the
   text escaped as aligned.tsv escapes it), which the writer reviews.
   `split` records the new hash of an
   accepted pair whose male line it moves after a new twin, and refuses a
   male line whose follower the file holds before it ("sits before it in
   the file"); hold such a line out. If esm-reverts still reports
   `.prev_id(order)` drift, undo that pair with `unsplit`, hold the line
   out, and report the tool gap. `split` also refuses a line that
   `variety-keep.txt` or `spell-nofix.txt` names (TOOL-0412; the scan's
   `protected` column shows it); hold it out
   and ask the owner. A twin shares its male line's rows there, so only
   the owner can approve such a split, one id at a time (DEC-0003).
   Split an approved line in its own call, with its final twin text in a
   one-row TSV and `--allow-protected <id>`, and `sync` it in the prep:
   `batch-extract` skips a listed line, so no writer sees it, and
   `batch-apply` refuses it without the same `--allow-protected <id>`. A
   twin whose Choice label changes at the split takes its whole result
   script in the TSV's eighth column, `script` (columns 6 and 7 are
   ignored); `split` refuses a script that differs beyond its shown
   literals. Otherwise the writer changes the label in its `script_text`
   item.
4. Seed no phrase-forms rows: the twins hold no marker yet, and a writer
   appends the form a marker needs (see "Explicit links"; DEC-0390(2)).
   The gate fails an unused row, so a pre-seeded form only leaves
   a row to prune.
5. `just align` again (the twins take their male lines' English), then
   `just batch-extract tmp/core/ps/<run>.report.tsv tmp/batches/ps-<run>.json --layer core`.
   Cut the chunks by hand rather than with `--chunk 40`, which cuts through
   groups: about 40 items each, in run order, every Topic topic whole and
   every group of lines with the same English in one chunk, and every
   group of Voice lines that share one sound path in one chunk (their
   twins must read the same; see "Voice lines"). Write each
   chunk's rows of the report to its own report file and extract it to
   `tmp/batches/ps-<run>.NNN.json`, so each chunk gets its own journals file.
   The scan's report names the topic of a reused INFO id (`<id>F@<topic>`),
   and `batch-extract` skips the twin of a pair already accepted and prints
   how many it skipped.
6. Write `tmp/runs/ps-<run>.args.json` by hand: `chunks` (the chunk
   paths), `brief` (this file), `what` ("female twins of dialogue lines"),
   `writer` "opus" (a judgment pass, DEC-0051), `layer` "core", and a
   `run` block with `name` and `units` (the topics). Launch
   translate-batches with it.
7. `just run finish tmp/runs/ps-<run>.args.json`, without `--apply`: it
   collects the disputes, dry-runs each verified file, checks the spelling
   of the text and Choice items (it exits 1 when that check cannot run),
   and writes the ids of the items whose note starts "unsplit:" to
   `tmp/runs/ps-<run>.unsplit.txt`, an empty file when there are none.
   Its "finish:" line counts the dry-runs passed and blocked, the unknown
   words and the unsplit items. Decide the disputes and patch the
   verified files. An editor ruling that overrules a writer's "unsplit:"
   note (the twin stays) means removing its id from
   `tmp/runs/ps-<run>.unsplit.txt` by hand, and a ruling that undoes a pair
   no writer marked means adding it there; step 9 reads that file.
8. `just run finish tmp/runs/ps-<run>.args.json --apply --decided`. It
   applies each verified file, writes the verifiers' verdicts, accepts
   the run's draft pairs (`player_sex sync --drafts` over the lines the
   run edited, less the pairs to undo) and runs the check set. With
   pairs to undo it stops before the check set and says so; go on with
   step 9. A refused draft (a twin that still says what its male line
   says, with no "identical:" note) stops it too: fix the twin, then rerun
   the `sync` command it prints.
9. Undo the "unsplit:" pairs, if any:
   `python3 -m tools.checks.player_sex unsplit --ids-file tmp/runs/ps-<run>.unsplit.txt`
   (it takes a male id or its twin's, and `<id>@<topic>` for an INFO id
   two rows name). It deletes each twin, the male line's PcSex slot and
   the table row, and mends the prev/next chain.
   Then record a verdict for each undone line, or the check set fails it
   as unreviewed: `python3 -m tools.checks.player_sex_review none
   --ids-file tmp/runs/ps-<run>.unsplit.txt --source editor --note "<why>"`
   writes a none row per line from the line as it stands (a twin id names
   its restored male line; never type a row by hand), and replaces the
   line's twin verdict, so it is no longer a candidate. The command ends
   by printing the lines still unreviewed; there must be none.
   Step 8 accepted the rest: `split` marks each row `draft` and `sync`
   marks it `accepted`, refusing a twin that still says what its male
   line says (text and result script) unless the row's note starts
   "identical:" and says why; the gate holds every accepted pair to that
   rule. Remove the phrase-forms rows `phrase_forms check` reports unused.
   Then `just check core` (step 8 ran it when nothing was undone) and one
   commit.
