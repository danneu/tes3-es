# Cell-name pass (2026-09-11)

Follow-up to DECISIONS 162, which left two groups "worth a look": 92
English-named cell files with content and 17 empty ones without the DELETED
flag. Both groups recomputed from scratch against `tmp/en/*.json`
(Morrowind, Tribunal, Bloodmoon; 1423 named master cells) and the 2813 Cell
records under `src/*/*_Cell/`.

Scripts and raw output live in `tmp/cells/` (`scan.py`, `detail.py`,
`verify92.py`, `verify2.py`, `dupcheck.py`, `groups.tsv`, `checks.log`).

## Counts

| class | files | verdict |
|---|---:|---|
| English-named, record-level DELETED (the rename mechanism) | 1196 | stay, DECISIONS 162 |
| English-named, live, with references | 92 | all name-identical by design; door-destination overrides. No change |
| English-named, live, empty | 17 | all no-op header overrides of cells the tree never renames. No change |
| stray live duplicates of a Spanish twin | 0 | none exist |
| renames applied | 0 | -- |
| deletion records created | 0 | -- |
| prose fields edited | 7 | the "Oficinas del Canónigo" casing item |

The recomputation reproduces DECISIONS 162 exactly (1196 / 92 / 17).

## Group 1: the 92 live cells with content

Every one is a cell whose name is a **proper place name identical in
Spanish**, so none is "still in English":

- 67 named exterior squares: Balmora (4 squares), Vivec (3), Sadrith Mora (3),
  Ald-ruhn (3), Ebonheart (2), Gnisis (2), Khuul (2), Pelagiad (2), Seyda Neen
  (2), Suran (2), Tel Branora (2), Vos (2), plus Ald Daedroth, Ald Redaynia,
  Ald Sotha, Ald Velothi, Andasreth, Ashalmawia, Ashurnabitashpi, Ashurnibibi,
  Bal Fell, Bal Isra, Bal Ur, Berandas, Caldera, Dagon Fel, Dagoth Ur,
  Falasmaryon, Falensarano, Gnaar Mok, Hla Oad, Hlormaren, Holamayan,
  Kogoruhn, Maar Gan, Marandus, Molag Mar, Nchuleftingth, Odrosal, Rotheran,
  Tel Aruhn, Tel Fyr, Tel Mora, Tel Vos, Telasero, Tureynulal, Valenvaryon,
  Vas, Vemynal, Vivec Hlaalu / Redoran / Telvanni (the canton squares),
  Yansirramus, Zaintiraris, Zergonipal.
- 25 ruin or site interiors named after the site alone: Ainab, Ashinabi,
  Assemanu, Corprusarium, Dubdilla, Gnisis Bethamez, Hanud, Hassour, Minabi,
  Mournhold Plaza Brindisi Dorom, Mzahnch, Nchardumz, Norenen-dur, Odirniran,
  Salmantu, Sanit, Shallit, Subdun, Tukushapal, Yakin (and the multi-square
  entries above).

Why they carry content: they are **partial overrides that retarget doors**.
Each holds a handful of references (1 to 41) against the master's hundreds,
and the reference differs from the master's only in `destination.cell`, which
now names the Spanish-renamed interior on the other side of the door -- e.g.
`Ainab` holds one `door_cavern_doors10` whose destination went from
"Ainab, Shrine" to "Ainab, Santuario"; `Ald-ruhn` [-2,6] holds 20 doors
pointing at "Ald-ruhn, Casa de Gildan", "Ald-ruhn, Gremio de Luchadores" and
so on. 84 of the 92 are *nothing but* that (`tmp/cells/verify92.txt`). The
other 8 are the same thing plus one extra: Marandus and Hlormaren nudge the
`translation` of one `in_strong_vaultdoor00` and carry two door-less
stronghold activators; Ebonheart [1,-13], Ald-ruhn [-2,6], Seyda Neen
[-2,-9] and [-2,-10] and Khuul [-9,17] carry doors whose `refr_index` the
master keeps in a neighbouring square of the same named exterior, so the
index does not resolve inside the one record (checked by hand in
`tmp/cells/verify2.txt`: every one is a door whose Spanish destination is a
live Spanish cell).

Conclusion: nothing to rename, nothing to delete. Keeping these files is what
keeps the doors pointing at the Spanish interiors.

`Corprusarium` was the only name with a common-noun look. It stays: the
Spanish tree uses the word untranslated 90 times in prose and its own sibling
cell is "Entrañas del Corprusarium".

## Group 2: the 17 empty, unflagged files

All 17 are header-only overrides of a cell the tree **never renamed**, so
there is no Spanish twin for them to retire and a deletion record would be
wrong:

- 12 Bloodmoon interiors with bare Nordic names: Solstheim, Benkongerike /
  Bjorn / Fjell / Frossel / Frykte / Gronn / Legge / Rimhull / Sjobal /
  Skygge / Solvjord / Thirsk. The tree translates a Solstheim cell whenever
  its English name has a generic head noun ("Solstheim, Túmulo Bloodskal",
  "Solstheim, Cueva de la Música Escondida", "Solstheim, Salón del Trono");
  these twelve have none, so they are correct as they stand.
