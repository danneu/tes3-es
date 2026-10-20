## NNN. `check_esm_reverts.py` checks every non-text value against the masters (2026-10-19)

Context: TOOLING 212 gated only "reverts": a field of a record that two
or more masters define, where ours equals an earlier master. The check
skipped Cell, PathGrid, Landscape and Dialogue. So the upstream import's
changes to records one master alone defines, to cells and path grids,
and to dialogue survived until the drift review of DECISIONS 347(9).
DECISIONS 348(3) now requires every non-text value to equal the masters,
outside three exceptions.

Decision: the script keeps its name and the `just esm-reverts` recipe.
Its `--json` becomes `{"reverts": N, "drift": M, "stale": K}`, and it
passes only when `drift` and `stale` are 0 (`reverts` is a subset of
`drift`, kept for continuity). It compares:
(1) every record any master defines, ids case-folded. Text paths are
skipped: name, description, text, rank_names, and String GameSettings
whose id does not end in `ID`. Script logic is compared with comments
dropped and literals masked; the ShowMap, AddTopic and Choice arguments
count as text. Bytecode is ignored (DECISIONS 200(4)). Travel and AI
cells must be the master's cell or its Spanish clone. Paths fold case
and slashes. A record that no master defines is a finding;
(2) cells: references that name a vanilla RefNum; each renamed
interior's clone, taken as every plugin's record of the Spanish name,
against the English cell's merged references by object and position;
cell data, except an interior's `data.grid`; and the clone's path grid;
(3) dialogue: each info against the master info of the same id, or for
a re-created info against `cell_parity.refit_keys`'s partner. Compared
are speakers, data, sound path, filters other than Cell/NotCell, script
logic, and quest_state on Topic infos. Each topic's merged order is
compared with the English order by longest run. An info with no English
partner is a finding unless it is a Female copy (DECISIONS 274). A
Journal index that a script writes must exist, unless the master's own
record writes it too.
Structural excuses, which need no keep row: speaker-sex splits, journal
flags (quest_state on Journal infos), and renamed topic and cell names.
Anything else needs a row in `esm-drift-keep.tsv` (`# type<TAB>id<TAB>
field<TAB>note`, `*` allowed in `field`), read through
`scripts/keeps.py`. A stale row fails. In `--staged` mode the check now
also runs for `NN_Cell/` paths, for `esm-drift-keep.tsv`, and for
`NN_Dialogue/` paths whose shape outside the text changed (the same
shape `topics` uses), so a prose-only commit still skips it. This amends 212.

Rejected: a separate script per kind (one receipt line, one keep file);
excusing ids by a wider heuristic than the `ID` suffix ("Acrobat" is a
class id and an English label).

Consequences: `tests/test_check_esm_reverts.py`; the receipt line gains
`drift` and `stale`.
