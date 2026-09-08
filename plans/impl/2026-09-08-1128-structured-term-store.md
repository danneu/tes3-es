# Structured term store with scopes

## Problem and outcome

The first item in `TODO.md` consolidates terminology before Tamriel Rebuilt.
Writers and verifiers need a queryable answer to what a term means, which
Spanish forms are permitted, where the choice applies, and why it was made.
Lint and editing tools need the same answer.

As inspected on 2026-09-08, `glossary.tsv` has 310 entries, 171 with variants,
and only 83 with explicit DECISIONS references. `prose-ok.tsv` has 288 rows.
Its 78 Hide exceptions illustrate the central modeling problem: the variants
column mixes inflections, different senses, abbreviations, and upstream errors.
`reserved.tsv` adds reverse constraints; `glossary-fix.tsv` adds replacement
instructions, some superseded by later choices.

The checker already uses whole-word boundaries, case and accent folding, and
escaped-whitespace normalization (`scripts/glossary.py`). The substring claim
in TODO item 2 is not established by that implementation. Alignment preserves
topic identity for reused DialogueInfo IDs, but emits no layer provenance
(`scripts/align.py`). These are premises to verify, not assumptions to extend.

Done means the structured store is authoritative for current term knowledge,
the existing commands consume it, and writers and verifiers can retrieve its
resolved choices and reasons. Existing translation text is unchanged. Mod
inheritance works with representative fixtures without requiring a TR import.

## Decision

Use versioned, validated JSON under `terms/`, with a core collection and
separate mod collections. JSON fits the repository's existing editing and
Python tooling. Load one resolved view for each content layer; use the same
resolution rules for lint, lookup, generated documentation, and name fixes.

This plan covers TODO item 1. It records matching policy explicitly and
preserves current checking semantics during migration. New sense selectors,
context regexes, per-term case behavior, and broader inflection matching
belong to TODO item 2. Unsupported matching policies are rejected, never
stored as settings that appear to work but are ignored.

The initial core layer covers the project's four existing Spanish plugins,
including Tribunal, Bloodmoon, and Correccion Quests. Plugin file ownership
and terminology scope are distinct. Mod collections inherit from one parent;
the first use case is a mod inheriting core.

## Invariants

### I1. Identity and term knowledge

A stable term ID identifies a concept independently of its English spelling
or Spanish rendering. Several concepts may share an English spelling; aliases
may identify the same concept. IDs are not game identifiers and changing a
term's rendering does not rename a topic, cell, or record.

Each term records its English forms, sense description, preferred Spanish,
accepted forms, rationale, rejected alternatives with reasons, decision
references, and matching policy. Inflections, contextual alternatives,
retired replacements, and record exceptions are distinguishable. Rejection
alone never authorizes a replacement or forbids a word in unrelated senses.

Migration does not infer senses or morphological features from spelling.
Overloaded legacy entries may remain explicitly marked as awaiting sense
separation, retaining their old acceptance behavior and original notes.
Lookup exposes that limitation. Adding a second sense must not cause the
checker to choose one arbitrarily or accept the union of their translations;
lint reports explicit non-enforcement until an unambiguous supported selection
rule exists. Aliases enabled by the matching policy enforce the same term
definition, rather than independent definitions keyed by spelling.

### Illustrative JSON record

This example belongs to the core collection. It represents the existing
Outlander choice in DECISIONS 65 and its reverse-match extension in 66.
Field names and nesting are illustrative; the distinctions they express are
part of the contract. Scope comes from the containing collection.

