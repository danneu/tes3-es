# AGENTS.md

- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org): `type(scope): summary`. No attribution lines.- Prefer `rg` (ripgrep) over `grep`.
- Use typed Python: annotate parameters and return values, and type
  collections where inference falls short.
- Prose is plain ASCII, but Spanish text keeps its accents and punctuation
  (á é í ó ú ü ñ ¿ ¡) everywhere: records, docs, commit messages and
  questions to the owner. Never write "Senor" for "Señor".

## What this is

A Morrowind English->Spanish translation kept as tes3conv JSON under
`layers/core/plugins/`, rebuilt with `just build` for OpenMW. Before touching
anything, read in this order: `STATUS.md` (the working board),
`docs/ROADMAP.md` (the passes and their done tests), `docs/GUIDELINES.md`
(standing rules; "No calques" and "Variety" first), `docs/DIGEST.md` (the
live rules of both logs by topic, each line citing its entries) and
`README.md` (layout and tools). Open `docs/DECISIONS.md` and
`docs/TOOLING.md` only for the why behind a rule. They share one numbering
sequence: DECISIONS for the translation, TOOLING for the scripts. They hold
only live entries (DEC-0447): git is the archive, so look there for a
deleted entry, an old run or older wording.
Each layer's `DEVIATIONS.md` lists where its plugin leaves its source as
`DEV-<TAG>-N` entries (the tag is its layer.toml `deviations`); a mod
layer changes its mod's logic only by an `overrides.tsv` row naming one.

`references/openmw/` is a Git-ignored checkout of OpenMW's `stable` tag for
researching engine behavior; `just fetch-references` fills or refreshes it.
Cite its commit and source paths when you use it as evidence.

## Commands

    just build [layer]              # a layer's plugins -> its out folder (.esp, .bsa)
    nix develop -c just spell       # must report 0 unknown words
    just lint                       # glossary and structural gates; name rows must be 0
    just links                      # optional diagnostic for inverted-mark topic links
    just typecheck                  # 0 mismatches
    just variety                    # peninsular usages left (pass 5)
    just digest                     # DIGEST.md cites every log entry; 0 missing, 0 unknown
    just doc-paths                  # live docs cite only tracked paths; 0 problems
    just cites                      # every DEC-/TOOL-/RUN-/DEV- cite is one live token; 0 problems
    just sizes                      # STATUS, DIGEST and log entry sizes; capped
    just orphans                    # evidence, briefs and plans nothing cites; 0 of each
    just en <type> <id>             # the English of a record
    just ctx <type> <id>            # all the context for one record
    just batch-extract / batch-apply    # reviewed-batch round trip
    sh tools/runs/make_units.sh <prefix> <from> <to> [width] [layer]   # pass 6: extract a run's units
    just run prepare|finish ...         # a run around the workflow (TOOL-0345)
    just check [layer]                  # the full check set in one go
    just check-quick [layer]            # reuses unchanged checks; never verifies
    just release [layer] [--dirty]      # zip every layer; record a clean release (TOOL-0532)
    just publish --notes-file <notes>   # the recorded zips as a GitHub draft (TOOL-0533)

Rename topic ids only with `tools/edit/rename_topic.py` and cell names only
with `tools/edit/rename_cell.py`. No script edits a record in
`spell-nofix.txt` or `variety-keep.txt`.

## How work is organized

- The session model is the orchestrator: it thinks, decides and asks. Bulk
  work goes to subagents: Opus for anything needing judgment, Sonnet for
  well-specified rewriting. Keep the orchestrator's own token use low.
- Batch rewriting runs through the saved workflow
  `.claude/workflows/translate-batches.js`: a writer works against a brief
  (Opus for prose, Sonnet only for flag-driven passes, DEC-0051), Opus
  verifies and reports disputes, and nothing inside it writes
  `layers/core/plugins/`. Use it for any pass that edits many records
  against a written spec. Write the pass's brief in `docs/briefs/` and
  commit it first: `just run prepare` refuses an untracked brief. Model a
  brief on `docs/briefs/20260904-variety-brief.md`, but take its "Topic
  links" section from `docs/briefs/20261016-links-brief-paragraph.md`, since
  the model's `protect` wording predates TOOL-0325. README.md describes
  the loop.
