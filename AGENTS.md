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
anything, read in this order: `STATUS.md` (the working board),
`docs/ROADMAP.md` (the passes and their done tests), `docs/GUIDELINES.md`
(standing rules; "No calques" and "Variety" first), `docs/DIGEST.md` (the
live rules of both logs by topic, each line citing its entries) and
[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) (layout, setup, commands, batch
runs and releases). Open `docs/DECISIONS.md` and `docs/TOOLING.md` only for
the why behind a rule. They share one numbering sequence: DECISIONS for the
translation, TOOLING for the scripts. They hold only live entries
(DEC-0447): git is the archive, so look there for a deleted entry, an old
run or older wording. A mod layer changes its mod's logic only by an
`overrides.tsv` row naming one of its `DEVIATIONS.md` entries.

The Nexus Mods page (title, summary, description, header and screenshots)
lives in `layers/core/nexus/`; docs/DEVELOPMENT.md lists its files.

## How work is organized

- The session model is the orchestrator: it thinks, decides and asks. Bulk
  work goes to subagents: Opus for anything needing judgment, Sonnet for
  well-specified rewriting. Keep the orchestrator's own token use low.
- Any pass that edits many records against a written spec is a batch run
  (docs/DEVELOPMENT.md#a-batch-run): Opus writes prose, Sonnet only
  flag-driven passes (DEC-0051), and nothing inside the workflow writes
  `layers/core/plugins/`.
- Before translating or reviewing a record whose context is not obvious, run
  `just ctx <type> <id>`, several pairs in one call. A `just batch-extract`
  item already carries that context, and its journals sit beside the batch
  (TOOL-0327).
- For a title or disputed word sense, follow GUIDELINES.md "Context before
  interpretation": `just ctx` is a start, not proof of full context. Read the
  whole relevant quest or book before recommending a rendering, and include
  the decisive English evidence and record IDs. Missing research is not a
  taste dispute to pass to the owner.
- Change only the records the owner's request covers, and those the game
  makes follow them: a line on the same clip, a mod's copy of the line.
  When a check only prefers two texts to match (a twin, a race copy), add
  the keep row it names or ask, as the Wood Elf rows of twins-keep do;
  never reword a record to clear a check. List every record a commit
  changes beyond the request in your report and the commit body.
- A claim about what a build, record or check does names the command or
  check output that showed it. "I looked" is not evidence: run the check,
  or the comparison, before you say there is no problem.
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
  STATUS, by its `RUN-A###` token. Subagents may edit STATUS; they never
  edit ROADMAP.md, DECISIONS.md or GUIDELINES.md, which hold the owner's
  decisions.
- Other Spanish translations (ESO, Skyrim, fandom wiki) are informative
  only; prefer the project's own coinage over a plain dictionary word.
- Before a commit that a check could catch something in, run
  `just precommit` (it reuses stored results, as `just check-quick`
  does), see it pass and confirm what it lists. It is very slow, so skip
  it when no check reads what changed: plain prose in README.md,
  STATUS.md, a plan or other docs needs none. Run it for records, tables,
  keep files, tools, tests, layer files, and for docs a check reads
  (DECISIONS.md, TOOLING.md, DIGEST.md, DEVIATIONS.md, a backticked path
  or a cite). When unsure, run the one check that reads the file
  (`docs/checks.md` names it). No hook
  enforces this: the committer does (TOOL-0526). Do not run the full
  `just check` per commit: it is for a release and a ratchet change only
  (TOOL-0440).
- When a check fails, or before you add a tool, table or exception file,
  read `docs/checks.md` first. Prefer the keep file or tool it names to a
  new one.
- Tooling is our only real verification. When you meet an error a tool
  could catch, add or sharpen the check; fixing only the records leaves it
  open. Keep tools fast: a slow check slows every cycle, so speed up what
  you touch and measure before and after. Usual rules apply: tests,
  `just check`, a TOOLING entry (or a draft). If you can't edit tools,
  report the gap.
- Release only when the owner asks, by docs/DEVELOPMENT.md#releasing.
