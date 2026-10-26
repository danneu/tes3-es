# Layer-first repository layout

Status: draft, reviewed once and revised (2026-10-20). Nothing in it is
applied. The owner's and orchestrator's answers of 2026-10-20 are folded
into section 2; no owner question is open. Counts are as of c6de9642
and are for scale only: C1 re-runs every sweep of section 3 and works
from that result.

## 1. Problem, outcome, evidence

Problem. The owner wants to translate mods after core Morrowind; Tamriel
Rebuilt is first (TODO.md; `references/TamrielRebuilt` is already in
`.gitignore`). Today a translated unit is spread across the root:
`src/`, `data/`, `ini/`, `terms/core/`, `topics.tsv`,
`linkmap/links.tsv`, `tables/`, `voice/`, `dist/`, `VERSION`, and
thirteen root keep, skip, word-list and ratchet files. Tooling
hard-codes core's paths and plugin names in dozens of places (section
3.2). A second layer would have to copy or fork each of them.

Outcome. Each translated unit is one self-contained folder,
`layers/<id>/`. Shared tooling, tests and docs are separate. One module
resolves every layer path, and a check fails when anything else spells
one. Tracked `scratch/` is gone. Nothing a player gets changes.

Evidence for load-bearing premises (read from the code at c6de9642):

- E1. A layer model already exists and is the one to keep. TOOLING 79
  says each layer declares one parent and its own inputs, and an
  ambiguous parent is an error. `scripts/provenance.py#ordered_layers`
  orders parents first and rejects duplicates, cycles, missing parents,
  a missing or parented `core`, and a non-root layer without a parent.
  `scripts/provenance.py#resolve_fields` lets an unchanged field keep
  its parent's scope. `scripts/term_store.py#Store._resolve` inherits
  terms down the chain and requires explicit overrides.
  `scripts/align.py#Coverage` treats English masters as inherited by
  child layers.
- E2. Layers are declared twice. The live declaration is
  `terms/core/collection.json` (`id`, `parent`, `en` ->
  `../../tmp/en/*.json`, `es` -> `../../src/*`), which `align.py --terms`
  reads through `Store.layers`. The other is the unused JSON manifest
  `provenance.layers_from_manifest` (`align.py --layers`).
  `scripts/pass6/checks.py#source_shape` treats a change to those
  collection keys as structural.
- E3. Hidden path couplings that a `src/` text search misses:
  `align.py#master_of` finds the plugin by a path component equal to
  `"src"` and silently falls back to the file stem otherwise.
  `align.py#master_of_dir` relies on the "Espanol - X" directory naming.
  `align.MASTERS` and `EN_DIR = "tmp/en"` (`check_esm_reverts.py`,
  `check_cell_stubs.py`) are hard-coded. So are the plugin lists in
  `dupes.py`, `l10n_check.py`, `checks.py#COMMANDS` and the justfile
  (`cell-refs`, `cell-parity`, `align`, and the three `content=` lines in
  `release`). `checks.py#basis` finds the receipt basis with root globs
  (`*.tsv`, `*.txt`, the three log names, `src/`, `terms/`, `linkmap/`);
  after a move it would quietly hash fewer files, so receipts would stop
  going stale. Root discovery depends on file depth (`HERE =
  dirname(dirname(__file__))`, `parents[1]`/`parents[2]`) and on
  `sys.path.insert` sites in scripts/, linkmap/ and tests/.
- E4. Two gates would weaken silently if paths moved and nothing else
  changed. `.githooks/pre-commit` selects "checked" paths with
  `^(src/|scripts/|terms/|ini/|tests/|linkmap/.*\.(py|tsv)$|justfile$|[^/]+\.(tsv|txt)$|(DECISIONS|TOOLING|DIGEST)\.md$)`
  (the log names since TOOLING 368), so `layers/core/keep/*.tsv` or
  `docs/DECISIONS.md` would count as docs-only and the check set would
  be skipped. It runs the unit tests only for `scripts/`, `tests/` and
  `linkmap/*.py`. `checks.py#affects_structure` matches `^src/...`
  regexes, `scripts/`, `tests/` and root names (`topics.tsv`,
  `dupes-keep.tsv`, `esm-drift-keep.tsv`, `linkmap/`, `DIGEST_INPUTS`),
  so the structural checks would be skipped.
- E5. `.gitignore` has ignored `tools/` (unanchored) since the initial
  commit 58e569ca. A new file under `tools/` would be silently untracked.
  Nothing in `flake.nix` or `.envrc.example` writes `tools/`.
