export const meta = {
  name: 'translate-batches',
  description: 'Fan out batch files to writers (the model args.writer names), then Opus verifiers that correct, log disputes and dry-run the batch checks',
  whenToUse: 'Any reviewed-batch pass (variety, prose): args = {chunks: [batch json paths], brief: path to the rewrite brief, what: "dialogue lines", writer: "sonnet" | "opus" (opus for every prose-pass batch, DEC-0051; sonnet only for flag-driven passes), layer: the layer the batches edit (default the root layer), prewritten: true when a script already wrote each chunk\'s .out.json, so only the verifiers run}',
  phases: [
    { title: 'Rewrite', detail: 'The args.writer model rewrites each chunk per the brief' },
    { title: 'Verify', detail: 'Opus reviews, corrects, runs the apply dry-run', model: 'opus' },
  ],
}

// Loop: `just run prepare` (or `just batch-extract`) -> this workflow -> owner
// decides the disputes -> `just run finish --apply` (batch-apply per verified
// chunk, then the verifiers' player-sex verdicts into the verdict table) ->
// `just check` -> commit. Nothing here writes a layer's plugins or tables.
// The verdicts follow the rules file the sweep workflow reads too.
const ROOT = '/Users/dan/Code/tes3-es'
const CHUNKS = args.chunks
const BRIEF = args.brief
const WHAT = args.what || 'lines'
const WRITER = args.writer || 'sonnet'   // 'opus' for books and long text
const LAYER = args.layer || ''           // empty: the root layer
// A script already wrote each chunk's .out.json (e.g. Spanish a mod layer
// owns): no writer runs, and the verifiers judge the script's drafts.
const PREWRITTEN = !!args.prewritten
// The one rule set for judging player sex; sweep-player-sex.js cites it too.
const VERDICT_RULES = 'docs/briefs/player-sex-verdict.md'

const WRITE_SCHEMA = {
  type: 'object',
  properties: { out: { type: 'string' }, count: { type: 'integer' }, notes: { type: 'array', items: { type: 'string' } } },
  required: ['out', 'count'],
}
const VERIFY_SCHEMA = {
  type: 'object',
  properties: {
    verified: { type: 'string' },
    accepted: { type: 'integer' },
    corrected: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, reason: { type: 'string' } }, required: ['id', 'reason'] } },
    disputed: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, es_writer: { type: 'string' }, es_verifier: { type: 'string' }, reason: { type: 'string' } }, required: ['id', 'es_writer', 'es_verifier', 'reason'] } },
    player_sex_twin: { type: 'integer' },
    dryrun_ok: { type: 'boolean' },
    dryrun_tail: { type: 'string' },
  },
  required: ['verified', 'accepted', 'corrected', 'disputed', 'dryrun_ok'],
}