- 2 Bloodmoon developer cells: `Draugr Test`, `Mark's Script Testing Cell`.
  Never reachable in play; leaving them in English is right.
- 3 vanilla dummy interiors: `Solstheim` (1 master reference), `Mournhold`
  (8) and `Sotha Sil,` (0, trailing comma in the master).

15 of the 17 restate the master's header byte for byte (flags, grid, water
height, atmosphere). The two Tribunal dummies (`Mournhold`, `Sotha Sil,`)
differ only in the second word of `data.grid`, which is unused for interiors.

Harmless under OpenMW, as the engine merges rather than replaces:
`Store<ESM::Cell>::load` inserts by cell id, and on an existing cell only
`mData` and `mName` are overwritten while `postLoad` **appends** the plugin's
reference context to `mContextList`
(`references/openmw/apps/openmw/mwworld/store.cpp:643-693`,
`components/esm3/loadcell.cpp:187-192`, openmw-0.51.0, commit f4bec414). An
override with no references therefore adds none and hides none.

## Stray live duplicates: none

Two checks, both clean (`tmp/cells/dupcheck.py`):

- No exterior grid coordinate carries more than one live cell name, so no
  English-named exterior stands beside a renamed Spanish one.
- No live English-named interior shares references with a live
  Spanish-named interior. (Five `refr_index` overlaps reported are collisions
  between the Tribunal and Morrowind masters' independent numbering --
  `Norenen-dur` against `Vivec, Centro San Olms Norte-Uno` and the like --
  not shared references.)

## No untranslated cell name is left anywhere

Beyond the two groups, the 1326 live cell names were swept for English words
(Guild, House, Shrine, Tomb, Hall, Manor, Trader, Cave, Level, Bowels,
Entrance, Room, ... 60 terms). 40 hits, all Spanish false positives:
*Interior*, *Exterior*, *Plaza*, *Canal* ("Vivec, Canal San Delyn Norte-Uno",
"Dagoth Ur, Complejo Interior", "Vivec, Plaza Hlaalu").

## The casing item: "Vivec, Oficinas del Canónigo"

The cell record is `30_Cell/1374_Vivec_Oficinas_del_Canónigo.json`, name
**"Vivec, Oficinas del Canónigo"** (English master: "Vivec, Canon Offices");
its sibling is "Vivec, Aposentos del Canónigo" ("Canon Quarters").

Cell names in this tree are title case, not sentence case -- content words
capitalized, `de`/`del`/`en` lowercase. The `de(l) + title-holder` shape is
capitalized without exception: `del Ashkhan` (4), `del Gobernador`,
`del Rey`, `del Maestro` (2), `del Chamán`, `del Alfarero`, `del Cazador`,
`del Peregrino`, `del Vidriero`, `del Canónigo` (2), `de la Reina` (6),
`de la Mujer` (4). Compare the sibling cell in the same lines,
"Vivec, Sala de la Sabiduría". DECISIONS 527(2) already treats cell names as
a register of their own (the lower-case "distrito de X" sweep explicitly left
the two cell names alone).

**Applied:** the cell name stands; the prose is brought to it verbatim. Seven
dialogue lines, all with capitalized "Canon Offices" in the English:

- `31_Dialogue/2882_Mehra_Milo.json`, 6 lines: "enfrente de las oficinas del
  canónigo" -> "enfrente de las **Oficinas del Canónigo**".
- `31_Dialogue/2063_pequeño_consejo.json`, 1 line: "Trabaja en las Oficinas
  del canónigo" -> "Trabaja en las **Oficinas del Canónigo**".

(No topic id, filter or script literal is involved; the cell name itself is
untouched, so `rename_cell.py` was not needed.)

## Leftover judgment calls

**1. "las oficinas del Censo e Impuestos" in prose against the cell
"Seyda Neen, Oficina del Censo e Impuestos".**
Two dialogue lines (`1878_lugar_específico.json` 1469,
`1039_alguien_en_particular.json` 1525) name the Seyda Neen customs house in
the plural and lower case, while the cell is singular and capitalized.

- Recommendation: **leave the prose as it is.** The English does the same
  thing -- the cell is "Census and Excise Office" and both prose lines say
  "the Census and Excise Offices" -- so the Spanish plural is the English's
  own, not a slip, and this is narrative mention rather than a cell
  reference. It is outside this pass's scope.
- Rejected: recasing/renumbering to "la Oficina del Censo e Impuestos" to
  match the cell name. It would make the Spanish say something the English
  does not, for a cosmetic gain.

**2. The 17 empty overrides could be deleted outright as no-ops.**

