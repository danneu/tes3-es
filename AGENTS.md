# AGENTS.md

- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org): `type(scope): summary`. No attribution lines.
- Prefer `rg` (ripgrep) over `grep`.
- Use typed Python: annotate parameters and return values, and type
  collections where inference falls short.
- Prose is plain ASCII, but Spanish text keeps its accents and punctuation
  (á é í ó ú ü ñ ¿ ¡) everywhere: records, docs, commit messages and
  questions to the owner. Never write "Senor" for "Señor".

## What this is

A Morrowind English->Spanish translation kept as tes3conv JSON under
`layers/core/plugins/`, rebuilt with `just build` for OpenMW. Before touching
anything, read in order: `STATUS.md` (the working board),
`docs/ROADMAP.md` (passes and done tests), `docs/GUIDELINES.md`
(standing rules; "No calques" and "Variety" first), `docs/DIGEST.md` (live
rules of both logs by topic, with cites) and
[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) (layout, setup, commands, batch
runs, releases). Open `docs/DECISIONS.md` (translation) and
`docs/TOOLING.md` (scripts) only for the why behind a rule. They share one
numbering and hold only live entries (DEC-0447); git holds deleted
entries, old runs and older wording. A mod layer changes its mod's logic
only by an `overrides.tsv` row naming one of its `DEVIATIONS.md` entries.

The Nexus Mods page (title, summary, description, header, screenshots)
lives in `layers/core/nexus/`; docs/DEVELOPMENT.md lists its files.

## How work is organized

- The session model is the orchestrator: it thinks, decides and asks. Bulk
  work goes to subagents: Opus for judgment, Sonnet for well-specified
  rewriting. Keep the orchestrator's token use low.
- A pass that edits many records against a written spec is a batch run
  (docs/DEVELOPMENT.md#a-batch-run): Opus writes prose, Sonnet only
  flag-driven passes (DEC-0051), and nothing inside the workflow writes
  `layers/core/plugins/`.
- Before translating or reviewing a record whose context is not obvious, run
  `just ctx <type> <id>`, several pairs in one call. A `just batch-extract`
  item already carries that context, with its journals beside the batch
  (TOOL-0327).
- For a title or disputed word sense, follow GUIDELINES.md "Context before
  interpretation": `just ctx` is a start, not full context. Read the whole
  quest or book before recommending a rendering, and cite the decisive
  English and record IDs. Missing research is not a taste dispute for the owner.
- Change only the records the owner's request covers, and those the game
  makes follow them: a line on the same clip, a mod's copy of the line.
  When a check only prefers two texts to match (a twin, a race copy), add
  the keep row it names or ask, as the Wood Elf rows of twins-keep do;
  never reword a record to clear a check. List every record a commit
  changes beyond the request in your report and the commit body.
- A claim about what a build, record or check does names the command or
  check output that showed it. "I looked" is not evidence: run the check
  or comparison before saying there is no problem.
- Judgment calls go to the owner one at a time, with a recommendation and
  the option rejected. When the English settles a question, fix it; do not
  defer to the upstream majority or a later pass.
- Write a reason once, at its widest true scope (DEC-0447): a decision
  covering more than one record gets a DECISIONS.md entry (Rule, Why,
  Rejected); one term's reason goes in its term row in
  `layers/core/terms/`; one record's reason goes in its `"_note"`. A new
  DECISIONS or TOOLING entry adds or updates its DIGEST.md line in the same
  commit; a superseding entry deletes the old one and its DIGEST cite
  (`just digest` checks the cites). Run `just term` before disputing a
  settled rendering. Check off the ROADMAP item in the same commit.
- Update `STATUS.md` in the same commit as the work: queue, open and
  deferred items; delete what the work closed. Find a run in git, not
  STATUS, by its `RUN-A###` token. Subagents may edit STATUS, never
  ROADMAP.md, DECISIONS.md or GUIDELINES.md (the owner's decisions).
- Other Spanish translations (ESO, Skyrim, fandom wiki) are informative
  only; prefer the project's own coinage over a plain dictionary word.
- Before a commit a check could catch something in, run `just precommit`
  (it reuses stored results, as `just check-quick` does), see it pass and
  confirm what it lists. It is very slow, so skip it when no check reads
  the change: plain prose in README.md, STATUS.md, a plan or other docs.
  Run it for records, tables, keep files, tools, tests, layer files, and
  docs a check reads (DECISIONS.md, TOOLING.md, DIGEST.md, DEVIATIONS.md,
  a backticked path or a cite). When unsure, run the one check that reads
  the file (`docs/checks.md` names it). No hook enforces this: the
  committer does (TOOL-0526). Run the full `just check` only for a release
  or a ratchet change, not per commit (TOOL-0440).
- When a check fails, or before adding a tool, table or exception file,
  read `docs/checks.md` first. Prefer the keep file or tool it names to a
  new one.
- Tooling is our only real verification. When you meet an error a tool
  could catch, add or sharpen the check; fixing only the records leaves it
  open. Keep tools fast: a slow check slows every cycle, so speed up what
  you touch and measure before and after. Usual rules apply: tests,
  `just check`, a TOOLING entry (or a draft). If you can't edit tools,
  report the gap.
- Release only when the owner asks, by docs/DEVELOPMENT.md#releasing.
