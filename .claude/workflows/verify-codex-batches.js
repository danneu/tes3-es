export const meta = {
  name: 'verify-codex-batches',
  description: 'Opus verifiers only: review .out.json files already written by the Codex CLI (scripts/pass6/codex_write.sh), correct, log disputes, dry-run',
  whenToUse: 'Opt-in token saver, not the default: after `sh scripts/pass6/codex_write.sh <brief> "<what>" <chunks...>` has written tmp/batches/*.out.json, run this with args = {chunks: [batch json paths], brief: path to the brief, what: "dialogue lines"}. Same verify stage and result shape as translate-batches; the writer stage is skipped.',
  phases: [
    { title: 'Verify', detail: 'Opus reviews the Codex output, corrects, runs the apply dry-run', model: 'opus' },
  ],
}

// Sibling of translate-batches.js: identical verify stage, no writer stage.
// Keep the verifier prompt in sync with translate-batches.js by hand.
// Nothing here writes src/.
const ROOT = '/Users/dan/Code/tes3-es'
const CHUNKS = args.chunks
const BRIEF = args.brief
const WHAT = args.what || 'lines'

const VERIFY_SCHEMA = {
  type: 'object',
  properties: {
    verified: { type: 'string' },
    accepted: { type: 'integer' },
    corrected: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, reason: { type: 'string' } }, required: ['id', 'reason'] } },
    disputed: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, es_writer: { type: 'string' }, es_verifier: { type: 'string' }, reason: { type: 'string' } }, required: ['id', 'es_writer', 'es_verifier', 'reason'] } },
    dryrun_ok: { type: 'boolean' },
    dryrun_tail: { type: 'string' },
  },
  required: ['verified', 'accepted', 'corrected', 'disputed', 'dryrun_ok'],
}

const results = await pipeline(
  CHUNKS,
  (chunk, _item, i) => agent(`You are the reviewer for a batch of Morrowind Spanish ${WHAT} rewritten by another model. Working directory: ${ROOT}. Be strict about naturalness for a Mexican reader, about fidelity to the English, and about calques; be skeptical of the writer.

1. Read ${ROOT}/GUIDELINES.md (the standing rules) and then ${ROOT}/${BRIEF} in full (the specification both of you follow). The "No calques" rule is top level: an English passive, word order, possessive or literal idiom left standing in an edited clause is a defect, not a taste.
2. Read the input ${ROOT}/${chunk} (items with en, es, flags, protect, twins, meta; protect is the list of topic ids and cell names that must survive verbatim, twins the entries with identical English and their current Spanish) and the writer's output ${ROOT}/${chunk.replace('.json', '.out.json')} (es_new per item, written by Codex; its notes, if any, are in ${ROOT}/${chunk.replace('.json', '.codex.json')}).
3. For every item, compare en, es and es_new. Classify:
   - accepted: es_new is correct, natural, complete (everything the brief puts in scope handled: every flag in a flag-driven pass, every sentence in a prose pass), calque-free in every edited clause, and nothing the brief puts out of scope changed.
   - corrected: es_new has a clear defect (a flag or an in-scope sentence left as it was, an unnatural or Spain-flavored choice, a calque in an edited clause, a meaning drift from the English, a lost placeholder, a dropped protect phrase, lost markup, an out-of-scope change, an accent or agreement error). Write the correct es_new yourself and record a one-line reason.
   - disputed: two readings are both defensible and the choice is a matter of taste or of a project rule the brief does not settle. Keep the writer's version in the file, record both versions and why it is a judgment call.
   If the writer's version is fine but you would have phrased it differently, that is accepted, not corrected.
   Run "just ctx DialogueInfo <id>" from ${ROOT} on any item where the English is missing, a referent is ambiguous, or the writer's reading of the situation looks wrong: it prints the speaker, topic, filters, the journal of the quest the filters name, the neighbours and the twins, which is what settles most of those calls.
4. Write ${ROOT}/${chunk.replace('.json', '.verified.json')}: same shape as the writer's file, one entry per input item, with your corrections applied.
5. Run from ${ROOT}: python3 scripts/batch.py apply ${chunk.replace('.json', '.verified.json')} src/*/ --dry-run   and make it pass (exit 0). Fix your file and rerun if it reports failures, up to 3 times. Never run apply without --dry-run. Never edit src/.

Return: verified (the file path), accepted (count), corrected (list of {id, reason}), disputed (list of {id, es_writer, es_verifier, reason}), dryrun_ok, dryrun_tail (last 3 lines of the dry-run output).`, { label: `verify:${i}`, phase: 'Verify', model: 'opus', effort: 'high', schema: VERIFY_SCHEMA }),
)

const out = results.filter(Boolean)
const failed = results.map((r, i) => (r ? null : CHUNKS[i])).filter(Boolean)
const totals = { chunks: out.length, failed_chunks: failed, accepted: 0, corrected: 0, disputed: 0, dryrun_failed: [] }
for (const r of out) {
  totals.accepted += r.accepted; totals.corrected += r.corrected.length; totals.disputed += r.disputed.length
  if (!r.dryrun_ok) totals.dryrun_failed.push(r.verified)
}
log(`${totals.accepted} accepted, ${totals.corrected} corrected, ${totals.disputed} disputed across ${totals.chunks} chunks; ${failed.length} chunks failed`)
return { totals, corrected: out.flatMap(r => r.corrected), disputed: out.flatMap(r => r.disputed) }
