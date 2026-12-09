# Tamriel Rebuilt cell names: brief (2026-12-01)

plan/261126-1044/C15, the cell-names pass, for the `tamriel-rebuilt` layer
(TR_Mainland). Each item is one cell name that Mainland's English adds and
no master or Tamriel_Data spells. A Spanish answer becomes one row of
the layer's `cell-names` table, which the pack writes to
the layer's `.cel` (DEC-0634, TOOL-0635, TOOL-0686). The records keep
every English name; the player sees the row's Spanish on the door, the
map and the loading screen.

Read `docs/GUIDELINES.md` first: "No calques", "Variety", "Context before
interpretation" and "Names". Then read the "Cells" and "Names" sections of
`docs/DIGEST.md`, and DEC-0014, DEC-0031, DEC-0129, DEC-0187, DEC-0236,
DEC-0333, DEC-0631 and DEC-0674 in `docs/DECISIONS.md`. This brief says
what this pass translates; those entries say what every cell name must
respect. The owner's rulings of 2026-12-01 that bind cells (Q30, Q39,
Q40 to Q46, Q48 of that day's owner questions) are written into the rules
below.

## Why this pass comes first

Prose, topic ids, keys and signs that name a place take its cell's words
(DEC-0014, DEC-0333). So the cell rows settle, once, the words that
Mainland's later passes copy: the keys and names held in
`c14-tr-places`, the Activators (banners and waymarkers), the quests, the
topics and the books. A cell word chosen here spreads to every line that
names the place, so choose it as the word the place will keep.

## The input

A chunk is a JSON list of items of type `cells` (`tools/mods/cells.py`,
TOOL-0686). Every cell of one site (the name before its first ", " or
": ") sits in one chunk; a large site is cut by its next part.

- `id` and `en` are the English name exactly as the mod spells it. The key
  never changes: only the Spanish shows.