```json
{
  "id": "outlander.person",
  "english": {
    "canonical": "Outlander",
    "inflections": ["Outlanders"],
    "sense": "A person from outside the local society, with the Dunmer's hint of suspicion."
  },
  "spanish": {
    "preferred": "Forastero",
    "inflections": ["Forastera", "Forasteros", "Forasteras"],
    "alternatives": []
  },
  "matching": {
    "policy": "legacy-v1",
    "forward_english_forms": ["Outlander"],
    "forward_spanish_forms": ["Forastero", "Forastera", "Forasteros", "Forasteras"]
  },
  "reservation": {
    "spanish_forms": ["forastero", "forastera", "forasteros", "forasteras"],
    "required_english_forms": ["outlander", "outlanders", "outland"],
    "reason": "Keep forastero for Outlander; ordinary foreigner and stranger senses use other words."
  },
  "rationale": "Preserves the local social distinction and its suspicious tone in neutral Latin American Spanish.",
  "rejected": [
    {
      "form": "extranjero",
      "reason": "Use for foreigner/foreign; it loses the distinction between that sense and Outlander."
    }
  ],
  "decision_refs": [65, 66],
  "retired_replacements": [],
  "exceptions": [],
  "legacy_note": "Reserved for Outlander; Extranjero stays for foreigner/foreign."
}
```

Here `legacy-v1` denotes the current whole-word, case- and accent-folding
policy with escaped-whitespace normalization. Thus case-only duplicate forms
need not be repeated. The English plural is recorded as linguistic knowledge;
the forward checker still triggers only on the existing singular entry.
The reservation separately accepts the plural and `outland`, as it does today.
Empty replacement and exception lists express that this example authorizes
neither; the rejected word remains legitimate for other English senses.

### I2. Scope and inheritance

A collection may add terms or explicitly replace an inherited term. Additions
require a rationale; overrides require a recorded reason and decision link.
An override replaces the complete term definition, including its forms,
reservations, and exceptions. Omitted lists are not implicitly inherited.
The parent definition and override chain remain inspectable.

Resolution follows the declared parent chain. Duplicate IDs within a layer,
undeclared collisions with inherited IDs, unknown override targets, missing
parents, and cycles are errors. File order cannot change the resolved view.
Child choices never modify parent or sibling views.

### I3. Content provenance

Each layer declares its source inputs and its parent, or explicitly has no
parent for core. Provenance is preserved before alignment indexes records;
records from different layers cannot be flattened together before their
scope is established. Missing or ambiguous layer information is an error
when more than core is in play; existing core commands retain their default.

Classify each translatable field independently against its uniquely resolved
parent field, using record identity including topic for DialogueInfo. Exact
equality of the field value retains the parent's resolved terminology scope;
a different value or a field with no parent counterpart takes child scope.
Changing an unrelated field does not change this classification. Ambiguous
parent matches are errors, not missing counterparts.

Lint and name fixes use that field's scope. A mod's presence in the load order
does not switch all core text to its terminology. Preserve enough source
provenance to identify the exact files affected by a name fix. Conflicting
copies cannot be silently discarded.

### I4. Matching and exceptions

Migration preserves the current forward and reverse match policies, including
their separate English form lists: accepting `outland` in the reverse check
does not silently add it as a forward trigger. Inflections recorded as
knowledge do not expand enforcement unless the active policy includes them.

Exceptions reference a stable term ID, check direction, content scope, record
type, ID, field, and topic for DialogueInfo. Each has a reason. One exception
cannot suppress another topic, layer, term, or check direction. Name fields
cannot be exempted by prose exceptions. Unused exceptions remain visible.

Legacy exceptions lacking topic information must resolve to their intended
records or remain explicit migration blockers. Do not expand ambiguous
exceptions to every matching ID. Retain deferred-work reasons as deferred
work; a temporary allowance is not a permanent alternative translation.

### I5. Current choices and history

The store owns current term knowledge. `DECISIONS.md` remains the append-only
history of terminology, translation rules, and workflow choices. Generate a
term-to-decision index from the store; preserve existing decision numbers and
entries. Term changes update the store and append history in the same change.

References identify the decisions that support the current choice, with
historical references distinguishable where relevant. Migration retains
original notes and identifies missing provenance without fabricating reasons
or decision links. Recover existing rationale and rejected alternatives from
the log where clearly attributable; unresolved conflicts remain reported.

### I6. One source for tools and reviewers

Provide `just term <query>` with core as the default and an explicit layer
option. Search accepts stable IDs and English or Spanish forms, returns all
relevant senses, and displays preferred and accepted forms, qualifications,
rejections, rationale, decisions, and effective scope. Provide equivalent
machine-readable output. Looking up an inherited override explains its origin.

