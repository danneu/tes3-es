# Drift phase 2 brief (2026-10-19)

You carry out `scratch/20261019-eval/drift/plan.md` section 5, with the
owner's answers below. Read AGENTS.md, the plan in full, DECISIONS 200,
203, 205, 212 (TOOLING), 347 and 348 first.

## The rule (DECISIONS 348(3)), which overrides the plan's buckets

Every non-text value in our plugins equals the GOG masters
(`$MW_DATA/Morrowind.esm`, `Tribunal.esm`, `Bloodmoon.esm`; JSON in
`tmp/en`), except what translating requires:
- renamed topics and cells, with their DELETED stubs;
- speaker-sex splits (DECISIONS 243 and the female infos already added);
- journal flags the translation needs.

So: every RESTORE, NOEFFECT-RESTORE and DOUBT row is restored, the
third-party fixes (F1, `PfP_umbraScript` and the rest) included, the
`LtM_MaduraQuest` gates and the Kaye +200 gold (F2) removed, and the
Bloodmoon summon visuals blanked as Bloodmoon.esm has them. The plan's
counts were written before these answers; do not trust them, recount.
If a row looks like something translating needs but fits none of the
three exceptions, do not write a keep row: list it in your report for
the orchestrator.

Named items:
- A1_6 (Addhiranirr) infos 19596203352217613160 and 305462521182802563
  set stage 70, which no longer exists. This is a project slip; fix it
  first. Read the quest's journal and the English to pick the right
  stage, and give the record ids as evidence in the commit body.
- 'compasión': keep (journal index 100 exists).
- 'falso encarnado': research the index against the English master and
  the journal before touching it.
- Dialogue order: never reset prev_id/next_id wholesale. Change only the
  order rows, checked with `dialogue/order.py`.
- Stubs: repair the partial DELETED stubs so each lists every vanilla
  reference (OpenMW never erases a cell), and add the missing stubs.

## Voice gate (before any dialogue change)

For every DialogueInfo you would change, work out the text and sound
pairing before and after. If the info has a key in
`voice/provenance.json` on its sound path and its text or its clip
pairing would change (the orc female hellos and the khajiit female
hellos are the known risks), do not apply it: list it in
`scratch/20261019-eval/drift/voice-held.md` for the owner.

## Permissions

- You may edit `src/`, `linkmap/`, scripts, tests, STATUS.md, and
  `scratch/`.
- You may edit the justfile only to add a `cell-stubs` recipe, and
  `scripts/pass6/checks.py#COMMANDS` only to add the new gate(s).
- You never edit DECISIONS.md, TOOLING.md, README.md, ROADMAP.md or
  GUIDELINES.md. Write each entry they need as an unnumbered draft in
  `scratch/20261019-eval/drift/entries/` (one file per entry; a TOOLING
  entry amends 212, it never edits it). The orchestrator numbers and
  appends them.
- Records in spell-nofix.txt or variety-keep.txt: edit only by hand.
- Topic ids only through scripts/rename_topic.py; cell names only
  through scripts/rename_cell.py.

## Commits, in this order

1. A1_6 stage 70.
2. Stub repair and new stubs.
3. Records RESTORE (all buckets).
4. Cells and the path grid.
5. Dialogue fields, then dialogue order (separate commits), then F2.
6. Scripts (F1).
7. The check (plan 4.1, with `esm-drift-keep.tsv` holding only rows
   under the three exceptions) and the stub gate (4.2), with tests.
   They land last so they start at 0.

Each commit: Conventional Commits, a why-body citing DECISIONS 348(3),
no attribution lines, STATUS run row in the same commit (next free A
number). Before each: `sh scripts/pass6/checks.sh` passes,
`python3 linkmap/linkmap.py check` reports 0 problems and learnable 2032
ok, and `just build` succeeds. Never `--no-verify`; commit with a 600000
ms timeout; one commit at a time. Never push. One command per Bash
call, plain `git`, `rg`, and prefix commands with
`env MW_DATA="/Users/dan/Documents/morrowind-goty/Data Files"`.

Stop and report (do not guess) if something would delete data outside
`src/`, or if a restore would change any Spanish text.

## Report

Per commit: hash, what changed, counts per bucket against the plan's.
Then the held voice items, the rows you could not place, and the draft
entries' file names.
