# Tooling decisions

<!-- history-note -->
> This file holds only what is in force. Superseded entries and older
> wording are deleted; git keeps them. Find an entry with
> `git log -S DEC-0417`, a run with `git log --grep RUN-A385`, and old
> wording with `git log -S "<phrase>" -- <file>`. Commits before
> DEC-0447 spell these `## 417.`, `DECISIONS 417` and `A385`.
<!-- /history-note -->

Tooling decisions: the why behind the scripts, the term store and the run
bookkeeping. Same numbering as DECISIONS.md (the two files share one
sequence; a number missing from one is in the other or was deleted). Only
live entries stay (DEC-0447): plan/261022-1259 shrinks this file to the
principles that span tools, with each tool's behavior in its docstring and
the why of a change in its commit body. An entry's heading reads
`## TOOL-NNNN. Title (YYYY-MM-DD)` and it is cited by that token; `just
cites` fails any other spelling.

## TOOL-0080. One validated term store serves every term tool (2026-09-08)

Rule: Each layer's `layers/<id>/terms/collection.json` is the one source for lookup, lint, name fixes and casing; concept ids survive a rendering change, and `just term-index` writes an untracked index under `tmp/`. A documented term has a nonempty `rationale` and any other lists `limitations`; each decision ref names a live entry; a child layer's new term needs a rationale, and an inherited one changes only by an override with a reason and a ref. A sense rule excuses a class of lines and an exception one line; neither excuses a name, and either fails as stale when it excuses nothing.

Why: a verifier needs one answer before disputing a term; an exception per record misses the next line in that sense.

Rejected: one TSV per concern (they drifted).
Rejected: a tracked term index (generated; its links broke on heading edits).
Rejected: deriving provenance from the rationale (relabels partial terms still open).

## TOOL-0087. Check results are evidence (2026-09-08)

Rule: A check passes only on its exit code and on its summary counts at
the thresholds `tools/checks/runner.py` requires; a missing or ambiguous
summary fails. Every run writes a new receipt folder with each command's
logs, so a later success never erases a failure. A count that cannot be
0 yet has a row in the layer's ratchet file, and a run above or below it
fails until `just ratchet` writes it back; at 0 the count becomes a gate
and its row goes. A receipt approves no translation.

Why: A tool can exit 0 with findings, and filtered output can hide a
failure. A baseline that only fails upward stops stating the truth once
the count falls.

Rejected: a ratchet that fails only upward.
Rejected: gating a count at 0 before the work that clears it is done.

## TOOL-0142. Every link tool uses one model of the engine's keyword match (2026-09-09)

Rule: A tool that asks whether a text hyperlinks a topic uses
`tools/tree/protect.py#trie_matches` and `#resolve_overlaps`. They mirror
OpenMW's KeywordSearch (references/openmw f4bec414,
`apps/openmw/mwdialogue/keywordsearch.cpp`): a match starts at the text
start or after a separator, needs nothing after it, and overlaps go to the
longest match. A compiled pattern finds the separators. The trie still
returns every prefix before overlap resolution. One project policy sits
on top, `protect.whole_word_only`.
The reference text is read whole-word, so an accidental prefix link
("entrega" in "entregado") is never a demand. A rewrite is credited with
every link the engine makes.

Why: a whole-word regex reported false drops ("sanador" in "sanadora")
and missed real prefix links (`guar` in "guardia"). `topic_collisions.py`
kept its own model longest and missed thousands.

Rejected:
- A whole-word or leftmost-longest regex in any tool.

## TOOL-0181. Exception files: one reader, and a stale row fails (2026-09-11)

Rule: Every TSV exception file is read through `tools/tree/keeps.py`;
the term exceptions, `links.tsv` and the `case-exceptions` name rows
(`tools/terms/glossary.py#stale_case_rows`) keep the same policy with their
own readers. A row names a reviewed finding and its reason, and a row that
excuses nothing is stale and fails its check. A row is for a finding that
is not a fault, never for unfinished work (an untranslated line, an
unfixed duplicate). `variety-keep.txt` and `spell-nofix.txt` also list
the records no script edits: their stale rows do not fail, and only an
owner call removes one.

Why: An exception that excuses nothing records a decision that no longer
describes the tree.

Rejected: one reader for the two protection lists (a registry, not a checker's exceptions).
Rejected: renaming the files' columns (the notes are the value).

## TOOL-0276. A copy uses the link rows of the line it copies (2026-09-24)

Rule: A line aligned as a speaker-sex copy uses the links.tsv rows of
the line it copies, besides any of its own, followed down a chain of
copies to the first line that is not one. Every reader of the
manifest finds that line through one map,
`tools/links/topic_collisions.py#copy_owners`. An info aligned by its
own id needs its own rows.

Why: a copy translates the same English line with the same wording
around the link, so its accident or accepted stray is the same, and
one row keeps one note.

Rejected:
- One row per copy: a copy of the owner's note for every split, and
  more with each split.
- Excusing by English text: a row would then cover every twin of a
  line, which per-id rows deliberately do not.

## TOOL-0301. One declared manifest holds every link exception (2026-09-24)

Rule: `layers/core/links.tsv` declares every link of every spoken
line, each a marker since TOOL-0809, and every English link the Spanish
does not carry, with a note where `linkmap check` demands one. It is the
one list of link exceptions: every tool that excuses a link difference
reads it. Rows change by hand from `check`, through the batch round
trip, or by `rename_topic.py`; a reseed never clears findings.
`link-keep.tsv` serves only the inverted-mark diagnostic.
docs/links.md holds the format and the checks.

Why: keep files per tool, keyed by topic and id, gave one exception
two homes, let one accident silently replace another, recorded no
Spanish prefix link, and let a topic become unlearnable line by line
with no report.

Rejected:
- A keep file per tool.
- A second engine model: linkmap imports `topic_graph.py`'s walk.

## TOOL-0325. links.tsv governs a spoken line's links in every tool (2026-10-16)

Rule: The text of a spoken line (`tools/links/linkmap.py#is_spoken`) is
judged against `links.tsv` alone. `batch extract` and `just ctx` show its
rows, its speaker-sex sibling's included, through the same functions
(`linkmap.links_object`). `batch apply` judges a whole batch with
`linkmap.check_rewrites`, which runs `linkmap check`'s rules, and writes
the rows in the same run. A new link goes in `links_new`; `unprotect`
removes a `link` row. Every other hyperlinked text keeps the whole-word
`protect` check (`protect.py#Vocabulary.guarded`). One rule per kind of
text.

Why: a second rule disagreed with the link gate both ways.

Rejected:
- Trusting an item's `links` at apply.
- Topic ids in `protect` beside `links`.
- Re-deriving the rules in batch.py.
- Loading the English masters at apply: twice the time.
- A `links_drop` key.
- `--force` to drop a stray link: it waives every check.

## TOOL-0327. A batch item carries ctx's context; apply reads none of it (2026-10-16)

Rule: `tools/edit/ctx.py#dialogue_context` is the one definition of a
dialogue line's context. `batch extract` writes it into each DialogueInfo
item's `context`, and writes each journal it names once, to
`<out stem>.journals.json` beside the batch or chunk. Writers and
verifiers run `just ctx` only for what the bundle leaves out. A Book gets
no `context`. `apply` never reads it, and a batch stays a JSON list.

Why: a ctx call per item cost seconds and repeated a quest's journals.

Rejected:
- Journals inline in each item: seven times the size.
- A top-level object in place of the list: `apply` and `spell_batch.py`
  read a list.
- One journals file per unit: a chunk must stand alone.
- Pointing at an item dedupe may drop.
- Bundling ctx's twins.
- Cutting a journal at the filter's index: the whole quest is needed.

## TOOL-0345. A run is a thin, stateless loop around the workflow (2026-10-16)

Rule: `just run prepare` ends where the translate-batches workflow starts,
and `just run finish` starts where it ends (`tools/runs/run_loop.py`).
`finish` takes an args file or chunk paths, recomputes everything from
disk on every call and trusts no journal's dry-run. It writes no phase,
receipt or ledger. It is the one way to apply a file that carries the
verifiers' `player_sex` verdicts: `batch apply` refuses such a file
without `--from-finish`. It lists disputes a verifier only noted
(`run_loop.noted_disputes`).

Why: hand steps lost numbers and verdicts (a noted dispute, RUN-A422);
stored state would need repair.

Rejected:
- One process that also launches the workflow: the Workflow tool belongs
  to the session.
- The chunk list from the journals: a failed chunk leaves none.
- Owning the sweeps: judgment, not plumbing.
- A run-state layer (64144871).
- `batch apply` writing the verdicts: it sees one file, not the writer's
  text in the journals.

## TOOL-0358. The plugins are the only source (2026-10-19)

Rule: `layers/core/plugins/` is the only source of the Spanish plugins.
Nothing regenerates it, and no copy of the upstream plugins is tracked.
Git history is the way back to them: commit `fc08b69d` still
holds them in the retired `original` folder. Parity is
checked against the GOG masters (`tools/checks/check_esm_reverts.py`),
never against upstream. tes3cmd is optional, for ad hoc inspection.

Why: upstream has no authority (DEC-0348(2)), and after thousands of
edits a diff against it is noise. A tracked copy invites a tool to read
it again, and an unpack from it would wipe every edit.

Rejected:
- Keeping `original/` read-only as a reference, or under another tracked
  path.
- A `just check` that diffs the build against the upstream plugins.
- A `just unpack` that rebuilds the source from them.

## TOOL-0369. One owner of every path; each layer under `layers/<id>/` (2026-10-20)

Rule: A layer is `layers/<id>/layer.toml` and keeps every part it owns
under `layers/<id>/`. `tools/layout.py` answers every path question and
no other tool spells a layer path (`tests/test_layout_paths.py`); tools
and recipes take a layer, the root one when left out. Git tracks nothing
under `scratch/`: briefs live in `docs/briefs/`, committed before a run,
plans in `docs/plans/`, and files an entry relies on in
`docs/evidence/<entry>/`.

Why: a second layer, such as a mod on top of core, must sit in one
place, and a path spelled in many files drifts. A throwaway folder cannot
hold evidence.

Rejected:
- Kind-first roots with a layer level (`terms/<layer>/`): a layer spread
  over a dozen roots, a per-kind rule in every tool.
- A second owner of a layer fact, such as a root `VERSION` beside
  `layer.toml`: two owners drift.
- A resolver for retired paths: two path vocabularies stay alive.

## TOOL-0370. The Spanish plugins are named "<master> (es)" (2026-10-20)

Rule: (1) Every Spanish plugin is its English plugin's stem plus " (es)"
(`Morrowind (es).esp`), so stripping the suffix gives the master. Its
directory under `layers/<id>/plugins/` and any `.cel`, `.top` or `.mrk`
companion take the same stem, and `layer.toml` declares it once for every
tool. (2) The one exception is a layer's generated errata,
`<English name> - correcciones extra (es)`
(`tools/layout.py#Tree.errata_plugin`): it translates no master but keeps
the suffix that marks the file as ours. (3)
`content=` lines are written unquoted.

Why: one rule names any layer's plugins and reverses to the master. OpenMW
loads a companion by its content file's stem (references/openmw f4bec414,
`components/translation/translation.cpp#Storage::loadTranslationData`) and
reads a `content` value verbatim, without quote handling.

Rejected: (1) "Español", accented: the name would depend on NFC or NFD and
legacy encodings. (2) "ES": Spain's country code. (3) Each mod's own style:
no single rule reverses it. (4) `tes3-es correcciones.esp`: drops the
suffix.

## TOOL-0374. The release ships its own default font, TES3ES Cards (2026-10-20)

Rule: The release's default font (`Fonts_Font_0`, last in the paste
block) is TES3ES Cards: OpenMW's MysticCards renamed, with "ª" and "º"
added, built byte for byte by `tools/build/font.py` from the pinned
references. Its OFL 1.1 licence ships beside it with a notice of the
changes, and the font is never sold alone. The `glyphs` and name-width
checks read it. `Fonts_Font_2` stays.

Why: OpenMW reads bitmap fonts as CP437, so the game's font cannot draw
"¿", "¡", "Ñ" or accented capitals. The OFL reserves the names
"MysticCards" and "Pelagiad".

Rejected: dropping "¿" and "¡" (the RAE requires them).
Rejected: Better Dialogue Font or a patched Bethesda font (CP437 again; Bethesda's licence).
Rejected: an .omwfont named `magic_cards_regular` (the game's .fnt of that name wins).
Rejected: rewriting the "ª" and "º" strings (the owner kept the text).

## TOOL-0389. Lines split by player sex: one shape every tool knows (2026-10-21)

Rule: (1) A split male line keeps its id and gains `PcSex` 0 last in its
filters, in the highest slot the others leave free
(`tools/tree/align.py#free_slot`); its twin `<id>F` follows with 1 in that
slot. Tools read PcSex as the last filter. (2) `player-sex-pairs.tsv` and
the `player-sex` gate hold the halves by a hash per half. (3) Every tool
reads markers through `tools/tree/markers.py`. Signers drop a split male
line's PcSex, and a twin takes its male line's English, link rows and
English partner.

Why: a twin has no English, so tools must see the pair as one line.

Rejected: (1) Stripping every PcSex from signatures: vanilla has its own.
(2) Keying the strip from the pair table: the twin id is enough. (3) The
lowest free slot: errata rows bound lines there. (4) A plugin column in
phrase-forms: the engine merges every `.top`, so each carries every row.

## TOOL-0395. The split tools follow the engine's info order (2026-10-21)

Rule: (1) `split`, `unsplit` and the gate's `order` model OpenMW
(references/openmw f4bec414,
`components/esm3/infoorder.hpp#InfoOrder::insertInfo`): prev_id alone places
an info. (2) They relink only the male line's own file, except in a renamed
topic, which no master holds: there a later plugin's follower is pointed at
the twin. `split` refuses a shape a later plugin or file order would break.
(3) A moved male line is rehashed only if its hash was current. (4)
esm-reverts' merged order, keyed by (topic, id), proves each twin follows
its male line.

Why: a wrong model puts a line between the halves.

Rejected: refusing every male line a later plugin follows; relinking a later
plugin's line in a held topic (it does not master ours); leaving a same-file
follower on the male line (the chain disagrees); moving a follower in a
split (`unsplit` could not restore the file); rehashing every moved line
(hides an unsynced edit).

## TOOL-0405. Checks share one parse, and speed never changes a result (2026-10-21)

Rule: A check reads an English dump through `tools/tree/english.py#load`
and a plugin file through `tools/tree/shared.py#parsed`, never `json.load`.
`just check` forks the checks from one loader process per run that holds
both parses (`tools/checks/zygote.py#serve`). The loader prepares its trace
once per preload because it reads no new inputs between requests.
Each child records its own reads separately. Checks turn the cyclic collector off
(`TES3ES_NO_GC`); tests and the voice UI keep it. A speed-up changes no
metric, ratchet row, log or report.
`tools/terms/glossary.py#aligned_inputs` matches citations by resolved path
but opens masters through the loader's path. This lets unpaired text and
name budgets share a parse even when the table names another checkout path.
Link checks reuse the dialogue scan's English masters for actor
placement and keyword lookup. `tools/links/markup.py#keywords_for_dirs`
matches dump paths because a custom input can have a master's name.
`tools/links/linkmap.py#mod_game` reads each mod's world separately
because the dialogue scan omits the mod's cell references. Keywords
still use the joined Spanish plugins because the engine sees the built
records. A merged game supplies its own English text, so it needs only
the copy IDs from `tools/links/topic_graph.py#aligned_copies` for line
ownership.
`tools/links/topic_collisions.py#dialogue_rows` shares aligned dialogue
within a scan. Topic votes and line owners need the same rows. Keeping
only dialogue fields lets the scan release source paths and other text.

Why: A dozen checks parsed the same files; each builds one large heap and
exits, which the collector only re-walks.

Rejected: a disk cache keyed on path, size and mtime (it can serve a stale parse).
Rejected: a pickle or database cache (deserializing costs what parsing does).
Rejected: threads in one process (the GIL, the checks' module state).
Rejected: a loader that outlives the run (it can serve stale code).
Rejected: `gc.disable()` in each check (every new check must repeat it).

## TOOL-0412. A twin carries its male line's keep rows; a protected line moves only by name (2026-10-21)

Rule: (1) A female twin is covered by its male line's row in the
`variety-keep`, `spell-nofix`, `spell-skip` and `link-keep` lists; readers
ask `tools/tree/align.py#listed_key` (`link-keep`:
`tools/links/link_marks.py#keep_row`), never membership.
(2) No script edits a record the `variety-keep` or `spell-nofix` list names,
a twin through its male line included: `player_sex split` and `reslot`
refuse it, and `batch-apply` even with `--force`, unless `--allow-protected
<id>` names that record. In all three an allowed id that nothing edits
refuses the command.

Why: the owner approves an edit of a protected record one at a time
(DEC-0003), and a twin needs the exemptions of the line it copies.

Rejected: (1) `<id>F` rows in the lists: every split would need an owner
edit. (2) A set subclass whose `in` knows twins: set operations return a
plain set and drop the rule silently. (3) A blanket `--allow-protected`, or
letting `--force` pass a listed item.

## TOOL-0424. The verdict table is the one source of which lines gender the player (2026-10-22)

Rule: (1) `player-sex-reviewed.tsv` holds one verdict per spoken line of a
split kind (twin, none, or a checked `full-slots`, DEC-0390(4)), hashed on
its text and Choice labels; it is the scan's only source. (2) An unreviewed line
(`tools/checks/player_sex_scan.py#classify`) fails the check set,
unratcheted; the scan exits 0, so sweeps list it. (3) Only
`player_sex_review` commands write rows, from the line as it stands, all or
nothing.

Why: a sweep reads only what nobody judged, and an edit that voids a verdict
cannot pass unseen.

Rejected: (1) Positives only: a clean line looks unread. (2) The pair
table's male hash: a split next door voids it. (3) Keying by topic always: a
rename fails the rows. (4) Ratcheting unreviewed lines: it allows a rise.
(5) Keeping the regex rules as a guard: they found nothing new. (6)
Importing a sweep's valid part: a misspelled id turns a twin into a none.

## TOOL-0429. A pass that edits dialogue judges player sex on its lines (2026-10-22)

Rule: (1) The batch workflow's verifier gives each unsplit spoken line of a
split kind it checks a player-sex verdict on the line as its file leaves it.
(2) `just run finish` writes them through `player_sex_review run`, dry-run
before apply (a failure blocks it) and for real after; it sets aside a
verdict whose text a dispute changed, and names the run's lines still
unreviewed. (3) The sweep and the verifiers judge by one file,
`docs/briefs/player-sex-verdict.md`, which each workflow names as
`VERDICT_RULES`.

Why: an edit voids a line's verdict (TOOL-0424), so every dialogue pass
would otherwise stop at the check set.

Rejected: (1) A `twin` or `none` call per line: each ends in a full scan.
(2) Verdicts in the journal's verify result: disputes key by id alone, and
an INFO id can sit in two topics. (3) Blocking apply on a missing verdict:
the check set fails it.

## TOOL-0440. A commit passes on reused results; a release or ratchet on a full run (2026-10-21, amended 2026-11-13)

Rule: `just precommit` runs `just check-quick`, which reuses each stored
result whose inputs are unchanged (`tools/checks/cache.py`). A release
runs the full `just check` itself (`tools/build/release.py#run_checks`).
`--ratchet` refuses partial receipts, reused rows and rows that cannot say
(`tools/checks/runner.py#reused`); it reads the rows, so no receipt-level
flag can vouch.

Why: A full run reran every check per commit (292 s wall); replaying the
saved cache entries, a commit touching one tool or only docs reran about
25 s of checks plus the unit tests. A stale pass can slip through a gap
`tools/checks/cache.py` lists; the release's full run bounds it.

Rejected:
- A full run per commit: minutes each for a rare gap.
- Reuse only for docs-only commits: a one-tool commit saves as much.
- A reused row passing a release or ratchet: nothing bounds the next gap.

## TOOL-0448. Gates hold the doc rules, in the commit that breaks them (2026-10-22, extends DEC-0447)

Rule: The check set holds the citation rules of DEC-0447. `just cites` fails a cite that is not one live token or names a
missing Rule item, `just digest`
an entry the digest misses, `just orphans` an evidence file, brief or plan
nothing live cites. Size budgets are advisory (TOOL-0867).
A commit that deletes or moves an entry, plan, brief or evidence file
therefore rewrites every inbound cite and deletes what it orphans. A
check that parses a format fails when it finds nothing.

Why: a rule no check holds erodes with each deletion, and a dead or
old-spelled cite hides from `git log -S`. A parser of stale headings
would pass on nothing.

Rejected:
- One cleanup sweep at the plan's end: it meets the broken cites after
  their context is gone.

## TOOL-0452. A run lives in git, and `run finish` drafts its commit subject (2026-10-22, extends DEC-0447)

Rule: STATUS keeps no run log and the run-log archive is gone. `just run
finish` prints a draft commit subject ending in `(RUN-A###)` and a body
line with the run's counts; the number is `--run`, else one past the
largest run id in git log (`tools/runs/run_loop.py#next_run_id`). The run's
commit carries that subject, so `git log --grep RUN-A###` finds it.

Why: the run log was 200 KB of STATUS and retold each commit
(plan/261022-1259/D9, E4). Counting from git log needs no second list to
keep in step.

Rejected: a commit-msg hook that demands the token (plan/261022-1259/RI6);
a separate counter file, a second copy of what git log holds.

## TOOL-0453. Every script literal pairs with its English, a twin's apart (2026-10-22, extends DEC-0258)

Rule: `tools/checks/twin_drift.py#literal_pairs` pairs a DialogueInfo whose
id is no English id (a female twin, a regenerated id) through the English
text align gave it: the English lines of its topic that say that text,
when their scripts show one list of literals. A female twin's literals
group apart, under "any [PcSex 1]", as its text does (DEC-0388).

Why: the id lookup alone left out about a third of the result scripts
with literals, and 37 drifting buttons with them.

Rejected: pairing by position in the topic, which regenerated ids do not
keep; one group for a twin and its male line, which reports every button
a female player says in the feminine.

## TOOL-0456. Voice twin drift is ratcheted at 0 (2026-10-23, extends DEC-0455)

Rule: `tools/checks/twin_drift.py#collect` selects lines by speaker before
preparing text. Count speakerless groups heard only in Voice topics
separately. Any drift there fails `just check` through the zero `voice`
ratchet. Written sounds stay excused (`tools/checks/twin_drift.py#is_bark`).
A `twins-keep.tsv` topic row excuses a group that must differ.
A single Spanish variant cannot drift, so
`tools/checks/twin_drift.py#frame_groups` skips its English comparison.

Why: DEC-0455 holds the twins rule in Voice topics, and RUN-A415 left 0
Voice groups. A count no check holds drifts again with the next pass.

Rejected: folding the Voice groups into the `speakerless` count, which
would hide where a new group sits; a gate in the check runner, which a
ratchet at 0 already gives.

## TOOL-0457. `run finish` accepts the pairs a run edited whole (2026-10-23, extends TOOL-0429)

Rule: `player_sex sync --drafts`, which `just run finish --apply` runs over
the lines a run edited, accepts the draft pairs and also each accepted pair
whose two halves both moved and are both listed
(`tools/checks/player_sex.py#sync`). A pair the run moved on one side
stays `changed` for the gate.

Why: `--drafts` took only drafts, so in RUN-A415 the 103 pairs whose halves
the run unified together still failed "both halves changed" until a hand
sync. The verifier checked both halves side by side; that is the agreement
the gate asks for.

Rejected: syncing every edited pair, which would hide a twin that did not
follow its male line; leaving the hand sync as a step of the run.

## TOOL-0459. Lint fails a person's name lowered in a name (2026-10-23)

Rule: `lint` reports `name-shape.lowered-name` for a lower-case word in a name field (not an Npc) whose capitalized form is a word of a Spanish Npc name of two or more words, and which the English name capitalizes (`tools/terms/glossary.py#lowered_names`). The fix is a `proper-nouns.tsv` row and the capital.

Why: sentence case lowers any word the proper-noun table lacks; the release audit found "Llave de dura gra-Bol" and "Cadáver de pop je", and the check found "Cofre de Ervis verano".

Rejected: one-word Npc names as sources ("Berserker", "Kanet" are a class and a plant); splitting hyphenated names ("Zelma-Alit" lends "Alit"); a keep table, which no hit needs.

## TOOL-0460. Twin drift holds a script literal to the record that repeats it (2026-10-23, extends TOOL-0453)

Rule: a literal group also takes each Journal entry, GameSetting value or Book text whose English, one of its lines (past a play's "NAME:" label) or one quoted passage equals the literal's English, end punctuation and quote marks aside, at 20 characters or more (`tools/checks/twin_drift.py#record_pairs`). The record's Spanish must hold the literal's Spanish as such a span.

Why: literals were compared only with literals; the stone scripts, bolvynScript and playScript drifted from the journal, GameSetting and book that print the same words.

Rejected: plain substring matching (short buttons match any book); comparing spans by index (books rewrap lines); a separate count, since a `twins-keep.tsv` row of kind literal covers a group that must differ.

## TOOL-0462. A spoken line a woman says takes no masculine word about its speaker (2026-10-23)

Rule: `speaker-sex` (`tools/checks/speaker_sex.py`) reports a Topic, Greeting, Persuasion or Voice line a female Npc can say and reach whose Spanish describes its speaker in the masculine: a first-person verb before a word whose regular feminine the plugins write ("-o", "-or", "-ón", "-án"), "soy el" or "soy %Name, el" before one, "soy un/uno", "Encantado", "yo mismo". A line after a Female line under its exact conditions is not hers; an NPC no Spanish cell holds is placed by the English masters, so the check runs after `align`. A `speaker-sex-keep.tsv` row excuses a line; the ratchet holds 0.

Why: the release audit found 15 "Soy sanador" lines and "Soy %Name, el gondolero", which the "-o" rule missed; Vivec's gondoliers stand in cells the plugin leaves out.

Rejected: "-és", whose only pair is the verb "interesa"; a fixed word list.

## TOOL-0463. A none verdict that a split twin contradicts needs a note (2026-10-23)

Rule: `player-sex-scan` counts a line unreviewed when its none row has no note and the line holds a short comma-set phrase ("¿Qué puedo hacer por ti, Amigo de Sangre?") that some split twin makes feminine (`tools/checks/player_sex_scan.py#doubted_address`). A `player_sex_review none --note` ruling clears it.

Why: an audit row marked Lord Irarak's "Amigo de Sangre" none, while Greeting 2 splits it; the verdict table, the scan's only source (TOOL-0424), had no cross-check.

Rejected: matching the twins' changed words anywhere in a line (427 to 1427 hits); English vocatives, which do not say which words a twin changes.

## TOOL-0464. A placeholder is the engine's built-in name; letters glued after it are text (2026-10-23)

Rule: `typography` and `batch-apply` read a %token as OpenMW does: the first built-in name the text after "%" starts with, any letters after it plain text (`tools/checks/typography.py#token_parts`). So the English "%PCRaces" is %PCRace and "s". The `glued` rule rejects letters attached to a Spanish built-in token. Apply refuses an item that adds one.

`tools/checks/typography.py#problems_of` skips scans when required punctuation is absent. A tag or placeholder in either language requires comparison.

Why: the audit unglued "%PCRaces" (it printed "Elfo oscuros"); both gates read it as its own token, so the fix needed `--force`, and no check flagged the two lines still glued.

Rejected: a keep row per fixed line; a fixed list of plural tokens, which misses "%PCNames" and the next one.

## TOOL-0465. Only "keeps archaic register:" turns off the batch variety gate (2026-10-23)

Rule: `batch-apply` skips the variety gate for an item only when its note starts "keeps archaic register:", at its start or a sentence's (`tools/edit/batch.py#VARIETY_KEEP`), the form the variety brief sets.

Why: apply skipped the gate for any note holding "keeps", and the workflow tells writers to start a note "keeps" whenever something stays: a twin's wording or a link silenced the gate.

Rejected: a note that merely starts "keeps", which most player-sex and link notes do; a new keep field on the item, which no brief asks for.

## TOOL-0466. A batch that leaves a pair's halves alike is refused (2026-10-23)

Rule: `batch-apply`, dry run included, refuses an item on either half of a player-sex pair when the batch leaves the twin saying what its male line says (`tools/checks/player_sex.py#identical`), unless either half's note starts "unsplit:" or "identical:", or the pair row's note starts "identical:" (`tools/edit/batch.py#twin_identical_fails`).

Why: an audit batch made a pair identical with no note; the dry run passed it and only the `player-sex` gate after `run finish` found it.

Rejected: a warning, which a run reads past; reading only the edited half, which misses a male line rewritten into its twin's words.

## TOOL-0467. An errata row may fix a script's mis-closed string (2026-10-23, extends TOOL-0370)

Rule: a `script_text` row may change only `'` into `"` where the master's `'` sits inside an engine string and, fixed, closes the string its `"` opened (`tools/build/errata.py#delimiter_fix`). Was is the master's script; `just build` replays the fix on core's Spanish script and refuses a core script that lacks the same swallowed code in the same string, or whose repaired code differs from the master's fixed code (`tools/build/errata.py#replay_fix`).

Why: the engine ends a string only at `"` (references/openmw f4bec414, `components/compiler/scanner.cpp#Scanner::scanName`), so the forged deed Choice mis-parses; core keeps the master (DEC-0348(3)), and a fix that keeps every character but a delimiter changes no text (DEC-0431(6)).

Rejected: fixing core. A free-form script row: it could change text or code. Matching the Spanish by its words.

## TOOL-0468. A topic rename re-hashes the pairs it moves (2026-10-23)

Rule: `rename_topic.py` re-hashes, under the new id, the male half of each player-sex pair in the renamed topic whose hash matched the old id (`tools/checks/player_sex.py#rehash_renamed`). A pair that had already moved keeps its hash and still fails.

Why: `male_hash` holds the topic, so renaming "sigue tu camino" left its pair failing the gate with nothing changed.

Rejected: a topic-free male hash, which would miss a line moved to another topic; syncing every pair of the topic, which would accept a half that moved before the rename.

## TOOL-0471. PfP leads are tracked by version and fingerprint (2026-10-23)

Rule: `errata.tsv` has a last column `lead`, empty or `pfp`. `layers/core/tables/pfp-leads.tsv` holds each judged PfP lead: version, record, `core_id` when core regenerated the id, a fingerprint of PfP's logic changes (`tools/pfp/leads.py#fingerprint`; text, order and sound fields left out), verdict and reason. `tools/pfp/leads.py diff` sorts a PfP version's leads into new, changed, dropped and unchanged, and with `--chunks` writes review chunks for the first two; `import` writes the verdicts and appends the `log` rows, all or nothing. The `pfp-leads` check ties each `pfp` row to a `log` lead and back, without PfP's files.

Why: DEC-0477(4); a new PfP version should cost a review of what changed, not of every lead.

Rejected: citing the PfP version in each row's evidence (rows never cite PfP); keeping only accepted leads (every out verdict would be reviewed again).

## TOOL-0474. Errata: quest flags, variable ties and regenerated ids (2026-10-23)

Rule: (1) A `quest_state` row with a null was adds the flag, and one with a null now removes it; no other row has a null now. (2) A topic tie is the variable: another line of the topic tests it with a filter of any type or names it in a speaker field. A Function is tied by a sibling testing the same function. (3) `just align` writes `<aligned>.ids.tsv`, the core-to-English pairs of regenerated ids, and the `errata` check finds a row's English there. The check ignores a slot variable's case and checks every English copy of an id in two topics. (4) `leads.py import` takes a row's topic when its id sits in two core topics.

Why: tes3conv omits an absent flag and refuses null; a sibling may test an NPC or faction another way.

Rejected: matching the filter type in ties; rebuilding the pairing per check.

## TOOL-0476. Errata rows take Npc, Creature and Spell fields (2026-10-23, extends TOOL-0471)

Rule: (1) `tools/build/objects.py` lists each type's fields a row may change (DEC-0475(1)). A bit row (`flags.PERSISTENT`, `npc_flags.FEMALE`, `ai_data.services.<NAME>`) sets or clears one bit (booleans), keeping every other. An append row, `effects[N]` with null was, adds one whole effect at the next index. (2) The plugin carries core's whole record. (3) The `errata` check judges each record as all its rows leave it: an id, rank, enum or effect argument the masters lack, or a head or hair off the NPC's race and sex once a row changes one of the three, fails (`ref`), as does a change OpenMW ignores (`inert`). (4) `leads.py` fingerprints only those fields, one diff per bit, skipping inert changes.

Why: OpenMW replaces a whole record and silently clears an unknown id; a whole-string flag row could drop a hex bit.

Rejected: whole-string flag rows; fingerprinting every field; a whole effects list row (could drop an effect).

## TOOL-0478. esm-reverts compares script ids (2026-10-23, extends esm-reverts)

Rule: Once the masked logic matches, `esm-reverts` compares a script's or result script's non-visible quoted strings with the master's, in order: ids, AddTopic arguments and Say sound paths, ignoring case and slash direction. Only a topics.tsv rename passes. MessageBox, Choice and Say text is left out; a cell function's arguments are cell values (TOOL-0633).

Why: the logic mask hid every literal, so `ModPCFacRep "Imperial Legión"` passed; OpenMW ignores an unknown faction id silently, so three BM_MoonSugar lines never moved the Legion reputation.

Rejected: a separate check, which would repeat the pairing of re-created infos; pairing infos by id alone, which misses exactly those.

## TOOL-0480. Mod layer tooling and checks (2026-10-23)

Rule: `tools/mods/` pins, fetches, generates and releases a mod layer (`just mod-fetch`, `just mod-pin`). `just check` runs each mod layer's set after core's under one receipt, as `<layer>:<check>`: `mod-source` (the pin, naming changed records), build, `mod-coverage` (every visible string is its row's Spanish; the exact record set), `esm-reverts` against masters plus the mod, `cell-names`, `load-order` (OpenMW's merge of the release order: no resurrected topic, no English left live), `layer-clash`, spell and typography. A missing source fails. The fingerprint holds each source's hash; check-quick may reuse these checks (TOOL-0522).

Why: a core change can break a layer unseen, and the source sits outside git.

Rejected: a receipt per layer, which the gate would pass with core's alone; skipping a missing source.

## TOOL-0481. Draft mod layers and implicit core text (2026-10-23)

Rule: a mod layer's `[mod] draft = true` makes its build emit every record it can and write the rest, each with a named reason, to `tmp/<layer>/<plugin>.refused.tsv`; without it any refusal fails the build. A draft's `<layer>:<check>` rows print their counts as `draft` and gate nothing, but a crash or a failed build still fails the run; no release ships a draft (TOOL-0648). A visible string with no text row takes the parent partner's Spanish while their English is equal. The pin keys exterior cells and path grids by grid. Amends TOOL-0480.

Why: Patch for Purists is built in phases (`docs/plans/20261023-pfp-replacement-layer.md`), and a partial plugin must not hide what it leaves out; a row per string core already translates is noise.

Rejected: gating only the supported kinds; a branch; a `core` row per string.

## TOOL-0482. A mod layer's own records (2026-10-24)

Rule: a mod layer's own Spanish is sparse tes3conv records in its `plugins` part, one file per type (`tools/mods/store.py`): the emitted identity, the owned fields, an `_english` fingerprint per field, script `literals` (English to Spanish; the code stays the pin's) and `_note`. A changed English makes a string stale. A change of only spacing, punctuation or case takes core's Spanish once `keep/format-reviewed.tsv` lists it. `just ctx`, batch-extract and batch-apply and `just run` take the layer; `tools/mods/strings.py` lists strings by kind and reason. Spell, typography, glyphs, variety and notes read own strings. Amends TOOL-0480, TOOL-0481.

Why: the batch tools and core's gates then work on a layer's text (`docs/plans/20261023-pfp-replacement-layer.md`, D2, D3, I5).

Rejected: a TSV text table, which needs its own tooling; storing whole Spanish scripts, which drift from the pin.

## TOOL-0483. A mod layer's dialogue order (2026-10-24)

Rule: a mod layer's lines take their place from the mod's English order mapped onto core's ids per Spanish topic (`tools/mods/topic_order.py`): new lines keep the mod's id, DELETED lines delete core's, core's other lines stay after their predecessor. A topic core renames per master takes each line where core's file holds it; a new topic takes its id from the layer's `topics.tsv`. `load-order` replays the plugin, and a draft's `placed.json`, against that order. `<layer>:linkmap-learnable` keeps the layer's topics learnable. Amends TOOL-0480, TOOL-0481.

Why: PfP adds, moves and deletes lines and adds topics (`docs/plans/20261023-pfp-replacement-layer.md`, G3-G5); the mapped English order keeps core's sex twins whole, and a new topic no Spanish line names would pass.

Rejected: the mod's prev_id through the id map (core's twins move lines); ordering each English topic alone (merged topics overwrite each other); `linkmap check` on a layer (no aligned table).

## TOOL-0484. A mod layer keeps core's sex splits (2026-10-24)

Rule: a line core splits by player or speaker sex (`tools/mods/renames.py#Maps.copies`) lands on each half: the mod's line under the half's id, with core's PcSex filter in the highest free slot and its speaker sex. A half's text is the layer's own (keyed by the half's id, fingerprinted on the mod's English of its line), else core's while the English matches; one half owned alone refuses the others. A moved split carries its copies; a DELETED one deletes them; six full slots refuse. `<layer>:player-sex`, `:speaker-sex` and `:phrase-forms` judge the plugin as loaded. Amends TOOL-0483.

Why: plan I4 and G6 (`docs/plans/20261023-pfp-replacement-layer.md`). OpenMW moves only an INFO whose prev_id changed, so a twin left behind would split from its line.

Rejected: refusing every split (845 lines lost); forking the core checks; a twin row keyed by English.

## TOOL-0485. Each layer lists its deviations; a mod layer declares its logic changes (2026-10-24)

Rule: each layer.toml names a `deviations` tag, and the layer's `DEVIATIONS.md` holds one `DEV-<TAG>-N` entry (Source, Ours, Records, Why, and a Cost when it is a concession) for each way its shipped plugin behaves or reads differently from its source beyond the translation, citing the entry that holds the reason. `deviations` checks tags, rising ids and shape; `cites` resolves every `DEV-` cite. A mod layer changes the mod's logic only by an `overrides.tsv` row (tools/mods/overrides.py): drop a filter slot, or keep a split line whole with core's copies DELETED and our own text. A row names a live entry with a brief why and the fingerprint of the mod's filters; the build and its checks read the same rows. Amends TOOL-0484.

Why: the owner (2026-10-24): every deviation is declared and found by `rg 'DEV-'`, never hand-patched.

Rejected: DECISIONS entries per record; hand-edited records; digest or orphan coverage of DEV entries.

## TOOL-0486. Every excuse esm-reverts makes names its deviation (2026-10-24)

Rule: `esm-reverts` counts each excuse it makes in code by category, and tools/checks/check_esm_reverts.py#DEVS names, per layer tag, the DEV entries that state each category; a category that excuses anything with no live entry behind it fails the check (`undeclared`), and the report lists each category's count and entries. What a layer ships beside its records (`.top` files, the font line) is a fixed list whose entries must be live. A row of `esm-drift-keep` reads `<DEV id>: <why>`, the why citing its DEC or TOOL entry (tools/checks/deviations.py#note_problem, shared with `overrides.tsv`). Amends TOOL-0485.

Why: a logic change must not land without a DEV entry, and the survey of a layer's deviations becomes the tool's, not a scratch script.

Rejected: a DEV cite per excused record; the categories are what the entries state.

## TOOL-0488. One Spanish topic id per English topic, unless declared a fold (2026-10-24)

Rule: `just topics` fails a Spanish Topic id that `topics.tsv` pairs with two English ids, the masters counted as one, unless each of its rows reads `<DEV id>: <why>` (tools/checks/deviations.py#note_problem) citing its DEC entry; such a note on an unshared id is stale. `rename_topic.py --english <id>` renames only the record whose infos vote for that English topic, with its registry row, its lines' `dialogue` and player-sex rows, and the AddTopics whose English adds it; links.tsv `topic` rows stay for `linkmap check`. An esm-reverts category naming no entry fails.

Why: "Empire" and "the Empire" shared "Imperio" unseen and shadowed lines (DEC-0487).

Rejected: one master at a time (the engine merges across them); moving the shared id's link rows by guess.

## TOOL-0490. A mod's plugin keeps more of core: voiced text, journal flags (2026-10-24)

Rule: a mod's changed or new line on a Spanish clip of the parent's takes the text of the parent's line on that clip (its own line's, else the clip owners' one text, else, for a clip no line owns, the one text the parent's Says of it speak (`tools/mods/renames.py#Maps.clip_says`), else refused `voice`; tools/mods/generate.py#Generator.voice); its status is `voiced`, and an own entry for it is a store problem. A female twin's format-only change takes its male line's review row. A journal entry keeping the masters' quest flag takes the parent's (`carry_quest_state`).

Why: plan D4 (voice-text); DEV-CORE-9's flag fixes. TR's Hello "Thank you." 135151231317999818 plays Flw_DM004, which only core's followers' Says play, and was refused with no owner.

Rejected: the mod's words on a Spanish clip; a review row per twin; an override row per flag.

## TOOL-0491. Mod layers declare their load order (2026-10-24)

Rule: `[mod] after` in a mod layer's `layer.toml` names the mod layers of the same parent it loads after (tools/layout.py#Tree.loads_after); the tree visits them first. `load-order` also replays the parent, each earlier layer's placed plugin and the layer's in that order (tools/checks/load_order.py#combined): every record is live from the last plugin that emits it (or, one that plugin leaves out, from its English mod with the build's values), and each layer's line order holds among the lines its plugin writes. A layer's check set builds the layers it loads after, and its `load-order` and `layer-clash` wait for their builds (tools/checks/runner.py#after_of). Expansion Delay loads after PfP.

Why: plan D7, G8 and I6: two replacement plugins change the same records, and the release order decides which wins.

Rejected: ED mastering PfP, which would require PfP; two ED builds.

## TOOL-0492. The spoken-line checks run on a mod layer as the engine reads it (2026-10-24)

Rule: on a mod layer, `player-sex-scan` reads the built plugin's spoken lines of a split kind (tools/checks/player_sex_scan.py#mod_scan): a line's verdict is the layer's own row, else the parent's whose hash matches its text, and only the layer's rows can be stale. `twins` runs over the parent's aligned rows with the plugin's lines in place (tools/checks/twin_drift.py#mod_rows) and gates every count at 0. `just run finish` writes a mod run's verifier verdicts into the layer's table. In every layer, `speaker-sex` lets a Not- filter bar only a speaker it matches, never comparing its value (tools/checks/speaker_sex.py#passes; references/openmw f4bec41 apps/openmw/mwdialogue/filter.cpp#Filter::testSelectStruct).

Why: the layer gains its own spoken Spanish in P5; the value comparison reversed the engine on PfP's Khuul lines.

Rejected: copying the parent's verdicts into the layer; keep rows for misjudged lines.

## TOOL-0493. A mod layer's batches judge their links (2026-10-24)

Rule: a mod layer's batch item for a Topic, Greeting or Persuasion line carries `links`, its rows in the parent's `links.tsv` and the layer's own (tools/links/linkmap.py#mod_spoken, over the masters, the parent and the layer's placed plugin from a fresh run). `apply` judges `links_new` and `unprotect` as core's does (`linkmap.check_rewrites`) and writes the rows it adds or drops into the layer's `links.tsv`; a parent `link` row it would drop fails the item (tools/mods/batch.py#links_of).

Why: P5's new lines must teach PfP's topics (`pfp:linkmap-learnable` lists them lost), and an undeclared link would pass unseen.

Rejected: hand rows after the run; writing into the parent's manifest.

## TOOL-0494. A check skips work only behind an exact test (2026-10-24, extends TOOL-0405)

Rule: A check skips a walk only behind a test that is a superset by construction, and a unit test still names a problem through the slow path: `glyphs` walks only a file whose raw bytes hold a character outside the font, or a JSON escape that could hide one (`tools/checks/glyphs.py#Drawable`). Work repeated inside one run is done once: `variety` scans each distinct text once, `phrase-forms` reads the plugin tree once for both passes, `esm-reverts` builds the vanilla world once; `load-order` branches copy-on-write (`tools/mods/merge.py#Merge.own`). `spell_env` runs a plain `just spell` recipe in its own process (`tools/checks/zygote.py#plan`), so spell keeps the loader's parse.

Why: these walks and re-parses cost about 8 CPU seconds per `just check`, with no change to any output.

Rejected: caching results across runs, which can go stale; a literal prefilter for the variety gate (the rules it cannot filter cost as much as the gate).

## TOOL-0495. A mod string finds core's partner and twins by its words (2026-10-24, amends TOOL-0482)

Rule: a script literal with no identical literal in the parent's script pairs with the parent's one literal of the same words (`tools/mods/generate.py#parent_literal`, the `store.format_only` test), so it is a `format` string: it takes core's Spanish only through a `format-reviewed.tsv` row, else our own. A batch item's `twins` and the layer's `just ctx` list core's records of the same field with the same words (`tools/mods/batch.py#twin_key`), the identical English first; a twin that differs in format shows its `en`.

Why: in P5, 463 PfP literals ("Read Charter" against "Read Charter.") asked for new Spanish, and verifiers missed core twins that differ by a double space (BM_WolfGiver).

Rejected: collapsing only spaces, which misses the trailing periods; shipping core's literal without a review row; pairing a literal with two candidates.

## TOOL-0496. A mod layer drops a parent link row, and rows follow a moved text (2026-10-24, amends TOOL-0493)

Rule: a mod layer's item drops a parent `link` row by unprotecting it with a note (`"unprotect": [[topic, note]]`); apply writes a `drop` row, a kind only a mod layer's `links.tsv` holds, and a later `links_new` of that topic takes it out. Where the mod moves a text to another INFO of the same topic and speaker, the parent's rows follow the text (tools/links/linkmap.py#text_moves, #layer_rows). Batches and `linkmap-learnable` read the parent's rows so; a drop row that names no parent row fails.

Why: PfP's English drops links core's rows declare ("Mournhold" for "Almalexia") and swaps the texts of some lines, so faithful Spanish failed apply and writers added glosses.

Rejected: editing core's `links.tsv`; hand-written move rows, which go stale when the pin changes; glosses that keep the old link.

## TOOL-0497. A mod layer splits its own lines by player sex (2026-10-24, extends TOOL-0484)

Rule: a `split` row of a mod layer's `overrides.tsv` splits a line the parent does not split: the line takes `PcSex 0` in its highest free slot and its twin `<id>F` follows with `PcSex 1` on the line's sound path (tools/mods/generate.py#Generator.own_split). The twin's text is our own; once it is, so is the line's (`halves_agree`). A row on a line the parent splits, or one the mod deletes, stops the build. `player-sex` holds the pair as accepted, and `esm-reverts` does not count it as a parent's split. `python3 -m tools.mods.overrides rows --change C --note N [--write] <id>...` writes the rows, by the mod's id or the parent's.

Why: PfP's new "Master?" and 92 other lines gender the player, and no tool split a mod line.

Rejected: a split in the store alone, with no logic row.

## TOOL-0498. Mod layer tools read bare ids, kept text and spacing as core's do (2026-10-24, amends TOOL-0480)

Rule: (1) Where a mod's script names a renamed cell or topic bare (`ShowMap Ghostgate`), the build writes core's Spanish quoted in its place (tools/mods/generate.py#hidden_ids); a bare value followed by another word, or written bare twice on its line, still stops the build. (2) `variety` scans a mod layer's own text of a record its `variety-keep` names and counts it kept (tools/checks/variety.py#own_hits). (3) `twins` folds runs of whitespace in the English. (4) `esm-reverts` maps PfP's `journal-flags` to DEV-PFP-10.

Why: in P5 the build refused PfP's bare cell names, every kept own Book showed as stale, and lines differing by a double space made two groups.

Rejected: editing each script in the source, which the next pin undoes; inheriting core's `variety-keep`, which each layer holds as its own protected list (TOOL-0412).

## TOOL-0500. `typography` checks one spelling per name, placeholder case and capital names (2026-10-24)

Rule: `tools/checks/name_forms.py` adds four rules: `name-form`, a label (Npc, Creature, topic, cell, or a word of one) spelled with other inner case or separators, on the side used under half as often; `name-s`, a topic word's "s" lost to an English possessive ("de Rilm"); `placeholder-case`, a placeholder neither in `CASED` nor lower case; `name-capital`, a `name` starting in lower case. Two labels may differ (Ald-ruhn, Ald'ruhn); spell-nofix records are not read. Core's `typography names` count is ratcheted, a mod layer's gates at 0.

Why: DEC-0499's slips came from reading PfP; run on the tree before it, these rules find all but Vatinius.

Rejected: keep rows for findings awaiting the owner; edit distance, which catches Vatinius among many names a letter apart; exact placeholder case, as vanilla writes "%name" 68 times; any final "s", which flags plurals and surnames (Menas, Mena).

## TOOL-0501. `twins` compares lines that differ only by a race name (2026-10-24)

Rule: `tools/checks/twin_drift.py#race_groups` groups one speaker's or one speakerless topic's lines whose English differs only by a race name in one place; their Spanish must agree outside the race word but for gender agreement. Race names come from the Race records in the aligned table; a Spanish one reads as one word in any gender and number. A group that must differ is a `twins-keep.tsv` row whose en is the frame ("<race>?"). Core's `twins races` count is ratcheted.

Why: Tribunal's "Strange customs, strange ways, <race>" said "modos" for some races, "formas" for others, and identical-English twins never met them.

Rejected: a hand-kept Spanish race list, which a mod's race outgrows; finding the slot by common prefix and suffix, which swallows drift beside it; class and faction slots, whose names ("Guard") are common words.

## TOOL-0502. `rename_topic` carries a rename into mod layers (2026-10-24)

Rule: A topic rename carries into each mod layer below: its store, links.tsv (`drop` rows too), player-sex verdicts and format-reviewed keys. Keep rows naming the topic follow in every layer (`tools/edit/rename_topic.py#KEEP_TOPICS`), errata log rows too; under `--english`, those of the chosen lines. Given a mod layer's store folder, `rename_topic.py` renames a topic the layer's own topics.tsv adds.

Why: Audience and errata rows kept an old topic until KEEP_TOPICS listed them.

Rejected: keying a mod layer's store and tables by the mod's English topic, which every reader would map back to the Spanish id; a separate command per mod layer, a step the caller can forget.

## TOOL-0503. `twins` compares lines that differ only in format (2026-10-24)

Rule: `tools/checks/twin_drift.py#format_groups` groups one speaker's or one speakerless topic's lines whose English has the same words in order (`tools/mods/store.py#words`), and their Spanish must have the same words but for gender agreement. A group shows its most common English line; one that must differ is a `twins-keep.tsv` row naming it. Core's `twins formats` count is ratcheted, a mod layer's gates at 0. Race frames and format twins share one pass (`frame_groups`). `just ctx` lists a line's format twins after its exact ones.

Why: A mod layer matched core's twins by words since TOOL-0495, and core's own twins never met across a moved "?" or a capital: "¿Has encontrado una copia…" and "¿Encontraste un ejemplar…" for one question of Baladas Demnevanni.

Rejected: folding format into every group's key, which excuses punctuation drift between identical English lines; comparing the Spanish exactly, which fails a line following its own English's punctuation.

## TOOL-0505. A `variety-keep` row keeps only the archaic register (2026-10-24)

Rule: `just variety` counts a kept record's archaic-register hits as kept, vosotros and each lexicon rule whose `register` column is `archaic` (`tools/checks/variety.py#KEPT`), and reports its other lexicon hits; a row with none left is stale. `batch-apply`'s variety gate takes the same rule for a record the layer's `variety-keep` names. The list still names the records no script edits (DEC-0003).

Why: a row hid every hit in its record, so "nadie me echará de menos" and "algún que otro" sat in kept books, against DEC-0506.

Rejected: a per-word list of kept forms per row (129 forms over 56 records, churned by every rewrite, and a new column for every reader of the shared list format); a row per kept word, where the lexicon rule's register says it once.

## TOOL-0507. A clip records whether the owner has heard it (2026-10-23)

Rule: every clip's provenance entry carries `review`: a promote, the only way a take becomes a clip, writes `approved` (TOOL-0528); a tool's no-speech mark is `auto` until the owner keeps it. The `voice-text` gate fails any entry that is neither a no-speech mark nor a clip with a known review (`tools/checks/voice_text.py#shape_problems`). `just voice-progress` counts the vanilla files approved, auto and missing, and the README bar shows the auto share in a paler green (`tools/voice/voice_progress.py#counts`). plan/261023-0940/D5, D13, I1

Why: the owner needs to know which clips and marks they have heard, and a release mid-review should show how many (plan/261023-0940/AR2). The existing clips were all picked by ear, so they became `approved`.

Rejected: a separate review list or queue file, which could drift from the clips it names (plan/261023-0940/I3); keeping unheard clips out of git (plan/261023-0940/RI4).

## TOOL-0508. A clip and a twin move's plugin files are published whole (2026-10-23)

Rule: a promoted clip and each plugin file a twin move rewrites are written to a temporary sibling and renamed into place (`tools/tree/atomic.py`, `tools/voice/ui/store.py#Store.promote`, `tools/voice/clips.py#write_records`). plan/261023-0940/D14

Why: a batch will publish thousands of clips and move their twins; a kill mid-write used to leave a truncated mp3 or a plugin file cut off mid-JSON, and nothing would notice the first, while the second breaks the build.

Rejected: a check that finds partial files after the fact.

## TOOL-0509. `just voice-clone` clones a bank from its neutral lines and auditions its tones (2026-10-23)

Rule: `just voice-clone <bank>` samples the bank's longest neutral English lines within the cloning limits, each text once and no grunts, clones them, saves the voice, and makes one test take per tone as a voice-ui candidate (`tools/voice/baseline.py#clone`). It refuses a bank that has a voice or whose voice name the account already holds (an interrupted clone's orphan), and stops when the account has no free voice slot; `--dry-run` prints the sample only. plan/261023-0940/D7, I5

Why: the owner's manual flow, picking lines, joining them, cloning and generating, does not scale to 17 banks. A neutral base voice with tags for the other tones needs one slot per bank (plan/261023-0940/E2, E8).

Rejected: deleting an old voice to free a slot (the owner's call each time); re-cloning a bank that has a voice (done by hand in voice-ui).

## TOOL-0512. Voice-ui plays the audio a voice was cloned from (2026-10-23)

Rule: voice-ui's "Training audio" button plays the selected voice's training audio as ElevenLabs keeps it, fetched once into the layer's tmp folder (`tools/voice/ui/store.py#Store.training_audio`). It works for any cloned voice, hand-made or auto.

Why: judging a clone means hearing what it was cloned from. The bank's newest built sample is not that: it changes with the next build, lives in a throwaway folder, and hand-made voices from older samples have none.

Rejected: playing the local sample named by the voice's `cloned_from`, which voices cloned before that field, or whose sample was deleted, lack.

## TOOL-0513. A tone may have its own cloned voice (2026-10-23)

Rule: `just voice-clone <bank> --tone <tone>` clones one tone its own voice from the bank's lines of that tone, for a bank that has its base voice, saves it in the tone's entry of the bank's `tones` map, and makes one test take (`tools/voice/baseline.py#clone`). Voice-ui shows each tone voice with its own Preview and Training audio buttons, and checks a take against the voice its line's tone speaks with.

Why: on d/m, a clone of the aggressive lines beat the neutral base voice tagged `[angry]` on 3 of 4 lines and tied on the fourth. ElevenLabs advises cloning one speaking style per voice.

Rejected: a clone per tone for every bank (30 slots cannot hold them; fear has about 10 lines a bank, and pain lines keep their English); one clone from all of a bank's lines (a mixed style clones less predictably).

## TOOL-0514. Fill marks likely nonspeech; the owner confirms in review (2026-10-24)

Rule: a pain line, a bracketed direction ("[Gruñe]", an ElevenLabs tag), a line whose English is one word naming a sound ("Sigh."), or one whose Spanish reads as its English is a grunt candidate (`tools/voice/ui/catalog.py#grunt_candidate`); so is a file no text describes. `just voice-fill` marks each unvoiced, unmarked one no speech (`review: auto`) before spending credits (`tools/voice/baseline.py#auto_mark`). Review plays those marks' English: keep confirms one, voice it swaps it for a candidate; a line with a candidate or clip is never marked again.

Why: the owner wants nonspeech skipped without a hand pass first. Equal text is not proof ("¡No!" is a word, plan/261023-0940/E5), so every mark waits for the owner's ear. A named sound ("Humm." / "Canturreo.") never reads as its English; h/f's fill voiced the word.

Rejected: marks with no review (a word would keep its English unheard); proposing only (plan/261023-0940/D4), a hand pass before every fill.

## TOOL-0515. `just play` starts every layer's fresh build in a profile of its own (2026-10-24)

Rule: `just play` builds core once and each mod layer onto it, then writes `tmp/playtest/openmw.cfg` (`tools/build/playtest.py`) and starts OpenMW with `--replace=config --config` on it. The profile keeps the player's own lines outside our release blocks, then installs as LEEME.txt does: each mod's English source folder, core's assets and out folder with its fallback lines, each mod's out folder. Saves stay in the profile; arguments go to OpenMW. Given a whole download, `just mod-fetch` also places its meshes and textures (`tools/mods/source.py#fetch_download`).

Why: an in-game test of core with Expansion Delay and PfP meant pasting three blocks into the player's own `openmw.cfg` and editing paths by hand. A profile that reads that file and never writes it leaves the player's game as it was.

Rejected: installing into `OPENMW_DATA`, which overwrites the player's files; a profile that drops the player's own lines, which would test without their other mods.

## TOOL-0516. `tools/build/buttons.py` draws the book, journal and main-menu buttons (2026-10-24)

Rule: every `tx_menubook_*` and `menu_*` button is drawn from `layers/core/tables/buttons.tsv` (texture, Spanish word, width, style: book ink or main-menu gold) in the layer's own font, at four times the design size, in three states; `--check` fails on a word that does not fit or a texture with no row. A button's word is the game's GMST where one exists, so Take reads "Recoger" (`sTake`, DEC-0041).

Why: the shipped buttons were upstream art, the book ones 64x32 and blurry on any modern screen, and Tribunal's Options and Quests buttons were missing, so they showed English. OpenMW scales a button's image to its design height (`apps/openmw/mwgui/windowbase.cpp#BookWindowBase::adjustButton`, `apps/openmw/mwgui/mainmenu.cpp#MainMenu::updateMenu`), so a larger image is sharper at the same size.

Rejected: upscaling the old images, which stays blurry and upstream; drawing by hand, which no one can redo for a new word.

## TOOL-0517. `tools/build/bookart.py` redraws the scroll maps (2026-10-24)

Rule: every map a scroll shows is drawn from `layers/core/tables/bookart.tsv` over Bethesda's original (from MW_DATA's archives): English labels cleared, ink traced to SVG, arrows redrawn, our place names set in our font with a halo clearing nearby ink. The drawing is cropped to its ink, every `<IMG>` tag that shows it (any layer's) gets its shape within the scroll's view, and the texture is a power of two about twice the box. `--check` (a `just check` gate, TOOL-0523) fails on a label no cell, region, topic or place term names, a label under the minimum size, or a map no row or book covers.

Why: the maps were upstream art (DEC-0469). OpenMW draws an image into its tag's box (`apps/openmw/mwgui/formatting.cpp#ImageElement::ImageElement`), cannot load a compressed texture of another size, and gives UI images no mipmaps (`components/myguiplatform/myguitexture.cpp#OSGTexture::loadFromFile`).

Rejected: redrawing by hand (weeks, another look); 377x253 boxes (half blank, taller than the view).

## TOOL-0518. Review keeps the owner's latest decisions; banks sort latest first (2026-10-25)

Rule: keeping a clip or mark, using a take, and swapping a clip for no speech stamp the line's provenance `reviewed` (`tools/voice/ui/store.py#REVIEWED`). The review view lists the newest stamps under the card (`tools/voice/ui/server.py#State.review_history`); Reopen sets a mark back to `auto` and drops its stamp (`State.reopen`); a clip, never unheard, reopens on the card alone, and the card's own actions decide either again. Each bank line carries its latest promote, mark or review stamp (`store.updated_stamp`), and the bank's `sort=recent` orders by it.

Why: the owner promoted a wrong take and approved a wrong mark, and approvals recorded no time, so neither could be found or redone from the review view.

Rejected: a history kept in the browser (lost on reload, and a fix would need its own actions); undoing to the decision's previous state (Reopen plus the card covers every correction).

## TOOL-0519. A bank keeps its voice's favourite tags; review carries a direction (2026-10-25)

Rule: a character's `tags` (TOOL-0611) are the audio tags the owner keeps for its voice (`tools/voice/ui/store.py#prepare_tags`); a save without them keeps them. The voice panel edits them; the review card shows them as buttons that toggle a tag in the direction. In review, the direction last typed or used starts the next card of the same bank and tone, over its line's saved one (`tools/voice/ui/web/src/review.js#carried`); only a retake sends it.

Why: on h/f, retakes tagged "taunting", "condescending" or "sharply" beat the plain voice, and the owner wants them at hand and kept across a run of one voice's lines.

Rejected: tags per tone (tags nudge any line of the voice); carrying across banks or tones (they want other tags); yielding to a line's saved direction (a fill saves one on every line).

## TOOL-0521. A mod check reads the parent's plugins once, through its one `Maps` (2026-10-25, extends TOOL-0494)

Rule: pass one `tools/mods/renames.py#Maps` to helpers and use `Maps.sibling` for siblings. Both views share translation plugins. For a mod ancestor, `Maps.parent_plugins` walks built records and `Maps.parent_files` loads shipped overlays. Check both products exist and parse only the requested view. Keep failed loads as well as successes. The player-sex gate reads each topic's followers once per pass (`tools/checks/player_sex.py#TopicView`).

Why: a forked check gets one parse per file from `tools/tree/shared.py`. Independent readers parsed core repeatedly. Preparing both mod views also parsed Mainland's built records even when the engine needed only its overlay.

Rejected: handing out a file twice from the store (a caller can change it), caching followers on the index (splits change them).

## TOOL-0522. `check-quick` reuses the build and the mod checks (2026-10-25, amends TOOL-0480)

Rule: a check may start a program no trace sees only when its key holds that program's inputs and outputs (`tools/checks/cache.py#SPAWNS`, `tools/checks/cache.py#declared`, `tools/checks/runner.py#declared_outputs`). The build declares the assets its archive packs, as `git ls-files` lists them and by content, and outputs its out folder, the staged assets and their OPENMW_DATA copies. A mod layer's `mod-source` outputs its dump, its build its plugin; tes3conv reads only what its own job read or wrote. A mod layer's check takes its base check's programs. Cache lookups share the run's file hashes across traced and declared inputs (`tools/checks/cache.py#holds`). Checks often use the same masters. A matching byte digest from the scan settles a traced file immediately. A missing scan entry cannot confirm a missing file. Each sample before and after an executed job starts fresh so a change during the job prevents reuse. The build leaves an ini already packed untouched.

`tools/checks/runner.py#fingerprint` and `tools/checks/inspector.py#english_mod`
need the same filenames. `tools/mods/source.py#pin_names` rereads the
pin for each trace and shares the names only for identical bytes.
This avoids parsing a large record table for each load order while
preserving validation and keeping the source files in the checks.

For traced inputs under `tmp/`, `tools/checks/cache.py#Hashes.file`
can reuse a digest if the open file still matches its device, inode,
size, modification time and change time. Save those fields only if
they held through the read and both times predate the race window
in `tools/build/in_place.py#RACY_NS`. This avoids rereading large dumps
on warm runs. Missing or changed fields require a fresh hash.
Outputs still need a content check.

Why: refusing the build and every mod check by name kept a no-change `just check-quick` at about 27 s and 110 CPU seconds; most of those checks start no program at all.

Rejected: keeping them never reused (most of the quick run's cost); comparing out files by modified time.

## TOOL-0523. Unit tests take all cores but one; the real bookart table is a check (2026-10-25)

Rule: the unit runner starts one worker per core but one (`tools/checks/unit_tests.py#jobs_default`). A unit test reads fixtures, not the real tree: a check on a real table belongs in the check set, where the cache traces and reuses it. `bookart` (`tools/build/bookart.py --check`) is one, beside `align`; it reads every layer's books, so a mod layer has none.

Why: in a no-change `just check-quick` the tests run nearly alone, and 9 workers ran them in 8.6 s against 11.8 s with 5. The bookart test read about 8.5k plugin files on every unit run (1.5 to 7 s).

Rejected: more workers only when few checks run (the runner would have to know what the cache reuses before it looks); half the cores (idle in the quick run).

## TOOL-0524. The runner reads and looks up on one thread at a time (2026-10-25)

Rule: the check runner's own Python work runs on one thread at a time: `tools/checks/runner.py#basis` reads its files in turn, and `tools/checks/runner.py#Pool.run` holds `looking` around each cache lookup. Threads stay for waiting on check processes.

Why: side by side, Python threads doing stat calls and reads fight over the interpreter lock, and macOS bills most of that as system time. Hashing the basis on 8 threads took 1.0 s wall and 2.1 CPU-s against 0.9 s and 0.9 CPU-s on one; the 71 lookups of a no-change check-quick on 9 threads took 6.5 s and 17 CPU-s (13 of it system) against 2.6 s and 2.6 CPU-s on one.

Rejected: a process pool (each lookup needs the run's digests); keeping the threads for a cold page cache (the reads are warm in every run that follows a build).

## TOOL-0525. The end-of-run basis rescans by status (2026-10-25)

Rule: the end-of-run basis scan (`tools/checks/runner.py#scan`) keeps a file's start digest when its lstat is unchanged and its ctime is at least `tools/build/in_place.py#RACY_NS` older than the start; a change of kind counts as a change. Lookups take basis kinds from the start scan and remember a listing by its directory's stat. `basis` and `inspect` still read every file.

Why: a no-change `just check-quick` spent 0.9 CPU-s on the end scan and 3.6 on lookups, measuring the same paths again; now 0.2 and 1.3. Every write moves ctime, and a file written in the start's clock tick is read again (git's racy-clean rule).

Rejected: mtime alone (a tool can set it back); a stat cache kept between runs (a full run should read every file it vouches for).

## TOOL-0526. No pre-commit hook; the committer runs `just precommit` (2026-10-25)

Rule: The repository has no git hook. Before a commit that a check reads, the committer runs
`just precommit` and sees it pass (TOOL-0440); plain prose docs need none (owner, 2026-11-13: it is slow). A receipt still records the tree it
verified and the outside inputs (`tools/checks/runner.py#execute`), and
the unit tests still run git with every `GIT_*` variable removed and an
isolated config.

Why: The owner removed the hook. It accepted a commit only when a passing
receipt verified the whole working tree, so it blocked every commit while
several sessions shared one working tree and each had edits in flight.

Rejected: keeping the hook and giving each session its own worktree.

## TOOL-0527. A voiced line takes its tone's voice and its own direction (2026-10-25)

Rule: a spoken line's tone (`neutral`, `aggressive`, `fear`, `pain`) comes from its file prefix unless the layer's `voice-tones` table overrides it; a character's `tones` map (TOOL-0611) may give a tone its own voice, model or settings, nothing else. A direction (audio tags sent ahead of the line) is the line's own `voice-tones` row; a direction typed for a line is saved there, and a line with none is sent with no tags (`tools/voice/tones.py#resolve`). Directions carry no brackets until sent (`tools/voice/ui/eleven.py#directed_text`). plan/261023-0940/D1-D3

Why: an aggro clone made neutral lines sound aggressive, so a tone picks the voice. A tone-wide direction went with every line that had none, so what a line sent was not in its row; the tone directions in force moved onto their lines as rows.

Rejected: a clone per bank and tone (too many slots); a tone direction a line can clear (the hidden fallback this removes).

## TOOL-0528. Fill makes candidates; only the take the owner uses is published (2026-10-25)

Rule: `just voice-fill` gives each line with Spanish text, no clip, no no-speech mark and no unheard candidate of its current text one candidate in its tone and its own direction, its free checks and suspects in the candidate's metadata, and publishes nothing (`tools/voice/baseline.py#fill`). Each `--direction` (`""` for none) makes a take; the last is saved (`tools/voice/baseline.py#takes`). Review's queue, derived on every load, holds each line with an unheard candidate (`tools/voice/ui/server.py#unheard`), each stale clip and each tool's mark still `auto`; suspects first. Use promotes a take as `approved`, keep stamps a clip or mark as the owner's, a retake adds a take. The credit floor stands (plan/261023-0940/E3).

Why: the owner reviews fast and wants no unheard audio published; an `auto` clip shipped until someone heard it. The owner wants a plain take beside a directed one.

Rejected: publishing as `auto`, then approving; a stored queue, which drifts from the files.

## TOOL-0529. `docs/checks.md` holds each check's fix and keep path (2026-10-25)

Rule: `docs/checks.md` has one entry per check name of `tools/checks/runner.py#commands_for`, a mod layer's by its base name: what it guards, its report, the tool that fixes a finding, the keep file that accepts one, and its log entry. tests/test_checks.py#ChecksDocTests fails on a check with no entry, an entry naming no check, or an entry missing a label. A new check, tool or keep file updates its entry in the same commit.

Why: agents read tool sources to learn the fix for a failure (`tools.edit.notes set`, `player_sex_review none`, a `twins-keep.tsv` row of kind topic), and one nearly built a table an exception file already covered.

Rejected: a longer README section, which no test holds to the check set; a check of its own in the runner, where a unit test costs nothing.

## TOOL-0532. `just release` releases every layer and records each clean release (2026-10-26)

Rule: `just release [layer] [--dirty]` (`tools/build/release.py`) runs the check set once, assembles every layer (or one) and hashes each folder. Core's `releases` table holds a row per clean release. A version with no row, on a clean tree, writes `<name>-<version>.zip` and a row; a matching row is `unchanged`; a differing row or a dirty tree is refused, or with `--dirty` writes `<name>-<version>-dirty.zip` and no row. One refusal writes nothing; one dirty layer makes all dirty. Only the root layer.toml declares the shared version. The bare form also releases the bundle, every zip's content, keyed by its name.

Why: a version could be zipped twice with different content. A mod layer's plugin carries core's text, so a core edit changes every zip: one version names the set that goes together.

Rejected: hashing the zip (it stores mtimes); a version per layer (one core edit needs three bumps); deleting `release/<name>*.zip` first.

## TOOL-0533. `just publish` makes a GitHub draft release with notes written from the commits (2026-10-26)

Rule: `just publish --notes-file <notes>` (`tools/build/publish.py`) creates draft `v<version>` with the clean zips, the bundle's included, once every row names one commit on `origin/master`, each zip's entries hash to its row (`tools/build/release.py#zip_hash`), and no tag or release disagrees. The notes are written per release from the commits since the previous `v*` tag, Spanish first and English under it; the owner reviews and publishes the draft.

Why: commits stay in English and need no extra line; one pass per release writes the player's Spanish, where `just term` applies.

Rejected: `Changelog:` commit trailers (a line per commit that git drops silently when wrapped); git-cliff and release-please; publishing without the owner's review.

## TOOL-0535. `errata-base` proves each errata against its chain (2026-10-27)

Rule: After `errata-build`, it rejudges the log itself, without the build's judgment (DEC-0534(2)). (1) A carried record differs from its base only in its rows' parts, a flags field only in logged bits; each part holds the fix (a script, the base's with the fix replayed); each added filter takes a free slot. (2) It walks the log, not the plugin: exactly the records and twins DEC-0534(2) carries are carried. (3) Each DIAL equals its last definition as tes3conv writes it, without notes or `text`.

Why: the build copies records from mod plugins and changes only what it applies; a build that changed more would undo a mod without a word.

Rejected: trusting the build's judging (the proof would share its faults); checking each row's field alone (a value on a mod's comparison passed); reading only the plugin (a dropped record passed); comparing whole DIALs (tes3conv drops notes and `text`).

## TOOL-0536. A mod's own text on a voiced line fails only when it differs (2026-10-27)

Rule: A mod layer's own entry for a line on a Spanish clip (plan D4) with no donor (TOOL-0574) is left alone when its Spanish is the text the line resolves to, and fails the build only when it says other words. The failure gives both texts and asks for one of two fixes: if the entry fixes what the English recording says, core takes its words and the clip is retaken; else the entry goes (`tools/mods/generate.py#Texts.unused`).

Why: each approved take turned matching entries into build failures, though they agreed with the clip; seven of the first nine were such. The two that differed were real: PfP's "Curse this weather." is what Hlo_OM074 says, and core's line had followed the wrong subtitle.

Rejected: Use in the voice UI deleting the entries (it ties the voice tool to mod stores and deletes real fixes unseen); refusing every entry, as before.

## TOOL-0537. The voice UI shows a mod's other words for a recording (2026-10-27)

Rule: The voice catalog joins each mod layer's pinned English to the recordings and lists, per entry, the texts a mod gives a recording that differ from every vanilla text of it beyond `normalize_voice_text` (`tools/voice/ui/catalog.py#mod_english`). Review and the bank show them under the English. The owner plays the English; if the actor says the mod's words, core's line follows the recording (DEV-CORE-13) before it is voiced. A mod whose source is not fetched is left out with a warning.

Why: PfP fixes subtitles to what the actor says, and core voiced Hlo_OM074 from the old words; the pfp build catches that only where pfp also keeps its own Spanish, after a take is used.

Rejected: fill skipping such lines (a spelling or wording change that keeps the meaning would block a line for good).

## TOOL-0539. The `said` table and its check (2026-10-27)

Rule: `align` writes each `said.tsv` row's English into the aligned table's `said` column, `en` staying the master's (`tools/tree/said.py`). Translation readers take it; structural ones keep `en`. A mod build matches the parent's Spanish to the mod's English through the table, or the master's where the mod kept it (`tools/mods/generate.py#Generator.half`). The `said` check fails a malformed, orphan or no-op row; for a mod layer it finds each rewrite on the master's recording, fails one no parent line matches by key and a stale keep or sourced row, and counts unjudged ones as `open`, held by the ratchet.

Why: the leads table skips text (`tools/pfp/leads.py#SKIP`), so 542 PfP rewrites went unseen; `twins` grouped by record text and failed when core followed a recording.

Rejected: the recording's words in `en` (`player_sex_scan.py#English.is_paired` and linkmap match the master's text); rows in `pfp-leads.tsv`, whose verdicts tie to errata rows.

## TOOL-0540. `bookart` fails a label that leaves the map (2026-10-27, amends TOOL-0517)

Rule: `bookart --check` measures each label's letters with the layer's font and fails one that leaves its original's canvas, read from the English archives under MW_DATA; drawing refuses one too (`tools/build/bookart.py#off_map`). The check reports MW_DATA unset as a problem.

Why: the crop is clamped to the canvas (`tools/build/bookart.py#crop`), so a label set past an edge would ship cut off, and nothing said so; checking a map edit meant opening the scroll in game.

Rejected: checking only when drawing (a table edit that is never redrawn goes unseen); skipping the check without MW_DATA (`align` needs it anyway, so a silent skip would only hide a gap); widening the canvas to fit (the map would change shape for a label that belongs elsewhere).

## TOOL-0541. A direction has one written form (2026-10-27, amends TOOL-0527)

Rule: a line's direction in `voice-tones` is its tags, bracketed or typed, split at commas and joined by bare commas ("gruff,slow"). Every write of the table rewrites each row in that form (`tools/voice/tones.py#plain_direction`), the voice UI's tag picker likewise, and a unit test fails a committed row in any other. The send joins the tags with ", " in one bracket ("[gruff, slow]", `tools/voice/ui/eleven.py#directed_text`), as ElevenLabs documents.

Why: the table held "gruff,slow", "gruff, slow" and "haughty, patronizing,shouting" side by side. Typed text kept its spacing, and a write tidied only the row it changed, so one direction read three ways and a search for it missed two.

Rejected: ", " as the form (the owner's choice is bare commas); tidying the file once (the next write or hand edit drifts again); refusing a non-canonical row on read (a hand edit would stop the voice UI).

## TOOL-0542. The voice UI caches the English voiced lines on their own (2026-10-27)

Rule: the voice UI keeps the English dumps' voiced lines in a cache of their own beside the catalog's (`tools/voice/ui/catalog.py#cached_english_sources`). A stale catalog rebuilds from it and parses the dumps again only when a dump's bytes change (TOOL-0589), the set of dumps changes, or the owner asks for a rebuild.

Why: any Spanish plugin edit makes the catalog stale, so the first page load after one rebuilt it, and most of a rebuild was parsing the full English masters for their voiced lines. Those rarely change. Measured on the core layer: a rebuild after a Spanish edit went from 2.3 s to 0.8 s, with the same catalog.

Rejected: a cache per Spanish file keyed on its mtime (the Spanish parse that remains is a fraction of a second; more code for little); keeping the catalog cache fresh across Spanish edits (its Spanish text must follow them).

## TOOL-0543. One clip, one text; `clips prune` drops takes of old words (2026-10-28, amends TOOL-0507)

Rule: `voice-text` fails lines of any topic that own one sound path and read differently (`tools/checks/voice_text.py#problems`), unless the clip has a no-speech mark or every text is a written cry (`is_cry`). `just voice-prune` deletes each unpromoted take whose text matches no line it could be promoted for (`tools/voice/clips.py#stale_takes`); run it after any pass that edits voiced lines.

Why: Hello and Intruder both play Hlo_AM022 but said "¡Vete!" and "¡Largo!". The owner's take matched the Intruder line, which voice-ui showed, and failed against the Hello line. The twins gate groups by topic and missed it. Takes of edited lines ("señor" on Idl_AM006) sat in review, waiting to be promoted by mistake.

Rejected: twin_drift's `is_sound` for cries (misses "¡Rarrrh!", "¡Oof!"); pruning in the voice UI on load (the owner would lose takes without a command).

## TOOL-0545. A voice run takes a bank and every line that must match it (2026-10-28)

Rule: `just voice-unit <bank> <name>` (`tools/runs/voice_unit.py`) starts from one bank's lines (`prose_report --bank`) and adds every line that must read the same: the twins gate's keys (topic and English, race frame, format frame), a shared sound path, a player-sex half. It packs each closed set whole into chunks, `tmp/batches/<name>.NNN.json`, which `just run finish` takes as the run. Written sounds are left out. `all` takes every bank; `--skip <bank>` drops sets an earlier run took; `--clipped` keeps sets with a published clip.

Why: 209 of 247 b/f lines share topic and English with other banks, and twins holds them to one text, so a bank-only run fails at finish. `extract --chunk` can split a group between two writers.

Rejected: units by topic from `prose-plan.tsv` (split a clip shared by Hello and Intruder); one item per group copied out by script (breaks speaker-sex agreement); runs per bank (reread voiced lines).

## TOOL-0546. A twin follows its line onto another recording (2026-10-28)

Rule: When a mod moves a line the parent splits by player sex onto another recording, the twin plays that path plus F if it is a Spanish clip, and a twin whose text the mod changes says that clip's text (`tools/mods/generate.py#Generator.split`, `#Generator.voice`). With no such clip, a twin that had its own clip still stops the build.

Why: PfP moves the male Breton Hello 306018952344118575 from Hlo_BM050 to Hlo_BM049, which says the same words. Once the owner voiced both twins, the build refused the line, though Hlo_BM049F already said its twin's text.

Rejected: an override keeping the vanilla path (a DEVIATIONS entry for a fix that needs none); the twin playing its male line's clip (a woman hears the masculine).

## TOOL-0547. One text, one audience in every shipped build (2026-10-28)

Rule: `audience` (`tools/checks/audience.py`) finds each spoken line whose player-sex audience (PcSex, or SameSex with the speaker's sex) differs between two shipped builds on one text: core, core with each mod layer, the bundle, each with its erratas. It reads the lines a mod layer or an errata defines and those whose speaker's sex an Npc record of one changes. An `audience-keep.tsv` row excuses only the exact Spanish judged.

Why: one text serves every build, and PfP and the errata flip filters: "Out with it, woman!" (2462235541357816465) reached men in core and women in the bundle. PfP makes Brerama Selas female, which flips any SameSex line she says untouched.

Rejected: a verdict per build in `player-sex-reviewed.tsv` (blind to builds disagreeing); reading every Npc a mod defines (PfP's 242 cost a second; only sex moves an audience).

## TOOL-0548. A writer sees who hears a line in every build (2026-10-28)

Rule: `just ctx` and each batch item's `context` show a spoken line's `audience`: who hears it in each shipped build (`tools/checks/audience.py#Hearing`). A build says the layer's text where the same layer's store wins there (`text_owner`): for core, unless a mod store owns the line; for a mod layer's line, in the builds that load it, and core's where it keeps core's Spanish. Where builds differ, the Spanish names neither sex; the briefs judge by `audience`, not filters alone. A core batch over other directories gets none.

Why: RUN-A422 turned "¡Suéltalo, mujer!" into "hombre": its verifier saw only core's SameSex filter, which the errata flips, and `finish` stamped a none verdict. The `audience` gate runs only at check time.

Rejected: grouping builds by built text (a built plugin lags the edit being made, hiding the flip); a ctx-only section (verifiers read batch items, not ctx).

## TOOL-0549. `just changed` lists the text a commit would change (2026-10-28)

Rule: `just changed [ref]` (`tools/edit/changed.py`) prints every player-visible text the working tree changes against `ref` (default HEAD) in each layer's plugins, mod stores, name tables and ini source: plugin, record, old text, new text. A record that moves within one plugin's files is no change. An unreadable file stops it (exit 2). `just precommit` runs `just check-quick` (TOOL-0440) and `just changed`, then asks the committer to confirm each listed record is in the owner's request. It prints even after a failed check, whose status stands.

Why: the owner wants to see side edits before a commit, and an advisory step is easy to skip; `git diff` of JSON buries a changed line among escapes, ids and moved records.

Rejected: a check gate (a changed text is not a fault); `git diff --word-diff` (no record names, and every moved record shows); stopping at a failed check (placeholders fail `cites` on purpose).

## TOOL-0550. A keep row is pinned to the text it judged (2026-10-28)

Rule: `tools/tree/keeps.py#read` takes `pinned` columns: key columns holding the judged text, compared exactly, never case-folded; checkers build keys with `Keeps.key`. An edit leaves the row excusing nothing, so it is stale and the finding returns. `audience-keep` (spanish), `speaker-sex-keep` (spanish, new) and `twins-keep` (variants: the accepted wordings, sorted, " || "-joined as the report prints them, replacing a count) use it.

Why: speaker-sex rows excused a record by key and twins rows by a wording count, so a later rewording stayed excused unseen; judgments must be re-checked when text changes.

Rejected: a hash column (unreadable, and the row no longer shows what was judged); a count beside the wordings (two columns for one fact).

## TOOL-0551. A lead note may not quote stale Spanish (2026-10-28)

Rule: `pfp-leads` fails a `pfp-leads.tsv` row whose note quotes Spanish its line no longer says (`tools/checks/pfp_leads.py#stale_quotes`). A Spanish quote is a single-quoted span, its quotes at word edges, holding a Spanish-only character or following "Spanish"; it must appear in the mapped INFO's current text or be its Spanish topic id, "..." marking an excerpt.

Why: notes quoted core's Spanish as evidence ("Largo de aquí, señora."), and nothing noticed when the text changed. On the table before 45e18bdc the rule flags all 7 stale quotes; on today's, none of 14.

Rejected: every single-quoted span (English quotes and apostrophes, hundreds of false hits); a hash of the line in each row (rows without a quote need none).

## TOOL-0554. `ctx` shows every reason recorded about a record (2026-10-28)

Rule: `just ctx` adds `errata:` (each layer's rows: field, was -> now, wrong, evidence, lead), `pfp-lead:` (verdict, reason, note), `keep:` (each keep row naming the record, with file, line and note) and `cites:` (each DEC-/TOOL- entry the note and those rows cite: title, the cited Rule items, Rejected; a dead cite says so). A female twin shows its male line's rows. `tools/tree/reasons.py` reads each file once, indexed by id; its `KEEPS` says how each keep file names a record, and a test fails a keep part it lacks. Batch items carry the same as `reasons`.

Why: a record's reasons sat in five places, so judging it meant searching them all.

Rejected: a search per section (each table re-read); matching every keep column (a rule name can equal an id).

## TOOL-0555. `reasons` fails a judgment that does not say why (2026-10-28)

Rule: The `reasons` check (`tools/checks/reasons.py`) reads every layer's errata log, pfp-leads table and keep files and fails an errata row with an empty `wrong` or `evidence`, a pfp-leads row with an empty note, a keep row with an empty note (a record list's or word list's text after `#`), and a keep table whose header names no `note` column. A dead cite stays the `cites` check's.

Why: the owner wants every item to carry its reasons, every accepted word included. Five readers skipped the rule: pfp-leads asked for a note only for reason other, and `variety-lexicon` and the three record lists dropped an empty reason silently.

Rejected: the rule in each reader (five places, and a new keep file would need its own); leaving `spell-allow` out as a word list, which let 201 words in without a reason.

## TOOL-0556. Each errata row says how it relates to PfP (2026-10-29)

Rule: The errata log's last column `pfp` is a row's fate when `errata-build` also judges the log on core and PfP alone (`tools/build/errata.py#against_pfp`): `same` (no-op: PfP holds our value), `differs` (yielded: PfP changed the record its own way, a kept slot yield included) or `ours` (applied: PfP leaves the master's value). A misstated or empty value fails the check; `just errata-pfp [--write]` lists or rewrites them.

Why: the owner keeps every row as proof and backup should PfP drop a fix (DEC-0477, DEC-0534), and wants the overlap readable in the file, not only in a passing build report. The second judgment reuses the plan and plugins (+0.05 s).

Rejected: the fate on the whole set (Expansion Delay could decide a row; today it decides none); reusing that judgment when no other mod's base shows (a mod's twin can change halves unseen); a separate generated table (unseen beside the log).

## TOOL-0558. The voice tools respell invented names for synthesis (2026-10-29)

Rule: `layers/<layer>/voice/pronunciations.tsv` (written, spoken, source) maps a written form to the form sent to ElevenLabs (`tools/voice/pronounce.py`). `server.State.generate` respells the words it sends, typed spoken text included, matching whole words, ignoring case and keeping the capital, but a capitalized spoken form always goes capitalized, so a race word ("Hola, Orca") reads as the one addressed; `baseline.sent_text` counts the same. A take's `text` keeps the words and `sent` the respelled ones, so records, subtitles and staleness never see the table. `voice-pronunciations` fails an empty field, a no-op or duplicate row, and a row no voiced line says. (DEC-0557, plan/261029-0945)

Why: Spanish rules misread the game's invented names (Redoran as re-DO-ran), and a respelling typed per take slips across banks.

Rejected: ElevenLabs pronunciation dictionaries (account state, not every model); respelling the record text (the subtitle would change); a respelling per take only.

## TOOL-0559. Each Spanish plugin masters every plugin before it, with its built size (2026-10-29)

Rule: a translation layer's plugin header lists the layer's English masters up to the one it translates, none skipped, then every Spanish content file loaded before it; `tools/checks/headers.py` gates it. A Spanish master has size 0 in the source; `just build` writes the built size (`tools/build/master_sizes.py`), as the mod and errata builds already did.

Why: the last plugin loaded wins, so a wrong `content=` order silently played stale lines; OpenMW refuses a plugin whose master is missing or loads later. The Spanish masters follow the English ones so reference master indices stay put. The Construction Set compares sizes, warned on size 0, and reported `Bloodmoon (es)`'s references missing while it skipped `Tribunal.esm` (research/1/F1).

Rejected: a LEEME warning alone, which nothing enforces; built sizes in the source, which change every build.

## TOOL-0560. No script line is longer than 512 bytes (2026-10-29)

Rule: the `script-lines` check (`tools/checks/script_lines.py`) fails a Script `text` or DialogueInfo `script_text` line longer than its `MAX_BYTES` past the leading spaces and tabs, counted in Windows-1252. A mod layer's JSON holds only its scripts' strings, so the check reads core's plugins.

Why: the Construction Set drops the rest of a longer line. In `vampdreamScript` the cut fell inside a MessageBox's quotes, so the script shipped with no compiled data; in `VampireCheck` it dropped the button (research/1/F1). OpenMW compiles the whole line, so no playtest showed either.

Rejected: counting UTF-8 bytes, which flags lines that fit; a warning only, since vanilla runs a cut line silently.

## TOOL-0561. Each Spanish plugin is a master file under its .esp name (2026-10-30)

Rule: a translation layer's plugin header says `file_type` Esm, and the plugin keeps its `.esp` name; `tools/checks/headers.py` gates it. tes3conv takes the file type from the output's extension, so `just build` writes the plugin as `.esm` and renames it.

Why: the Construction Set resolves a reference into a master only when the master carries the flag. Unflagged, all 660 of PfP's references into the Spanish plugins went missing, in any order and as an `.esp` too; flagged, none did (research/1/F18). Vanilla also loads master files before plugins, in their master-list order. OpenMW reads the flag but nothing uses it, and orders by `content=`.

Rejected: renaming the plugins `.esm`, which changes every master list, `content=` line and saved load order; leaving PfP's edits missing in vanilla.

## TOOL-0562. Every dialogue link names an info (2026-10-30)

Rule: each `prev_id` and `next_id` of a core plugin info names an info of the same topic in an English master or a core plugin; `esm-reverts` fails one that does not (`tools/checks/check_esm_reverts.py#dangling_links`). A broken link is fixed to the English master's link for that info.

Why: folding Correccion Quests dropped its quest-name infos and left 558 links naming them (research/1/F19). OpenMW reads only `prev_id` and puts an info whose `prev_id` it cannot find last, so the order check passed by luck and never saw `next_id`; the Construction Set reports both.

Rejected: deriving every `next_id` at build, which rewrites thousands of links with no evidence it changes the Construction Set's boxes; reopen it if a CS run shows boxes from `next_id` (research/1/D7). Leaving the links bad.

## TOOL-0563. The default font also ships as a vanilla bitmap (2026-10-30)

Rule: `just font` also draws TES3ES Cards as `TES3ES_Cards_Vanilla.fnt` and `.tex` (`tools/build/vanilla_font.py`), each CP437 slot holding its CP437 character, in the layout OpenMW's bitmap loader reads. Its stem differs from the TrueType font's, which OpenMW would otherwise load as a bitmap. The byte-for-byte rebuild test covers it.

Why: vanilla draws only bitmap fonts, and Morrowind.exe maps each byte to a CP437 slot; the game's fonts have no ¿ ¡ Ñ (research/1/F20, F21).

Rejected: patching the game's font (Bethesda's licence, TOOL-0374). Drawing Á Í Ó Ú apart from A I O U, which needs an exe patch or a vanilla-only build (research/1/D8).

## TOOL-0564. The voice UI lists its trees once per change (2026-11-02)

Rule: the voice UI reads the Spanish clips and the candidates through `tools/voice/ui/dircache.py#DirCache`, which keeps each directory's listing, and the metadata read from it, under the directory's mtime; a directory changed within `RACY_NS` is read afresh. Writers replace files whole, so every change moves an mtime.

Why: each review decision refetched the queue and the sidebar counts, which walked every clip and candidate file: 7 s and 9 s, and the server's threads share one interpreter, so the next Use waited. They now take 0.2 s.

Rejected: an index updated by the server's own writes, which goes stale when git or a CLI tool changes the files; refetching only the changed counts, which leaves every other request slow.

## TOOL-0565. Spell fails outside the pinned dev shell (2026-11-03)

Rule: `spell` runs only when the current shell's hunspell and DICPATH are the dev shell's pinned store paths and those paths still exist (`tools/checks/spell_env.py#main`); otherwise it fails and says to enter `nix develop`. The dev shell holds a GC root at `tmp/dev-profile` (docs/DEVELOPMENT.md#setup), so garbage collection keeps its tools.

Why: when garbage collection deleted the shell's `tes3conv` and dictionaries, each of the three spell checks entered `nix develop` and rebuilt the shell from source in parallel; a precommit ran 18 minutes before it was stopped, and every other check had already failed on the missing `tes3conv`.

Rejected: entering `nix develop` for the run (a shell without the pinned tools lacks the build's too, so the run fails anyway); comparing tool names, not store paths (a different hunspell or dictionary version would pass); nix-direnv alone (it roots the shell only for direnv users).

## TOOL-0566. A mod line moved within one voice keeps its own clip (2026-11-03)

Rule: when a mod moves a vanilla line onto another recording of the same voice (the same folder and file stem, the number aside) and keeps the master's words, the mod layer's line keeps the master's sound path (`tools/mods/generate.py#own_clip`); `esm-reverts` applies the same function and counts each as `own-clip` under the layer's deviation entry (DEV-PFP-14).

Why: such a move fixes English audio vanilla crossed. Our Spanish clips record each core line's words at its own path, so following it made PfP's Argonian line play and read "bosmer" and its Wood Elf line "argoniano" (plan/261103-1304).

Rejected: a sound-path row per line in `overrides.tsv` (a rule the data decides would drift as PfP changes); retaking the clip without the race (rewords core to suit a mod); a mod-owned clip (a second recording of core's words); applying it to a move into another voice, which is a speaker fix.

## TOOL-0567. A mod layer's clips sit on the paths it owns (2026-11-03)

Rule: a mod layer owns a sound path one of its built lines plays (dialogue, `Say` or twin path) and no line of its parent's game does (`tools/voice/lines.py#owned`). Stop subtracting ancestor paths when none remain. Its `voice-text` reads the build's records as the engine merges them, refused when older than an input; holds every line to the clips of its layer chain; fails a clip or mark of its own on a path it does not own; and counts shared-clip groups only on owned paths. A clip only a `Say` plays is held to the subtitle, in every layer.

Why: PfP lines on paths no core line plays keep English audio under Spanish text; their clips must never shadow core's (plan/261103-1304).

Rejected: one rule for every layer (core's CharGen quiz clips have no line); the mod's file order (twins precede their male lines).

## TOOL-0568. A mod layer is voiced in core's voices (2026-11-03)

Rule: `voices` and `voice-pronunciations` are read along the layer chain, the nearer layer winning per bank or written form; only core clones or changes a voice (`tools/voice/ui/store.py#Store.own_voices`), checked before a clone spends a slot. A mod layer lists only its owned paths (TOOL-0567), with its built Spanish and the mod's English. `voice-fill` fills a bank's lines in every layer, each into its own (`--layer` narrows it), rebuilding stale ones (TOOL-0576); `voice-clone` takes no layer; voice-progress draws no bar (the README's is core's). The build moves a twin whose male line the mod moved onto the layer's own twin clip (`tools/mods/generate.py#Generator.split`); its text never follows the clip.

Why: a PfP Khajiit should sound like core's Khajiit, and its clips need the same review loop (plan/261103-1304/D5, D6).

Rejected: cloning per mod layer (a second slot for a bank core needs too, and the two would drift); copying core's voices file (goes stale).

## TOOL-0569. A mod layer's clips ship with its plugin (2026-11-03)

Rule: a mod layer's zip, the bundle and `just play`'s profile carry the tracked files of the layer's `audio` part as loose files (`tools/mods/release.py#copy_audio`; in the profile the layer's `assets` folder after core's). The bundle refuses a clip two layers ship.

Why: a mod's clips sit on paths only its lines play (TOOL-0567), so they load wherever its plugin does and never override core's; the bundle's single folder would otherwise let one copy silently replace another (plan/261103-1304/D6).

Rejected: a BSA per mod layer (a loose file wins anyway, and `just bsa` serves the custom engine only); shipping them in core's zip (core would ship clips no core line plays).

## TOOL-0570. One voice UI serves every layer (2026-11-03)

Rule: `just voice-ui` lists every layer's catalog as one (`tools/voice/ui/catalog.py#merge`): a mod layer's owned entry replaces core's for that key in place, each entry names its layer, and two mod layers owning one key are refused. A line's clip, mark, takes and direction live in its own layer (`tools/voice/ui/server.py#State.bundle_for`); a bank's voice, tags, samples and clone are core's. The merged views take each layer's data only on the paths it lists, so core's old marks on a mod's paths stay hidden. A mod layer stale at load lists its cached lines read-only with the rebuild command; without a cache the voice tools stop until it is rebuilt.

Why: the owner reviews a mod's clips with core's tag and direction history in view (plan/261103-1304/D8).

Rejected: one UI per layer (RI7).

## TOOL-0574. A mod line takes the Spanish of the parent's lines on its clip with its English (2026-11-04)

Rule: A mod line with no partner by id, or whose English left its partner's and `said` row's, takes its donors' Spanish: the parent's other live lines on its clip whose master text or `said` English is its own (`tools/mods/generate.py#clip_donors`). Donors must agree per PcSex audience; the line takes its sex's or the only one. It follows their player-sex split: twin `<id>F` takes their female Spanish and sound; over unsplit donors a split partner's copies go deleted; an `unsplit` row keeps it whole. Own entries and rows repeating that split are unused (`own-text` keeps one); `generate prune` deletes them and verdicts, save `full-slots`. The scan reads winning donors' rows. No mod parent yet.

Why: PfP re-adds vanilla lines under new ids; own Spanish drifted, and a published clip failed the build (plan/261104-1048).

Rejected: matching by English alone; pairing by the donor's id; picking among disagreeing donors (plan/261104-1048/RI1, RI2, RI6).

## TOOL-0575. A build step replaces its output only once complete (2026-11-04)

Rule: Each `just build` step writes beside its target and renames into place once complete (`tools/build/outputs.py`, `tools/mods/generate.py#publish`); a layer's plugins all convert in a stage folder first, a mod's side files land before its records, and `just align` replaces each English dump whole. A mod chain takes its start on the disk's clock before the parent steps (`outputs.py#started_ns`, `BUILD_STARTED_NS`); TOOL-0578 says what it gates.

Why: a failed step left no plugins, no archive, or fresh-looking records beside no plugin, or a half-read dump; a change made mid-build was missed (plan/261104-1610/D4, D5, D7).

Rejected: deleting old outputs first (loses the last build); `time.time_ns()` (can run ahead of file stamps).

## TOOL-0576. voice-fill rebuilds the stale mod layers it fills (2026-11-04)

Rule: Before reading the catalog, `voice-fill` rebuilds each stale mod layer in its `--layer` scope (`tools/voice/rebuild.py#rebuild`); a failed step, or a layer stale or read-only again after it, stops the run before a credit is spent. A dry run names the rebuild and builds nothing. A rebuild runs `just build`'s mod chain with each shared parent aligned and built once, one `BUILD_STARTED_NS` for every step and `OPENMW_DATA` cleared; the voice tools' rebuilds hold one lock file, and a waiting one rebuilds only what is still stale.

Why: each publish made PfP and Expansion Delay stale, and fills skipped their lines until the owner rebuilt by hand (plan/261104-1610/D1, D3, D6).

Rejected: `just build <mod>` per layer (rebuilds core once per mod, may install; RI4); rebuilding in a dry run (minutes of build for a count).

## TOOL-0578. A mod layer is current while everything its build read is unchanged (2026-11-04)

Rule: Each step of a mod build chain records its reads (`tools/checks/trace.py#install_build`); the seal writes `<built>.record.json` (`tools/build/record.py#seal`): source digests, listings (of an import-only folder, entries that could shadow a module), probe kinds, and the programs and English masters, which a check resolves again. Its own writes are no inputs, nor is an in-place part (`tools/build/record.py#IN_PLACE`) the process that read it rewrote. Any other read before a rewrite, an untraced program, or a source changed from the chain's start leaves the record unverified. `tools/build/record.py#one_load` shares file checks across layers and products when the saved digest and signature agree. It keeps separate results for different signatures so alternating snapshots can reuse both. Other checks stay separate by product kind because records and plugins can probe the same path differently. A missing or unverified record is stale, with the reason. The bsa step records nothing.

Why: mtimes missed a file put back or changed mid-chain; every core publish staled both mods (plan/261104-1800/D1, I1, I2).

Rejected: mtimes; hand-kept input lists (miss what code reads).

## TOOL-0579. A clash-keep row is pinned to the changes it judged (2026-11-04)

Rule: a `clash-keep` row (layer, record, also, pin, note) excuses its clash only at its pin, a fingerprint (`tools/checks/layer_clash.py#pin`) of each layer's source record, neighbour links aside, its `overrides.tsv` changes to it and the keys its build emits for it, and of the filters and data of the parent's split line and halves. Inherited wording is not in it. Two layers making the same change (`#change`) do not clash, nor do two whose shipped plugins do not both write the record (`#shipped`, plan/261113-0850/D7). A row whose clash changed fails, naming the new pin to write once the clash is judged again.

Why: a row named only the record, so a second fix by PfP would be lost under Expansion Delay while the row passed (plan/261104-1800/D2, I3).

Rejected: pinning the built records, which carry core's Spanish, so a core rewording would stale the row; a column per judged field.

## TOOL-0581. A mod's speaker-sex check judges the parent lines it lets a woman reach (2026-11-04)

Rule: on a mod layer, `speaker-sex` judges the lines its plugin writes and every other live line, in any topic, that a woman can say and reach once the plugin loads but not in the parent (`tools/checks/speaker_sex.py#mod_findings`): each build's merged dialogue, in a world of its own Npc and Script records and its own shadowing, by `female_speaker`. A woman could reach it through a sex, race, class, faction or cell change, a declared local or a deleted Female line. Such a finding names the women who now reach the line.

Why: a mod that made a vanilla man a woman left core's "Soy el capitán" in her mouth, judged by neither check (plan/261104-1800/D4, I4).

Rejected: judging every live line again, which repeats core's verdicts and keep rows in each mod (plan/261104-1800/RI3).

## TOOL-0582. `just check` keeps every mod layer current through the recorded rebuild (2026-11-04)

Rule: Under the build lock (TOOL-0863), `tools/checks/runner.py#Rebuild` skips current products. Stale layers run `tools/voice/rebuild.py#steps` in separate processes outside the result cache. Each chain records from one start. Each build and pack seals its record and checks it from disk in the same process (`tools/build/record.py#main`). A failed step blocks its readers. During rebuilds, `tools/checks/runner.py#Pool::all` gives ready chain steps and unit tests priority. A ready chain step waiting for memory holds back later jobs.

Why: A change to imported code once broke voice checks until a manual rebuild. Smaller checks can keep taking memory a build needs, delaying every check of its descendants.

Rejected: Rebuilding separately duplicates work and leaves the runner's generation unsealed. Starting long checks first can delay builds that other checks need.

## TOOL-0583. danmw-inspect comes from danmw pinned by commit (2026-11-04)

Rule: the dev shell takes `danmw-inspect` from the private danmw repo over SSH, at the commit named in `flake.nix`'s URL, so `nix flake update` never moves it. The check cache keys it as a program (`tools/checks/cache.py#PROGRAMS`), so a bump reruns the checks it feeds; the build record leaves it out (`tools/build/inputs.py#CHAIN_PROGRAMS`), since no build step runs it. The shell drops x86_64-darwin, which danmw does not build. Its stderr on a clean exit, the merge's warnings, goes to the check's stderr log (`tools/checks/inspector.py#run`) and fails nothing.

Why: the script gate, the locals and the merge check ask OpenMW's rules through danmw (plan/261104-2045/D2). From 369d0d65 it warns on stderr and exits 0, which no log showed (plan/261126-1044/FU11).

Rejected: building from a local danmw checkout (unpinned); listing it in the build record, which made every pin bump rebuild every mod for nothing; gating a warning (owner, 2026-11-26).

## TOOL-0584. A translated script or result compiles where its English does (2026-11-05)

Rule: `script-compile` (`tools/checks/script_compile.py`) runs `danmw-inspect compile` over each build's English and Spanish load orders: core; the errata over every mod; each mod. Every Script and result the build's plugins win must compile if its English source does; success alone is compared. The source comes from align's `sources` sidecar or a mod build's keys (`generate.py#mapped_states`), a mod's for an errata record it defines; none, two or a dead one fails. An English refusal is reported, not gated. The cache keys each load order's files.

Why: a lost quote or mistyped argument showed only in game (plan/261104-2045/D3). The pin moved to danmw dd7e5f48f, which reads deleted cells and NUL-ended script text as OpenMW does; before, it could not read our builds.

Rejected: matching by id (plan/261104-2045/RI8); gating English refusals (RI4); comparing error kinds.

## TOOL-0585. The speaker-sex check reads script locals as OpenMW does (2026-11-05)

Rule: `speaker-sex` takes each script's locals from `danmw-inspect locals` over the build's whole load order, English masters first (`tools/checks/inspector.py#locals_of`): core's build, and on a mod layer both the parent's and the mod's build. No record walk reads them; a Local filter passes when the speaker's script declares the local, ids and names folded by ASCII as the engine compares them. The cache keys each load order's files.

Why: a regex read only the plugins' own scripts, so a Local filter on a master's script core does not carry never passed, and a mod that saved it again made the line look new (plan/261104-2045/D4, E2).

Rejected: keeping the regex as a fallback (two readings of one fact); adding the masters' scripts to the regex (QuickFileParser's rules, not ours).

## TOOL-0586. Our merged dialogue order is OpenMW's (2026-11-05)

Rule: `merge-order` (`tools/checks/merge_order.py`) merges each build with `tools/mods/merge.py` (core's, each mod layer's, and the errata's over masters, core and every mod) and fails unless its topics and each topic's live INFO ids, in order, equal `danmw-inspect order` over the same plugins. Links are not compared. Our side reads what the build converted (dumps, joined, built and errata JSON), never a draft's placed records. Ids fold by ASCII, as the engine's. A difference names the build, topic and first parting line.

Why: every mod check and the generator rest on our merge, and nothing held it to an independent port (plan/261104-2045/D5, E3).

Rejected: folding it into `load-order` (mod layers only, and it judges the layer's intent, not the model); reading the placed records (they hold refused lines); converting the plugins back with tes3conv (seconds, and the same records).

## TOOL-0587. A clash-keep row pins every record its note rests on (2026-11-05)

Rule: a `clash-keep` row's `also` column names, as shown keys joined by `+`, the other records its note rests on (`-` for none). The pin binds each as it binds the record, split halves included (`tools/checks/layer_clash.py#record_payload`); one neither layer emits, a parent line or a master's or parent's record, adds its live logic, wording aside (`#logic`). A half names its line. A name resolving to nothing, repeated or the row's own fails, as do two rows for one clash. A row with `also` `-` keeps its pin.

Why: the Louis Beauchamp row rests on Expansion Delay's `h11_Beauchamp` declaring NoLore, and an edit to it left the row standing (plan/261104-1800/FU1).

Rejected: one row per extra record (one clash, two pins); keys in the record column (the row key changes); pinning inherited wording (a core rewording stales it).

## TOOL-0588. A mod's records no longer wait for its parent's plugin build (2026-11-05)

Rule: a mod build makes two products, each with a record (`tools/build/record.py#KINDS`). The records' chain (parent alignment, source check, generation) reads no built plugin: their header lists each parent master at size 0, and the seal refuses a read in an out folder. The pack (`tools/mods/pack.py#pack`) streams the records' digest and writes the sizes. It takes the plugin digest from `tools/mods/source.py#tes3conv`, which hashes the private file before publishing it. A draft counts refusals against the source it generated from, so it never needs a second load. The plugin's record holds the parent's build, each size and the records' digest, and needs current records. The voice tools rebuild only records; `just build <mod>` and `just check` run each stale chain. `PACK_READERS` and the errata build wait for the pack.

Why: each voice-tool rebuild waited 18 to 28 s for core's plugin build, which the records never read (plan/261105-0615/E4).

Rejected: predicting the parent's size; size 0 in the shipped header (plan/261105-0615/RI2, RI3).

## TOOL-0589. Alignment keeps an English dump its master made (2026-11-05, amends TOOL-0542)

Rule: `outputs convert` (`tools/build/outputs.py#convert`) keeps a dump when a note in `tmp/en/.converted/`, named by the master's trusted stat, what tes3conv resolves to and the dump's stat, holds the dump's current digest. It never opens the master, so records hold it by name and digest alone; a kept dump and its note are read sources of each mod's record. The voice UI's English cache holds each dump's digest and stat (`catalog.py#same_dump`), so a rewrite of the same bytes keeps it.

Why: every voice-tool rebuild re-ran tes3conv (0.9 s), which made every mod catalog parse the 217 MB of dumps again (2 to 4 s each).

Rejected: hashing the master (a read adds its install path to every record); keeping the mtime rule (a dump stamped older passed).

## TOOL-0590. Untraced readers keep plugin parses by the bytes read (2026-11-05, extends TOOL-0405)

Rule: in a process no trace records (`tools/tree/shared.py#traced`), as the voice UI or a hand run, `tools/tree/shared.py#read_json` keeps each parse of a file under `layers/` in `tmp/parsed/`, named by the sha256 of the bytes read, Python and marshal versions. A build chain's step or a check reads and parses the file itself and never stats, reads, writes or prunes the cache. Pruning, past `KEEP`, spares every entry a record under `tmp/` names.

Why: core's 8,626 files were parsed in every catalog load (63% of a mod catalog's build). An idle timing found the cache saved only 0.3 to 0.7 s per chain step, and a chain's miss probe staled both mods once the voice UI wrote that entry.

Rejected: a path, size and mtime key (TOOL-0405); entries in chains or check keys (spurious rebuilds and reruns).

## TOOL-0591. A seal reuses a sibling's digests when its own record cannot vouch (2026-11-05, extends TOOL-0578)

Rule: a seal reuses a source's digest when its stat is the one a record holds (`tools/build/record.py#Sealer`). That record is the layer's own last one, or, when that one is missing or cannot vouch, the first sibling's of the same kind that can (`tools/build/record.py#reusable`). Siblings share their parent's reads.

Why: pfp's seal took 3.4 s against ED's 0.4 s in one voice-tool rebuild. One read-only profile: with a good last record pfp sealed in 1.19 s and ED in 1.07 s, and with none pfp took 2.38 s, 1.11 s of it hashing 17,334 sources. A clip published during pfp's chain leaves its record unverified.

Rejected: always merging every sibling's digests (loads more records on every seal for no gain).

## TOOL-0592. A chain's step checks the bytes of a product another step wrote (2026-11-05, extends TOOL-0578)

Rule: in a build chain, align's tables, converted English dumps and a mod's source dumps note the sha256 of the bytes written, before replacing the shared path, in the chain's `products` folder beside its traces (`tools/build/products.py`). A reader hashes the bytes it parses and fails on any other (`products.bound`). The seal refuses an unchecked read of a noted product, and keeps that folder out of records. When each child due for a rebuild has a parent rebuilt under the same lock, `tools/voice/rebuild.py#rebuild` shares the alignment and its digest notes across those depths. Each child still seals its own reads and depends on its parent's record. The generator records the hashes of the bytes it stages in the build trace (tools/mods/generate.py#publish). The seal checks the records and strings report against those hashes. With that proof, tools/checks/mod_coverage.py#problems can reuse a current non-draft build because tools/mods/generate.py#Generator.emit fails on any refusal or unresolved problem. Drafts still need a fresh comparison of refusals and placement.

Why: a product is the chain's own write, so its record holds no digest. A hand-run `just align` begun earlier could replace `aligned.ids.tsv` before the generation read it, and the mod vouched for another alignment; a source dump's pin catches other records, not other bytes.

Rejected: private copies (217 MB of dumps, whose paths align's rows name); hashing shared paths at the seal (replaced and restored unseen).

## TOOL-0593. A vampire line borrows the voice of the race bank its file codes (2026-11-05, extends TOOL-0527)

Rule: the `v` bank has no voice of its own. Each of its lines speaks with the race bank its file name codes (`CrAtk_vDF005` is `d/f`; a name may drop the `v`), its tones and tags included (`tools/voice/ui/catalog.py#voice_group`). Generation, `voice-fill` and the views read a line's voice only through that rule. A name that codes no bank, or a borrowed bank with no voice, is refused before anything is sent; `voice-clone v` is refused. The delivery is a run's `--direction`; an effect mixes each take with a lower-pitched copy (`tools/voice/ui/catalog.py#BORROWED_EFFECT`).

Why: every vampire was recorded by a race actor, and those voices are already cloned; a `v` clone would spend a slot on mixed voices.

Rejected: cloning `v` (one voice for twenty actors); copying race voices into a `v` voice (goes stale).

## TOOL-0594. Align reuses its computation while the bytes of its inputs and code hold (2026-11-05, plan/261105-1316)

Rule: the command line's `tools/tree/align.py` reads and records every input as before. It reuses the products in `tmp/align-cache/` whose key holds each input's identity and digest, each file's master, the masters' load order, and the tools modules' bytes (`tools/tree/align_cache.py`). The cache is off when a module changed after its import (`tools/__init__.py#LOADED`). An entry is kept only from a computation, parsing included, that opened, listed or statted no path, read no environment and imported no repository module (`guard`). Both recorders ignore the folder (`tools/tree/align_cache.py#is_cache`).

Why: of align's 9.9 s, parsing took 4.3 s and computing 3.6 s. One warm run took 1.25 s against 8.03 s cold.

Rejected: skipping the step under an inherited record (draft 1); a hand-kept code version; keying by stat.

## TOOL-0595. voice-ui rebuilds the mod layers only on Rebuild mods (2026-11-06, plan/261106-1010)

Rule: no voice-ui write or start rebuilds a mod layer; only "Rebuild mods" queues a pass of `tools/voice/rebuild.py#rebuild`; a second click returns the running job. Each write request, before it answers, checks which mod layers are stale (`tools/voice/ui/server.py#State.verify`). A stale layer's lines are read-only, and `/api/rebuild` lists it with why and the clips published or removed since it was last current, or that it was stale at start. A mod line's write checks its layer itself and is refused at once while stale. A pass a write staled is no failure.

Why: the automatic rebuild ran almost nonstop during core review, and mod writes waited for it (plan/261106-1010/E3, E4). The owner pays the debt when they choose. A check takes 0.2 s; a rebuild 30 to 70 s.

Rejected: rebuilding after a quiet period (RI2); hiding the automatic rebuild's progress (RI3); rebuilding when a stale line's card opens (RI4).

## TOOL-0597. voice-ui reads core's lines again after an edit outside it (2026-11-07)

Rule: before a bank or the group list loads, a generate job starts, or a line is written, voice-ui reads core's lines again when a plugin file or English dump is newer than its catalog cache, or another process rewrote that cache (`tools/voice/ui/server.py#State.refresh_core`). Other requests keep the catalog they have.

Why: an Ordinator line reworded in its plugin file kept its old Spanish in voice-ui, and Generate sent the old text, until the owner asked for a rebuild. The check stats about 5,700 files, about 60 ms, which every request would pay.

Rejected: checking on every request (the cost above); a file watcher (a new dependency and thread for what a stat sweep does).

## TOOL-0598. A clip no record plays takes its text from the voice-unscripted table (2026-11-07)

Rule: the `voice-unscripted` part (`layers/core/voice/unscripted.tsv`) alone holds the English and Spanish of a VO clip no record or Say line plays (`tools/voice/unscripted.py`). Voice-ui shows and voices that text and rereads it like core's plugins (TOOL-0597); a row never touches a played clip, whose text is its record's and `said.tsv`'s (DEC-0538). The `unscripted` check fails a row with no English file, a played clip, a repeated path or an empty required field, and on the root layer an unplayed clip with no Spanish clip, row or no-speech mark; `spell` and `typography` read its Spanish. `just transcribe` writes a row's English by ElevenLabs speech-to-text.

Why: no record names `Misc/A2-6_Azura_01.mp3` (the game plays the speech from `Video/mw_cavern.bik`), so voice-ui had no text to check or voice.

Rejected: the text only in take metadata (unreviewable, lost with the takes); a text file beside the mp3 (the asset tree ships); `said.tsv` rows (they name records).

## TOOL-0599. Core voices the speech of its videos from the video part (2026-11-07, plan/261107-1250)

Rule: core's `video` part (`layers/core/video/`) holds each spoken video's lines in `videos.tsv` (`tools/video/table.py`); it names videos, never `Sound/Vo` clips, and holds nothing derived from the game's files. The `videos` check fails a row whose video is not under `$MW_DATA/Video`, a repeated line, a start past the end or out of order, an empty field, and a voice group with no voice; `spell` and `typography` read its Spanish.

Why: Azura's speeches and Jiub's wake-up call play only as the sound tracks of `mw_cavern.bik` and `mw_intro.bik`, so no record or VO clip carries them.

Rejected: keying video lines on `Sound/Vo` clips through `voice-unscripted` (the intro has none); committing finished videos or music stems (game-derived, several MB per redo).

## TOOL-0600. voice-ui voices a video's lines in a Video bank (2026-11-07, plan/261107-1250)

Rule: core's catalog lists each `videos.tsv` row as `Video/<video stem>/<line>.mp3` in the group `Video/<video stem>` (`tools/voice/ui/catalog.py#video_entries`). Its English audio is the original sound track cut to the line, its voice the row's group unless a `voice-tones` row picks another; its takes are normalized as any line's. Promoting writes the clip to `layers/core/video/<video stem>/<line>.mp3` with provenance in core's `provenance.json`; a take past its slot is refused, by the build's rule (`tools/voice/ui/server.py#State.refuse_video_overrun`); a video line takes no no-speech mark. `tools/video/move.py` moved the cavern's takes off `Misc/A2-6_Azura_01.mp3`, marked no speech.

Why: the owner voices, hears and promotes a video line as any other, and the build reads the promoted clips (plan/261107-1250/D7).

Rejected: a second provenance file for video lines (every view would merge two); clips under `assets/Sound/Vo` (they would ship as loose mp3s no record plays).

## TOOL-0601. `just build` makes each fully voiced video, doing no work while its inputs hold (2026-11-07, plan/261107-1250)

Rule: `tools/video/build.py` makes `out/core/Video/<name>.bik` once every line of a video has a clip: the original picture as VP8, and Vorbis sound mixing the music stem with the clips at their starts, in WebM. The clips' gain makes the mix during the Spanish speech as loud as the original during the English speech, which the vocals stem locates (`#solve_gain`). While a record of its inputs' digests (original, clips, starts, code) matches, it does no work. The Demucs stems and the made videos cache where every checkout shares them (TOOL-0729). An overrunning clip or unreachable loudness fails the build; a video that stops qualifying is removed. Releases ship it (`tools/build/release.py#copy_translation`).

Why: nothing game-derived in git; no rework without a change.

Rejected: committing stems or videos; partly voiced videos; `demucs-rs` (worse stem); matching the vocals stem's loudness (Bloodmoon 1-3.5 dB quiet).

## TOOL-0602. A character's `effect` shapes every take it makes; `just voice-effect` remakes older ones (2026-11-07, extends TOOL-0593)

Rule: a character (TOOL-0611) may carry an `effect`, the keyword arguments of `tools/voice/ui/audio.py#apply_effect`: pitch-shifted layers, echoes, EQ bands and a high shelf. Each take of a line that speaks as that character goes through it, after a `v` line's vampire effect (`tools/voice/ui/server.py#line_effects`), and records it under `effect`. A save or re-clone keeps it. `just voice-effect <character>` remakes its older takes from their raw files, with no credits, and republishes its promoted ones (`tools/voice/effect.py`). Azura's effect matches the echoes and tone the English dream clips (`DA_Azura*`) share; the owner chose its pitch layer, five semitones down, by ear.

Why: the English Azura is processed. One setting on her voice covers every line she speaks, dream clips and videos alike.

Rejected: an effect per line in `voice-tones` (each new Azura line needs a row); applying it at build time (voice-ui would not play what the game does).

## TOOL-0603. A voice run takes the Scripts that speak a voiced Say (2026-11-08, extends TOOL-0545)

Rule: `just voice-unit` takes as a line each Script record holding a Say whose sound path sits in a voice bank (`tools/edit/prose_report.py#voiced_says`), save one whose Says are all cries. It sits in the bank of each Say and joins every line or Script playing one of its clips. Its item is the whole script, with the English script from the master dumps (`tools/tree/notes.py#English.script`); the writer reviews the Say subtitles. `scripts` starts a run from them alone, `all` includes them, and `--skip scripts` leaves them out. A `.wav` Say path keys its `.mp3` clip (`tools/voice/voice_stale.py#clip_key`).

Why: `prose_report.load_lines` read only DialogueInfo and Book records, so RUN-A421 and RUN-A422 never reviewed 78 scripts with 180 Say lines. `voice-text` missed DaedraAzura's `.wav` Says.

Rejected: one item per Say (`apply` writes a script whole); a separate tool for scripts (a Say shares clips with dialogue lines, so one set must hold both).

## TOOL-0604. A line's direction is its promoted take's (2026-11-08, amends TOOL-0527)

Rule: promoting a take writes its direction into the line's `voice-tones` row, clearing it when the take had none; deleting a clip (`voice-drop`, Remove, Clip to no speech) first writes the clip's provenance direction back there (`tools/voice/clips.py#restore_take`). A hand-made clip or a mark leaves the row alone. Each layer writes its own table. A generate still saves its tags, so the row holds the promoted tags or a newer take's.

Why: the row held the last take's tags, promoted or not, and a drop deleted the promoted ones with the provenance, so a re-voice started from tags the owner had passed over. 1296 core rows and 2 pfp rows disagreed with their clips; a one-off script set them from provenance.

Rejected: reading the direction from provenance at generate time (a line with no clip has none); keeping only provenance (a retake must still remember its new tags).

## TOOL-0605. A line keeps its promoted take's hints (2026-11-08, extends TOOL-0604)

Rule: a hint is a bracketed span of a take's text its Spanish lacks. Promote and drop add a take's leading hints to the line's direction and keep the rest of its text in the `voice-tones` `hinted` column while it holds a hint; a take that replaced the line's own bracket keeps its whole text. Hints move onto the current Spanish by word alignment (`tools/voice/hints.py#transplant`): voice-ui's text box starts from the result, and a take made without the owner's text (group jobs, `voice-fill`) sends it, or the bare Spanish with `hints_left_out` when a hint does not place.

Why: the owner's hints shaped the delivery, and a drop deleted them with the provenance, so a re-voice of reworded Spanish started bare.

Rejected: a separate hints file (one more table per layer to keep in step); moving every hint into the direction (a mid-line hint steers only the words after it).

## TOOL-0606. A Say's clip may speak the MessageBox before it (2026-11-08)

Rule: a `voice-box-says` row (`layers/<layer>/voice/box-says.tsv`: script, clip, note; read along the ancestry) makes that script's Say clip speak the message of the nearest MessageBox above the Say in its block (`tools/voice/ui/catalog.py#parse_says`); its subtitle stays. Voice-ui shows and voices that message in English and Spanish, and voice-text and voice-stale compare the clip with it. The `box-says` check fails a row whose Say lacks such a box in either language, or whose clip a dialogue line plays.

Why: WolfDoorScript's clips speak its riddle boxes in full, but the catalog took the Say subtitle ("A booming voice calls out.").

Rejected: `said.tsv` rows (they name DialogueInfo and change the shown text); copying the box text into the row (it would go stale); rewriting the subtitle (the owner keeps it).

## TOOL-0607. A voice's `effect` may add reverb tails, washed-out echoes (2026-11-08, extends TOOL-0602)

Rule: `tails` in a voice's `effect` lists (delay ms, gain) pairs. Each adds the voice convolved with one fixed reverb burst (seeded noise, low-passed, fading out; `tools/voice/ui/audio.py#tail_impulse`) at unit energy, delayed and scaled, so the voice comes back smooth and quiet where `echoes` brings it back clean. The burst is the same on every run, so a remake gives the same take. The Glenmoril raven's voice uses it.

Why: the English raven (`bHlo_raven001`) echoes back as soft reverb about 700 ms later. A dense cluster of `echoes` taps sounded robotic: evenly spaced taps ring at a pitch of their own.

Rejected: dense `echoes` clusters (that ringing); an impulse response file per voice (a binary to keep and review where a burst made in ffmpeg does).

## TOOL-0608. A speaker label on a subtitle is not spoken (2026-11-08)

Rule: a subtitle that is wholly a name, a colon and quoted words (`Larienna: '¡Por fin!…'`) speaks only the quoted words (`tools/voice/ui/catalog.py#spoken_text`). A take sends them alone, and every comparison of a clip with its text (`normalize_voice_text`: voice-text, voice-stale, the clip tools) drops the label. The subtitle keeps it.

Why: a Say shows no speaker, so some Bill scripts name Larienna and Assantus in the subtitle, and their English recordings do not say the name.

Rejected: cutting the label from the Spanish subtitles (the player would lose who speaks, which the English shows); a per-line hinted text (each labelled line would need a row, and voice-text would still compare the label).

## TOOL-0610. A mod layer changes a Say's sound file by an override row (2026-11-09, extends TOOL-0485)

Rule: a Script row of `overrides.tsv`, `say-sound <N> <path>`, makes the script's Nth Say (`tools/tree/literals.py#say_sounds`) play `path`. Its fingerprint is the digest of the file the mod's Say plays, so the build refuses the row when Say N is missing or plays another file; an unused row fails. The build applies it before translating the literals, and `esm-reverts` compares against the source so changed.

Why: DEC-0609 fixes devalFollow's Say in every zip, and Patch for Purists defines devalFollow itself, so its build kept the slip (DEV-PFP-15).

Rejected: an esm-drift keep row (it excuses the drift, but the build still writes the mod's path); a generic text-replace change (it could change any logic); keying the Say by its old path (the number and fingerprint pin it).

## TOOL-0611. Characters own the voices; a group names a default character, a line may pick another (2026-11-09, plan/261109-1221, extends TOOL-0527)

Rule: `layers/core/voice/characters.json` holds characters by stable numeric id, each with a name and its own voice or another's by `voice_from`, one hop, which lends only its voice IDs; model, settings, tags and effect stay the borrower's. A line speaks as its `voice-tones` row's `character`, else its `videos.tsv` row's, else its group's default, or for `v` its coded race bank's (`tools/voice/tones.py#resolve`). Clone, fill and `voice-effect` take a character id or a group key; `characters` checks every reference. voice-ui lists each character's lines at `#/characters`; a re-clone may let borrowers keep the old voice. The tools never delete a character; a mod layer writes none.

Why: a voice lived in whichever group was voiced first, and a speaker built on a bank voice copied its ID, which a re-clone left behind (plan/261109-1221/E1-E4).

Rejected: a name on the voice-owning group; a row per clip naming its speaker; a per-group effect override (plan/261109-1221/RI1-RI3).

## TOOL-0613. A mod layer's build writes its shipped overlay beside its records (2026-11-11, plan/261111-1152, extends TOOL-0480)

Rule: The build's records stay one copy of each line under the English mod's name (`tools/layout.py#Layer.mod`). Beside them it writes `<stem>.shipped.json` (`tools/mods/overlay.py#records`), which the pack packs into `out/<layer>/<stem> (es).esp`. `mod-coverage` fails a key the English mod writes that the overlay neither writes nor leaves to it by TOOL-0636's rule, a record the overlay writes that the rule leaves out, and shipped records that are not the built ones' overlay. `headers` checks a mod layer's masters (`tools/checks/headers.py#mod_problems`). The orders the checks and playtest load put each English mod after its masters (`tools/checks/inspector.py#with_mods`). Release refuses a folder holding an English mod's name (`tools/build/release.py#no_english_mod`).

Why: DEC-0612. The tools that read the built records, and the player-sex rows keyed on the English name, stay unchanged.

Rejected: overlay records in place of the built ones (every reader would meet the deletes and doubled lines); a separate overlay step (the build already holds its inputs).

## TOOL-0614. `load-order` replays every place of the English mods (2026-11-11, plan/261111-1152, extends TOOL-0483)

Rule: `load-order` also replays each English mod in every place after its masters and before its overlay (`tools/checks/load_order.py#places`), for the layer alone and for the set. Each end state must equal the declared order's within what the place can change and a file of ours writes (`Scope`, plan/261113-0850/D6). The overlay writes each topic's lines in prev_id chain order (`tools/mods/overlay.py#chained`). Every mod layer's `load-order` waits for the errata build and replays the erratas (TOOL-0617).

Why: Replay caught a misplaced line (plan/261111-1152/I1). Keep shared readers in `tools/mods/merge.py#plugin_file` and `tools/mods/dialogue.py#live_dialogue` so replay edits leave link and text checks current.

Rejected: Comparing unchanged keys wastes work. Testing only before and after the parent misses placements between plugins.

## TOOL-0615. Player notes take the English mod's version from its pin (2026-11-11, plan/261111-1152)

Rule: Player notes write a mod layer's English version as `@MOD_VERSION:<layer>@`, and the release fills it from that layer's pin (`tools/mods/release.py#fill`). A mod layer's paste block names the English mod and its version. The release refuses notes with a placeholder it cannot fill.

Why: an overlay is built for one exact English version, and OpenMW loads another under it with no warning (plan/261111-1152/AR7), so the notes name the version, and the pin already holds it.

Rejected: typing the version in each note (two places to update on a new pin); a check that compares the notes' typed versions with the pin (it only finds the drift the fill prevents; TOOL-0616 covers the texts no release fills).

## TOOL-0616. Check publication text separately from mod builds (2026-11-11, extends TOOL-0615)

Rule: Where the README or the Nexus Mods description names a mod layer's English mod with a version after it, the version is the pin's (`tools/checks/publication.py#versions`). Precommit and release check the page against the install instructions before packaging (`tools/checks/publication.py#instructions`). The name may be a Markdown or BBCode link. `just release` refuses a description whose example load order is not the install of every released folder (`tools/build/release.py#example`): its `content=` lines that carry ` (es)`, the mark every file our folders load carries, must be `tools/build/release.py#installed_files` in order, the bundle's set and every other set as their player loads them (`tools/build/playtest.py#order`). Every other line is the player's English.

Why: GitHub shows the README as it is and the owner pastes the description as it is, so no release fills them (TOOL-0615) and a new pin left them naming the old version. The overlay is built for one exact version, and a player who reads the wrong one installs it with no warning from OpenMW (plan/261111-1152/AR7). The page shows one complete install, Tamriel Rebuilt included (owner, 2026-12-19); the bundle's block holds no Tamriel layer, so it cannot be the yardstick. The mark decides which lines are ours, since no layer's data names a mod's own files beyond its plugin, such as `tamrielrebuilt.omwscripts`.

Rejected: placeholders in the description with a command that prints the filled page (a second copy to paste from, and the README still needs a check); checking publication text inside the build (a page edit invalidated every mod build) or in the unit suite (the same edit reran unrelated tests); a hand-kept list of English files besides the masters and mods; accepting each set's block wherever it appears (judges less than one fixed order).

## TOOL-0617. Each layer's errata is built, checked and shipped on its chain (2026-11-11, plan/261111-1730, extends TOOL-0535, TOOL-0614)

Rule: `errata-build` writes each layer's errata (`tools/build/errata.py#erratas`), core's first, and fails on any layer's problem. `errata-base` rejudges each from the log on its chain, its header masters included. `load-order` replays each mod layer alone and the full set with every errata in its place, against the log judged on those plugins, and core's errata after each overlay, against the right order. `merge-order`, `script-compile` and `audience` read the whole set with every errata. Every zip ships its layer's (`tools/layout.py#Tree.shipped`).

Why: each errata must leave every logged record as a whole-set build on the installed plugins would, and a misplaced core errata must not undo a mod (plan/261111-1730).

Rejected: replaying every subset of the layers (plan/261111-1730/I7 makes them redundant); replaying core alone (its errata is the oracle's own build).

## TOOL-0618. An actor's recording is a clip kind of its own (2026-11-12)

Rule: a clip a person recorded carries the provenance tool `actor` (`tools/voice/ui/store.py#ACTOR_TOOL`). `just voice-actor install <clip> <recording>` publishes one: brought to the English file's loudness in the clips' format, with no effect, approved, and recorded as saying the line's current text (`tools/voice/ui/server.py#State.install_recording`); the owner checks the words by ear. A promote refuses to put a take over it; `just voice-drop` removes it first. With no arguments the command counts each layer's clips by kind and lists the recordings, and voice-ui labels the line.

Why: the owner pays actors for some lines (2026-11-12), and the Nexus page says most voices are AI-generated and some are actors' (DEC-0469). `manual` could not tell them apart: its clips were made by hand with ElevenLabs.

Rejected: a field beside `manual` (two fields for one fact); a note (nothing can count it); marking the character (a character may mix recordings and takes).

## TOOL-0619. What every mod layer's plugin does is declared once, in core's entries (2026-11-12, plan/261112-1236/D4, amends TOOL-0485, TOOL-0486)

Rule: `layers/core/DEVIATIONS.md` states once what every mod layer's plugin does by construction: its header (DEV-CORE-18), core's renames carried to its records (DEV-CORE-19) and core's sex splits on the vanilla lines it restates (DEV-CORE-20). `esm-reverts` excuses a mod layer's category under those entries when the layer's own table names none (tools/checks/check_esm_reverts.py#MOD_DEVS); a category neither names fails as undeclared. A mod layer keeps a `DEVIATIONS.md` only for what is particular to it, and `deviations` asks none of a mod layer.

Why: the adamantiumarmor pilot repeated Expansion Delay's file and table row word for word, and seven more official plugins would too. The statements describe the generator, not a layer.

Rejected: a copy per layer (they drift); a file outside any layer (the `DEV-<TAG>-N` shape belongs to layers); moving Patch for Purists' entries too (they hold facts of that mod).

## TOOL-0620. A mod layer may ship inside its parent's folder, switched off (2026-11-12, plan/261112-1236/D2, D3, D6)

Rule: a mod layer with `[mod] in_parent = true` declares no `release`; it has no zip, `LEEME.txt` or `releases` row. Its plugin, errata and clips go in its parent's folder and the bundle (tools/build/release.py#copy_riders). The paste block writes its `content=` line commented out after every live one, and the notes list it at `@OPTIONAL@`. A draft one ships nothing and does not stop the release.

Why: the eight official GOTY plugins are small and came in the box; a zip each would put eight optional files on the Nexus page. A live line for a plugin the player lacks stops OpenMW, so the lines are off until uncommented.

Rejected: one extra zip (a second download and paste block); a block that enables the English plugins (not every edition has them).

## TOOL-0621. `load-order` varies together only the English mods that share a record (2026-11-12, plan/261112-1236/PO7, amends TOOL-0614)

**Rule.** The replay moves two English mods at once only when both write the same topic, record, cell or path grid (`tools/checks/load_order.py#together`). In the errata replay, a mod that writes nothing an errata writes stays in its declared place. If any file's first INFO could join the previous file's topic, every mod is varied with every other, as before.

**Why.** The orders were a product over every mod layer: at least 25,200 with five, and the check never finished. A key's end state depends only on the order of the files that write it, so mods with nothing in common cannot change each other's result. LeFemmArmor's check went from no end to 13 seconds.

**Rejected.** Replaying the whole set in the declared order only: it would stop proving the places TOOL-0614 promises. Sampling orders: a pass would prove nothing.

## TOOL-0622. The unit-test runner splits the slow modules across processes (2026-11-12, amends TOOL-0523)

**Rule.** A test module named in `tools/checks/unit_tests.py#SPLIT` is dealt out to several worker processes, each running its share of the tests in order. Which tests share a process depends only on the module's source, never on a timing or the machine. A test there must pass without the tests around it. The run names any other module that took long.

**Why.** Modules ran whole, so the slowest set the length of every run: `tests/test_build_record.py` took 83 seconds alone, 125 inside a pre-commit run of 145. Split, all tests run in about 40 seconds. A split that followed the last run's times would change between runs, and a test leaning on another would fail only sometimes.

**Rejected.** Keeping every module whole (TOOL-0523's choice). Rewriting the slow tests first: the split helps at once.

## TOOL-0624. A mod layer carries its mod's land and new journals (2026-11-12, plan/261112-1236/C7)

**Rule.** A Landscape record is keyed by its grid and copied as the mod has it (`tools/mods/merge.py#flat_key`); its texture indices count the same file's LandscapeTexture records, which the build copies too; the shipped plugin leaves both to the English file (TOOL-0636). A journal the parent lacks is the mod's record under its own id, with no `topics.tsv` row (`tools/mods/generate.py#Generator.dialogue`). In `load-order`'s replay of several layers, a layer's order is compared only among the lines its plugin writes.

**Why.** Siege at Firemoth adds an island and a quest. A later file's land replaces the earlier whole, and no one sees a journal id. Firemoth restates a vanilla greeting whose neighbour Patch for Purists also builds on: our plugin sets it before PfP's two lines, the English game after. The speakers differ, so nothing shows.

**Rejected.** Computing one order for the whole set, which is a larger change for no visible gain.

## TOOL-0625. `load-order` reads two orders no NPC can tell apart as one (2026-11-12, plan/261112-1236/C8, amends TOOL-0614)

**Rule.** The replay compares a topic's order as its speakers hear it (`tools/checks/load_order.py#heard`): the order of the lines that name no speaker id, and each named speaker's lines with the count of unnamed lines before each. Two orders equal in that are one order; their lines are then compared by id.

**Why.** EBQ_Artifact restates two vanilla greetings, so the English file pulls them from their place until our plugin puts them back. With the English file loaded after `Morrowind (es).esp`, four Cassius Olcinius greetings that Patch for Purists hangs on one of them stay a few lines early, among lines of other named NPCs. A line that names a speaker is only ever said by that NPC.

**Rejected.** Restating the other layer's lines (the player may not load that layer). Demanding the English file load before core (players order plugins freely).

## TOOL-0627. The errata judges a cell reference as a record of its own (2026-11-12, extends TOOL-0535, TOOL-0617)

Rule: `tools/build/errata.py#plan_ref` reads a Cell row's reference from core. `keyed` keys each reference a plugin holds of one of its masters by cell and RefNum, without its `mast_index`, so `judge` treats it as any record; `placed` writes the index for each errata's masters, and each cell comes as its last definition's name and DATA (`cell_head`). `errata` proves was on the master's reference of the same object and place, the key a MiscItem, the reference locked or trapped. `errata-base` rejudges references and cell heads. `load-order` compares a reference by its RefNum, its `mast_index` aside.

Why: a later file replaces one reference, not the cell; one judgment for lines and references gives both the same guarantees.

Rejected: carrying the whole cell (it undoes a mod's other references); a second judging path for references; one fixed `mast_index` for every errata.

## TOOL-0629. `linkmap-learnable` reads a mod's own renamed topic as carried (2026-11-12, plan/261112-1236/C10)

Rule: `tools/links/linkmap.py#learnable` counts an English line as live in the Spanish game only when the Spanish carries it neither under its topic nor under that topic's Spanish id.

Why: a mod layer renames a topic its mod adds and writes no stub of the English one, so the line looked live in English and its AddTopic dead. entertainers was the first mod with an AddTopic on a line of its own new topic. The English topic stays in the game, but no Spanish line or AddTopic names it.

Rejected: a deleted stub of the English topic in the plugin (a logic change the English mod does not make); a keep row.

## TOOL-0630. Core's cell names are a tracked table that `cell-names` checks (2026-11-12, plan/261112-1733, plan/261112-1826)

Rule: `layers/core/tables/cell-names.tsv` maps each interior, named exterior and region of the masters, and `sDefaultCellname`, whose shown name differs to that name, keyed on the last master record's spelling (`tools/tree/cell_names.py`, plan/261112-2155/D5). It is an inherited part; the build writes core's plugins' `.cel` from it (`tools/tree/cel_files.py`), which the release ships; a mod layer has its own (TOOL-0635). The `cell-names` gate checks its format, keys, values, order, and that no two cells show one name. A cell rename edits its row (DEC-0634).

Why: OpenMW shows a cell's name from a `.cel` row keyed exactly on its English name (research/2/F1, F7). The records were the only copy of that map, read three ways.

Rejected: a marker column for hand rows; one table per plugin.

## TOOL-0632. Tools take a Spanish cell name from the table, never from a Cell record (2026-11-12, plan/261112-1915, extends TOOL-0630)

Rule: a tool that needs a Spanish cell name asks `tools/tree/cell_table.py` for one of two answers. A tool that checks text we wrote (spell, variety, typography, bookart, glyphs) takes the table's values, as `Cell:<name>`. A tool that needs every name a player reads (protect, the sign rule of sentence case) takes every shown name: each interior and named exterior of the masters and, for a mod layer, of its mod, its row's value or else its own name (`tools/tree/cell_names.py#shown`). `just changed` diffs the table's rows.

Why: at research/2 roadmap C1 the Cell records go back to English, and a tool reading their names would go blind without failing (research/2/F11).

Rejected: one answer for every reader (spell meets 42 unknown English words; protect would drop 67 kept names); a source sweep in place of behavioral tests.

## TOOL-0633. `esm-reverts` compares every cell value with its master (2026-11-12, plan/261112-2029, amends TOOL-0478)

Rule: `esm-reverts` compares every cell value with the master's in the same place: speaker cells, Cell and NotCell filters (every field), script cell arguments (as the engine reads them), door, travel and AI cells; copies and twins against their original's master. A mod layer's cell, path grid, Region, `sDefaultCellname` and `sStartCell` names equal its source's. The root layer's plugins hold no Cell, PathGrid, Landscape or Region record and no `sDefaultCellname` or `sStartCell` setting: each fails, even equal to its master. No layer renames a cell (DEC-0634, TOOL-0635). `errata` fails a cell value a row writes that starts no master or chain cell's name (`tools/checks/errata.py#CellNames`).

Why: with English cell ids, equality is the whole rule, and C1 needs its proof (research/2/F12). A record that restates its master passes equality, and a case-only name passes the fold while `.cel` keys match exactly (plan/261113-0252).

Rejected: a ratchet; cell-parity's cover; a new check.

## TOOL-0635. A mod layer's cells keep its mod's names; its `.cel` shows the Spanish (2026-11-13, plan/261113-0007)

Rule: a mod layer's records keep its English mod's cell names. Its `layers/<layer>/tables/cell-names.tsv` holds a row for each interior, named exterior or region the mod adds that no master spells (`tools/tree/cell_names.py#mod_lasting`); a master's spelling is a `key` problem, since core's `.cel` loads first and wins. Pack writes the rows to `<overlay stem>.cel` beside the overlay (`tools/tree/cel_files.py#write`); every release path copies it, and a layer with rows whose file is missing stops the release. A layer with no rows ships none.

Why: a renamed interior doubled the English one under OpenMW (research/2 F10); the `.cel` shows a name with no record (F3).

Rejected: keeping `cells.tsv` beside the table (two lists of one name).

## TOOL-0636. A mod layer's plugin leaves to its English mod what it would only restate (2026-11-13, plan/261113-0850, amends TOOL-0613, TOOL-0624)

Rule: `tools/mods/overlay.py#records` writes no world record (`#WORLD`), and no other record the English mod writes alike unless a core plugin writes its key (`#restates`). Dialogue always ships. The build writes each world record as the English mod does, or fails (`#same_world`). `mod-coverage` fails a shipped record the rule leaves out, and a missing one it keeps. `load-order` compares only what a file of ours writes; `layer-clash` only what both plugins ship. The errata reads a layer's records on its English mod.

Why: a restated cell or record undoes what any plugin between the English mod and ours changed (DEC-0626's pen doors). Core may load after the English mod, so what core writes is restated. A `.cel` row names a cell whatever plugin defines it.

Rejected: thinning dialogue (a line not restated keeps the English mod's place, plan/261111-1152/E5); dropping records in the build (every built-record reader would meet gaps).

## TOOL-0637. A mod plugin that would do nothing ships nowhere (2026-11-13, plan/261113-0850, extends TOOL-0636)

Rule: the release judges each mod layer on its build (`tools/mods/release.py#shipped`). A plugin that holds no record after its header (`#header_only`), in a layer with no cell-names rows and no errata, ships no file, no `content=` line and no notes row, nor the layer's clips; the bundle and the description's example leave it out (`tools/build/release.py#example`). A layer with a folder of its own stops the release instead. The pack and every check still see the plugin.

Why: the owner's rule that a Spanish mod patch doing nothing is dropped (DEC-0612). A `.cel` loads only beside its plugin, and an errata masters it.

Rejected: no plugin from the pack (the errata, built after it, masters the plugin and reads its size); a hand list of empty layers (it goes stale with a pin).

## TOOL-0638. Core's folder ships a second paste file for a launcher install (2026-11-13)

Rule: core's folder also holds `pegar-textos-y-fuente.cfg` (`tools/build/release.py#write_texts`): the `fallback=` lines of `pegar-en-openmw.cfg` and nothing else. The notes give the launcher route first (append the folder, tick the errata, add the font line or paste this file) and the full block as the manual route. The bundle and the mod folders ship no such file.

Why: the owner found that the launcher installs a folder with two clicks, and ticking the errata ticks the plugins it masters in order (OpenMW 0.51, 2026-11-13). It cannot write a `fallback=` line, and without the font line "¿", "¡" and "Ñ" do not draw and accented capitals lose their accent (the owner's message box test).

Rejected: one file for both routes (pasted after a launcher install it repeats each `content=` line, and OpenMW quits); dropping the paste step.

## TOOL-0640. The link tools fold case as the engine does (2026-11-13, amends TOOL-0142)

Rule: tools/tree/fold.py#engine_fold lowers A to Z only, as `Misc::StringUtils::toLower` does (references/openmw, components/misc/strings/lower.hpp). The link tools match a topic in a text and key every record id through it, so a row, an `AddTopic` or an `unprotect` in the other case of an accented letter names no topic. An explicit link opens a topic only where the folds agree (tools/tree/protect.py#explicit_topic). Speaker filters, script locals and placed references use the same fold (`tools/links/topic_collisions.py#Actors.place`). This avoids a separate translation table and repeated conversions of the same cell name. Keep files (tools/tree/keeps.py#Keeps::key), the mod store (tools/mods/merge.py#fold) and tools/tree/align.py's info signatures key by it too. `phrase-forms` excuses a case form from `not-twin` (tools/links/phrase_forms.py#case_form, DEC-0639).

Why: the tools folded with `str.lower`, which lowers "Ó" too, so `linkmap` passed 172 links to "Órdenes" that the game never drew (0.0.9).

Rejected: a check for ids with a capital outside A to Z (it fails "Columbrete-Élfico" and leaves the matcher wrong).

## TOOL-0641. `link-oracle` holds the link model to OpenMW's own matcher (2026-11-13, plan/261113-1855, extends TOOL-0640)

Rule: Every layer runs tools/checks/link_oracle.py. The driver in tools/links/link_oracle.py compiles OpenMW's unmodified `keywordsearch.cpp` and `translation.cpp` from `references/openmw`. The engine gets every stored Dialogue id in load order and uses its verified mods to find required companions. Only live Topic matches count. The link checks seed tools/tree/protect.py#hyperlinks independently. Both match every spoken text regardless of speaker. Displayed links still need speaker filters. Fail on any difference, no comparisons or missing sources. Fix differences in the copy without exceptions. tools/tree/protect.py#resolve_overlaps measures UTF-8 bytes as OpenMW does.

Why: The copy's tests share its assumptions. Release 0.0.9 passed with a topic the game never linked.

Rejected: More unit tests or skipping missing sources would leave gaps. Sharing seeds could hide mistakes. Running OpenMW in every tool would require a compiler everywhere.

## TOOL-0642. `id-case` keeps the two case folds agreeing on every id (2026-11-13, extends TOOL-0640)

Rule: `id-case` (tools/checks/id_case.py) runs in every layer's check set. It fails when an id of the layer's own records matches another id, its own or of a layer it loads on, under `str.lower` and not under tools/tree/fold.py#engine_fold. While it passes, a tool that joins one record's id to another's by `str.lower` joins them as the engine does. It does not hold a mention: a table row, a script or a text that names an id in the other case still needs `engine_fold` in the tool that reads it (TOOL-0640). Fix a pair by renaming one id; there is no keep.

Why: many tools lower ids in maps of their own, and a new one could slip in. No layer holds such a pair.

Rejected: converting every `str.lower` call first (slow; this holds the id joins meanwhile); a lint on `.lower()` (it cannot tell an id from a word).

## TOOL-0643. A mod layer may build on a mod layer (2026-11-26, plan/261126-1044/D1, D2)

Rule: a mod layer's parent may be a mod layer whose English mod its own masters. Its maps read each ancestor's English files, Spanish plugins and `topics.tsv` alike, and the translation layer's INFO pairs (tools/mods/renames.py#Maps). A mod ancestor walks as its built records (its overlay restates each line twice) and loads as its shipped ones, which delete its renamed English topics. The build refuses a header naming another English file or not mastering the parent's English mod, a draft's too, and masters every mod ancestor's plugin. A product stays stale while its mod parent's is (tools/build/record.py#check); `just build` and the voice rebuild build it first, in its own chain.

Why: Tamriel Rebuilt masters Tamriel_Data; reading the parent's build leaves no copy to drift.

Rejected: one layer for both (no Tamriel_Data alone); a sibling donor (an implicit dependency); the parent's steps in the child's chain (its seal would see them change).

## TOOL-0644. A mod layer's checks run along its chain (2026-11-26, plan/261126-1044/D2)

Rule: a mod layer's check set alone runs its translation layer's `align` and `build` and each mod ancestor's source check, build and pack (tools/checks/runner.py#commands_for). A layer on a mod parent waits for the parent's build and pack; its records and its plugin file are chains of their own, with no parent step, each started as its first job starts (tools/checks/runner.py#Rebuild). Each mod check reads the whole ancestry: the load order lists every mod ancestor's English mod and plugin (tools/checks/inspector.py#with_mods), layer-clash skips ancestors, and the text checks read every ancestor's tables, keep rows, verdicts and built lines.

Why: one start for parent and child makes the child's seal see its parent's records change; a check that reads only the parent misses Tamriel_Data under TR.

Rejected: one start per depth (two parents finish at different times).

## TOOL-0645. A mod layer's errata is judged on its English chain (2026-11-26, plan/261126-1044/D10)

Rule: `tools/build/errata.py#mod_errata` judges core and each ancestor's overlay through the current layer, each on its English mod. A layer carries a group if it defines a half judged against a record core carries. A mod's new twin uses the male line. `tools/build/errata.py#mod_records` keeps the last definition and position for logged records and possible twins in one pass. This preserves overlay order without a second index. The header masters each English mod and overlay in the chain. `errata-base` checks scope and masters. `load-order` replays each chain with erratas in place and with ancestor erratas moving with core's.

Why: Tamriel Rebuilt's records sit on Tamriel_Data's, so a base from core alone would undo Tamriel_Data's changes.

Rejected: judging on the layer's overlay alone (a twin Tamriel_Data defines would start from core's).

## TOOL-0646. A mod layer records where each use of a split topic goes (2026-11-26, plan/261126-1044/D3)

Rule: of a topic the parent renames per master (core's "business": "negocio", "asuntos"), a mod line the parent holds under one id keeps it; a new line, and an AddTopic of the topic, take the layer's `split-topics` row: the record's own, else the topic's `*` row (tools/mods/split_topics.py). The build refuses a use no row covers and, even in a draft, a row no use needs, naming no id of the topic, given twice or repeating the `*` row. It fails an NPC answering two ids of one split, judged by speaker, sex, race, class, faction and rank, their Not- filters and the speaker cell (DEC-0176).

Why: Mainland writes 267 new "business" lines and 16 AddTopic calls; the first registry row would be an unrecorded guess.

Rejected: choosing at each use from context (nobody can check it); an AddTopic of every id (DEC-0176 reaches each by its own lines).

## TOOL-0647. A mod layer outside the bundle heads a set of its own (2026-11-26, plan/261126-1044/D13)

Rule: a mod layer declaring `[mod] bundle = false` heads a set, and every layer below it joins that set (`tools/layout.py#Tree.head`). Core's check run, the errata build and the whole-set checks hold the bundle's set alone (`tools/layout.py#Tree.below`), and the bundle ships only it. Another set installs on the bundle's: its clash, replay and audience views add the bundle's layers (`tools/layout.py#Tree.installed`); the bundle's never see it. `just check <head>` runs the head's set, and a full release runs core's and each head's. No layer of the bundle's set loads after one outside it; a set is declared once, at its head, and never by an `in_parent` layer.

Why: the owner keeps the Tamriel Rebuilt layers out of the bundle (plan/261126-1044/Q2); their drafts would ship in it and slow every commit's checks (plan/261126-1044/PO9).

Rejected: listing the bundle's layers in core's `layer.toml` (a second edit per mod layer); a general install-set manager (plan/261126-1044/D5).

## TOOL-0648. A full release skips each draft and names it (2026-11-26, plan/261126-1044/D15)

Rule: no release ships a draft mod layer or a layer that loads on one (`tools/build/release.py#unreleased`, `tools/layout.py#Tree.draft_of`). The bare `just release` ships the rest and the bundle, prints a `skipped` line for each, leaves each out of the bundle and of `just publish`'s zips, and runs no check of a draft head's set. A release that names one refuses it before any check. Amends TOOL-0481.

Why: the Tamriel Rebuilt drafts stay on master for months while they are translated, and refusing every full release meanwhile would freeze the shipped set (plan/261126-1044/Q9). A layer on a draft masters the draft's plugin, so its zip would not load alone.

Rejected: no full release until the drafts leave draft; the drafts on a long-lived branch, which drifts from master's tools and core text (plan/261126-1044/Q9); running a draft head's checks, which judge nothing that ships and could stop the release.

## TOOL-0649. A mod layer names a repeated object once per English name and kind (2026-11-26, plan/261126-1044/D6)

Rule: an object's `name` that neither its own entry nor its parent partner gives takes the layer's `names` row, else the nearest mod ancestor's, else core's one rendering of that kind (an Npc's by sex); two renderings wait for a row (tools/mods/names.py). Even a draft refuses a row no record takes, given twice, of no kind, or repeating or departing unnoted from the next source. An unnoted own entry gives what its record would take without it; two with nothing to match agree.

Why: Tamriel_Data gives thousands of containers a few hundred names, and per-record entries drift (plan/261126-1044/RI6), as pfp's "Floating Crate" already has. Spanish genders NPC names.

Rejected: the shared sources before the partner (renames records the parent names); a note on every own entry (shipped entries lack one); rows departing from core unnoted.

## TOOL-0650. One English cell part shows one Spanish part along a chain (2026-11-26, plan/261126-1044/I6, D7)

Rule: `cell-names` also judges a layer's own cells, those its English files name first in its chain, by their parts split at ", ", paired by position with the name the chain's tables show; a cell with no row shows its English (tools/tree/cell_parts.py). It fails a part the layer shows two ways, or one way no ancestor shows while one shows the part. A cell split otherwise in Spanish is counted, not judged. A difference in kind is a `cell-parts-keep` row (cell, part, the exact Spanish part, note); a child showing a kept form needs its own; where rows keep every form, `tools/tree/cell_parts.py#settle` picks which needs none.

Why: Mainland shows 68 of the 69 parts it shares with core otherwise, in English for now (plan/261126-1044/E9); nothing compared parts across tables (research/3/F2).

Rejected: a parts table building names; judging words in a part; blaming a child for an ancestor's split.

## TOOL-0651. A mod layer's own Spanish holds to its ancestry's terms (2026-11-26, plan/261126-1044/D7)

Rule: `python3 -m tools.terms.glossary check --layer <mod>` checks the mod's store strings except script literals and each `names` row once. Its scope includes its ancestors' terms and its own. Batch term reasons share that scope. No pixel budgets.

Keep exceptions in the term's collection with the mod as scope. A descendant's exception for the same record, field, topic, term and direction covers it too, except for names (TOOL-0693). Each run judges only its layers' exceptions, rules and forms for staleness or absence.

`tools/terms/glossary.py#absent_forms` searches master texts only for forms the aligned rows missed. Keep each scope's sense rules until one accepts the form. Stop when all match. Required forms can match without forward hits.

Why: no term held a mod's own text (plan/261126-1044/E10).

Rejected: linting the built plugin, judging core's text twice; copying core's excuses to each mod; an override term for one name.

## TOOL-0652. A mod layer's spoken links are checked on its whole game (2026-11-26, plan/261126-1044/PO14)

Rule: a mod layer's run has `linkmap` (`python3 -m tools.links.linkmap check --layer <mod>`): `check`'s rules over every spoken line of the Spanish game with the plugin, the parent's included, each line's English the English game's with the mod, by its aligned partner or INFO id; a sex copy, and a twin a mod splits (`twin_of`), shares its male line's English and rows (tools/links/linkmap.py#mod_check). Its rows are the parent's as the layer reads them and its own, which also declare what a new id, responder or English edit makes of a parent's line. Only its own rows go stale. A parent's row stays the parent's to judge, but a line that loses it by its text, not its speaker, is the layer's finding when another line of the game still makes the link (`#text_fault`) or when the layer writes that line's text (`#own_loss`). A mod whose pin holds no Dialogue record leaves the parent's game, so the check walks none.

Why: batch apply judged only the rewritten lines, without the English (TOOL-0325); nothing judged a mod's whole game (plan/261126-1044/E10). The parent's check reads only its own text, so a parent's row that PfP's rewrite lost on its one line went unseen (2026-12-15: four PfP lines).

Rejected: judging only the layer's own lines; a parent's unused row stale in its child.

## TOOL-0653. A batch item declares en-* rows and notes on kept links (2026-11-26, plan/261126-1044/C11)

Rule: `links_new` also takes `"en": [[English topic, "en-drop" | "en-accident", note]]`, and a `link` entry [topic, note] on a link the line keeps sets that row's note; an item that keeps its text may declare either. Apply judges an en-* row with the batch in place: its English topic must be one topics.tsv pairs, and no `link` of the line may carry it (tools/links/linkmap.py#check_rewrites); rule 5 stays with `check`. In a mod layer an own row replaces the parent's row of its key, and one that only repeats it is stale (tools/links/linkmap.py#layer_rows).

Why: C11's wording calls end in such rows, and only a script after the run could write them.

Rejected: a separate `link_row` field, which the verifier would not keep; a drop row beside the own row, which shares its key.

## TOOL-0654. A mod layer's batch writes only what changes (2026-11-26, plan/261126-1044/C11)

Rule: a mod layer's apply (tools/mods/batch.py#apply) counts as a no-op an item whose text the build already ships and whose note stays; rewrites only store files holding a changed record; drops the format-reviewed row of a reviewed string it gives own Spanish, unless a reviewed twin reads it (#spent_reviews); and, as core's does, refuses a file with verifiers' player-sex verdicts outside `just run finish` (tools/edit/batch.py#refuses_verdicts). The workflow dry-runs inside `nix develop`.

Why: C11's link batches mostly kept their texts. Apply wrote own copies of reviewed strings, left review rows stale for the next chunk, reordered whole store files and dropped the verdicts. A verifier outside the shell ran an older Python, which failed on an annotation.

Rejected: deleting stale review rows by hand after each run.

## TOOL-0655. A set loads between the bundle's layers its head names (2026-11-26, plan/261126-1044/D14, D2)

Rule: a set's head may declare `[mod] before`: bundle layers that load after its set. Its installed order is the bundle's other layers, the set, then those and every bundle layer loading after or sitting on one (`tools/layout.py#Tree.installed`, `tools/layout.py#Tree.late`). A layer loads after what its mod ancestors' `after` names (`tools/layout.py#Tree.loads_after`); the combined replay places its ancestors' plugins among those. `layer-clash` judges a layer against each installed layer before it outside its chain, of any parent, and each bundle layer after its set. Each mod layer's run builds what those checks read (`tools/checks/runner.py#installed_reads`). Tamriel_Data loads after PfP, before Expansion Delay.

Why: in English PfP.esm loads before TD.esm, and Expansion Delay.ESP after TR (plan/261126-1044/E15); the bundle's layers never see the TR set (TOOL-0647).

Rejected: Expansion Delay naming TR layers in `after`, which puts them in the bundle's checks; the set right after PfP, which Q7's paste does not give.

## TOOL-0656. DEC-0176 holds on a whole set (2026-11-26, plan/261126-1044/D3)

Rule: the `load-order` of each set's last layer (`tools/layout.py#Tree.members`) runs the builds' split-topic speaker test (TOOL-0646) on the merged state of its whole installed order: the English files, then core's plugins and each layer's plugin rebuilt from its placed records, as it ships (`tools/checks/load_order.py#set_answers`). No NPC may answer two Spanish ids of one English topic. That run also replays the whole set's erratas, the bundle's layers after the set included.

Why: a build tests its own chain, so PfP and Mainland could together let one NPC answer both halves of a split while each passes alone.

Rejected: the test in a build, which may read another layer's stale records; a check job of its own, which would load the last layer's maps in another process.

## TOOL-0657. A re-pin is judged against the outgoing English (2026-11-26, plan/261126-1044/D12)

Rule: on a layer with a pin, `just mod-pin` first compares the new file with the outgoing one, still in place (tools/mods/repin.py#compare). It lists each string changed, added or removed; a change shows its outgoing English, the Spanish a fresh build of the outgoing pin gives it, and its new English. English one record leaves and another now says, of one type and field, is a move candidate, `unique` when one record of each file says it. Reports stay in `tmp/<layer>/repin/`; `--dry-run` only prints. `batch extract` puts a string's evidence on its item as `repin` until own Spanish translates it, a unique move with its source's Spanish and record. Nothing is carried.

Why: a fingerprint cannot give back the words a stale string translated (plan/261126-1044/E13).

Rejected: carrying a unique move automatically; a committed report, which would commit the mod's English.

## TOOL-0658. Each install is judged in the order its player loads it (2026-11-26, amended 2026-12-19, plan/261126-1044/FU23, amends TOOL-0655)

Rule: `tools/layout.py#Tree.installed` is an install's one load order: the bundle's set in tree order, then its riders, then the layers any set's head names in `before` and those that load after them (`tools/layout.py#Tree.later_than`). No earlier layer loads after a rider, and no rider after such a layer. Another set's install is the bundle's order with the set added before its head's late layers. The bundle's block, its Nexus example, `just play`, `tools/layout.py#Tree.below`, `tools/layout.py#Tree.riders` and every order-dependent check read it. Core's zip notes and block name the zips its riders go below (`tools/build/release.py#riders_below`, `@BELOW@`). A set's head's `layer-clash` judges each two bundle layers its install loads the other way (`tools/checks/layer_clash.py#reversed_pairs`), its row's layer `<earlier>><later>`.

Why: tree order put Expansion Delay among the riders; then the bundle loaded it before the riders and a TR install after them, so the notes gave two orders. The owner chose one order for every player (2026-12-19); no record both a rider and Expansion Delay emit.

Rejected: changing Q7's order; judging only FU23's three pairs; judging the zip order as a third install; Expansion Delay declaring `after` on the riders, which would tie its checks and links to them.

## TOOL-0659. A mod layer's batch translates a shared name once, as its row (2026-11-27, plan/261126-1044/FU12, D6)

Rule: on a mod layer, `batch extract` gives an object name the shared sources decide (`tools/mods/generate.py#Resolved` `shared`) one `names` item per English name and kind, with every record that takes it and its context; `units` counts it once. Apply writes its answer as the layer's `names` row, the `rationale` its note (`tools/mods/batch.py#name_answer`); an answer equal to what the name shows without the row writes none, and a row that departs says why. A record that must differ is an `own` entry with its reason as `_note`, which `spell-batch` reads too; a record's own item on such a name needs one.

Why: apply gave each record its own entry, so C14's names pass would have filled no row (plan/261126-1044/RI6).

Rejected: one item per record writing the row, which lets records of one name disagree in a batch.

## TOOL-0660. A mod layer's chunk stops at a size budget (2026-11-27, plan/261126-1044/FU27)

Rule: a mod layer's batch chunk holds at most its item count and at most `tools/mods/batch.py#CHUNK_BYTES` of file; an item larger than that is a chunk of its own, never cut, and extract names it (`tools/mods/batch.py#packed`). `units` extracts the whole selection before it cuts chunks first..last. Core's `extract --chunk` is unchanged.

Why: a `names` item carries every record of its name with context, so 40 of them reached 268 KB in Tamriel_Data. The budget is about the 95th percentile of the chunks writers took in past runs (146 KB).

Rejected: counting records, a proxy for bytes; showing only some records' context, since a writer must see every use of a name; the budget on core, whose chunks writers handle as they are.

## TOOL-0661. A mod layer keeps a developer's name no player sees in English (2026-11-27, plan/261126-1044/C14)

Rule: a `names` row whose note starts `unseen:` gives the name its own English, and the note gives the evidence. Its names resolve as `unseen`, which `mod-coverage` takes and no default batch selects; a child inherits it; no text gate reads it. The build stops when a record that shows it in English, or a holder of one at any depth (inventory, leveled list, an NPC's class or faction), stands in the layer's or its ancestry's cells outside the test cells, a line's result script names one, or a playable class keeps it (`tools/mods/names.py#Names.unseen_problems`).

Why: the owner ruled that Tamriel_Data's developer names no player sees stay English (2026-11-27). The dev name marks the record; a live slot gets a real one.

Rejected: a keep file by record id, stale with each pin; following script records, which needs the values they set: TD's news scripts name unused slots in dead branches.

## TOOL-0663. An unseen record keeps all its text in English, and a script that names one is pinned (2026-11-29, plan/261126-1044/C14)

Rule: a record whose name resolves through an `unseen:` row keeps its other strings in English where they would be refused (`unseen`): `mod-coverage` takes them; no default batch or text gate does. A source script whose code names a kept record, or its holder, is an `unseen-keep` row pinning its code's fingerprint; the build stops on a script no row pins, changed code, and a row whose script names none (`tools/mods/names.py#script_problems`).

Why: the owner's follow-up to DEC-0662 (2026-11-29). A TD update that touches a news script sends a person back to it, even for a changed branch condition.

Rejected: listing the record ids, stale at each pin; a row per line, hundreds in TD's news scripts. Limit: another script that starts to reach a pinned branch changes no pinned code, and TD's news numbers are set in Mainland, so docs/DEVELOPMENT.md#commands says to re-read them at each pin of the set.

## TOOL-0666. A mod layer's names fit their lists' pixels, in its lint and its batch dry run (2026-11-29, plan/261126-1044/FU17)

Rule: a mod layer's `names` row fits the narrowest clipping list among the records the build gives it, and an own entry its own record's, in the release font (DEC-0025). Its `lint`, batch apply and dry run measure alike (`tools/mods/widths.py`) and name the pixels, the list and the record that sets it. An enchantment's type is its last definition in the chain, masters included.

Why: C14's wave 2 passed its verifiers with eight names over their list; only a scratch script caught them. Writers and verifiers run the dry run.

Rejected: holding a row to every record of its English, own entries included: a row whose narrow record has a fitting own entry would fail. Character caps (DEC-0025). Limit: the lint reads the chain's dumps only once a list shows a name of the layer's own, so Mainland's names will pay for its 635 MB dump (FU19).

## TOOL-0667. A wave of a mod layer's names starts from a reviewed shortlist of its families (2026-11-29, plan/261126-1044/C14)

Rule: before a wave is extracted, `just families` groups its distinct English names by family (a stem alone, joined to a known word or hyphenated, and multi-word "of" tails) and ranks the families by the names no term of theirs reaches, with core's and the chain's renderings (`tools/mods/families.py`). A family's terms are those whose id names it. Review approves a term per family; `just families-check` fails each extracted item of an approved family that lacks it.

Why: wave 2 rendered Purge, "of Respite" and the Leech- weapons differently from chunk to chunk; extraction embeds terms, so only a term settled first reaches every chunk.

Rejected: making frequent words terms automatically, since frequency earns a review, not a term; finding a family's terms by their forms, which gave "bone" Wenbone; structured "coins:" notes, deferred.

## TOOL-0668. A mod layer's batch extract keeps a group of names in one chunk (2026-11-29, plan/261126-1044/C14)

Rule: `batch extract --layer <mod> --together <tsv>` reads (group, English) rows. Each group's items move up to follow its first item, and no chunk boundary falls inside a group: a group that does not fit starts the next chunk, and one larger than a chunk is a chunk of its own, whole (`tools/mods/batch.py#packed`).

Why: the owner ruled that one writer titles every volume of a book series, so a series' volumes must share a chunk; extraction cut chunks by count and size alone.

Rejected: pre-sorting the strings list, which makes volumes adjacent but cannot stop a boundary from cutting a series; detecting series from the titles, since TD's volume words vary ("v I", "Vol. 1", "Book One", "Part I", "Act I") and some series have no number ("The First Ami-El", "Hagiographa: ...").

## TOOL-0669. A term may claim its spans from a shorter term in another sense (2026-11-29, plan/261126-1044/C14)

Rule: a term's `matching.narrows` names another term in scope, with a reason. Inside the spans the narrowing term's forms match, names too, the named term does not match; outside them it holds. One narrowing form must hold a named form as a whole word, or the store refuses it (`tools/terms/term_store.py#Narrowing`). It excuses nothing, so it is never stale.

Why: core's bell.legacy ("Campana") matched TD's flowers "Death Bell" and "Bleak Bell", ruled "campanilla" (2026-11-29). Names take no exception, sense rules skip names (TOOL-0080), and a core rule would be stale in core.

Rejected: sense rules on names (still stale in core); phrase forms for bell.legacy, which drop the activators named "Bell"; longest match across all terms, which stops "Imperial" inside "Imperial Silver Cap".

## TOOL-0670. A mod layer's name item shows the names its chain already applied (2026-11-30, plan/261126-1044/C14)

Rule: with context, `batch extract` on a mod layer gives each item on a name `applied_names`: names the parent's content and the layer's build show in Spanish, unlike their English, that are a run of the item's words or share a word at most `RARE` of them hold, stop words aside; bases first, at most `MOST`, each with a record's type and id (`tools/mods/applied.py`). The item's own name and kind is left out.

Why: C14's wave 4 needed wave 3's "Mariposa nube" for "Cloud Butterfly Wing"; items carried terms, not applied rows, so the brief listed them by hand. The parent's records are merged already: the step costs 0.1 s on TD's wave 4.

Rejected: every name sharing any word ("Iron" holds hundreds); the `names` tables alone, with no record id, ancestor own entry or core name; stems or edit distance.

## TOOL-0671. A mod layer's lint finds two English names given one Spanish (2026-11-30, plan/261126-1044/C14)

Rule: a mod layer's `lint` finds each Spanish name its own name rows share with a different English name of theirs or its ancestors' (core's aligned table, each mod ancestor's own) within a family: items, actors (Creature, Npc), else the type (`tools/terms/glossary.py#shared_spanish`). English names with the same words in any order are one. An ancestor's record the layer restates is the layer's. A finding counts as a name issue; a `shared-names-keep` row (family, spanish, english, note), pinned to the group's English in folded order, then by spelling, keeps an intended one.

Why: C14's wave 3 gave the Devourer "Devorador", already the Hunger's name; only a checker noticed.

Rejected: a family per type, which misses a weapon and a misc item in one inventory; judging ancestors' groups, each their own run's; `twins-keep`, which judges lines said two ways.

## TOOL-0672. A hidden marker a cell places stays unseen (2026-11-30, plan/261126-1044/C14, extends TOOL-0661)

Rule: the unseen guard lets a kept record stand in a cell itself when its mesh is one the game never draws (`tools/mods/names.py#HIDDEN_MESHES`); a holder of it still counts. A mesh joins the list only once its file is shown hidden: a root node whose extra data is the string "MRK" and geometry all named "Tri EditorMarker...", which OpenMW leaves out of the scene and the collision (`references/openmw/components/nifosg/nifloader.cpp`, `references/openmw/components/nifbullet/bulletnifloader.cpp`). A line's result names a record only in its code, not its comments.

Why: the owner widened DEC-0662 to Mainland's placed editor markers and pinned developer notes (2026-11-30). Their result scripts name the markers in comments beside PositionCell.

Rejected: reading each mesh at build time, which ties the build to the mod's data files; excusing a hidden holder, which a script may still open.

## TOOL-0675. `run finish` judges a run's chunks in one process (2026-11-30, extends TOOL-0345)

Rule: `just run finish` dry-runs every chunk in one `batch apply-each` and applies them in one more (`tools/edit/batch.py#apply_each`), each file's verdict and output in its own section. On a mod layer the parent's maps and the English source load once, and the layer's own state reloads after each file that wrote (`tools/mods/batch.py#Session`), so each file is judged as a separate process would judge it. The check set after apply reuses unchanged results (`tools/runs/run_loop.py#check_cmd`, TOOL-0440).

Why: each chunk's process ran the generator, read the English source three times and deep-copied every cell: about 47 s of CPU per Mainland names chunk, twice with `--apply`. Ten chunks: 472 s CPU before, 34 s after.

Rejected: caching a passed dry run keyed on its inputs (a sequential apply changes every later chunk's inputs); a full `just check` in finish followed by check-quick before the commit.

## TOOL-0676. A draft layer's checks reuse with their exit code (2026-11-30)

Rule: A draft layer's check that ended with a parsed summary is stored like a pass, whatever its exit code. Its entry keeps that exit code, and a reuse reports it (`tools/checks/runner.py#Pool.run`, `tools/checks/cache.py#store`).

Why: Draft checks exit 1 on findings, which gate nothing, yet they reran every time: 11 tamriel-rebuilt checks, both load-orders 170–525 s. Warm `check-quick tamriel-rebuilt` went from 446 s to 74 s.

Rejected: replaying exit 0 for every reused row, because a layer leaving draft would pass on a stored failure.

## TOOL-0677. A run rebuilds the records it reads, not plugins it does not pack (2026-11-30)

Rule: A run checks plugin staleness only for layers whose pack job it runs, and rebuilds the stale records of every layer it builds (`tools/checks/runner.py#Rebuild`).

Why: A mod layer's run reads the records of pfp and similar layers, never their plugin files. Planning their pack made a stale core stop tamriel-rebuilt runs.

Rejected: adding the pack jobs, because they build plugin files no check of the run reads.

## TOOL-0678. Scratch folders are no input (2026-11-30)

Rule: Paths under a folder that the job's own process made with `tempfile.mkdtemp` are not inputs. `dream_archivetool` is a declared program of `build`, and the errata build's outputs are not `build`'s (`tools/checks/cache.py#manifest`).

Why: A `mkdtemp` folder is new by construction, so it holds only what the job put there. These were three of `build`'s four reasons to store nothing; TOOL-0687 closes the fourth.

Rejected: treating folders made by `os.mkdir` the same way, because such a folder may already have existed and held inputs.

## TOOL-0679. A stat'ed file's status is an input (2026-12-01, extends TOOL-0440)

Rule: When a process uses a regular file's metadata, the trace records the inode, size and times it saw, and a reused result keys on them (`tools/checks/trace.py#fields`, `tools/checks/cache.py#holds`). `exists`, `isfile`, `isdir`, `islink`, `lexists` and `realpath` see only the kind. The trace counts a digest lookup as a read of bytes or code even on a hit (`tools/build/inputs.py#data_stat`, `tools/build/inputs.py#code_stat`). The status only tells the verifier whether to hash again. Keying on it would rerun checks when another snapshot holds the same contents under a different inode. A memo that records its own hits uses `trace.STAT`. For regular files in the initial scan, `tools/checks/cache.py#Hashes.status` shares the observed fields across lookups. The final scan rejects a changed status that a reused job read, even if the bytes match. Links and files outside the scan still need a fresh probe.

Why: `sizes` read STATUS.md's size by stat alone and was reused at 20408 bytes while the file held 20475; errata reads plugin sizes the same way.

Rejected: reading the file in `sizes` (leaves errata and the next one); keying on size alone (a memo that hits on size and time vouches for changed bytes); keying kind queries too (one touched plugin would miss every forked check).

## TOOL-0680. A traced process copies only the variables it reads (2026-12-01)

Rule: Code a check runs reads named variables, never a copy of `os.environ`; `tools/build/record.py#programs_now` reads only the program settings it needs.

Why: the copy put 189 session variables (TMPDIR, CLAUDE_*, NIX_BUILD_TOP) in every mod voice-text key, so it never reused: ten core jobs of 2–7 s, and 28 s plus 63 s per tamriel-rebuilt run.

Rejected: exempting environment copies in the recorder (a non-Python child's reads are out of sight); a skip list of session variables (never complete).

## TOOL-0681. ffprobe's inputs are the videos the table names (2026-12-01, extends TOOL-0522)

Rule: `videos` may start ffprobe; its key holds the content of each video `videos.tsv` names under `$MW_DATA/Video` (`tools/checks/cache.py#videos`), and ffprobe is a keyed program.

Why: an undeclared ffprobe stored nothing, so `videos` ran every time (2.4–3.8 s).

Rejected: hashing the whole Video folder (an unnamed video would miss for nothing); keying videos by stat (only content tells).

## TOOL-0682. A build keeps a plugin whose bytes are unchanged (2026-12-01, extends TOOL-0679)

Rule: The build replaces a plugin in the out folder only when its bytes changed (`tools/build/outputs.py#publish`), so a check that stats it reuses.

Why: The build renamed every plugin into place on each run, and errata, which reads their sizes by stat, missed every run (3.4 s).

Rejected: copying the old times onto the new file (a new inode still misses, and forged times vouch for nothing); keying errata on plugin content (the stat rule is what keeps such checks correct).

## TOOL-0683. A batch session's load runs with the cyclic collector paused (2026-12-01, extends TOOL-0675)

Rule: `Session.state` pauses the cyclic collector while a load runs (`tools/mods/batch.py#Session.state`). The generator emits a Cell, PathGrid or flat record as the source's own object, which no reader of the plugin may change (`tools/mods/generate.py#json_copy`).

Why: Full collector passes over the session's live records were half of a warm tamriel-rebuilt reload. Reload went from 9.3–12.8 s to 4.0–4.3 s with byte-identical output.

Rejected: `gc.freeze` after the first load (slower on small layers); sharing the records without the pause (slower, 2.0 s on tamriel-data).

## TOOL-0684. The build leaves the errata to the errata build (2026-12-01, extends TOOL-0678)

Rule: The build deletes no plugin another step writes in its out folder; the layer's errata stays as the errata build left it (`tools/build/outputs.py#publish`), and the build installs only its own plugins.

Why: `build` stores nothing and runs on every check run; deleting the errata made `errata-build` miss on its own output each time ("output changed", 2–5 s).

Rejected: deleting it so no stale errata outlives a build (every check set runs the errata build after the build, and its key holds the plugins it reads); making `build` reusable instead (worth doing, but a build that runs must still leave another step's output alone).

## TOOL-0685. A one-shot mod build generates with the cyclic collector paused (2026-12-01, extends TOOL-0683)

Rule: Every load of a mod layer's chain pauses the cyclic collector while it builds, through one helper (`tools/mods/generate.py#collector_paused`): the one-shot build (`tools/mods/generate.py#build`) as a batch session does.

Why: A one-shot tamriel-rebuilt generate spent 20 s of 61 s in collections. Paused, it took 41.6–43.3 s against 59.9–61.6 s, with byte-identical outputs; peak memory rose from 5.2 GB to 6.5 GB, the cycles the load leaves until it ends.

Rejected: pausing the pack and the mod-source check (0.01 s and 1.9 s of collection, no full pass); breaking the load's cycles first (caught MapErrors keep their frames; worth doing, a larger change).

## TOOL-0686. A mod layer's cell names run as batches (2026-12-01, plan/261126-1044/C15, extends TOOL-0635)

Rule: `strings list --kinds cell` lists the cells a mod layer's English mod adds, with no generator run. `batch extract` gives each a `cells` item with the chain's part forms, related rows, terms, doors and NPCs, each site in one chunk (`tools/mods/cells.py`); `cells prewrite` drafts `.out.json` from the rows' forms and patterns. `batch apply` writes the layer's `cell-names` rows, none for an English answer. Its dry run holds the table to the gate's rules, save findings it had before, and the part rule to the batch's cells among those with a row or an answer.

Why: C15 sends Mainland's 3,959 cells through the workflow, whose verifier needs a dry run; nothing extracted or applied cells.

Rejected: hand-built chunks (no dry run); judging every cell, which fails each batch on cells no wave reached; store records (the table is the source, TOOL-0635).

## TOOL-0687. The build lists no folder it writes (2026-12-01, extends TOOL-0678, TOOL-0684)

Rule: The build stages its plugins in a new `tempfile.mkdtemp` folder and publishes them by name, never listing or pruning the out folder (`tools/build/outputs.py#publish`). Its declared outputs are the files it makes, by name (`tools/checks/runner.py#declared_outputs`).

Why: `build` listed its fixed stage and out folders after writing them, so it stored nothing and ran every check run. Warm, it now reuses instead of running 19–21 s, with byte-identical outputs; `check-quick` wall moved only from 34.7–36.4 s to 34.6–34.8 s, as the unit tests (32 s) run beside it.

Rejected: letting a job's own writes pass in a folder it listed (a listing seen before them is not the one the key holds); still deleting a plugin the layer no longer makes (nothing lists the out folder for plugins: the install and the release copy them by name).

## TOOL-0688. The unit tests start fewer processes and idle less (2026-12-01, extends TOOL-0622)

Rule: The `build` recipe asks the layout once (`tools/layout.py#build_facts`) and sets its variables with `declare`, which runs nothing. A test's HTTP server polls for shutdown every 10 ms. A fixture that every test of a class starts from is made once and copied (`tests/test_publish.py#make_base`). A test comparing two runs waits out any racy window that could set them apart; it never relies on the runs being slow.

Why: The tests are CPU-bound, about 250 CPU-s on 9 workers, and the chain tests spend most of it starting Python. A mod build started six layout processes; each voice-ui server test idled half a second at shutdown. The unit job went from 32.2 s to 28.1–30.8 s.

Rejected: more workers (10 and 12 ran in 27.4–29.1 s, no better); pytest-xdist (not in the shell).

## TOOL-0689. Holding cells take no row; kept cell names are recorded (2026-12-01, plan/261126-1044/C15, extends TOOL-0686)

Rule: A `TR_HOLD_` cell, or one `tools/mods/names.py#HOLD_NAMED` names, like a test cell, takes no `cell-names` row and is not listed (`tools/mods/cells.py#no_row`). A mod layer's `cell-names` gate fails a door, travel line, AI package, cell filter, result script or script that reaches one, save a script its `hold-keep` file pins (`tools/mods/cells.py#hold_problems`). A `cells` batch's English answer writes its `cell-names-kept` row with its note ("held:" writes none); `list` reports the cell as `kept`; a row whose cell is gone or has a row is stale.

Why: The owner's rulings of 2026-12-01 (Q45, Q48). Mainland has 116 holding cells, and one script places a creature in one; no record of the set leads a player in. Unprefixed SaylenusHoldingCell holds only its NPC. A kept name had no record outside a run's notes.

Rejected: a keep row per holding cell; holding cells in the cell batches; reusing `unseen-keep`, whose rows mean another thing.

## TOOL-0690. A mod layer's real apply-each writes its chunks at once (2026-12-01, extends TOOL-0686)

Rule: On a mod layer, a real `batch apply-each` (which `just run finish --apply` runs) judges every file against the state before any write and writes none if one fails. It writes the files that share no record key, string or table key with another in one go, then applies the rest one by one, in order, each after the state is loaded again (`tools/mods/batch.py#partition`). A cell batch always runs alone. The full check set still runs after.

Why: Each file that wrote loaded the layer again, one generator run per chunk. Re-applying Mainland's 118 people chunks took 701 s; now 28 s, with the same names table.

Rejected: judging only the files' changed items for overlap, which misses a no-op that a write would turn; merging cell batches, whose rows are judged among each other.

## TOOL-0691. A cell answer owns its note and its words (2026-12-01, plan/261126-1044/C15, extends TOOL-0689)

Rule: `cells` apply fails an entry whose note still starts "prewritten:", and an English answer whose note starts neither "kept:" nor "held:". It fails an answer keeping, past its first part, a word of its English that the chain's parts always drop, unless hunspell's es_ES knows it (`tools/mods/cells.py#english_left`). A prewrite note calls a first part it leaves English a name only if the brief keeps it.

Why: The C15 pilot's untouched drafts passed the dry run, each English draft becoming a kept row; "Robed Warden, Lower Deck" passed half English; the notes told writers to keep ships DEC-0674 translates.

Rejected: judging the first part, where kept names stand ("TEM General Symmachus"); a fixed list of cell words, which the rows already hold; checking words Spanish shares ("General").

## TOOL-0692. A cell batch's chain reads its table keys once (2026-12-01, extends TOOL-0690)

Rule: A cell batch's chain reads the masters' and the mod's cell names once (`tools/tree/cell_names.py#Keys`). Each chunk is still judged alone, against the rows the one before wrote.

Why: On the C15 pilot's 16 chunks, judging took 9.3 s, mostly reading those names twice per chunk; now 0.8 s, with the same output and the same tables. The pilot's 587 s check set ran cold because a tools change went in just before it. Warm, the check set after a cell-only apply took 53 s, about its 55 s floor.

Rejected: judging all cell chunks as one set. A chunk now costs 0.05 s, and one set would read the "past the first part" counts (`english_left`) from other rows than one by one.

## TOOL-0693. A mod layer's name exception takes a plain reason (2026-12-01, plan/261126-1044/C15, amends TOOL-0651)

Rule: A mod layer's own exception may excuse a name with a plain reason: one record (a `names` row is `names:<kind>:<English>`), one term, one direction. A reason that starts with a DEV id must name a live entry of that layer (`tools/terms/term_store.py#_term`). Core's names still take none, and no name excuse carries to a child.

Why: The owner's ruling of 2026-12-01. Mainland's slave "Hall" (Npc TR_m3_Hall) is a personal name, yet `lint` judged it against `hall.place`. Sense rules skip names, and narrowing needs a longer form, so nothing could excuse it. It is no departure from the English mod, so a DEV entry would be untrue.

Rejected: a DEV entry for the name, which would claim a departure the plugin does not make; a longer term narrowing `hall.place`, which needs a longer form.

## TOOL-0694. A run's cell chunks are judged against each other before any write (2026-12-01, plan/261126-1044/C15, extends TOOL-0690, TOOL-0692)

Rule: In `batch apply-each`, its dry run and a real one's judging before any write, each cell batch is judged against the rows the cell batches before it would leave, held in memory (`tools/mods/cells.py#judge`, `staged`). A real run writes no chunk if one fails; then it applies them one by one, in order, as before.

Why: RUN-A436's first real apply wrote chunks 000-054 and stopped at 055: a Sanctuary split ("Refugio", "Santuario") across chunks passed every chunk's dry run, each judged against the table alone. On the 89 applied rest chunks the dry run took 24.1-24.9 s, against 26.2-28.3 s before.

Rejected: judging all chunks as one set, which changes what `english_left` counts (TOOL-0692); writing and rolling back the table.

## TOOL-0695. A mod layer's name item carries the cell rows it relates to (2026-12-01, extends TOOL-0670, TOOL-0686)

Rule: With context, a mod layer's `batch extract` gives each name item `cell_rows` (`tools/mods/cells.py#CellRows`): the cells its records' keys open or lock, the cells sharing its rarest words, and where its records are placed, each with the name the chain's tables show, a kept row's English, or why none.

Why: In C14, keys, banners and notes had to follow their cells' Spanish names, and a scratch script added these rows by hand. On the places and Activators lists the rows match the script's on all 1,715 items; the step took 2.5 s of a 158 s places extract on a busy machine.

Rejected: loading the cell batch's chain (`load_chain`), which reads the masters and the mod again; `applied_names`' word index, whose relations differ from the script's.

## TOOL-0698. The game's own editor marker is a hidden mesh (2026-12-01, plan/261126-1044/C14, extends TOOL-0672)

Rule: `tools/mods/names.py#HIDDEN_MESHES` lists the base game's `editormarker.nif`, so an `unseen:` record of it may stand in a cell. The path counts whole: a mesh of that name in another folder is not listed.

Why: 74 Mainland activators (spawners, sound sources, triggers) use it. The file, the same bytes in Morrowind.bsa and loose, passes TOOL-0672's test: its root's extra data is "MRK" and its one shape is "Tri EditorMarker 0". Only OpenCS turns markers on (`references/openmw/apps/opencs/editor.cpp` calls `setShowMarkers`); the game never does.

Rejected: translating script-only names no player can hover; matching any mesh whose name starts with "editormarker", which no file proof covers.

## TOOL-0699. A workflow's dry run has three ends and its own log (2026-12-01, extends TOOL-0345)

Rule: In `.claude/workflows/translate-batches.js` a writer and a verifier wait for their dry run to exit before they answer, and log it beside their own chunk (`<chunk>.out-dry.log`, `<chunk>.verified-dry.log`). A verifier reports it `passed`, `failed` or `unfinished`; the totals list the failed and the unfinished apart.

Why: In RUN-A437 a verifier answered while its dry run still ran, and the boolean it had to give counted the chunk as failed; the file passes. Agents shared one scratchpad log, and one overwrote another's.

Rejected: rerunning an unfinished dry run in the workflow, which `just run finish` does anyway for every chunk.

## TOOL-0700. `just ctx` takes several records and reads a current build's report (2026-12-01, extends TOOL-0588, TOOL-0685)

Rule: `just ctx <type> <id> [<type> <id>]...` reads the layer once. On a mod layer it shows the last build's strings report while the records' record holds (`tools/mods/strings.py#current`), else a fresh run's, naming the remedy on stderr; the record now holds the report's digest too. The mod's records come by type (`tools/mods/source.py#read_kinds`), each held to its own pin fingerprint, the file to the pin's sha256.

Why: One Mainland line took 51-53 s of CPU: the source loaded twice, every fingerprint checked twice, about 24 s of collections. Now 4.8 s, ten records 4.9 s, or 21 s on a stale build; 69 records print the same.

Rejected: a new cache or index, which the build's record already is; remembering that a dump matched its pin.

## TOOL-0701. A check holds a large mod's world once or not at all (2026-12-01, extends TOOL-0700, TOOL-0683)

Rule: `tools/mods/source.py#batches` parses mapped lists in batches. A compiled pattern finds record boundaries in two-space JSON. Checks that skip references, path grid points and land pass `world=False`. Reading an omitted field raises. Other checks share identical world records through `held`. `tools/checks/mod_coverage.py#uncovered` resolves keys before comparing unshared records. Separate verification keeps builds current on check edits. The runner limits concurrent checks' total `weight` to half the machine's memory.

Why: Mainland's dump is 666 MB; eight checks at once each parsed it one to four times. A full tamriel-data set peaked at 39.3 GiB; now 11.0 GiB (one sampled run each), heaviest check 10.6 to 4.7 GiB. All 106 receipt rows and every log but the unit tests', not compared, were identical. No speed-up is claimed: loads differed.

Rejected: parsing Mainland in the loader (the build rewrites it mid-run); a parsed cache on disk; weights alone, which slow the set.

## TOOL-0702. `just run finish` records the tokens a run spent (2026-12-01, plan/261126-1044/C17, extends TOOL-0345)

Rule: `finish` writes tmp/runs/<name>.tokens.tsv from the stored workflow transcripts (`tools/runs/tokens.py`): per phase, chunk and model, the agents, turns, input, cache writes, cache reads and output, each class priced apart. It stores numbers only. Never add or compare a workflow's `totalTokens`.

Why: The C17 pilot weighs two chunk sizes by what they cost, and cache reads dominate, so a sum of classes hides the cost. On wf_a2f01659-37d the sums equal the hand count to the token.

Rejected: the workflow's own total, another measure; one price for all classes.

## TOOL-0703. A mod layer's dialogue batch is chosen by journal and topic (2026-12-01, plan/261126-1044/C17, extends TOOL-0660, TOOL-0668)

Rule: `batch extract`, `strings list`, `strings units` and `just run prepare` take a mod layer's `--journal` and `--topic`, repeatable, by English id (`tools/mods/quests.py#picks`); `units` and `prepare` take `--chunk`. Each record has a group (its selector) and a block (its journal or topic), two columns of the list TSV. A chunk cuts a group it cannot hold between blocks, such a block between records, never between a line and its literals (`tools/mods/batch.py#runs`).

Why: The C17 pilot's list came from a throwaway script, and its largest quest was one uncuttable group. The batch holds the very strings the hand list held.

Rejected: a plan file of units now: D8's can write the same two columns. Only filters, as prose_report has: 15 pilot lines reach their quest by result script alone.

## TOOL-0704. A mod layer's line carries its context, and the chunk its shared part (2026-12-01, plan/261126-1044/C17, extends TOOL-0327, TOOL-0548)

Rule: A mod layer's DialogueInfo item has a readable speaker, filters, script, clip, journal names, quest-name flag and the keys of its neighbours; a literal has its line's key (`tools/mods/line_context.py`). The chunk's `<chunk>.context.json` holds each named journal, speaker and line once. `links.english` names the topics the English links with their Spanish ids, by linkmap's own resolver (`tools/links/linkmap.py#EnglishLinks`). A draft's audience reads its placed plugin (`tools/build/errata.py#mod_plugins`); a mod layer's audience leaves out the builds that do not say the line.

Why: Writers ran `just ctx` per line, and cache reads by turn dominate a run's cost (TOOL-0702). No draft item had an audience: the built plugin lacks every line still to translate.

Rejected: neighbours and journals in full in each item; the raw record, the largest field; a resolver of the batch's own. A core item and its sidecar keep their shape.

## TOOL-0705. A dispute names one item of its chunk (2026-12-01, extends TOOL-0345, TOOL-0429)

Rule: The verifier's dispute carries the item's `field`, its `topic` and a literal's `english`; `finish` matches it to that item (`tools/runs/run_loop.py#disputed_items`). A dispute with an id alone is about the item whose writer's text it quotes, or every item of the id when it quotes none. A disputed label decided another way still sets its line's verdict aside: the verdict judged the labels too.

Why: A mod layer's literals share their line's id, and an INFO id can sit in two topics. A disputed "Yes." dropped its line's verdict and hid the line's own `keep:` note.

Rejected: Literals ignored outright, which lets a verdict stand on a label it never judged; the new fields alone, since a stored journal has none.

## TOOL-0706. A run's verdicts on a mod layer wait for its build (2026-12-01, extends TOOL-0429)

Rule: `player_sex_review run` on a mod layer rebuilds its stale records first (`tools/voice/rebuild.py#rebuild`) and hashes each line as built, as it hashes core's after apply. A line the build gives another text than the run's takes no verdict and is named. The dry run rebuilds nothing, so its counts are an estimate.

Why: The apply writes the store. The build still held the English Choice labels, so the hash of a line with a menu was stale at the next build, and the scan asked for its verdict again. The check set rebuilds the layer anyway, so the rebuild is not extra work.

Rejected: laying the run's literals over the old script: a literal of an older Spanish, a twin or a partner's reads otherwise; a generator run whose build is thrown away.

## TOOL-0747. Every player-sex verdict and scan reads a current mod build (2026-12-09, extends TOOL-0706)

Rule: `player_sex_review` (every command but a dry run) and `player_sex_scan` first rebuild a mod layer's stale records (`tools/checks/player_sex_review.py#current_build`), so a row is hashed on the text the scan compares. The staleness test takes no lock; a current build costs no rebuild.

Why: A one-off verdict hashed the line of the last build. After an edit to the store, it recorded the old text's hash, and the scan, on the next build, asked again. Agents had to run `just build <layer>` before each verdict.

Rejected: hashing the store's text, which would copy the build's work and miss what it changes in a line. Refusing a stale build, which keeps the manual step. The hash basis is unchanged, so no row needs rewriting.

## TOOL-0707. A verdict on a script literal is its line's (2026-12-01, extends TOOL-0429, TOOL-0705)

Rule: `tools/runs/run_loop.py#verdict_lines` counts the verdicts of a mod layer's `:literal` items for their line. A twin verdict on one item beats a none on another; two different twin verdicts set the line aside, as two items of core's do. A run that edits a line through its labels alone lists the line, with no text edit. The workflow asks for one verdict on every item of a line.

Why: A label's verdict was dropped, so "Estoy listo." as a button was lost under its text's none. A label's edit also staled its line's row with no verdict to replace it.

Rejected: setting a line aside when a text's none meets a label's twin: a twin verdict only makes a candidate, and a none on one item says nothing of the other.

## TOOL-0708. A noted dispute quotes the writer's text (2026-12-01, extends TOOL-0705)

Rule: A dispute `finish` reads from a note (`tools/runs/run_loop.py#noted_disputes`) carries the writer's text from the `.out.json` as its `es_writer`, so its line's verdict stands while the decided text is that one. A verifier who corrected such an item writes `judged` in its verdict. With neither, the verdict is set aside.

Why: A noted dispute had no `es_writer`, so its verdict never matched and every such line went unreviewed.

Rejected: taking the verified file's text as the judged one: the dispute review patches that file, so a text nobody judged would pass.

## TOOL-0709. A blocked chunk shows every failure of its dry run (2026-12-01, extends TOOL-0345)

Rule: `finish` prints each `FAIL` line of a blocked chunk's dry run and its closing count, one per line, without the diffs. A dry run that names no failure crashed, and all it printed is shown (`tools/runs/run_loop.py#failures`).

Why: Only the last three lines were shown. A mod chunk with nine failures named two, so each fix needed another dry run to see the rest.

Rejected: the whole output: a batch's diffs bury the failures.

## TOOL-0710. A mod layer's apply fails a link its Spanish drops (2026-12-01, extends TOOL-0325, TOOL-0704)

Rule: A mod layer's `batch apply` and its dry run judge each spoken line by `linkmap check`'s rule 5, in its words (`tools/links/linkmap.py#EnglishLinks.not_carried`), against the rows the batch leaves. A topic with no Spanish id yet can be neither linked nor declared, so it is not owed.

Why: A line new in the mod has no row to break, so a batch that lost its English link passed, and `linkmap` said so only after apply. On tamriel-rebuilt the English side costs about 3.5 s of CPU once per process, beside 20 s of loading; over the 5055 spoken lines of pfp, entertainers, firemoth and masterindex it finds 0, as their checks do.

Rejected: reading the chunk's `links.english`, which goes stale as topics are named; a warning, which no one must answer.

## TOOL-0711. A mod layer's apply reads its typography keep rows (2026-12-01, extends TOOL-0464)

Rule: A mod layer's `batch apply` and its dry run drop each `typography` finding a row of the layer's own `typography-keep` excuses, through the check's filter (`tools/checks/typography.py#unkept`, `#keep_rows`). The rows are read with the layer's state, once per load.

Why: The apply ran the rules alone, so a line kept as written in-world tongue (DEC-0012), such as Tamriel Rebuilt's Ta'agra questions, failed its batch while the layer's `typography` check passed it by its row. One filter keeps both judgments the same.

Rejected: a copy of the keep match inside the batch, which would drift from the check; ancestors' rows, which the check does not read either.

## TOOL-0712. A draft's declared row waits for its topic's answers (2026-12-01, extends TOOL-0652)

Rule: When a layer of a mod layer's ancestry is a draft, `linkmap check` counts a declared row in use if the game with each draft's placed plugin (`tools/links/linkmap.py#draft_files`), every line still without Spanish in its place, makes it: a link is then reachable (`Tree.links`). Undeclared links read the built game.

Why: A draft build refuses each line still without Spanish, so a topic whose answers all wait for theirs has no response. After RUN-A439, 39 links on tamriel-rebuilt, and 21 on its factions layer, read as unreachable, and the owner's 7 `bebida` accidents as stale, though both were written against the placed lines (the accident kind went with TOOL-0809). Every other count stayed the same on every layer.

Rejected: reading the whole check from the placed game, which raised tamriel-rebuilt's undeclared from 188 to 1998: links in lines no batch has yet reached.

## TOOL-0713. A word "journal" in quoted text names no journal (2026-12-01, plan/261126-1044/C17, extends TOOL-0703)

Rule: `tools/mods/quests.py#script_journals` reads a script's journal commands and tests outside its quoted text: a Choice or MessageBox label that says "journal" names none.

Why: `Choice "[Hand over the journal.]"` named a journal `.]`, and `"A journal." 3` one named `.`. Seven Tamriel Rebuilt lines named such journals, and joining quests by the journals a line names fused 60 unrelated quests into one group through `.`.

Rejected: dropping names the mod does not define, alone: it hides the misread instead of fixing it, and a line's context would still show a journal `.]`.

## TOOL-0714. A mod layer's dialogue has a unit plan (2026-12-01, plan/261126-1044/D8, extends TOOL-0703)

Rule: `tools/mods/units.py#plan` gives every spoken line and journal entry of a mod one unit and block. The mod's journals that one line names join a quest group; a vanilla journal joins nothing. A line naming journals goes once, to its first; a journal-less one to the first signal naming one group, in `SIGNALS` order. Speaker alone ties nothing (owner); a global counts only if nothing but quest material sets it. The rest go to topic units. `strings list`, `strings units` and `run prepare` take `--unit` and `--part`, writing `group` and `block` as `--journal` does.

Why: `--journal` reached no journal-less line, and placed a shared one by the command line's order.

Rejected: the speaker's quest for speaker-only lines (owner: 5 of 8 sampled were not the quest's); copying a shared line into each quest; joining on vanilla journals, which fused every quest.

## TOOL-0715. A mod layer's unit plan proves its coverage (2026-12-01, plan/261126-1044/D8, extends TOOL-0714)

Rule: `tools/mods/units.py#partition` puts every visible string of the plan's records, keyed by pin key, field and English, in one part: planned (needs our Spanish), done (own), core, or refused with its reason. `strings plan` writes it to `tmp/<layer>/unit-plan.tsv`, and the units that wait for topic ids to `unit-plan.waiting.tsv`; `--check` fails on a string in no part or outside the mod. `strings units` by unit refuses a fault and a unit with a topic that has no Spanish id (owner), then proves each selected row in one chunk; `run prepare` proves the same on the chunks it got.

Why: D8 asks to prove that extraction covers each selected string once, shared quest lines too.

Rejected: a precommit check: the source load alone takes 20 s, and `mod-coverage` remains the release gate.

## TOOL-0716. A run by the unit plan proves its units finished (2026-12-01, plan/261126-1044/D8, extends TOOL-0715)

Rule: `just run prepare --unit` or `--part` records the run's units, and whether it took every chunk of them, in its `run` block. `finish --apply` then runs `strings plan --finished` on them after the check set, reading its build (`tools/runs/run_loop.py#finished`), and prints each unit's parts and those still to translate. It fails a run that took every chunk if one of its units still has a string that needs our Spanish; a run of some chunks only names what remains.

Why: D8 asks to prove that apply covers each selected string; a lost item or an apply that skipped one left no trace before the next extract.

Rejected: writing finished units to a file: the plan is recomputed from the store, which already says which units are finished.

## TOOL-0717. A mod layer's new topic ids run as batches (2026-12-01, plan/261126-1044/C17, extends TOOL-0686)

Rule: `strings list --topics-unnamed` lists the topics a mod layer's English mod adds with no Spanish id in any topics.tsv of its chain; `--topic-order <tsv>` keeps a file's topics, in its order. `batch extract` gives each a `topics` item: its answers, its whole-word and prefix linking lines by linkmap's speaker test, its AddTopics, each capped with the rest in the sidecar, what the chain already calls it and its near namesakes (`tools/mods/topic_ids.py`). Apply writes its topics.tsv row; the dry run fails a broken house form, two ids that fold alike and a new `Maps.own_problems` finding, and runs no generator.

Why: C17's 1,580 topic ids gate the dialogue pass; nothing extracted or judged them.

Rejected: names rows, which name objects, not topics; hand-built chunks (no dry run); counting the Spanish lines an id would paint, since the owner ruled on 2026-12-01 that a mod layer's topics link only by markup.

## TOOL-0718. A mod layer's dialogue dry run tells a link to a topic with no id (2026-12-01, plan/261126-1044/C17, extends TOOL-0710)

Rule: A mod layer's `batch apply` and its dry run print, as a `batch: note` line, each topic with no Spanish id yet that a written line's English links as a whole word (`tools/links/linkmap.py#EnglishLinks.unnamed`). It fails nothing.

Why: TOOL-0710 owes no link to such a topic, so a line written now passes, then fails `linkmap` once the topic is named. The note lets the writer word the line so the id can be carried later, and the run name the topic first.

Rejected: failing the line, which no answer can clear until the topic is named; leaving it to the chunk's `links.english`, which goes stale as topics are named.

## TOOL-0719. `run prepare` refuses a dialogue selection that needs an unnamed topic (2026-12-01, plan/261126-1044/C17, extends TOOL-0703)

Rule: `strings units`, which `just run prepare` runs, refuses a selection by `--journal` or `--topic` whose records need a topic with no Spanish id yet: a line of it, a line whose English links it as a whole word for its speaker, or an AddTopic of it (`tools/mods/topic_ids.py#needed`). It names each topic and one record that needs it.

Why: The owner's ruling of 2026-12-01: a quest group's lines wait until every topic they need has an id. A line of an unnamed topic is refused by the build and silently left out of the chunks; one that links it fails `linkmap` once the topic is named.

Rejected: extracting the rest of the group, which splits a quest across runs; a warning, which no one must answer.

## TOOL-0721. A mod layer's `.mrk` is derived from its own topics (2026-12-01, extends TOOL-0635)

Rule: The pack writes `<overlay stem>.mrk` beside the plugin (`tools/links/markup.py#write`): a row for each Topic row of the layer's own `topics.tsv`, keyed by its Spanish id, and by its English id when only the case differs, with the keyword `~<Spanish id>~`. A layer declaring `[mod] plain_links = true` writes none (`tools/layout.py#Layer.markup`). The `.mrk` is a companion (`tools/build/companions.py#SUFFIXES`), and the release stops on a missing one while the layer has rows. The link tools read the ancestry's rows, the first key winning (`markup.keywords`), as the engine does.

Why: The engine looks a keyword up by the id as its store spells it, the first plugin's (DEC-0720). Derived rows cannot miss a topic the owner names. A text holding the keyword would link it, and `linkmap` fails such a link as undeclared.

Rejected: a hand-kept table (a second list of the layer's topics).

## TOOL-0722. The link tools seed a markup topic by its `.mrk` keyword (2026-12-01, extends TOOL-0721)

Rule: `protect.build_trie`, `topic_graph.Side` and `linkmap` seed each topic by its `.mrk` keyword when it has one (`markup.keywords`), as the engine seeds `KeywordSearch`, so a markup topic links and teaches only through `@form#`. `linkmap` fails a link row on such a topic that no marker carries as unreachable, and a marker no link row declares as undeclared. The link oracle loads each built `.mrk` through the engine's own `Translation::Storage` (`tools/links/link_oracle.cpp`) and stops when a layer with rows has none.

Why: A copy that matched the id would pass a line that lost its marker. Loading the engine's reader proves the keys match its case-sensitive lookup.

Rejected: dropping markup topics from the trie (a marker would then name no topic to the copy).

## TOOL-0723. A mod layer ships its own phrase forms; a markup topic's marker may sit in a journal (2026-12-01, extends TOOL-0635)

Rule: The pack writes a mod layer's own `phrase-forms.tsv` rows to `<overlay stem>.top` (`tools/links/phrase_forms.py#write_own`). `phrase-forms` lets a marker of a markup topic (DEC-0720) sit in any line the engine parses, a journal entry's included, with no `not-twin`, and needs a row only for a form other than the id in some A to Z case. Voice lines, scripts, a result script's MessageBox or Choice and books stay `misplaced`.

Why: The engine reads `.top` rows only from files beside a loaded plugin, and the journal parses markers as dialogue does (`apps/openmw/mwgui/journalviewmodel.cpp`). A message box shows them raw (tested in OpenMW 0.51).

Rejected: putting the layer's rows in core's `.top` (core would ship rows for topics it lacks).

## TOOL-0724. A mod layer's batch names its markup links and checks their markers (2026-12-01, extends TOOL-0710)

Rule: A spoken item's `links` gains `markup`: each `link` topic or Spanish id the English links that a mod layer defines, with the forms a marker may write (`tools/mods/batch.py#add_markup`). Apply fails a marker outside a spoken line or a journal entry, and one naming no markup topic outside a female twin (`marker_problems`); `linkmap`'s rewrite check fails a declared markup link with no marker and a marker no row declares.

Why: The writer must know which links take a marker before writing; the apply must catch the line that loses one, as `linkmap` would after it.

Rejected: writing markers in a later pass (the batch's link rows would be unreachable until then).

## TOOL-0725. A mod layer's `.mrk` also keys its topics still without a Spanish id (2026-12-02, extends TOOL-0721)

Rule: `markup.rows` adds a row for each live Topic of the layer's pinned English mod that no `topics.tsv` of its ancestry names and no ancestor's English mod defines (`tools/links/markup.py#unnamed`), keyed by its English id, with the keyword `~<English id>~`. The pack, the link tools and the release stop without the English mod.

Why: DEC-0720 makes every topic a mod layer defines link only by markup. Rows from `topics.tsv` alone left a topic with no row, such as "shalk", matching plainly. The engine looks a keyword up by whatever id the store holds (`Translation::Storage::topicKeyword`), and the topic list shows the id itself (`apps/openmw/mwgui/dialogue.cpp`), so an English key works and lists the topic as before.

Rejected: waiting for every topic's row (the gap reopens with each new topic); dropping unnamed topics from the seeds (a marker would name nothing).

## TOOL-0726. A topic id's case check looks past a leading English article (2026-12-02, extends TOOL-0717)

Rule: `tools/mods/topic_ids.py#form_problems` judges whether an English id is lower case by its first word after a leading lower-case "the", "a" or "an". On a lower-case English id it still refuses a Spanish capital, unless the Spanish starts with a word the English capitalizes past its first ("rogue Orlukh" -> "Orlukh renegados").

Why: The topics.tsv header drops the article, so its "t" forced "profesor" for "the Professor" and "espíritu de Neen" for "the Spirit of Neen", against DEC-0185's first capital and the owner's "Avenida" for "the Avenue". A proper name moved to the front keeps its capital.

Rejected: dropping the check (it holds "dreams of a flood" lower case); a list of proper names (the English capital marks one). The check cannot tell a race from a name, so "Dunmer loco" for "crazy half-naked Dunmer" passes.

## TOOL-0728. A check that reads a pack's files waits for every pack it loads, and keys the `.mrk` (2026-12-02, extends TOOL-0588)

Rule: `tools/checks/runner.py#PACK_READERS` holds the mod checks that read what a pack writes: the plugin files, or the `.mrk`, `.top` and `.cel` that `link-oracle` hands the engine. Each waits for the pack of every mod layer of its ancestry. `link-oracle`'s cache key holds each of those companion files by content (`tools/checks/link_oracle.py#companions`).

Why: In RUN-A441, TR_Factions' `link-oracle` waited only for the builds. It read the `.mrk` before the pack rewrote it: 1,635 false differences. The draft passed, and later runs reused that result, since the C++ driver reads the files out of the trace's sight.

Rejected: waiting for the own pack alone (it orders the ancestors' packs only while it runs too); hashing only what `loads` names (`markup.rows` reads the English mod).

## TOOL-0729. Every worktree copies a made video from one shared cache (2026-12-02, extends TOOL-0601)

Rule: `tools/layout.py#Tree.shared` is `tmp/shared` in the main checkout, the folder holding git's common dir. A video's encode output sits there named by `tools/video/build.py#video_key`: its record, its stems' digests and ffmpeg's nix store path. A build whose record misses copies a present entry, starting no ffmpeg, else encodes one. Stems and the Demucs environment live there too, named by the original and the Demucs pins. Entries are written by rename under a lock (`#fill`) and never changed. Nothing prunes the folder.

Why: A new worktree's first build re-encoded every video, for many minutes, from the same inputs the main checkout had already encoded.

Rejected: copying or symlinking the main checkout's `out/` (its videos may lag their inputs, and a symlink lets one tree's build rewrite another's); keying on the record alone (a new ffmpeg would pass).

## TOOL-0730. A topic one master ships twice folds by its DEV note (2026-12-02, extends TOOL-0488)

Rule: A `topics.tsv` Topic row with no Spanish id whose note reads `<DEV id>: <why>` takes the Spanish id of the row of its master and kind citing the same DEV id (`tools/links/topics.py#fold_targets`). The mod tools, linkmap and topic_collisions read it through `Registry.spanish`. `topics` fails such a fold with no target or two (`fold-target`); align and the over-claim count see the row as before.

Why: Morrowind ships "pilgrimage" and the typo "pligrimage" with one line, which core holds once as "peregrinaje" (DEV-CORE-6). Mainland adds a line to "pilgrimage", which waited for an id that no row could give.

Rejected: a second "pilgrimage -> peregrinaje" row (two rows on one Spanish record; align would re-pair it); a Mainland row (a mod row may not rename a parent's topic); matching by where the lines live (no declaration).

## TOOL-0731. A mod layer's journal entry carries its markup links; a quest name none (2026-12-02, extends TOOL-0724)

Rule: A journal entry's batch item (`tools/mods/batch.py#journal_entry`) gets `links`: the topics its English links (`linkmap.EnglishLinks.of_journal`, with no speaker filter) and their `markup`, but no rows, as no manifest row governs a journal. `marker_problems` fails a marker in a quest name, as `phrase-forms` already does.

Why: The owner, 2026-12-02: a mod layer's journal entry marks the first mention of a markup topic it means, as a spoken line does. `BaseEntry::ensureLoaded` parses an entry's markers; without one a markup topic never links from the journal, since its keyword is `~id~`. `visitQuestNames` shows a quest name raw.

Rejected: owing journal links through `linkmap` rows (a journal has no manifest, and nothing there teaches a topic).

## TOOL-0732. A real `apply-each` keeps no chunk's links, and a finish shows its progress (2026-12-02, extends TOOL-0690)

Rule: A mod layer's real `apply-each` keeps each judged chunk without its `links` (`tools/mods/batch.py#Session.apply`); `write_all` judges the written chunks' links again. `apply-each` and finish (`tools/runs/run_loop.py#step`) print timestamped `progress: ` stderr lines per chunk and step; `run_loop.py#run_command` shows a child's as they come. finish line-buffers its stdout.

Why: RUN-A444's apply of 226 Tamriel Rebuilt chunks reached 40 GB on a 32 GB machine and was killed, its log empty for 28 minutes. Over chunks 060-079 the kept links cost about 200 of the 265 MB each chunk added. The other 66 MB is no live Python object (tracemalloc).

Rejected: slicing runs by hand (works, but rereads the layer per slice); writing each chunk once judged (TOOL-0690 writes none if one fails); streaming all child stderr (a failure's would show twice).

## TOOL-0733. A mod layer's batch dry run holds a run's copies together and fails an unoffered marker (2026-12-02)

Rule: A mod layer's `apply-each` holds each file's copies against every file's and the layer's, by the `twins` groups and `twins-keep` rows (`tools/mods/copies.py`); journal texts group across journals (kind `journal`). It fails a marker whose topic neither the line's speaker nor its quest offers (`tools/links/reach.py`), unless the record's note names `@form#`.

Why: Wave w01 (RUN-A444) gave each chunk its own writer; a whole-wave review found copies worded apart and markers on other quests' topics by hand. On w01 before that review the checks find 59 groups and 78 markers, 53 of the 62 it removed. The dry run took 1043 s against 1088 s.

Rejected: a keep file for meant markers (a record note holds one record's reason); the engine's full filter walk (the misses were names and helpers); a layer gate on markers (w01's flags wait for the owner).

## TOOL-0734. `load-order` merges a topic once per writer sequence; finish reads only its chunks' journals (2026-12-02, extends TOOL-0617)

Rule: (1) When each trimmed file's dialogue reads alone (no INFO joins an earlier file's topic or follows a DELETED DIAL), the replay merges and compares each topic once per sequence of its writing files (`tools/checks/load_order.py#by_topic`); else each order whole. (2) finish parses only journals naming a chunk's stem (`tools/runs/run_loop.py#find_journals`), and warns only for those.

For flat records, `tools/checks/load_order.py#by_topic` overlays each
loaded file's entries in order. Trimming already limits them to the
keys in scope. Keep a deletion until every file has loaded so it hides
an earlier value. Sorting only the differences keeps the report in key
order without sorting every unchanged record for each order.

Why: (1) The factions errata replay reloaded every file after the mod's place in 3053 orders: about 8 minutes, now about 2 with identical output. (2) An old c14 run's garbled results warned on a c17 finish.

Rejected: sharing a sequence's merge with longer ones (9 GB peak); keeping each sequence's state; an index of journals by chunk.

## TOOL-0735. The batch copy gate groups by character and by sentence, and prints texts as stored (2026-12-04, extends TOOL-0733)

Rule: `tools/mods/copies.py` adds kind `character`, one English line under several speaker ids of one character (`characters`: the actor's name, unless more than `SHARED_NAME` records bear it), and kind `sentence`, one character's English sentence in lines whose English differs, buttons included. A line joins only when `sentence_pairs` pairs its sentences. A message shows each text as stored, markers included. The `twins` check never calls these kinds' keep rows stale.

Why: Most of w04b's 71 review fixes were one character's sentence drift. On w04b before that review the gate flags 29 of its 54 drift fixes, against 2 before. A fixer once copied a marker-less text the message showed.

Rejected: name alone (sixteen speaking ids are "Guard"); pairing unequal sentence counts (a guess); speakerless sentence groups (no character); failing a run for older drift.

## TOOL-0736. The batch copy gate holds a quote to whoever says it, and prints each literal as stored (2026-12-04, extends TOOL-0735)

Rule: In `tools/mods/copies.py`, a literal shaped as an attributed quote (`quote_body`: "Simine says, '...'") is no speaker's. Each quoted sentence joins the `sentence` group of every character who says it, unless it already reads as one of them. A message shows each member's own text, keyed by member and wording.

Why: w05a's MessageBoxes on one character's lines quoted another, and the gate held them to the wrong voice. On w05a before review it now flags 5 of the 7 MessageBox fixes (the other 2 differ in the English): 7 groups, all real, none on the final chunks. A record's several literals all showed its last one.

Rejected: the character the attribution names (a first name, not an actor's); every sayer at once (two voices may differ); every literal against every character (a button is no quote).

## TOOL-0737. A mod layer's blank script literal needs no Spanish (2026-12-05)

Rule: `tools/mods/generate.py#script_text` keeps a literal with no visible text (a Say line's `" "` subtitle) as it stands, as it keeps an empty one. It asks no Spanish for it, so it is no batch item.

Why: Run w06a (RUN-A454) left four Tamriel Rebuilt Greeting 1 lines and one script unbuilt. Each line's Say subtitle `" "` was a batch item, and apply refuses a blank Spanish, so it could never get one. The scan then found the run's four verdicts on those lines naming no line.

Rejected: a store entry `" "` to `" "` per record (apply refuses it, and each new line would need one); dropping blank strings from `tools/tree/literals.py#line_literals` (the checks that pair English and Spanish literals read it); failing the draft layer's check set on a stale row (a draft gates nothing, by plan D6 of docs/plans/20261023-pfp-replacement-layer.md).

## TOOL-0738. A donor line with no donor verdict falls back to its own player-sex row (2026-12-05, extends TOOL-0424)

Rule: In a mod layer's scan (`tools/checks/player_sex_scan.py#mod_scan`), a line that plays its donors' Spanish takes their verdict (`donor_verdict`) first, and its own row is then stale. When the donors give none, the line's own row judges it if that row's hash is current (`tools/checks/player_sex_review.py#Reviewed.find_current`); a row for another text is not used and stays stale.

Why: 30 Tamriel Rebuilt Voice lines (28 Hello, 2 Idle) have donors in Tamriel_Data, whose layer had no verdict table then. They stayed unreviewed, and the scan called their own rows stale. The hash covers the text the line plays, its donors' text, so the own row judges exactly what is said.

Rejected: waiting for a verdict table for tamriel-data (TD has one since; a donor row there for the hash wins over the own row); dropping the 30 rows (the lines would stay unreviewed for good).

## TOOL-0739. The batch copy gate holds one character's format twins, and a cast of four records (2026-12-08, extends TOOL-0735)

Rule: In `tools/mods/copies.py`, kind `character` also holds one character's lines whose English differs only in format across its speaker ids (`tools/checks/twin_drift.py#format_groups`). Only characters with several speaker ids are searched. `SHARED_NAME` is 4.

Why: The gate passed two w11a pairs of Nalvos Omayn's two records ("Tell you what, ..." against "Tell you what -- ..."). A replay of w11a's chunks now flags both. TR's largest cast of one person is four records (Antio Florane); its smallest role over that is five ("Guard Captain"). The gate builds in the same 1.6 to 1.8 s, and flags no committed line.

Rejected: name alone ("Guard"); one face per character (Nalvos's records have two heads, while guards share theirs); phrase drift inside a sentence, which no copy rule sees.

## TOOL-0740. A term may name the Spanish wordings its accepted forms hide (2026-12-08)

Rule: A term's `matching.wrong_spanish_forms` lists forms, each with a reason, that hold an accepted form as whole words and are still wrong ("la factor" holds "factor"). Where the term's English matches, one of them in the Spanish is a forward divergence (`tools/terms/glossary.py#analyze`). The store refuses one that hides no accepted form.

Why: TR's "Factor" is "factor" for a man and "factora" for a woman (Aetia Nemesia, Disela). The forward test passes "la factor", since it holds "factor". TR's lint took 19.9 s before and after; the term adds no divergence, with one sense rule for the verb "factor in".

Rejected: enforcing every `rejected` form (some reject only a capital, as "el Potentado", which correct text says); a reservation (it ties a Spanish form to an English one, and a woman Factor is "Factor" in English too); a forward form per article (every preposition and determiner would need one).

## TOOL-0741. The batch copy gate holds speakerless lines of one filter set across topics (2026-12-08, extends TOOL-0733)

Rule: In `tools/mods/copies.py`, kind `filter` holds lines with no speaker id whose filters are identical, slots aside (`voice_of`), and whose English is one text, across topics. A filter set counts only when it picks its speakers: a race, class, faction or cell, or a Local variable. Its keep row's who is the filter set as the message prints it.

Why: w10b's Khalaan ghosts said one line in Taunt Fail and Bribe Fail two ways (665521035490232500, 3063137242337918906), and the gate compares speakerless lines inside one topic only. A replay of w10b's chunks now flags them. The gate builds in the same 1.6 to 1.8 s.

Rejected: speaker filters alone (the conditions decide when a line plays); filterless lines across topics (anyone says them, so the topic is their context).

## TOOL-0744. A run's dry verdicts pass a female twin its apply makes (2026-12-09, extends TOOL-0706)

Rule: Before the apply, `player_sex_review run` passes an entry whose twin id `<id>F` names no line while its male line exists (`tools/checks/player_sex_review.py#run_plan`). It is the female half of a split the apply makes, which tests PcSex and so takes no row (`needs_no_row`). After the apply the rebuilt build must hold it.

Why: A mod layer emits a `split` row's halves only once the twin has text (`tools/mods/generate.py#Generator.own_split`). So ps-td-1-999's dry run found none of its 530 twins and refused the list. Core's twins exist before a run (`player_sex split`), so they never hit this.

Rejected: dropping the twins from `run finish`'s list (the after-apply step would no longer prove they were built); a verdict row per twin (the scan sorts a PcSex line as split and reads none).

## TOOL-0745. A build whose videos all hold starts no git (2026-12-09, extends TOOL-0729)

Rule: `tools/video/build.py#build` takes the shared cache or what finds it (`tools/layout.py#Tree.shared`) and asks for it only when a video is not kept. Finding it runs `git rev-parse`, so a build whose videos all hold starts no git.

Why: since TOOL-0729, every core `build` started git, which `tools/checks/cache.py#SPAWNS` does not allow for it, so the check cache never stored the build. Every `just check-quick` of every layer rebuilt core, about 50 s on a quiet machine, and the checks that wait for the build waited too.

Rejected: allowing git for `build` in SPAWNS with the shared root as a declared input (any later git call in the build would pass unseen).

## TOOL-0746. An apply deletes the descendants' `names` rows that now repeat its own (2026-12-09)

Rule: When `batch apply` writes a mod layer's `names` rows, it deletes each descendant's row of a written key that now repeats what gives it (`tools/mods/names.py#prune_below`), parents first. Each deletion prints a `names: pruned` line, which `just run finish` shows for the commit body. A row whose Spanish differs stays. `python3 -m tools.mods.generate prune` deletes a layer's own repeats on any key. Both use the build's test (`Names.repeats`).

Why: A TD apply of 755 names left 79 TR rows that repeated them. Each failed TR's build until someone checked the texts with a script and deleted the rows by hand. Every TD run that overlaps Mainland's names would do it again.

Rejected: a second duplicate test (the apply and the build could disagree); one rule per table (only `names` holds a child's row against an ancestor's value; `cell-names` refuses a key another layer holds whatever its value).

## TOOL-0748. A mod twin's batch item carries its male line's verdict (2026-12-09)

Rule: A mod layer's `batch extract` flags each female twin's item with its male line's twin verdict, `player-sex:verdict:<words> [<shape>] why: <note>`, as core's twins get it from `player_sex_scan --report` (`tools/mods/batch.py#add_verdicts`). The verdict is the layer's own row for the male line as built, else an ancestor's, each only for the line's current hash (`tools/checks/player_sex_scan.py#ModTables.current`). Extract names on stderr each twin whose male line has none.

Why: TR's split run had no verdicts on its items, so its prep added them with a one-off script (tmp/ps-tr/scripts/add_flags.py), which matched rows by id alone: no topic, plugin or hash.

Rejected: reading the scan's candidates (a split male line tests PcSex, so the scan files it as split, with no verdict).

## TOOL-0749. An own split's twin plays a feminine clip the parent publishes (2026-12-09, extends TOOL-0546)

Rule: The twin of a layer's `split` row plays its line's sound path plus F when a clip is there: a Spanish clip of the parent's or one of the layer's own (`tools/mods/generate.py#Generator.own_split`, `#Generator.published_twin`). On the parent's clip it says that clip's words (`Generator.voice`), as its male line says his clip's; under its own clip its text stays ours.

Why: 20 voiced Hello twins in TD and TR (on Hlo_KF101, tHlo_IM003 and others core voices in both halves) played the male clip, so a woman heard the masculine. `Generator.split` returns before its sound rule when it has no male record, which an own split never has. Donor splits already played the F clip (TOOL-0546).

Rejected: the male clip under our feminine subtitle (the audio contradicts the text).

## TOOL-0750. A twin's item that only copies its male line is prewritten (2026-12-09)

Rule: A mod layer's extract (`batch extract`, and `strings units` for `just run prepare`) answers a female twin's item with its male line's Spanish when the twin verdict changes nothing in it, by core's report rule (`tools/checks/player_sex_scan.py#report_rows`): a Choice label holding no piece of the verdict's words, unless the shape is "choice label"; the text, when it is (`tools/mods/batch.py#copy_only`). They go last, in chunks of their own with their `.out.json`; prepare lists those as `prewritten`, and translate-batches runs only their verifiers.

Why: TR's split run sent its twins' 930 Choice labels to Opus writers; 817 of them, and 16 texts, hold no verdict word.

Rejected: a regex list of gendered words (the verdict names what changes); dropping the items (the twin's literals must be ours, and verifiers read them); a skip flag in mixed chunks (the writer still reads them).

## TOOL-0751. Check output shows each count's change since HEAD (2026-12-09)

Rule: A check run prints each count that differs from its baseline with the change (`48 (+4 since HEAD)`), and under it the findings its logs name that are new or fixed, the first 20 of each (`tools/checks/since.py`). The baseline is the layer's newest receipt whose tree is HEAD's, else the nearest first-parent ancestor's, labelled `HEAD~n`. Lint findings are keyed by record, field and term, other logs by line; a line whose counts alone changed is no finding.

Why: After a names run, TD's lint rose from 44 to 48 and TR's from 0 to 5, and finding the new ones took digging through old receipts. The receipts already hold each check's counts and logs.

Rejected: a committed per-layer counts file (no finding keys, churn in every commit, and `just precommit` would rewrite the tree it checks).

## TOOL-0752. A check run reads a snapshot of the tree as it began (2026-12-09)

Rule: A run of a git checkout (`just check`, `just check-quick`) writes its tree (`tools/checks/runner.py#worktree_tree`) into a free worktree under the main checkout's `tmp/check-trees/` and runs there (`tools/checks/runner.py#run_in_snapshot`), under the checkout's build lock (TOOL-0863). `tmp`, `out` and `references` are links to the checkout's own, so builds, the cache and receipts are shared. The receipt names the checkout as its root, and its baseline (TOOL-0751) by its path in the checkout, never through a snapshot's link.

Each run holds its own slot by a file lock. The snapshot runner, jobs and loader inherit the descriptor. On reuse, git replaces changed files and cleans untracked and ignored files before the runner links the new checkout's folders. An unrecognized folder is left alone. Build records and check entries name the root itself as `.` (tools/build/inputs.py#relative). An absolute path would check a previous slot's directory listing, so a new module in the active slot could shadow an import without invalidating the result. The inputs of external tools in `tools/checks/cache.py#declared` also keep local paths relative. Switching slots preserves the path within the checkout and the tool still depends on the bytes there.

Why: A private snapshot per layer and checkout wrote a full tree for each first run. Most runs differ by only a few files. Before snapshots, any edit during a run failed it with "Inputs changed during checks"; one day cost two reruns of a 10-minute set. Now an edit neither fails the run nor enters it.

Rejected: checks reading blobs (every tool would change); rerunning affected checks (they would judge a mixed tree); a copy per run (slow; a cold cache).

## TOOL-0753. A mod layer's literal item carries the parent's literals of its English (2026-12-09)

Rule: A script literal's batch item lists in `twins` the parent's literals of the same English, as the `twins` check pairs them with the English masters (`tools/checks/twin_drift.py#parent_literal_pairs`), one per Spanish wording, the most common first, with `records` when more than one record shows it (`tools/mods/batch.py#literal_twins_of`).

Why: the `twins` check holds a mod literal to core's by its English, yet literal items had empty `twins`, so C19's writers could not see what core's buttons say.

Rejected: one twin per record (a button a hundred scripts show would fill the list with one wording).

## TOOL-0754. A script's text is in a mod chunk's sidecar once (2026-12-09)

Rule: A mod layer's Script literal item gives only the script's type and id in `context.source`; the script's whole English text is in the chunk's sidecar `<chunk>.context.json` under `scripts`, by id, once per chunk (`tools/mods/batch.py#script_shared`). The byte budget counts each script once per chunk (`packed`). translate-batches tells writers and verifiers where it is.

Why: each literal item carried its whole script, so TD's 1,346 literals took 87 chunks and 11.3 MB; a script with 30 literals was copied 30 times.

Rejected: a cut of the script around the literal (a writer needs the branches that lead to a MessageBox); a separate sidecar kind of file (the chunk already has one the workflow reads).

## TOOL-0755. A mod layer's chunks can be cut by English words (2026-12-09, extends TOOL-0660)

Rule: `strings units --words N`, and `just run prepare --words N`, cut a mod layer's chunks at N English words of their items' `en` in place of the byte budget, still at most `--chunk` items (`tools/mods/batch.py#packed`, `Budget`). No item is cut: one over N words is a chunk alone, and a run `runs` keeps together starts the next chunk.

Why: C20's books came in at 6 items a chunk and 150 kB, so a chunk held anything from a few hundred to 11,000 words; a writer's load is its words, and the brief asked for about 11,000.

Rejected: a word budget on top of the byte budget (a book's bytes double with its `meta.english` and term reasons, so bytes would bind first).

## TOOL-0756. A mod layer's book item carries its title (2026-12-09)

Rule: A Book text's batch item has `context.name`: the mod's English name and the Spanish the build shows for it, an own entry, a `names` row or core's, empty when none yet (`tools/mods/batch.py#book_name`).

Why: `context_of` drops every text field, the name among them, so C20's writers could not see a book's title, nor keep the text's heading in line with the Spanish name the player sees.

Rejected: keeping the name field in `context.source` (it would show the English alone).

## TOOL-0757. A mod layer's books of one English text are one batch item (2026-12-09, extends TOOL-0659)

Rule: A mod layer's extract gives a Book's text one item per English text, as it gives a shared name one item per name (TOOL-0659): the first record's item carries each other record of that English in `meta.copies`, and its title, Spanish and note in `context.copies` (`tools/mods/batch.py#add_copy`). Apply, and the dry run's copy gate, write its answer to every record listed (`expanded`); the extract proofs count each copy as held (`records_of`).

Why: TD has 1,365 book records whose English repeats 232 times (78k of its 777k words), TR 40 times; each was written apart, and nothing held their Spanish together.

Rejected: grouping by words (`twin_key`), which joins texts whose layout differs, so one Spanish could not serve both; a `names`-like item type (a book text has no table row; the store holds each record's text).

## TOOL-0758. A mod layer's books of one English text read one way (2026-12-09, extends TOOL-0733)

Rule: The `twins` check groups a mod layer's Book texts with its mod ancestors' by their English, spaces collapsed, and counts a group whose Spanish differs and that holds one of the layer's books (`tools/checks/twin_drift.py#book_groups`, `#mod_books`); it prints `twin-drift books`, which gates at 0. The batch copy gate holds the layer's own books so before apply (`tools/mods/copies.py`). A keep row of kind `book`, who `any`, accepts a group. A book item's `twins` add the chain's books that show its English in Spanish (`tools/mods/batch.py#add_book_twins`).

Why: the copy gate and the check held dialogue and literals only, so two TR-set books of one text could take two Spanish texts; TD repeats 232 texts and TR 40, and 18 of TR's repeat TD's. Today's builds have no such group.

Rejected: a parallel check and keep file (the twins machinery already keys groups by English and excuses them by kind).

## TOOL-0759. A mod layer's run can take a list of records (2026-12-09)

Rule: `strings list` and `units --ids FILE`, and `just run prepare --ids FILE`, keep only the records the file lists, one `id` or `Type:id` a line, folded as the engine folds ids, on top of the other selectors (`tools/mods/strings.py#read_ids`). An empty list is refused.

Why: a held run (C19, C20) could not be re-run on a hand-picked set, such as the books a review sent back.

Rejected: an `--id` flag per record (hundreds on one command line).

## TOOL-0760. The tree a run hashes keeps git's racy-entry rule (2026-12-09, extends TOOL-0752)

Rule: `worktree_tree` stages the working tree in a copy of the index that keeps the index's mtime (`tools/checks/runner.py#worktree_tree`), so git still compares content for an entry no older than its index.

Why: a copy with a fresh mtime made git trust stat data for a same-size edit made in the second the index was written; `git add -u` kept the old blob, and the snapshot and receipt named a tree without the edit. `SnapshotTests` failed once on it under load.

Rejected: hashing every tracked file (reads the whole tree each run); `update-index --really-refresh` (it still trusts matching stat data).

## TOOL-0761. Command-line batch dry runs take one of a few slots (2026-12-09)

Rule: a command-line `batch apply --dry-run` first takes one of `TES3ES_DRY_RUN_SLOTS` (else `tools/edit/slots.py#DEFAULT`) flock slots in the main checkout's `tmp/locks/`, shared by every worktree, and holds it until it exits; the rest wait, saying so once (`tools/edit/slots.py#held`). A real apply and `apply-each`, which `just run finish` runs, take none.

Why: two workflows' verifiers ran 16 dry runs at once; each loads a whole mod layer, and under that contention one took 5 to 18 minutes and all of them about 4 GB.

Rejected: a server holding the layer warm (a long-lived process to keep current); dropping the verifiers' dry run (finish repeats it, but the verifier loses its early feedback); a lock in finish (it must never wait behind verifiers).

## TOOL-0763. `player_sex unsplit` undoes a mod layer's own splits (2026-12-09)

Rule: on a mod layer, `player_sex unsplit` deletes the `split` row of each line it names from the layer's `overrides.tsv` and the twin's record from its store, refusing the whole list when an id names no such row (`tools/checks/player_sex.py#mod_unsplit_rows`); the next build emits the line whole. An id given twice counts once, and `just run finish` lists a line once however many of its items say "unsplit:".

Why: `just run finish` printed `player_sex unsplit` as a mod run's next step, and it refused every mod layer.

Rejected: printing hand steps for a mod run (each run would redo them by hand); undoing a line the parent or its donors split (it has no row; it needs an `unsplit` row and a DEV entry, a decision).

## TOOL-0764. The speaker test reads the game's NPCs, creatures and cells (2026-12-09)

Rule: `tools/links/topic_collisions.py#compatible` applies `Filter::testActor` to the game's records (`#Actors`): a creature's id matches only itself, whatever the NPC filters say; a named NPC must pass the other side's race, class, faction, rank and sex filters; with no speaker on either side, some NPC must pass both. A script or result that can RaiseRank an NPC, itself or through a script StartScript runs on it, lifts its rank past every filter. Core's game is the masters under its plugins (`tools/links/linkmap.py#load_tree`). Each side compares cells in its own language, the English side by the English line's own cell (`tools/links/topic_graph.py#english_who`). `tools/links/topic_collisions.py#calls` checks for a command before looking for targets. Both searches use the same command patterns so a new command cannot slip past the first search.

Why: empty filters read as "any", so TD's Ja-Natta "work" responses linked "trabajo" in about 1600 Mainland lines, and a creature or cell-gated response linked lines no speaker of it says.

Rejected: the record's rank alone (ajiraScript RaiseRanks); the plugins' scripts alone (they omit unchanged ones).

## TOOL-0765. `linkmap prune` deletes the rows no game needs (2026-12-09)

Rule: a row is unreachable or stale only when no game that reads it needs it: no line of the layer's game makes it, and no game below reaches or uses it (`tools/links/linkmap.py#needless`, `#needed_below`). The games below are every mod whose pin can change dialogue or speakers (`#speaks`). A row on lines no modelled actor can say is unjudged (`#unjudged`, DEC-0743): never a finding, never deleted. The check (`#layer_findings`) and `python3 -m tools.links.linkmap prune --layer L [--log TSV]` (`#prunable`) share that rule; the check also keeps a line that lost a link another line still makes (`#text_fault`). A mod layer's check judges only its own rows; a drop naming no parent link row is stale in both.

Why: the speaker test left thousands of rows declaring links the engine never makes, and a child game can make a parent's link.

Rejected: reseeding (loses notes); a one-off script.

## TOOL-0766. A mod parent's carried twins count as its sex copies (2026-12-09, extends TOOL-0574)

Rule: a mod layer reads its mod parent's sex copies in the engine's order. The walk of a mod ancestor's built records turns each run of live INFOs sharing a prev_id around and relinks it (`tools/mods/renames.py#carried_in_place`), so `Maps.copies` finds a twin the parent's build carried before its moved line (`tools/mods/generate.py#Generator.carry`). `Maps.clip_partners` tests each line against the one before it in the merged order, whatever its prev_id (`tools/mods/renames.py#after`). A line whose donors include such a split takes both halves.

Why: TD writes each moved split line's twin first, with the line's prev_id; the copy test read that prev_id, so 27 Mainland Hello lines over core's and TD's split donors were refused as mixed.

Rejected: writing the twin after its line (the engine would leave it behind); judging copies by id alone (a twin is one by place and filters, DEC-0388).

## TOOL-0767. The split-topic speaker test reads a line's speaker cell (2026-12-09, extends TOOL-0646)

Rule: the DEC-0176 speaker test of a build and of a set's `load-order` (TOOL-0656) gives a line with a speaker cell only NPCs placed in a cell whose name starts with it, case aside, as OpenMW tests the player's cell; an unnamed exterior goes by its region's name (`tools/mods/split_topics.py#placements`). An NPC passes anywhere when placed nowhere, in a cell it cannot name, or when a script can move it or make it follow: its own, a script or result naming it beside a move, its own line's result, a `companion` local (`movers`). Read only for an NPC answering another id.

Why: Mainland line 1077127035848248 ("negocio", Narsis only) was paired with Dovor Oren in Mournhold, who answers Tribunal's "asuntos".

Rejected: a result of a line with no speaker moving all it passes (Morrowind's "j'saddha" AiTravel then frees every NPC).

## TOOL-0768. `just digest` fails an unnumbered entry token (2026-12-09, extends TOOL-0448)

Rule: `just digest` also counts `placeholders`: a `DEC-` or `TOOL-` token whose number is letters (four X for a number not yet given) in DECISIONS.md, TOOLING.md or DIGEST.md, outside history notes, each listed with its file and line (`tools/checks/digest_check.py#placeholders`). The heading template `NNNN` is none. The count gates at 0 with the others.

Why: a branch writes four X for the number until the orchestrator gives one; such a heading is no entry and such a cite names none, so `just digest`, which AGENTS.md asks for with each new entry, passed two of them. `just cites` already calls them malformed.

Rejected: leaving them to `just cites` alone (a branch that runs only `just digest` lands them); counting them as unknown cites (the heading would still pass).

## TOOL-0770. The variety rules pass the Tamriel layers' plain nouns and verbs (2026-12-10)

Rule: a variety rule skips a form whose neighbours show the neutral sense: bare "sed" and "id" before what only the noun takes (`tools/checks/variety.py#AMBIG_NOUN`), and each `variety-lexicon.tsv` row the exclusions its note names. `tests/test_variety.py#FalsePositiveTests` pairs each false positive with a peninsular use that still hits. A row with `archaic` as its replacement and no register fails to load.

Why: 49 of the 86 Tamriel Data and Mainland hits were such false positives ("Sed de sangre", a pestle, a scrip, a real negation); a report that never empties hides new hits. A dropped tab once made the "haber de" row silently stop being archaic.

Rejected: keep rows (TOOL-0505 keeps them for the archaic register).

## TOOL-0771. A row loses its protection only on what the records prove (2026-12-09, extends TOOL-0765)

Rule: `tools/links/topic_collisions.py#Actors.can_say`, which ends a row's unjudged protection, claims only a placed actor, at its record's rank, that passes every filter picking the speaker: Local (declared), the Not filters, the cells, and comparisons some value can meet (`#select_bars`). No NPC record proves no speaker. A row is in use when any window might show its link: a window searches only its actor's topics, so a longer topic hides a shorter one only when every NPC always answers it (`tools/links/topic_graph.py#Side.possible`); a substitution can add any topic its speaker answers. No one says a line a later INFO of its id replaces, or an earlier INFO to the same actors precedes. A child line that loses a parent row's link is the child check's finding.

Why: reviews found impossible filters proving speakers, and rows deleted for a rival the speaker cannot answer.

Rejected: ignoring such filters (it removes protection); all-topic overlaps.

## TOOL-0772. Typography skips web addresses; book twins drop carriage returns (2026-12-10, extends TOOL-0464, TOOL-0758)

Rule: the `typography` rules that read words, digits and punctuation blank each `http(s)://` address, up to a space, quote, tag or escaped break, less its closing punctuation (`tools/checks/typography.py#unlinked`); invisible characters, quotes and the rules paired with the English read it whole. The `twins` book groups compare the Spanish with every carriage return dropped (`tools/checks/twin_drift.py#book_groups`).

Why: `numbers` read the Nexus page id as an ungrouped number, so three mod layers kept a `Header` row; a "?" or point in an address would also break `marks`. OpenMW drops every "\r" in a book (`apps/openmw/mwgui/formatting.cpp#BookTextParser`), yet two books whose English differed only so had to share one Spanish line ending.

Rejected: a keep row per address; skipping addresses for every rule (an invisible character breaks a link); collapsing Spanish whitespace as the English is (a book renders "\n" and double spaces).

## TOOL-0773. A variety hit the record's English holds is not Spanish (2026-12-10, extends TOOL-0770)

Rule: `variety` drops a reported hit whose word, whole and in the same case, occurs in the record's English at least as often as in its Spanish; "tío" counts the English's "uncle" (`tools/checks/variety.py#untranslated`). The English comes from the aligned table on core, so `variety` now waits for `align`, and from the strings report on a mod layer; it is read only for the records with hits, and an id two INFOs share has none. Keep rows count as before; batch validation skips the same words.

Why: names and foreign text (Wheedle, Greidla, Chula, Mola) and "tío" for uncle were 35 Tamriel hits that no rule on the Spanish alone can tell apart; owner, 2026-12-10.

Rejected: keep rows for them (TOOL-0505); skipping on any occurrence in the English, which would hide a peninsular "Vale" beside the place "Vale"; a capitalised-word rule (it misses the names records).

## TOOL-0774. A mod's Lua catalogs join its pin, and the build checks the Spanish against them (2026-12-10, extends TOOL-0480)

Rule: a mod layer's pin lists in `[files]` each other English file the layer translates, by its data path and sha256 (`pin --with`). `tools/mods/source.py#located` checks them as it checks the plugin. The build first checks each `l10n/<Context>/es.yaml` against the pinned `en.yaml`: keys, their order, placeholders and argument names. A missing Spanish catalog or an unpinned one fails too, a draft included (`tools/mods/catalogs.py`). The release folder ships the catalogs loose, and `lint` pairs their keys with the mod's English.

Why: plan/261126-1044/D11. TR 26.11.19 changed only such files (F17), so a pin of the plugin alone would have missed it. A bad catalog makes OpenMW drop its whole context back to English.

Rejected: OpenMW's `l10n` check, whose English holds no mod context; copying the English into the layer.

## TOOL-0775. The TR set's folder warns in game on a wrong pin, partner or order (2026-12-10, extends TOOL-0774)

Rule: the head of a set outside the bundle's ships an OpenMW Lua menu script (`tools/mods/guard.py`). At the main menu it warns when a member's loaded English file differs from its pin by size or Adler-32 (a plugin's header record, any other file whole), when a member's English plugin loads without its Spanish one, and when two loaded Spanish plugins, one a member's, break the install's order (`tools/layout.py#Tree.installed`). The folder writes the pins from the pinned files; its block loads the `.omwscripts`. The text is the layer's own l10n context, English beside Spanish (`tools/mods/catalogs.py#own`).

Why: plan/261126-1044/Q1, Q7, Q8. TR 26.11.01's and 26.11.19's Mainland differ only in header text.

Rejected: a record value as marker, which the overlay restates; hashing whole plugins in Lua (Mainland is 245 MB).

## TOOL-0776. A set head's run builds its set's erratas; a rider may ride a mod layer outside the bundle (2026-12-10, extends TOOL-0647, TOOL-0620)

Rule: the head of a set outside the bundle's builds its members' erratas, and core's and the bundle's, which its `load-order` replays; those are rewritten only when they change (`tools/build/errata.py#errata_layers`). Its run judges them: `errata-base`, `audience` on core and each member with its mod ancestors, and its `script-compile` and `merge-order` on the set's errata build. An `in_parent` layer may sit on such a set's mod layer: it ships switched off in that folder, listed where the notes say `@OPTIONAL@` (`tools/mods/release.py#assemble`).

Why: plan/261126-1044/FU9, D13. Core's run saw the bundle's erratas alone, so a TR zip shipped none.

Rejected: TR erratas in core's run, which C5 keeps out; a Factions folder of its own.

## TOOL-0777. A key that meets the mod store's maps folds as the engine does (2026-12-10, extends TOOL-0640, TOOL-0642)

Rule: a tool that looks a topic or record id up in a map the mod store keys (tools/mods/renames.py#Maps, tools/mods/generate.py#mapped_states, a strings report) folds it with tools/tree/fold.py#engine_fold, never `str.lower`. `esm-reverts` folds every id, topic, cell and path that way, and `script-compile` a mod layer's keys, which equal danmw-inspect's. A join with align's keys, as core's `script-compile` sources, keeps their `str.lower` on both sides.

Why: plan/261126-1044/C25. `str.lower` turned "Torre de Ébano" into "torre de ébano", which missed the map's "torre de Ébano": 13 mapped renames read as esm-reverts drift and 9 TR lines as script-compile's "no English source".

Rejected: converting every `str.lower` call (TOOL-0642 holds a join whose two sides both lower).

## TOOL-0778. A mod layer's ratchet holds its own checks in its set's run (2026-12-10, extends TOOL-0087, TOOL-0771)

Rule: a run reads the ratchet file of its layer and of each mod layer of its set below it (`tools/checks/runner.py#ratchet_files`). A mod layer's file names its own checks bare, and the run reads them as `<layer>:<check>`; `just ratchet` rewrites every such file. A ratchet lifts no gate. `layers/tamriel-rebuilt/keep/ratchet.tsv` holds that draft layer's `linkmap` and `linkmap-learnable` counts.

Why: the owner approved TOOL-0771's link cleanup on 2026-12-10 and asked that the TR link counts only go down. A draft layer's checks gate nothing, so nothing stopped those counts from rising.

Rejected: rows that name the run's prefixed check (a file could then hold another layer's checks); one file at the set's head (`just check tamriel-rebuilt` would not read it).

## TOOL-0780. `voice-text` counts a bracketed description as a cry (2026-12-10, extends TOOL-0543)

Rule: a line made only of cry words and bracketed descriptions ("[Gruñe]", "¡Agh! [Tose]") is a written cry (`tools/checks/voice_text.py#is_cry`), so the lines on one sound path that all write cries may differ, and a voice run leaves them out.

Why: DEC-0572 made a bracket the second form of a cry after the cry test was written. Three Tamriel_Data clips that play "Growl!" and "Arrrgh." failed as two texts ("[Gruñe]", "¡Arrrgh!"), though no take is made of a cry and each copy follows its own English.

Rejected: a `voice-text-keep` row per clip (the owner's choice for a mismatch they hear, not a cry); one spelling per clip, which would subtitle a growl as words its English never wrote.

## TOOL-0781. `linkmap-learnable` passes an AddTopic dead in its English record too (2026-12-10, extends TOOL-0629)

Rule: `dead-addtopic` skips an AddTopic whose id no English topic has either, when the English record of the same line or script names that id too (`tools/links/linkmap.py#dead_in_english`). An id the Spanish writes that its English record lacks is still reported.

Why: plan/261126-1044/C25. Tamriel_Data's lines 1395378299184814 ("Kingdom o the Reach") and 3201410363316631076 ("local priests") grant topics that exist in no version of the game, so the English makes nothing learnable through them; the check allows no keep row, so each TR layer failed on the English mod's own slip.

Rejected: rewriting the AddTopic to a live id (a logic change the English does not make); a keep row, which the check refuses by design (DEC-0300).

## TOOL-0783. A `speaker-split` row splits a parent line by speaker sex in the mod layer (2026-12-10, extends TOOL-0485)

Rule: a `speaker-split` row of a mod layer's `overrides.tsv` names a parent line the mod does not write, pinned to the parent's record (`tools/mods/overrides.py#line_fingerprint`). The plugin writes that line under its id filtered Male, then a Female copy `<id>W` with the layer's own Spanish (`tools/mods/generate.py#Generator.speaker_splits`); load-order, mod-coverage and esm-reverts hold both (`generate.py#speaker_split_keys`). The copy's string names the parent's line as its `record`, no pin key; `tools/mods/strings.py#current` takes it only where its row, id and `twin_of` match.

Why: TR's female Apothecaries and Assassins reach core's "Soy apotecario" and "Soy asesino" (owner, 2026-12-10). No change kind could fix a parent line in the mod layer, and core must stay untouched.

Rejected: rewording core's lines; a keep row (the words are hers); the `F` suffix, which the Male line may need.

## TOOL-0779. Spell passes a name the English holds and en_US rejects (2026-12-10, extends TOOL-0773)

Rule: on a mod layer, `spell` and `spell-batch` drop a word es_ES rejects when the layer's strings report English holds it and en_US rejects it too: a name kept as the mod spells it (`tools/checks/spell.py#kept_names`). An English word left untranslated is one en_US knows, so it stands. Core, beside `align`, keeps its word-list rows. The cache key holds the en_US files. A plugin file name or web address is no word.

Why: plan/261126-1044/C25. 4,653 of the Tamriel layers' 7,383 unknown words were such names (Remyn, Gyron); a female twin has no English of its own, so the vocabulary is the layer's.

Rejected: about 4,600 word-list rows; a capitalized-word rule (passes "Guild", misses "devahr"); the record's own English.

## TOOL-0782. Spell passes a verb with attached pronouns whose accent is right (2026-12-10, extends TOOL-0779)

Rule: on every layer, `spell` and `spell-batch` pass a word es_ES rejects that is a verb form es_ES knows plus one or two pronouns in Spanish order, written with an accent exactly where the stress rules put one (`tools/checks/enclitic.py`). The plural -s drops before "nos" and "se", the vosotros -d before "os". A wrong accent reports as "accent" with the right form. Forms the module leaves out as uncertain, and diminutives, stay word-list rows.

Why: the owner approved it on 2026-12-10. hunspell attaches pronouns to only some verbs ("dámelo" passes, "vigilarla" fails), so 401 word-list rows held regular forms and the TR layers reported 727 more.

Rejected: more rows (DEC-0331); any known word plus pronouns ("dose", "Tirele"); a diminutive rule.

## TOOL-0784. `load-order` holds a cell to its English mod's name and passes a RefNum the mod doubles (2026-12-10, extends TOOL-0636)

Rule: a cell a mod layer's source writes must be live under the name the last English plugin gives it (DEC-0634): its English mod's, else the parent's (`tools/checks/load_order.py#world_problems`). A RefNum live in two cells passes when the English mod itself places it in each of them, a moved one where it lands.

Why: plan/261126-1044/C25. TR_Mainland names 23 exteriors Morrowind.esm leaves unnamed (Bal Foyen), and the engine takes the later name (`apps/openmw/mwworld/store.cpp#Store<ESM::Cell>::load`). It writes reference #241981 in two cells, so English has it in both. The overlay writes no cell or reference.

Rejected: keep rows for an English state no layer can change.

## TOOL-0785. `load-order` holds a set's lines to the English game's order (2026-12-10, extends TOOL-0491)

Rule: replayed after the layers it loads after, each mod layer's live lines hold the order the English game gives the lines its English mod writes last: the English masters, then the chain's English mods in load order, mapped to the parent's ids, one English topic at a time (`tools/checks/load_order.py#english_orders`).

Why: plan/261126-1044/C25. PfP moves vanilla greetings, and TD's lines placed after them follow, in English too. The old target, built on core alone, flagged `hello`, `hit` and `idle` on all three TR layers.

Rejected: each layer's target on its parent alone; keep rows.

## TOOL-0786. `twins` holds a copy left whole only to what the halves of a split share (2026-12-10, extends TOOL-0453)

Rule: when copies of one English line differ and some are split by speaker sex (DEC-0274) or player sex (DEC-0388) while others are not, the whole copy passes if it keeps every clause all the halves share, has at least their sentence count, and, where the halves share no clause, keeps the words they open and close with (`tools/checks/twin_drift.py#holds_shared`). Format frames keep a "%" variable as a word, so the faction-article rule reads them. The batch dry run (`tools/mods/copies.py`) reads the same rule.

Why: a whole copy must word its sex part neutrally (DEC-0077); the Tamriel layers reported dozens of such copies as drift.

Rejected: a keep row each; passing any whole copy (it hid real drift).

## TOOL-0787. `twins` reads an added line's English by its own topic (2026-12-10, extends TOOL-0453)

Rule: a line the parent lacks takes the English of its id in the English topic its Spanish topic renames, and only failing that the first line of that id (`tools/checks/twin_drift.py#english_of_added`). An id reused across topics takes no part in a sex split (`tools/checks/twin_drift.py#read_splits`).

Why: Tamriel Rebuilt reuses info ids across topics, so the id alone gave copies another topic's English and grouped unrelated lines.

Rejected: keying the English by id alone.

## TOOL-0796. A frame group reads each line's own text, not its id's (2026-12-10, extends TOOL-0787)

Rule: `tools/checks/twin_drift.py#collect` keeps the English of every frame line, and the stored Spanish of the first, under its group, its variant and its id (`Lines`), and `frame_groups` and `format_groups` read them from there, so an id reused across topics reads only its own topic's line.

Why: core reuses info ids across topics (4019180222525518104 in Ascenso and two join topics). Keyed by id alone, the last row read won: a format group counted another topic's English, so identical English in one topic was reported, and it showed that topic's Spanish. Tamriel_Data needed two keep rows for groups that were not drift.

Rejected: keep rows for the false groups (they hide the error and depend on row order); keying by (topic, id), which still mixes a speaker group's lines when one speaker says a reused id in two topics.

## TOOL-0792. The build keeps a BSA its note vouches for (2026-12-10)

Rule: `just bsa` packs again only when the note beside the archive (`tools/build/bsa.py#NOTE`) no longer holds: its digest of the packed files' working-tree bytes by path, the archive tool, `tools/build/bsa.py` and `tools/build/outputs.py`, or its digest of the archive. The packed folders are `tools/build/inputs.py#PACKED`, which the check cache declares as the build's inputs. A rebuild stages by hard link in a `mkdtemp` folder and removes it.

Why: the owner approved it on 2026-12-10. Every core build deleted, copied (179 MB, 6,498 files) and packed the stage. Interleaved at load 34–37, an unchanged `just build core` took 21.5–23.4 s before and 6.1–9.5 s after (3.2–4.6 s once no old stage is left to remove). A repacked archive is byte-identical.

Rejected: a `git ls-files -s` key (misses unstaged edits); file times (a replacement can keep its time); a fixed stage folder (the runner hashes it as a build output).

## TOOL-0790. A quick run reuses the unit tests' passing result under a declared key (2026-12-10, reverses part of TOOL-0688)

Rule: `just check-quick` (so `just precommit`) reuses the unit tests' last passing result while their key holds (`tools/checks/cache.py#unit_inputs`): every tracked file of tools/, tests/ and .claude/workflows, the justfile and flake, the real files a test reads on purpose, the link-oracle inputs, and the fingerprint, environment and programs every key holds. The receipt row names its source run. A failing run drops the entry; `just check` always runs the suite. Real tables the tests checked moved into `lint` and `characters`. Core's `linkmap` compares its manifest with `tools/links/linkmap.py#map_text`, the text a rename would write. Keeping that comparison in a unit test made a link edit run the whole suite.

Why: the owner's decision of 2026-12-10. The tests took about 49 s and ended last in most core runs; such a key matched in about 55% of warm runs.

Rejected: always running them (TOOL-0688), which proved every commit's tests afresh at about 45 s a run, though a release's full run proves them too; tracing them (their programs read out of sight); keying the live term store.

## TOOL-0788. The speaker tests key their answers on exactly what they read (2026-12-10, extends TOOL-0771)

Rule: `tools/links/topic_collisions.py#read_speaker` groups only present filters. `tools/links/topic_collisions.py#select_bars` reads names and tests comparisons in one pass. Speech and reachability share `tools/links/topic_collisions.py#sayer_key`. Missing filters count as empty. `tools/links/topic_graph.py#Side` tests one response per key for compatibility and reachability.

Every NPC always gets a plain response without actor filters. `tools/links/topic_graph.py#Openers` groups unconditional responses by speaker. Named openers shadow only that actor. Unnamed ones can cover named NPCs by class or other filters.

`tools/links/topic_collisions.py#compatible` rejects conflicting ids before lookup. Test both sides for a shared id. `tools/links/topic_collisions.py#Actors._passing_groups` groups NPCs by the fields `passes` reads. `witness` finds shared groups. `may_answer` checks remaining restrictions. `can_say` uses recorded rank and tests cells together unless NotId names a member.

Why: Identical speaker filters give identical answers. Matching NPCs can have different script locals.

Rejected: Merging INFOs loses replacements and player conditions. Caching pairs still scanned NPCs. Placement affects speech.

## TOOL-0789. A build dumps each mod's source before its chains start (2026-12-10, extends TOOL-0582)

Rule: an entry whose chains pack first dumps the source of each layer it builds, one at a time and only where the pinned dump is missing, then takes the start its chains share (`tools/mods/source.py#dump_each`); a dump whose source changed meanwhile is dropped: the check run (`tools/checks/runner.py#Rebuild.jobs`) and `just build` (`tools/build/outputs.py`, `started`). The voice tools' rebuild packs nothing, so its `mod-source` still dumps inside the chain (TOOL-0592). `mod-source` still reports a source it cannot dump.

Why: a cold worktree has no dump. `mod-source` wrote it after the start that both of a layer's chains share. The pack reads it through the markup, so its seal failed with "tmp/<mod>/source/<sha>.json changed during the chain" (`tests/test_check_rebuild.py#RecordedRebuildTests`, `tests/test_build_record.py#EntryTests`).

Rejected: sealing the pack with the records chain's traces (its record would hold the records chain's reads); a start per chain in `just build` (TOOL-0582 shares one on purpose).

## TOOL-0791. A mod source's checked records are kept by pin, dump and code (2026-12-10, extends TOOL-0594)

Rule: a load that checks a mod's records against its pin keeps them and the pin as marshal entries, whole and lean, in `tmp/<layer>/mod-source-cache/` (`tools/mods/source.py#kept_source`). An entry's name holds the sha256 of the pin's bytes, of the dump's bytes and of the code (this module and its folder's writer); a load still reads the pin and hashes the dump and plugin, and takes an entry only when all three keys and its body's digest match. A lean read keeps only the lean entry. `tools/checks/mod_source.py#problems` uses that read to verify the source and read the header. On a mismatch, `tools/checks/mod_source.py#diagnose` compares the candidate against the pin to name every changed record. No trace records the folder (`tools/mods/source_cache.py#is_cache`). A built list is read once per process while its file's status holds (`tools/mods/generate.py#record_list`).

Why: owner, 2026-12-10. About 38 checks per Tamriel_Data run each parsed TR's 666 MB dump and fingerprinted every record.

Rejected: one file per layer rewritten on a miss (a reader could see another key's records); a hand-bumped code version (an edit without a bump serves stale records).

## TOOL-0794. A layer's `linkmap` reads what each game below it wrote while its record holds (2026-12-10, extends TOOL-0765)

Rule: a speaking mod layer's `linkmap check` writes what its game makes of the rows to `tmp/<layer>/linkmap/below.json`, paths relative to the tree's root (`tools/links/linkmap.py#write_below`). A traced run seals its record from the trace, each input held from its first read (`tools/build/record.py#seal_check`); an untraced run removes it. A parent's check reads the file only while the record holds, else builds that game and says why on stderr (`linkmap.py#needed_below`). A `linkmap` job waits for those below its layer, and runs though one failed (`tools/checks/runner.py#linkmaps_below`, `#order_only`).

Why: owner's choice. Core rebuilt all 13 games. By hand: 17 s with fresh files, 354 s without; same output. In `just precommit`, 423 s before; 18 s after a `check-quick tamriel-data` run (TOOL-0797).

Rejected: the check cache's entry as key (no hand run has one); one start per seal (the loader reads before `align` rewrites).

## TOOL-0797. The aligned table names a Spanish source relative to the tree's root (2026-12-10, extends TOOL-0794)

Rule: `align` writes each `es_sources` path inside the tree relative to its root (`tools/tree/aligned.py#portable`); readers join it to the root of the tree they run in (`aligned.py#located`, `parse_aligned`, `tools/tree/notes.py#English.read`). `en_sources` keep the checkout's own `tmp/en` paths, the same in every run.

Why: owner, 2026-12-10. A check run aligns in its own copy of the tree (`tools/checks/runner.py#snapshot`), so each run wrote different table bytes, and no `below.json` a `check-quick tamriel-data` run sealed held in core's run: core's `linkmap` built TD's, TR's and TRF's games itself. In `just precommit` after such a run, it now reads all 13 files: 224 s before, 18 s after. Output is byte-identical.

Rejected: adding TD's, TR's and TRF's builds and `linkmap` jobs to core's run (owner's choice; heavier runs); resolving a relative path against the current directory (a run's directory is not its tree's root).

## TOOL-0793. `load-order` merges a topic's shared writer prefix once and scans references once (2026-12-10, extends TOOL-0734)

Rule: `tools/checks/load_order.py#topic_states` merges shared writer prefixes once per topic and branches with `Merge.copy`. An explicit stack avoids a closure cycle that would retain every state with collection off (TOOL-0405). `tools/mods/merge.py#holders` groups reference numbers by owner so each file checks only its own and its masters' indexes. `tools/checks/load_order.py#places` skips permutations when a required master has a unique name and falls in a later gap. The full order settles ties and duplicate names.

Why: Output and every topic state matched before and after on five layers. Interleaved, collector off: factions 108 and 114 s of CPU to 90 and 89 s; Mainland 66 to 62 and 64 s; peak memory up 0.4 to 2%. Topics have about three sequences each; cProfile overstated the gain.

Rejected: keeping every prefix's merge (memory, TOOL-0734); an index of each file's references kept for the whole run.

## TOOL-0795. Spell skips identifiers and script variables, and reads the cell table's English (2026-12-10, extends TOOL-0779)

Rule: `spell` and `spell-batch` skip a word with a digit or an underscore in it, taken whole ("T_Glob_Bank_All", "TR1709duplicate"), and a script's `^Variable` as a `%Placeholder` (`tools/checks/spell.py#tokens`). A mod layer's English vocabulary holds its own cell-names table's English names too (`english_vocabulary`), since the check reads the table's Spanish.

Why: the docstring already skipped "anything with a digit", but the tokenizer split there, so identifier parts ("Bank", "duplicate") and "^Name" were reported, and core kept 69 word-list rows for such parts ("Bound", "Chime"); the cell names the Spanish keeps ("Shubattu") needed 179 word-list rows on the TR layers.

Rejected: word-list rows for identifier parts (they would pass English words anywhere); skip-list rows for the records.

## TOOL-0798. A layer's `linkmap` stops in one line when a game below it has no build (2026-12-10, extends TOOL-0794)

Rule: When a game below the checked layer needs a missing or stale
build, `tools/links/linkmap.py#game_below` stops the check with exit 2
and names `just build-records <layer>`. A broken product keeps its own
error. When a run must regenerate bundled records,
`tools/checks/runner.py#Rebuild` warns at startup about stale sets
outside the run. Only the link check knows whether it needs those games.

`tools/voice/rebuild.py#main` refreshes the named layer and the layers
below it in its set, with their mod ancestors. A link check reads the
generated records, so recovery can skip packing plugins and running
another set's checks.

Why: owner, 2026-12-10. Core's run builds no Tamriel layer, so in a worktree that never built tamriel-rebuilt-factions, core's `linkmap` died in a traceback from `generate.read_placed`; it has done so since TOOL-0765.

Rejected: skipping the game (a row only it needs would show as stale, and `prune` would delete it); adding the Tamriel builds to core's run (owner's choice: every precommit would rebuild Tamriel Rebuilt).

## TOOL-0799. A below record holds a verified module to its stat before import (2026-12-10, extends TOOL-0794)

Rule: `seal_check` holds an imported file to the whole stat `tools/__init__.py` took before Python read it (`tools.LOADED`), not to a read time, when its bytes, read after that stat, compile to the running code and are still its bytes (`tools.VERIFIED`; `tools/build/record.py#imported_stats`). Only `tools/__init__.py#_ran_as_noted` checks so; other files keep the read-time rule.

Why: no trace stamps `tools/__init__.py`'s read, as it loads before any recorder; the seal held it from the trace's start less `RACY_NS`. A tree copy made within that margin failed every seal, and core's check rebuilt all 10 small games.

Rejected: the change time alone (a coarse clock hides a same-tick edit); the stat for every module (Python may run a stale byte code file after a same-second, same-size edit); a narrower margin (a guess at clocks); no change test for modules.

## TOOL-0801. Markup tooling for core: one marker rule, a resolution gate, displayed links (2026-12-11, extends TOOL-0641)

Rule: every layer's markers follow one rule: a marker sits in a spoken line or a journal entry and needs a `.top` row only for a form other than its topic's id in some A to Z case (`tools/links/phrase_forms.py#check`, `tools/edit/batch.py#marker_problems`, `tools/mods/batch.py#marker_problems`). `phrase-forms` also fails a marker that opens another topic in a supported load order, and a row that clashes with a loaded layer's (`resolution_problems`). `tools/links/displayed.py` reports each text's shown links per window topic set. Core's `.mrk` writer waits behind `tools/links/markup.py#TRANSLATION`, off.

Why: C1 of `docs/plans/impl/261210-2200-core-markup-links.md`; the later commits need these tools. Built plugins and check counts are unchanged.

Rejected: a new check for the gate (core's run builds no Tamriel layer); one view per speaker (enumerating NPCs is slow, and a topic set fixes the display).

## TOOL-0800. A unit test reads the real tree only through its declared key (2026-12-10, extends TOOL-0790)

Rule: a unit test runs a command that reads layer data on a fixture tree: in process under `layout.override`, or as a recipe in a copy of the checkout around it (`tests/fixture_layers.py#checkout`). A topic collision test passes its own registry. `tools/checks/cache.py#layer_files` names only the real files a test still reads.

Why: tests/test_consumers.py and tests/test_term_integration.py read the real keep files, term stores, tables, topic registry and English dumps, which the key missed, and the ctx recipe test aligned the real game into tmp/. A trace of each test showed it.

Rejected: adding those files to the key (any record or keep edit would rerun the suite); keeping the real protected lists in the key once no test read them.

## TOOL-0802. `choice-period` holds each Choice button to its English end (2026-12-11, extends DEC-0454)

Rule: `tools/checks/choice_period.py` reports a Choice label that ends in a period its English lacks, or in no mark where its English ends in a period. An ellipsis is no period; a doubled period is one. "Olvídalo." keeps its period whatever its English ends in, so one without it fails (DEC-0339). A translation layer pairs labels by `tools/checks/twin_drift.py#literal_pairs` with `call` "choice", which now also pairs a female twin through its male line's English. A mod layer reads its build's literals shown on a Choice line and on no other call of the same script. It gates at 0 on every layer.

Why: no check held DEC-0454, and about 500 core buttons had drifted from it; twin drift sees no error that every copy shares (Codex review, 2026-12-11).

Rejected: a twin drift count (it compares copies, not the English); a keep file (no button needs one yet).

## TOOL-0804. Text-keyed verdicts hash the shown text (2026-12-11)

Rule: a player-sex verdict's hash (`tools/checks/player_sex_review.py#review_hash`), a note's pin (`tools/tree/notes.py#pin`) and an audience keep row's Spanish (`tools/checks/audience.py#judge`) read a dialogue line as the game shows it (`tools/tree/markers.py#shown_as`): a marker shows as its name where the engine parses hypertext, and as its marks in a Voice subtitle or quest name. Audience groups builds by that text too. A changed word still stales them. The player-sex pair table stays on raw text, since a twin must follow its male line's markers.

Why: a verdict judges words, and a marker is not a word (PO2 of docs/plans/impl/261210-2200-core-markup-links.md). C3's markers staled about 10,000 rows whose words had not moved. A one-time migration rewrote only rows current for their raw text.

Rejected: refreshing the raw hashes in every marker commit (about 10,000 rows of churn each time, C3 to C7).

## TOOL-0806. Typography, speaker-sex keep rows and twins-keep variants read shown text (2026-12-11)

Rule: typography reads a mod layer's line as the window draws it (`tools/checks/typography.py#mod_texts`). A speaker-sex or twins keep row matches as written, or, for a line shown as hypertext, with its markers as names (`tools/tree/keeps.py#ShownKeeps`); a Voice subtitle, literal or book matches only as written. Rows alike once shown are refused.

Why: TOOL-0804's reasoning, for the guards it missed. C3 to C5's markers left four TR draft results whose words had not moved: "Lord Indoril @Nerevar#" read as a house rank, "@Templo#" staled a row holding TR's "@Necrom#", and two twins rows written with a TR marker stopped matching C3's shown groups.

Rejected: rewriting rows after each marker commit; showing every typography text (a book draws its marks); showing a twins group twice ("@@Hola##" shows as "@Hola#", then "Hola").

## TOOL-0808. Spell and typography read a quest name with its marks (2026-12-11)

Rule: `tools/checks/spell.py#record_texts` and `tools/checks/typography.py#mod_texts` read a dialogue line through `tools/tree/markers.py#shown_as`, with its kind and quest state. A quest name and a Voice subtitle keep their marks. The store keeps no quest state, so `mod_texts` asks the last build (`tools/mods/generate.py#quest_name_keys`), and only when a journal line holds a marker.

Why: the journal shows a quest name verbatim (`tools/tree/protect.py#links_text`). Both readers stripped the marks of every journal line, so a marker in a quest name read as clean words.

Rejected: a quest state in the strings report (every mod layer must rebuild before its gates read it); keying by INFO id alone (a topic may reuse one).

## TOOL-0809. The link tools model the keyword switch; the accident kind is gone (2026-12-11, extends TOOL-0722)

Rule: With `tools/links/markup.py#TRANSLATION` on, each layer keys live topics as `~id~`. Install removes obsolete plugin `.mrk` files. Link checks use the same rows. `tools/links/linkmap.py#mod_game` takes topic names from verified English mods before merging. Only dialogue headers affect the keyword store, so `tools/links/markup.py#translation_rows` skips other joined records. A replacement line inherits the original's rows. `links.tsv` holds `link`, `en-accident`, `en-drop` and a mod's `drop`. `seed` declares every Spanish link.

Why: C7 of docs/plans/impl/261210-2200-core-markup-links.md. A topic links only by a marker, written on purpose, so no Spanish link is an accident. Plain matching made `link-oracle` report 10,227 differences on core; loading the `.mrk` brought it to 0.

Rejected: matching plain words and filtering markup topics afterwards (a game the engine never plays); keeping the accident kind (git holds it).

## TOOL-0813. A marker for a child layer's topic may name nothing in the parent's game (2026-12-11, extends TOOL-0801)

Rule: `phrase-forms` passes a marker or `.top` row whose topic the layer's game lacks only when a layer outside that game, loaded with it in some supported order, declares a `link` row for that line and topic, and that order defines the topic (`tools/links/phrase_forms.py#conditional_targets`). An alias marker is held to its line too. A mod layer's topics come from its `.mrk` rows, needing no build; a deleted topic counts for none. One topic in every order still holds.

Why: DEC-0814 has the owner of a line's text mark a child's topic, and OpenMW 0.51 shows a marker naming no topic as plain text. The gate must allow exactly that and still catch typos.

Rejected: passing any marker that opens its topic or nothing (hides typos and a dropped child row).

## TOOL-0815. A process-wide cache of layer data keys by the tree (2026-12-11)

Rule: a cache that lives for the process and holds what a layer's files say keys by the tree it read (`tools/layout.py#tree`), not by the layer name alone. `tools/terms/glossary.py#loaded_scope` caches each tree's compiled terms apart (`tree_scope`).

Why: `loaded_scope` cached by layer name. A test that read a fixture tree's terms under `layout.override` left that tree's empty core for every later test in the same process. The unit-test runner reuses its worker processes (`tools/checks/unit_tests.py`), so `tests/test_notes.py` failed whenever a worker ran `tests/test_consumers.py` before it.

Rejected: clearing the cache in the tests that override the tree (every new such test must remember it); a fresh process per test module (an interpreter start each, which `tools/checks/unit_tests.py` rejects).

## TOOL-0816. Glyphs reads a quest name and a Voice subtitle with their marks (2026-12-11, extends TOOL-0808)

Rule: `tools/checks/glyphs.py` reads a dialogue line as the game draws it, through `tools/tree/markers.py#shown_as` with its kind and quest state: a plugin record by `record_shown`, a mod store's string by `tools/mods/store.py#Shown`, which `tools/checks/typography.py#mod_texts` shares; each reads the store once and hands it to `Shown` and `own_texts`. A reader of aligned rows, which carry no kind, keeps `markers.shown`: phrase-forms reports any marker in a quest name (`tools/links/phrase_forms.py#marked_texts`), and those readers compare words, not glyphs.

Why: glyphs stripped the marks of every line, so a DEL byte the journal draws in a quest name, or a Voice subtitle shows, went unreported.

Rejected: a kind and quest state in the aligned table (every reader and the cache would change for a case phrase-forms already gates).

## TOOL-0817. A source path inside a check tree reads as the reader's own (2026-12-11, extends TOOL-0797)

Rule: an absolute `es_sources` path inside a check run's copy of a tree (`tools/layout.py#SNAPSHOTS`) stands for the same tree-relative path in any tree: `tools/tree/aligned.py#located` joins that rest to the reader's root, and `portable` writes it relative. `SNAPSHOTS` lives in `tools/layout.py` so the runner and the table share it.

Why: a table aligned in a check run before TOOL-0797 named each Spanish source under that run's `tmp/check-trees/core/`. Readers kept such paths as written, so `tools/edit/ctx.py#report`, which matches a row by its source file, printed "no English" for every line until someone re-aligned. A table aligned since then is relative; only the format of an old table leaked.

Rejected: rebuilding the table in `just ctx` when a path looks foreign (a full align per lookup); matching rows by id alone in ctx (a record copied into two plugins needs its own source).

## TOOL-0819. A batch answers only for the link problems it makes (2026-12-11)

Rule: `tools/links/linkmap.py#check_rewrites`, which every batch apply runs, walks the touched lines twice: as they are, and with the batch's text and rows. A problem the first walk finds is not the batch's; the layer's `linkmap check` judges it.

Why: the walk sees one game's touched lines, so it cannot apply `layer_findings`, which excuses a row a game below the layer needs. A core line whose pfp copy has an answering speaker failed every batch that touched it, so C8 and C9 applied with `--force`, which hides real failures too.

Rejected: running `layer_findings` in the batch (it rebuilds the games below, minutes per apply); skipping `NO_RESPONSE` problems (a new link the speaker cannot answer must fail).

## TOOL-0821. `linkmap` owes an English link only where some actor may pass the line and an answer together (2026-12-11, extends TOOL-0764)

Rule: an owed English link (`tools/links/linkmap.py#english_links`) needs some actor that may pass the line's filters and one response's at once (`tools/links/topic_graph.py#Side.reaches`, `tools/links/topic_collisions.py#Actors.may_answer`): both sides' Local and Not filters on one script, and a cell where it may stand, the next exterior included. It says no only on proof: an id with no record, an unplaced actor, and one a script, result or levelled list can move or spawn (`Actors.roaming`) may stand anywhere it can reach. A row's in-use test keeps the field test. Both tests skip a response's own topics after `tools/links/topic_graph.py#Side.link_sets` resolves overlaps. An echo can hide a shorter match even though the player already knows the topic.

Why: Tamriel Rebuilt's baseline owed 598 links no speaker reaches: TR's answers read script locals vanilla speakers lack, or only TR NPCs elsewhere answer.

Rejected: 598 `en-accident` rows (they call a missing speaker a chance match); `can_say` as is (it errs toward no speaker).

## TOOL-0822. A sense rule or required form may hold only beneath its term (2026-12-11, extends TOOL-0080)

Rule: An `excluded_english` or `names_only` rule, or a reservation's `scoped_required_english_forms` entry, may name a `scope`: a layer beneath the one whose collection holds the term. It applies to rows of that layer and the layers beneath it, and only that layer's lint run judges it stale or absent. With no scope, a rule is its defining layer's. The store refuses a scope that is not beneath that layer, or that an override of the term between them would drop (`tools/terms/term_store.py#Store._check_scopes`).

Why: a rule for a core term's other sense in mod prose was judged by core's run, which reads no mod text, so it went stale. The TD/TR triage needed 104 override copies instead.

Rejected: override copies (they drift, and a copy's forms must occur in its own layer's English).

## TOOL-0823. `typography` holds the Khajiit breeds to lower case (2026-12-11)

Rule: the `breed` rule (`tools/checks/typography.py#breeds`) reports a breed word ("Cathay", "Alfiq", "Senche" and the rest of `BREEDS`) with a capital where no sentence starts, and a capital "-Raht" anywhere, sentence start included ("—Cathay-raht"). A quote counts as a start only where a start stands before it, so 'como "Alfiq"' is caught and a word after a closing quote is mid-sentence.

Why: the owner, 2026-12-11: breeds are common nouns, like demonyms (DEC-0030), and the quality sample found them capitalized (#265). Nothing caught them: `lint` folds case, and the demonym rows of `proper-nouns.tsv` drive only the sentence-case fixer on names.

Rejected: a `lint` term (it folds case); reading every quote as a start, as `STARTS` does, which passes 'como "Alfiq"'.

## TOOL-0824. `typography` holds a Book series to its English numbering (2026-12-11)

Rule: the name rule `series` (`tools/checks/name_forms.py#series_problems`) reads Book names. One whose English ends in a numbering must end as `english_numbering` says, with the English numeral: bare stays bare, with a comma only where the English has one; v, v. or Vol. is ", vol. N"; Volume is ", volumen N"; Part, Chapter, Book, Act, Sermon or Entry goes in Spanish after a comma. A width rung ("vol." for Volume, "cap.") needs a `series` keep row naming the DEC-0025 list the name is over. Dates, ranges, fragments, numbered references and capitals are no numbering. Book names sharing a Spanish stem, ancestors' included, take one word and comma; an own title of a minority shape is reported.

Why: DEC-0157 as amended (owner, 2026-12-11: strict mirroring). The quality sample found "v1".."v5" beside core's other volumes.

Rejected: a `lint` rule (`tools/terms/glossary.py`), which judges term forms, folds case and keeps no record-level exceptions.

## TOOL-0825. `typography` fails single-quoted speech in books and lines (2026-12-11)

Rule: the rule `single-quotes` (`tools/checks/typography.py#single_quoted`) reports a single-quoted span of four or more words in a Book's or a DialogueInfo's `text`. An apostrophe inside a word opens none, a span nested in an open double quote passes, and script literals, whose titles take single quotes, are never read. A shorter span is a nickname or a quoted word.

Why: books take the raya for speech and lines straight double quotes (DEC-0049, DEC-0144), yet 146 core spans stood in single quotes, nearly all in the 36 Lessons. The hand pass fixed them; the rule keeps new ones out.

Rejected: landing the rule first with a keep row per pending book (a keep row marks a no-fault finding, never unfinished work, TOOL-0555); waiting for a later pass.

## TOOL-0826. A mod twin reads its male line's English cell (2026-12-12, extends TOOL-0276)

Rule: when `tools/links/linkmap.py#with_twins` pairs a mod layer's twin with its male line, it also sets the twin's empty `copy_of` to the male id. `tools/links/topic_graph.py#english_who` then finds the male's English cell by id when the English text alone names none.

Why: the mod build gives a twin the male's predecessor as its prev_id (`tools/mods/generate.py#Generator.carry`), so no twin reads as a copy and `copy_of` stayed empty. Where two English INFOs of different cells share a text, the twin lost its cell and was judged cell-blind: TR reported 12 not-carried links its English never makes.

Rejected: passing the sibling through `english_links` and its callers (more arguments, the same counts); changing the build's order (the engine needs it to keep a moved split together).

## TOOL-0828. `player-sex` fails a twin that rewords beyond its gendered words (2026-12-12)

Rule: an accepted female twin keeps its male line's %PC tags (counted) and number of sentences, and adds or drops fewer than three words beyond gender swaps, a `twins-sex-words` row and the rewording a rank or race tag needs, capped (`tools/checks/player_sex.py#divergence`). A pair that must stray more takes a note starting "reworded:": its `player-sex-pairs.tsv` row, a mod layer's own twin's store `_note`, or a donor row's for a donor split. A stale excuse fails.

Why: TR 2873727469782519940F added a sentence that spoke to the wrong person, and no rule held a twin to its male line. On master the rule found 3 core, 1 TD, 10 TR and 1 pfp pairs: 6 fixed, 9 noted.

Rejected: a diff threshold with no tag allowance (45 core hits, nearly all required rewording); a word list of twin wording.

## TOOL-0829. The DEC-0814 marker gate holds for a twin and for a mod layer's batch (2026-12-12, extends TOOL-0813)

Rule: a child's `link` row on a male line (`tools/links/phrase_forms.py#conditional_targets`) declares its female twin and each sex copy too, in core's `phrase-forms` check and batch apply, as `linkmap` reads them (TOOL-0864). A mod layer's `batch apply` passes a marker for a topic `conditional_targets` declares for that line (`tools/mods/batch.py#marker_problems`), as core's did; a mod copy takes its line's by `twin_of`.

Why: the TR not-carried pass found two gaps. `linkmap` gives a twin its male line's rows (TOOL-0276, `linkmap.py#Manifest.for_line`), but the gate matched rows by id, so apply refused 9 core twins and the check a copy's marker `linkmap` asked for. The mod path never asked the gate: it refused all 66 TD lines marking a TR topic TR's row declares.

Rejected: a TR `link` row per twin or copy: a second row for one link, judged by the copy's speakers, so unreachable.

## TOOL-0830. A marker dead in every game that shows it fails (2026-12-12, extends TOOL-0765)

Rule: `linkmap check` rule 6 reports a marker that names a topic no speaker of its line may see link (`tools/links/linkmap.py#marker_verdicts`), unless a game below the layer that shows the same text links it (`Below.markers`, keyed by text, `#marker_key`). A marker naming no topic (DEC-0814), on its own topic, under a `link` row, or on a line no modelled actor says stays unjudged. A mod layer judges only its own texts; a set's whole install is no game here, as in TOOL-0765. `keep/links-baseline.tsv` holds the existing ones on every layer (`linkmap-dead: N new, M gone`).

Why: a dead marker shows as plain text, and stripping by one layer's view would lose links PfP and TR owe (owner, 2026-12-12).

Rejected: stripping by each layer's own view; only reporting them.

## TOOL-0831. `linkmap learnable` counts an English line only where its topic's answerer may stand (2026-12-12, extends TOOL-0821)

Rule: `tools/links/linkmap.py#learnable` counts an English line only if one actor can say it and answer the topic, including placement and Locals (TOOL-0821). The English scan collects lines with response filters. All engine matches count, including prefixes. AddTopic paths stay unchanged. `tools/links/linkmap.py#world_files` reuses verified sources and releases coordinates. `tools/links/linkmap.py#actor_placements` keeps every version of each possible actor reference index across both languages and load orders. An object or deletion can replace an actor. Moves can create exteriors, so each order merges all moves and keeps every exterior name for neighbors.

Why: five TR topics including "herne" and "leaving" have answers only in other towns. Those lines teach nothing in either language.

Rejected: baseline rows would call a topic lost that English never teaches. Field tests alone miss placement.

## TOOL-0832. The batch's reach check passes a marker the English owes (2026-12-12, extends TOOL-0733)

Rule: a mod layer's batch dry run fails a marker that reach does not offer only when the line's English does not owe that topic either (`tools/links/linkmap.py#EnglishLinks.owed`, the whole-word links `not-carried` demands). It reads the English links only for a marker reach refuses (`tools/mods/batch.py#Loaded.reach_problems`).

Why: TR's animal products answers are said by any Alchemist, and "dreugh wax" is answered by NPC ids. Reach's rules see no speaker on such a line, so they refused `@cera de dreugh#`, though an Alchemist who says the line answers it. Dropping it fails `not-carried`, so no text passed both checks.

Rejected: a class rule in `reach.py` (it would copy `Side.reaches` without Locals or placement); a note on each such line (the link is the English's, not a meant exception).

## TOOL-0833. `linkmap` rule M: a line marks each declared topic as often as its row's count says (2026-12-12)

Rule: links.tsv's empty `word` column is `count`: on a `link` row, the line's markers of the topic, empty for one, else at least 2. `linkmap check` counts each live line's markers by topic in its game (`tools/links/linkmap.py#marker_counts`) and reports a line that some speaker sees link the topic, holding some but not that many, `miscounted`; the rest is rule 1's. A line reads its own row before a sex sibling's. A batch declares a count in `links_new` "count"; `linkmap counts` wrote the migration's counts. `post-flip-links` is gone.

Why: post-flip-links held each line's link counts to the commit after C7, with a frozen build and no decision on the row: a changed note declared any count.

Rejected: reusing `undeclared` and `unreachable` (prune and `layer_findings` read `unreachable` as a row fault); counts derived from the English (finding #2).

## TOOL-0834. `linkmap` rule 1 needs an actor whose records let it say the line and answer the topic (2026-12-12, extends TOOL-0821)

Rule: a `link` row is reachable only where some actor's records pass both the line's filters and one response's: the Locals both read on its script, and the Not filters (`tools/links/linkmap.py#Tree.reached`, `Side.reaches` with `stand=False`). Where it stands is not read. A core batch keeps the field test: its plugins lack most scripts (`Spoken.whole`).

Why: rule 1 passed TR's `@resina de shalk#`, which only Anarenen and Tendris Vedran answer, though their scripts lack the line's `TR_Map` (filter.cpp#matchesStaticFilters).

Rejected: full `Side.reaches`: it failed 3,016 core rows, 2,824 only on placement. A strip needs proof from the records, and mods move actors; the Spanish side also lacks the exterior grid (`load_files_tree`). A baseline of the failures.

## TOOL-0835. An `en-accident` link teaches nothing; a draft holds its link and note counts at 0 (2026-12-12)

Rule: `linkmap learnable` counts no English link under an `en-accident` row as a learn path (`tools/links/linkmap.py#en_accident`); an `en-drop` link still counts. `keep/links-baseline.tsv` holds dead markers only. A draft's ratchet holds its `linkmap`, `linkmap-learnable` and `notes` counts at 0, as a live layer's gate does.

Why: TR's "amber" is taught only by the name Jorna Amber-Throat, and the owner ruled it stays lost (2026-12-12). Only the draft baseline, which a live layer ignores, held that. With amber gone, no draft held a not-carried row or lost topic, and a ratchet at 0 lets no loss hide behind a repair. Three TR notes grew too long unseen on a draft.

Rejected: a learnable keep file (the `en-accident` row already says it); keeping the draft baseline (a draft-only rule holding nothing).

## TOOL-0836. A translation layer's run writes each game outside its set for its `linkmap`, all at once (2026-12-12, extends TOOL-0794)

Rule: core's run has a `<layer>:linkmap-below` job for each mod layer on it whose own `linkmap` is outside the run: the TR set (`tools/checks/runner.py#below_jobs`). Each keeps the game's `below.json` while its record holds, else computes the game and writes it (`tools/links/linkmap.py#below_main`); it judges nothing. Core's `linkmap` waits for them and runs though one failed. A seal holds neither the file nor its record as an input (`tools/build/record.py#seal_check`). A parent needs row use and live markers. `tools/links/linkmap.py#game_below` skips the exact spoken links used only for findings. The possible English links already include every owed link, so they cover the same exceptions. The game still judges journal rows and checks whether a speaker can reach a declared Spanish topic.

Why: PO9. After any change to what TD's run read, core's `linkmap` computed the three TR games one after another, 229 to 251 s.

Rejected: leaving TR out of core's `linkmap` (it would prune a row a TR game needs); TR's full `linkmap` jobs in core's run (each waits for the one below it, and gates on TR).

## TOOL-0837. A check waits for the build, and the build for `align` (2026-12-12)

Rule: core's `build` waits for `align`, whose English dumps its markup step reads. Every check outside `BESIDE_ALIGN` waits for `align` and the build, and a mod layer's for core's build too. `phrase-forms` waits for every mod layer's `mod-source` (`tools/checks/runner.py#after_of`). A check that reads such an output without waiting fails (TOOL-0853).

Why: PO9. 66 jobs reran in every warm run: they read files a job they did not wait for rewrote, so the cache could not vouch. Since TOOL-0809, a translation layer's keywords read the joined plugins the build rewrites (`tools/links/markup.py#translation_rows`).

Rejected: a build that skips an unchanged write (a reader's cache still saw an unordered writer, and a changed file raced); a list of the build's readers (a new reader would race unseen).

## TOOL-0838. The English voice cache keys each dump by the file it resolves to (2026-12-12, extends TOOL-0542)

Rule: `tools/voice/ui/catalog.py#cached_english_sources` names each dump in its key by its resolved path. A mod layer's `voice-text`, which reads core's cache, waits for core's `box-says`, which writes it when stale (`tools/checks/runner.py#after_of`).

Why: PO9. Each check run reaches the shared tmp folder through its own tree copy's link, so core's and TD's runs keyed one cache by two paths. Each rewrote it: `box-says` read and then rewrote it, and every mod's `voice-text` saw it change.

Rejected: a key relative to the tree's root (a test's dumps sit outside any tree); `align` writing the cache (each mod's records chain runs `align`, so the cache would become an input of every mod's record).

## TOOL-0839. A missing input of a mod layer's chain stops its generator at once (2026-12-13)

Rule: a load of the chain that fails (an ancestor's build, an English dump, a pinned mod) raises `tools/mods/renames.py#InputError`, which `tools/mods/generate.py#Generator.emit` turns into one `GenerateError` instead of a refusal per record. Every cached map of `Maps` keeps its failure (`held_property`), so no caller loads it twice.

Why: `just ctx --layer tamriel-rebuilt` with no tamriel-data build ran 7h39m. `Maps.spanish` failed on the missing build and `cached_property` kept nothing, so each of TR's records re-read core's plugin (0.5 s) before its refusal.

Rejected: keeping the failure alone (the run still refused every record, then printed one line per record); building the ancestor on demand (a build is the caller's choice).

## TOOL-0842. `named-sex` holds a title before a name to that NPC's sex (2026-12-13)

Rule: `tools/checks/named_sex.py` gates at 0, on every layer, a title before a name whose sex differs from the NPC the name resolves to along the layer's own load order; an article that disagrees with its title; and, where no NPC resolves, a title the English gives that very name in the other sex. One shared word, a class or rank name and an `unseen:` row name nobody. An English title of the Spanish title's sex, or the same DEC-0013 loan, before the same person drops a finding. `named-sex-keep.tsv` rows pin the span.

Why: "el monje An-Deesei" and "la consejera Redoran Garisa Llethri" shipped; no check read a named person's sex.

Rejected: a part of `speaker-sex` (it judges reachable speakers, skips books, and its keep rows excuse a whole line); single-word matches (the wrong person in most hits); titles with no name (quest state decides who holds the office).

## TOOL-0843. `lint` reports a record's name in prose that its Spanish lacks (2026-12-13)

Rule: `lint` derives a name per English record name and `cell-names` row along the layer's load order (`tools/terms/name_mentions.py`), apart from the term store, and reports, without failing, a dialogue line or book whose English mentions it (case-insensitively, longest first) and whose Spanish holds no form of it. A mod layer's run also judges its ancestors' prose against names only it gives. `name-mentions-keep.tsv` holds sense and record rows, a record row pinned to the name's current Spanish.

Why: DEC-0052 had no check; "Pata-Corta", "Grandes Religiones" and "La oda de Shezarr" shipped.

Rejected: a new tool (it would read lint's texts again); terms per name (no term object to hold sense rules); gating at once (lenient passes need review first).


## TOOL-0844. A run's plugin chain starts after `align`, and no trace holds the English parse cache (2026-12-13, extends TOOL-0789)

Rule: the check runner's plugin chain (core's `build` and each pack) takes its start as its first job starts, after `align` (`tools/checks/runner.py#Rebuild.jobs`, `PLUGIN_CHAIN`); the records' chain still starts at launch. No build or check trace holds the English parse cache (TOOL-0855).

Why: in a cold worktree every pack failed its seal, "tmp/en/.parsed/<sha>.marshal changed during the chain". `align`, in the records' chain, wrote the dumps and their parse after the start both chains shared, and core's build read them (`tests/test_check_rebuild.py#RecordedRebuildTests`). Whichever chain parses first writes the entry, so ordering alone could not settle it.

Rejected: sealing the pack with `align`'s trace (TOOL-0789); retries.

## TOOL-0846. A snapshot links `tmp` and `out`, and a check whose below record cannot vouch runs again (2026-12-13, extends TOOL-0752, TOOL-0836)

Rule: `snapshot` makes the checkout's `tmp` and `out` when they are missing, and replaces a snapshot's own folder there with the link (`tools/checks/runner.py#link_to`). A saved result of a mod layer's check whose below record cannot vouch is not reused (`runner.py#below_unsealed`).

Why: a worktree with no `out/` gave each snapshot a private one, made by the first build mid-run. Every below record sealed then failed, "the repository root changed during the chain", and the cache kept those checks' results, so core's `linkmap` computed 10 games in every later run: 160 s against 15 to 32 s after the fix.

Rejected: a seal that ignores the root's listing (a new file there can be an input); not storing such a result (entries already saved would still be reused).

## TOOL-0847. `linkmap` rule J: a journal entry marks what its English entry links (2026-12-13, extends TOOL-0833)

Rule: `linkmap check` walks every live journal entry of each layer's game against its English entry (`tools/links/linkmap.py#check_journals`). Per Spanish topic, more markers than the English links its English topics, prefix links included, is `undeclared` unless a noted `link` row gives the count; per English topic linked as a whole word, fewer markers of its Spanish ids is `not-carried` unless a noted `en-*` row of the entry excuses it. A `link` row of a marked topic is used, count held: a child's row declares a parent's marker (DEC-0814). No `*` row applies. `seed` keeps an entry's rows. Most first rows carry PO1's verdict notes.

Why: finding #2's G2: any journal marker could be added or lost by hand, and no check failed.

Rejected: stored counts for every entry (about 26,800 rows); a baseline of today's differences (a keep file holds no fault, never unfinished work); counting prefix links as owed.

## TOOL-0848. A Topic response's marker of its own topic is `undeclared` (2026-12-13)

Rule: `linkmap check` reports a marker naming a Topic response's own topic `undeclared`, whatever the rows say (`tools/links/linkmap.py#SELF_ECHO`).

Why: finding #2's G4. Plan D4 never marks a self-echo, but `spanish_links` drops the line's own topic, so such a marker passed. OpenMW links it like any topic the actor offers (dialogue.cpp#Response::write).

Rejected: a dead-marker finding (it links); letting a `link` row declare it (D4 rejects the highlight).

## TOOL-0849. A `link` row naming a dialogue declares a child's topic for that dialogue's line alone (2026-12-13, extends DEC-0814)

Rule: a `phrase_forms.conditional_targets` row that names the dialogue of a reused INFO id declares that dialogue's line alone, as `linkmap` reads the row (`tools/links/linkmap.py#Manifest.for_line`, TOOL-0864). A batch item with no `meta.topic` gets every row of its id.

Why: finding #2's G7. TR's row for core's reused id 292531804432634565 names "unirte al Gremio de Ladrones", yet the gate let its Fighters Guild copy mark "trabajos sueltos" too.

Rejected: keying every row by dialogue (a blank one covers every line of the id in `linkmap`).

## TOOL-0851. `typography` rules `signed` and `or-two` (2026-12-13)

Rule: `signed` fails "Firmado," before a line break, a tag or a break as a script literal writes it: a Spanish signature takes a colon (`tools/checks/typography.py#SIGNED`). "otro/otra X o dos", the English "another X or two", is now the `or-two` row of the `calque` table (TOOL-0865). A `typography-keep` row excuses a real exception.

Why: calque audit sample 1 led to 8 TR books signed "Firmado," where the other signed books of every layer write "Firmado:", and to 4 lines of "otro/otra X o dos". Both are fixed phrases; the 12 hits over all layers were all real, so a gate is cheaper than another audit.

Rejected: a `variety` lexicon row (its keep file holds only the archaic register); limiting `signed` to Book records (a letter in a script literal reads the same).

## TOOL-0852. `typography` rule `signature`: no hyphen before a signer (2026-12-14)

Rule: `signature` fails a single hyphen before a signature or a quote's source (`tools/checks/typography.py#signature_hyphens`): a line of one to four capitalized words after "-" ("-K", "- Shenk"), or a closing quote, a spaced hyphen and a capital ('..." - Grugbob G.'). A signature is "—Name" (DEC-0313). A hyphen line next to another hyphen line is a list item and passes, as do lower-case and colon-ended lines.

Why: calque audit sample 2 found core books signed with the English hyphen; the `dashes` rule caught only "--". The scan of every layer found 9 hits in 7 records, all real.

Rejected: folding it into `dashes` (a keep row for a stutter would excuse a signature too); reading only the last line (a letter can sign before its list, as `bk_letterfromllaalam` does).

## TOOL-0853. A check that reads what an unordered job writes fails the run (2026-12-14, extends TOOL-0837)

Rule: after the jobs end, `tools/checks/runner.py#races` holds each check's traced reads (a reused one's from its entry) against the files every other job wrote, and fails the check, and so the run, for each writer it does not wait for, naming the reader, the file and the writer. It runs whether or not the run may use the cache. A rebuild step counts only as a writer: its seal guards its reads. `spell` keeps its dev-shell probe per layer and replaces it whole; a sibling's `voice-text` waits for the ones before it when no `box-says` writes their cache.

Why: a raced read only kept the check out of the cache, so a result that hung on timing passed. TR's and Factions' `spell` read `tmp/spell-shell.json`, which TD's wrote in place.

Rejected: one producer for the probe (which job writes it changes with each run's set).

## TOOL-0854. A reader of a mod layer's build stops on a stale build (2026-12-14, extends TOOL-0578)

Rule: each reader of a mod layer's built products asks the layer's build record first (`tools/mods/generate.py#current`, `tools/build/record.py#vouch`) and raises `StaleBuild`, a `MissingBuild`, naming `just build <layer>`. A process checks once, or once per `one_load` block, while the built records keep their status. A build step, marked `tools/build/lock.py#STEP`, reads unchecked: its chain's seal vouches. `linkmap` reads a game's `below.json` only while that game's build holds too.

Why: twice an apply agent's `linkmap check` read the build made before its `batch-apply`, so its edits looked missing. The rule lived in one docstring, and only `strings` and the voice tools checked.

Rejected: a check in each caller (about 20 modules); rebuilding on demand (the caller's choice, as the voice tools make it).

## TOOL-0855. No trace holds any dump's parse cache (2026-12-14, extends TOOL-0844)

Rule: no build or check trace holds a `.parsed` folder under the checkout's tmp folder, or a file in one. `tools/tree/english.py#is_cache` names them and `tools/checks/trace.py#ignored` asks it. An entry is named by the sha256 of the dump bytes its reader hashes, and the trace records that read, so an entry adds no input. Entries are written whole (`english.write` replaces a temporary).

Why: TOOL-0844 exempted only `tmp/en/.parsed`, but `tools/mods/widths.py#lint_widths` parses each mod layer's source dump through the same cache. With a cold cache, TD's and Factions' `lint` "read and then rewrote" their entry, and TR's `lint` read TD's entry without waiting for TD's `lint`, which failed the run.

Rejected: a reader of the source dumps of its own (two caches of one rule); a wait between the layers' `lint` jobs.

## TOOL-0856. A failed open is a probe in both recorders, and a probe races as a read (2026-12-14, extends TOOL-0853)

Rule: opening a missing file to read is a probe that saw no file, in both recorders (`tools/checks/trace.py#Recorder.hook`). So every read found its file, and `tools/checks/cache.py#manifest` takes one missing now as gone. A file that appears changes the probe: the entry misses or is not stored. A job that found no file, then wrote it, stores nothing ('tried'). The key holds byte code found missing as read at the end. `runner.py#races` counts a probe or status read as a read, and no folder as written. Accepted (owner, 2026-12-14): another process writing different but valid byte code between a check's fallback to source and the store.

Why: the trace kept a failed open as a read, and the cache guessed from the folder's time whether the file had existed (`gone`), except for byte code.

Rejected: keeping the guess; counting folders a job made as writes (`mkdir` of one already there).

## TOOL-0857. `cites` reads the tests' comments and docstrings (2026-12-14, extends TOOL-0448)

Rule: `cites` reads each tracked test's prose, its comments and any string that is a statement of its own (`tools/checks/cites.py#prose`), and fails a dead or malformed token there, so a four-X placeholder too. Code, string literals and retired spellings in a test pass; a deliberate token sits in a history note.

Why: test comments kept four-X placeholders and a cite of a deleted entry after the docs were numbered, since no gate read the tests. The check reads a test's prose only when its whole text holds a problem token: about 0.15 s on 1.7.

Rejected: reading tests whole (their fixtures cite dead and old tokens on purpose); `digest` (it reads only the logs and the digest); failing old spellings in test comments (about 80, the rename's job).

## TOOL-0858. Each part says whether the player sees it, and `just changed` lists every shown one (2026-12-14, extends TOOL-0549)

Rule: every part in `tools/layout.py#PARTS` declares `shown`: `Shown(form)`, or `Unlisted(why)` when the player never sees its text or another part lists it. A part without one fails at import. `tools/edit/changed.py` lists every shown part through its `FORMS` reader: an l10n key's value, a table row that is no comment, a script or player note line. It stops (exit 2) on a form with no reader.

Why: `changed.py` picked its parts by hand, so l10n, phrase-forms, bookart, buttons, split-topics, topics, scripts and the player notes changed unseen, and precommit confirmed a clean scope.

Rejected: a hand list in `changed.py` with a test against PARTS (two lists for one fact); a plain file diff for every part (no keys for an l10n value).

## TOOL-0859. Each cache's module tells the tracer which paths are its cache (2026-12-14, extends TOOL-0855)

Rule: `tools/checks/trace.py#ignored` asks each cache's own module: `tools/tree/english.py#is_cache`, `tools/tree/align_cache.py#is_cache` and `tools/mods/source_cache.py#is_cache`. Each names its folder in this checkout's tmp (align's, in any tree's) and, in any tree's, the files only it writes there. Each imports only `tools.repo` and `tools.build.inputs` (no shutil) of this repository, since the tracer imports it before its hook. The tracer still names byte code, `/dev` and the nix store, which no module here writes.

Why: the tracer hard-coded two folders, apart from their writers. A test's tree fills its caches too, trying an entry and then writing it. No entry adds an input: it is named by the sha256 of its key, the process reads and records every input of that key, and it is written whole by rename.

Rejected: importing `tools/mods/source.py` from the tracer (about 18 ms per traced process, and an import cycle).

## TOOL-0860. A build chain that found no file and then wrote it cannot vouch (2026-12-14, extends TOOL-0856)

Rule: the build record reads the 'tried' table too. A chain that found no file and then wrote it fails its seal, as the check manifest refuses it (`tools/build/record.py#Sealer.files`). The read rule's exception holds alike: a part the build rewrites in place (`IN_PLACE`, a built plugin), tried first by the process that rewrote it.

Why: the seal drops the probe of a path the chain writes as its own, so the record would not show that the step hung on whether the file was there, and its next run reads the file first, which the seal refuses. No step does this now: the chains' traces in tmp hold none.

Rejected: no exception (a part rewritten in place, missing, is the same step as one there).

## TOOL-0861. A build writes a product only when its bytes change (2026-12-14, extends TOOL-0594)

Rule: `tools/tree/align.py#publish` and the joined plugins of `tools/build/outputs.py#plugins` leave in place a file that holds its new bytes (`tools/build/in_place.py`). A note beside the file holds its status once written and its sha256. A file that still has that status, older than `RACY_NS`, is kept. The note never changes what a file holds, so no trace holds it. The runner declares them as outputs of `align` and `build` (`tools/checks/runner.py#declared_outputs`).

Why: after a tools change, each mod's chain reran `just align core` and the core build with the same bytes. A sibling's `lint` and `linkmap` hold those files by their status through the linkmap record, so they missed on the second run.

Rejected: ordering those checks after every build (other readers still miss); comparing by reading the file (a read, then a rewrite both recorders refuse); an exemption.

## TOOL-0863. One lock on a checkout's built files, held for a whole check run (2026-12-14, extends TOOL-0752)

Rule: `tmp/build.lock` (`tools/build/lock.py`) guards a checkout's `out/` and `tmp/`. `just build` (and its `bsa`), `just align`, `just clean` and a voice rebuild hold it while they run; a check run waits for it before its snapshot and holds it until its receipt is written (`tools/checks/runner.py#main`, `#execute`). A holder's children carry `TES3ES_BUILD_LOCK` and take none. A build's steps also carry `TES3ES_BUILD_STEP` and read unvouched products (`tools/build/record.py#building`); a check does not. A mod chain's record does not count the parent build's compare of a plugin it then replaces (`tools/build/record.py#Sealer.in_place`).

Why: the checks lock was per layer and failed fast, and the build lock ended with the chain, so a TR run's core build rewrote core's plugins while core's run read them.

Rejected: a read-write lock (macOS `flock` unlocks before it upgrades, a gap for another builder); a blocking checks lock (a hand build still writes under a run).

## TOOL-0864. Every reader of a line's declared rows asks linkmap (2026-12-14, extends TOOL-0829)

Rule: `tools/links/phrase_forms.py#conditional_targets` returns `link` rows, and `phrase_forms.py#Declared` looks up a line's with `tools/links/linkmap.py#Manifest.for_line` on the owners `linkmap.py#line_owners` gives the game's lines. Core's `phrase-forms` check and batch apply read the plugins (`linkmap.py#Spoken`); a mod layer's read its merged game (`linkmap.py#mod_side`): the build for the check, the placed plugin for the batch. A topic of None takes every row of the id. The check scans without speaker filters (`tools/links/topic_graph.py#scan_spanish_files`, `filters=False`), since it reads only topic ids and owners: tamriel-rebuilt's run fell from about 35 s to 16 s.

Why: `phrase_forms` restated linkmap's rule as string keys, and four callers found a line's owners four ways; seven fixes in two days chased the drift. A mod layer's check still gave a speaker-split half `<id>W` none of its line's rows, which linkmap gives it.

Rejected: a check comparing the two copies (it finds drift after the fact and keeps both).

## TOOL-0865. `typography` rule `calque`: fixed calques as table rows (2026-12-14, extends TOOL-0851)

Rule: `calque` fails a text where a row of the `calque-lexicon` table (`layers/core/keep/calque-lexicon.tsv`, inherited, so a mod layer may add rows) matches the Spanish with its link markers dropped. A row's optional English regex must also match the field's English, so a text with no English never meets it (`tools/checks/typography.py#calque_rows`); a mod layer's batch apply reads the same rows. The finding names the row's id; a `typography-keep` row with rule `calque` excuses a real exception. `or-two` is now a row.

Why: the 2026-12-14 calque pass found seven fixed phrases scanned at 80% precision or better. A rule per phrase would grow the code and docs each time; a row costs a line and a test.

Rejected: one rule per phrase; a separate check like `variety` (typography already pairs the English and has the keep file); "estar feliz de" (owner allowed it) and "cumplir con éxito" (common Latin American usage).

## TOOL-0866. A check run compiles its own byte code; only `just` jobs key the justfile (2026-12-14, extends TOOL-0440)

Rule: a check run's processes compile into a fresh `PYTHONPYCACHEPREFIX` folder (`tools/checks/cache.py#private_byte_code`); byte code there is keyed by its source alone (`tools/checks/trace.py#own_byte_code`), and the align guard counts its store copy as the store (`tools/tree/align_cache.py#stored`). The justfile enters a key untraced only for a job that runs or may start `just` (`cache.py#untraced`).

Why: byte code holds its source's time and path, so an agent worktree's run missed 69 of 125 checks on layout's byte code with `tools/layout.py` unchanged. Every key held the justfile, so a recipe edit missed 75 checks.

Rejected: checked-hash byte code (`compileall` keeps a current timestamp file; modules compiled at import stay timestamped); hashing byte code without its header (the body holds the path); not keying byte code (Python runs it when its source keeps its second and size).

## TOOL-0867. Quick checks follow the edit (2026-12-14, extends TOOL-0440 and TOOL-0448)

Rule: A quick run defers integration checks for text edits as
`tools/checks/runner.py#deferred_checks` specifies. It lists skipped jobs
in the receipt. Full runs keep every job. Size budgets warn. Draft plans
may name paths that do not exist yet.

Why: A review verdict records a judgment about a translated line. It
does not change the game. Treating its table like a change to the
player-sex pairs made routine dialogue edits run every integration
check. The player-sex checks still verify the verdicts.
Replaying installation and engine comparisons for wording changes
costs time across layers. We accept finding an interaction at release.
A draft can describe future files, and shortening a log entry can wait.

Rejected: Skipping script compilation on dialogue edits. A response
can carry a result script.

## TOOL-0868. Learnability scans each language independently (2026-12-14)

Rule: `tools/links/linkmap.py#learnable` counts topics that speakers can
teach in each language and keeps the separate AddTopic paths. Only the
line check needs to pair lines and compare what they say.

Why: The learnability report needs the topics a line links, without the
matched words, possible links or journal comparisons.

Rejected: Sharing the line check's entire model. Its Spanish actor list
for core includes inherited actors, which would change the inputs.

## TOOL-0869. `linkmap` rule J also walks a mod layer's game with what it loads after (2026-12-14, extends TOOL-0847)

Rule: a speaking mod layer with `[mod] after` also checks the combined game in install order (`tools/layout.py#Tree.loaded_with`). The last journal copy wins. Rule J checks that game's rows, names the game for findings unique to it and counts rows used there (`tools/links/linkmap.py#with_findings`). Both link jobs wait for those layers' source checks and builds (`tools/checks/runner.py#after_of`).

`tools/links/linkmap.py#merged` merges shared files once and branches where load orders split or a parent ends. Both games share moves and twins (`tools/links/linkmap.py#GameRows`). Read speakers only for words lost and gained in one topic. The last twin owner wins. Apply moves per load order because earlier layers determine which rows move.

Why: PfP's copies of core journal entries replace core's in a game with PfP and the TR set, and lost the TR markers G2 gave core. No check walked that game.

Rejected: a hard-coded PfP + TR game (the `after` lists already declare each overlap); spoken lines there (a second full model per layer).

## TOOL-0870. Keep session settings and unrelated recipes out of build inputs (2026-12-14)

Rule: `tools/checks/runner.py#check_environment` gives checks and tests
the same locale and terminal across sessions. It keeps the search order
of distinct tool directories and drops Codex helper directories.
Cache lookups share program identities by search path within a run.
Resolving the same tools for every job repeated the same filesystem
search. Before accepting hits, `tools/checks/cache.py#Hashes.changed_programs`
checks those paths again. Both checks use `tools/checks/cache.py#uses_program`.
Build verification and shell recipes need shared tools. A traced check
also depends on the programs it may start under `tools/checks/cache.py#SPAWNS`.
Changing a video probe used to invalidate unrelated checks. Requiring
only programs that actually ran would miss a tool that was absent
during the previous run. Unit tests run without a trace and keep the
full set. For fresh samples before and after execution,
`tools/checks/cache.py#sampled` selects the tools before searching PATH
so it never resolves programs it would discard. Keep
shared settings and every recipe the build calls in `justfile`. Only
add independent recipes in `tools/commands.just`.

Why: Two checkouts differed in terminal settings, locale and temporary
helper paths across hundreds of saved checks. A comment on an unrelated
command also made every layer's build record stale.

Rejected: Ignoring PATH in the key could reuse a result with different
tools. Parsing recipe text to decide which edits matter would duplicate
part of just's parser.

## TOOL-0871. Save the receipt at the start and end of a run (2026-12-14)

Rule: `tools/checks/runner.py#execute_held` writes a running receipt,
then saves results on success, failure or interruption. A hard kill
leaves the running receipt and the job logs.
When it collects a child's exit status, `tools/checks/zygote.py#serve`
logs the CPU time and major page faults the kernel reports for that child.
Elapsed time alone cannot tell how much CPU a slow check used.

Why: Each completed job used to rewrite the entire input list and all
the results so far. Replaying those writes for a warm core run took
4.8 seconds and wrote 393 MB. The console and job logs already show
progress.

Rejected: Periodic saves would still rewrite the input list and leave
readers guessing how current the partial results were.

## TOOL-0872. Compare reads and writes in the cache's path format (2026-12-14, extends TOOL-0853)

Rule: `tools/checks/runner.py#races` converts fresh traces to the paths
`tools/build/inputs.py#relative` gives stored entries. A missing file
list makes an entry unusable.

Why: Expanding every cached read into an absolute path took seconds
on a warm run. Most jobs already have their paths in the same form.
Treating a missing list as empty could hide a read or write.

Rejected: Skipping cached jobs would miss a dependency when a writer
runs beside a reused reader, or the other way around.

## TOOL-0873. Keep check reuse code out of build records (2026-12-14)

Rule: Builds and checks share file and program identities in
`tools/build/inputs.py`. A check can add programs to its own key
without changing the set the build records. Keep the link oracle and its
compilers in the check key alone. The same holds for ffprobe because
`justfile#build` runs the video step outside the mod build trace.

Why: A build tracks every Python module it imports. Changing how checks
handle a damaged cache entry made every mod build stale because the
build imported the whole check cache for these definitions.

Rejected: Excluding the cache from the trace would hide changes to code
the build runs. Copying the definitions would let the two disagree.

## TOOL-0874. `topics` holds every topic id the last release shipped (2026-12-14)

Rule: `topics` fails a Spanish Topic id the layer's last release shipped that its `topics.tsv` no longer carries (`tools/links/topics.py#shipped_problems`). The `releases` table names each layer's last release and the commit it was built from; the registry at that commit is what shipped. Ids compare as the engine folds them. A layer that never shipped is exempt. The layer's `shipped-topics-keep.tsv` allows a drop with a reason; a row that allows nothing is stale. A mod layer runs `topics` for this rule alone.

The check and its cache share `tools/links/topics.py#shipped_inputs`.
The cache hashes the text Git returns for the last release's registry.
A missing file differs from an empty file. If Git cannot read the commit, the runner cannot
reuse a pass.

Why: OpenMW 0.51 cannot migrate a renamed id in a save (plan 261210-2200 D5). The "nigromancia" run renamed core's shipped "necromancia", and no check saw it.

Rejected: reading the built plugins at the tag (the registry already pairs every record); every release, not the last (an id earlier dropped already broke those saves).

## TOOL-0875. Share a unit pass across layers of one checkout (2026-12-14, extends TOOL-0790)

Rule: Each checkout keeps the suite's last pass with its root layer.
`tools/checks/cache.py#layer_files` includes all mod pins, sources and
the readmes the release tests read. The key hashes each complete pin.
Finding filenames can skip the final fingerprint table because its
rows name records. When another table could follow, read the whole pin.
These inputs replace the selected layer's subset of sources in the
unit key. Failure drops the shared pass.
A full run still executes the suite.

Why: The suite takes no layer argument. A tooling edit made a Tamriel
Data run and the following core run execute the same tests twice.

Rejected: Picking tests by imports misses commands launched by recipes
and subprocesses. Ignoring source differences would lose input coverage.

## TOOL-0876. `mod-source` checks the master sizes a pinned plugin records (2026-12-14)

Rule: `mod-source` fails when a master the pinned plugin's header lists has another size than the file it names (`tools/checks/mod_source.py#master_sizes`): another mod layer's English mod by that layer's pin `size`, any other master by its file under MW_DATA. With no such file the master is skipped, since `align` and the build fail without the base game files. The line names the plugin, the master, both sizes and both versions.

Why: re-pinning Tamriel_Data while Tamriel Rebuilt stayed on the release built against the old one failed no check.

Rejected: a binary header reader (the fingerprint pass already parses the header from the dump); the pin's `Header` fingerprint (a digest, it holds no sizes); failing without MW_DATA (`mod-source` reads no base game file otherwise).

## TOOL-0877. Skip searches that cannot affect a link (2026-12-14)

Rule: `tools/links/topic_graph.py#Side.note_cell` reads only the English cell.
Topic responses need speaker filters. `tools/links/linkmap.py#spanish_view`
uses possible links as exact links unless keywords overlap before speaker
filtering. Only overlaps need a discovery search.

`tools/links/topic_collisions.py#plain_matches` shares plain text matches
before speaker tests when keywords are topic ids. Recheck text containing
any added or removed id. Markers can use phrase forms.
`tools/links/linkmap.py#Tree.possible_exceptions` searches only topics an
English exception covers. Substitutions can name any topic the speaker answers.

`tools/links/topic_collisions.py#english_ids` checks entry ownership only
for unclaimed English topics. `tools/links/topic_collisions.py#vote_pairs`
indexes evidence on the first relevant aligned row. Journal checks skip
speaker filters, dialogue order, the spoken English index and copy owners.

Why: Disjoint matches cannot hide each other. A changed keyword can
affect only text containing it.

Rejected: Testing overlap after speaker filtering. A longer topic the
speaker cannot answer can still win the exact search.

## TOOL-0878. `typography` holds "daedra" and "aedra" to lower case (2026-12-14, extends TOOL-0823)

Rule: the `daedra` rule (`tools/checks/typography.py#class_words`) reports "Daedra", "Aedra" or their adjectives ("Daédrico", "Aédrica") with a capital where no sentence starts, in prose and names (DEC-0030, DEC-0862, DEC-0046). Every quote counts as a start, so a quoted title or word ('el libro "Aedra y daedra"') keeps its capital. A name holding the word joins `KEPT_CLASS_NAMES` ("Posada del Daedra Muerto"); a title-cased epithet or a poem's named thing takes a `typography-keep` row.

Why: `lint` folds case, so a mid-sentence "Daedra" passed; the first run found six in core and Tamriel Rebuilt.

Rejected: a `lint` term (it folds case); `breed`'s `quoted_start`, which would flag quoted titles; exempting the `proper-nouns.tsv` phrases ("Príncipe Daedra"), which DEC-0046 lowers in prose.

## TOOL-0879. A mod store stays in canonical order (2026-12-14)

Rule: `mod-coverage` reports a store file whose text is not its records' canonical text (`tools/mods/store.py#unordered`); `python3 -m tools.mods.store normalize --layer ID` fixes it. Every store writer goes through `tools/mods/store.py#write_file`: `rename_topic.py` too, so a renamed topic moves to its place and nothing else does, and `generate prune`.

Why: a rename kept the renamed topic where its old id sorted, and a links commit appended PfP's journal lines to their topics. Nothing checked the order, so TR's and PfP's Dialogue.json drifted 600 lines, which the next canonical write would have moved.

Rejected: keeping a rename's file order (ec09f61b), right only while some stores were not canonical; failing the read, which would stop every tool on a hand edit.

## TOOL-0881. A `links.tsv` row can cover one layer's copy of an entry (2026-12-14, extends TOOL-0869)

Rule: in the game with what a mod layer loads after, a journal entry or spoken line shows the copy of the last layer that writes it. A row whose id reads `<layer>:<id>` covers that layer's copy alone: it replaces the plain row of its side, dialogue and topic there (`tools/links/linkmap.py#Manifest.for_line`), and no other game reads it. It lives in the file of the layer whose topic it names (DEC-0814) and is stale when unused.

Why: one row counted every copy of an id. Core's IC17_Witch entries mark "mina" twice and PfP's once, so TR en-dropped "mine" for PfP's copy.

Rejected: a new column (a format change for every file); allowing several counts on one row, which would pass a copy that lost a marker.

## TOOL-0882. A module only imported is keyed by its code (2026-12-15, extends TOOL-0873)

Rule: a build record and a check key hold a Python module that their processes only imported by `tools/build/inputs.py#code_digest`: the sha256 of its syntax tree with docstrings, comments and positions dropped, marked `code:`. The trace tells an import read, or align's key read through `inputs.read_source`, from any other (`tools/checks/trace.py#import_read`); a module also read as text, a source that does not parse, and every other file keep their bytes' sha256. The check runner keeps code digests by bytes across runs (`tools/checks/cache.py#Hashes.code`).

Why: renumbering a TOOL placeholder in `tools/checks/mod_source.py` staled every mod build; core's linkmap then waited on three long rebuilds.

Rejected: compiled code objects (their docstring and line layout vary by Python version); keying the unit suite or the align cache by code (tests read sources as text; align would parse its modules every run).

## TOOL-0884. `linkmap` walks spoken lines in a mod layer's game with what it loads after (2026-12-14, extends TOOL-0869)

Rule: `tools/links/linkmap.py#with_findings` runs the full check over that game, spoken lines included, with its speakers, twins and placements. An unreachable row of another layer stays that layer's, as in the own game, unless the line's text lost a link the row makes on another line there, or in the layer's own game when the layer whose copy shows lacks the row in its own game (`#text_fault`, `#copy_judges`). That game using a row excuses no text fault of the layer's own game, whose players lack the other layers. A spoken finding only that game has answers to the layer's `keep/links-baseline.tsv` as kind `with-spoken` (`#with_identity`); journal findings stay gated. A parent's check that computes this game marks only the rows it uses there (`below_only`).

Why: PfP lines heard with TR loaded were never checked. The walk found 59 findings on TR (Factions repeats 43), all real: PfP's speaker changes kill TR markers or revive core's, and PfP's rewritten lines owe TR topics. Fixes need PfP texts and rows a TR file cannot hold yet, so the baseline holds them.

Rejected: adding rows now; gating at once.


## TOOL-0885. A `links.tsv` row can hold only in the game with another layer (2026-12-15, extends TOOL-0881)

Rule: a row whose id reads `+<layer>:<id>` covers line `<id>`, spoken or journal, in a game that loads `<layer>` with the row's chain alone, whatever copy it shows. There it replaces the plain row of its side, dialogue and topic (`tools/links/linkmap.py#Manifest.for_line`); a copy row (TOOL-0881) replaces both. It sits in the file of the layer whose check walks that game, stale when that game does not use it. A marker that a row another game applies declares, on the row's dialogue or any when it names none, is that game's to judge: no game showing it plain calls it dead (`#declared_elsewhere`), and the `phrase-forms` gate takes the row in an order that loads `<layer>` (`tools/links/phrase_forms.py#conditional_targets`, `#Declared`).

Why: the owner, 2026-12-15: PfP's lines carry TR markers, live only with TR loaded, under rows that hold only in the game with PfP.

Rejected: exception rows in TR's own game; copy rows for spoken lines (PfP's speakers change links on TR's own lines too).


## TOOL-0886. Drop rows and reach in the game with another layer (2026-12-15, extends TOOL-0885)

Rule: a `drop` row with id `+<layer>:<id>` is a layer's own row that hides the row of its side, dialogue and topic in a game loading `<layer>` alone, an inherited `link` row of its own id included (`#layer_rows` keeps that row for it); it is stale where it hides none (`tools/links/linkmap.py#Manifest.for_line`, `#Manifest.without_drops`). The walk of that game skips an unreachable row no actor can say with its answer (`NO_REACH`, `#with_findings`). In every game, rule 2 leaves a marker no actor reaches to rule 6, which calls it dead.

Why: the owner, 2026-12-15: TR links that PfP's speakers turn off take game-scoped drops, with no text change; reachability wins, so a line no actor can say in that game owes no link.

Rejected: plain drop rows (TR's own game keeps the link); en-drop rows (the English link is not at issue); skipping unreachable markers only in that game (a row for one is unreachable everywhere).


## TOOL-0887. `just precommit` also checks each set outside the bundle (2026-12-15, amends TOOL-0526)

Rule: when the working tree changes a check input beyond prose docs (`docs/`, a top-level `.md`), `just precommit` runs `just check-quick <head>` for each set outside the bundle before core's (`tools/checks/sets.py#heads_to_check`). That run rebuilds the set's stale game, which core's linkmap reads. On a prose-only tree it instead rebuilds the stale records of each game outside the bundle (`tools/checks/sets.py#refresh`, as `just build-records <head>` does), since those games go stale whenever master's core changes. The recipe exits with the first failing run's status.

Why: core's run holds the bundle's set alone (TOOL-0647), so six Tamriel failures reached master on 2026-12-15 and surfaced only at the release gate. Doc checks run only in core's set. A docs-only precommit after another commit changed core failed core's linkmap on a stale Tamriel game (2026-12-15).

Rejected: always running those sets (a warm, unchanged run still cost 18 s per docs-only commit); rebuilding in core's check run (its build chain plans only the bundle's layers); a hand-kept list of the paths each set reads (it goes stale; the traced cache already skips what did not change).


## TOOL-0891. A journal entry that extends another is held to its shared sentences (2026-12-16, extends TOOL-0733)

Rule: `twin_drift.journal_groups` also groups an English sentence of `copies.SENTENCE_WORDS` words or more that two entries of one journal hold after the same English sentence, or both first. Each member's Spanish is the sentence in its place (`tools/mods/copies.py#sentence_pairs`); an entry whose sides do not pair stays out. The `twins` check and the batch copy gate both count these groups as kind `journal`.

Why: entries were compared only by whole English, so a later stage that repeats an earlier entry and adds a sentence (TR_m7_HO_TT_05 120 against 110) was never compared with it.

Rejected: any shared sentence, in any journal or after any sentence (6 TR hits, 4 of them a pronoun or a dropped subject pointing back to the sentence before); a new keep kind (`journal` rows already excuse groups).


## TOOL-0892. `speaker-sex` reads an infinitive and an object pronoun (2026-12-16, extends TOOL-0462)

Rule: `tools/checks/speaker_sex.py#masculine_self` also reads a masculine word after a first-person verb and a copular infinitive ("temo quedar atrapado", `INFINITIVE`), after "me" and a verb that puts the speaker in a state ("me pone nervioso", `OBJECT`), and after "me pongo", "me puse", "ponerme", "me veo", "me vi". After "que", "me tiene" takes a thing for object ("lo que me tienen preparado") and passes.

Why: the Codex pass of 2026-12-16 found two such lines women say (core 130208973669912037, 1638734833268324166) that the check passed: it read only a copula right after the subject.

Rejected: any verb before the infinitive ("podría" and "debería" are also the third person); bare "verme" ("ven a verme primero").


## TOOL-0895. An `own-speaker-split` row splits the mod's own line by speaker sex (2026-12-17, extends TOOL-0497, TOOL-0783)

Rule: an `own-speaker-split` row of a mod layer's `overrides.tsv` names a spoken line the mod writes, pinned to its filters as `split` is. The plugin writes it filtered Male, then a Female copy `<id>W`: the Male record with our own Spanish alone. One spec (`tools/mods/generate.py#own_split_spec`) gives both own-split kinds their axis and copy id for the build, `mapped_keys` and `topic_order`. `esm-reverts` holds each half to its exact sex, and so each half of a line the parent splits: the sex the parent's half has (`tools/mods/generate.py#parent_halves`), never any sex. Reject existing splits, deleted, voiced, donated and textless lines. `twins` uses the build's `speaker_copy` flag even when a copy precedes its line.

Why: The owner chose core's split for Tamriel_Data's crusader line. Its words apply to any class and `_english` pins them.

Rejected: widening `speaker-split` (its readers would count a mod line twice); pinning the whole record (a typo fix in a new pin would refuse the row).


## TOOL-0896. A set's head names the bundle layers it loads without (2026-12-23, plan/261113-1846, extends TOOL-0647, TOOL-0655)

Rule: `[mod] without`, on a set's head alone, names the bundle layers its players cannot load. Those, and any layer that sits on one, leave the set's installs, replays, clash checks, erratas and audience views (`tools/layout.py#Tree.left_out`). A layer that is only `after` one stays. `just play` and the Nexus example omit such a set, since each loads one game with the whole bundle.

Why: Rebirth brings its own patch, delays the Dark Brotherhood itself and replaces the official Firemoth, so a Rebirth player loads none of our three layers. With them in, `load-order` and `layer-clash` counted an install nobody has.

Rejected: a manager of named install sets (plan/261113-1846/D2: only one set needs it); listing the dependents by hand; a filter in each reader.


## TOOL-0897. A mod layer may delete a topic (2026-12-23, plan/261113-1846, extends TOOL-0624)

Rule: a DELETED Dialogue of the mod deletes every Spanish id it maps to (`tools/mods/renames.py#Maps.erased_by`), lines and all, as the engine does. One the parent does not hold deletes nothing. A line after a deleted topic is refused. The topic's type comes from the English masters, as a deleted record can lose its own.

Why: Rebirth deletes "pack of nix-hounds", and the generator refused the record, so every check that builds the layer's whole game stopped there. OpenMW erases the topic with its lines (`apps/openmw/mwworld/esmstore.cpp#ESMStore::load`).

Rejected: go on refusing it; drop the record, which would leave the Spanish topic alive beside the English deletion.


## TOOL-0898. A plugin danmw-inspect refuses for a topic's type is handed over mended; a check whose program fails prints no summary (2026-12-23, extends TOOL-0583, TOOL-0676)

Rule: `tools/checks/inspector.py#run` gives danmw-inspect a copy without each DIAL DATA that is not one byte long, and the original of every other file. `script-compile`, `merge-order` and `link-oracle` exit 2 with no summary when their program fails, so a draft layer fails too. Delete `mended` once the danmw that `flake.nix` pins reads such a file; a test fails when it does.

Why: OpenMW skips such a type (`components/esm3/loaddial.cpp#Dialogue::loadData`), danmw-inspect refused all of Rebirth for one, and the draft setting showed that failure as one problem among others.

Rejected: a rule in the runner, which cannot tell one problem from nothing read.


## TOOL-0899. A draft's speakers end no link row's protection (2026-12-23, extends TOOL-0765, TOOL-0771)

Rule: a parent's `linkmap check` and `prune` keep each row a draft below needs, but do not count the lines only a draft's actors can say (`tools/links/linkmap.py#merged_below`). A row on such a line stays unjudged until the layer leaves draft.

Why: Rebirth, half translated, gives speakers to core lines that no vanilla actor says, and core's check then failed on rows that prune would have deleted from core.

Rejected: prune those core rows now, for a game no player has; leave drafts out of the check, which could delete a row a draft needs.


## TOOL-0900. The extract proof of a unit plan counts a split line's halves apart (2026-12-23, extends TOOL-0715)

Rule: `strings units` and `run prepare` count a string by its English record and the Spanish key it lands on (`tools/mods/batch.py#Proof`).

Why: a line core splits by sex or speaker is one record of the mod and two Spanish ones, so the proof read the two halves of 22 Rebirth lines as one row selected twice and refused the whole topics part.

Rejected: let a row repeat as often as it was selected, which would pass a half extracted twice while the other is missed.


## TOOL-0901. The batch copy gate reads a split half's speaker sex from the build (2026-12-23, extends TOOL-0735)

Rule: `tools/mods/copies.py#Copies` takes a line's speaker sex from the record the build places (`placed_sexes`), and the mod's own only for a line placed with none.

Why: core splits "I am a priest" by speaker sex, and the mod's one record of it says Any. The gate then read "sacerdote" and "sacerdotisa" as two wordings of one line and never tried the `twins-sex-words` rows.

Rejected: a twins-keep row per pair, which would also pass a later drift between the halves.

## TOOL-0902. `just game=<layer> play` plays a set that cannot load with the rest (2026-12-23, extends TOOL-0515, TOOL-0896)

Rule: `game` names the head of the set to play. `tools/build/playtest.py --layer` then writes that set's install (`tools/layout.py#Tree.installed`) to a profile of its own, and `just playtest-build` builds only the layers of the game asked for. The player's own lines of our mods the game lacks go, their `.omwscripts` lists included (`absent_scripts`).

Why: Rebirth loads without Patch for Purists, Expansion Delay and our Firemoth, so `just play` left it out and nobody could look at it. One profile for both games would mix their saves.

Rejected: a second recipe, which would repeat the build and the start; editing the player's `openmw.cfg` by hand.

## TOOL-0903. A mod layer may join a set by name (2026-12-23, plan/261113-1846, extends TOOL-0896)

Rule: `[mod] set` names the head whose set the layer joins while its parent stays the layer its records build on (`tools/layout.py#Layer.joins`). It loads after the head, plays only in the head's game, and its erratas and checks run with the head's (`Tree.head`, `Tree.below`). With `in_parent` it ships in the head's folder (`Tree.host`).

Why: a layer entered a set only by sitting on its head. Rebirth's add-ons master the game's files alone, so a parent of `rebirth` would make each Spanish add-on master a plugin its English does not need, which the build refuses. Without a set they would join the bundle, whose players have no Rebirth.

Rejected: lifting the refusal (plan/261113-1846/RI2); folding the add-ons into `rebirth`, whose player may leave any of them off (research/3/D8); a head per add-on, which would never check it beside Rebirth.

## TOOL-0904. A mod layer may take a donor layer's Spanish for identical English (2026-12-23, plan/261113-1846)

Rule: `[mod] donors` names mod layers of the same parent (`tools/layout.py#Layer.donors`). A string with no own entry and no parent's Spanish takes the first donor's own entry for the same record key, field and English (`tools/mods/generate.py#Donors`), before any shared name. A line's text passes only where both layers declare the same sex change on it. A donor's `cell-names` row serves a cell the taker's English mod names exactly so (`tools/tree/cell_table.py#donated`). A donor gives only what its own store and cell table hold, so two layers may donate to each other. It joins no set, order or install of the taker. An own string or cell row that repeats a donor's is refused, and `python3 -m tools.mods.generate prune` deletes it.

Why: Rebirth's patch plugins restate records that `firemoth` and `pfp` have translated already, for players who load neither. One owner per Spanish string keeps the copies from drifting, and an edit to the donor makes the taker's build stale.

Rejected: copying the Spanish by script (plan/261113-1846/RI3); matching by English alone, which gives a line another record's sense (RI4); giving the donor's `names` rows, which name no record; letting the taker's `names` row beat a donor's entry, since a row does not beat the parent's Spanish either.

## TOOL-0905. A layer may load before its set's head, and leave it the records both write (2026-12-23, plan/261113-1846)

Rule: A layer that joins a set by `set` names the head in its `after`, or the head's `after` names it. `[mod] leaves_to` names a later layer of the same set; the layer then answers for no record that layer's English mod writes too (`tools/mods/shadow.py#kept`). `tools/mods/source.py#load` leaves them out for every reader; `whole` gives the real file for a replay that holds both. A topic both write stays while a line of the layer's own stays, and a line after one that went is linked to the line before it. World records stay.

Why: Rebirth's patch loads before its main plugin, whose copies of the shared records are the live ones. Spanish for the patch's copies would never be seen.

Rejected: a skip in each check, which every new reader must repeat; a list of keys in the layer, which goes stale; dropping the shared topic records, which leaves the layer's own lines with no topic.

## TOOL-0906. A donor's player-sex verdict judges the same line (2026-12-23)

Rule: `player-sex-scan` takes a donor layer's row when id, topic and hash match (`tools/checks/player_sex_scan.py#ModTables.donated`). A `full-slots` row is never taken. An own row that repeats a donor's is refused and `prune` deletes it, unless its note says what the donor's lacks.

Why: a taker shows the donor's text, so a copied row states one judgment twice and can drift.

Rejected: copying rows at build time.

## TOOL-0907. `load-order` says each finding once per replay (2026-12-23)

Rule: a replay prints a difference under the first order that shows it, with the count of further orders (`tools/checks/load_order.py#Told`).

Why: a set has tens of thousands of orders, and one fault shows in most, so the count grew with each layer added and said nothing.

Rejected: a cap on the whole log, which could hide a distinct finding.

## TOOL-0908. A donor's format review clears the same string (2026-12-23)

Rule: A donor layer's `format-reviewed` row lets the taker's string of the same record, field and English take the parent's Spanish, where both layers have the same sex change on the line (`tools/mods/generate.py#Donors.review`). A donor's own entry comes first. An own row whose every string a donor clears is refused, and `prune` deletes it.

Why: both layers have one parent, so the review read this very pair of texts.

Rejected: copying the rows, which states one ruling twice and can drift.

## TOOL-0909. `load-order` keeps a layer's mod before the one it leaves records to (2026-12-23)

Rule: where a layer declares `leaves_to`, no order tried loads its English mod after the English mod it leaves records to (`tools/checks/load_order.py#left_ahead`). Each may still stand anywhere else before its overlay.

Why: the layer has no Spanish for the records it leaves, so the other order is not supported (TOOL-0905).

Rejected: fixing both mods in place, which would not prove where a player may put them among our plugins.

## TOOL-0910. A mod layer may fold a topic its mod adds into its parent's (2026-12-23, extends TOOL-0730)

Rule: A mod layer's own `topics.tsv` row may give a Spanish id a parent's topic has when its note reads `<DEV id>: <why>`, the id a live entry of that layer (`tools/mods/renames.py#Maps.folds`). The mod's lines, links and AddTopics go to that topic, whose DIAL the plugin holds once, and its lines stand before the ones the topic holds (`tools/mods/topic_order.py#target`). The build refuses the row without the entry, a fold into no topic, and a line whose id the parent's topic holds. A Choice written with bare words pairs with the parent's quoted one (`tools/tree/literals.py#quoted_choices`).

Why: Rebirth's patch mends the English id of three vanilla topics by a new topic each; core's Spanish never had the slip. It leaves the old "wild nix hounds" lines on, so after them its own would never answer.

Rejected: a second Spanish id, which shows the player two topics of one name; the parent's lines first, which hides the mod's.

## TOOL-0911. A mod's edit of a line copy its parent dropped is not written (2026-12-23, extends TOOL-0730)

Rule: Where the masters ship one INFO id under two English topics the parent folds into one, the parent holds one copy: the one with its line's speaker, conditions and filters, or of copies alike in those, the one whose `topics.tsv` row names the Spanish id (`tools/mods/renames.py#Maps.held_copies`). A mod's edit or delete of the other copy maps to no key (`Maps.spare_copy`), so no plugin writes it. A line that names no copy is refused. The build reports a mod that deletes one folded topic, or deletes or gives new conditions to the held copy, and leaves its partner (`Maps.copy_problems`).

Why: Rebirth's patch turns off 389879302635925829 under the typo "pligrimage" and leaves "pilgrimage" on. Both landed on core's one line of "peregrinaje", so nobody answered the topic. The dropped copy is no line of the Spanish game, so an edit of it has nothing to change there.

Rejected: a `keep-parent` override row, which someone must think of for each such line; skipping whenever the mod leaves the partner alone, which would lose an edit of the held copy.

## TOOL-0912. The build's lines are replayed as they ship (2026-12-23, plan/261111-1152)

Rule: whoever merges a mod layer's built or placed records in its mod's place takes them from `tools/mods/overlay.py#build_file`, which writes each INFO twice in its topic's chain order, as the shipped plugin does (`restated`). The generator's own order proof does too (`tools/mods/topic_order.py#replay`).

Why: OpenMW keeps a known INFO in place when its `prev_id` is unchanged, even where another line has since come between. Core stores 22736241442127721775 of "work" so. Rebirth's patch moves it back beside that line: the shipped plugin did, but the build called the order impossible, and `linkmap` and the text checks read the topic in an order no player sees.

Rejected: a keep row, or a rule that the order cannot matter (Larrius Varro can match two of the lines in one state); mending core's `prev_id`, which leaves the next such line; writing the copies into the built records, which every reader would have to skip.

## TOOL-0913. A donor's twin brings its excuse (2026-12-23, extends TOOL-0904)

Rule: `player-sex` excuses a twin a mod layer splits itself by the store `_note` ("identical:", "reworded:") of the record that gives its Spanish: the layer's own, else the donor's (`tools/checks/player_sex.py#twin_excuses`).

Why: the note is about the text, and the donor's store holds both. Rebirth's patch takes pfp's reworded twin of 1475766503070330006.

Rejected: a copy of the note in the taker's store, which would need a copy of the record, and `prune` drops that.

## TOOL-0914. A mod layer answers for its own markers and rows (2026-12-23, extends TOOL-0813)

Rule: on a mod layer, `phrase-forms` reports a dead or bad `.top` row only of the layer's own table. A marker in a text the parent or a donor gives may name a topic absent from the layer's game where the giver's own check accepts it as absent (`tools/links/phrase_forms.py#Taken`). A topic the giver's game has and this one lacks, such as one the mod deletes, is still a fault, and so is a marker through a parent's row that opens nothing.

Why: core marks topics only Tamriel Rebuilt has (DEC-0814). Patch for Purists loads with it, so its check passed. No order holds Rebirth and Tamriel Rebuilt, so the Rebirth layers failed on core's own lines and rows.

Rejected: skipping every text that is not the layer's own, which hides a link that breaks when a mod deletes its topic; declaring core's links again in each Rebirth layer.

## TOOL-0915. A set may load before riders of its parent's folder (2026-12-23, plan/261113-1846/D11, amends TOOL-0655, TOOL-0658)

Rule: a head's `[mod] before` may name a rider (`in_parent`). Every layer the bundle loads after that rider, unless the set leaves it out, must be late too, or `tools/layout.py#Tree` refuses the head: so no pair of the bundle's changes order. The bundle and every other set keep their order. A set's folder says so where a player pastes: its block and its `@LATE@` bullet tell them to move the riders' lines below it (`tools/mods/release.py#late_riders`), and a `LEEME.txt` without `@LATE@` stops the release. Rebirth names Bethesda's official add-ons. Its layers' own runs judge the clashes, since the add-ons' never see the set, and each row says what Rebirth loses.

Why: Rebirth's readme (5.7) loads those plugins after its own files. Loaded before them, `rebirth-patch` hid the sentence and the topic link that Entertainers adds to Dulnea Ralaal's Greeting 7 (171343168140283456).

Rejected: leaving that one line out of `rebirth-patch`, or keeping the order: the owner chose the readme's order for all of them (2026-12-23), since both alternatives leave every other shared record in an order the English game does not have; a new load position for the add-ons in every install, which would change the bundle's order.

## TOOL-0916. A record the mod renames shares a Spanish name under its new English (2026-12-23, extends TOOL-0671)

Rule: before `lint` groups the names that share one Spanish, it drops an ancestor's row whose record the layer, or a nearer mod ancestor, restates under other English words. The English comes from the last build's strings report (`tools/terms/glossary.py#english_names`). A record restated under its old name keeps its row.

Why: a `names` row holds no record id, so TOOL-0671 could not see that a core record was the layer's. Each record Rebirth only renames was judged against its own old English, a name its game never shows: 341 findings, nearly all of them false.

Rejected: a `shared-names-keep` row for each, which says two names are one thing where the game has one name; dropping every restated record, which hides a real pair: Rebirth keeps core's "Hlervu Locket" (exquisite_amulet_hlervu1) beside "Hlervu's Locket".

## TOOL-0917. `load-order` reads path grids as the engine does and the log on the layer's whole game (2026-12-23, extends TOOL-0784)

Rule: a path grid the English mod writes with no points or no connections must be gone, as a DELETED one must. A 0,0 grid is an interior's only when a loaded interior has its name (`tools/checks/load_order.py#grid_states`). The replay judges the errata log on each layer's records on its English mod, as the errata build does (`tools/build/errata.py#on_english`).

Why: OpenMW erases an empty grid on purpose, and an exterior's grid may bear its region's name (`apps/openmw/mwworld/store.cpp#Store<ESM::Pathgrid>::load`). Rebirth empties grids and names one "Ashlands Region", so the check called them not live. Its shipped plugin holds no cell, so the replay expected core's Suran Slave Market doors without the owner Rebirth gives them.

Rejected: keep rows for right data; a second copy of the empty-grid test, which `tools/mods/merge.py#Cells` models.

## TOOL-0918. A mod layer puts its parent's filter back on a line (2026-12-23, extends TOOL-0485)

Rule: a `restore-filter <slot>` row of a mod layer's `overrides.tsv` writes the parent's filter in that slot of a line the mod changes, and keeps the mod's others. It is pinned to the mod's filters and the parent's filter together. The build refuses a stale row, and one on a line the parent lacks or the mod deletes, on a slot the parent leaves empty, or on a filter the mod already has. The build, its keys and order, and `esm-reverts` read the line's filters from one place (`tools/mods/renames.py#Maps.declared`).

Why: Rebirth's patch turns `PcSex 1` into `PcSex 0` on three greetings, so men heard "señora" and "muchacha" (DEV-MRP-8).

Rejected: new words for men, which the clips do not say; an `audience-keep` row, which leaves the fault in the game; a row that spells the filter out, which a change in core would leave behind.

## TOOL-0919. The Finder's own file is no folder entry (2026-12-23, extends TOOL-0854)

Rule: `tools/checks/trace.py#entries` leaves `.DS_Store` out of each folder it lists, so a folder's listing in a build record or a check key is the same with or without one. A walk that only asks whether the file is one records nothing (`tools/checks/trace.py#Recorder.tables`). A step that opens it still records it.

Why: git ignores the file, so a check run's snapshot has none while the checkout may. A layer built in the checkout then read as stale in the snapshot ("layers gained, lost or renamed an entry"), and one built in the snapshot as stale in the checkout, though no input differed. A walk of the voice clips asked the kind of each entry, so a Rebirth build made in the checkout stopped core's `linkmap`, which reads that build and cannot make it (2026-12-27).

Rejected: deleting the file, which the Finder writes again; leaving out every file git ignores, since a build may read one.

## TOOL-0920. The menu texts serve every OpenMW the release supports (2026-12-27)

Rule: `l10n` holds the engine's `es.yaml` files to the newest OpenMW's English, plus the keys that OpenMW dropped and an older supported one still shows (`tools/checks/l10n_check.py#RETIRED`). A retired key must have its Spanish and its placeholders, in any place of the file; one the pinned English has again fails. Where both versions share a key and its English changed, the Spanish follows the newer.

Why: OpenMW 0.52 dropped eight lighting texts that 0.51 shows, and the release supports both. Held to 0.52 alone, the check would have made us delete them, and a 0.51 player would read English.

Rejected: a second pinned OpenMW checkout, for a few texts; letting any extra key pass, which hides a misspelled one.

## TOOL-0921. A mod layer ships its own book pictures, drawn from SVG (2026-12-27, extends TOOL-0517)

Rule: a mod layer's Spanish book pictures are SVG files in its `picture-svg` part, their words outlines of our font. `tools/build/bookart.py` with `--layer` renders each to its `pictures` part. They ship in the layer's folder, in the folder that holds a rider and in the bundle (`tools/mods/release.py#copy_pictures`), and `just play` loads them. A picture takes its own file name, the mod's with `_es`, and the layer's book tag names it.

Why: Rebirth shows two pictures with English words. One is Bethesda's Sadrith Mora map with an X, so its drawing is core's map; the other is a painting no trace can hold. A mod layer's folder copied only clips and catalogs, so a picture would have been left out unseen. Under the mod's own name, the English one would win in a game that loads the mod's folder after ours, squeezed into our map's box.

Rejected: rows in core's `bookart` table (its check reads core's books and Bethesda's archives); reading the mod's texture at build time (the painting has to be redrawn anyway).