Lint diagnostics identify the term, affected record and layer, expected forms,
and the applicable exception or decision when requested. Writers and verifiers
are instructed to use term lookup before disputing a settled rendering.
Lookup and lint agree on the effective definition; human-only qualifications
and legacy matching limitations are explicitly labeled.

After cutover, `glossary.tsv`, `prose-ok.tsv`, `reserved.tsv`, and
`glossary-fix.tsv` are no longer independently editable authorities. Every
active reader and writer, including the glossary casing path, uses the store
or a disposable generated view. Historical documents may retain old paths.

### I7. Migration and editing safety

Account for every legacy term, accepted form, exception, reservation, mapping,
and note in a migration report. Each is imported or has an explicit disposition
supported by an existing decision. Superseded replacement instructions cannot
become active merely because they occur in the old map.

Compare old and new behavior on the same frozen aligned input before cutover.
Differences require an itemized explanation; stricter exception identity and
rejection of stale mappings are intended changes, not reasons to weaken the
new model. Unresolved terminology judgments go to the owner one at a time.

Import, validation, lookup, lint, and document generation do not edit `src/`.
`lint-fix` retains its limited role: approved name replacements, dry-run
support, the 31-character limit, and preservation of unrelated fields and
translator notes. Identifier renames use the existing dedicated tools.
Both protected-record lists remain respected. Fixes reach the intended copies
within scope without modifying a different layer's text.

## Proof obligations

Use behavioral tests with small representative inputs. Assertions concern
accepted text, reported findings, resolved definitions, and resulting edits;
they do not depend on internal types, helper names, or JSON key order.

- **PO1 (I1):** Same-spelling concepts remain distinguishable in lookup;
  changing a rendering preserves identity. Enabled aliases enforce one term
  definition in lint. Unresolved same-spelling concepts produce explicit
  non-enforcement diagnostics until a supported selector exists, without
  arbitrary selection or acceptance of a union of their forms. Rejected forms
  never become accepted or actionable solely through their documentation.
  Imported unresolved senses remain visibly unresolved.
- **PO2 (I2):** Additions and complete overrides resolve reproducibly down a
  parent chain, preserve inspectable ancestry, and leave parents and siblings
  unchanged. Invalid declarations fail with actionable diagnostics.
- **PO3 (I3):** A mixed core/mod corpus uses the correct definition for new,
  changed, and unchanged inherited fields, including records that change only
  an unrelated field, change the translated field, or add a new field. Reused
  IDs and conflicts across copies preserve field identity and scope. Ambiguous
  parent matches or provenance cannot silently select a layer or lose a record.
- **PO4 (I4 and matching premise):** The migrated checker preserves positive
  and negative forward and reverse findings, normalization, and listed-form
  behavior. Verify whole-word matching directly, including the TODO's
  Construct/constructed claim. Exception identity isolates topics, fields,
  layers, and directions; prose allowances cannot hide bad names and stale
  allowances remain reported.
- **PO5 (I5):** Lookup and the generated index reach the supporting decisions
  and expose missing provenance. Historical entries remain unchanged. A later
  choice supersedes the effective definition without erasing its history.
- **PO6 (I6):** Lookup, lint, and fixes consume the same changed term and layer
  definition without manual synchronization. Human and machine lookup convey
  equivalent facts. Existing core alignment consumers and reviewed-batch
  extraction/application still handle topic identity correctly.
- **PO7 (I7 and editing premises):** Migration reconciles the complete legacy
  inventory and explains every behavioral difference on the frozen corpus.
  Invalid replacement mappings do not authorize edits. Name-fix fixtures prove
  dry-run behavior, length and scope limits, protected-record handling,
  preservation of notes, and correct treatment of plugin copies. Source data
  is unchanged by the migration itself.

## Completion gates

Cutover requires the proof obligations, a reconciled migration report, and
working core lookup, lint, and name-fix commands. A clean corpus alone is
insufficient: fixtures must demonstrate that wrong translations are detected.
Document the new editing workflow and match limitations, append the
architectural decision, and update STATUS and the first TODO item with the
implementation. TODO item 2 remains open with its verified remaining scope.

