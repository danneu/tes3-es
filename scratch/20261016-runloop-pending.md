# One-command run loop: pending edits to owner-held files

The code is `scripts/pass6/run_loop.py` and `tests/test_run_loop.py`. The
TOOLING entry is drafted in `scratch/20261016-t345.md`. AGENTS.md's
Commands block already carries the new line. Each change below is exact
text for a file subagents do not edit.

## justfile

Add after the `run-checks` recipe:

    # One pass 6 run around the translate-batches workflow (TOOLING 345):
    # `just run prepare mw-mq 29 42 --brief scratch/b.md --what "dialogue lines"`,
    # then `just run finish tmp/runs/mw-mq-29-42.args.json [--apply --decided]`.
    [positional-arguments]
    run *args:
        python3 scripts/pass6/run_loop.py "$@"

## README.md

1. In the command block under "# pass 6 batch loop", replace the three lines

        sh scripts/pass6/make_units.sh <prefix> <from> <to> [width]   # re-extract a run's units
        .claude/workflows/translate-batches.js                        # Sonnet writes, Opus verifies
        sh scripts/pass6/apply_run.sh                                 # dry-run, then apply a run

   with

        just run prepare <prefix> <from> <to> --brief <brief> --what <what>
                                  # extract a run's units -> tmp/runs/<name>.args.json
        .claude/workflows/translate-batches.js                        # Sonnet writes, Opus verifies
        just run finish tmp/runs/<name>.args.json [--apply --decided]
                                  # disputes, dry-run, spelling, draft row; apply and check
        sh scripts/pass6/make_units.sh <prefix> <from> <to> [width]   # the extract step alone
        sh scripts/pass6/apply_run.sh                                 # dry-run, then apply a file list

2. In the paragraph that starts "In `scripts/pass6/`", after the sentence
   ending "forwards to `just run-checks`.", insert:

   `run_loop.py` (`just run`) joins them for one run, in two halves
   around the workflow, which only the session can launch. `prepare`
   extracts the units and writes the workflow's args to
   `tmp/runs/<name>.args.json`. `finish` reads that file and the
   workflow journals. It lists the disputes in
   `tmp/runs/<name>.disputes.json`, dry-runs every verified file again,
   spellchecks the proposed text and prints a draft run-log row. With
   `--apply` it applies the files and runs the check set. It refuses
   while a chunk lacks a verified file or a passing dry-run, and while
   disputes are open, unless `--decided` is given. It keeps no state:
   each call recomputes from disk (TOOLING 345).

## TODO.md

Replace the "One-command run loop" item with:

    - [x] **One-command run loop.** A script that owns extract, workflow launch,
          dispute extraction from `journal.jsonl`, apply with a per-file force
          list, sweeps, checks, spell-allow prompts and the STATUS run-log row.
          Removes the hand-copied Python snippets and the "(next commit fills)"
          dance, whose per-run overhead multiplies with TR's dialogue volume.
          Status: done as a thin loop over the existing pieces --
          `scripts/pass6/run_loop.py` (`just run`), TOOLING 345. `prepare`
          extracts and writes the workflow args; the session launches the
          workflow; `finish` collects disputes from the journals, dry-runs,
          spellchecks (spell-allow candidates), drafts the run-log row, and
          with `--apply` applies (per-file `--force`) and runs the checks.
          Not owned: the workflow launch (the session's Workflow tool) and the
          sweeps (judgment, different every run).

## STATUS.md

1. Under "Current position", the loop block becomes:

        just run prepare book <from> <to> --brief scratch/20260924-books-brief-combined.md --what "books (...)"
        # Workflow translate-batches, args: the JSON prepare printed (tmp/runs/book-<from>-<to>.args.json)
        just run finish tmp/runs/book-<from>-<to>.args.json   # disputes -> tmp/runs/<name>.disputes.json, dry-run, spelling, draft row
        # dispute review: an Opus agent decides each dispute and patches the verified files
        just run finish tmp/runs/book-<from>-<to>.args.json --apply --decided --run <label>   # apply, then the check set

2. Under "Waiting on the owner", delete the "One-command run loop
   (TODO.md)" bullet. The owner said yes on 2026-10-16.

3. A run-log row:

        | infra-NN | One-command run loop (TOOLING 345, owner's yes 2026-10-16): `scripts/pass6/run_loop.py` `prepare` runs make_units.sh / make_book_units.sh and writes the workflow args to tmp/runs/<name>.args.json; `finish` reads the journals, lists disputes, dry-runs every verified file, spellchecks with meta joined from the chunk, drafts the run-log row, and with `--apply` applies (per-file `--force`, gated on `--decided`) and runs checks.sh. No state beyond the args file. 11 tests; dry run on mw-mq-04 left src/ untouched. | | | | | this commit |

## apply_run.sh

`run_loop.py finish` calls `batch.py apply` itself, so nothing calls
`apply_run.sh` any more. Recommendation: keep it for hand runs on an
arbitrary file list until one run has gone through `just run`, then
remove it. Rejected: removing it now, before the loop has run for real.
`apply_run.sh` passes `src/*/` while `just batch-apply` passes
`src/*/ ini`. The loop follows `batch-apply`.
