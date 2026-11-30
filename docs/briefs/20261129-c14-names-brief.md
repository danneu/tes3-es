# Tamriel_Data object names: brief (2026-11-29)

plan/261126-1044/C14, the names pass, starting with the `tamriel-data`
layer. Each item is one English object name of Tamriel_Data (TD) and
kind, with every record that shows it. The answer becomes one row of
TD's `names` table, which every one of those records takes (TOOL-0649,
TOOL-0659). Mainland and Factions inherit the row, so a name is
translated once for the whole Tamriel Rebuilt set.

Read `docs/GUIDELINES.md` first: "No calques", "Variety" and "Names"
above all. Then read the "Names" and "Terms" sections of
`docs/DIGEST.md`. This brief says what this pass translates; the
guidelines say what every name must respect.

## The input

A chunk is a JSON list of items of type `names`:

- `id` is `<kind>:<English>`. The kind is the record type, and for an
  NPC also its sex (`Npc:female`, `Npc:male`).
- `en` is the English name exactly as TD spells it, a space at either end
  included.
- `records` lists every record that shows the name. Each has its `key`
  and `context.source`: the record without its text (mesh, script,
  effects, race, class, faction, inventory, rank names). Read them all
  before you choose: one name can cover a candlestick and a lantern, or
  thirty plant containers.
- `twins` lists core's records with the same English words, with their
  Spanish.
- `term_reasons` lists the settled terms the English matches, with their
  reasons.
- `shared`, when present, is what the name shows with no TD row: an
  ancestor's row, or core's one rendering, or `renderings` when core
  gives two.
- `row` is TD's current row, if any. `others` are records of the same
  name that the row does not decide.

Run `just ctx <type> <record id> --layer tamriel-data` for a record's full
context, and `just term <English or Spanish>` for a settled rendering.
`rg` on `tmp/core/aligned.tsv` shows how core renders a word in names
and prose.

## Out of scope

- Names a `names` row keeps in English as `unseen:` (DEC-0662,
  TOOL-0661, TOOL-0663). They never reach a chunk.
- Names that already resolve: an own entry, a parent partner, or core's
  one rendering of the same English and kind (TOOL-0649). They never
  reach a chunk either.
- Topic ids, faction rank names, book text, descriptions, script
  literals and cell names. Other passes own them.

## What to write

Translate every item. An item returned empty, or left in English with no
reason below, is not done.

### Reuse core first

1. Run `just term` on the whole name and on each content word. A settled
   term is the rendering. A term reason in `term_reasons` binds too.
2. A name core already has for the same English, in `twins` or in
   `tmp/core/aligned.tsv`, is copied letter for letter. Differ only for a
   reason the records show, and say it in `rationale`.
3. An English head noun takes the one Spanish word its family has in core
   (DEC-0016): Bowl "Cuenco", Cup "Taza", Mug "Jarra", Pitcher "Jarro",
   Helm "Casco", Ornate "Decorado". A new modifier joins the family the
   same way: the Spanish word core gives its English everywhere.
4. Spell, effect and enchanted item names are faithful first, one Spanish
   word per English family word (DEC-0152, DEC-0154, DEC-0156). A potion
   is "Poción de" and its effect's GameSetting name, its grade feminine
   (DEC-0015). A "-lord" is "Señor" before the species (DEC-0155).

### Form

- Sentence case: only the first word and proper nouns take a capital
  (DEC-0026, DEC-0030). Faction names keep their capitals: they are the
  names of organizations, as core's "Gremio de Magos" and "Legión
  Imperial" are (GUIDELINES.md "Names"). A name in all capitals keeps
  them, as core's "¡¡¡AVISO!!!" for "WARNING!!!" does.
- Demonyms and race adjectives are lower case: "espada dwemer", "casco
  imperial de plata", "Casco de piel coloviana" (DEC-0030). A race
  record's own name is a noun in sentence case, as core's "Elfo oscuro",
  "Alto elfo" and "Guardia rojo" are.