Before implementation commits, run the repository checks: lint name rows 0,
typecheck 0, build successful, and spell 0 through the Nix environment where
needed. No translation edits are part of this delivery.

## Non-goals and accepted risks

- **Non-goal:** Automatic sense disambiguation, context-regex enforcement,
  generalized morphology, or removing most prose exceptions. Those belong to
  TODO item 2; this migration preserves and explains existing limitations.
- **Non-goal:** TR content import, arbitrary combinations of independently
  overriding mods, a topic graph, a run-loop rewrite, or bundling full context
  into batches. Single-parent term inheritance is sufficient for this step.
- **Non-goal:** A wiki, database service, or regeneration of DECISIONS.md.
  Versioned files, lookup, and a generated index cover the current need.
- **Accepted risk:** Legacy acceptance can be broader than the recorded
  linguistic rule. Keeping it explicit permits an auditable migration before
  the separate sense-matching work. This plan does not claim that a clean lint
  proves semantic correctness or that lookup eliminates all reviewer disputes.

## Implementation discretion

JSON field names, file partitioning within collections, and internal APIs are
implementation choices. Provenance may travel in aligned rows or explicitly
scoped aligned inputs, provided I3 and existing core workflows hold.

## Commit progress

- [x] 1. refactor(alignment): preserve field provenance and scoped record identity across consumers
- [x] 2. feat(terms): migrate terminology data and tools to scoped JSON collections

## Implementation notes

- Commit 1 introduces an independent version 1 source-layer manifest for
  alignment. The term collections in commit 2 can supply the same layer
  declarations. English master inputs retain declared load order; Spanish
  copies retain their exact paths and distinct field values. Existing core
  commands keep their default, while legacy terminology consumers and batch
  tools explicitly reject non-core inputs until scoped enforcement is ready.
- The frozen core comparison for commit 1 preserves all 45,089 original
  aligned rows and adds 271 previously collapsed Spanish copy variants
  (269 DialogueInfo fields and two GameSetting values). Forward/fallback
  matching remains unchanged on those original rows. Name fixes reject
  conflicting name copies before writing; batch extraction exposes prose
  copy disagreements and retains the existing core copy-unification policy.
  The additional rows expose nine forward-lint findings in eight Bloodmoon
  journal copies; name divergences and reverse findings remain zero.
- Commit 2 preserves the original Spanish input order (Bloodmoon,
  Correccion Quests, Morrowind, Tribunal) in the core collection; legacy
  fallback pairing depends on that declared order. The collection-driven
  alignment reproduces the frozen 45,360-field table byte-for-byte. Term
  inheritance remains independent of collection file order.
- The migration consolidates four explicitly equivalent spelling aliases
  into 306 stable concepts, accounts for every legacy line in the archived
  inputs and migration ledger, and preserves 288 precise exceptions. Two
  Belt exceptions are narrowed using their recorded ring/boots rationale;
  the superseded Tower Shield mapping and the already-accepted Resist Fire
  form remain inactive historical instructions. Typed store, lookup, lint,
  name fixes and casing use one validated definition; linguistic knowledge
  and unresolved legacy acceptance are explicitly distinct. The frozen
  semantic lint results are unchanged; only metadata and ordering differ.

## Follow Up

- [x] Reconcile the eight Bloodmoon journal copies newly exposed by alignment:
  `IC1_marshmerrow` (2195331325174726805), `IC1_marshmerrow_not`
  (7891530923761633), `TG_SS_Generosity1` (22149270561687231907),
  `FG_CorprusStalker` (2316957401654018674), `town_Sadrith`
  (2591412934116939492), `FG_BigBosses` (263291179158107458),
  `TG_EbonyStaff` (28910141323145632302), and `MG_StaffMagnus`
  (43052027399275971). `just lint` identifies their exact files and nine
  term divergences; use `just ctx DialogueInfo <id>` before changing them.
  Completed 2026-09-08 after owner approval: the eight Bloodmoon titles now
  match their live Tribunal copies. Deleted Correccion Quests copies remain
  untouched; term definitions and matching rules are unchanged (DECISIONS 81).
