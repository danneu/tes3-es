# Cleanup audit before 0.0.1 (2026-10-19)

Read-only audit. No tracked file was changed. Side effects: the checks run
for category 5 rewrote the ignored outputs `tmp/coverage.tsv`,
`tmp/dupes.tsv`, `tmp/twin-drift.tsv` and `tmp/twin-drift-speakerless.tsv`.
`python3 -m unittest discover -s tests` ran: 564 tests, OK. `git status`
stayed clean.

Labels: SAFE = no citation or behavior breaks (a tracked file stays in git
history). NEEDS-DOC-UPDATE = safe once the named doc lines change.
OWNER-CALL = deletes data the owner may value, deletes something git cannot
restore, or is otherwise a judgment call.

## Summary

| # | Category | Candidates | Proposed action | Risk |
|---|---|---|---|---|
| 1a | Tracked scratch/ (159 files, 4.0 MB) | 79 cited by DECISIONS/TOOLING; 44 cited only by editable docs (one of them in abbreviated form); 36 cited nowhere (1.6 MB) | Keep the 79 in place. Delete the 22 drafts that are byte-identical to appended entries, and the 2 applied "pending" notes. Delete the 25 orphaned archive files. Leave the 6 data files that feed a cited report to the owner | Low. The drafts that STATUS cites need its citations reworded |
| 1b | Ignored scratch/ (242 entries, 10,254 files, about 1.1 GB) | 3 uncited blobs hold about 1.07 GB. 63 cited entries (26 MB) dangle in any clone | Delete the 3 blobs. Decide whether to force-add the small cited files | OWNER-CALL (git cannot restore ignored files) |
| 1c | Citations to missing scratch paths | ROADMAP: 17 stale paths. STATUS: 7. DECISIONS/TOOLING: 9 (append-only) | Fix the ROADMAP paths and docs/rank-words.md. Optionally restore 2 files from git into scratch/archive/ | NEEDS-DOC-UPDATE / OWNER-CALL |
| 2 | Dead code | No unused script and no orphan test. 4 recipes have no live caller or doc (`cell-refs`, `cell-parity`, `voice-stale`, `l10n`). `topic-pairings.json` has no reader. apply_run.sh is kept on purpose | Delete topic-pairings.json. Document the 4 recipes in README. Keep apply_run.sh | SAFE |
| 3 | Stale docs | README (3 items), AGENTS (1), TODO (2), ROADMAP (2), linkmap/ (3 files and the open-questions list) | Fix the text. Delete the 2 linkmap drafts | NEEDS-DOC-UPDATE |
| 4 | STATUS.md (854 lines, 297 KB) | Run log 260 KB (88%). About 275 lines of finished per-book notes. 5 Deferred rows already "closed". Wrong counts and an out-of-date preamble | Move the run log to docs/run-log-archive.md, as infra-49 did before. Cut the book notes and the closed rows | NEEDS-DOC-UPDATE |
| 5 | Root clutter | 2 keep files hold only a header. No stale keep rows. Empty `bk_SpiritOfTheDaedra/`. `original/` still holds the retired Correccion Quests plugin. `tools/bin`. A 2.1 GB game install sits in the working tree. `plans/impl/` has 1 finished plan | Keep the keep files at the root (no keeps/ folder). Remove the empty directory. Owner decides on the plugin, tools/bin, the game install and the plan | Low / OWNER-CALL |
| 6 | Ignore hygiene | Nothing tracked that should not be. `/scratch` is ignored only in `.git/info/exclude` | Add `/scratch/` to `.gitignore` | SAFE |
| 7 | Release embarrassments | `/Users/dan` in 7 tracked code/doc files (+5 scratch). No LICENSE. Unaccented Spanish in the generated openmw.cfg | Make the 3 shell scripts find the repo root themselves and fix README (SAFE). The `MW_DATA` defaults and the workflow `ROOT` need the owner. Owner decides licensing | SAFE / OWNER-CALL |

## 1. scratch/

### 1a. Tracked files

