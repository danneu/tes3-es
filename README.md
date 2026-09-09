# tes3-es

Morrowind English->Spanish translation plugins, kept unpacked as JSON so the
Spanish text can be edited, diffed, and versioned in git, then rebuilt into
.esp files for play in OpenMW.

Upstream: "Ultimate Pack Traduccion Morrowind" v2.2 (2023-07-28). The
untouched upstream plugins live in `original/`.

## Layout

    original/            upstream .esp files, never edited
    data/                upstream art: Bookart/ (Spanish maps) and Textures/
                         (HD menu and journal buttons); used as an OpenMW data dir.
                         Also Morrowind.ini, the translated INI (see OpenMW setup)
    src/<plugin>/        unpacked JSON, one directory per plugin (edit these)
      NN_<Type>.json       one array per record type, in original order
      NN_Cell.json         Cell records with their PathGrid records interleaved
      NN_Dialogue/         one file per topic or journal: the Dialogue record
        SSSS_<id>.json     followed by its DialogueInfo entries
    out/                 built .esp files (ignored by git)
    tools/bin/tes3conv   esp <-> JSON converter (ignored by git, see `just setup`)
    scripts/split.py     splits a tes3conv JSON dump into src/ and joins it back
    terms/<layer>/      versioned JSON terminology collections and source inputs
    terms/legacy/       frozen migration inputs, not editable terminology
    justfile             the workflow

The `NN_` and `SSSS_` prefixes preserve record order. Do not rename files.
Generated filename labels preserve ASCII letters, digits, `._-`, and Spanish
letters `áéíóúüñÁÉÍÓÚÜÑ`. Labels are normalized to NFC, other character runs
become `_`, and labels are capped at 60 characters. This affects filenames
only; record IDs and text inside JSON retain their original spelling.

Any record may carry a `"_note"` key holding a translator's rationale -- why a
term was chosen, or that a misspelling is deliberate. `just build` strips every
key starting with `_` while joining, so a note never reaches the plugin, and it
is free-form text for people, not something the scripts read. Notes live only in
`src/`, so `just unpack` (which overwrites `src/` from `original/`) drops them.

## Workflow

    just setup       # once: builds tes3conv into tools/ (needs cargo)
    just unpack      # once: original/*.esp -> src/   (overwrites src/!)
    just find "text seen in game"
    # edit the JSON "text"/"name" fields in src/
    just build       # src/ -> out/*.esp, and copies to $OPENMW_DATA if set
    just check       # tes3cmd diff of out/ against a normalized original/

## Consistency tools

