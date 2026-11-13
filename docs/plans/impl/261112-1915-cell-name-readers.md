# The tools that need Spanish cell names read the table

Status: reviewed once and revised (2026-11-12); implemented (2026-11-12),
both commits. Commit 2: PO8 ran on every one of core's 49635 texts in
both modes: no list lost a name, the spoken mode gained 57 names in 325
texts, and the short additions match F11; `just ctx` took about 0.3 s
more; sentence case printed the same. Its deviations: the shown names
apply the rows of the layer's whole ancestry, as every ancestor's `.cel`
loads, so a mod layer shows core's names; `cell_names.py#shown` loads the
masters for the callers; ctx and sentence case gained `--english`, which
batch had, so their tests read a fixture dump and never the real ones.
Commit 1: PO1 and PO2 ran: every capture equal,
and the readers now take the table's 1234 values instead of 1326 record
names (`research/2/F11`). Deviations, all small: the module also has
`own_rows`, `read` and `texts` (the `Cell:<name>` locations); the `Problem`
class moved with `parse`, and `cell_names.py` re-exports both; `rows_of`
keeps its old refusal and `layout.path` error. Spell takes the table's
names as another text source beside the l10n texts, variety and glyphs
after their record loop, typography after its records; bookart's
`place_names` takes the names as an argument. PO5's behavioral proof is
`tests/test_cell_table.py`, and the source sweep also lists
`tools/tree/cell_table.py`. Slice B1 of
`docs/research/2-cel-cell-names/roadmap.md`. Slice A2 has landed
(97b4c207), so `tools/tree/cel_files.py` is tracked.

## Problem, outcome, evidence

Today each renamed cell's record carries its Spanish name. At roadmap C1
the records go back to English, and the Spanish name lives only in
`layers/core/tables/cell-names.tsv`. A tool that learns Spanish place names
from Cell records would then go blind without failing.

Outcome: no tool takes a Spanish place name from a Cell record. Each asks
one of two answers the table's owner gives (D1). Both come from the table
and the masters, so they stay right after C1 with no edit to the tools.
While the records and the table agree (the `cell-names` gate), each move is
proved by the tool's output before and after.

The evidence is research finding F11, which this plan's first step writes
(deliverable 0): the reader inventory, the commands that found it, and the
measurements below, from read-only scratch runs on 2026-11-12 at f3547683
with the dumps in tmp/en. In short:

- Six places read a place name from Cell records for text work. Five read
  the Cell branch of a record: `tools/checks/spell.py#record_texts` (for
  spell, variety, typography and, through typography,
  `tools/checks/name_forms.py#labels`), `tools/build/bookart.py#place_names`,
  `tools/tree/protect.py#Vocabulary.add` (for ctx and batch),
  `tools/edit/sentence_case.py#sign_names` and
  `tools/edit/changed.py#visible`. The sixth,
  `tools/checks/glyphs.py#texts`, reads every string of every plugin file,
  Cell names among them, with no regard to type. Every other hit needs a
  cell's identity, which equals the master's after C1.
- `research/2/F4`'s list of eight was wrong in four ways. `glossary.py`
  reads English names from the dumps. `errata.py#find_cells` needs an
  identity and moves at C1 with its rows (D7). `record_texts` feeds no
  replace, batch or spell-batch tool. `name_forms.py` reads typography's
  texts, not records. F4 also missed glyphs, and that protect and bookart
  read the DELETED records' English names.
- No live core Cell record carries a table key; every DELETED one does;
  every table value is a live record's name. The other 92 live names keep
  their English name ("Balmora", "Vivec, Hlaalu"). The masters' 1423
  interiors and named exteriors give 1423 distinct shown names, 97 of which
  no core record carries ("Addamasartus").
- With the table's values in place of the records' names: spell and
  variety reports stay empty, typography and the name rules give the same
  findings, all 43 bookart labels pass, and sentence case converts the same
  names. With every shown name instead: spell meets 42 words no allow list
  holds, and the name rules gain two "Arvs-Drelen" findings against a
  ratchet of 0.
- Protect with every shown name only gains: 57 of the 97 names occur, in
  about 389 texts. It drops only DELETED English names, which no Spanish
  text holds. With the table's values it would drop 67 kept names that
  occur in 6171 texts, all of them from spoken lines.
- `docs/DIGEST.md` is 51186 bytes against a cap of 51200, and TOOL-0630 is
  at the 150-word cap (`python3 -m tools.checks.sizes`).

## Decisions