- `es` is what the chain shows now: the English, until a row exists.
- `parts` lists each ", " part that the chain's tables already show in
  Spanish, with every form they show (core's "Lower Level" is "Nivel
  Inferior"). The `cell-names` gate fails a part shown otherwise
  (TOOL-0650).
- `applied_names` lists the chain's cell rows that share a rare word with
  this cell. `term_reasons` lists the settled terms the English matches.
- `context`: `kind` (interior, exterior or region), `doors_in` and
  `doors_out` (the cells whose doors lead in, and where its doors lead),
  and `npcs` (each placed NPC's id, name, sex, class and faction: the
  keeper of a shop).
- `meta`: copy it into your entry unchanged.

When a run is prewritten (`python3 -m tools.mods.cells prewrite`), each
entry already holds a draft from core's part forms and patterns, and its
note says which first part it left English (a name only if the rules
below keep it: a ship of real words translates), which parts a pattern
filled, and which it left English "to translate or keep". Check every
part the note names, then replace the note: apply fails one that still
starts "prewritten:" (TOOL-0691).

For more, run `just ctx` on an NPC the item names, and `just term <English
or Spanish>` for a settled rendering. `rg` on
`layers/core/tables/cell-names.tsv` shows how core renders a cell word;
`rg` on `layers/tamriel-rebuilt/tables/names.tsv` and
`layers/tamriel-data/tables/names.tsv` shows what the chain already calls
the place in a key, a book or a sign. `rg -F` on the English in the
Mainland dump (`tmp/tamriel-rebuilt/source/8ddb2c8c7df7a4e1.json`) finds
the lines and scripts that name the cell.

## Out of scope

- A cell or region a master spells: core's row decides it, and a Mainland
  row for it never shows (`tools/tree/cell_names.py#mod_lasting`).
- Tamriel_Data's regions and cells: they are TD's rows, a pass of their
  own. Factions adds no cell of its own.
- The developer holding cells, `TR_HOLD_*` and `T_Test_Wolli`: no row
  (owner, Q45; DEC-0662 widened to cells). `strings list` leaves out
  both (`tools/mods/names.py#NO_ROW_CELLS`), and the `cell-names` gate
  fails anything that leads a player into a `TR_HOLD_` cell (TOOL-0689).
- Keys, signs, prose, topics and books that name a cell: later passes copy
  this pass's words.

## What to write

Answer every item. An answer equal to the English writes no row, so give
it only for a name the rules below keep, and say why in `note` ("kept:
...").

### Which names stay English: the one test

Find the cell's proper element: what is left once the generic head nouns
("Keep", "Mine", "House", "Tomb") are taken off. Then:

1. Two or more written words of real English: a descriptive name.
   Translate its real words and keep any proper word in it (owner,
   2026-11-29; C14 brief, "Proper nouns and coined names"): "Old
   Ebonheart" is "Vieja Ebonheart" (TD term `old-ebonheart.place`), "Port
   Telvannis" "Puerto Telvannis", "Mount Annu" "Monte Annu" (core's "Monte
   Kand"), as core's "Raven Rock" is "Roca del Cuervo". "Isle of Arches",
   "Lake Dolosamsi", "Ebon Tower", "The Whispers", "Withering Murk" and
   "Boethian Falls" go the same way.
2. One written word that is a simple real word Spanish has (no compound
   inside it): the Spanish word. "Leviathan Keep" is "Torreón Leviatán"
   (owner, Q44; DEC-0031's first rung).
3. One written word glued from two English words, whether or not a
   dictionary lists it, or a coinage: it stays as written. "Wavebreaker
   Keep" is "Torreón Wavebreaker", and so "Torreón Windbreaker", "Nivalis,
   Torreón Icebreaker", "Torreón Sulfurwatch" (owner, Q44), as "Firewatch",
   "Riverkeep", "Fuerte Ancylis", "Fuerte Umbermoth" and core's "Fuerte
   Frostmoth" and "Túmulo Bloodskal" keep theirs.
4. A lore, Dunmer, Daedric or Argonian name stays, even one that looks
   like an English word: settlements and ruins ("Narsis", "Necrom", "Almas
   Thirr", "Bal Foyen", "Akamora", "Ald Iuval", "Bushipananit"), short
   cave names ("Sulk", "Git", "Sad": read `context` before you take one for
   English), and kept lore words ("Nirthfly", "Tantha", "Dreugh",
   "Kwama"). A bare proper noun keeps its English and gets no row
   (DEC-0187).

Core's rows that translated a glued name ("Ghostgate" "Puerta Espiritual",
"Weepingbell Hall", "Godsreach", "The Wailingdelve") stay as core has them
where Mainland shares a part, but they are no model for a new name: Q44
chose rule 3. A ship follows DEC-0674 instead (see "Ships").

A person's name stays as the person's `names` row gives it, a byname
included: "Choza de Yrgjol Puño de Acero" (owner, Q39). "Elden Root" is
"Eldenroot" (TD term `elden-root.place`).

### What translates

- A generic head noun is translated, head first, and the proper element
  follows with no "de" where core does so (DEC-0631): "Mina Abaelun",
  "Gruta Akimaes", "Cueva Koal", "Tumba Ancestral Alas", "Plantación
  Arano", "Feudo Ramoran", "Campamento Ahemmusa", "Monasterio Holamayan".
  A possessive takes "de": "Granja de Alof", "Choza de Fevila Bethrano",
  "Casa de Aryni Orethi", "Yurta del Ashkhan".
- "Fort X" is "Fuerte X", "X Legion Fort" "Fuerte de la Legión X", with a
  capital F wherever X is the fort's own name (term `fort.legacy`):
  "Fuerte Ancylis", "Fuerte de la Legión Windmoth".
- A business or building named in real words is translated, as core's
  taverns and clubs are: "El Guar Alado", "Club del Muro Sur", "Club del
  Shalk Negro". So "Narsis, Ruddy Eggs Exports" takes Spanish words; its
  ledger, "Libro de cuentas de" plus this name, follows (STATUS, C14 wave
  3).
- A place keeps an English "The" as a Spanish article, as core's
  "Norenen-dur, El Lamento Profundo" does: "The Whispers", "The Grey
  Lodge", "The Inn Between", "The Space Gone Missing". Ships do not (next
  section).
- An arena is "Coliseo" (term `arena.place`, DEC-0296): "Narsis, Arena" is
  "Narsis, Coliseo", as core's "Vivec, Coliseo"; "Narsis, Arena: Pit"
  "Narsis, Coliseo: Foso" and "Holding Cells" "Celdas". So "Farasimayn,
  Arena" and "Kaladryon, Arena" too.
- "Raathim Ancestral Tomb, Lichgate" is "Tumba Ancestral Raathim, Puerta de
  los Muertos": the door's words (`names.tsv` Door "Lichgate", "Puerta de
  los muertos"), in the cell's title case.
- The Fortuna, the Narsis casino, keeps its article: "Narsis, El Fortuna",
  "Narsis, El Fortuna: Hotel" and so on, as core's "Mournhold, El Guar
  Alado" (STATUS, C14 wave 1; DEC-0674). It is the one exception to the
  ship rule below (owner, Q41).

### Ships

DEC-0674 rules: a ship named with real English words takes Spanish words,
capitalized as a proper name; a personal, lore or made-up name stays; the
prefix "TEM" stays.

- A ship cell drops an English "The" (owner, Q41): "The Black Isle:
  Cabin" is "Isla Negra: Camarote", "The Ghostly Lady: Upper Deck" "Dama
  Fantasmal: Cubierta Superior". Prose later says "el Isla Negra", "el
  Dama Fantasmal" (DEC-0674).
- Settled names: "TEM Tremor March" is "TEM Marcha del Temblor"
  (DEC-0674; its log, key and topic already say so); "Glinting Moth"
  "Polilla Centelleante"; "Brazen Maiden" "Doncella Atrevida" (owner, Q40);
  "TEM Saber of the Straits" "TEM Sable del Estrecho", capital E (owner,
  Q30 and Q46); "Bufflehead" "Pato Monja" (its applied "Bitácora del Pato
  Monja").
- Kept: "TEM Prince Helseth", "TEM Princess Morgiah", "TEM Emperor
  Antiochus", "TEM General Symmachus", "TEM Chrysanthippus", "TEM Tantha",
  "Dynatos", "Paruddma", "Nirthfly".
- Translate by DEC-0674: "Eternal Voyager", "Whispered Tenet", "Robed
  Warden", "TEM Predator's Gold", and the one-word real-word ships
  "Exodus", "Narcolepsy", "Quadrille", "Antirrhinum", "Zirconia" (rule 2
  above).
- Kept as glued coinages (owner, 2026-12-01; DEC-0674): "TEM Ashrunner",
  "TEM Ghostrunner", "TEM Icerunner".
- A ship cell takes the part its English spells, so ships split two ways.
  "Lower Deck" and "Upper Deck" are "Cubierta Inferior" and "Cubierta
  Superior"; "Lower Level" and "Upper Level" are core's "Nivel Inferior"
  and "Nivel Superior", which the part gate holds, even on a ship (core's
  "Grytewake, Nivel Inferior"). So "Brazen Maiden: Lower Level" is
  "Doncella Atrevida: Nivel Inferior", though its journal says "lower
  hold". A script's `PositionCell` to "The Brazen Maiden: Lower Level"
  names no cell (a slip in the mod; cell values stay English, DEC-0634):
  it is no item.

### Core's cell words

Each word below is settled: by core's rows, a term or a ruling. Take it
letter for letter. The `cell-names` gate fails a shared part that differs
from core's (TOOL-0650), so for the parts it is not a preference.

| English | Spanish | Source |
|---|---|---|
| Lower Level, Upper Level | Nivel Inferior, Nivel Superior | core rows; "Lower"/"Upper" alone too |
| Cabin (ship) | Camarote | core "Columbrete-Élfico, Camarote" |
| Hold (ship); Deck; Lower/Upper Deck | Bodega; Cubierta; Cubierta Inferior/Superior | core prose says both |
| Shrine; Inner/Outer Shrine | Santuario; Santuario Interior/Exterior | core rows; DEC-0129 for an Imperial Cult shrine |
| Guard Tower; Eastern Guard Tower | Torre de Guardia; Torre de Guardia del Este | core "Balmora, Torre de Guardia del Este" |
| Tower, Towers | Torre, Torres | core |
| Keep | Torreón | core "Hlormaren, Torreón"; Firemoth layer "Firemoth, Torreón" |
| Fort X; X Legion Fort | Fuerte X; Fuerte de la Legión X | term `fort.legacy`; core "Fuerte de la Legión Buckmoth" |
| Garrison | Cuartel ("Cuartel de la Legión X") | core "Ebonheart, Cuartel de la Legión Hawkmoth", "Ebonheart, Cuartel de la Guardia Imperial"; DEC-0129 |
| Foreign Quarter; a city Quarter | Cuartel Extranjero; Cuartel | core "Vivec, Cuartel Extranjero"; DEC-0631 |
| Quarters (living); Private Quarters | Aposentos; Aposentos Privados | DEC-0631; core rows |
| Guard Quarters | Cuarteles de la Guardia | DEC-0631; core "Ald-ruhn, Cuarteles de la Guardia Arobar" |
| General Quarters | Barracones in a fort; Aposentos Comunes elsewhere | DEC-0129: core "Fuerte Frostmoth, Barracones", "Sadrith Mora, Aposentos Comunes Tel Naga" |
| Barracks | Barracones | core rows |
| Apartment, Apartments | Apartamento, Apartamentos | owner, Q42 ("Narsis, Apartamento de Ahdishni"; "Apartamentos Inferiores") |
| Tent | Carpa | TD term `tent.object`; owner, Q43 ("Carpa de Alayepi", "Campamento Hunza, Carpa Comunal") |
| Manor | Feudo | term `manor.legacy`; core "Feudo Arvel", "Balmora, Feudo Hlaalo" (Mansión is Mournhold's alone) |
| House (of a person) | Casa de X | core rows |
| Shack; Slave Shack; Storage Shack | Choza; Choza de Esclavos; Choza Almacén | DEC-0631; core rows |
| Hut | Cabaña | DEC-0631 |
| Ancestral Tomb | Tumba Ancestral X | core rows |
| Mine; Egg Mine | Mina X; Mina de Huevos X | core rows; DEC-0631 |
| Grotto, Cave, Cavern | Gruta X, Cueva X, Caverna | core rows; DEC-0631 |
| Cave Dwelling | Casa-Cueva | DEC-0631 |
| Plantation | Plantación | core rows |
| Farmhouse; Farm | Granja ("Casa" inside a farm's cells); Granja | Mainland terms `farmhouse.place`, `farm.place`; core "Granja de Alof" |
| Estate | Finca | Mainland term `estate.place`; core "Finca del Factor" |
| Residence | Residencia | Mainland term `residence.place`; core "Vivec, Residencia Hlaren" |
| Vault | Bóveda | Mainland term `vault.place`; DEC-0631 (a bank stays "Banco", as core's "Telvanni, Banco") |
| Measurehall | Casa de la Medida | Mainland term `measurehall.place` |
| Hetman | Cacique, a woman Cacica | core term `hetman.title`; title case in a cell ("Casa del Cacique Llothro") |
| Camp; Yurt | Campamento; Yurta | core rows |
| Tradehouse | Taberna de X | term `tradehouse.legacy` |
| Cornerclub; Club | Club X / Club de X | core "Club del Muro Sur" |
| Inn; Hostel | Posada; Hostal | core "Posada Ald Skar", "Hostal del Consejo" |
| Guild of Fighters, Guild of Mages | Gremio de Luchadores, Gremio de Magos | core rows |
| Morag Tong Guildhall | Sede de la Morag Tong | core row |
| Census and Excise Office | Oficina del Censo e Impuestos | core row |
| East Empire Company | Compañía del Imperio del Este | core rows |
| Temple; Chapel | Templo; Capilla | core rows |
| Propylon Chamber | Cámara del Propylon | core rows |
| Chamber(s) | Cámara(s); a person's private Chambers "Aposentos de X" | core rows |
| Hall (a room in a ruin); Hall (an institution) | Salón; Sala | DEC-0631 |
| Halls | Salones | core rows |
| Dome | Cúpula | DEC-0631 |
| Lair | Guarida ("Queen's Lair" "Guarida de la Reina") | DEC-0631; core rows |
| Underground | Subterráneos | DEC-0631 |
| Sewers | Alcantarillado | core rows |
| Catacombs | Catacumbas | core row |
| Lighthouse | Faro | core "Seyda Neen, Faro" |
| Prison | Prisión | core rows |
| Basement; Cellar | Sótano | core rows; core prose renders cellar "sótano" |
| Storage; Warehouse | Almacén | core rows |
| Entrance; Entry | Entrada | core rows |
| Entrance Hall | Vestíbulo | Mainland row "Diario de Potelie Sincel: vestíbulo", named from "Old Ebonheart, Guild of Mages: Entrance Hall" |
| Antechamber | Antecámara | core row |
| Wing; West Wing | Ala; Ala Oeste | core rows |
| Sanctum | Refugio | core "Mamaea, Refugio del Despertar" |
| Burial (a tomb room) | Enterramiento | core "Urshilaku, Enterramiento Astral" |
| Ruins; a Dwemer ruin exterior "X Ruin" | Ruinas; "X, Ruinas" | core rows; DEC-0236 ("Nchulark Ruin" is "Nchulark, Ruinas") |
| Outpost | Puesto Avanzado | core "Ald Velothi, Puesto Avanzado" |
| Office | Oficina | core rows |
| Council Club | Club del Consejo | core rows |
| Courtyard | Patio | core rows |
| District | Distrito | core rows |
| Monastery; St. | Monasterio; San/Santa | core "Monasterio Holamayan", "San Delyn" (DEC-0030) |
| Shipwreck; its adjective | Naufragio + its own adjective | DEC-0631; core "Naufragio Abandonado" |

A shop cell names its keeper's trade after a colon, in the keeper's gender
(DEC-0631, DEC-0333): Trader "Mercader", Pawnbroker "Prestamista",
Enchanter "Encantador" (a woman's "Encantadora"), Clothier
"Ropero/Ropera", Fine Clothier "Ropera Exquisita", Alchemist
"Alquimista", Smith "Herrero/Herrera", Outfitter "Camisero/Camisera",
Healer "Sanador/Sanadora", Armorer "Armero/Armera", Bookseller
"Librero/Librera", Apothecary "Apotecario/Apotecaria", Weaponsmith
"Forjador de Armas" (DEC-0631). Read the keeper in `context.npcs` before
you choose the form.

### New cell words

Mainland repeats words core's cells never use. The orchestrator settles
the recurring ones as Mainland terms between waves, so they reach
`term_reasons`; until then, follow the reasoning here and add a "coins:"
note.

- Spire is "Aguja" (core's prose). Pass is "Paso" (a road through
  mountains). Tunnels "Túneles", Depths "Profundidades", Docks "Muelles".
- Watchtower follows core's "Dagon Fel, Torre de Vigilancia" (Watch
  Tower): "Southern Watchtower" is "Torre de Vigilancia del Sur", as "Torre
  de Guardia del Este". A "Watch" that is a lookout point is core's
  "Mirador" ("Mirador de Thormoor").
- Caravanserai is "Caravasar", the Spanish word for it (DEC-0031).
- Lookout, Crossing, Hideout, Spa, Distillery, Lodge, Gatehouse, Smithy,
  Consulate, Waterfront: the real Spanish word (DEC-0031), one per English
  word across the chunk.
- Family in "First Family Manor", "Second Family Tomb" is the Hlaalu rank
  of a lineage: "Primera Familia" keeps its capitals, as TR's "Fundamentos
  de la Primera Familia".

`tmp/batches/c15-tr-cells.new-words.tsv` counts every capitalized word
Mainland's cells use that no core cell does.

### Form

- Title case: every content word capitalized, articles and prepositions
  lower case except at a part's start ("Naufragio Abandonado, Nivel
  Inferior", "Tumba Ancestral Raathim, Puerta de los Muertos"); "de(l) +
  title-holder" keeps its capital ("Casa del Cacique Llothro") (DEC-0187).
  Unlike an object name, a cell capitalizes a demonym too, as every core
  cell does: "Mudan, Puesto Dwemer Perdido", "Molag Mar, Saetring el
  Nórdico: Herrero".
- The comma format: "<Lugar>, <Parte>", a sub-room after a colon, as the
  English has it: "Mournhold, Palacio Real: Salón del Trono" (DEC-0236).
  Keep the English's comma and colon positions, so siblings share their
  prefix on the map. Ship cells keep their colon ("Brazen Maiden: Cabin")
  or comma ("Robed Warden, Lower Deck") as Mainland spells them.
- Natural order inside a part ("Ala Derecha del Feudo Venim", not "Feudo
  Venim Ala Derecha"). Where core restructured an English part into two
  Spanish parts ("Vivec, Arena Storage" is "Vivec, Coliseo, Almacén";
  "Koal Cave Entrance" "Cueva Koal, Entrada"), follow the same shape for
  the same English. The part gate does not judge a cell split otherwise
  (TOOL-0650), so the verifier checks these by eye.
- One place, one name (DEC-0014): every cell of a site starts with the
  same Spanish prefix, and no two cells show one name; the `shown` rule
  fails a repeat.
- The `.cel` is Windows-1252: no character outside it, no tab, no space at
  an end.
- No width budget: a cell name clips in no list.

### Notes

A `cell-names` row has no note, and apply fails an entry that carries
`rationale` (TOOL-0686). Put every reason in `note`, which serves this run
only. Start it with:

- "kept: <reason>" for an answer equal to the English (rules 3 and 4,
  a kept ship). An English answer with any other note fails apply. Such a cell is recorded in the keep file
  `cell-names-kept` (cell, note), which apply writes from the note
  (owner, Q48; TOOL-0689); `strings list` then reports the cell as
  `kept`.
- "held: <question>" for a cell that waits on an owner call; answer it
  with its English, which writes no row and no kept row.
- "coins: <English word> = <Spanish>" for a new recurring cell word.
- "follows: <record>" when the answer binds a key, sign, book or topic
  already in a `names` row or a later chunk (the places and Activator
  chunks re-extract after this pass).
- "unseen?:" for a cell no door, travel line or script seems to reach.

## Topic links

No item is a dialogue line, so no item carries `links`. A cell word that
is also a topic id still matters (DEC-0129): a cell word must not paint a
wrong topic in every line that will name the place. Say in `note` when a
word you chose is a core or Mainland topic id.

## Output

One entry per input item, in order: {"type", "id", "field", "es_new",
"note", "meta"}, with `meta` copied from the input. Write the file with
python3 (json.dump, ensure_ascii=False), then run the chunk's dry run
(`nix develop -c just batch-apply-dry tamriel-rebuilt <file>`); it must
pass.

## What the verifier checks

- Every item answered; English kept only under rules 3 and 4, for a kept
  ship, or for a held cell, each with its note.
- Each shared part takes core's Spanish; each word in the table above
  takes its form; each term and ruling is followed.
- Title case, the comma and colon positions of the English, natural word
  order, a shop's trade in the keeper's gender.
- Ship cells have no article, save "Narsis, El Fortuna"; a ship's "Level"
  is "Nivel", its "Deck" "Cubierta".
- Siblings share one prefix; no two cells show one name.
- No calque: no English word order ("Hlaalu Tesorería"), no "de" chain
  where core puts the name after the head ("Mina Halit").
- Consistency across the chunk: one English cell word, one Spanish word.
- No note still starting "prewritten:"; no English word left after the
  first part (the dry run fails one the chain's rows always translate,
  such as "Lower" in "Robed Warden, Cubierta Lower", but not one no row
  has, such as "Hold", nor a first part such as "Robed Warden").
- No `rationale` field; the dry run passes.

## The run's order

These steps are the orchestrator's, not the writers'. Each wave runs as
docs/DEVELOPMENT.md#a-batch-run says, with `--layer tamriel-rebuilt
--kinds cell`.

1. In the brief's commit: Mainland term `apartment.place` ("Apartamento",
   Q42), and the copy of the new-words list to
   `tmp/batches/c15-tr-cells.new-words.tsv`. The ship's Weapon row "Sable
   del Estrecho" and its `proper-nouns.tsv` row are in, with Q30's commit.
2. Before launch: the `TR_HOLD_` prefix rule (Q45: no row, the gate fails
   if a door or a player-moving script reaches one, script
   TR_m3_MaesabunMummySurprise pinned in `hold-keep`) and the
   `cell-names-kept` keep file (Q48: apply writes kept cells there, `list`
   reports them as kept, the gate fails a stale row). Both are in
   (TOOL-0689).
3. A pilot of a few chunks (Narsis, Old Ebonheart, the ships and a camp)
   runs first; its "coins:" notes become Mainland terms before the rest.
4. The rest runs in waves; each wave's new words are settled before the
   next.
5. After the last wave: TD's regions, then the places chunks and the
   Activators, re-extracted so they carry the cell rows; the Brazen Maiden
   topic and the held book "Search Warrant: Brazen Maiden" take "Doncella
   Atrevida" (Q40).

## Tamriel_Data

The same pass for `tamriel-data`, prepared on 2026-12-09 as run c15-td
(`tmp/runs/c15-td-1-999.args.json`, 3 chunks, 82 items). Each answer
becomes a row of TD's `cell-names` table, which the first apply
creates. The dry run is
`nix develop -c just batch-apply-dry tamriel-data <file>`. What differs
from Mainland:

- Most items are regions (type `Region`). They have no door context: a
  region's name shows on the map and in the HUD as the player crosses it.
  Follow core's region rows (`layers/core/tables/cell-names.tsv`):
  "Región de (la/las) X", the article the Spanish place name takes
  ("Región de la Costa Amarga", "Región de Molag Amur"); a glued or
  coined English place word core keeps stays ("Región de las Ashlands",
  "Región de las Grazelands"); a place word core or a layer term already
  translates takes that Spanish. A region whose English has no "Region"
  ("Padomaic Ocean", "Sea of Ghosts", "Telvanni Isles") gets none.
- TD is a shared master: a region of Cyrodiil, Skyrim, Hammerfell or
  High Rock is named as those provinces' own projects' places are in TD's
  terms and names; `just term` before coining.
- Settled terms bind, among them `boethiah-s-spine.place` and
  `old-ebonheart.place`.
- The six cells T_Banish, T_BanishTemp, T_Gallery, T_GazeOfVeloth,
  T_ScriptHolder and T_Wabbajack are developer cells whose names are ids:
  answer "kept:" with that reason.
