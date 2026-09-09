# Exterior-cell correspondence evaluation (2026-09-08)

Read-only research against commit 50c155c0. No production matching or Spanish
text changed. Evidence: tmp/cell-pairing-audit/research.py, report.json,
summary.log and check-status.json. The report binds all source/master SHA-256s
and the research script checks they remain unchanged before publishing results.

## What the records establish

Exterior cell grid coordinates provide language-independent evidence for names.
The research compares all English/Spanish exterior copies at each coordinate,
requires agreed nonempty names and no deleted copy, requires all observed grids
for a Spanish name to agree on one English name, and rejects multiple qualifying
Spanish names mapping to the same English name. This yields 93 candidate label
correspondences, of which 38 change spelling. These are observed record-name
correspondences, not proof that every cell-filter prefix has identical reach.
Interior cells and malformed/missing grid data are outside this experiment.
No load-order winner, dictionary translation or fuzzy name similarity is used.

The three snow-topic labels each have two independent grid witnesses in the
Bloodmoon master and Spanish Bloodmoon cells:

| Spanish label | English label | Exterior grids | Spanish files under 23_Cell/ |
| --- | --- | --- | --- |
| Poblado Skaal | Skaal Village | (-20,26), (-20,25) | 0006_Poblado_Skaal.json, 0007_Poblado_Skaal.json |
| Fuerte Frostmoth | Fort Frostmoth | (-22,17), (-22,16) | 0019_Fuerte_Frostmoth.json, 0020_Fuerte_Frostmoth.json |
| Roca del Cuervo | Raven Rock | (-24,19), (-25,19) | 0030_Roca_del_Cuervo.json, 0037_Roca_del_Cuervo.json |

Local primary engine source was checked at OpenMW stable commit
f4bec41444214a7903bebd178389ca22ca13f646:
references/openmw/components/esm3/loadcell.hpp:158 distinguishes exterior cells
by absence of Interior; apps/openmw/mwworld/store.cpp:775 keys exterior cells
by their grid. apps/openmw/mwdialogue/filter.cpp:197-202 compares a dialogue cell
filter with the player's cell name using a case-insensitive prefix match.
Thus an exterior label can also match related interior names. Do not interpret
a grid-based label match as complete runtime eligibility or normalize arbitrary
prefixes by string replacement.

## Counterfactual pairing results

The research substitutes only exact known labels in the speaker_cell component
of Spanish INFO signatures, leaving all other components unchanged, and reruns
the same topic matcher in memory. Original source bytes and aligned.tsv remain
untouched. Seven previously unpaired live topics gain structural pairs:

| Spanish topic | English candidate | Shared signatures before -> after |
| --- | --- | --- |
| Glaciar de Mortrag | Mortrag Glacier | 2/8 -> 8/8 |
| Imperial @ley# | Imperial law | 0/1 -> 1/1 |
| lago Fjalding | Lake Fjalding | 1/5 -> 5/5 |
| hombres lobo | werewolves | 3/9 -> 9/9 |
| alcohol | booze | 1/43 -> 43/43 |
| nieve | snow | 2/5 -> 5/5 |
| lobos | wolves | 1/6 -> 6/6 |

These are structural proposals, not seven approved topic translations. The
snow/nieve pair has the separate complete response review in DECISIONS 118.
No broader full-text review or translation credit is claimed for this experiment.

The counterexamples survive normalization: osos de las nieves and lobos de la
nieve both tie between snow bears and snow wolves at 5/5. armadura de pieles a
medida still ties among custom fur armor, Services, snow bear armor, snow bears,
snow wolf armor and snow wolves at 1/1. More overlap is not proof of intent.

## An existing pairing also changes

The global counterfactual changes peregrinaje from English pligrimage to
pilgrimage. All three share INFO 389879302635925829. Reading both complete English
topics and src/Espanol - Morrowind/31_Dialogue/2851_peregrinaje.json establishes:

- Both English responses have identical text describing the Ghostgate shrine,
  disposition 30, Ghostgate cell filter and result script ;Ghostgate;.
- pligrimage has only the NotLocal NoLore == 0 filter.
- pilgrimage also has NotFaction Ashlanders == 1, followed by NoLore == 0.
- Spanish peregrinaje has the latter two filters and Puerta Espiritual as its
  cell filter. Accounting for that cell label makes pilgrimage the exact
  structural counterpart. The old pairing's English prose is identical, so
  this finding does not require rewriting the already reviewed Spanish text.

Normalization affects shared-ID tie-breaking as well as missing-topic recovery.
This is a real alignment issue to retain for a separately reviewed alignment
change. A diagnostic-only increment should expose it as a proposed replacement,
not silently change established origins or historical evidence.

## Recommended next increment

Add a separate advisory section for cell-based pairing suggestions. Keep normal
origins, findings and unmapped_topics unchanged. Each suggestion should expose
its grid/source witnesses, old and proposed topic (including an existing-pair
replacement), and before/after overlap. Keep ambiguous results visible rather
than selecting a winner. Exact exterior labels only; no interior/prefix inference.

Validate missing/deleted/conflicting copies and ambiguous reverse names, interior
exclusion, exact-label-only substitution, snow recovery, surviving bear/wolf ties,
and the reused-ID pilgrimage replacement. Input drift must still invalidate the
whole report. Replay run44 and run39 before considering promotion into actual
alignment or missing-link candidate generation. This experiment supports that
bounded implementation; it does not support globally changing info_sig now.

## Checks

No implementation changed. The existing 298-test suite was not rerun. Required
checks from tmp/checks/topic-pairing-diagnostics1 remain passed with no stale
inputs or changed logs, verified by run-checks --status. Source hashes also
remained unchanged during research. Queue: run45, bm-quest-15; no unit credit.