- E6. Python is 3.14 (`python3 --version`; the flake's `python3`), so
  `tomllib` is in the standard library.
- E7. `scratch/` is ignored (`/scratch/`), but files were force-added
  (194 at c6de9642). A separate deletion task (not this plan) is removing
  the tracked files nothing cites and force-adding the untracked files
  that STATUS or a log cites. After it lands, every tracked scratch file
  is cited by a live doc, a script, a test, or a DECISIONS/TOOLING entry.
  Its working inventory (`scratch/20261020-cleanup/inventory.md`) is
  untracked and may not survive; this plan relies on no list from it,
  only on the rule in section 5.
- E8. `ini/Morrowind.json` is a scanned source, not an asset. spell,
  variety, batch and replace receive it beside `src/*/`, and `just build`
  packs it into the tracked `data/Morrowind.ini`.
- E9. TOOLING 368 (c6de9642) added `DIGEST.md`, `scripts/digest_check.py`,
  `just digest` and a `digest` row in `checks.py#COMMANDS`, and made the
  hook count the three logs as checked paths. The digest gate reads the
  root `DECISIONS.md`, `TOOLING.md` and `DIGEST.md` (`digest_check.py#LOGS`,
  `checks.py#DIGEST_INPUTS`), so it is a consumer of the docs move (C7).
- E10. `release` ships the version three ways (TOOLING 367): a `VERSION`
  file in `release/tes3-es/`, `@VERSION@` in `LEEME.txt`, and the zip
  name `tes3-es-<version>.zip`. The justfile reads it from the root
  `VERSION`.
- E11. `term_store.Store.decision_index` writes `terms/decisions.md`
  with links spelled `../DECISIONS.md#...`, relative to `terms/`
  (`tests/test_term_store.py` asserts that literal). After C5 and C7 the
  index sits two levels deeper and DECISIONS sits in `docs/`, so every
  link would point at nothing.

## 2. Decision

- D1. Layer-first layout. Final shape:

      layers/<id>/
        layer.toml        id, parent, version, release name, English masters,
                          plugins (directory + the master each translates), load order
        plugins/<plugin>/ was src/<plugin>/
        ini/              was ini/ (scanned source; E8)
        assets/           was data/: Bookart, Textures, Sound/Vo, l10n, Morrowind.ini
        terms/            was terms/<id>/collection.json (+ core's legacy ledger)
        topics.tsv        was topics.tsv
        links.tsv         was linkmap/links.tsv
        voice/            was voice/ (voices.json, provenance.json, progress.svg)
        keep/             the layer's exception, skip and ratchet files
        tables/           the layer's other data tables (was tables/)
        dist/             the layer's player notes (was dist/LEEME.txt)
      tools/              was scripts/ and linkmap/linkmap.py: one package, by concern
      tests/              was tests/ and linkmap/tests/
      docs/               DECISIONS, TOOLING, GUIDELINES, ROADMAP, DIGEST,
                          links.md, run-log-archive.md, briefs/,
                          evidence/<entry>/, plans/
      scratch/            untracked only, disposable, never cited
      out/<layer>/        build output (ignored)
      root                README, AGENTS, CLAUDE, STATUS, TODO, justfile, flake.*,
                          nix/, .githooks/, .claude/, .envrc.example, .gitignore

  This refines the brief's shape on five points, each with its evidence.
  `ini/` is a source, not an asset (E8). The layer gets `tables/` and
  `dist/`, because all four `tables/` files and LEEME are core-specific
  (section 3.1). `nix/` stays at the root because `flake.nix` reads it.
  `docs/voice-progress.svg` moves into the layer, because
  `voice_progress.py` generates it from core's audio. The version moves
  into `layer.toml` (D9).
- D2. `layer.toml` is the only layer declaration. It absorbs the
  `id/parent/en/es` keys of `terms/<id>/collection.json`. The collection
  keeps only terminology. The JSON manifest path
  (`provenance.layers_from_manifest`, `align.py --layers`) is deleted.
  The file holds facts only. It lists no paths: where each part lives
  inside `layers/<id>/` is a convention, and the layout module owns it.
- D3. One owner resolves paths: a layout module in `tools/`. It is the
  one place that knows the repo root, `layers/`, the per-layer
  convention, `tmp/` and `out/` locations (per-layer outputs under
  `tmp/<layer>/` and `out/<layer>/`; English dumps shared in
  `tmp/en/<master>.json`, keyed by master), and every doc path a tool
  reads or writes: DECISIONS (`term_store`, `term.py`, and the links of
  the term index, E11), DECISIONS, TOOLING and DIGEST (the digest gate,
  the runner's basis and classification), GUIDELINES and the briefs
  folder (the workflow). Every script default, justfile recipe, check
  command, receipt basis, hook decision and workflow prompt asks it, or
  is handed a layer id and asks it. It has no silent fallback: an
  unknown layer id, a missing `layer.toml`, or a path query for a part a
  layer lacks is an error, never a guess or an empty list.
- D4. A child layer sees its parent the TOOLING 79 way. Loading layer L
  loads L's ancestry, parents first (`provenance.ordered_layers`). English
  masters accumulate down the chain. Spanish fields keep the parent's
  scope when unchanged (`provenance.resolve_fields`). Terms inherit with
  explicit overrides (`term_store.Store._resolve`). Data files split into
  two classes (section 3.1): *inherited* files (word lists keyed by
  Spanish or English words) are read as the union along the ancestry;
  *own* files (keyed by record ids, topics or runs) are read for L only.
  Keep files are own files and are not inherited; how a child handles a
  finding on a parent's record is the mod pilot's call (OOS1). There is
  no shared data directory: shared language data is core's own file,
  inherited by every descendant.
- D5. Recipes take a layer: `just build [layer]`, `just check [layer]`,
  `just release [layer]`, and every other layer-reading recipe. If the
  layer is omitted, the layout module picks the unique root layer
  (`core`), so the justfile never spells a layer id. `build <layer>`
  builds that layer's own plugins and assets into `out/<layer>/`, so
  building one layer never clears another's plugins. `check <layer>`
  runs the check set over the loaded ancestry and gates the layer's own
  data. `release <layer>` ships the layer's own plugins and assets, with
  `content=` lines from `layer.toml` in load order. `just check` is the
  name of the check set, reusing the name TOOLING 358 retired.
  `sh scripts/pass6/checks.sh` and `just run-checks` stay as thin
  aliases of `just check` for one release (FU1).
- D6. Order: route first, then move. Every consumer is routed through
  the layout module while the files still sit at their old paths. The
  move commit then changes only the layout module's per-layer convention,
  the citing docs, and the moved bytes. This is how the brief's "git mv
  first so history follows" and "each commit green" fit together: a pure
  move cannot be green (the build and every check read the old paths).
  Git follows history through similarity, and unchanged moved files are
  exact renames whatever else the commit does.
- D7. Tracked scratch/ goes away by moving, not deleting (section 5).
  Reusable briefs go to `docs/briefs/`. Files a log entry or run row
  relies on go to `docs/evidence/<entry>/`, where `<entry>` is a
  DECISIONS/TOOLING number or a STATUS run id. Designs and plans go to
  `docs/plans/`. This plan deletes no scratch file: removing the uncited
  ones is the separate task of E7. A new gate fails when a live doc
  cites a repo path that git does not track.
- D8. History stays as written. DECISIONS and TOOLING stay append-only
  and keep their old paths. One new TOOLING entry, numbered with the
  next free number in the shared sequence when C8 is written, carries
  the old-path -> new-path table. No tool resolves old paths: the table
  is for readers.
- D9. The version lives in `layers/<id>/layer.toml`. The root `VERSION`
  file is removed in C4, when the justfile starts reading the version
  through the layout module. `just release <layer>` names the zip from
  the layer's version and release name, and still writes the `VERSION`
  file, LEEME's version and the cfg comment it writes today (E10).
- D10. `spell-allow.txt` splits in two (C6). Its `id:` rows, which skip
  records, go to an own file of core's `keep/`. Its word rows stay
  core's inherited word list, read along the ancestry (D4). There is no
  separate shared word file.

## 3. Inventory

### 3.1 Every tracked path and where it goes

Grouped by current top-level entry. Counts are `git ls-files` at
c6de9642. A path quoted by git because it holds non-ASCII bytes is
counted under its real top-level entry.

| Current | Files | Goes to | Note |
|---|---|---|---|
| `src/<plugin>/` | 8626 | `layers/core/plugins/<plugin>/` | Contents unchanged. `NN_`/`SSSS_` names are kept. |
| `data/Bookart/`, `data/Textures/`, `data/Sound/` | 337 | `layers/core/assets/...` | Same subpaths; the BSA and release keep reading tracked files only. |
| `data/l10n/` | 8 | `layers/core/assets/l10n/` | Read by `l10n_check.py`. |
| `data/Morrowind.ini` | 1 | `layers/core/assets/Morrowind.ini` | Build output of `ini/`, still tracked (dev cfg, `fallback.py`). |
| `ini/Morrowind.json` | 1 | `layers/core/ini/Morrowind.json` | Scanned source (E8). |
| `terms/core/collection.json` | 1 | `layers/core/terms/collection.json` | Loses `id/parent/en/es` to `layer.toml` (D2). |
| `terms/legacy/*` (4), `terms/migration-report.{json,md}` | 6 | `layers/core/terms/legacy/` | Core's frozen migration ledger. `test_legacy_ledger` hashes the four legacy files against the report JSON; no test hashes the report `.md`, but it is the ledger's record and keeps its text, so it is exempt from I5. |
| `terms/decisions.md` | 1 | `layers/core/terms/decisions.md` | Generated by `just term-index`; regenerated in C7 so its links resolve (E11). |
| `topics.tsv` | 1 | `layers/core/topics.tsv` | Own. |
| `linkmap/links.tsv` | 1 | `layers/core/links.tsv` | Own. |
| `linkmap/linkmap.py` | 1 | `tools/` (links concern) | Code. |
| `linkmap/tests/*` | 2 | `tests/` | Overturns TOOLING 301's "one folder" (RI4). |
| `tests/test_linkmap_suite.py` | 1 | deleted in C2 | It globs `linkmap/tests`; after C2 it would load nothing and still pass. |
| `linkmap/README.md` | 1 | `docs/links.md` | Format and maintenance rules for every layer's `links.tsv`. |
| `linkmap/ORCHESTRATOR-todo.md` | 1 | `docs/evidence/324/` | Done; kept because TOOLING 324 and 344 cite it. |
| root `*-keep.tsv`, `ratchet.tsv`, `spell-*.txt`, `variety-*`, `twins-*` | 13 | `layers/core/keep/` | See the classification table below. |
| `tables/*.tsv` (4) | 4 | `layers/core/tables/` | See the classification table below. |
| `tables/README.md` | 1 | `docs/` (folded into the layer contract doc) | Describes the per-layer tables. |
| `voice/voices.json`, `voice/provenance.json` | 2 | `layers/core/voice/` | Own. |
| `docs/voice-progress.svg` | 1 | `layers/core/voice/progress.svg` | Generated from core audio; README embeds it. |
| `dist/LEEME.txt` | 1 | `layers/core/dist/LEEME.txt` | Names core's plugins. |
| `VERSION` | 1 | removed in C4 | Its value goes to `layer.toml` (D9). |
| `scripts/**` | 54 | `tools/` | Flat move (C2), then packaged by concern (C3). |
| `tests/**` | 40 | `tests/` | Stays; imports change in C3. |
| `docs/run-log-archive.md`, `docs/rank-words.md` | 2 | `docs/`, `docs/briefs/rank-words.md` | rank-words is a brief (ROADMAP, GUIDELINES cite it). |
| `DECISIONS.md`, `TOOLING.md`, `DIGEST.md`, `GUIDELINES.md`, `ROADMAP.md` | 5 | `docs/` | The layout module owns their paths (D3). |
| `README.md`, `AGENTS.md`, `CLAUDE.md`, `STATUS.md`, `TODO.md` | 5 | root | Unchanged location. |
| `justfile`, `flake.nix`, `flake.lock`, `nix/`, `.envrc.example` | 5 | root | `flake.nix` reads `nix/tes3conv-Cargo.lock`. |
| `.githooks/pre-commit` | 1 | root | Delegates path classification to the check runner (I4). |
| `.claude/workflows/translate-batches.js` | 1 | root | Paths routed (section 3.2). |
| `.gitignore` | 1 | root | Drops `tools/` (E5); keeps `/scratch/`. |
| `scratch/**` | all tracked at C7 | section 5 | Becomes untracked-only. |

Root `*.tsv`/`*.txt` and `tables/` files, per layer or shared, with the
reason from the code that reads them:

| File | Class | Reason (reader) |
|---|---|---|
| `coverage-keep.tsv` | own | Rows key `side, type, id, field` (`scripts/coverage.py` via `keeps.py`); a stale row means "this layer's record". |
| `dupes-keep.tsv` | own | `kind, topic, id`; dupes replays one load order (`scripts/dupes.py`). |
| `link-keep.tsv` | own | `id, topic` of a dialogue line (`scripts/link_marks.py`). |
| `cell-refs-keep.tsv` | own | `record, value` (`scripts/cell_refs.py`). |
| `cell-parity-keep.tsv` | own | `kind, value` against this layer's masters (`scripts/cell_parity.py`). |
| `esm-drift-keep.tsv` | own | `type, id, field` against the masters (`scripts/check_esm_reverts.py`). |
| `twins-keep.tsv` | own | `kind, who, en` speaker/topic groups (`scripts/twin_drift.py`). |
| `ratchet.tsv` | own | Baselines for the counts of this layer's check run (`checks.py#RATCHET`). |
| `topics.tsv` | own | `master, kind, topic_en, topic_es` (`align.py#pair_topics`, `topics.py`). |
| `linkmap/links.tsv` | own | One row per spoken line's link (`linkmap.read_map`). |
| `variety-keep.txt` | own | `Type:id` records skipped and never rewritten (`variety.py`, `glossary.py`, `batch.py`, `sentence_case.py`, `prose_report.py`). |
| `spell-nofix.txt` | own | `Type:id` deliberate misspellings (`spell.py --skip`, `replace.py --exclude`, and the same rewriters). |
| `spell-allow.txt` | inherited, after C6 | `spell.py#parse_allow` folds words with no record key; most rows are game names from the English masters, which a descendant shows too. Its `id:` rows are record skips and move to an own file (D10). |
| `variety-lexicon.tsv` | inherited (shared) | Regex patterns over any Spanish text (`variety.py`); no record keys. |
| `twins-sex-words.tsv` | inherited (shared) | Spanish masculine/feminine word pairs (`twin_drift.py#read_sex_words`); no record keys. |
| `tables/proper-nouns.tsv` | inherited | Words that keep their capital (`sentence_case.py`); mostly game names. |
| `tables/case-exceptions.tsv` | own | Record skips and `gmst` rows (`sentence_case.py`). |
| `tables/prose-plan.tsv` | own | Core's pass-6 unit partition (`pass6/make_units.sh`, `make_book_units.sh`). |
| `tables/book-sections.tsv` | own | Core's book-heading rulings; its script was retired (TOOLING 213). |

### 3.2 Consumers of every moved path

The sweep is re-runnable. Run it at the start of C1, before C5 (the
move) to find what is left, and after C7 to verify (see PO1). It covers
live files only: `src/`, `data/`, `scratch/` and the three history files
are excluded.

    git ls-files -z -- ':!src' ':!data' ':!scratch' ':!DECISIONS.md' \
        ':!TOOLING.md' ':!docs/run-log-archive.md' \
      | xargs -0 rg -n -e '\bsrc/' -e '"src"' -e "'src'" -e '\bdata/' \
        -e '\bini\b' -e '\bterms\b' -e 'linkmap/' -e 'topics\.tsv' \
        -e 'links\.tsv' -e '[a-z-]+-keep\.(tsv|txt)' -e 'ratchet\.tsv' \
        -e 'spell-(allow|nofix)' -e 'variety-lexicon' -e 'twins-sex-words' \
        -e '\btables/' -e '\bvoice/' -e '\bdist/' -e 'tmp/en' \
        -e 'Espanol - ' -e '"(Morrowind|Tribunal|Bloodmoon)"' \
        -e '\bscripts/' -e '\bscratch/' -e 'VERSION' \
        -e '(DECISIONS|TOOLING|DIGEST|GUIDELINES|ROADMAP)\.md' \
        -e 'dirname\(os\.path\.dirname' -e 'parents\[[12]\]' \
        -e 'sys\.path\.insert'

Result at c6de9642, grouped by consumer, with how each learns paths
after the move:

| Consumer | Paths it holds today | After |
|---|---|---|
| `justfile` | `src/*/`, `data/`, `ini/...`, `--terms terms`, `voice/...`, `dist/LEEME.txt`, `VERSION` (read and copied), plugin names (cell-refs, cell-parity, release `content=`), `tmp/en/<3 masters>`, `out/*.esp`, `scripts/...` (including `_digest`), `linkmap/linkmap.py`, keep names in help text | Recipes take `layer=""` and call tools that resolve from it. Build, BSA and release get their file lists and the version from a layout query; help text names no path. |
| `.githooks/pre-commit` | regex over `src/ scripts/ terms/ ini/ tests/ linkmap/ justfile`, root `*.tsv/*.txt`, the three logs; its own rule for when unit tests run | Runs the check runner's staged mode, which classifies every staged path through the layout module and also decides whether unit tests run (I4). The hook keeps no path list. |
| `scripts/pass6/checks.py` | `COMMANDS` plugin lists, `tmp/en` files and `scripts/...` paths; `DIALOGUE_PATH` etc. `^src/` regexes; `scripts/`, `tests/`, `topics.tsv`, `dupes-keep.tsv`, `esm-drift-keep.tsv`, `linkmap/`, `terms/*/collection.json`, `DIGEST_INPUTS`; `basis()` globs; `RATCHET`; `tmp/checks` | Commands are built per layer from the layout module. Path classes (dialogue, script, cell, header, keep, registry, links, layer declaration, logs, live docs, code) are layout queries. `basis()` hashes the files the layout module lists, not root globs. Receipts go to `tmp/<layer>/checks/`. |
| `scripts/digest_check.py` | `LOGS`, `DIGEST`, `parents[1]` root | Asks the layout module for the three log paths. |
| `scripts/pass6/checks.sh`, `run_loop.py`, `make_units.sh`, `make_book_units.sh`, `apply_run.sh`, `spell_batch.py`, `dedupe_units.py` | `src/*/`, `tables/prose-plan.tsv`, `spell-allow.txt`, `scratch/` brief examples, `run_loop` calling `sh scripts/pass6/checks.sh` | Take `--layer`; resolve through the layout module. `run_loop` calls `just check`. `run prepare` refuses a brief that git does not track (I6). The shell scripts call Python for paths. |
| `align.py`, `provenance.py`, `term_store.py`, `term.py` | `--terms`/`--layers`, `master_of` (`"src"`), `master_of_dir`, `MASTERS`, `DEF_TOPICS`, `REPO/"terms"`, `REPO/"DECISIONS.md"`, the `../DECISIONS.md` links of `decision_index` | Layers come from `layer.toml` through the layout module; the master of a plugin comes from its declaration, not its name (I3). The term index computes each link from its own location and the DECISIONS path (E11). |
| `ctx.py`, `en.py`, `batch.py`, `protect.py`, `replace.py`, `spell.py`, `variety.py`, `prose_report.py`, `glossary.py`, `sentence_case.py`, `typecheck.py`, `split.py` | `DEF_SRC`, `DEF_MAP`, `HERE/"src"`, keep/skip files, `tables/*`, `tmp/aligned.tsv`, `tmp/ctx-twins.json` | Defaults from the layout module, given `--layer`. Positional source arguments stay for fixtures. |
| `coverage.py`, `dupes.py`, `link_marks.py`, `twin_drift.py`, `topics.py`, `topic_graph.py`, `topic_collisions.py`, `cell_refs.py`, `cell_parity.py`, `check_esm_reverts.py`, `check_cell_stubs.py`, `l10n_check.py`, `rename_topic.py`, `rename_cell.py`, `keeps.py` (docstring) | `DEF_KEEP`, `DEF_REGISTRY`, `DEF_ES`, `DEF_EN`, `EN_DIR`, `DEF_L10N`, `DEF_SRC`, `linkmap` import via `sys.path` | Same. `keeps.py` describes the files by role, not by root path. |
| `linkmap/linkmap.py` | `DEF_MAP`, `DEF_TMP`, `DEF_ALIGNED`, `DEF_EN`, `HERE/"src"` glob, `sys.path` to scripts | Same; becomes a module in `tools/`. |
| `ini_text.py`, `fallback.py`, `voice_progress.py`, `voice_stale.py`, `voice_ui/*` | `data/Morrowind.ini`, `data/Sound/Vo`, `voice/*.json`, `docs/voice-progress.svg`, `REPO_ROOT` | Same; voice tools take `--layer`. |
| tests (about 40 files name moved paths or use depth-based imports) | real `linkmap/links.tsv`, `terms/`, `terms/legacy`, `variety-lexicon.tsv`, `ratchet.tsv`; staged-path and log-name strings in `test_pre_commit_hook.py`, `test_checks.py`; the `../DECISIONS.md` literal in `test_term_store.py`; `linkmap/tests` in `test_linkmap_suite.py`; `from test_linkmap import` and `HERE`-based `sys.path` in `linkmap/tests/*` | Fixtures build throwaway layers through the layout module's API. Tests that read real data ask the layout module for `core`. Hook and runner tests stage `layers/<id>/...` and `docs/...` paths. |
| `.claude/workflows/translate-batches.js` | absolute `ROOT`, `scripts/batch.py`, `src/*/`, `GUIDELINES.md`, `linkmap/links.tsv`, a scratch brief | Prompts call `just batch-apply-dry <layer> <file>` (or the tools module) instead of a script path and a glob; `GUIDELINES` and brief paths are `docs/...`; the layer is a workflow arg. |
| `terms/core/collection.json` | `../../tmp/en/*.json`, `../../src/*` | Keys removed (D2). |
| `README.md`, `AGENTS.md`, `GUIDELINES.md`, `ROADMAP.md`, `STATUS.md`, `TODO.md`, `DIGEST.md`, `tables/README.md`, `linkmap/README.md`, `docs/rank-words.md` | layout block, recipes, keep-file table, scratch brief models and other scratch cites (DIGEST cites one), dev `openmw.cfg` lines (`data/`, `out/`) | Rewritten by hand in the commit that moves what they cite; the doc-path gate (I5) proves it. |
| data that names paths: `coverage-keep.tsv`, `cell-*-keep.tsv`, `esm-drift-keep.tsv`, `dupes-keep.tsv`, `link-keep.tsv`, `ratchet.tsv`, `spell-allow.txt`, `twins-*.tsv`, `variety-*.txt`, `tables/*`, `terms/legacy/*`, `terms/migration-report.*`, `linkmap/links.tsv` | `scripts/...` and `scratch/...` inside notes | Notes are prose, not paths a tool reads. The legacy ledger keeps its text. The others are fixed in the commit that moves what they cite; I5 does not scan them. |

## 4. Invariants

- I1. Single owner of layer paths. Outside the layout module and
  `layers/*/layer.toml`, no tracked file in `tools/`, `justfile`,
  `.githooks/` or `.claude/` spells `layers/`, a per-layer part name used
  as a path (`plugins/`, `assets/`, `keep/`, ...), a plugin directory
  name, a master name, a keep file name or `tmp/en`. In `tests/` the same
  holds for paths of the real tree; a fixture may name its own masters
  and plugins when it builds a layer through the module's API. The
  `scripts/pass6/checks.sh` alias (D5) is exempt until FU1 removes it.
- I2. One layer declaration. A layer exists if and only if
  `layers/<id>/layer.toml` exists. Every tool that loads layers gets the
  same ancestry from the same parse. A parent missing, a cycle, a
  non-root layer with no parent, a second root, or two layers claiming
  one plugin directory is an error (today's `ordered_layers` and
  `Store.load` rules, kept).
- I3. A plugin's master is declared, not inferred. No tool derives a
  master from a directory name or path component.
- I4. Any staged path that a check reads selects that check, and any
  staged code or test selects the unit tests. The classification lives
  in one place (the check runner, via the layout module); the hook has
  no list of its own, so the two cannot disagree. Doc checks (the digest
  gate and the doc-path gate) read docs. A commit whose staged paths are
  read only by doc checks runs only those checks; a commit with no path
  any check reads runs nothing.
- I5. No live doc cites an untracked repo path. A live doc is every
  tracked `*.md` outside `layers/*/plugins/`, except: DECISIONS and
  TOOLING entries numbered up to and including the migration entry,
  `docs/run-log-archive.md`, `docs/evidence/`, and the frozen ledger
  under `layers/*/terms/legacy/`. A token checked is file-shaped: a path
  with at least one `/` and a final component, or a Markdown link
  target, which resolves relative to the doc that holds it. It must be
  tracked by git. Generated or ignored roots (`tmp/`, `out/`, `release/`,
  `references/`) are allowed as output locations. A file under
  `scratch/` is never allowed; the bare word `scratch/` in prose is.
- I6. A run's brief is tracked. `just run prepare` refuses a `--brief`
  that git does not track, so a STATUS row never cites a scratch file.
- I7. Moves keep history. In C5, every moved file has the same blob
  before and after. In C7, DECISIONS, TOOLING and every moved scratch
  file keep their blob; a doc that C7 both moves and rewrites
  (GUIDELINES, ROADMAP, DIGEST, the two READMEs, rank-words) and the
  code moves of C2 and C3 may change, but git must still detect each one
  as a rename, so `--follow` and blame keep working.
- I8. Player-visible output does not change: the bytes of each built
  `.esp`, the BSA's file list, and the release folder's file list
  (`VERSION` included), the version text it carries, and the
  `pegar-en-openmw.cfg` text.
- I9. Every commit of the migration passes the full check set
  (`checks.sh` until C4 adds `just check`; the full set, not
  `--staged`) and `python3 -m unittest`, with an unchanged ratchet.

## 5. Replacing tracked scratch/

Every scratch file still tracked when C7 starts moves; none is deleted
here (E7). The class comes from a rule re-run at C7, not from a saved
list:

- Brief models (a brief a live doc, the workflow or `run_loop` names as
  a model) go to `docs/briefs/`: the variety brief, the links-brief
  paragraph, the prose brief, the books brief with its addendum and
  combined form, the titles brief, and `docs/rank-words.md`.
- Designs and plans (the player-sex split design, the eval drift plan)
  go to `docs/plans/`.
- Everything else goes to `docs/evidence/<entry>/`, by the log entry or
  STATUS run id that cites it; a file cited by several goes under the
  oldest. That covers the smoke-test kit (`docs/evidence/243/`), the
  ROADMAP-cited `scratch/archive/*`, the lessons reviews, the eval and
  titles outputs, the t58 files, the files cited only by DECISIONS or
  TOOLING, and the untracked files the deletion task force-added because
  STATUS rows cite them.
- Every live citer (AGENTS, README, ROADMAP, STATUS, TODO, DIGEST, the
  two READMEs, the workflow, `run_loop.py` examples, tests, notes in
  data files) is rewritten in the same commit. Old DECISIONS and TOOLING
  entries keep their old paths; the C8 table maps them.
- AGENTS.md's rule "write the pass's brief in `scratch/` first" becomes
  "in `docs/briefs/`". scratch/ stays ignored and is never cited (I5).
- Live docs are rewritten, not exempted. STATUS and ROADMAP are working
  boards, not append-only logs, so the change rewrites no history. Each
  line changes in the commit that moves what it cites (C2, C5, C7).
- The gate (I5) is a check-set row and a doc check (I4). It scans live
  docs for file-shaped tokens, tests each one with `git ls-files`, and
  prints `doc-paths: <file>:<line> <path>` for each failure. It must
  report 0.

## 6. History

- DECISIONS.md and TOOLING.md move to `docs/` byte-identical (I7) and
  stay append-only. Their old entries keep old paths.
- One TOOLING entry (number per D8) records the layout decision, the
  rejected ideas of section 8, and the old-path -> new-path table,
  ordered by section 3.1, with one row per moved scratch directory.
- No tool resolves old paths. Old paths appear only in frozen text,
  where a reader needs the table and the history, not a resolver. A
  resolver would keep two path vocabularies alive, which I1 exists to
  stop. `just term` and the checks never read an old log path.

## 7. Proof obligations

- PO1 (I1). A test scans I1's files with path-shaped patterns only
  (`layers/`, a part name followed by `/`, a quoted plugin or master
  name of the real tree, a keep-file name, `tmp/en`). It expects matches
  only in the layout module, `layer.toml` and the exempt alias. The
  broad 3.2 sweep is the human before/after finder, not this gate: it
  also matches docstrings and help text. A planted literal must make it
  fail.
- PO2 (I2, I3, D3). Fixture tests through the layout API: a two-layer
  tree (core plus a child naming it as parent) loads parents first, the
  child's English masters include core's, an unchanged child field keeps
  core's scope, and an inherited word list is the union while an own
  file is the child's alone. Each error case of I2 is rejected, and so
  are an unknown layer id and a missing part (no fallback). A plugin
  whose directory name does not follow "Espanol - X" still gets its
  declared master.
- PO3 (I4). Runner classification tests stage one file of each class
  under `layers/<id>/` (dialogue, script, cell, header, a keep file,
  `topics.tsv`, `links.tsv`, `layer.toml`, `terms/`) and under `tools/`,
  `tests/` and `justfile`; each selects its checks, and code or tests
  also select the unit tests. `docs/DECISIONS.md`, `docs/TOOLING.md`
  and `docs/DIGEST.md` select the digest gate; any live doc selects the
  doc-path gate and nothing else; a `layers/<id>/assets/` file alone
  selects nothing. One hook test confirms the hook only relays the
  runner's decision; the existing non-ASCII-path test is kept.
- PO4 (I5). Gate tests: a live doc citing an untracked file fails; the
  same token in a pre-cutover DECISIONS/TOOLING entry passes; a token in
  the frozen ledger passes; `tmp/...` passes; `scratch/x.md` fails in a
  live doc and the bare word `scratch/` passes; a relative Markdown link
  resolves from its doc's folder.
- PO5 (I6). `run prepare` with an untracked brief exits nonzero.
- PO6 (I7). For C5, `git diff -M --name-status HEAD~1` lists every moved
  file as `R100`; for C7, every DECISIONS, TOOLING and scratch move as
  `R100` and every other moved doc as `R`; for C2 and C3, as `R` with
  any score. Verify this rather than assume it: exact renames are
  detected before `diff.renameLimit` applies, but the move commits carry
  thousands of renames.
- PO7 (I8). Before C1 and after the last commit, `just build` and `just
  release` produce byte-identical `.esp` files and the same release file
  list, `VERSION` file, LEEME and `pegar-en-openmw.cfg`. The comparison
  is recorded in the run row.
- PO8 (I9). Every commit records a full check receipt and a passing
  unittest run. The ratchet is unchanged.
- PO9 (premise E3). After C4 routes everything and before C5 moves, the
  sweep finds no `"src"` path-component logic left (`align.master_of`).
  A runner test shows that changing a keep file, a log or `links.tsv`
  makes a saved receipt stale (the basis follows the layout module).
- PO10 (E11). The term-index test checks that each generated DECISIONS
  link resolves from the index's own location, not a fixed string.
- PO11 (D7). After C7, `git ls-files scratch` is empty.

## 8. Out of scope, accepted risks, rejected ideas

- OOS1. The mod pilot: adding Tamriel Rebuilt as a layer, where its
  masters come from (a second data directory), and how a child's checks
  treat findings on its parent's records, including whether a child may
  extend a parent's keep file.
- OOS2. Rewriting history (`git filter-repo`) to make old paths current.
- OOS3. Untracking `layers/core/assets/Morrowind.ini` (a tracked build
  output) or `terms/decisions.md` (a generated index).
- OOS4. Deleting any `tmp/` or `scratch/` content, tracked or not. The
  deletion task of E7 does that, outside this plan.
- OOS5. DIGEST's content and its gate's rules (E9). This plan only
  moves the file, routes the gate's paths and rewrites its scratch cite.
- AR1. Large move commits (thousands of renames in C5) are slow to show
  in `git log -p` and hard to review by eye. Accepted: PO6 and PO7
  replace eyeball review.
- AR2. The developer's `openmw.cfg` `data=` lines change (`out/` ->
  `out/core/`, `data/` -> `layers/core/assets/`). Accepted: README says
  so in the move commit. Players are not affected (I8).
- AR3. Muscle memory and external notes that cite `src/...` break.
  Accepted: the mapping table, and `just find` keeps working.
- AR4. `docs/evidence/` holds every file a log entry cites, including
  ones only old entries cite (owner, 2026-10-20). Accepted: it is
  grouped by entry, and nothing new lands there except through a log
  entry or run row.
- RI1. Kind-first (`src/<layer>/`, `data/<layer>/`, `terms/<layer>/`,
  `keep/<layer>/`). Rejected: a layer would stay spread across a dozen
  roots. Adding, removing or shipping a mod would touch all of them, and
  every tool would still need a per-kind path rule. The per-kind split
  is what TOOLING 80's `terms/<layer>/` already does, and it is why the
  layer declaration ended up inside the term store (E2).
- RI2. A shared top-level data directory (`lang/es/` or similar) for
  language lists. Rejected: core's own file, inherited (D4), covers it
  with no new root and no rule for which files are shared.
- RI3. Keeping the hook's own path regex beside the runner's.
  Rejected: two classifiers drift (E4).
- RI4. Keeping `linkmap/` as one folder of code, data and tests
  (TOOLING 301). Rejected: the data is per layer and the code is shared,
  so one folder cannot hold both.
- RI5. Resolving old log paths in tools (section 6).
- RI6. A pure `git mv` commit followed by a fix-up commit. Rejected: it
  breaks "every commit green", and history follows exact renames in a
  mixed commit anyway (D6).
- RI7. Keeping the JSON layer manifest beside `layer.toml`. Rejected:
  two declarations (I2).
- RI8. Letting old paths in the logs pass the gate through the mapping
  table, as the brief suggested. Rejected: old entries also cite paths
  that were never tracked (untracked scratch work, `tmp/` files) or that
  were deleted long ago. A map built from this move cannot cover them,
  so the gate would need a hand-kept allowlist that grows forever.
  Exempting entries up to the cutover is exact, and the table stays a
  reader's aid (section 6).
- RI9. Keeping both the root `VERSION` and a `layer.toml` version.
  Rejected: a release is per layer, and two owners of one number drift
  (D9).
- RI10. Moving the `spell-allow.txt` word rows to a separate shared
  file. Rejected: with D4, core's file already serves every descendant
  (D10).

## 9. Implementation discretion

- The `tools/` package's concern split and module names, and the
  layout module's API, provided I1-I4 hold.
- `layer.toml` key spelling, and how the root layer writes "no parent"
  (TOML has no null). The key must still be explicit: TOOLING 79 says
  the parent is declared.

## 10. Owner questions

None open. The answers of 2026-10-20 are D4 (keep files), D5 (`just
check`, the aliases, `out/<layer>/`), D7 and AR4 (scratch), D9
(version), D10 (`spell-allow.txt`) and section 11 (who edits what).

## 11. Concurrency and authorization

Between C1 and C8, nothing else may commit or run on this checkout:

- no pass-6 run (`just run prepare/finish`, `batch-apply`);
- no other agent or worktree that edits `src/` or the keep files;
- no `just voice-ui` promoting into `data/Sound/Vo`.

C1 starts only on a clean tree, after the deletion task of E7 has landed
its commit. Finish or abandon open runs first; `tmp/runs/*.args.json`
carry old script and source paths. The hook stays installed, but each
commit runs the full set by hand (I9), because `--staged` cannot be
trusted across the commit that changes its own classifier. After C5,
delete the path-bearing caches before the first check: `tmp/aligned*.tsv`
(they carry source paths, and `en`, `ctx` and `batch-extract` reuse them
when present) and `tmp/ctx-twins.json`. `tmp/en` stays valid. Receipts
under `tmp/checks/` carry an old-path basis, so force `just align`,
record a new receipt and confirm the ratchet is unchanged (PO8). Check
free disk space before C5: a re-align and two release builds must fit;
moves add no object bytes.

The orchestrator authorizes each implementing agent, per task, to edit
the justfile and the docs that task needs (README, AGENTS, GUIDELINES,
ROADMAP, the logs' moves and the C8 TOOLING entry), which AGENTS.md's
subagent rule otherwise forbids, as done throughout 2026-10-20.
AGENTS.md's rule itself is unchanged.

## Commit progress

Each commit leaves every check green (I9). Docs that agents follow
change in the commit that moves what they cite. STATUS gets a run row in
each.

- [x] C1. Re-run the 3.2 sweep and the scratch rule of section 5. Drop
  `tools/` from `.gitignore`; add the repo-root helper and replace
  depth-based root discovery and `sys.path` arithmetic with it (still
  under `scripts/`). No move.
- [x] C2. `git mv scripts/* tools/`, `linkmap/linkmap.py` -> `tools/`,
  `linkmap/tests/*` -> `tests/`; delete `tests/test_linkmap_suite.py`;
  leave `scripts/pass6/checks.sh` as a stub that runs the moved runner
  (D5). Update the justfile, hook, runner commands, workflow, README,
  AGENTS, `run_loop`, and test imports to `tools/`. Moved files may need
  edits (PO6 allows any rename score).
- [x] C3. Package `tools/` by concern (`python3 -m tools....`); remove
  the remaining `sys.path` inserts; tests import the package.
- [x] C4. Add `layers/core/layer.toml` (with the version) and the layout
  module, whose per-layer convention still resolves to today's paths.
  Move `id/parent/en/es` out of the collection; delete the JSON manifest
  path; remove root `VERSION` and read the version through the module
  (D9). Then route every consumer of 3.2 through the module: `--layer`
  on tools and recipes, generated check commands and receipt basis,
  declared masters (I3), the hook delegating to the runner (I4), the
  log paths of the digest gate and term store, the workflow. Add `just
  check [layer]` and point the aliases at it. Add PO1, PO2, PO3 and PO9.
  Paths still old. Split into C4a/C4b if review needs it.
  - [x] C4a. `layers/core/layer.toml` and `tools/layout.py`; the term
    store, `align`, `topics` and the digest gate read layers, masters and
    log paths from the module; the JSON manifest path and root `VERSION`
    are gone; masters are declared (I3); PO2.
  - [x] C4b. Route every other consumer of 3.2 (`--layer`, recipes, the
    runner's commands, basis and classification, the hook, `just check`,
    the workflow, docstrings); PO1, PO3, PO9.
- [x] C5. The move. `git mv` every layer path of 3.1 into
  `layers/core/` (R100); `out/` becomes `out/core/`. Edit only the
  layout module's convention, the docs that cite the moved paths, and
  the dev `openmw.cfg` lines in README. Force a re-align; new receipt;
  PO7.
- [x] C6. Split `spell-allow.txt` (D10): the `id:` rows go to an own
  keep file, the words stay core's inherited list; `spell.py` reads
  both.
- [x] C7. Docs and scratch. `git mv` DECISIONS, TOOLING, DIGEST,
  GUIDELINES, ROADMAP, `linkmap/README.md`, `tables/README.md` and
  `docs/rank-words.md` into `docs/`, and point the layout module's doc
  paths at them. Move every tracked scratch file per section 5. Rewrite
  their citers and STATUS rows (DIGEST included); change AGENTS' brief
  rule; regenerate the term index (PO10); add I6 (PO5). PO11.
- [x] C8. Gates and record. Add the doc-path gate to the check set as a
  doc check (PO4) and confirm it reports 0 (C2, C5 and C7 already
  rewrote the citers). Append the TOOLING entry with the old -> new
  table (section 6). Close the plan.

## Follow Up

- FU1. Done (2026-10-25). One release after C8, remove the
  `scripts/pass6/checks.sh` stub and `just run-checks`, and the I1
  exemption for the stub.
- FU2. Done (2026-10-25). The build-failure test of the check runner
  passes without reaching its point (noted at C4b); make it fail when the
  build fails. It died in the `bsa` dependency on a missing
  `tools.layout`, and its layer declared one plugin, so `build: second`
  could never print. It now declares two plugins, copies the tools,
  skips the archive with `--no-deps`, and asserts that the first plugin
  was built.
- FU3. Decide the old root `tmp/` and `out/` caches and the
  `.DS_Store`-only `src/` and `data/` folders left on disk (C5); the
  orchestrator raises them with the owner.

## Implementation notes

- C1. Baseline before C1 (07658328): `just release` built
  `Espanol - Bloodmoon.esp` ca74d65f..., `Espanol - Morrowind.esp`
  1333fed2..., `Espanol - Tribunal.esp` 37f5f4a7..., `tes3-es.bsa`
  61c718b4... (sha256); a second build of the same tree gave the same
  bytes, so the build is a usable oracle for I8. The check set needs
  `MW_DATA` in the environment (`align`); every run of this plan sets it.
- C1. The root helper (`scripts/repo.py`) walks up to the directory that
  holds `justfile` and `.git` instead of counting parents, so C2 and C3
  do not have to touch it. The shell scripts use
  `git rev-parse --show-toplevel`. Tests reach the tools through one
  module, `tests/support.py`. The modules in `scripts/pass6/`,
  `scripts/voice_ui/` and `linkmap/` still need one `sys.path` insert
  to reach `scripts/`; C2 (linkmap) and C3 (the package) remove them.
- C2. DIGEST.md keeps its three `scripts/` cites (D4, T181/T182, T137
  lines). The orchestrator's brief for this run authorizes moving DIGEST.md
  byte-identically and adding the C8 line, not rewriting its text, while
  this plan rewrites its path cites (C2, C7). They are recorded here and
  wait for an explicit go; until C8 adds the doc-path gate nothing fails.
- C2. Cites of scripts retired long ago (`scripts/demonyms.py`,
  `ranks.py`, `book_headings.py`, `keep_freeze.py` and the like) keep
  their old path: rewriting them would name a `tools/` file that never
  existed. `terms/core/collection.json` is left as it is: its
  `scripts/` mentions quote the frozen legacy ledger and old rationales.
- C2. The hook calls `python3 tools/pass6/checks.py --staged` directly and
  counts `scripts/` (the alias) as checked code until FU1 removes it.
- C2. Every moved file is a rename at git's default 50% threshold except
  `tools/pass6/apply_run.sh` (41%: three of its twelve lines name the
  moved paths). `git diff -M30%` and `git log --follow -M30%` pair it.
- C3. The concern split: `tree`, `terms`, `links`, `checks`, `edit`,
  `build`, `runs`, `voice`; module basenames are kept except the check
  runner, `pass6/checks.py` -> `checks/runner.py` (`pass6` named a pass, not
  a concern). Tools run as `python3 -m tools.<concern>.<module>` from the
  root, which puts the root on the path; `python3 -m unittest` does the same
  for the tests, so no `sys.path` insert is left. The `__init__.py` files
  hold only a docstring, so a fixture tree with no `.git` can import them.
- C3. Entry points that print their docstring instead of using argparse
  still name themselves by basename (`rename_topic.py <old> <new> ...`); only
  `python3 tools/...` invocations were rewritten.
- C3. As in C2, every move is a rename at git's default threshold except
  `tools/runs/apply_run.sh`, which `-M30%` pairs.
- C4. Split into C4a and C4b (the plan allows it): C4a moves the layer
  declaration and the masters, C4b routes the remaining consumers, so each
  commit is reviewable on its own. C4 is ticked with C4b.
- C4a. `layer.toml` writes "no parent" as `parent = ""`. The plugins list
  is in load order (Morrowind, Tribunal, Bloodmoon), where the collection
  listed the Spanish directories by name; `aligned.tsv` and its coverage
  sidecar come out byte-identical, and the candidates sidecar holds the same
  rows in load order.
- C4a. Until C5 the root layer's parts resolve to their old root paths
  (`layout.LEGACY`); any other layer already uses `layers/<id>/<part>`, so
  fixture trees with a child layer work now and C5 only drops the table.
- C4a. `align` no longer reads the term store, so an invalid collection no
  longer stops it; `test_term_integration` tests that an invalid layer
  declaration does instead. `align` aligns one layer with its ancestry
  (default: the root layer) instead of every collection at once.
- C4a. A test points tools at a fixture tree with `layout.override`;
  `layout.checkout()` is always the real tree.
- C4b. The scripts/ alias and `just run-checks` call the check runner
  directly, not `just check`: they pass `--staged`, `--out`, `--status` and
  `--ratchet` through, and `just check` takes only a layer and a receipt
  folder. `run_loop` calls `just check <layer> <folder>`.
- C4b. A recipe takes its layer as its first argument where its callers pass
  no flags (`build`, `check`, `lint`, `variety`, ...), and as `--layer`
  among the arguments it passes on where they do (`ctx`, `prose-report`,
  `batch-*`, `replace`, `l10n`, `run`, `ratchet`). `just batch-apply-dry
  <layer> <file>` is the workflow's dry-run; the workflow takes a `layer`
  argument and finds the guidelines through `python3 -m tools.layout doc`.
- C4b. A run's scratch (`tmp/runs`, `tmp/batches`, `tmp/prose`,
  `tmp/prose-plan-run.tsv`) stays in the root `tmp/`: it belongs to a run,
  not to a layer's outputs.
- C4b. `batch` and `apply_run.sh` default to the layer's ini text as well as
  its plugins (the recipe passed both; `apply_run.sh` passed the plugins
  only). Tools read plugin directories in the declared load order; the only
  visible change is in reports: `tmp/linkmap/learnable.tsv` names two
  Spanish topics as `Ascenso` where it said `ascenso` (the spelling of the
  first file read); every count and every gate output is unchanged.
- C4b. `twin_drift` refuses an ancestry with more than one sex-word list:
  its stale rule cannot merge them yet (the mod pilot, OOS1, decides).
- C4b. The runner treats the justfile as code, so staging it also runs the
  unit tests (several tests run recipes). The hook test now checks only that
  the hook relays the runner; the accented-path test moved to
  `tests/test_checks.py`, which stages it in a throwaway repository.
- C4b. PO1 scans tools/, the justfile, the hook and the workflow for every
  part's place (both conventions), the keep files' names and the quoted
  names of the real tree's masters and plugin directories, and tests/ for
  the places only (a fixture may reuse a keep file's name for its own file).
- C5. `git mv` of 9004 tracked files into `layers/core/`, every one R100.
  `tools/layout.py` drops the `LEGACY` table and the root layer's special
  case, so every layer, the root included, keeps its parts under
  `layers/<id>/`, its reports under `tmp/<id>/` and its build under
  `out/<id>/`. PO1 now looks for those places only.
- C5. The root layer's old outputs in `tmp/` (`aligned*.tsv`,
  `ctx-twins.json`, `linkmap/`, the reports) and `out/` are no longer read
  or written. They stay on disk (OOS4); `just clean` removes the layers'
  folders only. Untracked `.DS_Store` files keep the old `src/` and
  `data/` folders on disk.
- C5. The forced re-align gives the old `aligned.tsv` with the source path
  column rewritten, except three Dialogue files (`1864_Viejo_Aleta_Azul`,
  `3434_Alcaide`, `0768_Espada_BiPolar`). Before the move the disk still
  had them in lower case, from case-only renames that the case-insensitive
  disk never followed. `git mv` wrote git's spelling. The candidates
  sidecar differs only in its hash column of the table. Every other report
  and every gate count is unchanged.
- C5. The term index `layers/core/terms/decisions.md` moves with its blob
  (I7), so its `../DECISIONS.md` links point one level too high until C7
  regenerates it (PO10). Notes inside moved data files keep their old
  paths for the same reason.
- C5. Live docs cite the new places. STATUS rows keep `tmp/` paths that
  describe an earlier run; `tmp/` is an output location (I5).
  `linkmap/ORCHESTRATOR-todo.md` also loses the `linkmap/linkmap.py` and
  `scripts/rename_topic.py` cites that C2 missed. `tables/README.md`,
  `linkmap/README.md` and `linkmap/ORCHESTRATOR-todo.md` stay where they
  are until C7. DIGEST.md gets path-only edits for the moved paths and the
  three `scripts/` cites from C2 (orchestrator's go for this task).
- C6. The `id:` rows go to `keep/spell-skip.txt` (part `spell-skip`, own),
  written `Type:id  # reason` like `spell-nofix.txt`. `spell.parse_allow`
  refuses an `id:` row instead of reading it, so a record skip can no
  longer ride an inherited word list into another layer. `spell` and
  `spell_batch` default their record lists to the layer's misspellings and
  skips (`spell.record_lists`). `just spell` still reports 0.
- C7. `tables/README.md` moves to `docs/tables.md` with `git mv`. No layer
  contract doc exists to fold it into, and a fold would lose the rename
  (I7).
- C7. The layout module gains the doc keys `briefs`, `run-log-archive` and
  `evidence`. The workflow names the links-brief paragraph by file name in
  the folder `python3 -m tools.layout doc briefs` prints.
- C7. Scratch files go by unit: a top-level scratch file or folder, or one
  file of `scratch/archive/`. A unit keeps its own name and inner layout
  under `docs/evidence/<key>/`, so the scripts in a folder still find each
  other. The key is the oldest DECISIONS or TOOLING entry that cites a file
  of the unit by path or name. Without one, it is the oldest run row
  (STATUS, then the run-log archive). A folder cite counts only when no
  file of the unit is cited itself. Three units have no cite of either
  kind. The writer21 split outputs go under 266, the entry of the script
  that wrote them. The archive notes only ROADMAP cites go under 191, the
  entry that made the archive. The smoke kit goes under 243, as section 5
  says. Entries come before runs, whatever their dates; dates would need
  a lookup the logs do not carry for archive rows.
- C7. Moved scratch files, briefs and designs keep their blob, so the
  stale paths inside them stay until C8. The term index is regenerated
  (PO10). STATUS rows cite the new paths. A cite of a scratch file that
  was never tracked becomes words plus the entry or run that replaced it.
- C8. The doc-path gate is `tools/checks/doc_paths.py` (`just doc-paths`,
  `doc-paths` in the check set). A staged log selects it with the digest
  gate; any other Markdown file selects it alone. Every Markdown file of
  the root and `docs/` joins the receipt basis. A claim is a Markdown link,
  or a path whose first segment is a tracked top-level entry or a retired
  one (`src`, `data`, `scripts`, `scratch`, `original`, `terms`, `tables`,
  `voice`, `ini`, and also `linkmap` and `dist`, which have no tracked file
  left). Output roots pass. A code span with spaces that names a tracked
  path is one claim, for the plugin folders.
- C8. Section 4's I5 lists the frozen docs. The orchestrator added one
  case on 2026-10-20: a plan under `docs/plans/` whose "Commit progress"
  has no open box is history and the gate skips it, and an open box makes
  it live again. This plan is the first such plan. Without the rule, its
  inventory of old paths fails the gate, and rewriting that inventory
  would destroy it.
- C8. The briefs, the two designs, ROADMAP, STATUS rows, rank-words and
  links.md lose their last retired cites. A live path is cited where the
  file lives on; otherwise words and the entry that retired it (TOOLING
  213, 344, DECISIONS 202, run A257). DIGEST moves T190 and T191 to
  "History only" and states the new rule as the T369 line. The comment
  in `variety-keep.txt` was fixed by hand. TOOLING 369 carries the
  old -> new table, with one row per moved scratch folder, and the moved
  scratch files grouped by entry.