const results = await pipeline(
  CHUNKS,
  (chunk, _item, i) => PREWRITTEN
    ? { out: chunk.replace('.json', '.out.json'), count: null, notes: [] }
    : agent(`You are rewriting Morrowind Spanish ${WHAT}. Working directory: ${ROOT}. Never call the advisor tool; only the orchestrator may.

1. Read the guidelines, the file "python3 -m tools.layout doc guidelines" names when run from ${ROOT} (the standing rules of the translation: no calques, variety, names, text) and then ${ROOT}/${BRIEF} in full (the specification for this pass). Follow both; the brief says what to change, the guidelines say what every line must respect. The "No calques" rule is top level: a fix may restructure the clause, the sentence or the whole question it sits in. The brief defines the scope of this pass: when it flags usages, change those; when it says every sentence of the item is yours, an item returned unchanged is an item not done.
2. Read ${ROOT}/${chunk}: a JSON list of items with type, id, field, en, es, flags, protect, twins, meta, context on every DialogueInfo item, and for a dialogue line (Topic, Greeting, Persuasion) links. "context" is what "just ctx" shows beyond those fields: the speaker line (with sex, rank, disposition or journal index), the readable filters, the audience (who hears a spoken line in each shipped build: a mod or the errata can flip a SameSex or PcSex filter on the same text; where it says the builds differ, the Spanish must name neither sex, whatever the filters say), the result script, the names of the journals the filters name, the previous and next line of the topic (cut short), and the candidate English lines when en is empty. A mod layer's item has a smaller context: source (the mod's record, with its speaker and filters) and, on a spoken line, audience. Each named journal, every entry with its English and Spanish, is in ${ROOT}/${chunk.replace('.json', '.journals.json')} (written only when an item names one). A Book item has no context: its whole text is already in en and es. "protect" is the computed list of phrases that must survive verbatim: Cell names, plus topic ids on items without "links"; "twins" holds other entries whose English is identical, with their current Spanish. "links" is the line's declared hyperlinks (the layer's links.tsv) and governs topics wherever it is present, over any older wording in the brief about topic ids in protect: every "links.link" topic must still link in es_new with any wording (the engine matches the id at the start of a word, so "sanadora" links "sanador"); a "links.accident" may disappear freely; a new link the engine would make through a word not in "links.accident" must be reworded away or declared in the item's "links_new", never added silently. The file 20261016-links-brief-paragraph.md in the briefs folder ("python3 -m tools.layout doc briefs" names it, run from ${ROOT}) has the details.
3. For every item, produce es_new: the full field text rewritten to the brief. Change what the brief puts in scope (every flagged usage in a flag-driven pass; every sentence in a prose pass), and nothing the brief puts out of scope. Read the English (en) when present. When en is empty, when a pronoun's referent is unclear, or when a word could mean two things, read the item's context and its journals first; do not run "just ctx" for what they already hold. Run "just ctx DialogueInfo <id>${LAYER ? ' --layer ' + LAYER : ''}" from ${ROOT} only for what the bundle leaves out: a neighbour's full text, a record outside this batch, or the twins' layer and scope. An item with no context (a batch extracted before TOOL-0327, or with --no-context): run "just ctx" for it as before. Work from the Spanish alone only when that still leaves the meaning open. Keep placeholders (%PCName etc.), every phrase in protect, markup and deliberate flavor exactly as they are, and stay consistent with twins unless you say why in the note. Add a short note only when the choice was non-obvious or something deliberately stays (then start the note with "keeps"). A note that starts with "tooling:" names an error a check could have caught but did not (a wrong id, a bad link, a gate that passed a broken line); write one whenever you meet such an error. The note is for this run only and is never stored. "record_note" on an item is the line's stored note and "term_reasons" the reasons of the terms its English matches: read both before changing the line. "repin" on an item is a re-pin's evidence (tools/mods/repin.py): the outgoing English and Spanish of a changed string (en_old, es_old), and the records the string may have moved from (moved_from); reuse a move's Spanish only when it is "unique" and its outgoing record's context shows the same speaker or object saying it. Return "rationale" to store a note on the record: only for a departure from the literal, a choice between senses, an owner call or an accepted weakness, at most 300 characters, the record's own evidence, never a restated rule, term reason or keep reason. When the item has a record_note and you change the line, "rationale" is required: the note kept or rewritten, or "" to drop it; apply refuses the item otherwise.
Before choosing or retaining a title, ambiguous sense or thematic rendering, follow GUIDELINES "Context before interpretation". Read the complete relevant quest journal and dialogue (including relevant speaker lines without quest filters), or the whole book; consult "just term" and inspect gameplay records when they distinguish the readings. The batch's context and "just ctx" neighbours alone are not full context. In the note, identify decisive English evidence and record IDs/fields. If required evidence is unavailable, state what is missing and leave the interpretation unresolved; do not guess from the title alone. Research can leave the batch; edits cannot.
4. Write ${ROOT}/${chunk.replace('.json', '.out.json')} as a JSON list of {"type","id","field","es_new","note"} (plus "rationale" where step 3 calls for one) with one entry per input item, same order, valid JSON (write it with python3 rather than a heredoc if quoting is a concern). Add "links_new" to an entry only when it declares a new link, a note on a link the line keeps, or an en-* row (an English link the Spanish does not carry; the brief says when), and copy the input's "unprotect" and "meta" into the entry when the input has them (meta.topic tells apply which line a reused INFO id means); apply reads all three from your file.
5. Run from ${ROOT}, inside the project's shell: nix develop -c just batch-apply-dry "${LAYER}" ${chunk.replace('.json', '.out.json')}   (a python3 outside it is older and fails on the tools). It only checks and prints diffs; it does not write. If it reports failures, fix your output and rerun, up to 3 times. Never run apply without --dry-run. Never edit the plugins.

Return: out (the file path), count (items written), notes (each non-empty note as "id: note").`, { label: `rewrite:${i}`, phase: 'Rewrite', model: WRITER, effort: WRITER === 'opus' ? 'high' : 'medium', schema: WRITE_SCHEMA }),
  (w, chunk, i) => agent(`You are the reviewer for a batch of Morrowind Spanish ${WHAT} rewritten by another model. Working directory: ${ROOT}. Never call the advisor tool; only the orchestrator may. Be strict about naturalness for a Mexican reader, about fidelity to the English, and about calques; be skeptical of the writer.

1. Read the guidelines, the file "python3 -m tools.layout doc guidelines" names when run from ${ROOT} (the standing rules), and then ${ROOT}/${BRIEF} in full (the specification both of you follow). The "No calques" rule is top level: an English passive, word order, possessive or literal idiom left standing in an edited clause is a defect, not a taste.
2. Read the input ${ROOT}/${chunk} (items with en, es, flags, protect, twins, meta, context on a DialogueInfo item, and links on a dialogue line; context is what "just ctx" shows beyond those fields -- speaker, filters, audience (who hears a spoken line in each shipped build; where the builds differ, the Spanish must name neither sex), script, the names of the journals the filters name, neighbours, candidates; a mod layer's item has only source (the mod's record, with its speaker and filters) and, on a spoken line, audience -- and each named journal is in full in ${ROOT}/${chunk.replace('.json', '.journals.json')}; protect is the list of phrases that must survive verbatim, twins the entries with identical English and their current Spanish; links is the line's declared hyperlinks: every links.link topic must still link with any wording, an accident may vanish, a new link must be declared in the entry's "links_new", see 20261016-links-brief-paragraph.md in the briefs folder "python3 -m tools.layout doc briefs" names) and the writer's output ${ROOT}/${w.out} (es_new per item; ${PREWRITTEN ? 'a script wrote it, so the brief says where its drafts come from' : `the writer reported ${w.count} items`}${w.notes && w.notes.length ? ', notes: ' + JSON.stringify(w.notes) : ''}).
3. For every item, compare en, es and es_new. Classify:
   - accepted: es_new is correct, natural, complete (everything the brief puts in scope handled: every flag in a flag-driven pass, every sentence in a prose pass), calque-free in every edited clause, and nothing the brief puts out of scope changed.
   - corrected: es_new has a clear defect (a flag or an in-scope sentence left as it was, an unnatural or Spain-flavored choice, a calque in an edited clause, a meaning drift from the English, a lost placeholder, a dropped protect phrase, a lost links.link topic, an undeclared new link or a links_new row that is not a real link of es_new, lost markup, an out-of-scope change, an accent or agreement error). Write the correct es_new yourself and record a one-line reason.
   - disputed: two readings are both defensible and the choice is a matter of taste or of a project rule the brief does not settle. Keep the writer's version in the file, record both versions and why it is a judgment call.
   If the writer's version is fine but you would have phrased it differently, that is accepted, not corrected.
   A "rationale" is the note stored on the record. Remove one that only restates a rule, a term reason or a keep reason, or says what the English already shows, and fix one that misstates the evidence (a correction); keep "rationale" on an item whose changed line has a record_note, since apply refuses it otherwise.
   A note or reason that starts with "tooling:" names an error a check could have caught but did not (a wrong id, a bad link, a gate that passed a broken line); keep the writer's, and write one whenever you meet such an error.
   On any item where the English is missing, a referent is ambiguous, or the writer's reading of the situation looks wrong, read the item's context and its journals: the speaker, filters, the journal of the quest the filters name and the neighbours settle most of those calls, and the twins are in the item. Run "just ctx DialogueInfo <id>${LAYER ? ' --layer ' + LAYER : ''}" from ${ROOT} only for what the bundle leaves out: a neighbour's full text, a record outside this batch, or the twins' layer and scope. An item with no context (a batch extracted before TOOL-0327, or with --no-context): run "just ctx" for it as before.
Before accepting, correcting or disputing a title or context-dependent reading, independently check the evidence required by GUIDELINES "Context before interpretation", including the full relevant quest dialogue/journal or book. Verify the writer's sources, not just the plausibility of the proposed Spanish. A dispute reason must identify the decisive English evidence, record IDs/fields and why both readings remain defensible after that check. When evidence is unavailable, explicitly label the reason "unresolved context" and identify what is missing instead of presenting a taste-based recommendation.
4. Player sex. Read ${ROOT}/${VERDICT_RULES} in full: the rules the player-sex sweep judges by. Once your corrections are final, judge every DialogueInfo item whose meta.dialogue_type is Topic, Greeting, Persuasion or Voice, except a female twin (an item with "pair", or an id ending in "F" whose context filters test PcSex) and a line already split by player sex (a PcSex filter in its context). Judge the whole line as your file leaves it: its es_new, and the Choice labels of its result script (es_new of its script_text item when the batch holds one, else the script in its context). Judge every such item, changed or not, a disputed one on the version your file keeps. Judge who hears the line by its context audience, not its filters alone: where it says the builds differ, a word naming or gendering the player is a defect to correct by naming neither sex, never by swapping in the other sex's word. Give the entry a "player_sex" object: {"verdict": "none"} when nothing in the line genders the player, or {"verdict": "twin", "words": "...", "shape": "...", "why": "..."} as the rules file describes. When the batch holds two items of one line (its text and its script_text), give both the same verdict. A twin verdict changes nothing in es_new: never write a female form into a line no PcSex filter splits; the verdict makes the line a candidate of a later player-sex run. "just run finish" writes these verdicts into the verdict table after apply.
5. Write ${ROOT}/${chunk.replace('.json', '.verified.json')}: same shape as the writer's file (keeping each entry's "links_new", "unprotect", "meta" and "rationale"), one entry per input item, with your corrections applied and the "player_sex" objects of step 4.
6. Run from ${ROOT}, inside the project's shell: nix develop -c just batch-apply-dry "${LAYER}" ${chunk.replace('.json', '.verified.json')}   (a python3 outside it is older and fails on the tools). and make it pass (exit 0). Fix your file and rerun if it reports failures, up to 3 times. Never run apply without --dry-run. Never edit the plugins.

Return: verified (the file path), accepted (count), corrected (list of {id, reason}), disputed (list of {id, es_writer, es_verifier, reason}; es_writer is the full text your file keeps), player_sex_twin (how many twin verdicts you gave), dryrun_ok, dryrun_tail (last 3 lines of the dry-run output).`, { label: `verify:${i}`, phase: 'Verify', model: 'opus', effort: 'high', schema: VERIFY_SCHEMA }),
)

const out = results.filter(Boolean)
const failed = results.map((r, i) => (r ? null : CHUNKS[i])).filter(Boolean)
const totals = { chunks: out.length, failed_chunks: failed, accepted: 0, corrected: 0, disputed: 0, player_sex_twin: 0, dryrun_failed: [] }
for (const r of out) {
  totals.accepted += r.accepted; totals.corrected += r.corrected.length; totals.disputed += r.disputed.length
  totals.player_sex_twin += r.player_sex_twin || 0
  if (!r.dryrun_ok) totals.dryrun_failed.push(r.verified)
}
log(`${totals.accepted} accepted, ${totals.corrected} corrected, ${totals.disputed} disputed, ${totals.player_sex_twin} player-sex twin verdicts across ${totals.chunks} chunks; ${failed.length} chunks failed`)
return { totals, corrected: out.flatMap(r => r.corrected), disputed: out.flatMap(r => r.disputed) }
