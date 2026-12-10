# Tamriel Rebuilt remaining fields: brief (2026-12-10)

plan/261126-1044/C21: every shown field of the TR set that no earlier
pass took, so that `mod-coverage` passes on all three layers once C20's
books are in. Measured 2026-12-09 on the builds of 20:07
(`python3 -m tools.mods.strings list --layer <layer> --counts`, all
reasons, and `tmp/tamriel-data/checks/20261210T010909.442886Z/<layer>:mod-coverage.stdout.log`).

Outside books, what is left is small. This brief covers its translated
part:

- the `tamriel-data` layer (Tamriel_Data.esm): the `description` of 13
  classes and 21 races, and the plugin header's `description`;
- the `tamriel-rebuilt` layer (TR_Mainland.esm): the header's
  `description`;
- the `tamriel-rebuilt-factions` layer (TR_Factions.esp): the header's
  `description`.

The rest of C21 is no batch: see "Not in this run". Books are C20's
(`docs/briefs/20261209-c20-books-brief.md`). Every name, cell, region,
rank, line, journal and literal already resolves: the lists give no
`new`, `changed`, `stale`, `unsplit`, `voice` or `renderings` string of
another kind, and `--topics-unnamed` gives none. The TR set adds no
GameSetting, MagicEffect, Skill, Birthsign or Region text left open.

Every item is new: `es` is empty, and you write the whole Spanish text.
Read `docs/GUIDELINES.md` first, "No calques" and "Variety" before the
rest, then the "Register" and "Names" sections of `docs/DIGEST.md`.
This brief adds only what those and the run's prompts do not say.

## How to use an item

- **`en`** is the whole English field. Read it all before you write.
- **The record's name** is settled (C14). The class names and race names
  are rows of `layers/tamriel-data/tables/names.tsv` ("Cazarratas",
  "Corredor de bolsa", "Cortesana", "Hombre sabio", "Terionauta",
  "Cazagatos", "Caballero de la Lámpara"; "Ogro", "Ribereño", "Orco de
  Malahk", "Elfo marino", "Gigante de las colinas", "Confineño"). A
  description that names its own class or race uses that row's Spanish,
  in prose case: lower case for a class or people ("los cazarratas",
  "los ribereños"), as DIGEST "Names" sets.
- **`term_reasons`** match a word, not a sense. A term of another sense
  does not bind: write what the text means, and say "term: <id>, another
  sense" in `note`. Run `just term <word> --layer tamriel-data` for a
  people, place or era the item names and the reasons do not cover.
- **`protect` is empty** and no item carries `links`. The engine parses
  no topic in a description or a header: no `@form#` marker, no link
  row.

## Rules per kind

### Class descriptions (13, TD)

The class menu shows a description only for a playable class, and none
of TD's is playable (no `PLAYABLE` flag in the pinned source). Core
translated its own NPC classes' descriptions all the same
(`layers/core/plugins/Morrowind (es)/03_Class.json`), so these follow
core:

- A developer's note follows core's shape for the same note. "Travel
  Service NPC" is core's "Servicio de Viaje NPC" (Gondolier,
  Shipmaster). "NPC banker used in multiple provinces" reads "NPC
  banquero de uso en varias provincias"; a note that opens "NPC class."
  keeps "Clase de NPC." and then the prose.
- A full description is plain encyclopedic prose in the present, third
  person plural, as core's ("Los arqueros son luchadores
  especializados..."). No calque of the English's "are often found":
  write what a Spanish encyclopedia would.
- `T_Glb_Courtesan` ("\"Courtesan\" is a fancy word for \"prostitue\"")
  is a developer's joke. Translate it plainly, typo fixed (DEC-0058):
  "«Cortesana» es una forma elegante de decir «prostituta»." Use the
  quotes core uses for a word named as a word.
- A typo in the English ("practioners") is written right in Spanish
  (DEC-0058); say so in `note`.

### Race descriptions (21, TD)

None of TD's races is playable either; translate them for the same
reason. They are short lore entries, the register of core's race
descriptions (`layers/core/plugins/Morrowind (es)/*_Race.json`): read
core's Khajiit and Argonian entries before the first one.

- Khajiit breeds are lower case and invariable in running text ("los
  cathay-raht", "los ohmes-raht", "un suthay"; term `cathay.people`).
  The race's own name is "Khajiit" (core's), so a description of a
  breed calls the people "los khajiitas" where the English says "the
  Khajiit".
