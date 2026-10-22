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

Rule: Each layer's `terms/collection.json` is the one source for lookup, lint, name fixes and casing; concept ids survive a rendering change, and `just term-index` writes an untracked index under `tmp/`. A documented term has a nonempty `rationale` and any other lists `limitations`; each decision ref names a live entry; a child layer's new term needs a rationale, and an inherited one changes only by an override with a reason and a ref. A sense rule excuses a class of lines and an exception one line; neither excuses a name, and either fails as stale when it excuses nothing.

Why: a verifier needs one answer before disputing a term; an exception per record misses the next line in that sense.

Rejected: one TSV per concern (they drifted).
Rejected: a tracked term index (generated; its links broke on heading edits).
Rejected: deriving provenance from the rationale (relabels partial terms still open).

## TOOL-0087. Required check evidence and thresholds (2026-09-08)

Context: the owner authorized the reliable-checks increment after the run 31
trial. The shell wrapper could hide command failures behind filtered output;
individual reporting tools can also exit zero with findings.

Decision: preserve each command's logs and exit code, and separately enforce
the required result thresholds. Lint consumes structured findings; name/rank
issues block completion while prose findings remain visible under the existing
commit rule. Type mismatches, unknown words and variety hits must be zero.
Missing/malformed summaries fail. A later success cannot erase an earlier
failure. The existing strict just build recipe already propagates failures.

Consequences: each attempt has a new directory, atomic versioned receipt and
source/rule fingerprints; changed inputs or incomplete execution cannot pass.
Read-only status checks current inputs and preserved logs. External English
masters and installed dictionaries remain environment dependencies; recheck
after environment changes. Check evidence neither approves translations nor
proves application, and does not update allowlists or shared review state.

## TOOL-0106. Check proposed spellings before application (2026-09-08)

Run 40 discovered valid redecorar only after source application, making an
allowance change require a fresh application basis. Add an explicit read-only
spell-batch diagnostic over complete proposed dialogue/book text before result
registration and application preflight. Reuse corpus tokens, es_ES dictionary,
allowances and record exclusions; preserve topic-aware locations and input/rule
hashes. Unknown words fail the diagnostic. Invalid inputs, dictionary failures
and observed snapshot drift cannot count as clean results.

Generated writer/verifier tasks request this check and report dictionary gaps
to the orchestrator. Allowances still require an explicit researched decision;
agents may not silently add them or distort accurate Spanish to appease the
dictionary. A diagnostic does not grant review or application approval, enforce
batch membership against a prepared run, or replace final whole-corpus checks.
It writes no state or source and introduces no automatic rollback. Rerun after
text/rule changes; dictionary and environment versions remain unbound.

## TOOL-0137. One-line install: a release config directory OpenMW chains (2026-09-09)

Context: installing the translation meant editing openmw.cfg by hand (two `data=` lines, four `content=` lines) and running `openmw-iniimporter` over `data/Morrowind.ini` to carry the character-creation questions and level-up messages, which live in the ini and in no plugin (`apps/openmw/mwgui/charactercreation.cpp:45` reads them from `Fallback::Map`). The importer is not in the dev shell and not something a player should need.
Decision: `just release` assembles `release/tes3-es/` (the built plugins, the tracked `data/` assets, and an `openmw.cfg` with `data="."`, the four `content=` lines and the ini text as `fallback=` lines) and zips it. A player adds one line, `config="/ruta/a/tes3-es"`, at the end of their openmw.cfg. OpenMW's `config` and `fallback` options are both composing (`components/files/configurationmanager.cpp:182`, `apps/openmw/options.cpp:84`), and a relative `data=` in a chained config resolves against that config's own directory (`processPaths(variables, path)`, configurationmanager.cpp:385), checked at references/openmw commit f4bec41444214a7903bebd178389ca22ca13f646 (openmw-0.51.0). `scripts/fallback.py` replicates the importer's key rule (Section:Key -> Section_Key, verbatim value after the comma; `apps/mwiniimporter/importer.cpp` mergeFallback) for the 60 text keys only: the Question sounds and gameplay numbers are not a translation's to change, and a missing key fails the build rather than shipping an English question. Rejected: distributing a full Morrowind.ini for players to copy over their own (clobbers their settings, and OpenMW never rereads it).
Consequences: `just release`, `scripts/fallback.py`, five tests in tests/test_fallback.py (139 pass), README "OpenMW setup" split into Players and Development, `release/` ignored. Not yet verified on a real OpenMW install; the first player report or a local run closes that.
Status: applied.

## TOOL-0142. Every link tool uses one model of the engine's keyword match (2026-09-09)

Rule: A tool that asks whether a text hyperlinks a topic uses
`tools/tree/protect.py#trie_matches` and `#resolve_overlaps`. They mirror
OpenMW's KeywordSearch (references/openmw f4bec414,
`apps/openmw/mwdialogue/keywordsearch.cpp`): a match starts at the text
start or after a separator, needs nothing after it, and overlaps go to the
longest match. One project policy sits on top, `protect.whole_word_only`.
The reference text is read whole-word, so an accidental prefix link
("entrega" in "entregado") is never a demand. A rewrite is credited with
every link the engine makes.

Why: a whole-word regex reported false drops ("sanador" in "sanadora")
and missed real prefix links (`guar` in "guardia"). `topic_collisions.py`
kept its own model longest and missed thousands.

Rejected:
- A whole-word or leftmost-longest regex in any tool.

## TOOL-0175. The topic pairing is a committed registry, checked by `just topics` (2026-09-10)

Context: `align.pair_topics` guessed the English-Spanish topic pairing on every run -- four heuristic stages behind a 15-row `topic-pairs.tsv` -- so a rename, a lost entry or a changed filter could silently re-pair a topic and nothing failed.

Decision: (1) `topics.tsv` at the root is the registry: `master, kind, topic_en, topic_es, note`, one row per Topic record of either language, sorted by master in load order, kind, then `topic_en` case-folded; an empty side (no Spanish record of its own, or no English original) needs a note. Only `Topic` rows are required: Greeting, Voice, Persuasion and Journal ids are identical in both languages, so a row of another kind records a divergence that should not exist (the three `HH_...TreaClaro` journals). (2) `scripts/topics.py seed` writes the registry from the current pairing, keeping the notes already written; `check` reports a live record with no row on either side, a stale row (including one naming another kind or master), an over-claimed id and a Spanish id of another kind that no English master carries, exits 1 on any, and warns when the stages would pair a topic differently. (3) `pair_topics` takes the registry as stage 0: a row's pair is forced, an empty-sided row takes its topic out of the running, and the four stages only run for what the registry does not name; an id naming two records in one master (`Imperio`) stays with the stages, and `topic_collisions.english_ids`, which has no master, keeps them too. (4) `topic-pairs.tsv` is retired into it, `rename_topic.py` rewrites the row of every master it renames in, and `just topics` joins `just lint` and the check set at 0 problems.

Rejected: rows for Journal/Greeting/Voice/Persuasion (identical ids; a rule is cheaper than 3200 rows); requiring every English Journal or Greeting record to have a Spanish one (a plugin need not override a record); blocking one-sided rows in `english_ids`, which lost the `Fuerte Frostmoth` links its own vote recovers.

Consequences: 2195 rows (2192 Topic, 3 Journal), 13 without an English topic and 39 without a Spanish one, notes on all of them; `tmp/aligned.tsv` byte-identical, `just topic-graph` 0/0, `just lint` name rows 0; `check` costs about seven seconds. Nine unsettled pairings and the three mangled journal ids are STATUS deferred items. Tests in `tests/test_topics.py` and `tests/test_topic_pairs.py`; 320 tests.

## TOOL-0177. Alignment coverage is a gate: every live field of either language is in a pair (2026-09-10)

Context: `tmp/aligned.tsv` holds pairs, so the two remainders are invisible in it -- a live English field no Spanish record translates, and a live Spanish field with no English original. `just align` printed "931 unclaimed English lines listed for review" for the first, which overcounts (a topic paired twice reports its own claims as spare), and counted the second not at all.

Decision: (1) `align.Coverage` collects both while the records are in memory -- every live English field, the ones a Spanish field claimed, and every Spanish field dropped for want of English -- and `align.py` writes them to `<out>.coverage.tsv` (side, type, id, topic, field, layer, source, text) beside the table; `just align` stays the only producer and nothing parses `src/` twice. Live means what the alignment means: `align.FIELDS` types and fields only, no DELETED record, no blank field; Cell names and Dialogue topic ids are identity, not fields, and are gated by `just topics` and rename_cell.py. (2) `scripts/coverage.py check` reads the sidecar against `coverage-keep.tsv` (side, type, id, field, note; `*` for every field of a record), reports `en-only`, `es-only` and `stale` one line each, writes `tmp/coverage.tsv` with the first 80 characters of the text, and exits 1 on any. A stale row is its own problem class: an exception that excuses nothing is a decision that no longer describes the tree. (3) `align.rename_stubs`: where one live entry and one DELETED stub of a topic in a file carry the identical text, the stub names that entry's vanilla id. It is consulted only where nothing else found English, so it cannot move a row. (4) `just coverage` runs it; `scripts/pass6/checks.py` gains the command and a metrics branch requiring all three counts 0.

Rejected: adding rows to `aligned.tsv` for the unpaired side (every consumer reads it as pairs); re-running the pairing inside `coverage.py` (a second parse for data align already has); exception rows for untranslated lines (that is a translation run, not a note).

Consequences: the stub rule paired 160 journal and quest-name lines, additions only (45485 -> 45645 rows, no row changed); the first reading is 122 en-only, 46 es-only, 0 stale, 2 kept, so `coverage` is not on the `lint` line yet -- the en-only side is a 121-record translation run and the es-only side is alignment residue, both STATUS deferred items. Tests in `tests/test_coverage.py`; 337 tests.

## TOOL-0179. Duplicate dialogue is a gate: the loader replay, `just dupes` (2026-09-11)

Context: a Spanish plugin translates a master by overriding its records, and DEC-0178 found it adding instead -- an invented info id puts a second line in the topic, and a renamed topic leaves the English one standing. Nothing measured either, because both are invisible in a table of pairs: the duplicate is a pair, and the English topic is a record nobody claims.

Decision: (1) `scripts/dupes.py` replays the four Spanish plugins over the three English masters with the loader's dialogue semantics, cited in its docstring against references/openmw at openmw-0.51.0 (f4bec41): topics are shared by case-folded id and a plugin re-declaring one appends into the InfoOrder the masters filled (store.cpp:1062-1083); `insertInfo` overwrites a known id and re-assigns its deleted flag, so a later live record resurrects a deleted one (infoorder.hpp:20-59); `removeDeleted` runs once, in `Dialogue::setUp`, after the last content file (infoorder.hpp:72-85, loaddial.cpp:118-122, store.cpp:1007-1013); a DELETED Dialogue erases the whole topic with every info any master or earlier plugin gave it (esmstore.cpp:450-455, store.cpp:1087), and that branch continues without re-pointing `dialogue`, so an INFO after a DELETED DIAL lands in the previous topic -- the replay reproduces the bug and a deletion file therefore carries no infos. (2) `check` reports `line` (a live Spanish info a surviving English info of the topic still fires beside, on `align.entry_shape`; both the invented and the English id, and an entry with neither text nor sound file is not a line on either side), `topic` (a `topics.tsv` Topic row with both sides filled and differing whose English topic survives with infos) and `stale`, exits 1 on any, exceptions in `dupes-keep.tsv` (kind, topic, id, note; `*` id for a whole topic). (3) `report` prints the plugin x class table of the probe behind DEC-0178. (4) `just dupes` joins the `lint` line and the check set.

Rejected: reading `tmp/aligned.tsv` (a duplicate is a pair, so the table cannot see it); trusting the topic pairing for the `line` rule (the firing signature is what the engine compares); an exception row for a line that is simply unfixed.

Consequences: first reading 7 line, 335 topic, 0 stale, no exceptions; the check set has ten checks and `just dupes` costs about fifteen seconds. Tests in `tests/test_dupes.py`; 359 tests.

## TOOL-0181. One reader and one policy for the exception files (2026-09-11)

Context: five TSV exception files and the term exceptions inside `terms/*/collection.json` each had their own reader and their own idea of what a stale row costs: `coverage` and `dupes` failed on one (TOOL-0177, TOOL-0179), `links` printed "1 exceptions matched nothing" and passed, `topic-graph` counted them on stderr, `lint` reported "44 stale" and passed. An exception that excuses nothing is the record of a decision that no longer describes the tree, so a checker that tolerates one is not measuring what it claims to.

Decision: (1) `scripts/keeps.py` is the reader for every TSV exception file: `#`-comment lines only whole-line (a note is prose and may contain `#`), a required `# col1<TAB>col2...` header line the reader checks against the columns the checker asks for, exactly as many fields as columns with every field required and stripped, `*` only in the column the file allows it, duplicate keys refused, keys compared case-folded. `Keeps.match` returns the key that excuses a finding -- the exact row, else the wildcard rule -- `Keeps.stale(used)` the rows nothing used, `Row.stale_line(check)` the one line a checker prints, and `keeps.summary` the `K stale (J kept)` fragment every one of these summary lines now ends with. (2) `links`, `topic-graph`, `coverage` and `dupes` read through it, print `<check>: stale <file>:<line> <key> <note>` one line per stale row and exit 1 on one; `glossary.py check` keeps its JSON exceptions but prints and fails the same way. `scripts/pass6/checks.py` requires stale 0 for links, topic-graph and lint as it already did for coverage and dupes. (3) `variety-keep.txt` is read a second time as `just variety`'s own keep file: a listed record is still scanned and a row with no peninsular usage left is reported, but it does not fail the run, because that file and `spell-nofix.txt` are also the registry of records no script may rewrite and a row can stop excusing a hit while still earning its place.

