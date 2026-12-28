# Checks

What each check of `just check` guards, and what to do when it fails. Read
this before you fix a failing check, and before you add a tool, a table or
an exception file: most findings already have a tool or a keep file.

The check set is `tools/checks/runner.py#commands_for`. This file has one
entry per check name in it; tests/test_checks.py#ChecksDocTests fails when
the two disagree. Each tool's docstring is its manual; an entry here only
says where to go.

## Reading a failure

- **Quick runs.** For text edits, `tools/checks/runner.py#deferred_checks`
  leaves some integration checks to the next full run. Only a full
  receipt can verify a release or change a ratchet (TOOL-0867).
- **Logs.** Each run writes `tmp/<layer>/checks/<run>/receipt.json` and,
  per check, `<name>.stdout.log` and `<name>.stderr.log` beside it. The
  console prints the two log paths under a failed check. The last lines
  of a log are the summary counts the runner reads. A check that runs
  `danmw-inspect` copies its warnings into its stderr log; they never fail
  it (TOOL-0583). Compare elapsed seconds in the receipt with CPU seconds
  and major page faults in `_loader.log` beside it. Only checks the loader
  forked and collected have these figures (TOOL-0871).
- **Since HEAD.** A run compares its counts with a baseline receipt: the
  layer's newest whose tree is HEAD's, else the nearest first-parent
  ancestor's (`HEAD~n`). The console's first line names it. A changed
  count prints as `48 (+4 since HEAD)`, and the lines under it name the
  findings its logs hold that are new or fixed since then
  (`tools/checks/since.py`). A check whose findings go only to a report
  file shows its counts alone. A run on a clean tree is the next run's
  baseline (TOOL-0751).
- **Snapshot.** A run checks the tree as it began, not the live files:
  `tools/checks/runner.py#run_in_snapshot` writes it into a git worktree
  under the main checkout's `tmp/check-trees/slot-<n>`. You may
  edit while a run goes on; the edit is judged by the next run. A path
  in a log under `tmp/check-trees/` is the snapshot's copy of the file:
  fix it in the checkout. The receipt's `root` is the checkout and
  `snapshot` the worktree it ran in. Another run may use that slot
  once the first run ends (TOOL-0752).
- **Lock.** A run holds the checkout's one build lock, `tmp/build.lock`
  (`tools/build/lock.py`), from before its snapshot until its receipt is
  written. A second run, of any layer, a `just build`, `just align`,
  `just clean` or a voice rebuild waits for it, and says so; none fails.
  So nothing outside the run writes `tmp/` or `out/` while its checks
  read them (TOOL-0863).
- **Pass rule.** A check passes on its exit code and its counts at the
  thresholds of `tools/checks/runner.py#metrics`: 0 for a gate. Some counts
  are not gates yet; `layers/core/keep/ratchet.tsv` pins them, and a run
  above or below a pinned value fails. After a change lowers one, run
  `just ratchet` and commit the new value (TOOL-0087).
- **Keep files.** A finding that must stay is a row of a file under
  `layers/<layer>/keep/`. Each file's header names its columns;
  `tools/tree/keeps.py` holds the shared rules: every field is required,
  the last column says why, and a row that excuses nothing is stale and
  fails its check (TOOL-0181). A pinned column holds the exact text the row
  judged, so an edit leaves the row stale and the finding is judged afresh
  (TOOL-0550). Delete a stale row in the commit that makes it stale. A keep row is for a finding that is no fault, never for
  unfinished work.
- **Notes that cite a deviation.** A row that sanctions a logic change
  (`esm-drift-keep`, a fold in `topics.tsv`, an
  `overrides.tsv` row) has the note `<DEV id>: <why>`, the id a live entry
  of the layer's `DEVIATIONS.md` (TOOL-0485).
- **Mod layers.** A mod layer's checks run as `<layer>:<name>` (for example
  `pfp:twins`). They read the built plugin as the engine loads it; the
  fix and keep paths are those of the entry with the same name, in the mod
  layer's own folder. A mod layer's counts gate at 0. Its own
  `keep/ratchet.tsv` names its checks bare and holds counts no gate does,
  as on a draft: a run reads the ratchet of each mod layer of its set below
  it, and `just ratchet --layer <head>` rewrites them all. Tamriel-rebuilt's
  holds its link counts (TOOL-0778).
  The checks only a mod layer has are under "Mod-layer checks".
  Core's run holds the bundle's set alone: a layer outside it (`[mod]
  bundle = false` and the layers below) is checked by `just check <head>`
  (TOOL-0647). `just precommit` also runs `just check-quick <head>` unless the
  tree changes only prose docs; then it only rebuilds those sets' stale
  records, which core's `linkmap` reads (TOOL-0887).
- **Unit tests** run first in every `just check`
  (`tools/checks/unit_tests.py`); they are not a check name. A
  `just check-quick` reuses their last pass across layers of the same
  checkout while their declared key
  holds (`tools/checks/cache.py#unit_inputs`); the receipt's `unit_tests`
  row names the layer and run in `reused_from`. A test reads fixtures: a rule
  on a real table belongs in a check (TOOL-0523, TOOL-0790).

Each entry lists: **Guards** (what it protects), **Report** (beyond the
logs), **Fix** (the tool for a real finding), **Keep** (how to accept one)
and **Rule** (the log entry that holds the why).

## Translation-layer checks

### `align`

- Guards: the English dumps and the aligned table every later check reads
  (`tools/tree/align.py`).
- Report: `tmp/<layer>/aligned.tsv` and its `.coverage.tsv`, `.ids.tsv`
  and `.candidates.tsv` sidecars.
- Fix: set `MW_DATA` to the English `Data Files`; a crash names the record.
- Keep: none.
- Rule: no entry; see the module docstring.

### `lint`

- Guards: names and prose against the term store: each English form takes
  its settled Spanish form; also a lowered person's name and a name over
  its list's pixel budget. On a mod layer, its own Spanish (its store's
  strings but script literals, and each `names` row once) against every
  ancestor's terms and its own; a `names` row fits the narrowest list
  among the records the last build gave it, and an own entry its own
  record's (`tools/mods/widths.py`); a string it takes from an ancestor
  is judged in that ancestor's run. A mod layer's own name that shares its
  Spanish with another English name of the layer or its ancestors, in one
  family, is a name issue (`tools/terms/glossary.py#shared_spanish`); a
  record the layer renames is judged by its new English alone (TOOL-0916).
  A term's `matching.wrong_spanish_forms` ("la factor") fails where its
  English matches, though the text holds an accepted form. On the root
  layer, the legacy term ledger must still match its archive and name live
  terms that keep each row's English and note (`tools/terms/ledger.py`).
  Name mentions (`tools/terms/name_mentions.py`), report-only: a record's
  name in the layer's dialogue lines and books whose Spanish holds none of
  its forms, the names those of the layer's load order; a mod layer's run
  also judges its ancestors' prose against names only it gives ("an
  ancestor's prose renders this name row otherwise").
- Report: `just lint <layer> --explain` prints why each finding fires; on a
  mod layer, `python3 -m tools.terms.glossary check --layer <layer> --explain`.
  The name mentions print one `name-mentions: miss` line each and a
  `name-mentions:` summary with their count and time, on stderr; they never
  fail the run. `--explain` adds the `lenient` passes. To gate them, the
  runner's `lint` metrics (`tools/checks/runner.py#metrics`) would count the
  misses and stale keep rows from that summary, and the layers' keep files
  would first take a row, or the text a fix, for each miss and lenient pass
  left; the cross-layer misses wait on the owner.
- Fix: edit the text; `just lint-fix [layer] [--dry-run]` rewrites name
  fields to the glossary form. Read `just term <form>` first. A mod layer's
  text is fixed through `just batch-apply --layer`, a name in its `names`
  table. A name mention: the text, or the record's name where the record
  holds the slip (DEC-0052).
