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

## TOOL-0181. Exception files: one reader, and a stale row fails (2026-09-11)

Rule: Every TSV exception file is read through `tools/tree/keeps.py`;
the term exceptions and `links.tsv` keep the same policy with their own
readers. A row names a reviewed finding and its reason, and a row that
excuses nothing is stale and fails its check. A row is for a finding that
is not a fault, never for unfinished work (an untranslated line, an
unfixed duplicate). `variety-keep.txt` and `spell-nofix.txt` also list
the records no script edits: their stale rows do not fail, and only an
owner call removes one.

Why: An exception that excuses nothing records a decision that no longer
describes the tree.

Rejected: one reader for the two protection lists (a registry, not a checker's exceptions).
Rejected: renaming the files' columns (the notes are the value).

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

## TOOL-0229. Same-speaker twin drift is ratcheted (2026-09-23)

Context: the cleanup audit found about 115 groups where one NPC says one English line two ways in Spanish, the regression DEC-0056 kept meeting.

Decision: `scripts/twin_drift.py` counts groups of (speaker_id, English DialogueInfo text) whose Spanish twins differ; the speaker comes from the Spanish plugins, last one wins, and lines with no speaker id are not counted. Barks (at most 16 characters and 2 words, no `%`, DEC-0194) and variants that differ only in gender endings or articles are excluded. A `twins` check in `checks.py` records `groups`, and `ratchet.tsv` pins it so it can only fall; it becomes a gate at 0 after the sweep.

Rejected: gating now; counting cross-speaker drift, which a player does not compare.

Consequences: `twins groups 121` (393 records); tests/test_twin_drift.py. STATUS run RUN-A61.

## TOOL-0234. twin_drift.py: barks only in Voice topics, gender stems only o/a (2026-09-23)

Context: R10 found two exemptions wider than DEC-0194 and the gender rule meant. `is_bark` excused any English line of at most 16 characters and two words, so a short answer in a spoken topic ("Very well.") said two ways was never counted. `stem` also stripped -e and -es, so "continúa" against "continúe" (tú against usted) passed as a gender variant.

Decision: (1) A group is a bark group only when every one of its lines sits in a Dialogue record of type Voice (`voice_topics`); one spoken-topic line makes the whole group count. (2) A gender stem strips only o, a, os and as. "señores" against "señoras" now counts too; that pair is rare and is accepted as drift to read rather than a hole for tú/usted. Tests in tests/test_twin_drift.py.

Consequences: the ratchet rises from 121 to 122 groups. The one new group is Holmar's "Wha?" (26 lines, "¿Qué?" against "¿Eh?"), outside a Voice topic; it goes to the twin sweep (T8). STATUS run RUN-A74.

## TOOL-0260. twin_drift.py reads a keep file, twins-keep.tsv; the twins ratchet is 0 (2026-09-23)

Context: DEC-0258 left `twins groups 2` in ratchet.tsv: two groups differ on purpose (Eno Hlaalu's "With this Belt", info 327162818482521907, cinto/zapatos; Vedam Dren's advancement line, 26003290602717310479 / 26392230222764727173, ascenso/subirte de rango), and twin_drift.py had no way to exempt a group, so the ratchet could not reach 0, and a new drift group arriving in the same commit that settled one of the two would pass unseen. 258's Consequences named the fix: an exemption file in the shape of topic-graph-keep.tsv. Writer 20's task 8, 2026-09-23.

Decision: (1) New twins-keep.tsv, read through keeps.py: columns `kind, who, en, note`; kind "speaker" (who is the speaker id, en the English line, as tmp/twin-drift.tsv prints them), keys case-folded, no wildcard, note required. (2) A group a row matches is not counted; a row that matches no group is stale: twin_drift.py prints `twin-drift: stale twins-keep.tsv:N ...` for it and exits 1. The summary line becomes `twin-drift: N groups, M records, S stale (K kept) -> <out>`, K the groups a row excused. (3) checks.py reads that line; the twins check records `groups` and `stale` and fails on a stale row, as every exception file does (TOOL-0181). (4) The two DEC-0258 groups are its first rows, and `twins groups` in ratchet.tsv is 0, so any new group fails the check set.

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

## TOOL-0391. A commit needs a full receipt of its tree (2026-10-21)

Rule: The pre-commit hook runs no check. `tools/checks/runner.py#commit_gate`
accepts a commit only when the working tree equals the index, no
untracked file sits under a check input, and a passing receipt of a full
`just check`, every check executed, holds the index's tree and the
current outside-input fingerprint (MW_DATA masters, tool versions,
references HEAD). The unit tests run git with every `GIT_*` variable
removed and an isolated config.

Why: A hook that picked checks from staged paths judged a partly staged
commit on content it did not hold, and repeated `just check`'s work.

Rejected: no hook (nothing ties a commit to a check).
Rejected: a hook that reruns a selected subset.
Rejected: recording a tree only when the working tree equals the index (check, then stage, would fail).
Rejected: a pre-push hook (the commit is what gets measured).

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
both parses (`tools/checks/zygote.py`), with the cyclic collector off
(`TES3ES_NO_GC`); tests and the voice UI keep it. A speed-up changes no
metric, ratchet row, log or report.

Why: A dozen checks parsed the same files; each builds one large heap and
exits, which the collector only re-walks.

Rejected: a disk cache keyed on path, size and mtime (it can serve a stale parse).
Rejected: a pickle or database cache (deserializing costs what parsing does).
Rejected: threads in one process (the GIL, the checks' module state).
Rejected: a loader that outlives the run (it can serve stale code).
Rejected: `gc.disable()` in each check (every new check must repeat it).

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
