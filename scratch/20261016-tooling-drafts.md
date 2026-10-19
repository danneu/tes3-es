# TOOLING drafts, 2026-10-16

For the orchestrator to append to TOOLING.md (shared numbering with
DECISIONS.md).

## 325. The batch round trip reads and writes `linkmap/links.tsv` (2026-10-16)

Context: `batch.py apply` protected a spoken line's hyperlinks with its own rule: every topic id the old text spelled as a whole word had to be linked by the new text, except the ids an item's `unprotect` named (TOOLING 168). That rule disagreed with the link gate (TOOLING 323) both ways. It protected whole-word accidents that the manifest lets vanish ("preguntas", the verb, in 1421427949619953). And it never noticed a link the rewrite added: a new "guarda" (topic "guar") or "lanzado" (topic "lanza") passed apply and failed `linkmap check` at commit, after the batch was written, with the rows then fixed by hand. A rewrite that dropped an accident's word also left a stale `accident` row behind for the same commit-time cleanup. Writers saw topic ids in `protect` with no way to tell an intended link from an accident. This is the batch-extract and batch-apply part of the integration plan in linkmap/README.md.

Decision: (1) The manifest governs the text of a spoken line, a Topic, Greeting or Persuasion DialogueInfo (`linkmap/linkmap.py#is_spoken`, keyed by the record's own `dialogue_type`, as `batch.py#link_kind` is). Every other hyperlinked text keeps the whole-word `protect` check and `unprotect`, unchanged. That is a journal entry body above all, which the manifest never walks. One rule per kind of text, never both.

(2) `extract` gives such an item a `links` object: `{"link": [topic], "accident": [[topic, word]], "en": [[topic_en, kind, note]]}`. It holds the line's rows plus its speaker-sex sibling's, through `linkmap.Spoken#rows`, which is `Manifest.for_line` with the sibling `load_tree` would use (`linkmap.sibling_of`). The item's `protect` keeps only the cell names, including a name that is both a cell and a topic, so `links.link` is the one list of topics that must still link. `--map` names the manifest.

(3) `apply` collects every spoken item that changes its text as a `linkmap.Rewrite`, with the item's `links_new` (`{"link": [topic | [topic, note]], "accident": [[topic, word] | [topic, word, note]]}`, strictly validated) and its `unprotect`. It then calls `linkmap.check_rewrites` once for the whole batch. That function builds the Spanish side once (`topic_graph.scan_spanish`, the sex copies of aligned.tsv) and walks every line that shares a row with a rewritten one: the plugin copies, the sibling or copy, and the other topic of a reused id. It walks them with the batch's text in place, against the rows their ids hold after the batch, through `check_views` itself, so rules 1 to 4 and their messages are `check`'s. The whole batch is refused when:
- a `link` topic no longer links (`unreachable`, with the engine reason);
- a link goes through a word no row names (`undeclared`, `new-accident`);
- a `links_new` row is not one the new text makes, or names no live topic;
- an `unprotect` names a `link` row that belongs to the sibling.

(4) On success the rows change in the same run as the text, through `linkmap.write_map`, so the sort order is kept:
- the declared rows are added, on the item's own id, with `dialogue` filled for a reused id;
- the `link` rows `unprotect` names are removed (TOOLING 168, in the new reading);
- every `accident` row no walked line uses any more is dropped;
- an en-* row of the same line and dialogue is dropped when its English topic is carried by a new `link` row, paired through `topics.tsv` (`--topics`).

`--dry-run` prints each change as `links.tsv: - <row>` or `+ <row>` and writes nothing. The summary line ends `links.tsv -N +M rows`. A missing links.tsv or aligned.tsv refuses a batch that has a spoken line, instead of declaring nothing.

A dropped row can be the last carrier of a frozen keep row, which `keep-freeze` then fails as `uncarried` (TOOLING 324). Apply warns about each such keep row (`batch.py#orphaned_keeps`): `keep row topic-collisions-ok.tsv:<line> <key> loses its links.tsv row; delete it in the same commit`. It never edits the keep files, which wait on the owner.

(5) `unprotect` keeps its name and its extract rule (a `stray:<topic_es>` report category), so old batches still apply. On a spoken line it removes a `link` row. An accident needs no `unprotect`, since it may vanish anyway. If the topic still links after the row goes, that is `undeclared`, as the 2026-09-10 graph brief said ("keeps an unprotected stray id fails it").

(6) Writers learn the rules from `scratch/20261016-links-brief-paragraph.md` and from `.claude/workflows/translate-batches.js`. Both prompts now describe `links`, tell the writer to declare a new link in `links_new` or reword it away, and carry `links_new` and `unprotect` into the out and verified files. Until now the output shape dropped `unprotect`, so it never reached apply through the workflow.

Rejected:
- Trusting the item's `links` at apply: the workflow's output files never carried it, and links.tsv is the one source of truth.
- Keeping topic ids in `protect` beside `links` during a transition: two lists that disagree about accidents, and the old one was the weaker.
- Re-deriving rules 1 to 3 in batch.py: `check_views` on a minimal `Tree` (`english` an empty `Side`, no English text) gives the same verdicts and the same messages. Rule 5 is skipped because the views carry no English.
- Loading the English masters at apply to check rule 5 (`not-carried`, `unnoted`): it doubles apply's time for a case the commit-time `check` already reports. Removing a link the English makes, and carrying an English link through a topic `topics.tsv` does not pair, are left to it.
- A new key for link removal (`links_drop`): `unprotect` already means that for the only batches that used it, and renaming it would break them for no gain.
- Writing the en-* rows a removed link needs: the item cannot know the English topic without the masters. `check` reports `not-carried` and the row is written by hand.

Consequences:
- On the 2026-10-16 tree, every spoken line rewritten with its own text (21681 lines) gives 0 failures and 0 row changes in 0.9 s. `read_map` then `write_map` reproduces links.tsv byte for byte.
- A real five-line batch from `just batch-extract` shows the `links` objects, a Female copy's sibling `en-drop` included. In dry mode apply accepts it, and refuses planted copies: a lost "Arboleda Brodir" (`unreachable`) and an added "guarda" (`new-accident`, accepted words "guarida"). With `links_new` it accepts the "guarda" copy and prints `links.tsv: + accident 30881046752024907 guar "guarda"`. A reworded "guarida" prints the dropped row. Rewording "preguntas" in 1421427949619953 drops its accident row and warns that `topic-collisions-ok.tsv:8` loses its carrier.
- 19 fixture tests in `linkmap/tests/test_batch_links.py` cover extract (the `links` object, sibling rows, cells-only `protect`, journal entries unchanged) and apply (lost link, undeclared and new-accident, `links_new` accepted and written, unmade `links_new` refused, dropped accidents, `unprotect`, a sibling's link, an accident the sibling still uses, en-* retirement, the keep-row warning, dry run, missing manifest). The repo run has 547 tests.
- `linkmap.load_tree` now builds each view through `spanish_view`, `sibling_of` and `reused_ids`, which the batch path shares.
- STATUS A170.

Status: applied.

## 326. `just ctx` shows a spoken line its links.tsv rows (2026-10-16)

Context: TOOLING 325 took topic ids out of a spoken line's `protect` in `batch-extract` and gave the item a `links` object. `scripts/ctx.py`, which writers and verifiers run on any unclear item, still printed every topic id in the Spanish under `protect`. A writer reading both saw an accident listed as a phrase to keep in one and as free to vanish in the other.

Decision: (1) For a spoken line (`linkmap.is_spoken`, keyed by the record's own `dialogue_type`, as `batch.py#is_line` is), ctx prints a `links:` section: the `link` topics, the `accident` rows with their word, and the en-* rows with their note. It builds them through `linkmap.Spoken#rows` and `linkmap.links_object`, the functions `batch.py extract` calls, so the line's sibling rows are included the same way. "links: none declared" and "links: <path> is missing" say when there is nothing to show. `--map` names the manifest. The manifest and the Spanish lines are read only when the record is a spoken line (about 1 s on the 2026-10-16 tree).

(2) `protect.py#Vocabulary.guarded` is the one rule for what `protect` lists: `found`, cut to the cell names for a spoken line (a name that is both a cell and a topic included). `batch.py extract` and ctx both call it. A journal entry and every other text keep their topic ids, unchanged.

(3) `linkmap/tests/test_batch_links.py#CtxTest` runs ctx and extract on the same fixtures: a Greeting with a cell, a link, an accident and an en-drop row; a speaker-sex copy; a line with no rows; a missing manifest; a journal entry.

Rejected:
- Printing the `links` object as JSON: ctx prints readable labelled lines everywhere else.
- Importing `batch.py` into ctx for `is_line` and the `protect` rule: it pulls in the whole batch tool for one predicate that `linkmap.is_spoken` already is.
- Also hiding `protect` for Book, Voice and quest-name text the way extract does (`protect.links_text`): outside this change; ctx has always shown those phrases.

Status: applied.

## 327. `batch-extract` bundles ctx's context into each dialogue item (2026-10-16)

Context: writers and verifiers in `.claude/workflows/translate-batches.js` were told to run `just ctx DialogueInfo <id>` whenever the English was missing, a referent unclear or a reading doubtful. Each call reparses src/ and aligned.tsv (4.5 s on a spoken quest line of the 2026-10-16 tree) and prints the whole of every journal the line's filters name, 1 to 8 KB a record. Lines of one quest name the same journals, so each such call repeats what the last one printed. The batch already held the English, the Spanish, `meta`, `protect`, `twins` and `links`; it lacked the speaker conditions, filters, script, journals, neighbours and candidates. This is the TODO.md item "Bundle `just ctx` output into each batch file".

Decision: (1) One definition. `scripts/ctx.py#dialogue_context` computes ctx's dialogue sections as data (`DialogueContext`: speaker, topic, filters, script, journals, neighbours, candidates), and `report` prints from it through `show_dialogue`, `show_journal` and `show_candidates`. `journal_of`, `candidates_of`, `speaker_line` and `entry_index` hold the logic the old printers held. On eight real records (a quest line with four journals, a Greeting with links, a journal entry, a reused id, a Voice line with no English, two more quest lines and a Book, each with and without `--full --no-twins`) ctx's output is byte for byte what it was. `ctx.Src` now takes records one at a time (`Src.add`), so `batch.py extract` feeds it from its own pass over src/ and uses its protect vocabulary; there is no second pass. ctx builds its English index once per run instead of once per section.

(2) `extract` gives every DialogueInfo item a `context` object: `dialogue_context` for the shown copy, with the item's own `en`, minus ctx's `topic` line, which `meta.topic` and `meta.dialogue_type` already carry. Twins are not bundled again; the item keeps its own `twins`. Links and protect stay where TOOLING 325 put them. `--no-context` leaves the key out.

(3) Journals are hoisted. An item's `context.journals` holds only the journal names; each journal, every entry with index, English and Spanish, is written once to `<out stem>.journals.json` beside the batch file and beside each chunk (`batch.py#write_batch`), keyed by name. The sidecar is written only when an item names a journal, and a stale one at the same path is removed. Its name never matches the `*.[0-9][0-9][0-9].json` chunk globs in `scripts/pass6/make_units.sh` and `make_book_units.sh`, and their `rm -f <unit>.*.json` clears it on re-extract.

(4) Books and every record other than a DialogueInfo get no `context`. ctx shows such a record its text, its plugin copies and `protect`, all of which the item already has; a book's English and Spanish are the whole text.

(5) `apply` reads none of it. It reads `type`, `id`, `field`, `es_new`, `note`, `meta`, `links_new` and `unprotect` as before, so a verified file applies the same with or without `context`. The batch file stays a JSON list, which `apply` and `scripts/pass6/spell_batch.py` require.

(6) The workflow prompts describe `context` and the journals file, tell writers and verifiers to read them before anything else and not to run ctx for what they hold, and keep ctx for what the bundle leaves out: a neighbour's full text, a record outside the batch, the twins' layer and scope. An item with no `context` (a batch extracted before this change, or with `--no-context`) still gets ctx as before. The "Context before interpretation" paragraphs are unchanged in substance.

Size, on units extracted to the scratchpad from the 2026-10-16 tree (bytes of the chunk plus its journals file; tokens as characters / 4):

| unit | items | before | after | ratio | tokens before | tokens after |
|---|---|---|---|---|---|---|
| mw-mq-04 (A1_1_FindSpymaster) | 38 | 45928 | 77598 + 14541 | 2.01 | 11432 | 22930 |
| mw-quest-134 (Temple quests) | 33 | 24624 | 55547 + 23227 | 3.20 | 6129 | 19607 |
| mw-greeting-18 | 30 | 20377 | 42638 | 2.09 | 5072 | 10608 |
| three book units | 1 each | 502 to 12904 | same | 1.00 | | |

With the journals inline in each item, mw-mq-04 was 313287 bytes (6.8 times, about 78000 tokens) and mw-quest-134 172608 (7.0 times); journals were 220 KB of mw-mq-04's 245 KB of context. Of the rest, neighbours are the bulk (about 500 bytes an item), then filters and scripts. Extract takes about 0.5 s more on a dialogue unit (4.1-4.3 s to 4.6-4.8 s) and nothing more on a book.

Rejected:
- Journals inline in every item: 7 times the batch on a quest unit, the same journal repeated on every line that names it.
- A top-level object (`{"journals": ..., "items": [...]}`) in place of the list: `apply` and `spell_batch.py` refuse anything but a list, and every hand-written reader would need the change.
- One journals file per unit shared by its chunks: a chunk would no longer be self-contained, and the workflow passes chunks, not units.
- Printing a journal in full on its first item and referring to it after: `scripts/pass6/dedupe_units.py` can drop that first item.
- Bundling ctx's twins: the item already has extract's `twins`, and two lists for one fact would disagree in shape (ctx adds layer, scope, sources and the SAME mark).
- Bundling for books: no section ctx prints adds to a book item.
- Referring to a neighbour by id when it is another item of the batch: it saves about half the neighbour bytes on contiguous units, but dedupe can drop the item referred to.
- Cutting a journal to the entries up to the filter's index: GUIDELINES.md "Context before interpretation" asks for the whole quest.

Consequences:
- `tests/test_batch.py#ContextBundleTests`: the bundle and its journals file on a chunked extract; the bundle equal to `ctx.dialogue_context`; no context and no journals file for a book; `--no-context` and the stale-sidecar removal; apply giving the same result for the same item with and without `context`. The repo run has 557 tests.
- A real extract of mw-mq-04, mw-quest-134, mw-greeting-18 and three book units leaves every other item field identical to the extract before the change.

Status: applied.

## 328. A term can name the English senses it does not cover (2026-10-16)

Context: entry 80 left TODO 2 open: sense selection and explicit matching. The checker enforced a term wherever its English form appeared, so every other sense needed one exact exception per record. The store held 285 exceptions on 71 terms. Grouped by reason, most restate one sense many times: hide the verb (70 rows), lower-case associate (15), "drake for drake" on eight copies of one line, the inventory names that prose spells out in full (20 rows on 10 terms). A record exception names a record, not a sense, so a new line in that sense fails lint until someone adds another row. This is the TODO.md item "Explicit matching rules in the glossary checker".

Decision: (1) Two optional keys of a term's `matching`, both carrying a reason. `excluded_english` is a list of `{pattern, reason}`. Each pattern is a Python regex matched against the unescaped, unfolded English, so it is case-sensitive unless it says `(?i)`. Every span it matches is blanked before the term's forms are matched. The decision is per occurrence: a row keeps its enforcement while one occurrence outside the excluded spans remains. `names_only: {reason}` enforces the term only in name fields. The store validates both at load: a pattern must compile, a list must not be empty or repeat a pattern, and a reason must not be empty.

(2) Rules never apply to a name field, as exceptions never do (entry 80). They act in both directions: an excluded sense does not authorize a reserved Spanish form either. A row a rule excuses is a finding with status `allowed`, its `rule` set and its `exception` empty, so `--explain` and `--json` show it like any exception.

(3) Same stale policy as exceptions (`scripts/glossary.py#analyze`). A rule is used only when it excuses a finding: it removed every occurrence of the term in a row that would otherwise diverge. A rule that excuses nothing prints `lint: stale <collection> {...}` and fails the check. Its count joins the `N stale` of the summary line, which now also reads `M allowed by sense rules`. `scripts/pass6/checks.py` reads the new line. When a rule and an exception both cover a row, the rule wins and the exception goes stale, so a migration shows up in lint.

(4) Migration took a group only when the rule excused exactly the group's exceptions: same (term, record) pairs, no more, no fewer. On the 2026-10-16 tree, `check --json` before and after gives the same 285 (term, record, status) findings. 170 of them move from exceptions to rules; the dropped exceptions equal the rule-allowed rows; no exception was added. 115 exceptions remain. The groups that moved:
- Case: associate 15, operative 5, ornate 10, "on Morrowind" 4.
- Sense phrase: hide the verb 69 of 70, "drake for drake" 8, "melting pot" 7, "river basins/valleys" 8, master files 4, "our Lady Almalexia" 4, "sea reaver" 3, "diamond pattern" 3, "Deputy Marshal" 2, "bowl of the mine" 2, "witch kings" 2, "glass of wine" 2, "run/through the gauntlet" 2.
- Names only: the two Sanguine belts, the Detect Enchantment ring, the Fighters Guild charter, Maryon's staff, the two intervention scrolls, the Spear of the Snow Prince, The True Nature of Orcs and Words of Clan Mother Ahnissi, 20 rows in all.

(5) A rule also stops checking rows that already comply. On this tree that happens to 13 rows, and in each one the blanked occurrence is the excluded sense. Six are book lines with the verb hide ("nothing to hide", "no place to hide"). Five are "river valleys". One is "these ornate, heavy weapons". One is "the Blight ended on Morrowind".

Rejected:
- A term-wide case flag: lower-case hide, master, bolt and river are also the term's own sense ("guar hide", "the Odai river"). A case-sensitive pattern names exactly which spelling is excluded.
- Topic or speaker scope: the evidence held no group that a topic named better than its English. The repeated lines are copies of one English line, which a phrase pattern covers whatever INFO ids they carry.
- Record-type scope (bolt and steward exceptions are all in books): the type is not the sense, and it would stop checking every future book line.
- Rules that would also stop checking an in-sense row that complies today. "manor house" fails because "a vacant manor house" is rendered "mansión", a Manor form. "master of security" fails because three rows render it "maestro de la seguridad". Lower-case heartland fails because the Cyrodiil lines use "Tierras Centrales". Lower-case pot fails because "redware pot" is the Vasija item. `(?i)the gauntlet` fails because it catches "the Gauntlet", a day name. Names-only for Great Houses of Morrowind fails because the book's own title line is in sense.
- Widening a pattern for a single record: "skulk, hide, and become invisible" (bk_specialfloraoftamriel) stays an exception, not a seventeenth alternative in the hide pattern.

Consequences:
- 7 tests in tests/test_terms_checker.py: an excluded span is blanked per occurrence and case-sensitively; names-only; rules never exempt a name; a stale rule fails the check; a rule makes an overlapping exception stale; an excluded sense cannot authorize a reserved form; invalid rules are refused at load. The repo run has 564 tests.
- `terms/decisions.md` does not change: the index renders no matching keys.
- TODO 2 of entry 80 closes. The remaining 115 exceptions are single records or groups that no exact rule covers.

Status: applied.

## 332. `just spell` splits words at a bare escaped `\n` (2026-10-16)

Context: tes3conv writes a line break inside a script string literal as the two characters `\n`. `scripts/spell.py#tokens` removed only the book form `\r\n`, so the letter of a bare `\n` stuck to the next word ("nAhora", "nColumnas"). The Bal Ur shrine poem (`Script:shrineBalUr`, one MessageBox of eight lines) could not be checked, and spell-allow.txt skipped the whole record with an `id:` row. The skip hid a real typo in player-visible text: "Encandenados" for English "Shackled". The audit scratch/20261016-spell-allow-audit.md (SUSPECT 3) found it.

Decision: (1) `tokens` replaces a literal `\n` with a space, after `\r\n`, so both escapes split words the same way.

(2) The `id:Script:shrineBalUr` row is removed and the poem is checked like any other text. With the row gone, its only unknown word was the typo, now "Encadenados".

(3) The other seven `id:` rows were checked against the new tokenizer. None was there because of `\n`: Activator:Test_Stats, the two Npc:BM_snowarmortest records and the three sMagicCreature0*ID GameSettings hold English editor text or engine ids, and Script:SoundTest is a developer script whose button captions are engine function names. They stay. SoundTest, a developer test script (activator Test_Sounds), also says "Parardo"; it is left alone.

Rejected:
- Keeping the `id:` row and fixing the typo by hand: the next edit to the poem would again go unchecked.
- Unescaping `\n` to a real newline in `align.texts`: other tools read those fields, and the spell check only needs a word boundary.

Consequences:
- `tests/test_spell.py`: tokens of a text with `\n` and `\r\n`, and the words of a MessageBox literal with `\n` breaks. The repo run has 566 tests.
- No word row of spell-allow.txt held a glued form, so none went stale.
- STATUS A178.

Status: applied.

## 334. `sentence_case.py` keeps a sign that names a cell (2026-10-16)

Context: DECISIONS 333(1) gave 55 shop and tavern banners their cells' names verbatim, with the cells' capitals ("Ocho Platos", "Meldor: Armero"). These are the names that `scripts/sentence_case.py` lowered in the pass of DECISIONS 26 and 30. Nothing in the script or its tables protected them, so a rerun would undo the ruling. A row per banner in `tables/case-exceptions.tsv` would work, but it goes stale when a cell or a banner is renamed and has to be added again for every new sign.

Decision: (1) `sentence_case.py#sign_names` derives the names a sign may carry from the live Spanish cells, following the ruling's own rule. That is the part after the town ("Balmora, Ocho Platos" -> "Ocho Platos"). A Vivec canton cell "Vivec, <Cantón>, <Lugar>" also gives "<Lugar> <Cantón>", the natural order of DECISIONS 236(4) ("Mercancías Generales Hlaalu"). An Activator whose name is one of these is exempt. A DELETED cell names no sign. Other record types are never exempt, so an item that happens to share a cell's name still converts.

(2) A sign whose name shortens its cell's name cannot be derived. "Vari: Encantador", for "Ald-ruhn, Llether Vari: Encantador", takes a `name` keep row. `tables/case-exceptions.tsv` also gains a `policy` row that states the rule.

Rejected:
- A `name` row per banner: it is stale-prone, and the rule already says which names qualify.
- Exempting every Activator: that would also keep the descriptive signs that entries 26 and 30 meant to convert.

Consequences:
- `tests/test_sentence_case.py`: the derived names, including the canton order and a DELETED cell, and a dry run in which two signs keep their capitals while a non-matching Activator and a MiscItem with a cell's name still convert. The repo run has 570 tests.
- A dry run over the tree no longer touches any of the 55 banners.
- Still exposed, outside this entry: five older signs a rerun would lower. The Molag Mar road marker and town sign would become "Molag mar". The Caldera signs ("Gremio de Magos de Caldera", "Compañía Minera de Caldera") and "Suministros de Mebestian" would lose capitals, because "Caldera" and "Mebestian" are missing from tables/proper-nouns.tsv.
- STATUS A182.

Status: applied.