- Keep: an entry in the term's `exceptions` array in
  `layers/<layer>/terms/collection.json` (term, direction, record, field,
  topic), or a sense rule (`matching.excluded_english`) for a whole class;
  a rule, or a reservation's required English form, for a mod layer's
  text only stays in the term's own collection and names that layer as
  its `scope`, so only that layer's run judges it (TOOL-0822);
  a name a shorter term's form matches in another sense takes a term of
  that sense whose `matching.narrows` names it (TOOL-0669);
  a lowered name takes a `layers/<layer>/tables/proper-nouns.tsv` row. A
  mod layer's exception takes the mod layer as `scope`, in the collection
  of the layer whose term it excuses; only the mod layer's run judges it.
  A layer beneath's exception on the same record, field, topic, term and
  direction covers the mod's own text of it too, and stays that layer's to
  judge. A name takes no exception, save a mod layer's own, on the one
  record (a `names` row is `names:<kind>:<English>`) and the one term it
  excuses, with a plain reason; one starting with a DEV id names a live
  entry of that layer's `DEVIATIONS.md`.
  Names that share their Spanish on purpose take a
  `layers/<layer>/keep/shared-names-keep.tsv` row (family, spanish, the
  group's English joined by ` | `, note), pinned to that English.
  A name mention that is no fault takes a
  `layers/<layer>/keep/name-mentions-keep.tsv` row (kind, record, english,
  pin, note): `sense` with record `-` and a Python pattern the English
  matches for a name in another sense, or `record` with the text as
  `Type:id` and the name's Spanish as the miss prints it, so a rename
  leaves the row stale.
- Rule: TOOL-0080, TOOL-0459, TOOL-0651, TOOL-0666, TOOL-0669, TOOL-0671,
  TOOL-0693, TOOL-0740, TOOL-0790, TOOL-0822, TOOL-0843, TOOL-0916.

### `cell-names`

- Guards: `layers/core/tables/cell-names.tsv`, the name the player sees
  for each cell, region and the default exterior name by its English
  name: its format, each key spelled as the last master record spells
  it, no key twice, values the `.cel` file can carry, the sort order, and
  no two cells or regions showing one name. The build writes core's
  `.cel` files from the table (`tools/tree/cel_files.py`), and `spell`,
  `variety`, `typography`, `bookart`, `glyphs` and `just changed` read
  its Spanish names through `tools/tree/cell_table.py` (plan/261112-1915).
  On a mod layer, its own `layers/<layer>/tables/cell-names.tsv`, which
  pack writes to its overlay's `.cel`: the same format, values and order;
  each key a name the mod's last record gives an interior, a named
  exterior or a region that no master spells (core's `.cel` loads first
  and wins its key) and no other layer's table keys; no value that a
  master's cell, an unrenamed name of the mod, another row or a key of
  the layer already shows (`tools/tree/cell_names.py#mod_lasting`). On
  every layer, each part of its own cells' names (split at ", ") shows
  one Spanish part along its chain, as the chain's tables show the cell
  (a cell with no row shows its English): a part the layer shows two
  ways, or one way no ancestor shows while one shows the part, fails; a
  cell split otherwise in Spanish is counted, not judged
  (`tools/tree/cell_parts.py`). A mod layer with no table has only its
  parts judged. A mod layer's `cells` batch (`tools/mods/cells.py#judge`)
  holds the rows it would write to these rules in its dry run: the whole
  table's, save findings it had before, and the part rule on the parts of
  its own cells, among the cells that have a row or an answer. A test or
  holding cell (`TR_HOLD_`) takes no row and is judged in no part; a
  mod layer's door, travel line, AI package, line or script that reaches
  a holding cell fails (`hold`, `tools/mods/cells.py#hold_problems`).
- Report: the log counts the cells split otherwise.
- Fix: edit the row; a rename is a row edit, never a record edit
  (DEC-0634). A `part` finding takes the part the chain shows. A cell
  that keeps its English is an English answer in a `cells` batch, which
  writes its `cell-names-kept` row (cell, note); the row goes stale once
  the cell is gone or has a row.
- Keep: `cell-parts-keep.tsv` (cell, part, spanish, note): a cell's part
  that differs in kind (DEC-0631); spanish is the exact part judged, so
  an edit leaves the row stale. A child showing a kept form needs its own
  row. Where the layer's rows keep every form, one needs none: of the
  forms the ancestors show, the one most of the layer's cells show; if
  they show the part but none of those forms, every row is needed; if
  they do not show it, the layer's commonest (`cell_parts.py#settle`).
  A script that names a holding cell yet moves no player there is a
  `hold-keep.tsv` row (script, code, note), the code's fingerprint the
  finding prints.
- Rule: TOOL-0630, TOOL-0635, TOOL-0650, TOOL-0686, TOOL-0689.

### `typecheck`

- Guards: an item name keeps its kind ("Ring" is no "Túnica").
- Report: none.
- Fix: rename the item. A rendering the project accepts for a kind goes in
  `tools/terms/typecheck.py#KINDS`.
- Keep: none.
- Rule: DEC-0156.

### `build`

- Guards: each plugin joins and converts to an `.esp`, with its `.top`
  and `.cel` files; a cell-names row the reader cannot read fails it. A
  mod layer's build first holds its Spanish Lua catalogs to the English
  ones its pin holds, as `l10n` does core's, a draft's too
  (`tools/mods/catalogs.py`); a context of the layer's own, the TR set's
  in-game warning's (`tools/mods/guard.py`), to the `en.yaml` beside it,
  which may not be a pinned context's.
- Report: `out/<layer>/`.
- Fix: the failing step names the file; fix its JSON or the table row by
  hand.
- Keep: none.
- Rule: TOOL-0358, TOOL-0775.

### `headers`

- Guards: each Spanish plugin's header masters every English master up to
  its own and every Spanish plugin loaded before it, so the engine refuses a
  wrong load order and the Construction Set reads its references right;
  and that each is a master file, so vanilla resolves references into it.
  A mod layer's shipped header names the English mod's masters, some of
  the parent's plugins in load order, then the English mod at its pinned
  size.
- Report: none.
- Fix: edit `masters` or `file_type` in
  `layers/<layer>/plugins/<plugin>/00_Header.json`; for a mod layer,
  rebuild it (`just build <layer>`), whose header
  `tools/mods/overlay.py#records` writes.
- Keep: none.
- Rule: TOOL-0559, TOOL-0561, TOOL-0613.

### `id-case`

- Guards: no id of the layer's records matches another id, its own or of
  a layer it loads on, under `str.lower` and not under the engine's fold
  (`tools/tree/fold.py#engine_fold`): "Órdenes" beside "órdenes". While
  it passes, a tool that joins one record's id to another's by
  `str.lower` joins them as the engine does. It does not hold a mention
  of an id in a table row, a script or a text.
- Report: each pair names both ids and their files.
- Fix: rename one of the two ids; for a topic,
  `tools/edit/rename_topic.py`.
- Keep: none.
- Rule: TOOL-0642.

### `script-lines`

- Guards: no Script or DialogueInfo script line is longer than the
  Construction Set compiles, so vanilla runs the whole line.
- Report: none.
- Fix: shorten the line, or split a MessageBox in two.
- Keep: none.
- Rule: TOOL-0560.

### `script-compile`

- Guards: every Script and dialogue result a build's own plugins win
  compiles under OpenMW's grammar (`danmw-inspect compile`) where the
  English record it came from compiles: core's build with its errata,
  each mod layer's build, and the mod layers' erratas over the whole set
  (a set head's run: its set's on core). A record with no English
  source, or two, fails.
- Report: the log names each failure's record, line and reason; a
  record whose English is refused too is listed as `reported`, not gated.
- Fix: repair the Spanish line (a lost quote, a mistyped argument). A
  record with no source: see `tools/checks/script_compile.py`.
- Keep: none. An English refusal danmw should accept is the owner's
  call, in danmw.
- Rule: TOOL-0584, TOOL-0617.

### `merge-order`

- Guards: our dialogue merge (`tools/mods/merge.py`), which the mod checks
  and the generator rest on, leaves the topics and each topic's live
  lines in the order OpenMW does (`danmw-inspect order`): core's build,
  each mod layer's, and the whole set with every errata (a set head's
  run: its set's on core), read from the built plugins.
- Report: each difference names the build, the topic and the first line
  where the two orders part.
- Fix: a fault in `tools/mods/merge.py`, never in the records; see its
  docstring for the engine source it models.
- Keep: none.
- Rule: TOOL-0586, TOOL-0617.

### `link-oracle`

- Guards: `tools/tree/protect.py`, the copy of OpenMW's topic matcher
  that every link check asks, links each spoken line as the engine's own
  matcher does. The engine's side is its source, built unmodified from
  `references/openmw` and seeded with every Dialogue id of the layer's
  load order (`tools/links/link_oracle.py`), and it loads each built
  `.mrk` through the engine's own reader. It needs the reference tree
  and a C++ compiler, and fails without them or without a `.mrk` a layer
  has rows for.
- Report: each difference names the line and each match only one side
  makes. The summary counts the lines compared; none is a failure.
- Fix: a fault in the copy or in how a link check seeds it, with a test
  in the same commit; never a keep row. A line that then links
  differently goes to the owner. A copy that is right means a non-topic
  id (a Voice or Journal id) takes a topic's span in that line: reword
  the line or mark the link.
- Keep: none.
- Rule: TOOL-0641, TOOL-0722.

### `spell`

- Guards: hunspell es_ES knows every word of the layer's Spanish. Cell
  names come from the layer's `cell-names` table, not from Cell records
  (`tools/tree/cell_table.py`). On a mod layer, a word its English holds
  and en_US rejects is a kept name and passes; an English word en_US knows
  does not. A file name or web address is no word. On every layer, a verb
  form es_ES knows with one or two attached pronouns passes when its
  written accent obeys the stress rules (`tools/checks/enclitic.py`).
- Report: `tmp/<layer>/spell.tsv` (word, count, kind, suggestions,
  examples). It needs `nix` on PATH. An attached form with a wrong accent
  ("duplicate") is kind `accent`, its right form the suggestion.
- Fix: edit the text; many words at once with `just replace <fixes.tsv>`.
- Keep: a researched word in `spell-allow.txt` (`word # reason`, inherited
  down the layers; a diminutive or a form the rule leaves out still needs
  one); a record no player reads in `spell-skip.txt`; a
  deliberate misspelling in `spell-nofix.txt` (`Type:id # reason`, and no
  script edits it).
- Rule: TOOL-0369, TOOL-0779, TOOL-0782, DEC-0003, DEC-0331.

### `variety`

- Guards: no peninsular usage (vosotros, coger, vale...) or other
  regionalism (DEC-0039: the Mexican "seguido" for "often") is left, cell
  names read from the `cell-names` table. A word the record's English
  holds (a name, foreign text) is not one.
- Report: `tmp/<layer>/variety.tsv`, which `just batch-extract` reads.
- Fix: a batch pass or a hand edit. A new peninsular or regional word is a row of
  `variety-lexicon.tsv` (pattern, note).
- Keep: `variety-keep.txt` (`Type:id # reason`), only for the archaic or
  sacred register; it keeps only that register's hits. Its stale rows do
  not fail: the file is also the list of records no script edits, and only
  the owner removes a row.
- Rule: DEC-0039, DEC-0075, DEC-0506, TOOL-0505, TOOL-0770, TOOL-0773.

### `glyphs`

- Guards: the shipped default font draws every character the text uses,
  the `cell-names` table's Spanish cell names included. A dialogue line
  reads as drawn: its markers by name, but a quest name or a Voice
  subtitle with its marks.
- Report: none.
- Fix: replace the character; a new font or coverage table comes from
  `just font`.
- Keep: none.
- Rule: TOOL-0374, TOOL-0816.

### `bookart`

- Guards: the scroll-map table: labels name places (cells from the
  `cell-names` table, regions, topics, place terms) at a legible size and
  stay on their original map, each map has its texture and a book tag that
  fits. Needs `MW_DATA`.
- Report: none.
- Fix: edit `layers/core/tables/bookart.tsv`; redraw with
  `nix develop -c python3 -m tools.build.bookart` (needs `MW_DATA`).
- Keep: none.
- Rule: TOOL-0517, TOOL-0540.

### `typography`

- Guards: the written form: inverted marks, spaces, invisible characters,
  quotes, dashes, the capitals the logs lower ("daedra" and "aedra" among them), numbers, gold sums, months,
  "Lord", placeholders and book tags against the English, single-quoted
  speech, "Firmado," before a break, the fixed calques of the
  `calque-lexicon.tsv` table (inherited; a row may also require the
  field's English, as "por el día" does "for the day"), and the name rules (one spelling per name, a Book series
  numbered as its English). `tools/checks/typography.py` lists them.
  Cell names come from the `cell-names` table, not from Cell records.
- Report: none.
- Fix: edit the text; for a `calque` finding, by its row's note. A new
  fixed calque is a `calque-lexicon.tsv` row (id, pattern, english, note)
  with a test in `tests/test_typography.py`.
- Keep: `typography-keep.tsv` (rule, record, note); one row excuses every
  finding of its rule in the record, in a mod layer's batch apply too. A
  place name whose generic keeps its capital everywhere ("Montaña Roja")
  joins `tools/checks/typography.py#KEPT_PLACES` instead, and a name
  that holds "Daedra" ("Posada del Daedra Muerto") joins
  `tools/checks/typography.py#KEPT_CLASS_NAMES`.
- Rule: TOOL-0464, TOOL-0500, TOOL-0711, TOOL-0772, TOOL-0823, TOOL-0824, TOOL-0825, TOOL-0851, TOOL-0865, TOOL-0878, DEC-0030, DEC-0049, DEC-0840, DEC-0841, DEC-0862.

### `l10n`

- Guards: the engine UI strings in `layers/<layer>/assets/l10n/<Context>/es.yaml`
  against OpenMW's pinned English: keys, order, YAML and ICU placeholders.
  A mod layer's catalogs, for its mod's Lua contexts, are its build's.
- Report: none. Warnings are recorded, not gates.
- Fix: edit the YAML; refresh the English with `just fetch-references`.
- Keep: `tools/checks/l10n_check.py#RETIRED`, the keys a newer OpenMW
  dropped and a supported older one still shows.
- Rule: DEC-0145, TOOL-0920.

### `linkmap`

- Guards: every link of every spoken line is declared in `links.tsv`, and
  every declared row is still made. Core also checks that a topic rename
  would preserve the manifest's format and row order
  (`tools/links/linkmap.py#map_text`). On a mod layer it walks the whole game
  with the plugin, the parent's lines included, against the English game
  with the mod; the layer's own file declares what the mod makes of a
  parent's line, and only its own rows go stale
  (`tools/links/linkmap.py#mod_check`). Every topic links only where a
  line marks it `@form#` (DEC-0720, C7): a link row with no marker is
  unreachable, and a marker with no link row undeclared. A line marks
  each declared topic as many times as its row's `count` says (rule M,
  `tools/links/linkmap.py#marker_counts`), else it is miscounted. A
  Topic response never marks its own topic (plan D4). A journal entry
  marks what its English entry links, by count (rule J,
  `tools/links/linkmap.py#check_journals`): an extra marker is
  undeclared, a missing whole-word one not-carried. A mod layer that
  loads after others also walks its game with them
  (`tools/links/linkmap.py#with_findings`), where each line and entry is
  the last layer's copy; such a finding says "in the game with <layers>",
  a spoken line's answers to the baseline (`with-spoken`), a
  `<layer>:<id>` row covers that layer's copy of an entry or line alone
  (TOOL-0881), and a `+<layer>:<id>` row covers the line only in a game
  that loads that layer (TOOL-0885); a `drop` row so written hides the
  row of its topic there. That game skips a row no actor can reach with
  its line, and every game calls a marker no actor reaches dead, not
  undeclared (TOOL-0886). A
  draft's ratchet holds its counts at 0 as a live layer's gate does
  (TOOL-0835). On every layer it also fails a marker that links in no game showing its
  text (rule 6, `tools/links/linkmap.py#marker_verdicts`), outside the
  dead markers and `with-spoken` findings its `keep/links-baseline.tsv`
  holds (docs/links.md#the-dead-marker-baseline).
  A mod layer's batch dry run also fails a
  marker, in a spoken line or a journal entry, whose topic neither the
  line's speaker nor its quest offers (`tools/links/reach.py`): such a
  marker usually opens another quest's topic. A marker of a topic the
  line's English owes passes it (`tools/links/linkmap.py#EnglishLinks.owed`).
- Report: `tmp/<layer>/linkmap/`.
- Fix: follow the note at the top of `docs/links.md`: reword, or edit the
  rows of `layers/<layer>/links.tsv` by hand; never reseed. For many
  unreachable or stale rows at once, `python3 -m tools.links.linkmap prune
  --layer <layer>` deletes them. A row a game below the layer needs is no
  finding (`tools/links/linkmap.py#needless`), and a row no modelled
  actor can say is unjudged; a line that lost a link another line still
  makes stays a finding for the text (`#text_fault`), as does a parent's
  link lost on a line whose text the mod layer writes (`#own_loss`). A miscounted line:
  mark the topic as often as the row says, or give the row the line's
  count (a batch item's `links_new` `count`). A journal entry's row is
  written by hand: a noted `link` row with the entry's count for an extra
  marker, a noted `en-accident` or `en-drop` row for a missing one. A batch keeps
  the file itself (`links_new`); `rename_topic.py` moves its rows. A
  marker the batch dry run finds unoffered is dropped, and a spoken line
  declares its English link `en-accident`. A dead marker is stripped to its plain word,
  the prose unchanged, or its speaker given the topic, and the repair
  recorded with `python3 -m tools.links.linkmap check --layer <layer> --baseline`.
- Keep: a `links.tsv` row: `link`, or `en-accident`/`en-drop` (note
  required); for a dead marker, `keep/links-baseline.tsv`. An unoffered marker the line
  means: the record's note (the item's `rationale`) names it, `@form#`,
  and says why.
- Rule: TOOL-0301, TOOL-0325, TOOL-0652, TOOL-0712, TOOL-0722, TOOL-0733,
  TOOL-0764, TOOL-0765, TOOL-0771, TOOL-0778, TOOL-0809, TOOL-0830, TOOL-0832,
  TOOL-0833, TOOL-0835, TOOL-0847, TOOL-0848, TOOL-0869, TOOL-0884,
  TOOL-0885, TOOL-0886.

### `linkmap-learnable`

- Guards: every topic the English makes learnable stays learnable in
  Spanish: some line or AddTopic teaches it. It does not check that the
  teaching line is the one the English uses, which DEC-0300 asks. An
  English link under an `en-accident` row of `links.tsv` teaches
  nothing (`tools/links/linkmap.py#en_accident`), on a draft and a live
  layer alike.
- Report: `tmp/<layer>/linkmap/`.
- Fix: mark the topic in the line the English uses. An AddTopic or a
  keep row is no fix. A topic the English teaches only by accident (a
  name, say) takes an `en-accident` row on each such line, with its note.
- Keep: an `en-accident` row of `links.tsv`. An AddTopic its English
  record writes for an id no English topic has is no finding (TOOL-0781).
- Rule: DEC-0300, TOOL-0778, TOOL-0781, TOOL-0835.

### `topics`

- Guards: `topics.tsv` pairs every Spanish topic with its English one; no
  Spanish id joins two English topics unless it is a declared fold. No
  topic id the layer's last release shipped leaves the registry
  (`shipped`): OpenMW drops a renamed id from old saves. A mod layer runs
  only this rule; a layer that never shipped is exempt.
- Report: `tmp/<layer>/topics.tsv`. Heuristic warnings are ratcheted.
- Fix: rename with `tools/edit/rename_topic.py`, which rewrites the row;
  an unsettled pairing is a hand edit of the row. For `shipped`, rename
  back to the shipped id and show the new word through a phrase-forms
  row (plan 261210-2200 D5), or allow the drop in the keep file.
- Keep: a fold is a row whose note is `<DEV id>: <why>`. A topic one
  master ships twice keeps one of its rows without a Spanish id; it takes
  the id of the row citing the same DEV id (`fold-target` fails none or
  two). A mod layer folds a topic its mod adds into one the parent holds
  by such a note on its own row; the build refuses the row without it
  (tools/mods/renames.py#Maps.folds). A shipped id may go by a `shipped-topics-keep.tsv` row (topic,
  note); a row that allows nothing is `stale-keep`.
- Rule: TOOL-0488, DEC-0176, TOOL-0730, TOOL-0874.

### `coverage`

- Guards: every live English field has Spanish, and every Spanish field
  has an English original.
- Report: `tmp/<layer>/coverage.tsv`.
- Fix: translate the field, or add the Spanish override.
- Keep: `coverage-keep.tsv` (side `en`/`es`, type, id, field or `*`, note):
  a twice-shipped entry, a Spanish-only record, a dead script.
- Rule: DEC-0178, DEC-0202.

### `esm-reverts`

- Guards: every non-text value equals the GOG masters, save the excuses
  the code makes, each tied to a DEVIATIONS entry; every info's `prev_id`
  and `next_id` names an info of its topic. Every cell value (speaker
  cell, cell filter, script cell argument, door, travel and AI cell)
  equals the master's in the same slot. Core's plugins hold no Cell,
  PathGrid, Landscape or Region record and no `sDefaultCellname` or
  `sStartCell` setting, even one equal to its master; a mod layer's
  equal its source's. Core's hold no number GameSetting either (DEC-0202). No layer renames a cell (DEC-0634, TOOL-0635).
  A mod layer's line it splits by speaker sex itself, and its copy, are
  held to the source line with exactly the sex the row gives each
  (TOOL-0895).
- Report: none.
- Fix: put the master's value back. A base-game slip is an errata row,
  never a core edit. A `(link)` finding takes the English master's link
  for that info. A cell finding (`.speaker_cell`, `(cells)`,
  `.destination.cell`, a travel or AI `.cell`, a mod layer's cell or grid
  `.name` or `.cell`) takes the master's value; a `<held>` record leaves
  core's plugins. The Spanish name is the cell's `cell-names` row.
- Keep: `esm-drift-keep.tsv` (type, id, field or `*`, note `<DEV id>:
  <why>`).
- Rule: DEC-0348, TOOL-0478, TOOL-0486, TOOL-0562, TOOL-0633, TOOL-0895.

### `dupes`

- Guards: no Spanish line beside a surviving English one on the same
  filters, and no renamed topic beside a live English original.
- Report: `tmp/<layer>/dupes.tsv`.
- Fix: reuse the master's info id; a topic rename by
  `tools/edit/rename_topic.py` writes the DELETED stub.
- Keep: `dupes-keep.tsv` (kind `line`/`topic`, topic, id or `*`, note).
- Rule: DEC-0178.

### `twins`

- Guards: one English line reads one way: per speaker, else per Spanish
  topic (Voice topics apart), script literals by their English, and lines
  that differ only by a race name or in format; on a mod layer also its
  journal entries and quest names, by their English across journals, with
  each English sentence two entries of one journal share after the same
  sentence (an entry that extends another), and
  its books, by their English across the books of the layer and its mod
  ancestors. A mod layer's batch dry run holds a run's own copies to the same rules
  before anything is written: each chunk against every other chunk of
  the `apply-each` call and the layer's records (`tools/mods/copies.py`).
  The dry run alone also holds one character's lines together across its
  speaker ids, format twins among them, lines with no speaker id across
  topics whose filters are identical and pick their speakers, and one character's English
  sentence inside lines whose English differs, where both sides split
  into sentences that pair. A
  literal that quotes someone ("Simine says, '...'") counts as no
  speaker's: each quoted sentence must read as one of the characters who
  say it. It prints each member's text as stored, markers included.
- Report: `tmp/<layer>/twin-drift.tsv`, `-speakerless`, `-literals`,
  `-races`, `-formats` and a mod layer's `-journals` and `-books` beside it. Every
  count is ratcheted at 0.
- Fix: give every copy one wording, set by the English and the terms.
- Keep: `twins-keep.tsv` (kind, who, en, variants, note). Kind `speaker`:
  who is the speaker id; `topic`: who is the Spanish topic id of a group
  with no speaker, Voice groups included; `literal`: who is `any` (or
  `any [PcSex 1]`); `journal` and `book` (a mod layer's): who is `any`; `character`
  and `sentence` (the dry run's alone, never stale): who is the character
  the message names, en the line or sentence. Kind `filter` (the dry run's alone): who is
  the filter set the message names.
  Copy who, en and variants from the report; variants
  is the wordings accepted, sorted and " || "-joined; a row also matches a
  hypertext group with its markers read as names (TOOL-0806), so a rewording leaves the row stale. A word pair the two halves of a
  speaker-sex split may differ in is a `twins-sex-words.tsv` row
  (masculine, feminine, note).
- Rule: DEC-0258, DEC-0455, TOOL-0453, TOOL-0501, TOOL-0503, TOOL-0550, TOOL-0733,
  TOOL-0735, TOOL-0736, TOOL-0739, TOOL-0741, TOOL-0758, TOOL-0772, TOOL-0786,
  TOOL-0787, TOOL-0891.

### `choice-period`

- Guards: each Choice button ends as its English ends: no final period
  where the English has none, and an end mark where it has one.
  "Olvídalo." always keeps its period. A mod layer checks the buttons its build
  writes.
- Report: none; the log names each label as `<why>\t<Type:id>\t<en>\t<es>`.
- Fix: drop or add the period in the label and in every copy twin drift
  holds to it, then refresh the player-sex hashes of the lines it changes.
- Keep: none; a button no English decides joins `EXEMPT` in
  `tools/checks/choice_period.py`, by an owner's decision.
- Rule: DEC-0454, TOOL-0802.

### `player-sex`

- Guards: each line split by player sex has its twin `<id>F` in place, with
  the right filters and order, and neither half changed since the pair was
  accepted. An accepted twin rewords only what her sex asks: the same %PC
  tags and sentences as its male line, and fewer than three words added
  or dropped beyond the gendered ones, a `twins-sex-words` row and the
  rewording around a rank or race tag (`player_sex.py#divergence`).
- Report: none.
- Fix: edit the other half to follow, then accept the pair with
  `python3 -m tools.checks.player_sex sync <id>...`; `reslot` moves a
  clashing PcSex slot; `unsplit` undoes a pair.
- Keep: a pair whose halves must read the same takes a note starting
  `identical:` in `layers/<layer>/tables/player-sex-pairs.tsv`; one whose
  twin must reword more takes a note starting `reworded:` there, or, for a
  pair a mod layer splits itself, as its twin's store `_note`, the donor
  layer's where the twin takes its text. A note that no longer applies
  fails.
- Rule: DEC-0388, TOOL-0389, TOOL-0828, TOOL-0913.

### `player-sex-scan`

- Guards: every spoken line has a current verdict in
  `player-sex-reviewed.tsv`; an edit to a judged line makes it unreviewed.
  The candidates (twin verdicts not yet split) are ratcheted. A
  `full-slots` verdict (a line kept whole for want of a slot, DEC-0390(4))
  fails once its line as built tests PcSex, leaves a slot index free, or
  plays no published clip that says its text. A mod line that takes the
  Spanish of its parent's lines on its clip takes their verdict while every
  donor's row is current for its text and Choice labels and all agree, and
  then its own row is stale. When the donors give no verdict (a donor in a
  layer with no table, such as tamriel-data), its own row judges it if
  that row's hash is current. A row's hash covers the shown text, so a
  marker is no edit (TOOL-0804). A line whose shown text a layer named in
  `[mod] donors` judged takes that verdict; an own row that repeats it is
  refused, and `python3 -m tools.mods.generate prune --layer <layer>`
  deletes it. One kept whole over donors the parent splits
  keeps its own `full-slots` row. On a mod layer, the scan and every
  verdict command read the build, and rebuild its stale records first, so
  a verdict after an edit needs no `just build`.
- Report: `tmp/<layer>/player-sex-candidates.tsv`; the log names the
  unreviewed lines and the full-slots verdicts that do not hold.
- Fix: judge each named line with
  `python3 -m tools.checks.player_sex_review none --ids <id>[@<topic>]...
  --source editor --note "<why>"` or `... twin --ids ... --words <words>
  --shape <shape> --source editor --note "<why>"`, or `... full-slots --ids ...
  --source editor --note "<why>"`, which refuses a line the verdict does
  not hold for; many lines go through
  the `.claude/workflows/sweep-player-sex.js` workflow. A full-slots verdict
  that no longer holds wants the split, or a fix to the line or its clip. A candidate is split
  with `python3 -m tools.checks.player_sex split <in.tsv>`.
- Keep: the verdict table is the record; never type a row by hand.
- Rule: TOOL-0424, TOOL-0463, TOOL-0738, TOOL-0747.

### `speaker-sex`

- Guards: no spoken line a woman can say describes its speaker in the
  masculine. The count is ratcheted. On a mod layer it gates at 0 and
  judges the lines the plugin writes, and every parent line, in any
  topic, that a woman reaches only once the plugin loads: a finding of
  that kind ends with the women who now reach it. A Local filter passes
  when the speaker's script declares the local, as `danmw-inspect locals`
  reads the build's whole load order, English masters included; so it
  reads the built plugins and `MW_DATA`.
- Report: none.
- Fix: reword neutrally, or split the line into a Male line and a Female
  copy by hand. A parent line a mod lets a woman reach is fixed in the
  mod layer, never in core: a `speaker-split` row of the layer's
  `overrides.tsv` (`python3 -m tools.mods.overrides rows --change
  speaker-split <id>@<English topic>`) ships the line filtered Male and a
  Female copy `<id>W`, whose Spanish is the layer's own store entry
  (TOOL-0783). A line the mod writes takes an `own-speaker-split` row
  instead (`--change own-speaker-split <id>@<English topic>`): the same
  split of the mod's own record (TOOL-0895).
- Keep: `speaker-sex-keep.tsv` (id, Spanish topic, spanish, note) for a
  line whose words are about someone else; spanish is the exact text
  judged, and an edit leaves the row stale.
- Rule: DEC-0274, TOOL-0462, TOOL-0550, TOOL-0581, TOOL-0585, TOOL-0783, TOOL-0892,
  TOOL-0895.

### `named-sex`

- Guards: a title before a name agrees with that NPC's sex ("la monja
  An-Deesei"), and its article agrees with the title ("el maestra X"),
  in the layer's own dialogue lines and books. The NPCs are those of the
  layer's own load order. A span that names no NPC is judged only where the
  English titles that very name with the other sex. A DEC-0013 loan
  ("Lord Ofelia" for a woman) passes where the English puts the same word
  before the same person. A gate at 0 on every layer.
- Report: none.
- Fix: the title and its article in the line; a rank takes its feminine by
  DEC-0445, and a term whose rank gains one lists it among its forms.
- Keep: `named-sex-keep.tsv` (record as `Type:id`, topic or `-` for a
  book, span, note) for a title that is right: a code name, a ship. span is the exact Spanish judged, and an
  edit of it leaves the row stale.
- Rule: DEC-0013, DEC-0445, TOOL-0842.

### `voice-text`

- Guards: every voiced line says the text of the Spanish clip it owns;
  twins of one recording read the same, and so do lines of any topic on
  one sound path (cries and no-speech clips excused); every provenance
  entry has a known shape. A Say's clip says its subtitle, or the
  MessageBox a `box-says` row links it to. On a mod layer it reads the
  built records, and each of the layer's clips sits on a path it owns.
- Report: each problem prints the command that fixes it.
- Fix: the text wins: `just voice-drop [layer] <info-id|clip>...` deletes
  the clip and its provenance entry, and the line plays English again.
- Keep: `voice-text-keep.tsv` (id, clip, note), only for a mismatch the
  owner chooses to hear.
- Rule: DEC-0399, DEC-0415, TOOL-0543, TOOL-0567, TOOL-0606, TOOL-0780.

### `voice-pronunciations`

- Guards: every row of `layers/core/voice/pronunciations.tsv` has all three fields,
  changes its word, is the only row for its written form, and names a
  word some voiced line says.
- Report: none.
- Fix: edit or delete the row.
- Keep: none.
- Rule: TOOL-0558.

### `unscripted`

- Guards: every row of `layers/core/voice/unscripted.tsv` names a file of
  the English `$MW_DATA/Sound/Vo` tree that no record or Say line plays,
  once, with its english, spanish, english_source and plays filled. On
  the root layer, every English clip no record plays has a Spanish clip,
  a row or a no-speech mark, since voice-ui lists none of them and the
  README bar counts them missing. Needs `MW_DATA`. `spell` and
  `typography` read its Spanish, located as `Unscripted:<path>`.
- Report: none.
- Fix: edit or delete the row. A clip a record plays takes its text from
  the record, or from a `said.tsv` row (DEC-0538): move the words there.
  A clip no record plays and nobody will voice gets a provenance entry
  with tool `none` and reason "no record plays it".
- Keep: none.
- Rule: TOOL-0598.

### `box-says`

- Guards: every row of `layers/<layer>/voice/box-says.tsv` names a script
  whose Say of the clip follows a MessageBox in its block, in the English
  masters and the Spanish plugins, once, with its note filled; one clip
  speaks one box, and no dialogue line plays it.
- Report: none.
- Fix: edit or delete the row. A clip a dialogue line plays takes that
  line's text; a clip no record plays takes `unscripted.tsv`'s.
- Keep: none.
- Rule: TOOL-0606.

### `videos`

- Guards: every row of `layers/core/video/videos.tsv` names a video under
  `$MW_DATA/Video`, once per line number, a start inside the video and
  after the line before, every field but the note filled, and a
  character that has a voice (TOOL-0611). Needs `MW_DATA` once the table has a row. `spell` and `typography` read its
  Spanish, located as `Video:<video stem>/<line>`.
- Report: none.
- Fix: edit the row.
- Keep: none.
- Rule: TOOL-0599.

### `characters`

- Guards: every default and borrow in `layers/core/voice/characters.json`
  names a character, a borrow is one hop, every id is a whole number from
  1, every character has a name, and every `character` of a `voice-tones`
  row, in core and each mod layer, names a character with a voice and
  writes its direction in `tools/voice/tones.py#plain_direction`'s form.
- Report: none.
- Fix: the tools never delete a character, so a failure is a hand edit:
  undo it, or point the reference at another character in voice-ui. Any
  voice-ui write of the row normalizes a direction.
- Keep: none.
- Rule: TOOL-0611, TOOL-0790.

### `said`

- Guards: each row of `layers/<layer>/tables/said.tsv` names a live line
  and gives it English other than its master's; for a mod layer, each
  rewrite the mod makes on the master's recording is followed by a row or
  kept with why.
- Report: `tmp/<mod layer>/said-rewrites.tsv` (each rewrite and its
  verdict: said, kept or open).
- Fix: add or edit the `said.tsv` row (topic, id, english, source, note),
  or a `layers/<mod layer>/keep/said-keep.tsv` row (topic, id, the mod's
  english, note). A row on a line with a Spanish clip is the owner's.
- Keep: `said-keep.tsv`. Open rewrites are held by the ratchet.
- Rule: DEC-0538, TOOL-0539.

### `phrase-forms`

- Guards: every `@form#` link sits in a spoken line or a journal entry's
  body, and needs a row naming a live topic as the engine folds it only
  for a form other than its topic's id in some A to Z case; one rule for
  every layer's topics. Every marker opens the topic its own game gives it
  in every supported load order, and no row maps a form another loaded
  layer's row maps to another topic (I3 of
  `docs/plans/impl/261210-2200-core-markup-links.md`); no row goes unused.
  A marker or row may name no topic of its game only for a topic a layer
  outside its game declares that line links, in an order that defines it
  (DEC-0814); a row naming a reused id's dialogue declares that line alone.
  A mod layer ships its own rows as `<overlay stem>.top`. Its check judges
  its own rows and texts; a text its parent or a donor gives may also name a
  topic that layer's check accepts as absent.
- Report: none.
- Fix: edit `layers/<layer>/tables/phrase-forms.tsv` (phrase, topic, note).
- Keep: none.
- Rule: DEC-0388, DEC-0639, DEC-0720, DEC-0814, TOOL-0640, TOOL-0723,
  TOOL-0801, TOOL-0813, TOOL-0849, TOOL-0914.

### `errata-build`

- Guards: each layer's errata is built after the mod layers' builds:
  core's on core's plugins, a mod layer's on its chain (core, then each
  mod ancestor's overlay and its own), re-carrying each record of core's
  that its own overlay defines. Core's run builds the bundle's set's; the
  head of a set outside it (`tamriel-data`) builds its set's, and core's
  and the bundle's, which its `load-order` replays, rewriting those only
  when they changed, and judges no keep row stale
  (`tools/build/errata.py#errata_layers`, TOOL-0776). A member's own run
  holds its head's build, and both pack the overlays it masters. Each record's rows are
  judged together with its twin on its last definition in that chain:
  the record takes the rest of its fix, its rows already held
  are no-ops, or it yields whole (a mod changed part of the fix another
  way, so its version stands); a missing mod plugin fails it, and so do
  a row it cannot judge and too few free filter slots for a fix. Each
  row's `pfp` column must say how the build judges it on core and Patch
  for Purists alone: `same`, `differs` or `ours`; a stale or empty one
  fails it, the plugin still built.
- Report: `out/<layer>/<English name> - correcciones extra (es).esp`
  (`tools/layout.py#Tree.errata_plugin`); the log lists each yielded
  record with what its base holds and each record that took the rest of
  a fix its base held part of (a mod may have left the rest out on
  purpose), each stale `pfp` cell, and counts the rows by lead and by
  `pfp` value; a mod layer's lines start with its errata's name.
- Fix: a missing mod plugin: `just build <mod>` (a fresh clone first needs
  `just mod-fetch`); a refused row: see `errata`; too few slots: the
  owner rules the record (drop a row, or a keep row); a stale `pfp` cell,
  after a new row or a new PfP version: `just errata-pfp --write`, which
  rewrites only that column.
- Keep: `errata-keep.tsv` (type, id, topic, note): a record the owner
  lets yield for want of filter slots; a row whose record has room
  fails the build. `rename_topic.py` moves its topic with the log's.
- Rule: DEC-0534, TOOL-0556, TOOL-0617, TOOL-0645, TOOL-0776.

### `errata-base`

- Guards: from the log, without the build's judgment, for each layer's
  errata: each carried record differs from its base (its last definition
  in the layer's chain) only in its rows' parts and logged bits, holds
  each part fixed and adds filters in free slots; each record and twin
  the rules say to carry is carried and no other; each DIAL equals the
  topic's last definition; each cell holds only its last definition's
  name and DATA; the header masters the layer's chain alone. A cell
  reference a Cell row is on counts as a record (TOOL-0627). A set head's
  run judges its set's erratas, core's run core's and the bundle's.
- Report: none.
- Fix: a build fault: see `tools/build/errata.py#errata`.
- Keep: none.
- Rule: DEC-0534, TOOL-0535, TOOL-0617, TOOL-0627, TOOL-0645, TOOL-0776.

### `errata`

- Guards: every row's old value equals the English masters' and core's,
  and a plugin built from core plus the log differs from core only in the
  logged fields. Rows the errata yields to a mod are checked too. A Cell
  row names its interior as its last definition on core's chain spells
  it, core's record or else the last master's
  (`tools/build/errata.py#find_cells`, plan/261112-2155/D8). It is proved
  on the master's reference of the same object at the same place; its key
  is a MiscItem of the masters, and its reference is locked or trapped.
  Each cell value a row writes (a speaker cell, a Cell or NotCell
  filter's id; `tools/checks/errata.py#cell_values`) starts, ignoring
  case, a name a cell goes by in the masters or the layer's chain: a
  cell's, a Region's or `sDefaultCellname`'s
  (`tools/checks/errata.py#CellNames`), as the engine matches it.
- Report: none.
- Fix: edit `layers/<layer>/tables/errata.tsv`. A `cell` finding takes
  the English name the cell's last master gives it (DEC-0634).
- Keep: none.
- Rule: DEC-0431, DEC-0534, DEC-0626, TOOL-0633.

### `audience`

- Guards: one spoken line, one text, one audience by player sex in every
  shipped build, each with its erratas: core, core with each mod layer,
  and the bundle. A set head's run judges its set's lines: core, each
  member on its mod ancestors, and each with the erratas (TOOL-0776). A
  mod or the errata may flip a line's PcSex or SameSex filter while it
  keeps core's text, or change the sex of the NPC who says it.
- Report: each finding prints the line, its text and who hears it in each
  build.
- Fix: reword the line so it reads right to every player who hears it
  in every build, or split it by player sex.
- Keep: `audience-keep.tsv` (id, topic, spanish, note): the exact Spanish
  judged; an edit to the line leaves the row stale. `rename_topic.py`
  moves its topic.
- Rule: TOOL-0547, TOOL-0617, TOOL-0776.

### `pfp-leads`

- Guards: every errata row from a Patch for Purists lead has its row
  in `pfp-leads.tsv`, and back; a note's quote of Spanish ('...' with a
  Spanish-only character, or after "Spanish") is still in its line's
  current text or names its topic.
- Report: none.
- Fix: `python3 -m tools.pfp.leads diff|import` (see its docstring), or
  edit the table; a stale quote: re-read the lead against the line and
  quote its current text.
- Keep: none.
- Rule: TOOL-0471, TOOL-0551.

### `reasons`

- Guards: every judgment says why: each layer's errata rows have `wrong`
  and `evidence`, each pfp-leads row a note, each keep row its note (a
  record list's or word list's text after `#`, so each `spell-allow`
  word says why it is accepted). A dead cite in these files is the
  `cites` check's.
- Report: none.
- Fix: write the reason the judgment was made for; never invent one. Ask
  the owner when it is unknown.
- Keep: none.
- Rule: TOOL-0555.

### `notes`

- Guards: every record note is pinned to the text of the lines that show
  it (a dialogue line's as shown, so a marker is no edit, TOOL-0804), sits
  on its chain's original line, stays short and does not repeat a
  keep row's reason. A draft's ratchet holds its count at 0, as a live
  layer's gate does.
- Report: none.
- Fix: re-read a stale note against the text, then
  `just note pin <type> <id> [--topic T]`, `just note set <type> <id>
  <text>` or `just note drop <type> <id>`.
- Keep: none.
- Rule: DEC-0006, TOOL-0835.

### `digest`

- Guards: DIGEST.md cites every DECISIONS and TOOLING entry, and every cite
  names a real one.
- Report: none.
- Fix: add or update the entry's DIGEST line in the same commit.
- Keep: none.
- Rule: DEC-0447.

### `publication`

- Guards: the README and Nexus description give the pinned English mod
  versions. The Nexus instructions match the font and plugin order.
- Report: none.
- Fix: update the published text to match the pins and installation.
  Run `python3 -m tools.checks.publication` to check it without a build.
- Keep: none.
- Rule: TOOL-0616.

### `doc-paths`

- Guards: no live doc cites a path git does not track. Drafts under
  `docs/plans/wip/` may name future files. The gate checks an open plan
  when it moves to implementation.
- Report: none.
- Fix: correct or remove the path.
- Keep: none.
- Rule: TOOL-0369, TOOL-0867.

### `cites`

- Guards: every `DEC-`, `TOOL-`, `RUN-` and `DEV-` cite in a live file is
  one well-formed token naming a live entry, and a sub-item (`DEC-0390(4)`,
  `DEC-0390(4-6)`) names items its entry's Rule defines: an `(n)` that
  opens the Rule, a line or a sentence. Of a test it reads only the
  comments and docstrings, for dead and malformed tokens.
- Report: none.
- Fix: correct the token, reading the entry for the item meant;
  `python3 -m tools.edit.rename_cites` rewrites retired spellings.
- Keep: text between `<!-- history-note -->` markers is exempt, in a
  test's comments too.
- Rule: TOOL-0448, TOOL-0857.

### `deviations`

- Guards: each layer's `DEVIATIONS.md` holds well-formed, rising entries
  under its tag. A mod layer with nothing particular to it keeps none.
- Report: none.
- Fix: edit the layer's `DEVIATIONS.md`.
- Keep: none.
- Rule: TOOL-0485, TOOL-0619.

### `sizes`

- Guards: warns when session docs exceed their budgets
  (`tools/checks/sizes.py#over_caps`). An overage passes.
- Report: `just sizes` shows each overage.
- Fix: shorten where that helps the reader.
- Keep: none.
- Rule: TOOL-0448, TOOL-0867.

### `orphans`

- Guards: every evidence file, brief and plan is cited or belongs to an
  open plan.
- Report: none.
- Fix: delete the file in the commit that drops its last cite, or cite it.
- Keep: none.
- Rule: TOOL-0448.

## Mod-layer checks

A mod layer also runs, under its prefix, `build`, `esm-reverts`,
`cell-names`, `linkmap`, `linkmap-learnable`, `player-sex`, `speaker-sex`,
`named-sex`, `phrase-forms`, `player-sex-scan`, `twins`, `lint`, `spell`,
`typography`, `glyphs`, `variety`, `notes`, `said`, `script-compile`,
`merge-order`, `link-oracle` and `id-case` (TOOL-0484, TOOL-0492, TOOL-0539,
TOOL-0584, TOOL-0586, TOOL-0641, TOOL-0642, TOOL-0651, TOOL-0652, TOOL-0842).
Their entries above
apply. Its `build` generates the records (`tools/mods/generate.py`) and
stops on a missed lookup with the record named; a draft layer lists its
refusals in `tmp/<layer>/<plugin>.refused.tsv`. A new line or an AddTopic
of a topic the parent renames per master takes the row of the layer's
`split-topics` table (topic, record or `*`, spanish, note with the
English evidence); the build stops on a use no row
covers, a row no use needs, and an NPC who answers two Spanish ids of one
split (tools/mods/split_topics.py, TOOL-0646). An object's name with no
own entry and no partner takes the layer's `names` row (type, english,
spanish, note), a mod ancestor's, or core's one rendering; the build stops
on a row no record takes, a row that repeats or departs without a note
from what an ancestor or core gives, and an own entry on a name with no
`_note` that says other than its record would without it (its partner's
Spanish, else the shared source; tools/mods/names.py, TOOL-0649). A batch
writes such a name as the row, from one item per name and kind, and a
record that must differ as an own entry with its reason (TOOL-0659). Its
apply deletes each descendant's row that now repeats a row it wrote and
prints a `names: pruned` line per row; a row that repeats for any other
reason goes with `python3 -m tools.mods.generate prune --layer ID`, and
one that departs needs its note (TOOL-0746). A
row whose note starts `unseen:` keeps a developer's name no player sees in
English: no text gate reads it, and the build stops when a record that
shows it, or a holder of one, stands in the layer's or an ancestor's cells
outside the test cells, or a line's result names one (TOOL-0661). A kept
record whose mesh the game never draws may stand in a cell itself
(`tools/mods/names.py#HIDDEN_MESHES`, which lists only meshes shown hidden;
TOOL-0672). Such a
record keeps its other text in English too, and a source script that
names one stops the build unless a row of the layer's
`layers/<layer>/keep/unseen-keep.tsv` pins its code (TOOL-0663). The
run's build jobs are the layer's recorded rebuild: `build` runs only when
the records are stale (TOOL-0578), then seals their record, and passes unrun when they are
current; `pack` does the same for the plugin file (TOOL-0588), and
writes the overlay's `.cel` from the layer's `cell-names` rows (TOOL-0635)
and its `.mrk` from the layer's own `topics.tsv` and its English mod's
topics no row names (TOOL-0721, TOOL-0725). Outside a build, every reader
of the built records stops on a stale build and names `just build
<layer>` (`tools/mods/generate.py#current`, TOOL-0854).
`speaker-sex`, `script-compile` and `merge-order` read the plugin files,
and `link-oracle` the `.mrk`, so each waits for the pack of every mod layer
it loads (`tools/checks/runner.py#PACK_READERS`, TOOL-0728); the rest
read the records. Every one also waits for core's build, whose joined
plugins a mod's game loads (TOOL-0837). A job that waits for any failed job, `align` included,
is `not run` (TOOL-0582). A logic change is a row of `layers/<layer>/overrides.tsv`,
written by
`python3 -m tools.mods.overrides rows --layer ID --change CHANGE --note
'<DEV id>: why' [--write] ID...` (TOOL-0485); its change kinds are listed
in tools/mods/overrides.py, and a Script's `say-sound` row takes the
script's id (TOOL-0610). A line's filters, for the build and every check,
are the mod's with those rows applied (`tools/mods/renames.py#Maps.declared`,
TOOL-0918). The checks only a mod layer
has:

### `mod-source`

- Guards: the English mod file matches its pin in `layers/<layer>/mod/source.toml`,
  so does each other English file its `[files]` holds, such as a Lua
  catalog. Each master the pinned plugin's header lists
  is at the size its header records: another mod
  layer's English mod at that layer's pin `size`, a base game file at its
  size under MW_DATA (skipped when MW_DATA does not hold it).
- Report: none.
- Fix: place it with `just mod-fetch <layer> <file>`; a new version is
  pinned with `just mod-pin <layer> <file>` while the outgoing file is
  still in place, and only then fetched. The pin prints each string the
  version changes, adds or removes, with the outgoing English and Spanish,
  and keeps that report in `tmp/<layer>/repin/` for the review; `--dry-run`
  only prints. `--with l10n/<Context>/en.yaml` pins a file beside the
  plugin, and a re-pin hashes each again. Every reader keeps the checked records in
  `tmp/<layer>/mod-source-cache/`, named by the pin's, the dump's and the
  code's bytes; deleting the folder only costs the next load its time.
  A master at another size: pin the layers of one release together, or
  re-pin the master's layer to the version the plugin was built against.
- Keep: none.
- Rule: TOOL-0480, TOOL-0657, TOOL-0774, TOOL-0791, TOOL-0876.

### `pack`

- Guards: the plugin file in `out/<layer>/` is the layer's records with
  each parent plugin's size written into the header, converted by
  tes3conv; the records list those masters with size 0.
- Report: none.
- Fix: `just build <layer>` packs again, onto the parent's build; with
  current records it generates nothing. A missing parent plugin is built
  by the same command.
- Keep: none.
- Rule: TOOL-0588.

### `linkmap-below`

- Guards: nothing; a translation layer's run has one per game outside its
  set (the TR layers, in core's), each beside the others. It keeps the
  game's `tmp/<layer>/linkmap/below.json` while its record holds, and
  writes it otherwise, so the layer's `linkmap` reads it instead of
  computing each game in turn (`tools/checks/runner.py#below_jobs`).
- Report: `tmp/<layer>/linkmap/below.json`.
- Fix: it fails only on a crash; a game with no build, or a stale one,
  ends it with a note, and the reading `linkmap` stops on that game: run
  `just build-records <layer>` before retrying. For several stale games
  in one set, name its head to refresh them together (TOOL-0798).
- Keep: none.
- Rule: TOOL-0794, TOOL-0836, TOOL-0854.

### `mod-coverage`

- Guards: the layer's own strings and its plugin are complete and current:
  every visible string resolves, one record per source record. A layer
  that declares `[mod] leaves_to` answers for no record the later layer's
  English mod writes too (`tools/mods/shadow.py`). The
  shipped records write every record the English mod writes, live or
  deleted, save the lines of a topic they delete, each cell, reference,
  path grid, land or region the build holds as the mod does, and each
  other record but dialogue the build holds as the mod does that no core
  plugin writes; they write none of those; and they are the overlay of
  the built records. Each store file holds its records in canonical
  order and form (`tools/mods/store.py#unordered`). Coverage reuses a
  current non-draft build when the seal ties both records and strings
  to the generator's bytes (TOOL-0592). It always checks the overlay.
- Report: the refusal and strings reports beside the built JSON in
  `tmp/<layer>/`.
- Fix: write the layer's own Spanish through `just batch-extract` and
  `just batch-apply` with `--layer`, which write `layers/<layer>/plugins/`;
  an object name, once for every record of its kind, as a row of the
  layer's `names` table (TOOL-0649). A line on the clip of
  core's lines with its English, new or moved off its partner's English, takes their Spanish
  (`tools/mods/generate.py#clip_donors`) and follows their split by
  player sex, so an own entry or a `split` or `unsplit` row repeating that
  split is unused: `python3 -m tools.mods.generate prune --layer ID`
  deletes those entries, rows and the lines' verdict rows.
  A store file out of canonical order: `python3 -m tools.mods.store
  normalize --layer ID`; a writer that caused it goes through
  `tools/mods/store.py#write_file`.
- Keep: a format-only string that may take core's Spanish is a
  `layers/<layer>/keep/format-reviewed.tsv` row (record, field, english
  fingerprint, note). A donor layer's row clears the same string for the
  taker, and an own row that repeats it is refused until `prune` deletes
  it. A developer's name no player sees is a `names`
  row that repeats its English, its note `unseen: <the evidence>`; the
  rest of its records' text then needs nothing. A script that names
  such a record only in branches no value reaches is a
  `layers/<layer>/keep/unseen-keep.tsv` row (script, the fingerprint of
  its code the build prints, note); re-read the script and what sets its
  values before you re-pin a row. Own
  Spanish for a line with donors is an `own-text` row of
  `layers/<layer>/overrides.tsv`, which changes what the build emits.
- Rule: TOOL-0482, TOOL-0495, TOOL-0613, TOOL-0636, TOOL-0649, TOOL-0661,
  TOOL-0663, TOOL-0672, TOOL-0879.

### `load-order`

- Guards: the release's content order, merged as OpenMW merges it, leaves
  every record, topic order and cell reference where the layer means it.
  It proves that on the declared order (the English mod right after its
  masters, the shipped plugin after the parent), then requires the same
  end state with each English mod anywhere before its overlay, for every
  record, topic, cell header, reference and path grid a file of ours
  writes (core's plugins, the overlays, the erratas); what only English
  files write ends as the English game leaves it. A record the plugin
  leaves to its English mod may be live from it with the build's values,
  unless it is dialogue. A cell keeps the name its last English plugin
  gives it, and a RefNum the English mod itself writes in two cells
  passes (TOOL-0784). A path grid the English mod writes empty must be
  gone (TOOL-0917). Replayed after the layers it loads after, each
  layer's lines hold the order the English game gives them (TOOL-0785).
  Two mods
  move at once only when both write the same record. Two orders of a
  topic that differ only between lines of different named speakers are
  the same order (`tools/checks/load_order.py#heard`). With the
  erratas, each mod layer alone and the full set end as the log judged on
  those plugins leaves them, and core's errata placed after each overlay
  changes none of that mod's records. A layer on a mod parent is replayed
  with its ancestors' plugins in their places among the layers it loads
  after. From each set's last layer, no NPC of the whole set's merged
  state answers two Spanish ids of one English topic (DEC-0176).
- Report: none.
- Fix: the problem names the record; a layer that must load after another
  names it in `[mod] after` in its `layer.toml`, and a set's head names
  the bundle's layers that load after its set in `[mod] before`. A problem that names an
  order (`Patch for Purists.esm after Tribunal (es).esp: ...`) is a record
  a file of ours writes that ends otherwise there, often one the overlay
  fails to restate (tools/mods/overlay.py).
- Keep: none.
- Rule: TOOL-0483, TOOL-0491, TOOL-0613, TOOL-0614, TOOL-0617, TOOL-0621,
  TOOL-0625, TOOL-0636, TOOL-0655, TOOL-0656, TOOL-0658, TOOL-0734, TOOL-0784,
  TOOL-0785, TOOL-0793, TOOL-0915, TOOL-0917.

### `layer-clash`

- Guards: no two mod layers emit the same record unseen where both
  shipped plugins write it, and no keep row
  excuses a clash after either layer's change to the record changed.
  Two layers that make the same change to a record do not clash, nor
  does a layer with its mod ancestor, whose plugin is its base. A layer
  is judged against each layer before it in its installed order, of any
  parent, and each bundle layer after its set, which never sees it. The
  installed order is the player's (`tools/layout.py#Tree.installed`): the
  bundle loads its riders last but for the layers a set loads before; a
  set that names riders in its `before` loads before them. A
  set's head also judges each two bundle layers its install loads the
  other way round, once.
- Report: each clash prints its pin; one a row no longer excuses names
  the row and its old pin.
- Fix: leave the record to one layer.
- Keep: `layers/<layer>/keep/clash-keep.tsv` (other layer, record, also,
  pin, note). A head's row on a pair its install reverses names both
  layers, earlier first, as `<earlier>><later>`, where the other layer
  goes. `also` names the other records the note rests on, as keys
  the check shows (`Script:h11_Beauchamp`) joined by `+`, or `-` for none:
  a script the record runs, a master's record neither layer touches. Copy
  the pin from the check's line, after writing `also`. It binds both
  layers' changes to the record and to each `also` record, and the halves
  the build emits for each; an `also` record neither layer emits, by its
  logic where the load order leaves it. Inherited wording is not in it,
  so any other change leaves the row stale: re-read the records, and
  write the new pin only if the note still holds. An `also` name no layer
  and no parent holds fails; a split half stands for its line.
- Rule: TOOL-0491, TOOL-0579, TOOL-0587, TOOL-0636, TOOL-0644, TOOL-0655, TOOL-0658,
  TOOL-0915.

## Voice toolchain

The Spanish clips live in `layers/<layer>/assets/Sound/Vo/`. The voice
tools write the data files; edit them by hand only where noted.

- `just voice-ui`: the local browser tool
  (`tools/voice/ui/server.py`). It pairs each English file with its Spanish
  line, makes candidates through ElevenLabs, and its Review queue (suspects
  first) is the only way a take is published: Use promotes it. It serves
  every layer at once: a mod layer's lines show in their bank with the
  layer's badge, and a line's clip, mark and takes are written to its own
  layer (plan/261103-1304/D8). A mod layer is stale when a file, folder
  or program its records' last build read has changed since, or that
  build left no sound record of its reads (TOOL-0578); the read-only
  reason names which. The voice tools rebuild the records alone, never the
  plugin file (TOOL-0588).
  A stale layer lists its lines read-only until the sidebar's "Rebuild
  mods" (TOOL-0595), `just check` (TOOL-0582) or `just build <layer>`;
  with no cached catalog,
  voice-ui and voice-fill stop until then.
- `just voice-clone <character id|group> [--tone TONE] [--dry-run]`:
  clone a character's voice from its longest neutral lines and make one
  test line per tone to audition (TOOL-0509, TOOL-0513, TOOL-0611). It
  takes no layer: characters are core's (TOOL-0568).
- `just voice-fill <character id|group>... [--layer ID] [--tone TONE] [--limit N]
  [--direction TEXT] [--dry-run]`:
  one candidate per unvoiced line, stopping before the month's credits run
  low; it marks likely nonspeech for review and publishes nothing
  (TOOL-0514, TOOL-0528). It fills every layer's lines of the target, each
  in its own layer, unless `--layer` names one; it first rebuilds a
  stale mod layer it fills, and stops before spending if that fails
  (TOOL-0576).
- `just voice-drop [layer] [--dry-run] <info-id|clip>...`: delete a clip
  and its provenance entry, the fix for a `voice-text` mismatch (DEC-0399),
  writing its promoted direction and hinted text back to `tones.tsv`
  (TOOL-0604, TOOL-0605).
- `just voice-actor install <clip> <recording>`: publish an actor's
  recording as a line's clip, which no take replaces until it is dropped;
  with no arguments, count the clips by kind and list the recordings
  (TOOL-0618).
- `just voice-prune [layer] [--dry-run]`: delete the takes waiting in
  review that say a line's old words; run it after any edit of voiced
  lines (TOOL-0543).
- `just voice-stale [layer] [--out <tsv>]`: list clips whose line changed
  since recording. A report, not a gate; run it after a pass edits voiced
  lines.
- `just voice-progress [layer]`: redraw the README progress bar.
- `layers/core/voice/characters.json` (TOOL-0611): the characters by id,
  each with its voice (its own and any tone's own, or the character it
  borrows from by `voice_from`), model, settings, tags and effect; and
  each group's default character. Only core has one; voice-ui writes it,
  and hand edits are fine (`characters` checks the references).
- `layers/<layer>/voice/tones.tsv` (path, tone, direction, then character
  and hinted once a row fills them; unquoted): a line's tone override, its
  own direction, the id of the character that speaks it and the text of
  its promoted take while that holds hints past its start;
  `tools/voice/tones.py#resolve` is the one place a tone, character and
  voice are decided (TOOL-0527, TOOL-0611). A promote sets the direction and hinted
  text from its take (TOOL-0604, TOOL-0605). Hand edits are fine; write a
  direction's tags joined by bare commas ("gruff,slow"), which a unit test
  checks.
- `layers/<layer>/voice/pronunciations.tsv` (written, spoken, source): an
  invented name respelled in the words sent to ElevenLabs, never in the
  record (TOOL-0558). Hand edits are fine; a running voice-ui rereads it.
- `layers/<layer>/voice/unscripted.tsv` (path, english, spanish,
  english_source, plays, note): the text of a clip no record or Say line
  plays, which voice-ui shows and voices like any line but never edits
  (TOOL-0598). Hand edits are fine; a running voice-ui rereads it.
  `just transcribe <vo path>` writes a row's English from ElevenLabs
  speech-to-text and refuses a clip a record plays.
- `layers/<layer>/voice/box-says.tsv` (script, clip, note): a Say whose
  clip speaks the MessageBox above it, not its subtitle; voice-ui voices
  the box's message (TOOL-0606). Hand edits are fine; a running voice-ui
  rereads it.
- `layers/core/video/` (TOOL-0599): `videos.tsv` (video, line, start,
  english, spanish, english_source, character, note), one row per spoken line
  of a video. Hand edits are fine; a running voice-ui rereads it. Each promoted line's clip sits beside them as
  `<video stem>/<line>.mp3`, which only voice-ui writes (TOOL-0600).
- `layers/<layer>/voice/provenance.json`: how each file was made, a clip
  with its review state or a no-speech mark (TOOL-0507). Only the tools
  write it.

## Common record edits

- `just find "<text>" [layer]`: find the record of a phrase seen in game.
- `just en [<type>] <id> [layer]`: a record's English and Spanish.
- `just changed [ref]`: every visible text the working tree changes against
  HEAD (or ref), old and new, a mod layer's names table included. `just precommit` runs `just check-quick` and
  then it, before a commit, even when a check failed (TOOL-0549).
- `just ctx [<type>] <id> [<type> <id>]... [--full] [--layer <id>]`: all the
  context for each record, read once for them all: note, terms, its
  errata, pfp-leads and keep rows with the entries they cite, speaker,
  filters, audience, journal, twins, links.
- `just term <form|id> [--layer <id>] [--json]`: the settled rendering and
  its reason; run it before disputing one.
- `just note pin|set|drop <type> <id> [text] [--topic T]`: write, re-pin or
  drop a record's `_note` (`tools/edit/notes.py`); `--topic` for a reused
  DialogueInfo id. With `--layer <mod layer>`, `set` and `drop` write the
  store record's unpinned `_note`.
- `python3 -m tools.edit.rename_topic [--dry-run] [--english <id>] <old>
  <new> <src_dir>...`: rename a topic id with its stub, registry row, links
  and keep rows; the only way to rename a topic.
- Rename a cell by editing its row in `layers/core/tables/cell-names.tsv`;
  every record keeps the master's name (DEC-0634).
- `just replace <fixes.tsv> [--dry-run]`: whole-word replacements over the
  Spanish text, skipping `spell-nofix.txt`.
- `just lint-fix [layer] [--dry-run]`: rewrite name fields to the glossary.
- `python3 -m tools.edit.sentence_case [--apply]`: name fields to sentence
  case, keeping `proper-nouns.tsv` and `case-exceptions.tsv`.
- `just batch-extract <report> <out>` and `just batch-apply <batch>
  [--dry-run]`: the reviewed-batch round trip; a pass runs through
  `just run prepare|finish` (TOOL-0345). `finish` runs them as
  `python3 -m tools.edit.batch apply-each <batch>... [--dry-run]`: every
  file in one process, each file's output between its own begin and end
  lines (tools/edit/batch.py#apply_each). On a mod layer, apply and its dry
  run fail a name wider than its list, as the layer's `lint` measures it
  (TOOL-0666). On a mod layer, `--together <tsv>` keeps each group of
  (group, English) rows in one chunk (TOOL-0668).
- `just families <layer> <strings.tsv> <out.tsv>` and `just families-check
  <layer> <families.tsv> <chunk or strings file>...`: a coming wave's
  recurring name families for review before extraction, and each item of
  an approved family that lacks its term (TOOL-0667).
- `python3 -m tools.checks.player_sex split|sync|unsplit|reslot`: make,
  accept, undo or reslot a player-sex pair.
- `just ratchet [--layer <id>]`: write the last run's counts back into the
  ratchets of the layer and of the mod layers its run holds.
