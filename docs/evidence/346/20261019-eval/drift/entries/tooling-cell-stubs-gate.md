## NNN. `check_cell_stubs.py` is a gate of the check set (2026-10-19)

Context: DECISIONS 203 requires every DELETED interior to delete each
vanilla reference of its cell, one by one. Nothing checked it. The drift
review of DECISIONS 347(9) found 43 stubs short by 5674 references and
four references that only a stub in an expansion plugin can delete. The
verifier matched on refr_index alone. Indices from different masters
collide, so it undercounted.

Decision: `just cell-stubs` (leaf `_cell-stubs`, which forwards its
arguments) runs `scripts/check_cell_stubs.py` against `tmp/en`. For
every interior name that a plugin DELETEs, the union of every plugin's
deleted RefNums, (owner file, refr_index) resolved through each file's
own `masters` list, must cover every live vanilla RefNum of the cell
(`missing`). Every deleted reference must name a live vanilla RefNum of
the same object (`orphan`). `--json` prints `{"missing": N, "orphan":
M}`. In `checks.py` it runs after `esm-reverts`, passes only at 0, and
has no ratchet row. It is a structural check: in `--staged` mode it runs
when a `src/*/NN_Cell/*.json` or `00_Header.json` is staged (and, like
every check, for scripts/, tests/ or the justfile), and is skipped
otherwise. This amends 212's list of structural checks; 212 itself is
unchanged.

Rejected: folding the gate into `check_esm_reverts.py`. A stub's
deletions are the one world-side exception to "equal the masters", and
a separate receipt line names it.

Consequences: `tests/test_check_cell_stubs.py` and three tests in
`tests/test_checks.py`. The receipt gains `cell-stubs: passed
{'missing': 0, 'orphan': 0}`.
