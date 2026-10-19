# TOOLING drafts, 2026-10-15 (linkmap integration, topic-graph retirement)

Four entries for the orchestrator to append to TOOLING.md, in step order.

## 320. `rename_topic.py` rewrites `linkmap/links.tsv` (2026-10-15)

Context: TOOLING 301 left the hyperlink manifest out of the rename. After `scripts/rename_topic.py`, `linkmap check` reported every row of the old id as stale and every link of the new id as undeclared, and an agent rewrote the rows by hand (linkmap/README.md open question 2). That is a mechanical edit the script already has every input for.

Decision: (1) `scripts/rename_topic.py#renamed_manifest` reads the manifest with `linkmap.read_map` and renames the old id case-insensitively in two columns:
- the `topic` of `link` and `accident` rows, which is a Spanish topic id;
- the `dialogue` of every row, `en-*` rows included. That column names the line's own Spanish topic (filled only for a reused INFO id), so a row left on the old name would stop applying to its line.

The `topic` of `en-accident` and `en-drop` rows is an English id and stays. So does every accident row's `word`: the rename changes no dialogue text, so an accident the new id no longer makes is reported stale by `check`, and the agent deletes it.

(2) The rewrite is planned before any file is touched. A rename that would give two rows one key (a line declaring both the old and the new id) stops there, the way `check_masters` stops an unregistered master. The file is written only when a Dialogue record was renamed, and never under `--dry-run`. The script prints `links.tsv rows updated: N`.

(3) The file is written whole through `linkmap.write_map`, so it keeps its sort order (kind, topic, word, id, dialogue). Three `link Ebonheart` rows sat in the en-accident block of the committed file; they moved into place in the same commit, with no row changed. `tests/test_rename_topic.py#LinkmapTests.test_the_committed_manifest_is_in_write_map_order` holds the committed file in that order, so a rename never reorders unrelated rows. The path is `rename_topic.LINKMAP`, which every test patches.

Rejected:
- Rewriting only the changed lines in place: the file has one defined order, `write_map` already produces it, and a moved topic belongs elsewhere in that order anyway.
- Rewriting `en-*` rows: their `topic` is the English id, which a Spanish rename does not change.
- Rewriting `word`: it is the text the engine matched, not an id. A wrong guess would hide a real change.
- Letting a key collision through to `check`: `read_map` would then refuse the whole file on every later run.

## 321. The topic-graph keep files are frozen, mechanically (2026-10-15)

Context: step 2 of the linkmap integration plan (linkmap/README.md) freezes `topic-graph-keep.tsv` and `topic-collisions-ok.tsv`: `linkmap/links.tsv` carries every one of their rows, and a new exception goes only there. A rule in prose would hold only while agents remember it. Nothing stopped a row being added, and an added row would excuse a `topic-graph` finding that `linkmap check` also reports, so the two gates could drift apart before the keep files retire.

Decision: (1) `scripts/keep_freeze.py` reads each file with `keeps.read`, as `topic_graph.py` does, and reads the same file as it stood at commit `FROZEN_AT` (7bd8dc60, the last commit that wrote either file) with `git show`. A key of today's file that the frozen file lacks is an added row. It prints one `keep-freeze: added <file>:<line> <key>` line per added row and the summary `keep-freeze: N added (topic-graph-keep.tsv R rows, topic-collisions-ok.tsv R rows; frozen at <sha>)`, and exits 1 when N is not 0. Keys compare case-folded, so an edited note passes and a swapped key fails. A removed row passes. So does a missing file, which keeps the later deletion of both files a pure deletion. An unreadable baseline is an error, not a pass.

(2) `scripts/pass6/checks.py` runs it as `keep-freeze`, gated on `added` = 0. It is not in `STRUCTURAL_CHECKS`, so `--staged` never skips it. The hook already counts every root `*.tsv` as a checked path, so a commit that stages only a keep file runs the check set and reaches it (`tests/test_pre_commit_hook.py#PreCommitHook.test_a_frozen_keep_file_runs_the_checks`).

(3) Both files open with a FROZEN comment, and linkmap/README.md says new exceptions go only in links.tsv.

Rejected:
- A row count in `ratchet.tsv`: deleting a stale row and adding a new one in one commit keeps the count, and the ratchet would also demand a "lower it" edit for every stale-row removal.
- A committed copy of the frozen keys: about 2100 rows duplicated beside the files they freeze, where git already holds the baseline.
- Folding the check into `linkmap check`: `--staged` skips the linkmap checks when only a root TSV is staged.
- A unit test only: the hook runs the unit tests only when `scripts/`, `tests/` or `linkmap/*.py` is staged.

## 322. `topic_collisions.py` skips what `links.tsv` declares (2026-10-15)

Context: `just topic-collisions` (TOOLING 231) is the ungated review list of accidental Spanish links. It skipped only the lines `topic-collisions-ok.tsv` accepts, so deleting that file (step 4 of the linkmap integration plan) would have brought back every line it excused. It would also go on reporting the roughly 520 prefix accidents `links.tsv` already declares. On the 2026-10-15 tree it reported 1728 hits on 226 topics.