Evidence: `git ls-files scratch` (159 files). Citations were checked
against DECISIONS, TOOLING, STATUS, README, AGENTS, GUIDELINES, ROADMAP,
TODO, linkmap/*.md, docs/*.md, plans/, terms/, tables/, every script, test,
the justfile, .githooks and .claude. An archive file also counts as cited
under its old `scratch/<name>` path, as scratch/README.md says.

**Keep in place: 79 files cited by DECISIONS.md or TOOLING.md.** Append-only
text names them, so they must not move. This covers most of `scratch/archive/`
and the top-level 2026-10-16 audits: the lessons-*, protected-review-a/b,
meaning-audit(-2/), sample-audit, voice-*, minor-sweep, name-drift,
english-names, exception-audit, spell-allow-audit and d337-notes files.
`scratch/20261016-keepfiles-delete-pending.md` is in this group because
TOOLING 344 cites it, although its edits are all applied.

**Keep: live working files.**
- `scratch/20260904-variety-brief.md` (AGENTS.md names it as the model brief)
- `scratch/20261016-links-brief-paragraph.md` (AGENTS, TOOLING 325, the workflow)
- `scratch/20260909-books-brief.md`, `scratch/20260924-books-brief-addendum.md` and `scratch/20260924-books-brief-combined.md` (the STATUS "Current position" loop)
- `scratch/20261015-player-sex-split-design.md`, together with its data
  `scratch/20261015-player-sex-candidates.tsv` (827 KB) and
  `scratch/20261015-player-sex-unsplit.tsv`. The design cites both, and the
  open owner call depends on it.
- `scratch/20261016-smoke/` (TODO "Owner", STATUS)
- `scratch/20260923-t58-*` (DECISIONS, ROADMAP Deferred)

**Delete: drafts byte-identical to the entry already appended (22 files).**
Each one was compared section by section with the root file. All are
identical.
- `scratch/20261016-d339.md` (DECISIONS 339) and `scratch/20261016-t345.md`
  (TOOLING 345): cited nowhere. **SAFE.**
- `scratch/20261016-d340.md`, `-d341.md` and `-d342.md` (DECISIONS 340-342), and
  `scratch/20261016-t344.md` (TOOLING 344): STATUS run-log rows A194, A196,
  A198 and A204 cite them. **NEEDS-DOC-UPDATE**: reword each citation as "DECISIONS N",
  or let them go with the run-log move (category 4).
- `scratch/2026092[48]-b04..b15-drafts.md` and `scratch/20261015-b16-, b17-, b24-drafts.md`
  (16 files; DECISIONS 288-309). Only STATUS cites them, in run-log rows and
  in the book notes under "Remaining units". **NEEDS-DOC-UPDATE**, same as above.

**Delete: applied pending notes.**
- `scratch/20261016-runloop-pending.md`: cited nowhere. Every edit it lists
  is in the justfile, README, TODO and STATUS. **SAFE.**
- `scratch/20261016-readme-pending.md`: all items are applied (README.md:348 and
  :369 carry the new text, and `rg "topic-graph-keep|Both counts must be 0"`
  finds no live stale text). STATUS rows (lines 109-112) and
  linkmap/ORCHESTRATOR-todo.md cite it. **NEEDS-DOC-UPDATE.**

**Delete: archive files cited nowhere (25 files). SAFE.** No doc, script or
other scratch file names them. scratch/README.md says archive files exist
*because* DECISIONS/TOOLING cite them, so these files break its own rule:

    scratch/archive/20260903-nofix-review.md
    scratch/archive/20260903-spell-fixes.tsv
    scratch/archive/20260903-spell-triage.tsv        (336 KB)
    scratch/archive/20260904-allowlist-audit.md       + -allowlist-fixes.tsv (orphan pair)
    scratch/archive/20260904-short-tokens-audit.md    + -short-tokens-fixes.tsv (orphan pair)
    scratch/archive/20260908-run30-verifier-completion.md
    scratch/archive/20260908-run34-review.md  -run35-  -run39-  -run40-review.md
    scratch/archive/20260909-plugin-format-research.md
    scratch/archive/20260910-magicka-brief.md  -topic-graph-brief.md  -topic-renames-brief.md
    scratch/archive/20260911-flamebolt-brief.md  -gmst-case-brief.md
    scratch/archive/20260911-prefix-link-parity.md  -prefix-link-triage.md
    scratch/archive/20260911-topic-cleanup-brief.md  -wording-cleanup-brief.md
    scratch/archive/b013.en.txt  b013.es.txt  l10n_worksheet.py

A caveat for the five run reviews: DECISIONS cites the reviews of the
neighbouring runs, so the owner may want the set kept whole. Git keeps
them either way.

**OWNER-CALL: data files beside a cited report (6 files).** Nothing cites
them directly, but each is the data behind a report that is cited:
- `scratch/archive/20260903-interjection-fixes.tsv` and `-lords-fixes.tsv`, beside `-untranslated-inventory.md` (ROADMAP)
- `scratch/archive/20260903-untranslated-records.tsv`
- `scratch/archive/20260904-calques-books.tsv` and `-calques-dialogue.tsv` (the .md files are DECISIONS-cited)
- `scratch/archive/20260904-register-review.tsv` (ROADMAP cites register-draft.md)

**Keep: `scratch/archive/20260904-case-dryrun.md`.** ROADMAP.md:107 cites
it in abbreviated form ("sizing in `-case-dryrun.md`").

**Do not move anything else into archive/.** Most finished top-level files
are cited by DECISIONS, so they cannot move. A partial move would only
blur the top-level/archive split further. If the owner wants "top level =
live" to be true, the honest fix is to rewrite scratch/README.md: "top
level holds live briefs and the 2026-10 audits that DECISIONS cites in
place".

### 1b. Ignored files

Evidence: `git status --short --ignored scratch`. The rule is
`.git/info/exclude:31:/scratch` (`git check-ignore -v`), not `.gitignore`.

| class | entries | files | size |
|---|---:|---:|---:|
| review dirs `20260923-review-r1..r26`, `20260924-review-r27/r28` | 22 | 9,800 | 1.0 GB |
| other dirs (`20260923-audit-parts`, `20261016-meaning-audit`, `20260924-writer24/25/26`) | 5 | 231 | 175 MB |
| data dumps (tsv/txt/json) | 52 | 52 | 2.0 MB |
| checks logs (`*-checksN.log`, apply/lint logs) | 94 | 94 | 0.3 MB |
| notes/drafts (`*.md`) | 33 | 33 | 0.3 MB |
| one-off scripts (`*.py`) | 32 | 32 | 0.1 MB |
| patches | 3 | 3 | 3 KB |
| `__pycache__/` | 1 | 9 | 0.1 MB |
| total | 242 | 10,254 | about 1.1 GB (`du -sh scratch` = 1.1G including tracked) |

Nearly all of the size sits in three blobs. Nothing cites them
(`rg -n "scratch/20261016-meaning-audit/|scratch/20260923-review-r25|cache\.pkl|audit\.json"`
over DECISIONS/TOOLING/STATUS finds nothing):

- `scratch/20260923-review-r25/head/` (686 MB) and `head.tar` (230 MB): a tree snapshot
- `scratch/20261016-meaning-audit/audit.json` (142 MB)
- `scratch/20260923-review-r2/cache.pkl` (100 MB)

**OWNER-CALL: delete these three.** Git cannot restore ignored files, but
these look regenerable. That frees about 1.07 GB.

**Cited ignored entries: 63 entries, 26 MB.** Matched on exact paths. Of
these, 23 are cited by DECISIONS or TOOLING, and the rest by STATUS. The
largest is `scratch/20260924-writer25/` (21.7 MB), and every other entry is
under 2.5 MB. Two pieces of code cite an ignored file:
`scripts/topic_collisions.py` and `scripts/twin_drift.py` name
`scratch/2026-09-23-cleanup-audit.md`. In a public clone every one of these
citations dangles. Options:
(a) `git add -f` the small cited ones in place. No path changes, so this
fits append-only (about 4.5 MB without writer25).
(b) Accept them as local-only evidence and say so in scratch/README.md.
**OWNER-CALL.**

Everything else that is ignored is cited nowhere: the checks logs, the
uncited one-off scripts, `__pycache__/` and `_debt-board.md`. **OWNER-CALL**
(local only), low value.

### 1c. Citations to scratch paths that do not exist

From a scan of every `scratch/...` path in the durable docs.

- **ROADMAP.md: 17 paths.** 15 now live under `scratch/archive/` (for example
  `scratch/20260903-project-status.md` at ROADMAP.md:9, and
  `scratch/20260904-prose-disputes.md` cited 3 times). Two moved out of
  scratch in 44d7839d: `scratch/20260904-proper-nouns.tsv` and
  `-case-exceptions.tsv` (ROADMAP.md:106) are now `tables/`, and
  `scratch/20260904-rank-words.md` (ROADMAP.md:205) is now
  `docs/rank-words.md`. ROADMAP is editable. **NEEDS-DOC-UPDATE.**
  `docs/rank-words.md` lines 15, 127, 171 and 203 also still name
  `scratch/20260904-proper-nouns.tsv`.
- **STATUS.md: 7 paths.**
  - `scratch/_cq_replay.py`, `_journal_flags_review.md`, `_prefix_candidate.py` and
    `_prefix_triage.md` were renamed into `scratch/archive/` (for example
    `20260911-cq-fold-replay.py`).
  - `scratch/voice-review/judgment-brief.md` and `mechanical.tsv` never existed in git.
  - `scratch/20261016-lessons-review` is a prefix of the -01-12 to -25-36 files, so it is fine.

  These are history rows, so fix them only if the run log stays in STATUS.
- **DECISIONS/TOOLING: 9 paths (append-only, not editable).**
  - `scratch/20260904-leismo.md` and `-dialogue-case.md` were moved to `docs/`
    in 44d7839d and deleted in b9e3024c (TOOLING 213). They can be
    restored from git into `scratch/archive/` under their old names, which
    resolves the citations by the folder's own rule. **OWNER-CALL.**
  - `scratch/20260904-rank-words.md` is now `docs/rank-words.md`.
  - `scratch/20260904-case-exceptions.tsv` is now `tables/case-exceptions.tsv`.
  - `scratch/voice-review/` (DECISIONS, 2 mentions), `scratch/hook-check.sh` and
    `scratch/notas-extra` (TOOLING) were never tracked
    (`git log --all -- <path>` is empty) and are not on disk. They dangle
    for good.
  - `scratch/20260923-writer21-split` is a prefix of the ignored `-split-*.txt` files.

## 2. Dead code

Evidence: every file in `scripts/`, `scripts/pass6/` and `linkmap/` was
checked for callers in the justfile, other scripts, tests, the hook, the
workflow and the docs.

- **No uncalled script.** Every script is reached by a recipe, by another
  script (`aligned.py`, `atomic.py`, `keeps.py`, `protect.py`,
  `provenance.py`, `term_store.py`, `rename_*.py`, `dedupe_units.py`,
  `make_*units.sh`), or by the voice_ui package import
  (`scripts/voice_ui/server.py:25 from . import audio, catalog, eleven, store`).
  `scripts/sentence_case.py` has no recipe, but README.md:150 tells a human
  to run it, and STATUS A182/A183 reran it. Keep it.
- **No test for deleted code.** All 564 tests pass. `tests/test_legacy_ledger.py`
  names the retired `scripts/migrate_terms.py` on purpose: its docstring
  says it stands alone so that it survives the script's removal (TOOLING 160).
- **Every justfile recipe calls an existing file**, and the subcommands exist
  (`glossary.py candidates|check|fix`, `term.py --index`, `batch.py
  extract|apply`, `ini_text.py pack`, `split.py split|join`).
  `just check` depends on `../tes3cmd/tes3cmd`, a sibling checkout outside
  the repo. It exists on this machine, and README.md:457 documents it.
- **`scripts/pass6/apply_run.sh`: keep**, as the task says. TOOLING.md:2054
  says "`apply_run.sh` stays for hand runs. Nothing calls it any more."
  STATUS A205 adds "until one real run goes through the loop". Two notes for
  when it is retired:
  - it hard-codes `cd /Users/dan/Code/tes3-es` (category 7);
  - it passes `src/*/` without `ini`, while `just batch-apply` passes
    `src/*/ ini` (noted in `scratch/20261016-runloop-pending.md`).
- **Recipes nothing calls.** Every recipe was checked for a caller: a
  dependency or `just X` in the justfile, a script, test, hook, the
  workflow, `checks.py#COMMANDS`, or a live doc (README, AGENTS, GUIDELINES,
  TODO, linkmap/README, tables/README). Four have none:
  - `cell-refs` and `cell-parity`: `checks.py#COMMANDS` runs
    `scripts/cell_refs.py` and `scripts/cell_parity.py` directly, so the
    recipes are standalone wrappers. No live doc names them; only STATUS
    history rows do. Keep them and add them to README's command list (the
    one-line alternative is to delete them). NEEDS-DOC-UPDATE.
  - `voice-stale`: STATUS "Open owner calls" (:742) tells the owner to
    use it, but README does not mention it. Add it to the README voice
    paragraph. NEEDS-DOC-UPDATE.
  - `l10n`: STATUS "Current position" (:66) names it, but README does not.
    Add a README line. NEEDS-DOC-UPDATE.

  Every other recipe has a live caller or a README line.
- **`topic-pairings.json` (root): no reader. SAFE to delete.** Commit
  64144871 ("remove the run-state layer, ledger and topic-link diagnostic")
  removed its only reader (`git log -S topic-pairings.json -- scripts justfile`).
  Only the append-only TOOLING 124 still names it, as history.
- `scratch/archive/l10n_worksheet.py` and the ignored one-off `*.py` files
  are scratch, not code (category 1).

## 3. Stale docs

**README.md**
- :455 "tes3conv ... built by `just setup`": there is no `setup` recipe.
  `nix develop` provides tes3conv (flake.nix). NEEDS-DOC-UPDATE.
- :422 "the four `content=` lines": the `release` recipe writes three
  (justfile `release`). Correccion Quests was retired in DECISIONS 202.
  NEEDS-DOC-UPDATE.
- :432-433: the development `openmw.cfg` example uses
  `/Users/dan/Code/tes3-es/...`. Use `/path/to/tes3-es`. NEEDS-DOC-UPDATE.
- The command lists and file paths otherwise resolve. `just en` is a real
  recipe (`en a b=""`).

**AGENTS.md**
- "Before a commit: `sh scripts/pass6/checks.sh` all passed (lint, typecheck,
  build, spell, variety, linkmap, linkmap-learnable, topics, coverage, dupes,
  and the ratchet)". The list has drifted: `scripts/pass6/checks.py#COMMANDS`
  also runs `cell-refs`, `cell-parity`, `esm-reverts` and `twins`. Point at
  `checks.py#COMMANDS` instead of copying the list. NEEDS-DOC-UPDATE.

**TODO.md**
- :50 "TOOLING 327 drafted": TOOLING 327 has been appended (TOOLING.md:1881).
- :66-67 "merging the ESP sources into one layout before the term store
  exists": the term store exists (item 1 is checked). Reword or drop.
  NEEDS-DOC-UPDATE.

**ROADMAP.md**
- The scratch paths in 1c.
- The "Deferred" item (:280) cites only `scratch/20260923-t58-*`, not the
  current design `scratch/20261015-player-sex-split-design.md` or the smoke
  test. NEEDS-DOC-UPDATE.
- The checked-off items name `scripts/book_headings.py`, `demonyms.py`,
  `leismo.py` and `ranks.py`, which TOOLING 213 retired. They are history in
  done items, so leave them.

**GUIDELINES.md**: nothing stale found. ":98 the design waits on the owner"
is still true.

**linkmap/**
- `linkmap/DECISIONS-draft.md` and `linkmap/TOOLING-draft.md` are
  byte-identical to DECISIONS 300 and TOOLING 301. Only `linkmap/README.md`
  (file-table rows :31-32) and ORCHESTRATOR-todo.md:73 name them. **Delete
  them and remove the two README rows.** NEEDS-DOC-UPDATE.
- `linkmap/ORCHESTRATOR-todo.md`: sections 1, 2 and 4 are marked done, and
  section 3 repeats the paste-in prompt from linkmap/README.md. It has no
  remaining work, **but TOOLING.md:1808 and :2019 cite it**. Deleting it
  would leave those mentions pointing at a file that no longer exists.
  Recommendation: keep it, and add a first line "All done; kept because
  TOOLING 324 and 344 cite it". OWNER-CALL.
- `linkmap/README.md` "Open questions for the owner": 1, 2 and 4 are marked
  settled. 3 (seed heuristics), 5 (English prefix links never demanded) and 6
  (one key per plugin copy) still read as open, with recommendations. STATUS
  A206 records "no veto of the editor calls" but does not name these three.
  OWNER-CALL: confirm, then mark them settled.
- `scripts/keeps.py` docstring lists the exception files but leaves out
  `cell-refs-keep.tsv` and `cell-parity-keep.tsv`. Those read through their
  own scripts, but the list reads as complete. Minor. NEEDS-DOC-UPDATE.

## 4. STATUS.md

Sections (`rg -n "^#{1,3} " STATUS.md`): Current position :10-70, Run log
:71-357 (276 rows, 260 KB of the file's 297 KB), Queue :358-650, Deferred
:651-706, Open owner calls :707-840, Conventions :841-854. No script parses
STATUS.md: `scripts/pass6/run_loop.py` only prints a draft row, and
`rg -l STATUS\.md scripts .claude` finds only that file.

- **Run log: move it.** There is a precedent. infra-49 (STATUS:311) moved the
  rows before 2026-09-10 to `docs/run-log-archive.md`, and :73 points
  there. Move every row older than the current stretch (for example all but
  A200-A206) into that file, keep the pointer, and the history stays in
  docs/ and git. That cuts about 250 KB. NEEDS-DOC-UPDATE. This is also the
  cheapest way to retire the run-log citations of the redundant drafts
  (1a).
- **Queue, about :375-650: per-book notes for a finished queue.** The table
  says "Required units remaining: 0". Every paragraph after it is a note
  "to fix as each book's unit comes up" or "Book notes from run Bnn (draft
  DECISIONS nnn)", and the B-run drafts are now DECISIONS 283-309. Keep the
  table and the paragraph above it. Cut the notes; history is in DECISIONS
  283-309 and git. Before cutting, check that every note says "(done in
  Bnn)" or is covered by a DECISIONS entry (the P01/A158 rows say the
  deferred book items are closed). NEEDS-DOC-UPDATE.
- **Deferred items: 5 of 7 rows say "closed"** (Prefix strays, Invented info
  ids, topic-graph retirement, the 36 Lessons meaning review, the voiced
  lines meaning read). The section's own rule (:653-654) says to remove a row
  when it closes. Two loose ends sit inside closed rows: sermon 8 and 30
  address, and the E1 clip. Move them to Open owner calls first.
  NEEDS-DOC-UPDATE.
- **Wrong text:**
  - :711 "The owner is away and asked agents to keep working as editor": out of date.
  - :824 "The 10 rows on 36 Lessons volumes ... stay": `just variety` now
    reports 14 stale rows, 11 sermon rows plus bk_hanginggardenswasten,
    bk_redbookofriddles and bk_vivecs_plan. 8852ea92 restored those three.
    ratchet.tsv already explains 14.
  - :832 "spell-nofix.txt ... 27 rows": the file has 26
    (`rg -c -v "^\s*(#|$)" spell-nofix.txt`). P01 (12c02d3c) touched it last.
  - The P01 run-log row says "variety-keep loses four rows", which 8852ea92
    reversed. That is a history row, so leave it if the log moves.
  - The heading "Current position (2026-10-15)" covers 2026-10-16 work, and
    most of its 60 lines are pass history. It could be 10 lines that point
    at ROADMAP and DECISIONS.

  NEEDS-DOC-UPDATE.

## 5. Root clutter

**Keep files, with each check run on the current tree** (tmp/aligned.tsv
dated 2026-10-16 22:33, newer than the last src commit):

| file | check | result |
|---|---|---|
| `coverage-keep.tsv` | `python3 scripts/coverage.py check` | 0/0/0 stale, 2 kept |
| `dupes-keep.tsv` | `python3 scripts/dupes.py check` | 0 stale, **0 kept: header only** |
| `cell-refs-keep.tsv` | `scripts/cell_refs.py ...` | 0 problems, 0 stale, 2 kept |
| `cell-parity-keep.tsv` | `scripts/cell_parity.py ...` | 0 stale, **0 kept: header only** |
| `link-keep.tsv` | `scripts/link_marks.py ...` | 0 stale, 6 kept |
| `twins-keep.tsv` | `scripts/twin_drift.py ...` | 0 stale, 1 kept |
| `variety-keep.txt` | `scripts/variety.py ...` | 0 hits, 14 stale (expected: ratchet.tsv `variety stale 14`, owner calls) |
| `spell-nofix.txt` / `spell-allow.txt` | `nix develop -c python3 scripts/spell.py ...` | 0 unknown words. spell.py has no stale notion for nofix rows |
| `ratchet.tsv`, `twins-sex-words.tsv`, `variety-lexicon.tsv`, `topics.tsv` | read by checks.py / twin_drift / variety / topics | live |

The two header-only files are the documented place to add an exception.
`scripts/keeps.py` returns an empty set when the file is missing, so
deleting them would break nothing. But the header is the only place the
format is written, and keeps.py rejects a file whose header does not match.
A later author would have to rebuild it from the script. Keep them.

**A `keeps/` folder: not worth it.** The root keep/data files are named in
about 113 places across code (justfile, scripts, hook), about 50 in tests,
about 120 in editable docs, and about 140 in DECISIONS/TOOLING, which cannot
change. The pre-commit selector also matches root `[^/]+\.(tsv|txt)$`
(`.githooks/pre-commit:40`). A move would leave every append-only mention
pointing at an old path, for a tidier `ls`. Recommendation: no.

Other root items:
- `bk_SpiritOfTheDaedra/`: an empty, untracked directory. **SAFE** to remove.
- `CLAUDE.md` (`@AGENTS.md`) and `.envrc.example` (`use flake`, README:91):
  both are used. Keep.
- `original/` holds 4 upstream ESPs, 45 MB, and `original/Espanol - Morrowind.esp`
  alone is 37.7 MB. `original/Espanol - Correccion Quests.esp` is the plugin
  DECISIONS 202 retired, but `just unpack` loops over `original/*.esp`, so
  it would recreate `src/Espanol - Correccion Quests/`, and `just build`
  would then build it. Options: remove it from original/, or make unpack
  skip it. **OWNER-CALL** (README calls original/ "untouched upstream").
- `docs/`: rank-words.md (ROADMAP, GUIDELINES), run-log-archive.md (STATUS)
  and voice-progress.svg (README) are all cited. Keep them, but fix
  rank-words.md's old path (1c).
- `plans/impl/2026-09-08-1128-structured-term-store.md`: cited nowhere
  (`rg plans/impl|structured-term-store`). The term store it plans is done
  (TODO item 1). **OWNER-CALL**: delete it, or keep it as the only plan.
- `tools/bin/` (ignored): `tes3conv` and `dream_archivetool` binaries, left
  over from the removed `just setup`. Nix now provides both, and nothing
  tracked names `tools/`. **OWNER-CALL** (local only).
- `ThElderScr3IIMoMorrowindGOTYGOG/` (ignored): a full game install, 2.1 GB
  (`du -sh`) with manual PDFs, including two download-site shortcut files
  (`GAMESTORRENT.CO.url`, `IGG-GAMES.COM.url`). Nothing reads it
  (`rg ThElderScr3` over scripts/justfile/flake: none); `MW_DATA` points
  elsewhere. Move it out of the working tree so no packaging step can ever
  pick it up. **OWNER-CALL.**

## 6. Gitignore hygiene

- Tracked junk: none. `git ls-files` for `*.DS_Store`, `__pycache__`,
  `*.pyc`, `*.log`, `*.pkl`, `*.tar`, `*.zip`, `*.bak` and `*.swp` returns
  nothing.
- Largest tracked files (`git ls-tree -r -l HEAD | sort -k4 -n | tail -n 30`):
  - `original/*.esp` (37.7 MB, 4.2 MB, 3.2 MB and 0.45 MB) and
    `src/.../19_Npc.json` (4.4 MB). Expected.
  - `linkmap/links.tsv` (1.9 MB) and `terms/core/collection.json` (1.5 MB). Live.
  - In scratch: `scratch/20261015-player-sex-candidates.tsv` (827 KB),
    `scratch/archive/20260904-leismo-check.tsv` (670 KB) and
    `scratch/archive/20260903-spell-triage.tsv` (336 KB, uncited, see 1a).
  - Pack size 170 MB (`git count-objects -vH`).
- `.ruff_cache/` carries its own `.gitignore`. `.DS_Store`, `__pycache__/`,
  `tmp/`, `out/`, `release/`, `tools/` and `/.envrc` are in `.gitignore`.
- **`/scratch` and `/ThElderScr3IIMoMorrowindGOTYGOG` are ignored only in
  `.git/info/exclude`**, which is local to this clone. In a fresh clone,
  every new scratch file shows as untracked. Add `/scratch/` to
  `.gitignore`. Tracked scratch files are not affected, and new ones still
  need `git add -f`, the same as today. Do not add the game directory's
  name to the public `.gitignore`. It would publish the name, and the better
  fix is to move the directory out of the tree (category 5). Also remove the
  redundant per-directory `/scratch/20260923-review-r*` lines from
  `.git/info/exclude`. **SAFE.**
- `.envrc` was never committed (`git log --all -- .envrc` is empty). No
  ElevenLabs-style key in history (`git log --all -p -G "sk_[A-Za-z0-9]{20,}"`
  outside src/ and data/ is empty). `scripts/voice_ui/eleven.py#api_key`
  reads `ELEVENLABS_API_KEY` from the environment or `.envrc`.

## 7. Release embarrassments

**`/Users/dan` in tracked files** (`git grep -c "/Users/dan"`):

| file | line | what | fix |
|---|---|---|---|
| `.claude/workflows/translate-batches.js` | :14 `const ROOT = '/Users/dan/Code/tes3-es'` | hard root | derive from cwd or args |
| `scripts/pass6/apply_run.sh` | :5 `cd /Users/dan/Code/tes3-es` | hard root | `cd "$(dirname "$0")/../.."` |
| `scripts/pass6/make_units.sh` | :5 | same | same |
| `scripts/pass6/make_book_units.sh` | :6 | same | same |
| `justfile` | :94 `MW_DATA` default `/Users/dan/Documents/morrowind-goty/Data Files` | personal default | no default; fail with a message, or document `.envrc` |
| `scripts/voice_ui/server.py` | :29 `DEFAULT_MW_DATA` | same path | read `MW_DATA` |
| `README.md` | :432-433 | dev openmw.cfg example | `/path/to/tes3-es` |
| scratch (5 files) | `20261016-meaning-audit-2/brief2.md`, `-sample-audit.md`, `-smoke/STEPS.md`, `-voice-sample-audit.md`, `archive/20260910-voice-ui-spec.md` | evidence | leave (DECISIONS-cited), or accept |

Labels:
- The three shell-script `cd` lines and README: **SAFE**. A path relative
  to the script resolves to the same directory here, and
  tests/test_run_loop.py covers run_loop's calls to make_units.sh.
- `justfile` `MW_DATA` and `voice_ui/server.py`: **OWNER-CALL**. `.envrc`
  does not set `MW_DATA` (`rg -n MW_DATA .envrc` is empty), so dropping the
  default breaks `just align`, and every check, on this machine until the
  owner sets it.
- The workflow's `ROOT`: **OWNER-CALL**. It runs inside the workflow
  runtime, whose working directory this audit could not verify.
- The scratch rows: **OWNER-CALL**.

**TODO/FIXME/XXX/HACK and debug leftovers:** none. `rg "\b(TODO|FIXME|XXX|HACK)\b"`
and `rg "breakpoint\(\)|pdb\.set_trace"` over scripts, linkmap, tests,
.claude, .githooks and the justfile return nothing.

**Licence and attribution (noted, not decided):**
- No LICENSE, COPYING, NOTICE or CHANGELOG file
  (`git ls-files ":(icase)*license*"` and the others return nothing).
- README has a Credits section (Josseh and Eiduk; Clan DLAN; the upstream
  art). It says nothing about permission to redistribute the following,
  all of which ship through `just release`:
  - the upstream "Ultimate Pack Traduccion Morrowind" plugins in `original/`
    and their derivatives in `src/`;
  - the upstream art in `data/Bookart` and `data/Textures`;
  - the ElevenLabs-generated clips in `data/Sound/Vo`, some with voices
    cloned from the English lines (README "Spanish voice acting").
- Bethesda-derived record data is in the plugins too. The owner should
  settle a licence and a redistribution note before a public 0.0.1.

**Smaller items:**
- The `release` recipe writes `# tes3-es: Morrowind en espanol para OpenMW.`
  and `Agrega esta linea` into the player-facing `openmw.cfg`. AGENTS.md asks
  for Spanish with its accents ("español", "línea"). The file is UTF-8, so
  accents in a comment are fine. NEEDS-DOC-UPDATE (justfile).
- `just build` builds `out/tes3-es.bsa`, but `just release` copies loose
  `data/` files and not the BSA. Not a cleanup item, but worth a look
  before a release.
- STATUS "Current position" points at `tmp/pass7/apply_names.py
  (untracked)`, a script a public reader cannot have.
