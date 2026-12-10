export const meta = {
  name: 'sweep-player-sex',
  description: 'Read every spoken line with no current player-sex verdict, verify each finding, and import the verdicts into player-sex-reviewed.tsv',
  whenToUse: 'After edits leave lines unreviewed (`just check` fails player-sex-scan and its log names them) or to sweep for misses. args = {name: sweep name, e.g. "sweep-2" (output in tmp/sweeps/<name>/), layer: "core" (default), import: true (default) to write the verdicts into the table; nothing is committed}',
  phases: [
    { title: 'Slice', detail: 'write the unreviewed lines into slices' },
    { title: 'Find', detail: 'one reader per slice lists the lines that gender the player' },
    { title: 'Verify', detail: 'a skeptic per slice tries to refute each finding' },
    { title: 'Import', detail: 'twin and none rows into the verdict table' },
  ],
}

// Loop (TOOL-0424): the scan's --unreviewed-out lists the lines with no
// verdict or a stale hash -> readers -> refuters -> import. A twin verdict
// becomes a scan candidate for the next run; a none verdict is skipped until
// the line's text or Choice labels change. Nothing here commits.
const ROOT = '/Users/dan/Code/tes3-es'
const NAME = args.name
const LAYER = args.layer || 'core'
const IMPORT = args.import !== false
const DIR = `tmp/sweeps/${NAME}`
if (!NAME) throw new Error('args.name is required')
// The one rule set for judging a line; translate-batches.js cites it too.
const VERDICT_RULES = 'docs/briefs/player-sex-verdict.md'

const ENV = `Run the repo's Python inside the dev shell: \`MW_DATA="/Users/dan/Games/morrowind/Data Files" nix develop -c python3 -m ...\`. Never read, print or source .envrc (it holds a secret), and never run direnv.`

const RULES = `Repo: ${ROOT} (Morrowind EN->ES). Read only: never edit tracked files and never commit; write only under ${DIR}/. One command per Bash call; use rg. Never call the advisor tool; only the orchestrator may. ${ENV}
The player-sex split gives a female twin to every dialogue line whose Spanish genders the player. Read ${ROOT}/${VERDICT_RULES} in full first: what genders the player and what does not, and the verdict's words, shape and why. The batch workflow's verifiers judge by the same file.`

phase('Slice')
const sliced = await agent(`${RULES}

Run \`python3 -m tools.checks.player_sex_scan --layer ${LAYER} --out ${DIR}/scan.tsv --report ${DIR}/scan.report.tsv --unreviewed-out ${DIR}/unreviewed.jsonl\` (check the script's --help for the exact flags). Split ${DIR}/unreviewed.jsonl into slices of at most 450 lines, keeping each topic whole where it fits, as ${DIR}/slice-NNN.jsonl (same line format, nothing dropped). Return the slice paths and the line count.`, {
  phase: 'Slice', label: 'slice',
  schema: { type: 'object', properties: { slices: { type: 'array', items: { type: 'string' } }, lines: { type: 'number' }, notes: { type: 'string' } }, required: ['slices', 'lines'] },
})
if (!sliced) throw new Error('slicing failed')
if (!sliced.slices.length) return { lines: 0, note: 'nothing unreviewed' }
log(`${sliced.lines} unreviewed lines in ${sliced.slices.length} slices`)

const FINDING = {
  type: 'object',
  properties: {
    id: { type: 'string' }, plugin: { type: 'string' }, topic: { type: 'string' },
    words: { type: 'string', description: 'the Spanish words that gender the player' },
    shape: { type: 'string', description: 'short grammatical label, e.g. "address noun", "predicate adj", "third person"' },
    why: { type: 'string' },
  },
  required: ['id', 'topic', 'words', 'shape', 'why'],
}
const FINDINGS = { type: 'object', properties: { findings: { type: 'array', items: FINDING } }, required: ['findings'] }
const VERDICTS = {
  type: 'object',
  properties: { verdicts: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, real: { type: 'boolean' }, reason: { type: 'string' } }, required: ['id', 'real', 'reason'] } } },
  required: ['verdicts'],
}

const results = await pipeline(
  sliced.slices,
  (path, _p, i) => agent(`${RULES}

Read every line of ${path} (JSON Lines). List each line whose Spanish (text or Choice labels) genders the player in a way the rules above say must agree with a female player. Read the English to judge who is meant; run \`just ctx DialogueInfo <id>\` only when the speaker or addressee is genuinely unclear. Be thorough: a missed line stays wrong for every female player.`, { phase: 'Find', label: `find:${i}`, schema: FINDINGS }),
  (found, path, i) => {
    if (!found || !found.findings.length) return { path, confirmed: [], refuted: [] }
    return agent(`${RULES}

A reader flagged these lines of ${path} as gendering the player. Try to REFUTE each: is it really said to or about the player? Does the Spanish word really change for a woman? Use \`just ctx DialogueInfo <id>\` where in doubt. real=true only if it survives.

${JSON.stringify(found.findings, null, 1)}`, { phase: 'Verify', label: `verify:${i}`, schema: VERDICTS })
      .then(v => {
        const real = new Set((v ? v.verdicts : []).filter(x => x.real).map(x => x.id))
        return {
          path,
          confirmed: found.findings.filter(f => real.has(f.id)),
          refuted: found.findings.filter(f => !real.has(f.id)).map(f => f.id),
        }
      })
  },
)

const done = results.filter(Boolean)
const failed = sliced.slices.filter(p => !done.some(r => r.path === p))
const confirmed = done.flatMap(r => r.confirmed)
const refuted = done.flatMap(r => r.refuted)
if (failed.length) log(`slices with no result, left unreviewed: ${failed.join(', ')}`)

let imported = null
if (IMPORT) {
  phase('Import')
  imported = await agent(`Repo: ${ROOT}. Never call the advisor tool. ${ENV} Write this JSON list to ${DIR}/twins.json exactly as given, then import the sweep: \`python3 -m tools.checks.player_sex_review import --slices '<the slice paths below, as one glob or listed>' --twins ${DIR}/twins.json --source ${NAME} --layer ${LAYER}\` (check --help for the exact flags). Import ONLY these slices, which have a result: ${done.map(r => r.path).join(' ')}. Do not commit. Return the command's printed counts.

${JSON.stringify(confirmed, null, 1)}`, {
    phase: 'Import', label: 'import',
    schema: { type: 'object', properties: { twins: { type: 'number' }, nones: { type: 'number' }, output: { type: 'string' } }, required: ['twins', 'nones', 'output'] },
  })
}

const shapes = {}
for (const f of confirmed) shapes[f.shape] = (shapes[f.shape] || 0) + 1
// A mod layer splits a confirmed line by a `split` row of its overrides.tsv
// (tools/mods/overrides.py `rows --change split`), not by `player_sex split`.
const next = LAYER === 'core' ? undefined
  : `confirmed lines become candidates of \`python3 -m tools.checks.player_sex_scan --layer ${LAYER}\`; split them with \`python3 -m tools.mods.overrides rows --layer ${LAYER} --change split --note '<DEV id>: ...' --write <ids>\`, rebuild, and write the twins' Spanish (\`python3 -m tools.mods.strings list --layer ${LAYER}\`, reason new)`
return { next, lines: sliced.lines, slices: sliced.slices.length, failed, confirmed: confirmed.length, refuted: refuted.length, shapes, imported, twins: confirmed }
