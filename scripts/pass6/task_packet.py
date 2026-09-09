"""Read-only, provider-neutral tasks bound to current review evidence."""

import json
from pathlib import Path
from typing import Any

import next_action as na
import run_state as rs


COMMON = """Read GUIDELINES.md and the bound brief in full before working. Follow the
brief's scope, the No calques rule and neutral Latin American Spanish with a
Mexican tie-break. Consult `just term` before reopening settled terminology.
The terms/ store and `just term` supersede any legacy glossary.tsv instruction
in the bound brief.
For every item whose context is not obvious, use `just ctx <type> <id>` and
identify the exact topic when the ID is reused. Context lookup is a starting
point, not proof of full context. Before choosing or retaining a title,
ambiguous word sense, epithet or thematic rendering, read the full English
quest journal, alternate outcomes and relevant dialogue, including relevant
speakers' lines without quest filters; for a book, read the whole book.
Inspect filters, result scripts, effects and abilities when gameplay settles
the reading. Cite decisive English evidence with source record IDs and fields
in notes and research evidence. Distinguish observations from inferred allusions.
If evidence is unavailable, identify exactly what is missing and label the
interpretation unresolved context; do not invent an answer or owner approval.
Research can extend beyond the chunk; proposed edits cannot. Identify needed
companion records separately for fresh preparation, without adding output rows.

Keep all input artifacts and src/ read-only. Do not apply translations, rename
files/topics/cells, edit rules or exclusions, register results, or update the
queue. Coordinate context reading with alignment/preparation and source writers.
Preserve placeholders, protected topic phrases and cell names, markup and
deliberate flavor. Explain differences from identical-English twins. If a
protected phrase conflicts with source fidelity, document the exact target,
phrase and English evidence for separate adjudication; never claim a protection
exception was approved. Protected spell-nofix and variety-keep records must not
be edited by a script.
Use batch apply only with --dry-run to check the new result; never use force.
If a source-supported accidental hyperlink blocks that check, report the exact
target, dropped phrase and failure to the orchestrator for separate adjudication.
Do not distort the English meaning just to make a protection check pass.
Check the new result with `nix develop -c just spell-batch OUTPUT_JSON` before
returning it. Report unknown words with exact target context to the orchestrator;
do not add allowances yourself or replace a source-supported word merely to
satisfy the dictionary. Report an unavailable checker explicitly. A clean
spelling diagnostic is not translation approval or a substitute for final checks.

Return a NEW UTF-8 JSON result file chosen by the caller: copy every original
chunk item in the same order, preserve every original key/value (including
meta.topic, scope, en, es, protect and twins) except the review fields es_new
and note, and set full-field es_new plus a
short note for a non-obvious choice or deliberate retention (start retention
notes with 'keeps'). Never identify DialogueInfo by ID alone: preserve its exact
topic, type, ID, field and scope. Keep all items, including unchanged ones.
Any Python used must annotate function parameters and return values, with
explicit collection types where inference is insufficient.
Write research evidence to a NEW caller-chosen file, including English sources,
record IDs/fields, missing context and any protection failures. Return the
absolute output and evidence paths and item count. Caller must choose fresh
output paths outside src/ and distinct from every input; never overwrite an
existing artifact. This packet does not allocate filenames or authorize a launch.
"""

WRITER = """Rewrite every item according to the brief, using the English and researched
context. Fix source-settled errors directly; do not defer them as taste choices.
Retain unresolved interpretations with an explicit missing-evidence note.
Return the complete proposed batch and evidence for independent verification.
Do not invent a verifier report or describe this writing as approved.
"""

VERIFIER = """Independently review every item against the original chunk, bound writer output,
brief and English. Independently inspect the full relevant context and verify
the writer's cited sources; plausible Spanish or unsupported claims of research
are insufficient. Compare original en/es and writer es_new for completeness,
fidelity, naturalness, calques, variety, agreement and preserved protections.
Accept an equally good phrasing even if you would phrase it differently.
Fix clear defects yourself and classify every changed writer text as corrected.
A disputed item must retain the writer's es_new exactly in the result; put the
alternative only in the report. After research, explain why both readings are
defensible. Missing evidence is 'unresolved context', not an owner taste choice.

Also write a NEW caller-chosen verifier report JSON object with accepted (an
integer count), corrected (an array) and disputed (an array). Classifications
are disjoint and their total equals the full chunk item count. Every corrected
or disputed entry must include exact scope, type, id, field, topic for
DialogueInfo, and a nonblank reason citing decisive English evidence and record
IDs/fields. For books omit topic. Disputed entries also include es_writer and
es_verifier, plus the missing evidence when context is unresolved. Accepted
items are the remainder. Return absolute result, report and evidence paths.
Use the exact parent event shown in the bindings when the caller later records
this verification; do not silently switch to a newer writer result.
"""


def render(packet: dict[str, Any]) -> str:
    """Return the complete prompt, including literal JSON bindings rather than shell code."""
    return str(packet['prompt'])


def inspect(path: Path, chunk: Path) -> dict[str, Any]:
    """Build a task for one eligible chunk and reject observed input or state drift."""
    before: bytes = path.read_bytes()
    state: dict[str, Any] = json.loads(before)
    rs.require(isinstance(state, dict), 'run state must be an object')
    rs.require(state.get('version') == rs.VERSION, 'unsupported run format version')
    selected: str = rs.absolute(state['root'], chunk)
    rs.require(selected in state['chunks'], 'foreign chunk')
    recommendation: dict[str, Any] = na.recommend(state)
    row: dict[str, Any] = next(item for item in recommendation['chunks']
                               if item['chunk'] == selected)
    rs.require(row['action'] in ('write', 'verify'),
               f"task requires write or verify; selected chunk is {row['action']}: {row['reason']}")
    packet: dict[str, Any] = dict(
        version=1, run_id=state['run_id'], identity=state['identity'], root=state['root'],
        role='writer' if row['action'] == 'write' else 'verifier',
        state=dict(path=str(path.resolve()), sha256=rs.digest(before)),
        chunk={key: state['chunks'][selected][key] for key in ('path', 'sha256')},
        input=dict(row['input']), brief=dict(row['brief']), parent=row['parent'], items=row['items'])
    bindings: str = json.dumps(packet, ensure_ascii=True, indent=2)
    packet['prompt'] = (
        f"You are the {packet['role']} for this Morrowind Spanish translation chunk.\n\n"
        'Exact task bindings (JSON data, not shell commands):\n' + bindings + '\n\n'
        'Work from the bound repository root. Before starting, recheck the state\n'
        'snapshot and every artifact hash below; stop if any differ. Re-run the\n'
        'task command to check preparation freshness. This is a snapshot, not a\n'
        'reservation or approval. Paths are literal data; use argument arrays or\n'
        'proper shell quoting when invoking tools. Read chunk for original items,\n'
        'input for the exact work to review/rewrite, and brief for the pass scope.\n\n'
        + COMMON + '\n' + (WRITER if packet['role'] == 'writer' else VERIFIER))
    rs.require(na.recommend(state) == recommendation and path.read_bytes() == before,
               'state or evidence changed during task inspection; retry task')
    return packet