Decision: (1) `scripts/topic_collisions.py#check` takes `map_path` (`--map`, default `linkmap/links.tsv`). A match is skipped when the manifest declares it, looked up the way `linkmap check` looks rows up (`linkmap.Manifest.for_line`: the line's own rows, a `dialogue` row only for its own topic, and the rows of its speaker-sex sibling when `aligned.tsv` pairs the line as `sex-copy`). Two kinds of row count:
- a `link` row for the topic: the link is intentional, which covers the 640 "same concept" rows carried over from the ok file;
- an `accident` row for the topic whose `word` is the word the match sits in. An accident through another word is still a hit.

`scan_src` now carries each line's `align.sex_copy_of` sibling, and `read_english` can collect the ids aligned as copies. The manifest is imported when the check runs, because `linkmap` imports this module.

(2) The ok file is still read, in addition, so the report does not depend on the order of the remaining steps. Measured: 241 hits on 113 topics with both lists, and exactly the same report (byte-identical) with the manifest alone, so deleting the ok file changes nothing. Every one of the 241 was already a hit before. All 241 are self-echo lines (a Topic response naming its own topic), which the manifest never declares because they teach nothing.

(3) `word_at` has one definition, `topic_collisions.word_at`; `linkmap.word_at` is that function.

Rejected:
- Skipping only `accident` rows, as the plan's first wording said: the 640 "same concept" ok rows are `link` rows in the manifest, so their lines would have come back as hits.
- Keying the skip by (topic, id) without the word: one accident could silently replace another, which is the weakness of the keep files that TOOLING 301 fixed.
- Also dropping self-echo hits: that changes what the review list reports, which is outside this step.

## 323. `linkmap` replaces `topic-graph` as the link gate (2026-10-15)

Context: TOOLING 301 made `linkmap` required beside `topic-graph` and left step 3 of the integration plan for later: retire `topic-graph` as the gate once `linkmap check` was shown to be strictly stronger. Running both costs a full keyword walk per check run. It also keeps two exception systems alive, the keep files and links.tsv, that agents must update in step.

Decision: (1) The claim is proven before the switch, in two parts.
- On the real tree: a test (since TOOLING 324, the `keep-freeze` check) checks that every `topic-graph-keep.tsv` row (English topic, id; `*` included) has an `en-accident` or `en-drop` row in `linkmap/links.tsv`, and that every `topic-collisions-ok.tsv` row (Spanish topic, id) has a `link` or `accident` row. On 2026-10-15 there were 0 gaps across 1390 and 693 rows, all matched by the line's own id.
- On a fixture: `linkmap/tests/test_linkmap.py#TopicGraphSubsumedTest` runs `topic_graph.check` and `linkmap check` on one seeded fixture, then on mutations of it. A dropped carried link gives topic-graph `missing` 1 and linkmap `unreachable`, or `not-carried` when its row goes too. A whole-word stray gives `stray` 1 and `undeclared`. A prefix stray ("vasija") passes topic-graph and fails linkmap, so linkmap is stronger.

(2) `topic-graph` leaves `scripts/pass6/checks.py#COMMANDS`, and with it its `metrics` branch. It was never a structural check, so this one change removes it from both the full and the `--staged` runs, and the hook needs no edit. `tests/test_checks.py` asserts that it is gone and that `linkmap` is present. `just topic-graph` and `scripts/topic_graph.py` stay as a diagnostic. The two keep files, their `scripts/keeps.py` rows and `keep-freeze` stay until the owner approves the deletion (STATUS "Waiting on the owner").

(3) What the run no longer records: the `topic-pairing: N tied, N unpaired` line that rode on `topic-graph`. It has had no ratchet row since commit e0d47691 moved the pairing onto the committed `topics.tsv` registry, which `topics` gates; both counts are 0 today. A stale keep row is no longer reported by any gate. Instead, `keep-freeze` fails on a keep row that has lost its links.tsv row (`uncarried`, TOOLING 324), on every check run, so the keep row goes with it.

(4) The justfile `lint` recipe depends on `linkmap` instead of `topic-graph`, so `just lint` no longer fails on a topic-graph finding; the `topic-graph` and `topic-collisions` recipe comments say what they now are, and AGENTS.md names `linkmap`, `linkmap-learnable` and `keep-freeze` among the pre-commit checks. These landed with the entry. The root README still names `topic-graph` as a gate: it holds the owner's uncommitted edit, so its update waits for that edit to be committed (STATUS "Waiting on the owner").

Rejected:
- Keeping `topic-graph` in the run as an ungated, recorded check: it would cost the walk, and it would still read the frozen keep files and report their stale rows as findings that nothing acts on.
- Retiring it before the proof: a keep row with no manifest row would have been an exception silently lost.
- Deleting the keep files in the same change: that deletes data and waits on the owner.

## 324. `keep-freeze` also fails on an uncarried keep row; receipts hash `linkmap/` (2026-10-15)

Context: TOOLING 323 retired `topic-graph`, so no gate reads the two frozen keep files any more. Its proof that every keep row has a links.tsv row lived in `linkmap/tests/test_linkmap.py#KeepFilesCarriedTest`. The pre-commit hook runs the unit tests only when `scripts/`, `tests/` or `linkmap/*.py` is staged. A dialogue commit could therefore delete a stale `en-*` row and pass, and the orphaned keep row would fail some later, unrelated tooling commit. Separately, `scripts/pass6/checks.py#basis` hashed no `linkmap/` path, so a saved receipt survived an edit of the only link gate's manifest.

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