- D1. Two answers, from one table-only module, `tools.tree.cell_table`
  (new). It holds the table's `Row`, its reader `parse`, the build's
  refusing reader `rows_of`, and:
  - The Spanish names: the values of a layer's own table, in table order.
    It refuses a row its reader cannot read. A layer without its own part
    (`layout.has` is false) has none; it never calls `layout.path`, which
    raises there.
  - Every shown name: for each interior and named exterior of the layer's
    masters, its row's value, else its own name. It needs the masters'
    cell names, which the caller passes in, so the module still reads no
    dump.
  The module imports nothing that reads the dumps or the aligned table.
  `tools/tree/cell_names.py` (the gate) and `tools/tree/cel_files.py` (the
  build) import from it; the masters' cell names for the second answer
  come from `cell_names.py#cells` in the callers that may read dumps.
- D2. Which reader takes which. A tool that checks text we wrote takes the
  Spanish names; a tool that needs every name a player reads takes every
  shown name. Decided on the evidence above; the owner is informed.
  - Spanish names: spell, variety, typography (its rules and the name
    rules), bookart and glyphs. A kept name is English nobody wrote, and
    each of these runs beside `align` or needs no more.
  - Every shown name: `protect` and `sign_names`. A line must spell a
    place as the game shows it, and a sign may name any cell. Neither runs
    beside `align`.
  - The table's rows, old against new: `just changed`.
- D3. Contract: a moved reader takes no place name from a Cell record, and
  takes the answer D2 gives it. Spell, variety and typography locate a
  cell name as today, `Cell:<Spanish name>`, so a skip, keep or nofix row
  would still match. Glyphs stays type-blind over records, so it still
  sees the records' Cell names; the table's names reach it as one more
  source. A run of spell or variety with explicit source directories
  takes no table names, as it takes no l10n or video text.
- D4. A layer takes its own table's names. A mod layer has none until C2.
  A mod layer's name rules still see core's names, because
  `tools/checks/typography.py#name_problems` asks for its parent's texts,
  and the parent answers from its own table. C2 decides inside the module
  how a mod layer's rows join.