- Gender and number:
  - An adjective agrees with the Spanish head noun, not with the English
    word order: "Puerta dwemer pesada".
  - An `Npc:female` name takes the feminine where Spanish has one
    ("Vampiresa", "Devota"); an `Npc:male` name the masculine. Never write
    "Roamer" as one form for both items: each kind is its own row.
  - A class name is masculine singular, the generic of core's classes
    ("Cazador", "Mago", "Matón"), unless its English is itself feminine
    ("Witch" is "Bruja"; DEC-0186 for "Mujer sabia").
  - A creature name is its species in the singular. Prose later names the
    creature as its record does (DEC-0066, DEC-0157), so pick a name that
    reads in a sentence too.
  - Keep the English number: "Feathers" is plural, "Wing" singular.
- Ranks, offices and titles are lower case inside a name, save a leading
  title of an NPC label, which keeps its capital ("Duque Vedam Dren";
  DEC-0046). "Lord X" and "Lady X" keep the English
  title (DEC-0317).
- A hyphenated byname capitalizes each content word ("Fanar
  Barba-Partida"; DEC-0155). A personal epithet keeps its capital and
  article ("Bronrod el Rugiente").
- Width: a name a clipping list shows fits the narrowest list among its
  records, in pixels of the shipped font (DEC-0025): 273 px for a spell or
  power and an item cast when used or once, 277 px for armor, a weapon
  with a condition and an item cast on strike. A long English grants no
  exception, and an item name has no character limit (31 characters
  binds faction ranks only). The dry run measures each name and names
  the record, list and pixels of a failure (TOOL-0666): shorten by
  DEC-0025's rungs, or, where only one record's list is narrower, give
  that record an `own` entry that fits.
- The plugin is Windows-1252: no character outside it, no tab and no
  line break.

### Proper nouns and coined names

- A person's name stays as in English ("Ioannes Vampirum"). A one-word
  city or land name core keeps stays English: core keeps "Solitude",
  "Sentinel", "Wayrest", "Daggerfall", "Skyrim", "Cyrodiil", "Hammerfell",
  "Elsweyr".
- A place name core translates takes core's form: "Roca Alta", "Pantano
  Negro", "Bosque de Valen", "Isla Summerset", "Mar Abeceano", "Bahía
  Iliac", "Costa Amarga", "Ciudad Imperial".
- A place TD adds follows core's pattern (owner, 2026-11-29): a one-word
  name stays English; a descriptive name translates its common nouns and
  keeps its proper element ("Kingdom of Anvil" is "Reino de Anvil", "Gold
  Coast" "Costa Dorada").
- The Reach is "el Confín" (owner, 2026-11-29; terms
  `western-reach.place` and `reachman.people`): "Western Reach" is
  "Confín Occidental", "Kingdom of the Reach" "Reino del Confín". Its
  people and their things take the demonym "confineño/a/os/as", lower
  case (DEC-0030): the race "Reachman" is "Confineño", native Reachmen
  gear "Alabarda confineña". The Nord kingdom's own gear names the
  kingdom: "... de la Guardia Real del Confín". Never "Frontera",
  "Límite" or "Marca" for it.
- Coined names follow GUIDELINES.md "Names" and DEC-0031: a real English
  word gets the real Spanish word; a transparent coinage a Spanish one on
  a native pattern (verb+noun, a plant suffix like -era); "X de Y" last;
  an opaque coinage or a proper name stays ("Kwama", "Stalhrim",
  "Ayleid", "Tsaesci"). Prefer the word every dialect knows (DEC-0028).
- A plant's container and its ingredient share the plant word, as core's
  do: read the ingredient's name before naming the container, and the
  other way round. A creature and the ingredient it gives share the
  creature word ("Red Fan Butterfly", "Red Fan Butterfly Wing").
- In-world words stay lower case with no quotes or italics (DEC-0192). An
  English word left in Spanish is translated, save DEC-0013's loans.

### Settled in the pilot

TD's own terms (`layers/<layer>/terms/collection.json` of `tamriel-data`;
`just term <word>` shows each with its reason) hold what the pilot
settled, and items show them in `term_reasons`. The owner's rulings
(2026-11-29):

- Palmwood is "de palmera" ("Candelabro de palmera", the whole
  `T_Qy_Palmwood*` family); never "de palma" or "de madera de palma".
- Aspis is "áspid" ("Glándula venenosa de áspid", the creature "Diamond
  Aspis", the spell "Aspis Venom"); never "aspis".
- Chopstick is "Palillo ynesai de ..." ("Palillo ynesai de madera");
  never a bare "palillo", "para comer" or "chino". Ynesai is lower case
  and invariable as a demonym ("Daga de hierro ynesai", "los ynesai").
- Broker is "Corredor de bolsa": TD has a stock exchange.
- Drakewing Butterfly is "Mariposa dragón", its wing "Ala de mariposa
  dragón".

The pilot also settled, as terms: Boneware "de hueso", Stoneware "gres",
Blood Glass "vidrio sangre", Ayleid and Welkynd lower case and
invariable, Butterfly "mariposa" with the kind in apposition, Navy
"Armada", Barrister "Abogado", Courtesan "Cortesana" (even for a man),
Ratcatcher "Cazarratas". The owner ruled Milk Glass "vidrio lechoso"
(2026-11-29), beside "vidrio sangre" and "de hueso"; never "vidrio
opalino", which is close to TD's opal gems. "Armada Imperial" keeps both
capitals, as "Legión Imperial" does.

Wave 1 (RUN-A426) added TD terms for its recurring words; `term_reasons`
carries them. The owner's rulings on it (2026-11-29):

- Ward is "amparo" in every name ("Amparo de Tsun", core's "Amparo de
  Eleidon"); Warding stays "protección". Shroud is "sudario" ("Sudario
  de Namira"). Mending (healing) is "sanación".
- Brass is "latón", in core too ("Candelabro de latón"); Bronze stays
  "bronce".
- Dish is "platón", Tray "charola", Chalice "copa" (Goblet stays
  "cáliz"). Pie is "empanada", Tart "tarta", Cake "pastel".
- Fork as a prong is "horca" ("Horcas hielahuesos"); tableware Fork
  stays "tenedor". Gate Door is "Portón". Full Key is "Llave maciza".
- St. Cirrha is "Santa Cirrha": the shrine activator must match.
- Nine-holes is "nueve hoyos", as core's books; never "tres en raya".

- Cabinet is "alacena" (core's Closet is "Armario"). Haste is
  "presteza" (core's Celerity is "celeridad"). Julianite is "de
  Julianos", as Sithian is "de Sithis". Scrip is "vale"; Token stays
  "ficha".
- Incarnadine, the Red Dome Templars' sacred wine, is "encarnadina", a
  feminine noun: the spell and the drink "Encarnadina", the pool
  "Estanque de encarnadina". A plain colour ("incarnadine dunes") does
  not take it.
- Plain Bone on a weapon is "óseo/a": "Flecha ósea", "Arco largo óseo",
  "Arco corto óseo", "Cuchillo óseo ynesai", "Estrella arrojadiza ósea
  ynesai", and "Cuchillo de hierro y hueso ynesai" for the Iron Bone Knife, whose two
  materials both take "de".
  Bonemold stays "de hueso" everywhere, as core has it.

Wave 2 (RUN-A427) added TD terms for its weapons, plants and fungi. The
owner's rulings on it (2026-11-29):

- "Of <abstract noun>" on a weapon: a staff takes the article ("Bastón
  dreugh del castigo", "Bastón de hierro de la desorientación"); every
  other weapon goes bare ("Daga de acero de desarme", "Daga dreugh de
  debilitamiento", "Espada ancha imperial de respiro"). An English "the"
  keeps its article ("Daga del duelista"), and a unique artifact
  (`T_*_UNI_*`) keeps the form of its own name ("Cuchilla de la
  aflicción").
- Reckoning is "del ajuste de cuentas" on every staff, core's too.
  Magebane as a modifier is "matamagos" ("Hacha de guerra imperial
  matamagos"); the spell keeps core's "Azote del mago". Purge is
  "purgador/a" ("Flecha imperial purgadora"). Armor-Eater is
  "comearmaduras" ("Pico de acero comearmaduras").
- Accuracy is "puntería" and Precision "precisión". Concussion is "de
  conmoción", Prowess "pericia", Respite "de respiro", Frostburst
  "estallido de hielo", Beast Deterrence "ahuyentabestias".
- Bolete is "boletus", Sundew "rocío del sol", Fly Amanita "amanita
  matamoscas", Wisp Stalk "tallo de fuego fatuo", Bee Hole "nido de
  abejas". Green Stain and Verdigris share "cardenillo".
- Wenbone is "óseo/a wen" ("Flecha ósea wen"); Trollbone stays "de hueso
  de troll", since it names whose bone. Oathbound is "juramentado/a",
  the word of core's Oathman rank. Sigil is "glifo", the "<Letter> Sigil
  Amulet" names too. A plain Cane is "Bastón de paseo".
- Sanguine's Rose is "Rosa de Sanguine" on every record, the "Sanguine
  Rose" ones too.

Wave 3 starts from its family shortlist; its terms carry the triage's
words. The owner's rulings on its open families (2026-11-29, each after a
second opinion):

- A fungus Cap is "sombrerillo de <hongo>" ("Sombrerillo de diente
  azul"); headwear Cap is "gorro", a Hat "sombrero".
- Cave on a creature is "de las cavernas": "Oso de las cavernas", "Troll
  de las cavernas", "Oreja de troll de las cavernas". Core's "Rata de
  gruta" stays, and Diseased Cave Rat is "Rata de gruta enferma".
- Saber Cat is "tigre dientes de sable": "Tigre dientes de sable de las
  nieves", "Colmillo de tigre dientes de sable", "Casco de tigre dientes
  de sable". The Snow Saber Cat Helmet is "Casco de tigre dientes de
  sable nival", to fit its list.
- Ebonweave is "de ébano tejido" ("Coraza de ébano tejido").
- The chitin Redoran Watchman set (`T_De_RedWatchChitin_*`) names its
  material: "Botas de quitina de vigía Redoran". The Watchman's set keeps
  core's "de vigía Redoran" ("Botas de vigía Redoran").
- Old Ebonheart is "Vieja Ebonheart"; C15's cell rows take the same
  form.
- Red Dome Templar is "templar de la Cúpula Roja" ("Coraza templar de
  la Cúpula Roja").
- Potion of Protection is "Poción de protección <grado>"; Fortify
  Casting is "Poción de fortalecer hechicería <grado>".
- Wormmouth is "bocagusano", Spikeworm "gusano de púas", Rockburst
  "rompepiedras", Saltstrap "cinta salada" ("Hoja de cinta salada",
  "Polen de cinta salada").
- A vein name takes the plural for a gem found as separate crystals
  ("Veta de rubíes", "Veta de topacios") and the singular for a metal or
  a massive stone ("Veta de jade", "Veta de lapislázuli", "Veta de
  turquesa").
- Each book series' volumes go in one chunk, so one writer titles them
  all.

### Names that look like a developer's

A name like "Wander 64", "John Conjuration" or "Not-So-Golden Saint" may
be a test or helper record no player sees. DEC-0662 keeps such a name in
English only through an `unseen:` row with evidence, which the
orchestrator writes after checking every cell, holder, script and line of
TD, Mainland and Factions. So translate the name anyway, and start `note`
with "unseen?:" and the evidence you saw (an id prefix such as `T_Aid_`
or `t_test_`, a test-cell mesh, no script). Never answer with the
English to keep it.

### One row, or own entries

- `es_new` is the one Spanish name every record of the item shows.
- A record that must differ goes in `own`: [{"key": <its records[].key>,
  "es_new": ..., "rationale": why}]. Use it only when the records show a
  real difference (another object behind one English name). Never put
  every record there: answer the name they share.
- `rationale` becomes the row's note, at most 300 characters: the
  record's own evidence for a departure from the literal, a choice
  between senses, or a departure from `shared`. An answer that departs
  from `shared` needs one; with `renderings` or no `shared` it does not.
  Never restate a rule or a term reason.

### Notes for the orchestrator

`note` is for this run only and is never stored. Besides the workflow's
"keeps" and "tooling:" notes, start a note with:

- "coins: <English word> = <Spanish>" when the item settles a word that
  will recur across TD (a material, a culture, a creature, a plant). The
  orchestrator turns these into TD terms, so later chunks see them in
  `term_reasons`.
- "topic: <English topic>" when the name is also one of TD's topics
  (a faction such as "Kingdom of Anvil", a race such as "Duadri"). The
  topic's Spanish id must match the name, and the owner names each
  topic.
- "unseen?:" as above.

## Topic links

No item in this pass is a dialogue line, so no item carries `links` and
no link rule applies.

## Output

One entry per input item, in order: {"type", "id", "field", "es_new",
"note"}, plus "rationale" and "own" where called for. Copy the input's
`meta` into every entry: apply finds the row by it. Write the file with
python3 (json.dump, ensure_ascii=False). Then run
`nix develop -c just batch-apply-dry tamriel-data <file>`; it must pass.

## What the verifier checks

- Every item has a Spanish name, and none is left in English without a
  reason this brief gives.
- Each name follows its settled term, its core twin and its family's head
  word, or says why in `rationale`.
- Sentence case, demonyms and race adjectives lower case, faction names
  capitalized, accents on capitals.
- Gender and number: agreement with the head noun, the feminine on an
  `Npc:female` item, a class in the masculine generic.
- No calque: Spanish word order, no English compounding ("de" chains
  where a native pattern reads better), no literal idiom.
- A name read against every record of the item: the same Spanish fits
  all of them, or an `own` entry with a rationale covers the one that
  differs.
- Consistency inside the chunk: one English word, one Spanish word. A
  plant container and its ingredient, and a creature and its parts,
  share their word.
- No proper noun translated that core keeps, and no place core
  translates left in English.
- A rationale that restates a rule is removed; one the item needs is
  kept or written.
- The dry run passes: `nix develop -c just batch-apply-dry tamriel-data
  <file>`. It fails a name wider than its list.

## The run's order

The owner answered this brief's two questions (places, the Reach) on
2026-11-29; the rules above hold the answers. The rest of the pass
follows these steps, which the owner kept as the plan (2026-11-29); they
are the orchestrator's, not the writers':

1. A pilot of five chunks came first (RUN-A425). The rest runs in waves
   of about 40 chunks, and each wave's new terms are settled, with a
   second opinion and the owner's call on a real disagreement, before
   the next wave starts. Before a wave is extracted, `just families`
   lists its recurring family words (TOOL-0667); the approved ones become
   TD terms first, so every chunk's `term_reasons` carries them, and
   `just families-check` on the chunks confirms it.
2. Before the remaining chunks, the orchestrator checks the test-looking
   NPCs (`T_Aid_*`, `t_test_*`) against TD, Mainland and Factions and
   writes `unseen:` rows where nothing places them (DEC-0662).
3. The pilot's "coins:" notes become TD's first terms before the
   remaining chunks, so they reach `term_reasons`.
4. TD's topics core has no row for are drafted from the names this pass
   gives, the "topic:" notes and the lines that link them, and the owner
   approves the list.
5. Faction rank names run in this pass right after the faction names,
   with a short addendum.
6. Activator chunks, which hold the shop banners and waymarker signs,
   run after C15's cell rows, since a sign names its cell verbatim
   (DEC-0333).
