## 301. `linkmap/`: a declared hyperlink manifest, required beside the topic graph (2026-09-24)

Context: `topic_graph.py` (TOOLING 167, 174) takes the English as the oracle and excuses its findings through `topic-graph-keep.tsv` and `topic-collisions-ok.tsv`, keyed by (topic, id). Three consequences follow. A keep row does not say which word makes the link, so one accident can silently replace another. Spanish prefix links are never recorded (`whole_word_only`, TOOLING 142). And a topic whose every English link is excused line by line can stop being learnable without any report. Three topics had done so, and one AddTopic named a dead id (DECISIONS 300). The owner asked for a declared list of links per dialogue line, each marked intentional or accidental, with a lint over it, and made it a required check.

Decision: (1) `linkmap/links.tsv` is a TSV sidecar outside `src/` with the columns `kind, id, dialogue, topic, word, note`. The kinds are:
- `link`: an intentional Spanish link, keyed by line and topic, so any wording satisfies it.
- `accident`: keyed by line, topic and the lowercased word the match sits in.
- `en-accident` and `en-drop`: an English link the Spanish does not carry. A note is required, and a `*` id is allowed.

`dialogue` is filled only for a reused INFO id. A speaker-sex copy shares its sibling's rows (TOOLING 276).

(2) `python3 linkmap/linkmap.py check` imports `topic_graph.py`'s scans, `Side.link_sets`, English text lookup and registry pairing, and reports one line per problem:
- `unreachable`, naming the failing engine condition: not found in the text, overshadowed by a longer topic, no response for this speaker, self-echo, or not a live topic.
- `undeclared`.
- `new-accident`.
- `not-carried`: an English whole-word link that no `link` row carries and no `en-*` row excuses.
- `unnoted`: an `en-*` row without a note, or a `link` row the English line does not make, without a note.
- `stale`.

It writes `tmp/linkmap/check.tsv`, prints its summary on stderr and exits 1 on any problem.

(3) `learnable` takes every English topic that an English spoken line or an `AddTopic` makes learnable, and asks whether the built Spanish game still teaches one of its Spanish partners. The Spanish side counts the Spanish scripts plus the English master records the plugin leaves live. It reports `lost`, `unpaired` and `dead-addtopic` (an AddTopic naming no live Spanish topic, which openmw f4bec414 `apps/openmw/mwscript/dialogueextensions.cpp:126-131` reports and skips). `accident-only` is a warning.

(4) `seed` writes the file from the tree. Existing rows and notes win. Otherwise a link is intentional when the aligned English links a paired topic (as a whole word or a prefix), or when its `topic-collisions-ok.tsv` note says "same concept". An uncarried English link takes its `topic-graph-keep.tsv` note: `en-accident` when the note says "accident", `en-drop` otherwise. Reseeding a current file is a byte-identical no-op. After the first seed, agents edit the file by hand from `check`'s output, and a reseed is never used to clear findings.

(5) Wiring:
- `scripts/pass6/checks.py` runs `linkmap` (`check`) and `linkmap-learnable` right after `topic-graph`. Both must pass: all six check counts at 0, and 0 unpaired, lost and dead-addtopic.
- Both are structural checks. `--staged` skips them only when no Dialogue file, Script file (`src/*/NN_Script.json`), `topics.tsv`, `linkmap/` path, `scripts/`, `tests/` or `justfile` is staged. A prose-only dialogue commit that skips `topics` and `dupes` still runs them, because any text can gain or lose a link.
- `.githooks/pre-commit` counts `linkmap/*.py` and `linkmap/*.tsv` as checked paths, and runs the unit tests when `linkmap/*.py` is staged.
- `tests/test_linkmap_suite.py` is a `load_tests` hook that adds `linkmap/tests/` to `python3 -m unittest discover -s tests`.

`topic-graph` and its two keep files stay until the retirement steps in `linkmap/README.md`.

Rejected:
- JSON for the sidecar: notes need escaping, diffs are not per link, and merges conflict more.
- Keying intentional links by word: every rewrite would churn the file.
- Re-implementing the keyword walk: `topic_graph.py` stays the one engine model.
- Cell-aware compatibility in the check: both languages are tested with the Spanish line's filters, and cell names are translated (TOOLING 231 (3)).
- Moving the tests into `tests/`: the manifest keeps its code, data and tests in one folder, and one hook file collects them.
- Replacing `topic-graph` now: that is the owner's later step.

Consequences:
- The first seed declared 13431 linking lines in 32716 rows: 30740 `link`, 570 `accident` (517 of them prefix links no keep file recorded), 1322 `en-accident` and 84 `en-drop` (5 of them `*`). All 692 ok rows and 1404 keep rows mapped.
- After the fixes of DECISIONS 300 there are 32719 rows. `check` reports 0 problems, and `learnable` reports 2032 ok with 0 in every problem class.
- The books runs B10 and B11 caused no drift.
- The check set gains about 15 s.
- There are 33 tests in `linkmap/tests/` and 3 new ones in `tests/test_checks.py` and `tests/test_pre_commit_hook.py`. The repo run has 507 tests.
- `rename_topic.py` does not rewrite `links.tsv` yet, so after a rename the agent fixes the rows by hand from `check`'s output.
- STATUS L01.

Status: applied.
