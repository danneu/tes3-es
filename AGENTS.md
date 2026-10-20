# AGENTS.md

- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org): `type(scope): summary`. No attribution lines.
- Prefer `rg` (ripgrep) over `grep` when searching.
- Use typed Python: annotate function parameters and return values, and give
  collections explicit types where inference is insufficient.
- Plain ASCII still applies to prose, but Spanish text is written with its
  accents and punctuation (á é í ó ú ü ñ ¿ ¡) wherever it appears: records,
  docs, commit messages, and questions to the owner. Never write "Senor"
  for "Señor".

## What this is

A Morrowind English->Spanish translation kept as tes3conv JSON under `layers/core/plugins/`,
rebuilt with `just build` for OpenMW. Read, in this order, before touching
anything: `STATUS.md` (the working board: position, run log, queue,
deferred items), `docs/ROADMAP.md` (the current pass and its done test),
`docs/GUIDELINES.md` (standing rules; "No calques" and "Variety" first),
`docs/DIGEST.md` (the live rules of both logs by topic, each line citing
its entries), `README.md` (tools). Open `docs/DECISIONS.md` and
`docs/TOOLING.md` only for the why behind a
rule: they are append-only logs (never edit an old entry) sharing one
numbering sequence, DECISIONS for the translation and TOOLING for the
scripts.

The stable OpenMW source is available locally in
[references/openmw/](references/openmw/) for researching engine behavior.
Run `just fetch-references` to populate or refresh this Git-ignored checkout
from upstream's `stable` tag. Cite the checked-out commit and source paths
when using it as evidence.

## Commands

    just build [layer]              # a layer's plugins -> its out folder (.esp, .bsa)
    nix develop -c just spell       # must report 0 unknown words
    just lint                       # glossary and structural gates; name rows must be 0
    just links                      # optional diagnostic for inverted-mark topic links
    just typecheck                  # 0 mismatches
    just variety                    # peninsular usages left (pass 5)
    just digest                     # DIGEST.md cites every log entry; 0 missing, 0 unknown
    just doc-paths                  # live docs cite only tracked paths; 0 problems
    just en <type> <id>             # the English of a record
    just ctx <type> <id>            # all the context for one record
    just batch-extract / batch-apply    # reviewed-batch round trip
    sh tools/runs/make_units.sh <prefix> <from> <to> [width] [layer]   # pass 6: extract a run's units
    just run prepare|finish ...         # a run around the workflow (TOOLING 345)
    just check [layer]                  # the pre-commit check set in one go

Topic ids only through `tools/edit/rename_topic.py`, cell names through
`tools/edit/rename_cell.py`. Records in `spell-nofix.txt` and `variety-keep.txt`
are never edited by a script.

## How work is organized

- The session model is the orchestrator: it thinks, decides and asks. Bulk
  work goes to subagents (Opus for anything needing judgment, Sonnet for
  well-specified rewriting). Keep the orchestrator's own token use low.
- Batch rewriting of prose runs through the saved workflow
  `.claude/workflows/translate-batches.js`: Sonnet writes against a brief,
  Opus verifies and reports disputes, nothing inside it writes `layers/core/plugins/`. Use
  it for any pass that edits many records against a written spec; write
  the pass's brief in `docs/briefs/` first and commit it, since `just run
  prepare` refuses a brief git does not track (`docs/briefs/20260904-variety-brief.md`
  is the model; its topic-id wording for `protect` predates TOOLING 325, so
  a new brief takes its "Topic links" section from
  `docs/briefs/20261016-links-brief-paragraph.md` instead). The loop is
  described in README.md.
- Before translating or reviewing any record whose context is not obvious,
  run `just ctx <type> <id>`: it prints the English and Spanish, the speaker,
  the topic, the decoded filters, the journal of any quest they name, the
  neighbouring lines, the entries with identical English, the cell names the
  Spanish must keep verbatim, and, for a Topic, Greeting or Persuasion line,
  its declared links in `layers/core/links.tsv` (other texts list their topic
  ids to keep instead). A batch item from `just batch-extract` already
  carries all of it: a DialogueInfo item's `context` holds the speaker,
  filters, script, neighbours and journal names, and the journals sit
  whole in the `.journals.json` file beside the batch (TOOLING 327). Run
  `just ctx` on a batch item only for what that leaves out.
- For a title or disputed word sense, follow GUIDELINES.md "Context before
  interpretation": `just ctx` is a starting point, not proof of full context.
  Read the complete relevant quest or book before recommending a rendering;
  include the decisive English evidence and record IDs in the recommendation.
  Missing research is not a taste dispute to pass to the owner.
- Judgment calls go to the owner one at a time, with a recommendation and
  the option rejected. When the English settles a question, fix it; do not
  defer to the upstream majority or to a later pass.
- Every decision that affects more than one record gets a DECISIONS.md
  entry. A new DECISIONS or TOOLING entry adds or updates its DIGEST.md
  line in the same commit, and an entry that supersedes another moves the
  old one to DIGEST.md's "History only" (`just digest` checks the cites);
  terms go in `layers/core/terms/` (use `just term` before disputing a settled
  rendering); the ROADMAP item is checked off with
  the commit.
- `STATUS.md` is updated in the same commit as the work: run log row,
  queue, deferred items. Subagents may edit it; they never edit ROADMAP.md,
  DECISIONS.md, GUIDELINES.md, README.md or justfile.
- Other Spanish translations (ESO, Skyrim, fandom wiki) are informative
  only; prefer the project's own coinage over a plain dictionary word.
- Before a commit: `just check` all passed (the set is
  `tools/checks/runner.py#commands_for`, plus the ratchet).
  `just hooks` installs the pre-commit hook; it runs the staged subset and
  omits structural topic checks only for changes that cannot affect them. See
  the commit rule above.