- The four T_Els_ entries that share sentences ("Khajiit of all breeds
  have a weakness for sweets, especially the drug known as skooma.",
  "Many Khajiit disdain weapons in favor of their natural claws.", "They
  make excellent thieves due to their natural agility and unmatched
  acrobatics ability.") say each shared sentence one way, punctuation
  included (DEC-0077). Take core's Khajiit wording where core's race
  entry has the same sentence.
- Moons: "Masser" and "Secunda" stay; "waxing", "new" and "full" are
  "creciente", "nueva" and "llena".
- Settled names the entries use: the Akaviri Potentate as an era is "el
  Potentado akaviriano" (DEC-0046); "the Reach" and "Reachmen" follow
  TD's `names` row "Confineño" and its place term; "Sea Elves" and "Fish
  Elves" follow the race row "Elfo marino"; "Wild Elves" and the Ayleids'
  "Five Citadels" take their terms if `just term` finds them, else a
  "name:" note.
- Fix the English's slips and say so in `note` (DEC-0058): "poses
  greater posture" (T_Els_Cathay), "spiritural" (T_Val_Imga), "Malakh"
  for "Malahk" (T_Mw_Malahk_Orc), the unclosed parenthesis of
  T_Pya_SeaElf, the comma splice "learning, Masters" (T_Cyr_Ayleid).
- Abilities named in the text ("resistance to shock magic", "Restoration",
  "Mysticism", "alteration", "unarmored combat") take core's skill and
  school names (Restauración, Misticismo, Alteración, Sin armadura...).

### Header descriptions (1 per layer)

The launcher shows the header's description; it holds at most 256
bytes, and the dry run refuses more. The rule follows Patch for
Purists' and Expansion Delay's headers (`layers/pfp/plugins/Header.json`,
`layers/expansion-delay/plugins/Header.json`):

- Translate the English's content in one or two short sentences, keep
  the version string letter for letter ("v. 26.11a", "Version 26.08"),
  and keep `\r\n` breaks where the English has them.
- Say it is the Spanish overlay of that plugin, which loads after the
  English one.
- Never point Spanish players to the English mod's bug tracker for our
  text; the Nexus page address ends the description where it fits, as
  PfP's does.

## Output

As the prompt says, with `meta` copied unchanged. `rationale` only where
a departure needs a stored note. Open `note` with "name:", "term:",
"keeps:", "tooling:" or "open:" where those words apply.

## What the verifier checks

- The record's own name is the `names` row's, in prose case.
- No calque, no usted, plain encyclopedic register; a developer's note
  in core's shape for the same note.
- The shared Khajiit sentences read one way across the four entries,
  and as core's where core has them.
- Breeds, eras and places follow their terms and rows; skills and
  schools take core's names.
- Every English slip the item fixes is named in `note`.
- A header description fits 256 bytes, keeps the version string, and
  follows the rule above.

## Running the pass (orchestrator)

1. Wait for C20's TD runs to finish applying: a C21 run on TD shares
   its layer's store and journals.
2. Runs, writer opus (DEC-0051), verifier opus, each its own workflow:
   - `just run prepare c21-fields-td 1 999 --layer tamriel-data --kinds
     description --brief <this brief> --what "class, race and header
     descriptions"`: 35 items, about 2,050 English words, 1 chunk.
   - `just run prepare c21-fields-tr 1 999 --layer tamriel-rebuilt
     --types Header --kinds description ...`: 1 item, 1 chunk.
   - `just run prepare c21-fields-trf 1 999 --layer
     tamriel-rebuilt-factions --types Header --kinds description ...`:
     1 item, 1 chunk.
3. `just run finish` then each run in turn (docs/DEVELOPMENT.md#a-batch-run),
   one commit per run, each ending in its `RUN-A###` token.

## Not in this run

These hold `mod-coverage` short of zero and need a table, layer or tool
edit, not prose:

- **Header author, all three layers** (`header author does not fit`):
  TD's "Cross-Project Coordination" is 26 bytes, TR's and Factions'
  "Tamriel Rebuilt Team" 20, and our credit pushes each past 32. Each
  needs a `[mod] author` in its `layer.toml`, as PfP's "Half11, traducido
  por danneu" (owner, 2026-10-24), within 32 bytes: "TR Team, traducido
  por danneu" (Mainland, Factions) and "TD Team, traducido por danneu"
  (TD).
- **`T_ScTest_TopicsTR3`** (TD, `split topic with no recorded
  destination`): TD's test script calls AddTopic for "business" and
  "hire guards", both topics core splits by master. Two rows of a new split-topics table
  in tamriel-data's tables, one per topic, keyed on
  the script's record.
- **Dovor Oren** ("asuntos" and "negocio") and the **27 Mainland Hello
  lines** were tool gaps, fixed by TOOL-0767 and TOOL-0766.