Rejected: moving the files or renaming their columns (the notes are the value, and a rename is a diff nobody can read); a shared reader for the two `Type:id` protection lists (they are a registry, not one checker's exceptions); deleting the `variety-keep` and `spell-nofix` rows that no longer excuse a hit, or gating on them (an owner call, in STATUS).

Consequences: stale is 0 everywhere -- the one `link-keep.tsv` row went (DEC-0173 rewrote the line, so the topic links again) and 44 term exceptions did, 43 dropped because the Spanish now carries the term or because DEC-0178 deleted the record, one re-keyed to its renamed topic; lint 50 prose findings, name rows 0. `just variety` reports 10 stale rows of 71 and `spell-nofix.txt` has 16 of 28 that no unknown word is left in, both owner calls; 514 of the 8249 words of `spell-allow.txt` no longer occur in any Spanish text, a sweep of its own. Tests in `tests/test_keeps.py`; 381 tests.

## TOOL-0182. Numbers that cannot be zero yet are ratcheted, and the check set runs on commit (2026-09-11)

Context: four counts the check set records are gated by nothing -- lint `prose_issues` 50, variety `stale` 10, the `topics` heuristic warnings 18 and the live Spanish topics the pairing cannot place 1 -- so each could rise unseen; and the check set only ran when someone remembered to run it.

Decision: (1) `ratchet.tsv` at the root (check, metric, value, note), read by `scripts/keeps.py` on the terms of TOOL-0181, is the baseline for exactly the metrics it lists. `scripts/pass6/checks.py` compares every row after the run and records the comparison in receipt.json: above the baseline fails (`ratchet: <check>.<metric> <now> > <baseline>`), below it fails too (`..., lower it`), so the file always states the truth and an improvement is a visible diff; a row naming a metric the run did not produce is stale and fails, a metric with no row is not ratcheted. `checks.py --ratchet` (`just ratchet`) writes the last receipt's values back, keeping the notes. `topics.py` prints its warning count unconditionally and `topic_collisions.pair_topics` gained `topic-pairing: N tied, M unpaired`, so both counts come off a summary line like every other metric. (2) `.githooks/pre-commit` (installed with `git config core.hooksPath .githooks`, `just hooks`) runs `sh scripts/pass6/checks.sh` when the staged tree touches `src/`, `scripts/`, `terms/`, `ini/`, `tests/`, a root `*.tsv`/`*.txt` or the `justfile`, and the unit tests as well when `scripts/` or `tests/` are staged; a docs-only commit prints one line and exits 0, and `SKIP_CHECKS=1` bypasses it with a warning. The staged tree is read against HEAD, so an amend of a docs-only change is docs-only here too, and the hook adds no dependency of its own: a missing `nix` still fails the spell check.

Rejected: gating the four counts at 0 (three of them are pass-6 work and an owner call, one is a diagnostic); a ratchet that only fails upwards (slack nobody spends is a baseline that lies); a `pre-push` hook (the commit is where the tree is measured); making the hook re-run `just align` or skip the spell check to be faster.

Consequences: a full hook run costs 2:34 (2:28 of check set, 6 s of tests) and a docs-only one 0.05 s; the four seeded rows are the ones above. Tests in `tests/test_ratchet.py`, the hook's branches in the throwaway-repo fixture `scratch/hook-check.sh`; 389 tests.

## TOOL-0210. Build tracked asset overrides as a TES3 BSA (2026-09-11)

Context: the custom engine consumes Morrowind-style layered archives, while
the project kept its Bookart, Sound and Textures overrides only as loose files.
Packing `data/` directly would also capture local junk such as `.DS_Store` and
would mix the OpenMW-only `l10n` tree and generated `Morrowind.ini` into the
engine asset archive.

Decision: pin `dream_archivetool` Git tag 0.1.1 in `just setup`. `just bsa` stages only
Git-tracked files below `data/Bookart`, `data/Sound` and `data/Textures`, creates
`out/tes3-es.bsa` in TES3 format, then verifies every payload. `just build`
depends on that recipe and installs the BSA beside the ESPs when `OPENMW_DATA`
is set.

Consequences: `out/` now contains one deterministic-scope asset archive for a
custom engine to load after the upstream archives. The loose-file OpenMW
release remains unchanged.

## TOOL-0223. The cell-refs gate and `rename_cell.py --repair` (2026-09-23)

Context: the Spanish plugins rename an interior by deleting the English Cell and adding a Spanish one, and an exterior by overriding its grid's name. OpenMW matches dialogue Cell/NotCell filters and GetPCCell against the current cell's display name as a case-insensitive prefix (openmw f4bec41: `apps/openmw/mwdialogue/filter.cpp:197-201, 596-599`; `apps/openmw/mwscript/cellextensions.cpp:164-175`). A deleted interior stays in the store as an empty shell (`mwworld/esmstore.cpp:449-454`; `Store<ESM::Cell>` does not override `eraseStatic`), so a filter left on the English name never fires, a NotCell fires everywhere, and a PositionCell lands in the shell. 108 such references survived from upstream (review R3).

Decision: `scripts/cell_refs.py` rebuilds the runtime cell-name set from the whole load order (English masters, then the Spanish plugins; interiors by name with deletions, exteriors by grid, region names, sDefaultCellname) and requires every speaker_cell, Cell and NotCell id and every GetPCCell/ShowMap literal to prefix a live name, and PositionCell, PlaceItemCell, AiEscortCell, AiFollowCell and CenterOnCell literals to equal one. Exceptions live in `cell-refs-keep.tsv`; a stale row fails. It runs in `checks.py` after align, and as `just cell-refs`. `rename_cell.py --repair` rewrites references to a name that is no longer live, provided some live cell starts with the new one. `align.py`'s `entry_shape` blanks Cell and NotCell filter names, as it did speaker_cell, so repairs do not unpair entries.

Consequences: 82 speaker_cell, 16 NotCell and 10 script references repaired (a 48-row map, each pair matched by identical reference lists); 1 keep row (a vanilla debug cell); `tests/test_cell_refs.py`. STATUS runs RUN-A32, RUN-A33, RUN-A34.

## TOOL-0226. The cell-refs gate reads cell arguments as the engine does (2026-09-23)

Context: an unquoted `ShowMap Plantación Dren` is read by the engine as its first word and revealed every "Plantación ..." cell; entry TOOL-0223's gate only saw quoted literals and the first cell function on a line. `rename_cell.py --repair` accepted any new name that prefixed some live cell, so a repair could widen or narrow a prefix test silently (review R7).

Decision: `scripts/cell_refs.py` checks every cell function on a line and takes each function's cell argument by position (GetPCCell, ShowMap, CenterOnCell 1st; PlaceItemCell, AiEscortCell, AiFollowCell 2nd; PositionCell 5th). A bare argument is checked as its first word, and a bare argument followed by another word is always a problem that no keep row excuses. `rename_cell.py --repair` requires the English masters (`--en`, once per master, in load order) and refuses when the new name prefixes a different number of live cells than the old name prefixed in the masters. Repair still rewrites quoted literals only.

Consequences: 25 result scripts quoted (Plantación Dren x4, Puerta Espiritual x21); 423 tests. STATUS runs RUN-A51, RUN-A52.

## TOOL-0228. Lint prose findings are a gate (2026-09-23)

Context: L02 closed the last of the 50 prose findings; the ratchet row held them at 0 while its header still called the count "not a gate".

Decision: `checks.py` passes `lint` only when name_issues, prose_issues and stale are all 0; the `lint prose_issues` row leaves `ratchet.tsv`.

Rejected: keeping the row and rewording the ratchet header.

Consequences: a new prose divergence fails the check set outright; test in tests/test_checks.py. STATUS run RUN-A60.

## TOOL-0229. Same-speaker twin drift is ratcheted (2026-09-23)

Context: the cleanup audit found about 115 groups where one NPC says one English line two ways in Spanish, the regression DEC-0056 kept meeting.

Decision: `scripts/twin_drift.py` counts groups of (speaker_id, English DialogueInfo text) whose Spanish twins differ; the speaker comes from the Spanish plugins, last one wins, and lines with no speaker id are not counted. Barks (at most 16 characters and 2 words, no `%`, DEC-0194) and variants that differ only in gender endings or articles are excluded. A `twins` check in `checks.py` records `groups`, and `ratchet.tsv` pins it so it can only fall; it becomes a gate at 0 after the sweep.

Rejected: gating now; counting cross-speaker drift, which a player does not compare.

Consequences: `twins groups 121` (393 records); tests/test_twin_drift.py. STATUS run RUN-A61.

## TOOL-0234. twin_drift.py: barks only in Voice topics, gender stems only o/a (2026-09-23)

Context: R10 found two exemptions wider than DEC-0194 and the gender rule meant. `is_bark` excused any English line of at most 16 characters and two words, so a short answer in a spoken topic ("Very well.") said two ways was never counted. `stem` also stripped -e and -es, so "continúa" against "continúe" (tú against usted) passed as a gender variant.

Decision: (1) A group is a bark group only when every one of its lines sits in a Dialogue record of type Voice (`voice_topics`); one spoken-topic line makes the whole group count. (2) A gender stem strips only o, a, os and as. "señores" against "señoras" now counts too; that pair is rare and is accepted as drift to read rather than a hole for tú/usted. Tests in tests/test_twin_drift.py.

Consequences: the ratchet rises from 121 to 122 groups. The one new group is Holmar's "Wha?" (26 lines, "¿Qué?" against "¿Eh?"), outside a Voice topic; it goes to the twin sweep (T8). STATUS run RUN-A74.

## TOOL-0240. cell_refs.py checks the English records the Spanish plugins leave running (2026-09-23)

Context: `cell_refs.py` (entry TOOL-0223) checked only live records under `src/`. An English Script or DialogueInfo that no Spanish plugin overrides still runs, with its English cell literals, against the Spanish cell names; GetPCCell and the dialogue cell filter match by case-insensitive prefix (openmw f4bec414, apps/openmw/mwscript/cellextensions.cpp:175, apps/openmw/mwdialogue/filter.cpp:196-203), so a renamed cell leaves them pointing at nothing. DEC-0236 left two such scripts open, DrothPost and IngmarTeleport (scratch/20260923-t52-unoverridden.py).

Decision: (1) After the Spanish records, `cell_refs.py` checks the English Scripts and DialogueInfos the load order leaves running: the last master's version of an id, not DELETED, with no Spanish record of the same type and id, and, for an info, whose topic no Spanish plugin DELETEs (DEC-0004) without a later one declaring it live. (2) A value that names no English cell either is skipped: it is dead in English too, and the Spanish plugins did not break it (ThiefTraderScript "Ald'ruhn", AirshipJournalScript "Hrothmund's Bane"). Comments are skipped as for the Spanish records (GlenmorilWitchCave). An English bare argument is read by its first word in both languages, so it is never the "unquoted multi-word" error. (3) A problem is fixed by a Spanish override of the record: the English record copied with bytecode verbatim (as `rename_cell.py` treats Script text) and only the cell literal changed; an info override keeps the English prev_id so the engine replaces it in place (components/esm3/infoorder.hpp:27). A record nothing runs takes a `cell-refs-keep.tsv` row with a note, which the check matches the same way.

Rejected: a rule that skips scripts nothing starts (it would need every object's script field, StartScript records and every StartScript call in both languages, for one record, dbattackScriptOLD, which takes a keep row instead). Leaving out the topic-alive test: the English infos of renamed topics are erased with their topic (DEC-0004) but would report their English cell filters and literals (scratch/20260923-t52-unoverridden.py listed four such infos, none of which runs).

Consequences: 3 overrides (Script DrothPost in Tribunal, Script IngmarTeleport in Bloodmoon, and the empty Hello 1097260391359021977 that silences greetings in the Cavern of the Incarnate, in Bloodmoon, with speaker_cell "Caverna del Encarnado"), 1 keep row (dbattackScriptOLD). cell-refs 0 problems, 2 kept. Tests in tests/test_cell_refs.py. STATUS run RUN-A82.

## TOOL-0241. cell_parity.py checks cell filter coverage by value; cell_refs.py's running records corrected (2026-09-23)

Context: a dialogue cell filter and a GetPCCell literal match every cell whose name starts with them, case-insensitively (openmw f4bec414, apps/openmw/mwdialogue/filter.cpp:196-203, apps/openmw/mwscript/cellextensions.cpp:175), and a ShowMap literal does the same over the exterior cells that carry a name (apps/openmw/mwscript/guiextensions.cpp:130-134). DEC-0236 checked that each Spanish value covers the cells its English covers with two one-shot scripts, scratch/20260923-t48-parity.py and t52-parity.py, which paired English and Spanish records by id. rename_topic.py gives the infos of a renamed topic new ids, so 339 filtered infos were never compared, and DEC-0236's "no filter loss or gain" held only for the id-paired infos: the English "Raven Rock, Mine" (topic raíces) covers the mine and its entrance, while the Spanish "Roca del Cuervo, Mina" missed the entrance and covered the abandoned shaft (RUN-A84). Separately, review R14 found two faults in entry TOOL-0240(1)'s rule for the English records left running.

Decision: (1) `scripts/cell_parity.py` compares values, never record ids. Cells pair English -> Spanish from the tree: an exterior by its grid, an interior by its own name when the Spanish plugins keep it, else by the references the renamed Spanish cell carries over (object id and rounded position). An English interior that pairs with nothing, or ties, is a problem only when a value covers it. (2) With cover(V) the Spanish names of the English cells an English value V covers, it reports a value in a live Spanish record whose cells are cover(V) of no English value of its kind (`spanish`, against the nearest V), a value in an English record left running (cell_refs.unreplaced) whose cells are not cover(V) of that same value (`running`), and an English value in a replaced record whose cover(V) no Spanish value of its kind reproduces (`english`). Filter and GetPCCell values are one kind, ShowMap values the other. A value that covers no cell at all is left to cell_refs.py. Exceptions in cell-parity-keep.tsv (kind, value, note). (3) It is a gate in checks.py, `cell-parity`, at 0 problems and 0 stale. (4) Entry TOOL-0240(1) is corrected: a Spanish DELETE of a topic removes the master infos for good, even when a later plugin declares the topic again (the DELETE erases the Dialogue with its infos, apps/openmw/mwworld/store.cpp:1087-1093), and DialogueInfo records are keyed by (topic, id) on both sides, since the engine orders and replaces infos per dialogue; entry TOOL-0240 said "no later one declaring it live" and keyed infos by id alone.

Rejected: keeping id pairing with a topic rename map (rename_topic.py re-ids infos, so the map would have to be rebuilt for every rename, and a merged or split topic has no one-to-one ids). A committed English -> Spanish cell table (it would repeat what the doors and references already say, and drift). Treating ShowMap like a filter over every cell (ShowMap never marks an interior, so it would report the Holamayan monastery, the Gyldenhul barrow and Sargon's "Vas" when nothing is wrong).

Consequences: `just cell-parity` recipe; scratch/20260923-t48-parity.py and t52-parity.py are superseded. 2885 cells pair (the 2 unpaired are the empty "Vor Lair" interiors, which nothing names); 415 Spanish values in 5080 uses, 421 English values, 14 values in English records left running. Run on the tree before RUN-A84 it reports Raven Rock and one more, the Ashlander lore line pequeño secreto 118536899228082123 whose `ShowMap Nchuleft` marked "Nchuleftingth" but not the ruin it describes (fixed in RUN-A88). `cell_refs.Ref` records the script function. R14 moves no cell-refs finding on the tree. Tests in tests/test_cell_parity.py, tests/test_cell_refs.py, tests/test_checks.py. STATUS runs RUN-A86, RUN-A89.

## TOOL-0245. cell_parity.py compares paired records one to one; fixes from review R15 (2026-09-23)

Context: entry TOOL-0241(2) compared cell values only as sets: a Spanish value passed when its cells were cover(V) of any English value of its kind. Review R15 found that this accepts a value swapped for a sibling value: on the tree of commit 4506a297 the Scripts brerasScript, rothisScript and treboniusScript read `GetPCCell "Vivec, Coliseo, Foso"` where their English reads "Vivec, Arena", and both covers exist elsewhere in the tree, so nothing was reported (fixed since in b13a09ef, R12). R15 also found three smaller faults: `Pair.mapped` required a Spanish name too, so a Spanish override that empties a named exterior's name went unseen by ShowMap parity; a renamed Spanish interior that two English interiors would claim went to the alphabetically first; and entry TOOL-0241(4) cited the Dialogue erase at store.cpp alone.

Decision: (1) Where pairing is unambiguous, records are compared one to one: a live Spanish Script with the English Script of the same id, a live Spanish info with the English info of the same (topic, id), both among the English records the Spanish replace. Each side's values give a multiset of (kind, cells), cover(V) on the English side and the runtime cells on the Spanish; a difference is a `record` finding, printed per English value against the nearest unmatched Spanish value (LOST/GAINED). Keep rows name it as `record<TAB><Type> <id>`. (2) The value-level checks of entry TOOL-0241(2) (`spanish`, `english`) now cover only the records left unpaired, which are the infos rename_topic.py re-ids and Spanish records with no English counterpart; `running` is unchanged. (3) ShowMap sees an exterior when its English cell carries a name: an emptied Spanish name is a loss. (4) A contested renamed Spanish interior goes to the English interior that shares the most references with it; the others, or all of them on a tie, are unpaired (and reported only when a value covers them). (5) An English bare multi-word argument (`ShowMap Dren Plantation`) is read by its first word, as the engine and cell_refs.py read it, instead of being dropped. (6) Correction to entry TOOL-0241(4): the load-time erase of a DELETED record is apps/openmw/mwworld/esmstore.cpp:450-454 (openmw f4bec414), which calls `eraseStatic`; for a Dialogue that is `Store<ESM::Dialogue>::eraseStatic`, apps/openmw/mwworld/store.cpp:1087-1093. The cell_refs.unreplaced docstring now cites both.

Rejected: a record pass for every info, pairing renamed topics through a rename map (entry TOOL-0241, Rejected: rename_topic.py re-ids infos and merges or splits topics). Comparing paired records as sets rather than multisets (a record that writes one value twice where the English has two different ones would pass).

Consequences: on the current tree the record pass found one problem, Arethan Mandas 2852529902886128917, whose Spanish carried 111953247520498920's `ShowMap "Maar Gan"`/`"Ebonheart"` (fixed in RUN-A96, before this change). Before (5), Ienith 360515014277765678 (English `ShowMap Dren Plantation`) read as a Spanish gain; with it, it passes. On the 4506a297 tree it reports brerasScript, rothisScript and treboniusScript (`english 'Vivec, Arena' is spanish 'Vivec, Coliseo, Foso'`). cell-parity 0. Tests in tests/test_cell_parity.py (sibling swap, ShowMap loss on a renamed "X Ruin", emptied exterior name, first-word English argument, contested interior). STATUS run RUN-A97.

## TOOL-0251. cell_parity.py pairs renamed topics' infos through topics.tsv and compares values per role; correction to 241 and 245 (2026-09-23)

Context: entries TOOL-0241 and TOOL-0245 say rename_topic.py "re-ids" the infos of a renamed topic, and TOOL-0245(2) left those infos to the value checks for that reason. It does not: rename_in_dir rewrites the Dialogue id, AddTopic literals and the topics.tsv row, and leaves every info id alone (scripts/rename_topic.py:220-222). An info of a renamed topic failed to pair only because its topic changed. Review R17 of writer 13 found this, and two more faults: the record pass of TOOL-0245(1) keyed its multiset on the ShowMap flag and the cells alone, so a speaker_cell turned NotCell filter, or turned GetPCCell condition, on the same cell passed; and TOOL-0245(5) read an English bare multi-word argument by its first word for every function, which the engine does only for ShowMap.

Decision: (1) A Spanish info is keyed by the English topic that topics.tsv pairs with its Spanish topic, plus its own id, when the pair is one to one within its master (align.master_of of the Spanish plugin directory). A merged or split topic, an id with several partners in one master, keeps its Spanish key and stays on the value checks. `just cell-parity` reads topics.tsv by default (`--registry`). (2) The record pass keys its multiset on the value's role, `ref.func or ref.where` (speaker_cell, NotCell filter, getpccell, showmap), plus the cells; a finding whose English and Spanish roles differ prints "(role <en> -> <es>)". (3) Only an English ShowMap reads a bare multi-word argument by its first word: its signature is "Sxxxx" (openmw f4bec414, components/compiler/extensions0.cpp:211), the extra words are scanned and discarded (components/compiler/exprparser.cpp:656-684), and a SkipParser drops the rest of the line (components/compiler/lineparser.cpp:278-284). GetPCCell takes one argument, "c" (extensions0.cpp:94), inside an expression: the second word is put back as an unexpected name (exprparser.cpp:349-353) and the enclosing parser raises reportSeriousError (controlparser.cpp:184-185, parser.cpp:13-16, 102-105), so the script does not compile and the value matches nothing; such an English value is skipped. `cell_parity.read_as` holds the rule and cites the source. (4) Correction to entries TOOL-0241 (Context, Rejected) and 245 (2, Rejected): rename_topic.py does not re-id infos. The infos the value checks still see are those whose ids no English info has at all (the upstream translation re-created them under new ids, e.g. Bloodmoon "booze", "latest rumors"), the infos of merged or split topics, and the English infos those replace.

Rejected: a global Spanish -> English topic map across masters (the Morrowind "my trade" is "mi oficio" and the Tribunal one "mi ocupación"; the Morrowind "Advancement" and the Bloodmoon "promotion" are both "Ascenso", so a global map would drop 33 more records to the value pass for no ambiguity the info id does not already settle). Pairing infos by id alone across topics (entry TOOL-0241(4): the engine orders and replaces infos per dialogue). Keeping the ShowMap flag as the only kind in the record pass (a speaker_cell made a NotCell filter makes the line play everywhere but there).

Consequences: 1706 Spanish topics pair one to one. The record pass compares 4265 records with cell values (was 2965); the value checks see 344 English and 346 Spanish records (were 1644 and 1646), so 1300 move from the value pass to the record pass. The record pass found nothing new: cell-parity 0. No English bare multi-word GetPCCell exists in the masters (the four multi-word arguments are all `ShowMap Dren Plantation`), so (3) moves no finding. Tests in tests/test_cell_parity.py (an info of a renamed topic swapped to a sibling filter is found only with the registry, a merged topic stays on the value pass, speaker_cell -> NotCell and speaker_cell -> GetPCCell are reported, an English multi-word GetPCCell is not read). Count script scratch/20260923-writer15-parity-count.py. STATUS run RUN-A106.

## TOOL-0252. cell_refs.py reads an English bare multi-word argument by its first word only where the engine compiles it; one rule shared with cell_parity.py (2026-09-23)

Context: entry TOOL-0251(3) settled that an English bare multi-word GetPCCell does not compile, so its value matches nothing, and put that rule in `cell_parity.read_as`. `scripts/cell_refs.py` still read every English bare multi-word argument by its first word (the `english` list in `main`), so a running English `GetPCCell Elith-Pal Mine` would be reported as a dead literal although the engine never reads it. Writer 16's task, 2026-09-23.

Decision: (1) `cell_refs.first_word_compiles(func)` holds the rule and cites the engine (openmw f4bec414). Every cell function but GetPCCell is an instruction (components/compiler/extensions0.cpp: showmap "Sxxxx" :211, centeroncell "S" :87, positioncell "ffffczz" :523, placeitemcell "ccffffX" :524, aiescortcell and aifollowcell "ccffff/l" :37, :40): the cell slot takes the first word, and the words after it are discarded by an 'x' or 'z' slot (exprparser.cpp:656-684, 699-709), read as a number by a float slot (exprparser.cpp:331-347, with a warning), or dropped by the SkipParser that ends every instruction (lineparser.cpp:278-284). GetPCCell is a function, "c" (extensions0.cpp:93), and a second word makes the script fail to compile (the chain entry TOOL-0251(3) cites). (2) `cell_refs.py` skips an English bare multi-word GetPCCell and reads every other English bare multi-word argument by its first word; a Spanish bare multi-word argument stays a problem of its own ("quote it"). (3) `cell_parity.read_as` calls the same function instead of testing `func == "showmap"`; for the prefix functions it compares, the two are the same rule. (4) Correction to TOOL-0251(3): "only ShowMap" holds among the prefix functions; among all cell functions, only GetPCCell fails. TOOL-0251(3)'s citation "extensions0.cpp:94" is wrong: getpccell "c" is registered at :93 in the f4bec414 checkout, and :94 is getwaterlevel (review R19).

Rejected: importing `cell_parity.read_as` into cell_refs.py (cell_parity already imports cell_refs; the rule belongs to the module that parses the arguments). Reading only ShowMap by its first word in cell_refs.py (CenterOnCell, PositionCell, PlaceItemCell and the Ai*Cell instructions compile a bare multi-word argument the same way).

Consequences: `just cell-refs` unchanged, 0 problems, 0 stale (2 kept); `just cell-parity` unchanged. The masters hold four English bare multi-word arguments, all `ShowMap Dren Plantation` (DialogueInfo 207417064473517776, 31249114601316122882, 2115419361728415632, 360515014277765678), so no finding moves. Test tests/test_cell_refs.py `test_english_bare_multiword_arguments` (a running English `ShowMap Raven Rock` is reported under "Raven", a multi-word GetPCCell is not, a single-word GetPCCell control is). STATUS run RUN-A111.

## TOOL-0254. cell_parity.py pairs re-created infos by entry_shape, compares script calls in line order, and takes the master from the --src directory; corrections to 251 (2026-09-23)

Context: review R19 of writer 15's entry TOOL-0251 found three faults in scripts/cell_parity.py and four errors in the entry. (F1) The value checks still saw the 344 Spanish infos whose ids no English info has (the upstream translation re-created them), and a value check cannot see a sibling swap: swapping speaker_cell between Bloodmoon infos 3150831046233128013 and 8782431546528411 (Fuerte Frostmoth <-> Poblado Skaal) on a scratch copy gave cell-parity 0. (F5) The record pass compared each role as a multiset, so two GetPCCell or ShowMap calls of one record that trade values passed; 50 English records (13 Scripts, among them devalFollow, eraldilScript, glathelScript, hannatScript, ShrineBoethiah, Sleepers, bookPilgrimsPath; 37 infos) hold two or more different values in one of those roles. (F6) `align.master_of` finds a Spanish file's master only through a `src` path component, so with --src outside src/ the topic map of TOOL-0251(1) matched nothing and every renamed topic's infos fell to the value pass without a word. Writer 17's task, 2026-09-23.

Decision: (1) A Spanish info whose id no English info has is keyed by the English info `align.dialogue_fallback` pairs it with (`cell_parity.refit_keys`): the topics as `pair_topics` pairs them (topics.tsv first), and inside a paired topic the entries by the cell-blind `entry_shape` alone, in record order where both sides hold as many of a shape. `dialogue_fallback` takes `shape_only=True` for this and skips its signature groups: `info_sig` carries speaker_cell, so where a cell name is the same in both languages a signature group pairs a swapped info with the English whose value it took, and the swap passes. What stays on the value pass: the infos of merged or split topics, a re-created info whose shape group is ambiguous, and a second Spanish copy that maps to an English key already taken (`keyed` keeps the last in load order). (2) The getpccell and showmap roles are compared in line order where both records hold as many (two or more) calls of the role, and as a multiset otherwise; such a finding prints "(in line order)". The other roles stay multisets (a dialogue filter list has no line order the engine reads as a sequence). (3) A Spanish file's master comes from its --src directory's own name (`align.master_of_dir`, "Espanol - X" -> X), and `cell_parity.check_masters` exits when a Spanish file's master is in no topics.tsv row, instead of matching nothing. `align.topic_meta` takes an optional `master` function so the fallback of (1) reads the same masters. (4) Corrections to 251: the topics.tsv row is rewritten by `update_registry` (scripts/rename_topic.py:299-314, called at :367), not by `rename_in_dir`, which rewrites only the Dialogue id and AddTopic literals; the `cell_parity.topic_map` docstring repeated the error and now names both. The Dialogue id rewrite is the block at rename_topic.py:216-225 (the test at :216-221, `rec["id"] = new` at :222; 251 cited :220-222, review R19 :215-223, and :215 is blank). "1706 Spanish topics pair one to one" should read "2147 one-to-one pairs, 1706 of them renamed" (`topic_map` holds 2147 pairs; in 1706 the Spanish id differs from the English). Three of the records 251 left to the value pass are harmless: the Morrowind-plugin copies of 6148285413040923321 and 1985516512255215012 ("Compañía del Imperio del Este", English "East Empire Company"), which the Bloodmoon plugin's copies of the same topic and id override, and the English 389879302635925829, which Bethesda shipped twice, under "pilgrimage" (topics.tsv pairs it with no Spanish topic) and under the typo "pligrimage", whose copy "peregrinaje" translates and the record pass compares.

Rejected: letting `refit_keys` use the full fallback, signature groups first (the swapped Bloodmoon pair is caught only because Fuerte Frostmoth and Poblado Skaal are translated; with a cell name the same in both languages, as "Ald Velothi" and "Gnaar Mok" in the test, the signature follows the value). Line order for every role (a speaker_cell is one value per info, and the filter list is compared as a set of conditions). Taking the master from the file path alone with a warning (the gate would still pass on a tree it could not read; the registry is the list of masters, so an unknown one is an error).

Consequences: all 344 re-created infos pair; the record pass compares 4608 records with cell values (was 4265) and the value pass sees 1 English and 3 Spanish records (were 344 and 346): the English 389879302635925829 under "pilgrimage", the two shadowed Morrowind-plugin East Empire Company copies, and the Tribunal-plugin "Botas del apóstol" info 9517257952310121711, whose English key the Bloodmoon plugin's re-created copy 484428438144599013 takes. On the scratch copy the Bloodmoon swap is now two record findings (DialogueInfo 8782431546528411 "english 'Skaal Village' is spanish 'Fuerte Frostmoth'", and 3150831046233128013 the other way); on the real tree cell-parity stays 0. 53 paired records are compared in line order, 48 of them with two or more different English values; no paired record has unequal counts in an ordered role. Not changed: `rename_topic.master_of_dir` still goes through `align.master_of`, so a rename_topic.py run on a plugin directory outside src/ names the master "_" and updates no registry row (it warns "no registry row named that topic"). Tests in tests/test_cell_parity.py: a re-created info is compared with the English its shape pairs; two swapped re-created infos whose cells keep their English names are found (and pass unswapped; the same test passes, wrongly, with the signature groups on); two GetPCCell and two ShowMap calls that trade values are found, a call more on one side stays a multiset; the master from the plugin directory name outside src/, and an unknown master stops; the same English topic "my trade" as "mi oficio" in Morrowind and "mi ocupación" in Tribunal, a sibling filter in either copy found. The value-pass tests now use an English topic whose shape group is ambiguous. Count script scratch/20260923-writer17-parity-count.py. STATUS runs RUN-A112, RUN-A113, RUN-A114.

## TOOL-0256. The pre-commit hook lists staged paths unquoted, so an accented file under src/ runs the check set (2026-09-23)

Context: commit ae7abea6 changed the Choice labels in two Tribunal dialogue files, `0680_asesino_podía_atacar.json` and `0700_extraños_mecanismos.json`, plus STATUS.md. Its hook printed "nothing the checks read is staged; skipping the check set". The hook (.githooks/pre-commit) listed staged paths with `git diff --cached --name-only` under the default `core.quotePath=true`. That prints a path with a non-ASCII byte in double quotes with octal escapes (`"src/Espanol - Tribunal/22_Dialogue/0700_extra\303\261os_mecanismos.json"`), so the filter `^(src/|scripts/|terms/|ini/|tests/|justfile$|[^/]+\.(tsv|txt)$)` never matched it. The Spanish topic files carry accents in their names, so any commit that touched only such files and docs skipped every check. `scripts/pass6/checks.py` itself reads `git diff --cached --name-only -z` and was not affected. Review R21 counts ae7abea6 as the only commit of 175 wrongly skipped. Writer 18's task 6 and review R21 A, 2026-09-23.

Decision: (1) Both hook calls run `git -c core.quotePath=false diff --cached --name-only ...`, and a comment says why. A path with a `"`, a backslash or a control character is still quoted. No tracked path has one, and the check set's own path reading (`-z`) is unaffected. (2) The full check set on the tree after the fix covers what ae7abea6 skipped, and it passed (RUN-A119). (3) Test tests/test_pre_commit_hook.py runs a copy of the hook in a throwaway repository with a stub `scripts/pass6/checks.sh`. A staged `src/.../0700_extraños_mecanismos.json` runs the stub, and a staged `scratch/notas-extraños.md` still skips it. The first case fails on the old hook. The test clears every `GIT_*` variable, because inside a hook `GIT_INDEX_FILE` would point the throwaway repository at this one.

Rejected: `-z` in the hook (the shell pipeline reads lines; -z needs a NUL-aware filter for no gain here). A global `git config core.quotePath false` in `just hooks` (it would change every git command's output for the user, and a fresh clone would not have it).

Consequences: an accented dialogue file now runs the check set. STATUS run RUN-A119, commit 7f071afd.

## TOOL-0257. cell_parity.py compares every live Spanish copy of a key, and pairs line-order calls before dropping those that cover nothing (2026-09-23)

Context: review R21 found two faults in 254. (F2) `keyed` kept only the last record of each key in load order (the old scripts/cell_parity.py:404), on the Spanish side too. Tribunal 9517257952310121711 and Bloodmoon 484428438144599013 both refit (TOOL-0254(1)) to the English key (boots of the apostle, 30678111231429010357), so the Tribunal copy fell to the value pass, which cannot see a sibling swap. That copy is live whenever Bloodmoon is not loaded. (F5) The line-order pass of TOOL-0254(2) built its lists after dropping every value whose cover is empty (the old :522, :525), then zipped them (:535). A call that covers nothing, dead in English or a dead Spanish literal, therefore shifted the calls after it onto the wrong partner: English `Nowhere / Ald Velothi / Gnaar Mok` against Spanish `Ald Velothi / Gnaar Mok / Ninguna parte` passed. Writer 18, review R21 B-C, 2026-09-23.

Decision: (1) New `keyed_all` returns every record of each key in load order. The record pass compares each live Spanish copy of a key with the English record. `keyed` keeps the last record per key and is used for the English masters only, since the engine keeps the last English record. (2) The ordered roles (getpccell, showmap) are paired over all of a role's calls, empty covers included, with the count test (as many on both sides, two or more) applied to that full list. A pair with an empty side is skipped: a dead literal is cell_refs.py's to report. The multiset comparison still drops empty covers as before.

Rejected: keeping the last Spanish copy and sending the earlier ones to the value pass (the fault). Comparing the ordered roles over the non-empty covers only (the fault). Reporting a pair with an empty side as a finding (it would duplicate cell_refs.py for Spanish, and for English it would report a vanilla dead literal).

Consequences: the record pass compares 4611 Spanish records with cell values (was 4608). The three added are the Tribunal "Botas del apóstol" copy 9517257952310121711 and the two Morrowind-plugin East Empire Company copies (6148285413040923321, 1985516512255215012) that the Bloodmoon plugin's copies shadow. 254 called those harmless, and they are now checked all the same. The value pass sees 1 English record (389879302635925829 under "pilgrimage") and 0 Spanish (was 3). No paired ordered role on the tree holds an empty cover, so no finding moves. cell-parity 0. Tests in tests/test_cell_parity.py: a Morrowind-plugin copy of an info that took its sibling's cell, under a correct Bloodmoon copy of the same id, is found. A dead first English ShowMap and a dead last Spanish one, with the other two moved up a line, are found as "english 'ShowMap Ald Velothi' is spanish 'ShowMap Gnaar Mok' (in line order)". Both pass on the old code. Count script scratch/20260923-writer18-parity-count.py. STATUS run RUN-A122, commit 13537ecd.

## TOOL-0259. cell_parity.py's line-order pass reports an English call that covers cells against a Spanish one that covers none; corrections to 257 (2026-09-23)

Context: review R22 of commit 13537ecd (TOOL-0257(2)) found that the line-order pass skipped every pair with an empty side. For ShowMap that hides a loss. ShowMap sees only named exteriors, so a Spanish literal that starts only an interior's name covers nothing, yet cell_refs.py accepts it because the literal names a live cell. English `ShowMap "Raven Rock"` / `ShowMap "Holamayan"` against Spanish `ShowMap "Roca del Cuervo"` / `ShowMap "Monasterio"` gave 0 problems; the code before 13537ecd reported "LOST Holamayan" (scratch/20260923-review-r22/showmap_interior.py). With one call on each side the multiset comparison still finds it, so only a record with two or more calls of the role was blind. Writer 20's task 1, 2026-09-23.

Decision: (1) In the line-order pass a pair is skipped only when its English side covers nothing (a call dead in English asks for nothing). An English call that covers cells against a Spanish call that covers none is reported like any other line-order finding: "english 'ShowMap Holamayan' is spanish 'ShowMap Monasterio' (in line order)", then "LOST Holamayan". (2) The module docstring says the rule "a value that covers no cell is cell_refs.py's to report" has this one exception. (3) Corrections to 257. Decision (2) should have said "a pair whose English side covers nothing is skipped", and the Rejected paragraph's "Reporting a pair with an empty side as a finding (it would duplicate cell_refs.py for Spanish...)" is wrong for the Spanish side: cell_refs.py checks that a literal names a live cell, not that ShowMap can show it, so the two checks do not overlap there. A dead Spanish literal is now reported by both, which costs nothing. Rejecting an English-side report still holds (a vanilla dead literal is not the translation's fault). In 257's Consequences, "Both pass on the old code." should read "Both swaps pass the old gate; both tests fail on it." The old zip is at :536, not :535.

Rejected: sending the Spanish ShowMap literals that name only an interior to cell_refs.py as problems (cell_refs.py checks names, not what a function can reach; the cover sets belong to cell_parity.py, which already computes them).

Consequences: `just cell-parity` stays 0 problems on the tree: no paired ordered role holds a Spanish call that covers nothing. Test tests/test_cell_parity.py `test_a_spanish_showmap_naming_only_an_interior_is_lost_in_line_order` (R22's two-call case; fails on the old code with 0 problems, passes unbroken). The existing `test_a_call_that_covers_nothing_keeps_its_place_in_line_order` still passes: its moved case now also pairs the English Gnaar Mok with the dead Spanish "Ninguna parte" inside the same record finding. STATUS run RUN-A127.

## TOOL-0260. twin_drift.py reads a keep file, twins-keep.tsv; the twins ratchet is 0 (2026-09-23)

Context: DEC-0258 left `twins groups 2` in ratchet.tsv: two groups differ on purpose (Eno Hlaalu's "With this Belt", info 327162818482521907, cinto/zapatos; Vedam Dren's advancement line, 26003290602717310479 / 26392230222764727173, ascenso/subirte de rango), and twin_drift.py had no way to exempt a group, so the ratchet could not reach 0, and a new drift group arriving in the same commit that settled one of the two would pass unseen. 258's Consequences named the fix: an exemption file in the shape of topic-graph-keep.tsv. Writer 20's task 8, 2026-09-23.

Decision: (1) New twins-keep.tsv, read through keeps.py: columns `kind, who, en, note`; kind "speaker" (who is the speaker id, en the English line, as tmp/twin-drift.tsv prints them), keys case-folded, no wildcard, note required. (2) A group a row matches is not counted; a row that matches no group is stale: twin_drift.py prints `twin-drift: stale twins-keep.tsv:N ...` for it and exits 1. The summary line becomes `twin-drift: N groups, M records, S stale (K kept) -> <out>`, K the groups a row excused. (3) checks.py reads that line; the twins check records `groups` and `stale` and fails on a stale row, as every exception file does (TOOL-0177, TOOL-0179). (4) The two DEC-0258 groups are its first rows, and `twins groups` in ratchet.tsv is 0, so any new group fails the check set.

Rejected: keying a row by info id (Eno Hlaalu's group is one id in five topics, and Vedam Dren's two ids are the two copies; the group itself is speaker plus English, which is what the report prints). A gate in checks.py on groups == 0 (the ratchet at 0 already fails any rise, and keeps one mechanism for the count).

Consequences: `twins groups 0`, 2 kept, 0 stale. Tests: tests/test_twin_drift.py `KeepTests` (a kept group is not counted; without the row it counts; a row that excuses nothing is stale and exits 1); tests/test_checks.py reads the new summary and fails on a stale row. keeps.py's list of files names twins-keep.tsv. STATUS run RUN-A130.

## TOOL-0261. twin_drift.py counts speakerless drift per topic and English; spoken topics ratcheted, Voice topics reported (2026-09-23)

Context: TOOL-0229 left out every line with no speaker id ("different NPCs saying one line a little differently is not drift a player compares"). Writer 19's recount (scratch/20260923-writer19-speakerless.py, -speakerless.tsv) found 475 such groups of one topic and one English line whose Spanish differs: 452 in Voice topics (Hello, Idle, Attack, Flee, Thief) and 23 in spoken topics. A speakerless line in a spoken topic is said by a population (a class, a faction, the guards of a cell), and a player who asks the same topic of two of its members does compare the answers: "¿Qué querías preguntar?" and "¿Qué quieres preguntar?" (Greeting 9), "patrono de carniceros" in one priest's list of lesser saints and not in the next. About nine of the 23 differ only in the article before %Faction ("del %Faction" for a Guild, "de la %Faction" for the Legión or a House), which follows the faction filter. Writer 20's task 9, 2026-09-23.

Decision: (1) twin_drift.py also groups the lines with no speaker id by (Spanish topic id, English text). A group with a line outside a Voice topic is a `speakerless` group; a group said only in Voice topics is a `voice` group. (2) The exemptions of 229 and 234 apply to both (barks in Voice topics only; o/a gender variants), and one is added for every group, speaker groups included: the article before %Faction, contracted or not ("del", "de la", "al", "a la", "el", "la", "los", "las"), is read as agreement, since %Faction expands to the name of the faction the line's filter names. A dropped preposition ("del %Faction" against "%Faction") still counts. (3) twins-keep.tsv takes kind "topic" (who is the Spanish topic id) for a speakerless group that must differ. (4) The report is tmp/twin-drift-speakerless.tsv (kind spoken or voice, topic, en, variants, ids), and a second summary line, `twin-drift speakerless: N spoken groups, M records; V Voice groups, W records (not ratcheted) -> <out>`. checks.py records `speakerless` and `voice`; ratchet.tsv holds `twins speakerless`, and `voice` has no row. It is left to the Voice pass, where barks are varied across sibling records on purpose (DEC-0194).

Rejected: grouping by the English topic (tmp/aligned.tsv carries the Spanish topic id, the name the player sees, and the report and keep file name the same thing). Ratcheting the Voice groups (most are bark wording varied on purpose, the optional Voice units are not planned, and a ratchet row would make every Voice edit that moves the count rewrite it). Exempting the %Faction article only in speakerless groups (a speaker line can carry a faction filter too; the rule is the same).

Consequences: on the tree before the sweep, 25 spoken groups (102 records) and 442 Voice groups (1194 records); the speaker count stays 0 (2 kept). Writer 19's 23 and 452 used an older tree and no %Faction rule. Tests in tests/test_twin_drift.py `SpeakerlessTests` (a spoken-topic group counts and a Voice one is apart; other topics and speaker lines do not join; the %Faction article is agreement and a dropped preposition is not) and `KeepTests` (a kind "topic" row excuses a speakerless group); tests/test_checks.py reads both lines, and the speakerless line is required. STATUS run RUN-A131; the sweep is RUN-A132.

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

## TOOL-0281. twin_drift.py compares the halves of a sex-split line through twins-sex-words.tsv (2026-09-24)

Context: `tools/checks/twin_drift.py#split_by_sex` let twin_drift.py skip any pair of variants that
are the Male and Female halves of a line split by speaker sex (DEC-0274),
since "sacerdote" / "sacerdotisa" is not an o/a ending. The skip is
blanket: an edit to one half that the other does not follow is never
reported (review R27 fix 2). 275's Rejected also says a keep row per split
line would have been "about 70 rows"; in fact 58 of the 71 pairs differ only
in agreement, which gender_only already accepts, and only 13 pairs, in 9
kinds of difference, need anything more. Writer 25, 2026-09-24.

Decision: (1) The halves are compared: the Male text, with the rows of a
new exception file twins-sex-words.tsv applied, must differ from the Female
text only in gender agreement (gender_only, with the %Faction article
pinned as between copies of one faction). A row names a masculine word or
phrase, the feminine one the Female half says instead, and a note; it
applies to a pair when its masculine side is in the Male half and its
feminine side in the Female half, matched case- and accent-insensitive on
whole words, longest rows first. (2) Nine rows: sacerdote/sacerdotisa,
guardián/cuidadora (the Temple priestess, DEC-0277), monje/monja,
príncipe/princesa, ropero/costurera, peleadores/peleadoras, and the three
reworded clauses that keep a topic id: the monks' "me defiendo cuerpo a
cuerpo y desprotegido" / "practico la defensa cuerpo a cuerpo y el arte de
pelear desprotegido", the healers' "sin armas y desprotegido" / "sin armas y
con el cuerpo desprotegido", the crusader's and warrior's "soy mi propio
armero" / "de las labores de armero me encargo yo misma". (3) The file is
read by keeps.py like every exception file (header `# masculine<TAB>feminine
<TAB>note`); a row no pair uses is stale, prints a `twin-drift: stale` line,
counts in the summary's stale figure and makes the run exit 1. (4) Tests in
tests/test_twin_drift.py: a listed word is accepted; an unlisted one is
drift; agreement alone needs no row; an edit to one half only is reported;
a listed phrase stands for a reworded clause and an unlisted rewording is
still reported; a row the halves do not use is stale, and main exits 1 on
it.

Rejected: a twins-keep.tsv row per reworded group (it excuses the group as
long as it has two wordings, so an edit to one half would still pass,
which is the defect); a built-in map of Spanish gendered nouns (it would
hold words no line uses, with no stale check); a wider stem rule in
gender_only (-e/-a would make the tú and usted forms "continúa" /
"continúe" one word, and it would apply to every twin, not only the halves
of a split).

Consequences: twins 0 / 0 stale, speakerless 0, voice 440; an edit to one
half is reported (a changed Male warrior line in a copy of aligned.tsv gives
1 spoken group). Corrects an earlier "about 70 rows". RUN-A152.

## TOOL-0301. One declared manifest holds every link exception (2026-09-24)

Rule: `layers/core/links.tsv` declares every link of every spoken
line, intended or accidental, and every English link the Spanish does
not carry, with a note where `linkmap check` demands one. It is the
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

## TOOL-0324. `keep-freeze` also fails on an uncarried keep row; receipts hash `linkmap/` (2026-10-15)

Context: once `linkmap` replaced `topic-graph` as the link gate, no gate reads the two frozen keep files any more. Its proof that every keep row has a links.tsv row lived in `linkmap/tests/test_linkmap.py#KeepFilesCarriedTest`. The pre-commit hook runs the unit tests only when `scripts/`, `tests/` or `linkmap/*.py` is staged. A dialogue commit could therefore delete a stale `en-*` row and pass, and the orphaned keep row would fail some later, unrelated tooling commit. Separately, `scripts/pass6/checks.py#basis` hashed no `linkmap/` path, so a saved receipt survived an edit of the only link gate's manifest.

Decision: (1) `scripts/keep_freeze.py` reads `linkmap/links.tsv` (`--map`, default `<root>/linkmap/links.tsv`, through `linkmap.read_map`). Every row still in a keep file must be carried by a manifest row with the same topic and id, case-folded:
- `topic-graph-keep.tsv` rows by `en-accident`/`en-drop` rows, a `*` rule by a `*` row;
- `topic-collisions-ok.tsv` rows by `link`/`accident` rows.

A row with no such manifest row prints `keep-freeze: uncarried <file>:<line> <key> -- ...`. The summary becomes `keep-freeze: N added, M uncarried (...)`, and `checks.py` records both counts and passes only when both are 0. Deleted keep files carry nothing and need nothing. On the 2026-10-15 tree both counts are 0; dropping the `en-drop * author` row from a copy of links.tsv gives 1 uncarried. `KeepFilesCarriedTest` is removed, since the check now runs on every check set, the real tree included. `tests/test_keep_freeze.py` covers the rule on a fixture: wrong kind, missing row, deleted files.

(2) `basis` also hashes `linkmap/*.tsv` and `linkmap/*.py`, so a links.tsv edit makes a saved receipt stale (`tests/test_checks.py#ChecksTests.test_a_linkmap_edit_invalidates_a_saved_receipt`).

(3) Wording: the `scripts/topic_collisions.py` docstring no longer calls the ok file part of the `topic-graph` gate. `linkmap/ORCHESTRATOR-todo.md` now presents `linkmap` as the link gate and `topic-graph` as a diagnostic. The paste-in prompt in linkmap/README.md and the todo also asks for 0 added and 0 uncarried.

This is a separate entry rather than an amendment to 321: 321 records the freeze as it was decided, and the carried rule follows from 323's retirement of the gate.

Rejected:
- Keeping the carried check as a unit test: the hook skips unit tests on dialogue-only commits, which are exactly the commits that delete links.tsv rows.
- Folding it into `linkmap check`: `--staged` skips the linkmap checks when only a keep file is staged. `keep-freeze` runs on every staged set.
- Hashing all of `linkmap/`: the README and drafts there do not change any check result.

Status: applied.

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

## TOOL-0332. `just spell` splits words at a bare escaped `\n` (2026-10-16)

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
- RUN-A178.

Status: applied.

## TOOL-0345. A run is a thin, stateless loop around the workflow (2026-10-16)

Rule: `just run prepare` ends where the translate-batches workflow starts,
and `just run finish` starts where it ends (`tools/runs/run_loop.py`).
`finish` takes an args file or chunk paths, recomputes everything from
disk on every call and trusts no journal's dry-run. It writes no phase,
receipt or ledger. It is the one way to apply a file that carries the
verifiers' `player_sex` verdicts: `batch apply` refuses such a file
without `--from-finish`.

Why: hand steps lost numbers and verdicts; stored state would need repair.

Rejected:
- One process that also launches the workflow: the Workflow tool belongs
  to the session.
- The chunk list from the journals: a failed chunk leaves none.
- Owning the sweeps: judgment, not plumbing.
- The run-state layer removed in 64144871.
- `batch apply` writing the verdicts: it sees one file, not the writer's
  text in the journals.

## TOOL-0354. `check_cell_stubs.py` is a gate of the check set (2026-10-19)

Context: DEC-0162 requires every DELETED interior to delete each
vanilla reference of its cell, one by one. Nothing checked it. The drift
review of DEC-0351 found 43 stubs short by 5674 references and
four references that only a stub in an expansion plugin can delete. The
verifier matched on refr_index alone. Indices from different masters
collide, so it undercounted.

Decision: `just cell-stubs` (leaf `_cell-stubs`, which forwards its
arguments) runs `scripts/check_cell_stubs.py` against `tmp/en`. For
every interior name that a plugin DELETEs, the union of every plugin's
deleted RefNums, (owner file, refr_index) resolved through each file's
own `masters` list, must cover every live vanilla RefNum of the cell
(`missing`). Every deleted reference must name a live vanilla RefNum of
the same object (`orphan`). `--json` prints `{"missing": N, "orphan":
M}`. In `checks.py` it runs after `esm-reverts`, passes only at 0, and
has no ratchet row. It is a structural check: in `--staged` mode it runs
when a `src/*/NN_Cell/*.json` or `00_Header.json` is staged (and, like
every check, for scripts/, tests/ or the justfile), and is skipped
otherwise. This adds to the list of structural checks.

Rejected: folding the gate into `check_esm_reverts.py`. A stub's
deletions are the one world-side exception to "equal the masters", and
a separate receipt line names it.

Consequences: `tests/test_check_cell_stubs.py` and three tests in
`tests/test_checks.py`. The receipt gains `cell-stubs: passed
{'missing': 0, 'orphan': 0}`.

## TOOL-0355. `check_esm_reverts.py` checks every non-text value against the masters (2026-10-19)

Context: the gate first checked only "reverts": a field of a record that two
or more masters define, where ours equals an earlier master. The check
skipped Cell, PathGrid, Landscape and Dialogue. So the upstream import's
changes to records one master alone defines, to cells and path grids,
and to dialogue survived until the drift review of DEC-0351.
DEC-0348(3) now requires every non-text value to equal the masters,
outside three exceptions.

Decision: the script keeps its name and the `just esm-reverts` recipe.
Its `--json` becomes `{"reverts": N, "drift": M, "stale": K}`, and it
passes only when `drift` and `stale` are 0 (`reverts` is a subset of
`drift`, kept for continuity). It compares:
(1) every record any master defines, ids case-folded. Text paths are
skipped: name, description, text, rank_names, and String GameSettings
whose id does not end in `ID`. Script logic is compared with comments
dropped and literals masked; the ShowMap, AddTopic and Choice arguments
count as text. Bytecode is ignored (DEC-0200). Travel and AI
cells must be the master's cell or its Spanish clone. Paths fold case
and slashes. A record that no master defines is a finding;
(2) cells: references that name a vanilla RefNum; each renamed
interior's clone, taken as every plugin's record of the Spanish name,
against the English cell's merged references by object and position;
cell data, except an interior's `data.grid`; and the clone's path grid;
(3) dialogue: each info against the master info of the same id, or for
a re-created info against `cell_parity.refit_keys`'s partner. Compared
are speakers, data, sound path, filters other than Cell/NotCell, script
logic, and quest_state on Topic infos. Each topic's merged order is
compared with the English order by longest run. An info with no English
partner is a finding unless it is a Female copy (DEC-0274). A
Journal index that a script writes must exist, unless the master's own
record writes it too.
Structural excuses, which need no keep row: speaker-sex splits, journal
flags (quest_state on Journal infos), and renamed topic and cell names.
Anything else needs a row in `esm-drift-keep.tsv` (`# type<TAB>id<TAB>
field<TAB>note`, `*` allowed in `field`), read through
`scripts/keeps.py`. A stale row fails. In `--staged` mode the check now
also runs for `NN_Cell/` paths, for `esm-drift-keep.tsv`, and for
`NN_Dialogue/` paths whose shape outside the text changed (the same
shape `topics` uses), so a prose-only commit still skips it.

Rejected: a separate script per kind (one receipt line, one keep file);
excusing ids by a wider heuristic than the `ID` suffix ("Acrobat" is a
class id and an English label).

Consequences: `tests/test_check_esm_reverts.py`; the receipt line gains
`drift` and `stale`.

## TOOL-0358. The plugins are the only source (2026-10-19)

Rule: `layers/core/plugins/` is the only source of the Spanish plugins.
Nothing regenerates it, and no copy of the upstream plugins is tracked.
Git history is the way back to them
(`git show fc08b69d:"original/Espanol - Morrowind.esp"`). Parity is
checked against the GOG masters (`tools/checks/check_esm_reverts.py`,
`tools/checks/check_cell_stubs.py`), never against upstream. tes3cmd is
optional, for ad hoc inspection.

Why: upstream has no authority (DEC-0348(2)), and after thousands of
edits a diff against it is noise. A tracked copy invites a tool to read
it again, and an unpack from it would wipe every edit.

Rejected:
- Keeping `original/` read-only as a reference, or under another tracked
  path.
- A `just check` that diffs the build against the upstream plugins.
- A `just unpack` that rebuilds the source from them.

## TOOL-0366. Players paste the release's cfg lines; the folder is a data directory (2026-10-20)

Amends TOOL-0137.

Context: entry TOOL-0137 shipped `release/tes3-es/openmw.cfg` and had players
chain it with one line, `config="/ruta/a/tes3-es"`. The 0.0.1 release
check found the cost. OpenMW makes the last config directory in the chain
the user config directory
(`components/files/configurationmanager.cpp#ConfigurationManager::getUserConfigPath`
returns `mActiveConfigPaths.back()`; references/openmw commit
f4bec41444214a7903bebd178389ca22ca13f646). So settings.cfg, input_v3.xml
(keybindings), the launcher's saved state, Lua storage and the logs would
all be written into our folder. Replacing the folder on upgrade would
delete them.

Decision (owner 2026-10-20): `just release` ships no file named
`openmw.cfg`. It ships `pegar-en-openmw.cfg`, a block between the marker
comments `# --- tes3-es: inicio ---` and `# --- tes3-es: fin ---`: `data=`
with a placeholder path, the three `content=` lines in load order, and the
`fallback=` lines from `scripts/fallback.py`. It also ships `LEEME.txt`,
kept in `dist/LEEME.txt`: what the release is, the steps (unzip, open
openmw.cfg, paste at the end, set the full path in `data=`, keep the
`content=` order after the masters), the language option for the l10n
strings, upgrade and uninstall. Pasting at the end puts the block after
the game's `data=` and master `content=` lines. It also overrides any
English `fallback=` line already in the file: `Fallback::validate`
(`components/fallback/validate.cpp`) writes each token into the map in
order, so a repeated key keeps the last value. The release folder is now a
plain data directory, so `data="."` became an absolute placeholder; a
relative path would resolve against the player's own config directory.

Rejected: (1) Keeping `config=` and telling players to move their settings.
It loses their data on every upgrade unless they remember. (2) `replace=`
or a `user-data=` line in the shipped cfg. Both change where OpenMW keeps
the player's files, which is not a translation's business. (3) Shipping a
complete openmw.cfg to copy over the player's own. It clobbers their other
data dirs and mods.

Consequences: installing takes a paste and a path edit instead of one
line, and the `fallback=` text now lives in the player's own openmw.cfg.
Replacing the folder therefore updates the plugins and assets but not that
text; when `pegar-en-openmw.cfg` changes, the player must replace the
pasted block (LEEME says so). Nothing in the folder is written by OpenMW,
so an upgrade is safe. README "OpenMW setup" Players rewritten; the
development setup already used plain `data=` lines and is unchanged. The
STATUS locale note no longer assumes a chained folder. LEEME names OpenMW 0.51, the version
references/openmw holds, as the minimum. Still not verified on a real
OpenMW install.

## TOOL-0367. A root VERSION file; the release ships loose files, not the BSA (2026-10-20)

Context: the 0.0.1 release check found two open points. The version lived
nowhere: `just release` always wrote `release/tes3-es.zip`, and nothing in
the folder said which build a tester had. And `just build` makes
`out/tes3-es.bsa` (entry TOOL-0210) while the release copies loose files, with
nothing recording which one players get or why.

Decision: (1) The owner chose the VERSION file on 2026-10-20. The version is the root file `VERSION`
(`0.0.1`). The justfile reads it as
`version := trim(read(justfile_directory() / "VERSION"))`. `just release`
removes `release/tes3-es` and every `release/tes3-es*.zip`, stamps the
version into `LEEME.txt` (the `@VERSION@` placeholder in `dist/LEEME.txt`)
and the comment of `pegar-en-openmw.cfg`, copies `VERSION` into the
folder, and writes `release/tes3-es-<version>.zip`. The folder inside the
zip stays `tes3-es`, so the `data=` path a tester set survives an upgrade.
README Workflow says where the version lives. (2) Settled by the engine's load order, not a taste call: The OpenMW release
ships loose files. OpenMW registers every BSA first and every data
directory after it, and the last one registered wins
(`components/vfs/registerarchives.cpp#VFS::registerArchives`, references/openmw
commit f4bec41444214a7903bebd178389ca22ca13f646). So any loose file in a
data directory overrides the same path in any BSA, and a loose folder
needs no `fallback-archive=` line for the player to add. The BSA stays
for the custom engine of entry TOOL-0210 and is not shipped.

Rejected: (1) The version only in a git tag. A tester's folder would
still not say what it is, and a build from a dirty tree would carry the
last tag. (2) The version in the folder name (`tes3-es-0.0.1/`). Every
upgrade would change the `data=` path the tester pasted. (3) Shipping the
BSA to OpenMW players. It needs one more cfg line (`fallback-archive=`),
and since loose files already override every BSA, the archive buys
nothing in OpenMW.

Consequences: a release starts with a `VERSION` bump. `release/` holds one
zip at a time. `nix develop` now provides git, rsync and zip, which
`just bsa` and `just release` call; `nix develop --ignore-environment -c
just release` succeeds.

## TOOL-0368. DIGEST.md states the live rules, and `just digest` keeps it whole (2026-10-20)

Context: DECISIONS.md and TOOLING.md hold 367 entries in one numbering
sequence, append-only, newest last. A rule's current form is often spread
over several entries (an amendment, a correction, a later ruling that
supersedes part of an earlier one), so an agent had to read both logs to
learn which rules still stand. The owner asked for a short, current digest
that agents read before the logs.

Decision: (1) The owner chose a digest on 2026-10-20. `DIGEST.md` states
the live rules by topic (scope, process, terms, register, names,
topics-links, dialogue, voice, books, journal, ui-l10n, cells,
build-tooling, checks, release), one or two plain sentences per line, each
ending with the entries it comes from: `D<N>` for DECISIONS, `T<N>` for
TOOLING, one number per cite, no ranges. Duplicates are merged into one
line citing all their entries; where two entries conflict, the later one
wins. Forms already in `terms/` are cited by term id or left to `just
term`. Entries with no live rule (superseded, finished runs, removed
tools) are listed under "History only". The logs stay as they are and are
opened only for the why. (2) Upkeep: a new entry adds or updates its
digest line in the same commit, and an entry that supersedes another
moves the old one to "History only" (AGENTS.md). (3)
`scripts/digest_check.py` (`just digest`) reads every `## N.` heading of
both logs and every `D<N>`/`T<N>` token of DIGEST.md, and reports
`missing` (an entry with no cite of its prefix; a number that heads an
entry in both logs needs both) and `unknown` (a cite that names no entry).
Both must be 0. It is `digest` in `scripts/pass6/checks.py#COMMANDS`,
selected in `--staged` mode when DECISIONS.md, TOOLING.md or DIGEST.md is
staged, and the three files are part of the receipt basis.

Rejected: (1) Rewriting GUIDELINES.md or the logs into a current form. The
logs are append-only by rule, and GUIDELINES.md holds style conventions
written for writers, not the tooling rules. (2) Ranges in cites ("D91-D99").
Both logs share one sequence, so a range spans numbers of the other file
and would hide a missing entry; one cite per entry fails closed. (3) A
check of each line's wording against its entries. No script can judge it;
the merge was spot-checked by hand (20 sampled lines read against their
entries).

Consequences: AGENTS.md reads STATUS, ROADMAP, GUIDELINES, DIGEST, README
in that order; README names DIGEST.md and `just digest`.
`tests/test_digest_check.py` and three tests in `tests/test_checks.py`.
`.githooks/pre-commit` counts DECISIONS.md, TOOLING.md and DIGEST.md as
checked paths, so a commit that touches only the logs or the digest runs
`digest` too; other `*.md` commits still skip the check set.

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
tool. (2) The one exception is the generated corrections plugin
`Correcciones (es)` (`tools/layout.py#CORRECTIONS_PLUGIN`): it translates no
master but keeps the suffix that marks the file as the project's. (3)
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

Context: in the smoke test of 2026-10-20 a greeting showed "Quieres una
pequeña sugerencia?": "¿", "¡" and "Ñ" were invisible. The English GOTY
bitmap font `magic_cards_regular.fnt` has empty slots for them, and OpenMW
reads every bitmap font as CP437
(`components/fontloader/fontloader.cpp#FontLoader::FontLoader`, references/openmw
commit f4bec41444214a7903bebd178389ca22ca13f646, tag openmw-0.51.0), so no
bitmap font can draw capital Á Í Ó Ú, long dashes or curly quotes either.
The plugins hold about 11,000 "¿", 5,100 "¡" and 20 "Ñ". OpenMW picks the
default font from the fallback key `Fonts_Font_0`;
`FontLoader::loadFont` tries `fonts/<name>.fnt`, then
`fonts/<name>.omwfont`, a MyGUI TrueType resource. The last `fallback=`
line wins (`components/fallback/validate.cpp#Fallback::validate`). The
owner tested `fallback=Fonts_Font_0,MysticCards`, OpenMW's bundled
TrueType font, in game on 2026-10-20: "¿Puedo ayudarte en algo?" displays,
and the owner approved the look. MysticCards is SIL OFL 1.1 with the
Reserved Font Names "MysticCards" and "Pelagiad", and it has no "ª" or
"º", which our text uses 21 times (eight Divayth keys such as "637ª llave
de Divayth", a diary's "6ª luna", a contract's "Artículo 1.º").

Decision (owner 2026-10-20): (1) The layer ships a renamed copy of
MysticCards with "ª" and "º" added, rather than rewriting the 21 strings.
`tools/build/font.py` (`just font`, fontTools from the dev shell) reads the
pinned MysticCards files from references/openmw, checked by sha256, and
writes the layer's `font` part and its siblings:
`layers/core/assets/Fonts/TES3ES_Cards.ttf`, `TES3ES_Cards.omwfont` and
`TES3ES_CardsFontLicense.txt`. Each ordinal is the font's own "a" or "o"
scaled to 62% and raised to cap height, over a bar as thick as the scaled
underscore. The .omwfont changes only its `Source` and gains the Codes 170
and 186; MyGUI draws a character only when both the cmap and the Codes
have it. The output is byte-identical on a rerun. (2) The name. The family
is "TES3ES Cards" (PostScript "TES3ES-Cards"), the file stem
`TES3ES_Cards`: plain ASCII with no space for the cfg value, the project
prefix so another mod's font cannot collide in the VFS, and "Cards" to
keep the lineage visible without a reserved name. Every name record is
replaced; the copyright record keeps its credit and adds the change.
(3) The OFL obligations. The licence ships beside the font: a notice
naming the original, what changed and the new name, then the original
licence verbatim with its copyright lines. The font is never sold alone,
and the derivative stays under OFL 1.1. (4) `pegar-en-openmw.cfg` ends its
`fallback=` lines with `fallback=Fonts_Font_0,TES3ES_Cards`, written by
`tools/build/fallback.py --font`; `Fonts_Font_2`, the Daedric scroll font,
is untouched. The release copies `Fonts/`; the BSA does not carry it.
LEEME says why the block changes the font and that the OpenMW import
wizard removes the `fallback=` lines, so the block must be pasted again.
(5) The `glyphs` gate (`tools/checks/glyphs.py`, `just glyphs`, in the
check set, 0 problems): every character of the plugin and ini JSON and the
l10n files must be in the cmap and the Codes, reported with its record id.
Text after `<FONT FACE="Daedric">` up to the next `<FONT` tag is skipped,
since OpenMW draws it with the scroll font
(`FontLoader::getFontForFace`). Space, tab and line breaks are exempt. The
cmap half comes from the layer's `font-coverage` table, which the font
tool writes with the .ttf's sha256, so the gate needs neither fontTools
nor references/ and fails when the table is stale.

Rejected: (1) Dropping "¿" and "¡". The RAE's Diccionario panhispánico de
dudas says the opening marks are required in Spanish and must not be
dropped in imitation of English. (2) Better Dialogue Font. It is derived
from Bethesda's font, and as a bitmap it cannot show Á Í Ó Ú or long
dashes in OpenMW. (3) Patching Bethesda's bitmap font. The same CP437
limit applies, and the font is Bethesda's to license. (4) An .omwfont named
`magic_cards_regular`, so no cfg line is needed. It is never read: the
game's `.fnt` of that name wins in `loadFont`. (5) Rewriting the 21 "ª"
and "º" strings ("637.ª" as "número 637", spelled-out ordinals). The owner
chose to keep the text.

Status: the font, the gate and the release line are in (RUN-A274, 02bc8a9d);
the 0.0.2 zip rebuilt with them holds `Fonts/` and the line. Pending the
owner's in-game check that "637ª", "¿", "¡", "Ñ" and "Á" display (STATUS).

## TOOL-0376. The `typography` gate (2026-10-20)

Context: the release sweep of 2026-10-20 found written rules that no check
enforced, after 15 item names had used "d" for "de" against DEC-0025.
Among them were inverted marks with no partner, double spaces, invisible
characters, curly quotes, the English "--", and capitals that the term
magicka.attribute, DEC-0299 and DEC-0378 lower. `lint` folds case and accents, so none of these could
live there.

Decision: `tools/checks/typography.py` (`just typography`) joins the check
set in `tools/checks/runner.py#commands_for` and fails on:
(1) marks: a "¿" or "¡" not closed in the same sentence (DEC-0049);
(2) spaces: a double space the field's English lacks; (3) invisible:
soft hyphens, no-break and zero-width spaces; (4) quotes: curly or angle
quotes (DEC-0144, DEC-0313(4)); (5) dashes: "--", except runs of three or more
hyphens (DEC-0375); (6) magicka: "Magicka" capitalized mid-sentence
(term magicka.attribute); (7) honorific: "muthsera", and "serjo" or "kena" with no
name after, capitalized mid-sentence (DEC-0299, DEC-0378).
`layers/core/keep/typography-keep.tsv` excuses a record from one rule with
a reason; a row that excuses nothing is stale and fails, as in the other
keep files. A second guard went into `lint` in the same sweep: a lone "d"
in a name field is a name issue (DEC-0025).

Rejected: (1) A capital after a comma: 138 hits, nearly all lists and
bynames. (2) The sentence-case fixer as a gate: its proper-noun table is
out of date and would lower 47 names. (3) The books' extra double spaces:
their English puts two spaces after every sentence, and the Spanish splits
more sentences, so the rule compares against the field's English instead of
banning double spaces.

Consequences: l10n files sit in `tools/layout.py#UNCHECKED`, so a commit
that stages only l10n skips this gate and `glyphs` in the hook; `just
check` still runs both.

## TOOL-0382. `coverage` pairs the Scripts that show text (2026-10-21)

Context: the release scans of 2026-10-20 (`tmp/scans/sample.md`) found
nine English scripts the player meets with no Spanish override, among them
the werewolf cure's message, the Karstaag door refusals and "Read book" on
the Sovngarde book. `coverage` read Scripts as no text, and the aligned
table has no Script rows, so no gate saw them.

Decision: `coverage` treats an English Script that shows the player text
(a MessageBox, Choice or Say literal, read by `tools/tree/literals.py`) as
one more live field (`tools/tree/align.py#script_coverage`). A live
Spanish Script of the same id pairs it; otherwise it is an `en-only` gap.
A dead or debug script is excused by an `en Script <id> *` row in
`coverage-keep.tsv` that says why.

Rejected: adding Script to `align.FIELDS`. Whole script bodies would enter
`aligned.tsv` and every reader of it.

Consequences: pairing is by record, not by literal, so an override that
still carries English literals passes; `spell` and `typography` judge the
wording. The literal reader moved out of `spell.py` into
`tools/tree/literals.py` so align can use it without an import cycle.

## TOOL-0383. `twins` groups script literals by their English (2026-10-21)

Context: the release scans of 2026-10-20 (`tmp/scans/faithfulness.md`)
found identical English Choice and MessageBox strings rendered several
ways: "raise the gold" five ways, "dispuesto" against "ansioso" for
"willing", Wraithguard shortened to "Guardamano". `twin_drift.py` compared
dialogue text only (TOOL-0229).

Decision: `twins` also groups every MessageBox, Choice and Say literal, in
Scripts and in result scripts, by its English string alone, whoever says
it. Each Spanish literal is paired by position, and only when both records
show the same number of literals. The group count is ratcheted at 0
(`ratchet.tsv`, `twins literals`). Only gender agreement is excused on its
own; a group that must differ takes a `literal any <en> <variants> <note>`
row in `twins-keep.tsv`.

Rejected: (1) Grouping per speaker or topic: 110 groups, and it split
infos reused across topics. (2) Exempting barks.

Consequences: the two "Nevermind" rows let records use either wording of
DEC-0339. Records whose Spanish id has no English record (about 300,
regenerated or Spanish-only info ids) or whose literal count differs go
unchecked; pairing them would need align to export the English id it
matched.

## TOOL-0387. The name lint measures pixels in the shipped font (2026-10-21)

Context: DEC-0025 replaces the 38-character name cap with the pixel
width of the narrowest clipping list a record can appear in. A character
count cannot tell "iiii" from "MMMM", and the lint had no font data.

Decision: `tools/checks/name_width.py` sums each name's glyph advances from
a committed table, `layers/core/tables/font-widths.txt`, and compares the
sum, rounded up, with the record's budget. `tools/build/font_widths.py`
generates the table from the shipped TTF the way MyGUI draws it (FreeType's
default load, no kerning, at the GUI font size); the table records the
TTF's sha256, and the check stops with an error if the font changed. The
budget follows the record: its type, whether a weapon has a condition, and
its enchantment's cast type. `glossary.py` reports a name over budget as
`name-shape.width` and refuses one in `fix`. Faction ranks keep their
31-character test; other names have no limit.

Rejected: (1) Measuring at check time with fontTools or FreeType: the
dev shell would need FreeType for every lint, and fontTools reads the
unhinted advances, which run about 2 to 4 % narrower than the autohinted
ones MyGUI draws. (2) A per-type character cap tuned to
the pixel budgets: it still misjudges narrow and wide letters.

Consequences: a font change needs the table regenerated with freetype-py,
which the dev shell lacks, so the regeneration test skips there; the table
test runs everywhere. Budgets assume GUI scale 1.0 and the default font
size; the measurement's margin is about 8 px, which the in-game look
checks.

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
lowest free slot: corrections rows bound lines there. (4) A plugin column in
phrase-forms: the engine merges every `.top`, so each carries every row.

## TOOL-0391. The pre-commit hook accepts a commit only on a matching receipt (2026-10-21, supersedes the staged selection)

Context: an edit, `just check`, commit loop cost about 280 CPU seconds,
and about 125 of them were the hook running checks again on content
`just check` had just verified (RUN-A331, RUN-A332, RUN-A333, RUN-A334, RUN-A335, RUN-A336, RUN-A337 measured it). The hook
was also wrong: it chose checks from the staged paths, but every check read
the working tree, so a partly staged commit was judged on content it did
not contain. Running inside the hook, the unit tests inherited git's hook
variables, and a test's `git init` set `core.bare` on the real repository.

Decision (owner 2026-10-21): (1) The hook runs no check.
`tools/checks/runner.py#commit_gate` passes only when the working tree
equals the index, no untracked file sits under a check input, and a
passing full receipt holds the index's tree and the current outside-input
fingerprint, with its basis and logs unchanged. It never falls back to
running checks; it refuses with "run just check core, then commit". (2)
`just check` runs the unit tests and every check, and records the tree a
full `git add` would produce (taken only if the working tree did not move
during the run) and the fingerprint: the MW_DATA path and its masters'
sha256, the resolved python3, just, nix, tes3conv and hunspell, their
versions, and the `references/openmw` HEAD. (3) The tests run git with
every `GIT_*` variable removed and an isolated config
(`tests/fixture_layers.py#isolated_git_env`). (4) `spell` skips `nix
develop` when the shell's hunspell and dictionary are the store paths the
flake pins (`tools/checks/spell_env.py`). (5) Same reports for less work:
an inverted index in `cell_parity.py#pair_cells`, and single loads in
esm-reverts, linkmap-learnable and twins.

Rejected: (1) Removing the hook outright: nothing would tie a commit to a
check. (2) A hook that runs a selected subset again: it repeats the work,
and its selection read the index while the checks read the working tree.
(3) Recording a tree only when the working tree equals the index: the usual
order, check then stage, would be refused every time. (4) A shared process
holding the English corpus: checks that mutate records or key on
`id(record)` would interfere, and a long-lived process can serve stale code.

Consequences: the loop costs about 125 to 145 CPU seconds; the hook about
1. Every commit, docs only included, needs a full `just check` of exactly
that tree, and MW_DATA set at commit time. `kind()` and the staged
selection are gone. A message-only amend passes, since the tree is
unchanged. `just clean` deletes the receipts.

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

## TOOL-0400. `just check` runs independent checks side by side (2026-10-21)

Context: `just check core` ran the unit tests and 25 checks one after
another: about 135 CPU seconds and 158 to 213 seconds of wall time on a
10-core machine, most of it one core busy and nine idle. The checks share
only a few files. A run with an `open()` audit hook in every Python child
(`sys.addaudithook`, a perf-study `sitecustomize`) listed each check's
reads and writes: `align` writes the English dumps under tmp/en and the
aligned table and its coverage rows; 14 checks read them; every check
that writes a file writes its own report under tmp/<layer>; no check
reads another check's report, `build`'s output or the built ini. The
trace also found a unit test of `twin_drift.main` writing the real
tmp/core/twin-drift-literals.tsv.

Decision: (1) `tools/checks/runner.py#execute` runs its jobs through
`runner.py#Pool`: `align` and the unit tests first, beside them the
checks of `runner.py#BESIDE_ALIGN` (they read nothing `align` writes),
and every other check once `align` has ended (`runner.py#jobs_for`). A
check outside the set waits for `align` by default, so a new check is
safe without a decision. (2) At most `runner.py#workers` jobs run at once:
one per core, and no more than half the physical memory holds at
`runner.py#PEAK_BYTES` each (single checks peak at 1 to 2.4 GB RSS). (3)
The receipt keeps its shape: every row is written up front in
`commands_for` order and filled as its job ends; only the main thread
writes the receipt; the tree, the fingerprint, the ratchet and the
changed inputs are taken before the first job starts and after the last
one ends. (4) Each job runs in its own process group; on any interruption
`runner.py#Pool.stop` starts no more jobs and ends every live one with
its children (SIGTERM, then SIGKILL) before the receipt is saved as
interrupted. (5) The twin-drift tests pass `--out-literals` into their
temporary directory. (6) tests/test_checks.py pins the set: a module of a
`BESIDE_ALIGN` check that names the layout's aligned or English helpers
fails.

Rejected: (1) Running every check after `align` and nothing beside it:
simpler, but `variety`, `glyphs`, `spell` and `build` would sit idle
behind it for about 10 seconds. (2) Deriving the order from a declared
read set per check: more to keep true than one set of exceptions with a
safe default. (3) A cap by cores alone: eight checks at their peak would
need about 16 GB on top of whatever else the machine runs. (4) Longest
check first, from the last receipt's timings: the receipt records no
timings, and `commands_for` order already starts `lint`, the longest
dependent check, first.

Consequences: `just check core` takes about 51 seconds of wall time, down
from 158, with the machine's load average above 30 from other jobs both
times; CPU rose from 135 to 151 seconds, the cost of sharing the cores. Every check's metrics, the ratchet rows and every log are
byte-identical to the sequential run. The console prints "Checking X..."
as each job starts and its result as it ends, so the lines interleave. A
check that comes to read the dumps or the aligned table must leave
`BESIDE_ALIGN`; the source test catches only a direct use of the layout
helpers. A unit test that writes the real tmp/ now races a check; the
open() trace is the way to find one.

## TOOL-0401. `lint` folds, matches and resolves with less work (2026-10-21)

Context: once the checks ran side by side (TOOL-0400), the
wall time of `just check core` was `align` plus `lint`, the longest check
that waits for it: 17.2 CPU seconds. A profile put 9.5 seconds in 1.0
million whole-word regex searches from `tools/terms/glossary.py#english_matches`,
5.8 seconds in `glossary.py#fold` (a Python generator over 17.7 million
characters, each with a `unicodedata.category` call) and 2.5 seconds in
46,000 `Path.resolve` calls on the three English dump paths the rows cite,
plus more in `glossary.py#validate_provenance`.

Decision: (1) `glossary.py#fold` decomposes and lowers as before, then
drops the nonspacing marks with one `str.translate` over a table that
fills itself one code point at a time (`glossary.py#_NonspacingMarks`). It
returns the same string for every code point and every row of the
aligned table. (2) `glossary.py#english_matches` tests the folded form as
a substring before running its regex: the regex matches that literal at
word boundaries, so a text without the substring cannot match. (3)
`glossary.py#load_widths` resolves each distinct cited path once, and
`glossary.py#analyze` passes `validate_provenance` a resolver that
remembers each path for the pass (`glossary.py#resolver`).

Rejected: (1) One alternation regex over every form of a scope: it
changes which overlapping forms are reported unless each match is
re-checked, more code for less gain. (2) An ASCII fast path in `fold`:
Spanish text is rarely ASCII, and the translate table already makes
every string fast. (3) A process-wide `functools.cache` on
`Path.resolve`: a long-lived caller (the voice UI, the tests' temporary
trees) could see a stale answer; the resolver lives for one pass.

Consequences: `lint` takes 6.6 CPU seconds, down from 17.2, with the same
JSON report and summary lines. `just check core` takes about 31 seconds
of wall time, down from 51 (machine load 17 to 37 from other jobs).
`tools/terms/term_store.py`, `tools/terms/typecheck.py` and
`tools/checks/spell.py` keep their own copies of the old fold; they are
not on the critical path.

## TOOL-0405. The checks run without the cyclic collector (2026-10-21)

Context: after `align`, the check set (TOOL-0400) is bound by the total
CPU of a dozen checks sharing the cores. Each loads the English dumps and
most plugin files into one large heap and exits, and Python's cyclic
collector walks that heap again every few thousand new containers.

Decision: the runner gives every check job `TES3ES_NO_GC=1`
(`tools/checks/runner.py#NO_GC`), and `tools/__init__.py` turns the
collector off when it is set. Every check is a module of `tools`, so one
place covers them all, whether the runner or a `just` recipe starts it.
The unit tests and every use outside the runner (the voice UI server,
standalone recipes) keep the collector.

Rejected: (1) `gc.disable()` in each check's entry point: two dozen edits
that a new check must repeat. (2) Turning it off for every `tools`
import: the voice UI and the unit tests live long. (3) A larger first
threshold alone: it saved less. (4) `gc.freeze()` after loading: the cost
is during the load.

Consequences: whole checks use 15-40% less CPU at about the same peak
memory (esm-reverts 13.3 -> 10.9 CPU-s, twins 8.1 -> 4.8, topics 10.7 ->
8.2). A full run took 126-129 CPU-s against 154-158 (RUN-A355). Every
metric, ratchet row, log and report under `tmp/core` was byte-identical
to a run with the collector.

## TOOL-0406. The English dumps are parsed once per content (2026-10-21)

Context: `align` writes the three English dumps (183, 20 and 14 MB), and
about a dozen checks, `align` included, parsed them again, each for about
a second with the collector off (TOOL-0405); loading the same values
from marshal takes 0.3 s. The dumps are byte-identical from one `just
align` to the next.

Decision: the dump readers call `tools/tree/english.py#load`, which
returns what `json.load` returns. It hashes the dump's bytes and keeps
the parse as a marshal file in a `.parsed` folder beside the dump, named
by that digest plus the Python and marshal versions. A hit loads the
marshal; a miss parses and writes the entry atomically, and the folder
keeps only the newest few (`english.py#KEEP`). A damaged entry is parsed
again, and every call returns a fresh object. `align.read_json` and the
plugin files are unchanged.

Rejected: (1) A path, size and mtime key: it is not the content, so it
can serve a stale parse. (2) Routing every JSON read through it above a
size: implicit, and it writes caches for any large JSON a test reads. (3)
Caching the plugin files: reading them costs more than parsing. (4) One
cache shared by all checkouts: an entry beside its dump goes with it.

Consequences: the dump readers took 53.0 CPU-s against 62.4 (RUN-A356),
with every metric, ratchet row, log and report byte-identical. A
new check that reads an English dump calls `english.load`, not
`json.load`.

## TOOL-0410. `cell-parity` finds a value's cells in a sorted run (2026-10-21)

Context: `cell-parity` spent most of its own time in `Cover.english` and
`Cover.runtime`, which tested `startswith` against every cell pair and
every Spanish cell name for each value it checks: about 23 million calls.

Decision: `Cover` keeps its pairs sorted by English name and its cell
names sorted, and `tools/checks/cell_parity.py#starting` returns the run
of names with a prefix: `bisect_left` to the prefix, then forward while
the prefix holds. Every name with the prefix sorts at or after it, and
such names sort together, so the run is exactly the set the full scan
found.

Rejected: (1) A trie: more code for the same answer. (2) Caching each
value's answer: values rarely repeat.

Consequences: `cell-parity` takes 5.69 CPU-s, down from 6.49 (RUN-A358,
the perf row), with every metric, ratchet row, log and report
byte-identical.

## TOOL-0411. `align` resolves each directory once (2026-10-21)

Context: `align` is the first job of `just check`, and every dump reader
waits for it (TOOL-0400). Its profile put about 1.7 of 13 s in
`Tree._plugin_owner` and `Tree.english_master`, which called
`Path.resolve` on every file: about 336,000 lstat calls.

Decision: `tools/layout.py#Tree.resolved` resolves a path's directory
once per tree and joins the name to it. A path whose last part is a
symlink, that holds a ".." part, or whose name is empty, "." or ".."
still goes through `Path.resolve`, so the answer is the same in every
case. A comparison over every core plugin and dump file found no
difference, and a test covers symlinked files and folders, "..", missing
files and relative names.

Rejected: (1) Caching whole resolved paths: each file is resolved once,
so it saves nothing. (2) Comparing unresolved paths: a symlinked plugin
folder would fall outside its layer.

Consequences: `align` takes 5.60 CPU-s, down from 6.14 (RUN-A359),
with every metric, ratchet row, log and report byte-identical. The wall
time of the whole set moves with machine load more than with this.

## TOOL-0412. A twin carries its male line's keep rows; a protected line moves only by name (2026-10-21)

Rule: (1) A female twin is covered by its male line's row in the
`variety-keep`, `spell-nofix` and `spell-skip` lists; every reader of those
lists asks `tools/tree/align.py#listed_key` instead of testing membership.
(2) No script edits a record the `variety-keep` or `spell-nofix` list names,
a twin through its male line included: `player_sex split` and `reslot`
refuse it, and `batch-apply` even with `--force`, unless `--allow-protected
<id>` names that record. In `split` and `batch-apply` an allowed id that
nothing edits refuses the command.

Why: the owner approves an edit of a protected record one at a time
(DEC-0003), and a twin needs the exemptions of the line it copies.

Rejected: (1) `<id>F` rows in the lists: every split would need an owner
edit. (2) A set subclass whose `in` knows twins: set operations return a
plain set and drop the rule silently. (3) A blanket `--allow-protected`, or
letting `--force` pass a listed item.

## TOOL-0424. The verdict table is the one source of which lines gender the player (2026-10-22)

Rule: (1) `player-sex-reviewed.tsv` holds one verdict, twin or none, per
spoken line of a split kind, hashed on its text and Choice labels; it is the
scan's only source. (2) An unreviewed line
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

## TOOL-0438. The checks share one parse of the plugin tree (2026-10-21)

Context: after the reuse cache (`tools/checks/cache.py`), a run that reuses nothing still took about
100 CPU-s. About fifteen checks each parsed the same plugin files of the
layer (1 to 1.5 CPU-s apiece), and several parsed the English dumps
again. On a one-record change 19 checks run, so the repeated parse is
paid on the common edit too.

Decision: (1) The runner starts one loader process per run
(`tools/checks/runner.py#Forks`, `tools/checks/zygote.py#Loader`). It
parses every plugin file of the layer into `tools/tree/shared.py`, and
the English dumps when the first check that waits for `align` asks for
them. It then forks one child per check (`zygote.py#serve`). The child
shares the parsed values copy-on-write; the collector stays off
(`TES3ES_NO_GC`) so it does not touch the shared pages. The child takes
its own session and logs and the job's environment, and runs the
check's module as `python3 -m` would (`zygote.py#run_module`).
(2) Every reader of a plugin file asks `shared.py#parsed`, and every
reader of a dump asks `tools/tree/english.py#load`, which asks
`shared.py#english`. A child gets the stored value only on its first ask
and only while the file's size, inode and times are the ones the loader
saw; any other ask reads the file. Outside a forked check the stores are
empty, so each check's command line works as before. A stored value a
child takes counts as a read in its trace (`tools/checks/cache.py`), and the loader's
own record is saved into each child's trace folder, so the cache key
still covers what the child used.
(3) A check forks only when `zygote.py#plan` can say how: a `python3 -m
tools.*` command, or a `just` recipe that is plain: no dependency,
shebang, quiet mark, `@` or `-` line prefix, attribute other than
`positional-arguments` (`zygote.py#ATTRIBUTES`), or setting that changes
how a line runs (`zygote.py#settled`); each line a `mkdir -p` or, last,
the Python call. The child answers the line's `$(python3 -m tools.layout
...)` in-process and writes the lines `just` would echo, so its logs are
`just`'s. Anything else runs as a subprocess.
(4) A forked check that exits non-zero runs again as a subprocess, so a
failure's logs are the command's own. One ended by a signal fails its
row and does not run again. When the loader dies, every check waiting on
it fails its row; an interrupted run kills the forked children with the
rest (`runner.py#Pool.stop`, `zygote.py#end`, which also signals a child
too new to have its own process group).
(5) `runner.py#PEAK_BYTES` and `LOADER_BYTES` come from the physical
footprint (macOS `proc_pid_rusage`, which charges a forked child only
the pages it copies), not RSS: `align` 1546 MB, the loader 1303 MB, the
heaviest forked check 914 MB (cell-parity). On 10 cores and 32 GB the
runner now starts 8 checks at once instead of 6.

Rejected: (1) A shared cache file of parsed records (pickle or a
database): each check would still pay to deserialize, which costs most
of what parsing does. (2) Threads in one process: the checks are
CPU-bound Python and keep module state; the GIL and their globals rule
it out. (3) Forking every check, recipes included, by running bash in
the child: the child would exec and lose the shared pages. (4) Keeping a
forked failure's logs: a fork can differ from the command in what it
prints at exit (buffers, the collector), and a failure's log is what the
owner reads, so it comes from the command itself. (5) Measuring memory by
RSS: it counts the shared pages in every child and would cap the
workers at the old count.

Consequences: reusing nothing, three alternating pairs at 8 workers took
79.3 to 83.4 CPU-s forked against 99.4 to 119.2 not forked; the wall
times (19.3 to 64.0 s forked, 20.9 to 63.7 s not) follow the load from
other jobs (13 to 52). Every metric, ratchet row, log and tmp/core report
was byte-identical to an earlier cold receipt (RUN-A398). A
new reader of plugin files must use `shared.py#parsed` to gain from the
loader; one that does not stays correct and just parses again. A recipe
that gains a shell feature stops forking and runs as a subprocess;
tests/test_zygote.py pins which commands fork.

## TOOL-0439. The unit tests run in several processes (2026-10-21)

Context: once checks could be reused, a run where nothing
changed was the unit tests and `build`, and the unit tests were the
longer: `python3 -m unittest discover -s tests` ran every module in one
process, 12 to 14 s of the 14 to 16 s such a run took. The unit tests
are never reused (`tools/checks/cache.py`), so they set the floor of
every run.

Decision: (1) `tools/checks/unit_tests.py` runs the test modules in
worker processes, half the cores by default. Each worker takes one whole
module at a time and loads it as `discover` would
(`unit_tests.py#run_module`), so a module's tests run together, in their
usual order, in one process. (2) The modules go out longest first, by
the time each took in the last run (kept in tmp/unit-test-times.json, a
cache that orders the work and never touches the result); a module
never timed goes first, then by file size. (3) The output is unittest's
report for each module as it ends, then one summary. The exit code is 0
only when every test module in the start directory was loaded and
passed; a failure, an error, an import error or a dead worker fails it.
(4) `tools/checks/runner.py#UNIT_TESTS` runs it, so the receipt keeps
one unit-test row and the commit gate reads it as before.

Rejected: (1) One process per module: about sixty interpreter starts,
seconds of CPU. (2) Fixed groups of modules per process: one slow
module would hold its group's others back; a shared queue lets the
short modules fill in. (3) Splitting below the module, by class or
test: modules keep their own fixtures and order today, and the longest
module (tests/test_checks.py, about 6 s) is no longer the run's longest
job. (4) A third-party runner (pytest-xdist): a new dependency for what
the standard library does.

Consequences: inside a full run, the unit-test job takes 7.2 to 7.6 s
against 19.6 to 23.5 s (load 76 to 101 from other jobs); a run that
reuses every check takes 5.9 to 7.4 s against 13.6 to 16.2 s (load 33
to 55), at about 3.5 more CPU-s for the workers' starts and imports
(RUN-A399). The longest module now sets the floor; split it if it
grows. A test that ends its process (os._exit) fails the run with
"modules not run" instead of ending it silently. Tests that write a
shared path outside their temporary folder would race with each other
now; a search of tests/ found none.

## TOOL-0440. Reuse never verifies a commit (2026-10-21)

Rule: A best-effort shortcut, such as reusing a check's earlier result
or checking a staged subset, may speed feedback while editing (`just
check-quick`), but never verifies a commit. The commit gate and
`--ratchet` refuse a receipt in which any row was reused, or whose rows
cannot say (`tools/checks/runner.py#reused`). The refusal sits in the
gate itself, so no receipt-level flag can vouch.

Why: A trace sees only what Python's hooks see, so the cache can never
prove it saw every input. Two reviews found fourteen holes, and each fix
closed only one. A wrong pass is worse than a slow check, and it costs
most at the commit gate.

Rejected:
- Keeping reuse in the gate and closing holes as reviews find them:
  nothing bounds the next hole.
- A `--fresh` flag or `TES3ES_NO_REUSE`: with reuse off by default, they
  only mislead.

## TOOL-0441. The checks start longest first (2026-10-21, extends TOOL-0400)

Context: the checks that wait for `align` (TOOL-0400) started in
command order, so a long one could start last and end the run. In a cold
run, esm-reverts (about 6 s) started 1.6 s after `align` ended and
finished last. The runner kept no times to order by.

Decision: each executed row of a receipt records its wall time
(`seconds`; the unit-test row too, a reused row none).
`tools/checks/runner.py#past_times` takes each job's time from the
newest of the last `PAST_RECEIPTS` receipts where it executed, and
`runner.py#jobs_for` starts the jobs after `align` longest first. A job
never timed goes before the timed ones, since it may be long; without
times the order is the command order. `align` stays first, because every
other check waits for it. The receipt still lists its rows in command
order.

Rejected: (1) A hand-kept order: it goes stale as checks change. (2)
Ordering by the critical path through the `after` graph: the only
dependency is `align`, so longest first gives the same order. (3) The
times of the last receipt alone: a warm run reuses most rows and times
none of them.

Consequences: cold forked runs, three alternating pairs, took 26.3,
22.3 and 18.5 s ordered against 23.3, 32.8 and 20.9 s in command order
(load 11 to 21 from other jobs). At equal load the last check after
`align` ended at 16.2 s instead of 18.5 s (RUN-A401). `variety`,
about 16 s and running beside `align`, now bounds a cold run; making it
faster is the next gain there.

## TOOL-0448. Gates hold the doc rules, in the commit that breaks them (2026-10-22, extends DEC-0447)

Rule: Each doc rule of DEC-0447 is a check in the check set, not a later
sweep: `just cites` fails a cite that is not one live token, `just digest`
an entry the digest misses, `just orphans` an evidence file, brief or plan
nothing live cites, and `just sizes` holds the docs to their size budgets.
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