- Before translating or reviewing a record whose context is not obvious, run
  `just ctx <type> <id>`. It prints the English and Spanish, the record's
  note and the reasons of the terms its English matches, the speaker,
  topic, decoded filters, the journal of any quest they name, the
  neighbouring lines, the identical-English twins, the cell names to keep
  verbatim, and, for a Topic, Greeting or Persuasion line, its declared
  links in `layers/core/links.tsv` (other texts list topic ids to keep). A `just batch-extract` item already carries
  this: a DialogueInfo item's `context`, plus the whole journals in the
  `.journals.json` file beside the batch (TOOL-0327). Run `just ctx` on a
  batch item only for what that leaves out.
- For a title or disputed word sense, follow GUIDELINES.md "Context before
  interpretation": `just ctx` is a start, not proof of full context. Read the
  whole relevant quest or book before recommending a rendering, and include
  the decisive English evidence and record IDs. Missing research is not a
  taste dispute to pass to the owner.
- Judgment calls go to the owner one at a time, with a recommendation and
  the option rejected. When the English settles a question, fix it; do not
  defer to the upstream majority or to a later pass.
- Write a reason once, at the widest scope it is true for (DEC-0447): a
  decision that covers more than one record gets a DECISIONS.md entry (Rule,
  Why, Rejected); a reason for one term goes in its term row in
  `layers/core/terms/`; a reason for one record goes in its `"_note"`. A new
  DECISIONS or TOOLING entry adds or updates its DIGEST.md line in the same
  commit, and an entry that supersedes another deletes the old one and its
  DIGEST cite (`just digest` checks the cites). Run `just term` before
  disputing a settled rendering. Check off the ROADMAP item in the same
  commit.
- Update `STATUS.md` in the same commit as the work: queue, open and
  deferred items; delete what the work closed. A run is found in git, not
  STATUS: its commit subject ends in its `RUN-A###` token, which
  `just run finish` drafts. Subagents may edit STATUS; they never edit
  ROADMAP.md, DECISIONS.md or GUIDELINES.md, which hold the owner's
  decisions.
- Other Spanish translations (ESO, Skyrim, fandom wiki) are informative
  only; prefer the project's own coinage over a plain dictionary word.
- Before a commit, run `just check` and see it pass (the set is
  `tools/checks/runner.py#commands_for`, plus the ratchet). No hook
  enforces this: the committer does (TOOL-0526). `just check-quick` is
  not enough.
- When a check fails, or before you add a tool, table or exception file,
  read `docs/checks.md` first. Prefer the keep file or tool it names to a
  new one.
- Tooling is our only real verification. When you meet an error a tool
  could catch, add or sharpen the check; fixing only the records leaves it
  open. Keep tools fast: a slow check slows every cycle, so speed up what
  you touch and measure before and after. Usual rules apply: tests,
  `just check`, a TOOLING entry (or a draft). If you can't edit tools,
  report the gap.

## Releasing

Only when the owner asks. All layers share core's version (TOOL-0532).

1. Bump `version` in `layers/core/layer.toml`; `just check`; commit.
2. `just release`: every layer must come out `clean`. Commit the
   `releases.tsv` rows it writes, and push.
3. Write the notes from `git log v<previous>..`: what a player would
   notice, a section per layer, Spanish first and the English under a
   `---`. Name in-game things as the game does (`just term`). A mod
   layer with no change of its own says it was rebuilt on core.
4. `just publish --notes-file <notes>` makes a GitHub draft (TOOL-0533).
   The owner reads and publishes it; that creates the `v<version>` tag.