`just fetch-references` downloads third-party source for research into
`references/`. Currently it shallow-clones [OpenMW](https://github.com/OpenMW/openmw)
at the upstream `stable` tag into `references/openmw/` (ignored by Git).
Rerun to fetch the current stable tag and move the detached checkout to it;
local edits or untracked files block an update. The command prints the checked-out
commit for citations. Requires Git and network access; it does not build OpenMW.

    just align                # tmp/aligned.tsv: English vs Spanish, one row per field
    just en [<type>] <id>     # English and Spanish text of one record, field by field
    just ctx [<type>] <id>    # all the context for one record: speaker, topic, filters,
                              # journal, neighbours, twins, phrases to keep verbatim
    just glossary-candidates  # English names with more than one Spanish rendering
    just term Outlander       # settled forms, rationale, limitations and decisions
    just term Outlander --json # equivalent machine-readable knowledge
    just term Outlander --layer mod  # explicit resolved terminology layer
    just lint                 # records that disagree with their field's term scope
    just lint --explain       # include supporting decisions and exception reasons
    just lint-fix --dry-run   # rewrite those records' name fields to the glossary form
    nix develop -c just topic-collisions   # dialogue lines that accidentally hyperlink a topic
    just typecheck            # names whose Spanish names another item kind
    just spell                # hunspell es_ES report -> tmp/spell.tsv (needs nix develop)
    just variety              # peninsular usages report -> tmp/variety.tsv
    just replace fixes.tsv    # apply whole-word replacements from a TSV to src/
    just batch-extract tmp/variety.tsv tmp/batches/b.json --chunk 25
                              # a variety report -> JSON batches to translate
    just batch-apply tmp/batches/b.json --dry-run
                              # translated batch -> src/, after the checks pass
    python3 scripts/rename_topic.py "old topic" "new topic" src/*/
    python3 scripts/rename_cell.py "old cell" "new cell" src/*/   # or --map <tsv>
    python3 scripts/sentence_case.py --demonyms src/*/   # names: Title Case -> sentence case
    python3 scripts/demonyms.py src/*/                   # prose: demonyms to lower case

`scripts/pass6/` holds the pass 6 loop helpers: `make_units.sh` re-extracts
a range of plan units (plan frozen in `scratch/20260904-prose-plan.tsv`) and
dedupes cross-unit twins, `apply_run.sh` dry-runs then applies a run's
verified chunks, `checks.sh` runs the pre-commit check set. `STATUS.md` is
the working board that says which units are done and what is queued.

Run the complete check set with preserved evidence:

    just run-checks --out tmp/checks/run32-1
    just run-checks --status tmp/checks/run32-1

With no arguments, `run-checks` creates a timestamped directory under
`tmp/checks/`. Existing destinations are refused. The old
`sh scripts/pass6/checks.sh` entry point forwards to this runner.
Lint, typecheck, build, Nix spellcheck and variety run sequentially, retaining
each command, exit code, full stdout/stderr and parsed metrics in a version 1
`receipt.json` and separate logs. Failed commands do not suppress later checks.
Success requires every command to exit zero, name/rank glossary issues zero,
type mismatches zero, unknown words zero and variety hits zero. Prose glossary
findings stay visible but do not strengthen the existing name-only commit
threshold. Missing or ambiguous summaries fail; lint uses its JSON report.

The receipt fingerprints source JSON, term JSON, checker scripts, root TXT/TSV
rules, Nix configuration, justfile and tes3conv before and after checking.
Changed, added or removed inputs invalidate completion. `--status` is read-only
and exits nonzero for failures, incomplete runs, changed inputs or altered logs.
A receipt describes this checkout's inputs and command results; it does not
pin external English master files, installed dictionaries or tool versions
other than the fingerprinted converter. It does not verify current ESP bytes
or prove review/application approval. Recheck after environment changes.

Concurrent runner invocations are refused through a local lock. Other tools
do not take that lock: continue to avoid concurrent source writes or alignment
commands. Interrupted runs keep partial logs and a non-passing receipt; retry
in a new directory. This runner neither applies translations nor updates
shared review state, allowlists or STATUS.

For application from shared review state:

    just apply-reviewed --state tmp/runs/run32/state.json --out tmp/runs/run32/application1
    # Inspect application1/plan.json: exact targets, decisions and before/after files.
    just apply-reviewed --apply tmp/runs/run32/application1
    just apply-reviewed --status tmp/runs/run32/application1
    just run-checks --out tmp/runs/run32/checks1

Preflight requires a fresh, complete review and validates the whole run
before creating a new application directory. It supports core DialogueInfo
and Book text, preserves topic-aware identity, and updates every agreeing
plugin copy. Missing targets, conflicting copies, protected records, stale
evidence, changed placeholders and dropped protected phrases refuse the run.
Book markup must remain exact. A dropped topic link is allowed only when an
amendment records the exact final text, exact dropped links and rationale;
there is no general force switch. Renames, script changes, non-text fields
and source-restored placeholders remain separate reviewed operations.

The plan saves the review result, source/rule hashes, exact before/after
file snapshots and review-artifact hashes. Application replaces files
atomically and serially, checks readback, and records progress separately.
After interruption, inspect status and repeat `--apply` on the same directory:
files matching the saved result are skipped, originals can still be applied,
and any unexpected version blocks further writes. No automatic rollback
overwrites intervening edits. All writes finish only when the complete source
basis matches the planned transition. Status is read-only; it returns zero
only for an applied, still-matching result. It also reports missing/corrupt
snapshots or changed review evidence. Keep all artifacts for later inspection.

Application and checks share the same runner lock. Other source writers and
alignment commands still require coordination. The application report owns
the intentional source transition; original `run-state status` continues to
report its preparation basis as stale after application. An applied receipt
does not imply checks passed, and a checks receipt does not prove review.
The legacy `apply_run.sh` accepts arbitrary file lists and does not provide
these guarantees; use `apply-reviewed` for new shared-state runs.

After application and checks, generate the completion summary and STATUS draft:

    just complete-run --application tmp/runs/run32/application1 --checks tmp/runs/run32/checks1 --scope "Bloodmoon bm-quest-02..24"
    # Add --json to include the exact evidence hashes.

This read-only command requires matching completed review, fully applied source
snapshots and passing checks over the same source/rule basis. It rechecks all
required logs and their thresholds, and refuses missing or changed evidence.
It uses the saved pre-apply review; intentional source changes do not require
rewriting the original review state. Original verifier counts remain intact;
resolved disputes are reported separately from unresolved decisions.

The STATUS row is a draft: scope is supplied by the caller and the commit is
explicitly pending. New preparations bind exact frozen-unit extraction evidence
through review and application, so completion lists the selected units and
fills their count. Overlapping units share reviewed targets; companions earn
no extra units. Older applications report coverage unavailable and leave units
blank for manual checking. See docs/run-state.md for the coverage contract.
Review warnings are retained. Nothing updates STATUS, the queue,
source files or review state. Redirect output to save a snapshot, and rerun
before using it if evidence or inputs change. This shares the application/check
lock; external English masters, dictionaries and environment versions retain
the check runner's documented limitations. Manual application receipts such
as run 31's original receipt are not accepted by this command.

To preserve a freshly validated completion beyond later source changes:

    just completion-ledger record --application tmp/runs/RUN/application1 --checks tmp/runs/RUN/checks1 --scope "Reviewed selection"
    just completion-ledger status

Recording requires bound unit coverage and saves an immutable JSON record under
progress/pass6/completions/. Commit that record with the reviewed work. Exact
retries preserve it; conflicting requests fail. Status reads historical facts
without requiring the original temporary artifacts, counting overlapping units
once per frozen plan hash. It does not certify current source, import old runs,
update STATUS/the queue or infer commits. See docs/run-state.md for retry and
evidence retention details.

Project the remaining queue and ledger run log with `just progress-report`
(`--json` lists every remaining unit). Use `just progress-report --write` to
refresh only the marked STATUS section. It combines the explicit editorial
baseline in progress/pass6/baseline.json with ledger records, preserving older
manual history. Overlap counts once; optional units follow required units.
Commit columns identify the earliest reachable commit containing the exact
record bytes when HEAD also contains them; otherwise they say pending commit.
Rerun after committing a record to resolve its hash. The command never commits
or updates the old manual run rows. Its checked-in STATUS output is a snapshot
until the next explicit refresh.

For isolated preparation across one or more unit families, use:

    just prepare-run run30 tr-greeting:01:07 tr-journal:01:13

The numeric bounds use the frozen plan's padding. This refreshes alignment,
extracts current source text, and deduplicates target fields across the entire
run. Inspect `tmp/runs/run30/inventory.md`; `workflow-args.json` contains the
exact nonempty chunks and Opus writer setting for `translate-batches.js`.
Source inputs are fingerprinted in `inputs.json`, and raw extractions and logs
remain beside the chunks. Only a successful preparation publishes workflow
arguments. Existing run directories are refused, including failed attempts;
choose a new run name to retry. Preparation does not launch translation work,
apply text, or update STATUS. Review the inventory before launching; prepare
again under a new name if translation inputs change before launch.

To include related records outside the selected units, add an explicit companion
manifest when preparing a new run:

    just prepare-run run34-expanded bm-quest:04:04 --companions tmp/companions.json

The manifest is a nonempty JSON array of exact targets with a reason each:

```json
[
  {"type": "DialogueInfo", "id": "7585277012213828179", "field": "text",
   "topic": "Ristaag", "reason": "Keep the alternate quest invitation identical to its reviewed twin."}
]
```

Only core DialogueInfo.text and Book.text are supported; dialogue requires
an exact topic, books omit it. Preparation extracts current English, Spanish,
speaker, protections and twins from source using the normal batch path.
It refuses duplicate requests, missing/deleted/protected targets and disagreeing
source copies. A target already selected by a unit is counted as a duplicate
and appears only once in the run. Additional targets are chunked separately,
with requests and reasons in companions.json and inventory.md. The manifest
is fingerprinted with the other inputs; changed inputs cannot publish ready
workflow arguments. Keep the manifest inside the repository.

Companions earn no frozen-unit credit. They need the same writing and independent
verification as unit targets. If research finds a companion after preparation,
prepare a new directory with the original ranges plus the manifest, then
initialize new review state. This does not edit or reuse an earlier run's
review approvals, apply text, infer related records or update the queue.

To collect an existing Claude Workflow run without launching or applying it:

    just collect-run --workflow /path/to/workflows/RUN_ID.json \
      --journal /path/to/subagents/workflows/RUN_ID/journal.jsonl \
      --out tmp/runs/run30-results1

The new snapshot directory contains `report.md`, `summary.json`, per-chunk
`results.json`, `corrections.json` and `disputes.json`. The saved workflow's
chunk list determines what is missing; a verified file alone is not a verifier
result. Corrections and disputes retain their chunk and journal line. Repeated
events are counted once, incomplete journal tails are flagged, and malformed
events or results outside the chunk list fail collection. Use a new snapshot
directory after resumption. Reported counts and dry-run outcomes describe the
saved reports; they do not prove the current files are approved or applied.

For project-owned run state shared between Claude and direct agent work:

    just run-state --state tmp/runs/run31/state.json init \
      --prepared tmp/runs/run31 --run-id run31
    just run-state --state tmp/runs/run31/state.json register /path/to/result.json
    just run-state --state tmp/runs/run31/state.json status

Registration records exact content bindings and preserves attempts; status
reports missing work, conflicts, unresolved decisions and stale evidence.
`run-state next [--json]` turns that evidence into a read-only guide: write,
verify an exact writer event, resolve named decisions, blocked, or ready per
chunk. Only an entirely ready run recommends application preflight. It checks
all active output hashes and suppresses work for stale/historical runs. It
never launches agents, selects providers, reserves work or approves application;
existing application/check receipts remain separate. See docs/run-state.md
for the output and exit-code contract.
`run-state task --chunk PATH [--json]` generates a writer or independent
verifier handoff for one explicitly selected eligible chunk. It includes the
original batch, current input, brief and state hashes, exact writer parent,
full-context research instructions and result/report requirements. It prints
instructions only; the orchestrator assigns an agent and new output paths,
then registers the result with `record`. Recheck before dispatching a saved
task; it does not reserve work. See docs/run-state.md for the handoff contract.
For ordinary direct results, `run-state record --role writer|verifier --chunk
PATH --output PATH --origin TEXT --evidence REFERENCE` derives hashes and the
run identity without a handwritten spec. Verifiers additionally require
`--parent WRITER_EVENT_ID --report REPORT_JSON`, naming the actual writer
event reviewed. It refuses stale/historical runs and superseded parents, uses
the existing validator and atomic save, and preserves identical retries.

Before registering new results, and again after any final text or allowance
change before application preflight, run:

    nix develop -c just spell-batch tmp/runs/RUN/verified.json

Pass all proposed batch paths together to check the full selection. The command
prints a JSON diagnostic with unknown words, suggestions, exact target locations
and input/rule hashes. Exit 0 means no unknown words, 1 means unknown words,
and 2 means invalid input, dictionary failure or observed input drift. It checks
complete es_new text using the same tokenization, allowance and record exclusions
as corpus spelling. Only core dialogue/book text batches are supported.
It writes no files and does not validate review membership or authorize applying
the batch. Research legitimate dictionary gaps and record explicit allowances
before preflight; prose corrections still need independent review. Saved reports
are snapshots, with dictionary/environment versions unbound. Final run-checks
remains required over the applied corpus.

`run-state amend-links --parent EVENT --type DialogueInfo --id ID --topic TOPIC
--link LINK --reason TEXT --origin TEXT --evidence REFERENCE --source-settled`
records an exact link decision for unchanged reviewed text. Use
`--owner-authorization TEXT` instead of `--source-settled` when the decision
required owner approval. It checks the complete actual dropped-topic set and
requires a fresh completed review; it does not infer that a link is accidental.
Explicit `register` remains the path for text amendments and superseding attempts.
Claude collection snapshots can also be imported into explicitly historical
runs. Neither registration nor a review-complete report applies translations.
See [the version 1 format and examples](docs/run-state.md) for direct result
specifications, historical import and adjudication records.

`terms/` is the single authority for current terminology. Each stable concept
ID carries English forms and sense, preferred and accepted Spanish, rationale,
rejections, decision references, and an explicit matching policy. Use `just
term` before disputing a settled rendering. Search finds IDs and English or
Spanish forms and returns all relevant senses; `--layer` shows the effective
definition and override ancestry. Missing provenance and unclassified legacy
variants are visible limitations, not invented linguistic rules.

Reservations run lint in reverse: a listed Spanish form requires one of the
reservation's English forms. For example, forastero is reserved for outlander,
outlanders or outland; only Outlander currently triggers the forward rule.
Exceptions belong to a term and specify direction, content scope, record
type, ID, field and DialogueInfo topic, with a reason and accepted/deferred
status. They cannot exempt name or rank fields. Unused exceptions are reported.

The `legacy-v1` matching policy preserves whole-word, case- and accent-folded
matching and escaped-whitespace normalization. Recorded inflections do not
expand enforcement unless listed in the matching forms. Contextual
qualifications are human-only; no context regex or automatic sense selector
is implemented. Overlapping concepts produce explicit non-enforcement instead
of an arbitrary choice or a union of translations. TODO item 2 owns that work.

Edit a concept in `terms/<layer>/collection.json`, keeping its ID stable when
the Spanish changes. Append the supporting history to `DECISIONS.md` in the
same change. Each child collection names one parent; additions need rationale,
and an inherited override needs a full definition, override reason and decision
reference. Omitted lists are never implicitly inherited. Parent and sibling
views are unchanged. Unsupported policies, malformed definitions, duplicate
IDs, missing parents, cycles and invalid active replacements are rejected.
The legacy TSVs are frozen under `terms/legacy/` for migration auditing only;
editing them has no effect on lookup, lint or fixes.
Run `just term-index` after a term change to refresh `terms/decisions.md`;
it links current and historical support without regenerating DECISIONS.md.
Collection `en` and `es` source paths are relative to their collection file.

`just missing-topic-links [--batch FILE...]` prints advisory JSON for English
mentions of paired topics whose exact Spanish topic is absent. With no batch,
it scans current spoken dialogue; batches select exact dialogue targets and
use es_new (books are counted as skipped). It reads existing tmp/aligned.tsv,
English JSON masters and src; run `just align` separately when needed.
The command writes nothing and does not participate in application or checks.
Exit 0 includes findings; exit 2 means invalid, stale or changing input.
Reports include exact target/topic identities, full English and Spanish,
compatible response filters, missing-English skips, unmapped topics and hashes.

The additive pairing_failures field explains each unpaired topic copy:
reason is tied_candidates, below_threshold or no_overlap; signature_count,
best_overlap and minimum_overlap expose the structural threshold. Candidates
list every remaining English topic with positive signature overlap, sorted by
score then name/index, with best marking all top-scoring copies. Snapshot-local
Spanish/English topic indices distinguish duplicate names; they are not stable
record IDs. The candidate pool excludes prior shared-ID/name matches and stays
fixed during structural matching. Ties take precedence over the threshold.
These are structural suggestions, not reviewed correspondences. The existing
unmapped_topics list and JSON version 2 remain unchanged. Translated cell
filters can reduce overlap; normal pairing does not normalize them.

The additive cell_pairing section evaluates exact exterior-cell label
correspondences separately. Agreed names at shared grids retain all source
witnesses; missing, deleted, conflicting or malformed copies and ambiguous
reverse names prevent a correspondence. Interior records (IS_INTERIOR) are
excluded. Accepted and rejected evidence remains inspectable.
Suggestions compare the normal and cell-normalized topic snapshots: candidate,
replacement, lost_pair or unpaired. Each identifies the Spanish copy, established
origins, old/proposed English copy, substituted cell labels, signature counts
and before/after candidate overlaps. Remaining ties retain their failure evidence.
Candidate is a per-copy status; another copy may already provide an origin for
that name. Global competition can affect a copy without its own substitution.
Cell labels in suggestions refer to the correspondence evidence in the same
section. Snapshot indices are not stable IDs. This section changes neither
normal origins nor unmapped_topics and never authorizes application.
Exact labels only: exterior-grid correspondence does not establish equivalent
interior names or cell-prefix reach. Review full context before accepting a pair.

The additive cell_recovery section promotes only candidate names with no normal
origin. Every live Spanish Topic copy must use a witnessed cell substitution
and have a unique normalized signature for each response. Exactly one English
copy, searched across all live Topic copies including already claimed ones,
must provide one unique counterpart per Spanish response; every Spanish copy
must agree on the English name. Partial matches, duplicate signatures, competing
copies and existing-origin replacements remain unresolved. Evidence retains
source paths, topic/INFO record positions, IDs, normalized signatures and
unclaimed English responses. Only Spanish responses feed speaker eligibility;
unclaimed English responses are never imported. Result scripts and prose are
not identity proof in this structural check; review their full context separately.

Recovered names participate in advisory findings. diagnostic_unmapped_topics
reports the remaining diagnostic gap; unmapped_topics and pairing_failures
retain the original matcher's coverage and refusals. cell_recovery.recovered
and .refused expose the separate decision and supporting copies. This does not
change alignment, translation approval, source files or blocking checks. A clean
report still does not prove full coverage.

Context-reviewed ambiguous pairs live in `topic-pairings.json`, loaded by the CLI
by default; `--reviewed-pairs FILE` selects another version-1 document (an empty
entries array disables reviewed choices). Each entry names topic_es/topic_en,
review evidence and reason, plus evidence_sha256. The digest from
`reviewed_pairing.basis` binds all current refused candidate copies, INFO pairs,
cell witnesses and full bytes of their source files, using repository-relative
paths. This deliberately invalidates a choice after any edit to a participating
master or source file, including prose/scripts outside the matched responses.
New candidate/copy membership also changes the digest. Renew it only after
reviewing the changed context, never by blindly copying a stale report's digest.
The review path and reason are human evidence references, not proof of review.

A reviewed choice can select only one complete candidate per live Spanish copy;
it cannot replace an existing origin, resolve incomplete response membership,
import English-only responses or distinguish duplicate copies with the same
English name. reviewed_pairing.accepted/rejected exposes the decision. Stale
or inapplicable choices remain unresolved with reasons; malformed or duplicate
entries fail inspection. The review file is included in the diagnostic's input
hashes and checked for mid-run changes. Accepted choices contribute to findings
and diagnostic_unmapped_topics while normal alignment stays unchanged.

This is a candidate finder, not an engine simulation or proof of lost links.
It reuses topic pairing and approximate speaker compatibility from the collision
checker, refined with named NPC race, class and faction when every Spanish
source copy agrees. Empty faction means known non-membership. Missing attributes,
conflicting copies or any deleted NPC copy leave the affected facts unknown;
no load-order winner is guessed. Either the line or response can name the NPC.
JSON version 2 reports actor_profiles (replacing npc_profiles), including kind:
Npc, Creature or unknown. Actor kind is known only when all source copies
agree and none is deleted. Known creatures need an explicit matching speaker ID on both
the line and response; NPC race/class/faction and sex filters are ignored for
them. Unknown actors retain the earlier approximate filter comparison. Reports
retain suppressed candidates and the profiles used. NPC sex is not inferred;
explicit NPC dialogue sex filters still apply. Quest state,
scripts, rank, cell and disposition are ignored. Deleted records are skipped
per source copy, without resolving load-order overrides. Overlapping topic names are all tested.
Spanish alignment must agree with each inspected source copy; supplied English
alignment freshness is not certified by the report. Read full context before
editing. The run 39 replay and reviewed false positives are documented in
scratch/20260908-missing-topic-links-review.md. No enforcement is enabled.

`nix develop -c just topic-collisions` reports dialogue lines that
accidentally hyperlink a topic: the engine links a topic id wherever it
occurs whole-word, case-insensitively, in a line whose speaker answers that
topic, and a translated id can be an ordinary Spanish word ("Vas", a Dwemer
ruin, is also the verb). Only single-word ids hunspell es_ES knows are
checked, and only lines whose English does not already use the English topic
id, so deliberate links stay quiet. Rows the owner accepts go in
`topic-collisions-ok.tsv` (topic_es, id, note); the report is
`tmp/topic-collisions.tsv`.

`en` reads `tmp/aligned.tsv` and runs `just align` first if it is missing;
type and id are matched case-insensitively, and with the type left out every
record with that id is shown. `ctx` takes the same arguments and is the one
call to make before judging a line: on top of the English and Spanish it
prints the plugin files that hold the record (and their text when the copies
disagree), and for a DialogueInfo the speaker and their race, class, faction
and cell, the Dialogue topic and its type, every filter decoded to a line,
the result script, the whole journal of any quest a filter names, the
previous and next entry of the topic, the entries whose English is identical
(marked `SAME` where the Spanish already matches), and `protect`: the topic
ids and cell names occurring in the Spanish, which a rewrite must keep
verbatim. `--full` prints long book text whole, `--no-twins` skips the
corpus scan (its index is cached in `tmp/`). A DialogueInfo id is unique
only inside its topic -- Bethesda reused a few vanilla INFO ids in two
topics -- so `align` gives such an id one row per topic in a `topic`
column, `en` and `ctx` print both copies headed by their topic, and
`batch-apply` addresses a record by the topic in its item's `meta.topic`,
refusing a reused id that carries none. `align` needs the English
masters; it reads them from `$MW_DATA`, which defaults to the GOG install
path in the justfile. Its table also carries a `match` column: DialogueInfo
entries whose id the Spanish plugins regenerated are matched by topic and
filter signature instead (`scripts/align.py` documents the fallback), and
what stays unmatched is listed in `tmp/aligned.candidates.tsv`, which `ctx`
offers as candidates. `lint-fix` only touches `name`, never prose, and skips a name that would pass
the 31 characters the engine shows, listing it for a hand edit;
only the store's approved replacement rules authorize partial name edits.
Documenting a rejected or retired form alone never authorizes a replacement.
Both protected-record lists are respected, and stale or conflicting source
copies are rejected before writing. Run with `--dry-run` first.

Alignment stages complete UTF-8 output files beside their destinations, then
replaces each path atomically, publishing the candidate sidecar before the main
table. Existing file permissions are preserved. A failed write before publication
leaves the prior files intact; a failed main replacement keeps the prior table.
The two replacements are not a transaction. Candidate rows carry the SHA-256 of
their table; `ctx` parses and hashes one table snapshot and omits mismatched
candidates with a diagnostic. Legacy sidecars remain readable with an unbound
warning. Interrupted or competing publishers may require rerunning alignment to
restore candidate suggestions. Twin caches are atomically replaced and keyed by
the actual context rows, so an older reader cannot poison a newer table's cache.
Source writes and alignment producers still require coordination.

Alignment also records `layer` (the owner of a plugin copy), `scope` (the
terminology scope of that particular field), and `en_sources` / `es_sources`
(JSON lists of absolute source paths). Conflicting Spanish copies remain
separate rows; identical fields share a row listing every source. English
masters retain their explicitly declared load order. Existing `just align`
inputs all belong to `core`, including the expansions and Correccion Quests.

`just align` reads source declarations from the term collections. For a mixed
corpus, run `python3 scripts/align.py <out.tsv> --terms <terms-directory>`.
The standalone `--layers <manifest.json>` interface also remains available;
its declarations must agree with the store used by lint. The manifest declares
`version: 1` and a `layers` list;
each layer has `id`, `parent`, `en` (ordered English JSON files), and `es`
(Spanish plugin directories). Paths are relative to the manifest. Core must
declare `parent: null`; every other layer names one parent. Source ownership
must be unique. A minimal fixture manifest is:

```json
{
  "version": 1,
  "layers": [
    {"id": "core", "parent": null, "en": ["core.json"], "es": ["core-es"]},
    {"id": "mod", "parent": "core", "en": ["mod.json"], "es": ["mod-es"]}
  ]
}
```

Each Spanish field is compared exactly with its resolved parent counterpart,
including topic identity for DialogueInfo. An unchanged field keeps its
parent's scope; a changed or new field takes its owning layer's scope.
Changing another field does not affect this choice. Conflicting parent
values are errors. Alignment resolves all layers before replacing its output
and never edits source files. `en` and `ctx` display field provenance; term
lint and fixes resolve each field's scope. Other legacy checkers and batch
tools remain core-only until a separate mod-workflow extension. Core batch items still
update every plugin copy of their selected topic, retaining disagreements in
extraction metadata. Name fixes require exact source paths and reject
conflicting names before writing. Run the behavioral fixtures with
`python3 -m unittest discover -s tests -v`.

`sentence_case.py` and `demonyms.py` are the two halves of the casing pass
(ROADMAP pass 4): the first rewrites `name`, `rank_names` and, with `--terms
terms`, current Spanish forms in the store,
the second the running text. Both read
`scratch/20260904-proper-nouns.tsv` (words and phrases that keep their capital)
and are dry-run by default, printing a before/after TSV; add `--apply` to write.
The casing path validates all term definitions before writing; matching forms
and active replacement targets change together, while notes, rejections and
history stay intact. `GUIDELINES.md` holds the style conventions.
`spell-allow.txt` lists words the
spellchecker accepts and `spell-nofix.txt` records with deliberate
misspellings that no scripted pass may edit; both carry a reason per line.
`variety` flags peninsular Spanish for the neutral Latin American pass:
the vosotros rules live in `scripts/variety.py`, the word list in
`variety-lexicon.tsv` (pattern, note, replacement), and `variety-keep.txt`
names the records that deliberately keep the archaic vosotros register.
It only reports; nothing is rewritten. `batch-extract` turns that report into
the JSON batches the variety migration is translated in -- one object per
flagged field, with the English, the current Spanish, the flags and the
speaker or book it belongs to, plus `protect` (the topic ids and cell names
the rewrite must keep verbatim, the same list `ctx` prints) and `twins` (the
other entries with identical English and their current Spanish) -- and
`batch-apply` writes the translated
batch back into every plugin copy of each record, refusing the whole batch
if an item drops a `%Placeholder`, a book tag, a topic link, or still reads
peninsular (`scripts/batch.py` documents the checks). `.claude/workflows/translate-batches.js` is the reviewed-batch loop the
prose passes run on: each chunk file goes to a Sonnet writer, which rewrites
the flagged lines against a brief (`scratch/*-brief.md`) and runs the batch
dry-run; then to an Opus verifier, which corrects clear defects, keeps the
writer's version where two readings are defensible and reports those as
disputes, and makes the dry-run pass. The owner decides the disputes, then
`batch-apply` writes each verified chunk, `spell` and `build` run, and the
batch is committed. The pilot (30 lines) went 25 accepted, 2 corrected, 3
disputed, which is why the cheap model writes and the strong one reviews
(DECISIONS 40). Nothing inside the workflow writes `src/`. Run it with
`args: {chunks: [...], brief: "scratch/20260904-variety-brief.md", what:
"dialogue lines"}`. `ROADMAP.md` lists the work passes
in order, with checkboxes. `DECISIONS.md` is the append-only log of choices
made along the way (why a term or rule was settled, and when).

## OpenMW setup

openmw.cfg (on macOS `~/Library/Preferences/openmw/openmw.cfg`) points at
this repo directly, after the game's own data directory:

    data="/Users/dan/Code/tes3-es/data"
    data="/Users/dan/Code/tes3-es/out"
    content=Espanol - Morrowind.esp
    content=Espanol - Tribunal.esp
    content=Espanol - Bloodmoon.esp
    content=Espanol - Correccion Quests.esp

So `just build` is all that is needed; restart OpenMW or reload the save to
pick up the new plugins. `OPENMW_DATA` is only for copying `out/` somewhere
else instead.

The character-creation questions live in Morrowind.ini, not in a plugin.
They were imported once with `openmw-iniimporter` from `data/Morrowind.ini`,
and only the changed `fallback=` lines were carried into openmw.cfg. Rerun
that if the config is reset, or edit the `fallback=` lines directly.

## Dependencies

- tes3conv (Greatness7/tes3conv), built by `just setup`. Does the esp<->JSON
  conversion. Handles the Windows-1252 encoding of the plugins, so JSON is UTF-8.
- tes3cmd, expected at `../tes3cmd/tes3cmd` (sibling checkout). Used only by
  `just check` and for ad hoc inspection, e.g.
  `../tes3cmd/tes3cmd dump --match "phrase" out/Espanol\ -\ Morrowind.esp`.
- python3, just, jq, and hunspell with the es_ES dictionary. `nix develop`
  provides all of them (flake.nix); hunspell is only needed by `just spell`.

## What tes3conv normalizes

The build is not byte-identical to `original/`. tes3conv rewrites plugins in
a canonical form, and after one round trip the output is a fixed point. The
changes are cosmetic to the game engine:

- empty subrecords are dropped (e.g. an empty FNAM display name)
- strings gain or lose a trailing NUL
- junk bytes in DELE markers and AIDT padding become zero
- `object_count: 1` (the default) is not written
- the cell reference counter NAM0 is recomputed
- a record carrying a DELE subrecord also gets the Deleted header flag
- already-deleted dialogue entries gain an empty DATA block

`just check` compares against a round-tripped original so that an unedited
tree reports no differences.