- Recommendation: **keep them.** They cost nothing (the engine appends
  contexts, so they change no behaviour), and the upstream Spanish plugin
  wrote them; removing 17 records for tidiness would be an unverifiable
  change to the plugin's record set for no player-visible gain.
- Rejected: `git rm` of the 17 files. That is the same move DECISIONS 162
  withdrew for the deletion records, made on the same kind of reasoning.

No other judgment calls: no rename in either group is even arguable, because
every name in them is a proper noun the Spanish keeps.

## Draft DECISIONS entry

## 187. The English-named cells that are not deletion records are all correct: 92 door overrides and 17 no-op headers (2026-09-11)

Context: DECISIONS 162 established that 1196 English-named cell files under
`src/*/*_Cell/` are DELETED deletion records -- the mechanism that retires an
English master interior so a Spanish-named twin replaces it -- and left the
other two groups for a cell-name pass: 92 English-named cells that still carry
references and 17 empty ones without the flag. Both were recomputed against
`tmp/en/*.json` (1423 named master cells, 2813 Spanish Cell records) and the
counts reproduce exactly.

Finding: (1) Every one of the 92 is a cell whose name is a proper place name
identical in Spanish -- 67 named exterior squares (Balmora, Vivec, Sadrith
Mora, Seyda Neen, Ald-ruhn...) and 25 ruin interiors (Ainab, Tukushapal,
Corprusarium, Norenen-dur...). They carry content because they are partial
overrides that retarget doors: 84 hold nothing but references whose only
difference from the master's is `destination.cell`, now naming the
Spanish-renamed interior behind the door ("Ainab, Shrine" ->
"Ainab, Santuario"), and the remaining 8 add a position nudge on a stronghold
door (Marandus, Hlormaren) or doors the master keeps in a neighbouring square
of the same named exterior (Ebonheart, Ald-ruhn, Seyda Neen, Khuul). Deleting
or renaming any of them would unhook the Spanish interiors from their doors.
(2) The 17 empty files are header-only overrides of cells the tree never
renamed, so no twin exists for them to retire: 12 Bloodmoon interiors with
bare Nordic names (Benkongerike, Bjorn, Fjell, Frossel, Frykte, Gronn, Legge,
Rimhull, Sjobal, Skygge, Solvjord, Thirsk -- the Solstheim cells whose English
name has a generic head noun did get translated, "Solstheim, Túmulo
Bloodskal"), the two developer cells `Draugr Test` and `Mark's Script Testing
Cell`, and the three vanilla dummies `Solstheim`, `Mournhold` and
`Sotha Sil,`. 15 restate the master's header byte for byte; the two Tribunal
dummies differ only in the unused interior grid field. They change nothing in
game: `Store<ESM::Cell>::load` overwrites only `mName` and `mData` on an
existing cell and `Cell::postLoad` appends the plugin's reference context to
`mContextList`, so an override with no references adds none and hides none
(`apps/openmw/mwworld/store.cpp:643-693`,
`components/esm3/loadcell.cpp:187-192`, openmw-0.51.0 f4bec414). (3) There is
no stray live duplicate: no exterior grid carries two live cell names, and no
live English-named interior shares references with a Spanish-named one. (4) A
sweep of all 1326 live cell names for English words returns only Spanish false
positives (Interior, Exterior, Plaza, Canal), so no cell name in the tree is
left untranslated.

Decision: no cell is renamed and no deletion record is added; the 92 and the
17 stay exactly as they are, and DECISIONS 162's two open groups are closed.
A cell whose English name is a bare proper noun (a Nordic barrow, a Dunmer
ruin, a settlement) keeps that name in Spanish; only a name with a generic
head noun is translated. Separately, the casing item recorded in run 21 is
settled by the tree's own convention: cell names are title case and the
`de(l) + title-holder` shape keeps its capital (`del Ashkhan`, `del
Gobernador`, `del Rey`, `del Canónigo`), so the cell stays "Vivec, Oficinas
del Canónigo" and the seven prose lines that named it in lower case now carry
it verbatim.

Rejected: deleting the 17 empty overrides as no-ops (the same tidying
DECISIONS 162 withdrew for the deletion records, and an unverifiable change to
the plugin's record set for no player-visible gain); lowercasing the cell to
"Vivec, Oficinas del canónigo" to match the prose (it would put cell names on
the prose register and break with every other title-holder cell name);
recasing "las oficinas del Censo e Impuestos" in two Seyda Neen lines to match
its cell (the English prose is plural and lower case there too, so the Spanish
is following its original).

Consequences: 7 dialogue fields edited in 2 files
(`31_Dialogue/2882_Mehra_Milo.json` x6, `31_Dialogue/2063_pequeño_consejo.json`
x1); no cell record touched, `rename_cell.py` not needed. Two STATUS deferred
items removed ("English-named cell files", "Cell casing"). Evidence in
`tmp/cells/` and `scratch/20260911-cells-report.md`.
`sh scripts/pass6/checks.sh` all passed.

Status: applied.