- D5. Region names and `sDefaultCellname` keep their present path until
  C1. They are aligned texts (`tools/tree/align.py#FIELDS` pairs a Region's
  `name` and a GameSetting's value), and bookart reads the Region records.
  They are not in the table yet (`research/2/D3`, `F8`). This plan widens
  the roadmap C1 line: when their rows join the table, every consumer of
  aligned texts must stop reading the reverted English values as Spanish,
  and bookart's region read must move to the table.
- D6. Named exteriors need nothing of their own; no reader reads an
  unnamed exterior's name.
- D7. `tools/build/errata.py#find_cells` moves at C1, with the rows it
  finds: their cell name and RefNum change with the records it searches.
- D8. `just changed` shows a cell rename as one change of a table row: the
  layer's `cell-names` part, the English name, the old and new Spanish. It
  reads no Cell name from a record.
- D9. Two commits. Commit 1: the module, and spell, variety, typography,
  bookart, glyphs and `changed`; their output on today's tree does not
  change. Commit 2: every shown name, `protect` and `sign_names`; protect's
  lists only gain.
- D10. The guard is behavioral: a test per moved reader (PO3).

## Invariants

- I1. No moved reader takes a place name from a Cell record's `name`,
  except glyphs, which reads all strings and also takes the table's.
- I2. `tools.tree.cell_table` reads only the table.
- I3. Every shown name is one per master interior and named exterior: the
  row's value when the name is a key, else the name.
- I4. After commit 1, spell, variety, typography, bookart, glyphs and
  sentence case give today's output. After commit 2, every protect list
  holds today's names and maybe more.
- I5. For cell names, after C1 no reader needs an edit: both answers
  depend only on the table and the masters. Region names and the default
  name are excluded (D5).
- I6. A reader beside `align` reads nothing `align` writes on its cell-name
  path.

## Proof obligations

- PO1 (commit 1). On the parent and the commit, compare byte for byte the
  output and reports of `python3 -m tools.checks.spell_env core`,
  `just variety core`, `python3 -m tools.checks.typography --layer core`,
  `python3 -m tools.build.bookart --check --layer core`,
  `python3 -m tools.checks.glyphs --layer core`, and a dry run of
  `python3 -m tools.edit.sentence_case`. The body names each and says
  "equal".
- PO2 (commit 1). A one-off script in the body compares the cell names
  each moved reader takes before and after, as F11 did.
- PO3 (each reader's commit). On a fixture built with
  `tests/fixture_layers.py`, a Cell record whose name no row holds reaches
  no moved reader's output, glyphs aside, and a row's value does, as
  `Cell:<value>` where the reader locates. For spell and variety this
  positive half is the real evidence, since their reports are empty
  today. `tests/test_name_forms.py#LayerTest.test_a_cell_and_a_topic_may_spell_a_name_two_ways`
  takes its cell from a row whose value starts "Ald-ruhn, ".
- PO4 (commit 1). The Spanish-names answer returns the values in order,
  names the line of a broken row and fails, and gives none for a layer
  without its own part.
- PO5 (commit 1). I6, behaviorally: the cell-name path of spell, variety,
  bookart and glyphs runs on a fixture tree with no dumps and no aligned
  table, and yields the row's value.
- PO6 (commit 1). `tests/test_changed.py`: a row's new value shows as one
  change; an added and a removed row show one side; a Cell record's
  renamed `name` shows nothing.
- PO7 (commit 1). A fixture mod layer with no `cell-names` part: its
  typography name rules still see core's cell names as labels.
- PO8 (commit 2). For every text of core's plugins, the protect list in
  both modes of `Vocabulary.guarded`, before and after: every difference
  is an addition, listed in the body. It lists the hits of the short
  additions, which may match Spanish words as "Vas" does: by F11's count
  "Mat" 0 texts, "Sud" 1, "Shal" 3, "Ansi" 0, "Shara" 6, "Nammu" 9.
  `just ctx` on one line takes no more than 2 s longer.
- PO9 (each commit). `just check` passes, the typography names ratchet at 0.

## Deliverables beside the code

- 0 (commit 1, written first). Research finding F11 in
  `docs/research/2-cel-cell-names/findings.md`: the reader inventory with
  its `rg` commands and verdicts, F4's corrections, and the measurements
  this plan summarizes.
- TOOLING (commit 2, where its Rule becomes true): a new TOOLING entry
  (the next free number at commit time, 0632 today). Rule: tools take a
  Spanish cell name from the table's owner (`tools.tree.cell_table`), the
  names of text we wrote or every shown name, never from a Cell record.
  DIGEST: append its cite (", TOOL-" and the four digits) to the "Cells"
  line citing TOOL-0630, 11 bytes, leaving 3.
  No new DIGEST sentence: amending TOOL-0630 would mean trimming a rule
  already at the cap. If a sentence is wanted, trim the uncited
  `cell_refs.py`/`cell_parity.py` line under "Build and tooling", whose
  checks roadmap D1 deletes, to its first clause.
- `docs/checks.md` (commit 1): the Guards of `spell`, `variety`,
  `typography`, `bookart` and `glyphs` say where cell names come from;
  `cell-names` names its readers.
- Research doc (commit 2): roadmap B1 checked off with this plan's cite,
  its observable reworded to "commit 1 leaves each tool's output unchanged;
  commit 2 only adds to protect lists"; its reader count corrected (six,
  not eight); `errata.py#find_cells` and D5's widened line moved into C1;
  the ledger line DONE and B2 named; the `Next` column of
  `docs/research/README.md`.
- `STATUS.md` (each commit): the `.cel` section.

## Out of scope

- OOS1. Region names and `sDefaultCellname` (D5).
- OOS2. `errata.py#find_cells` (D7).
- OOS3. The mod layers' own cell names, which reach no text tool today
  (D4; C2).
- OOS4. The identity readers, and the mod layers' clash-keep rows keyed on
  a Spanish cell, which C1 or C2 rekey.
- OOS5. Every shown name as a known name for the name rules: better, but it
  adds two "Arvs-Drelen" findings, which the English settles (cell
  "Gnisis, Arvs-Drelen", dialogue mostly "Arvs Drelen"). A follow-up with
  two typography-keep rows.
- OOS6. A cell's Spanish name beside a `speaker_cell` condition in ctx.

## Accepted risks

- AR1. Bookart's kept-name labels pass only as the town part of a renamed
  cell. A new label for another kept place fails loudly; a place term
  fixes it.
- AR2. Spell, variety and the name rules stop seeing the 92 kept names.
  The name rules lose 40 labels (whole names and comma parts, F11's
  count); none changes a finding today.
- AR3. Until C1, a rename shows in `just changed` only as its row; the
  `cell-names` drift test fails a rename that forgets the row.
- AR4. ctx and sentence case read the dumps, about 1.5 s more per run.
- AR5. D10 guards the moved readers only. A new type-blind reader, or a
  new one that reads Cell records, is caught by review, not by a test.

## Rejected ideas

- RI1. Every shown name for every reader: 42 unknown words for spell, two
  name findings for typography.
- RI2. The table's values for protect and signs: drops 67 kept names from
  protect lists for good.
- RI3. Records plus the table's values: exact today, blind after C1.
- RI4. A source scan for Cell reads: the modules name Cell for other
  reasons, and it misses a read through a helper.
- RI5. Moving beside-align readers behind `align` to read the dumps.
- RI6. The answers in `cell_names.py`, which reads the dumps; the
  beside-align sweep scans only listed sources, so it would not notice.
- RI7. Folding B1 into C1: the before/after proof needs the records and
  the table to agree.
- RI8 (the reviewer's). Add region and default rows to the table now and
  move their readers in B1. `research/2/D3` and roadmap A1 put those rows
  at C1, where their records revert. Until then the records and aligned
  texts are the true Spanish source, so nothing is wrong today.
