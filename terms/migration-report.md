# Structured terminology migration audit

The authority is `core/collection.json`. The four files in `legacy/` are
byte-identical, read-only historical inputs, not files for ongoing editing.
`migration-report.json` is the complete line-level reconciliation: every
source row, comment, blank line, original note and accepted-form spelling has
an explicit disposition and, for data rows, its destination term ID. Source
hashes make accidental archive edits detectable.

## Complete inventory

| Input | Rows | Disposition |
| --- | ---: | --- |
| glossary.tsv | 310 | 306 concepts; four documented aliases share definitions |
| prose-ok.tsv | 288 | 288 exact scoped exceptions; six remain deferred work |
| reserved.tsv | 1 | One reverse reservation under outlander.person |
| glossary-fix.tsv | 24 | 21 active rules, two inactive rules, one duplicate alias rule |

All 697 source lines are accounted for. Original notes survive in term
`legacy_notes`, and file comments survive in collection `legacy_notes` as
well as the archive and ledger. Case/accent-equivalent forms are deduplicated
in executable lists only; the ledger retains every original spelling.

These aliases were explicitly documented as the same concept and had
identical accepted Spanish sets. Each retains both forward triggers and both
original notes; the stable ID is independent of the preferred rendering:

| Original rows | Resolved ID | Evidence |
| --- | --- | --- |
| Helm, Helmet | helm.legacy | DECISIONS 18; English split is editorial |
| Rusted, Rusty | rusted.legacy | DECISIONS 23 and both glossary notes |
| Daedra Prince, Daedric Prince | daedra-prince.legacy | DECISIONS 22 and explicit same-term note |
| Arch-Mage, Archmage | arch-mage.legacy | DECISIONS 72 and explicit unhyphenated-alias note |

The duplicate Helm/Helmet Yelmo -> Casco rule becomes one rule. Both input
rows and their notes remain separately accounted for in the ledger.

## Narrowed exception identities

286 exception rows have unique record topics (or are non-dialogue fields).
Two Belt exceptions each refer to an ID used under five topics. Their
existing reason expressly identifies a ring/boots copy-paste error. The
frozen aligned fields resolve that reason to exactly one discrepancy each:

| DialogueInfo ID | Selected topic | Evidence |
| --- | --- | --- |
| 17464242211199125163 | Saber Rojo sanguíneo | English names the Ring, then asks to return the belt; Spanish correctly names the anillo |
| 327162818482521907 | Acecho sanguíneo | English says With this Belt; Spanish correctly names the zapatos |

The other same-ID topics either already use an accepted cinto form or do
not trigger Belt in English. They receive no exception. The importer rejects
unresolved topic ambiguity; this is not a blanket expansion by record ID.
All exceptions specify term, direction, scope, type, ID, field and topic.

Six book allowances remain explicitly `deferred`: the two Heartwight books,
three God-King books and one Pickpocket book. Their original reasons are
unchanged. They are not promoted into permanent accepted alternatives.

## Inactive historical replacement instructions

- Tower Shield: Escudo Torre -> Escudo-Torre is inactive. DECISIONS 50
  explicitly dropped the upstream hyphen. The current preferred form remains
  Escudo torre; the retired map does not authorize a hyphenated edit.
- Resist Fire: Resistir Fuego -> Resistir el Fuego is inactive because the
  current glossary explicitly accepts Resistir fuego, explaining that prose
  lists omit the article. The original note is retained. No separate numbered
  decision was recovered, which is disclosed rather than fabricated. This
  retains the instruction as history without rejecting an accepted form.

## Current knowledge and limitations

Existing decision links were recovered where the log clearly attributes a
choice, and explicit rejection reasons were recovered, notably the plant
coinages, Outlander, Tradehouse and the rank ladders in DECISIONS 71 and 72.
Where an individual rejection was named without a reason, the store says so.
Terms without a recovered supporting decision expose missing provenance.

Archmagister distinguishes historical DECISIONS 52 and 71 from current 72;
Gallant distinguishes historical 34 from current 72. Original notes are not
rewritten to conceal these changes. A documented rejection of a rank label
does not globally ban that word: Gallardo, Escribano and Guardián retain
their legacy acceptance for other senses.

Overloaded entries such as Hide, Master and Keeper are explicitly awaiting
sense separation. Unclassified variants remain unclassified: the migration
does not guess morphology from spelling. Human qualifications (for example,
Cinto for name length) remain distinct from executable legacy acceptance.
The store does not claim to enforce those qualifications yet.

The old Dwemer construct note's substring claim is preserved as history and
explicitly corrected in current limitations. Whole-word Construct does not
match constructed. The forward trigger remains Dwemer construct; changing
the matching contract belongs to TODO 2.

## Frozen before/after behavior

Both checkers ran on the same 45,360-row frozen alignment, including the
conflicting Bloodmoon copies retained by commit 1. The SHA256 is
`c5725c98c1f3d99a77fb14f856878b25f0addce155577d13b1045a419682c01c`.

Core Spanish source order preserves the original `src/*/` expansion:
Bloodmoon, Correccion Quests, Morrowind, Tribunal. This order affects legacy
fallback topic pairing and is declared explicitly, not reordered to match
the English masters (Morrowind, Tribunal, Bloodmoon).

| Result | Legacy | Structured |
| --- | ---: | ---: |
| Forward prose divergences | 9 | 9 |
| Name divergences | 0 | 0 |
| Reverse divergences | 0 | 0 |
| Used allowances | 255 | 255 |
| Stale allowances | 33 | 33 |
| Same-spelling non-enforcement diagnostics | 0 | 0 |

There are no semantic finding changes: sorting the complete first eleven
diagnostic columns produces byte-identical results. Presentation differences
are itemized here:

- Stable term ID, direction, status and origin are appended as metadata.
- Deterministic term-ID order swaps the Staff / Staff of Magnus findings;
  it does not change either finding or its record identity.
- Alias lookup now resolves the four pairs above to shared complete
  definitions. Both original English triggers remain enabled. None of these
  alias labels occurs among the frozen divergences.
- The two narrowed Belt allowances still suppress exactly their intended
  findings. Other topics are no longer eligible for accidental suppression.
- The two inactive mappings cannot authorize edits; neither changes a frozen
  lint result. Invalid active mappings are rejected by validation.

The nine pre-existing Bloodmoon prose findings remain separate translation
work in the plan's Follow Up. No `src/` field was edited. The source-tree
digest in `migration-report.json` hashes each relative JSON path and content
hash, and the migration tests verify that input bytes remain unchanged.

## Replay and verification

Run `python3 scripts/migrate_terms.py --aligned tmp/terms-frozen.tsv --out
<new-directory> --write` to replay from the archive without overwriting the
current store. The frozen alignment itself is an ignored local artifact;
the committed report stores its hash, not external master content. The
replayed source paths are collection-relative and intended for the core
location `terms/core/`; loading a replay elsewhere requires placing it at
that location in a fixture repository or adjusting fixture source inputs.

`python3 -m unittest discover -s tests -p test_term_migration.py` verifies
the complete checked-in inventory as well as ambiguity refusal, deferred
work, alias compatibility, inactive mappings, original notes and input
immutability. Store and consumer tests separately prove that bad
translations produce findings, and that fixes respect scope and protection.
