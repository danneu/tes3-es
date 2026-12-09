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
- `applied_names` lists names the chain already shows in Spanish (core,
  an ancestor, this layer's earlier waves) that the name builds on or
  shares a rare word with, each with one record's type and id
  (TOOL-0670).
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
5. "Tale" in a title is "cuento" or "relato" by what the text is: read
   the book, then follow core's term `tale.concept` (`just term tale`).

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

### Settled in earlier waves (wave 4)

Potions (DEC-0015): a potion names its effect in the GMST's verb form, so
"Drain X" is "Poción de drenar X <grado>" (never "drenaje de"), "Damage X"
is "Poción de dañar X <grado>", "Fortify Attack" is "Poción de fortalecer
ataque <grado>", and "Blindness" is "Poción de ceguera <grado>". Attribute
words follow core's Fortify potions. A potion has no width budget.

Waves 1 to 3 applied their names as rows of
`layers/tamriel-data/tables/names.tsv`. Until TOOL-0670 an item carried the
terms its English matches, but not those rows; it now lists the related
ones as `applied_names`. Wave 4 (`c14-td-w4.*`) holds the
ingredients, set pieces and potions whose plant, creature or set an
earlier wave named, so read the rows before you choose: `rg -i '<word>'
layers/tamriel-data/tables/names.tsv`. An ingredient takes its plant's
or creature's word, as the rule above says ("Hunting Hound Chitin" is
"Quitina de sabueso de caza", after "Sabueso de caza Redoran"); a set
piece takes the words of its set's applied pieces. An applied row binds:
to differ, say why in `rationale`, and the verifier disputes it.

Family words an applied name settles:

- Egg is "huevo de" (Ingredient Strident Runner Egg "Huevo de corredor
  estridente"). Leaves are "hojas", a Leaf "hoja" (Container Dried Aspyr
  Tea Leaves "Hojas secas de té de aspyr", Saltstrap Leaf "Hoja de cinta
  salada"). Pod is "vaina" (Container Grass Pod "Vaina de hierba").
- Dried goes after the noun, agreeing with it (Container Dried Cod
  "Bacalao seco", Dried Persarine "Persarine seca").
- Lily is "lirio" (Container Blood Lily "Lirio de sangre"), save the
  species Spanish names on their own: Canna Lily "Achira", Water Lilly
  "Nenúfar".
- Animal Scales are "escamas" (Spell Ysmir's Scales "Escamas de Ysmir");
  "balanza" is the weighing scale (MiscItem Scales "Balanza").
- Shell Fragment is "Fragmento de concha de ..." (Cockle Shell Fragment
  "Fragmento de concha de berberecho").
- Spore is "espora" (Container Blister Spore "Espora ampolla"); Dust
  "polvo" (Creature Diseased Dust Beetle "Escarabajo del polvo
  enfermo"); Salt "sal" (Container Rock Salt "Sal gema"); a Sac
  "saco" (Container Food Sac "Saco de alimento").
- Beer is "cerveza" (MiscItem Beer Mug "Jarra de cerveza"); Oil
  "aceite" (MiscItem Dwemer Oil Jug "Cántaro dwemer para aceite").
- Topaz is "topacio" (Container Raw Topaz "Veta de topacios"); Tantha
  stays "tantha" (Creature Gold Tantha "Tantha dorada"); Rihad stays
  (MiscItem Young Woman from Rihad "Muchacha de Rihad").
- Blindness is "ceguera" (Spell Blindness "Ceguera").
- Gorapple is "gormanzana" (Container Gorapples "Gormanzanas"); Ginger
  "jengibre", joined too (Container Bitter Ginger "Jengibre amargo");
  Horse "caballo" (Creature Horse "Caballo").

Each wave 4 chunk's applied names, built with `rg` on `names.tsv`
(2026-11-30). "(Kind)" marks a row with the item's own English on
another kind: the plant's container, or the misc item.

- 000: Quey Chitin Boots "Botas de quitina quey"; Quey Chitin Cuirass "Coraza de quitina quey"; Common Leather Boots "Botas comunes de cuero"; Expensive Leather Hat "Sombrero caro de cuero"; Chain Cuirass "Coraza de malla".
- 001: Expensive Wizard Hat "Sombrero de mago caro".
- 002: Boots of the First Barrier "Botas de la primera barrera"; Helmet of the First Barrier "Casco de la primera barrera"; Boots of the Second Barrier "Botas de la segunda barrera".
- 003: Boots of Exquisite Perfection "Botas de perfección exquisita".
- 004: Skull of Corruption (MiscItem) "Calavera de la corrupción"; Indoril Greaves "Grebas Indoril"; Redoran Cuirass "Coraza Redoran"; Redoran Helm "Casco Redoran"; Common Telvanni Hat "Sombrero común Telvanni"; Expensive Telvanni Hat "Sombrero Telvanni caro".
- 005: Daedric Helm "Casco daédrico"; Daedric Hide Boots "Botas de piel daédrica"; Feather Boots "Botas de levedad"; Feather Helm "Casco de levedad"; Indoril Greaves "Grebas Indoril"; Redoran Cuirass "Coraza Redoran"; Redoran Helm "Casco Redoran"; Common Telvanni Hat "Sombrero común Telvanni"; Expensive Telvanni Hat "Sombrero Telvanni caro"; Dreugh Shield of Meriyon's Fins "Escudo dreugh de aletas de Meriyon"; Flame Helm "Casco de llamas"; Felms' Boots "Botas de Felms"; Boots of Celerity "Botas de celeridad"; Cuirass of Celerity "Coraza de celeridad"; Beastfinder Helm "Casco buscabestias"; Keyfinder Helm "Casco buscallaves".
- 006: Common Telvanni Hat "Sombrero común Telvanni"; Expensive Telvanni Hat "Sombrero Telvanni caro"; Redoran Cuirass "Coraza Redoran"; Redoran Helm "Casco Redoran"; Spellmirror Cuirass "Coraza reflejahechizos"; Spelldrinker Cuirass "Coraza bebehechizos"; Necrom Indoril Boots "Botas Indoril de Necrom"; Necrom Indoril Cuirass "Coraza Indoril de Necrom"; Morag Tong Boots "Botas de Morag Tong"; Morag Tong Cuirass "Coraza de Morag Tong"; Hearthguard Boots "Botas de guardia del hogar"; Hearthguard Cuirass "Coraza de guardia del hogar".
- 007: Monstrous Hybrid Claw (MiscItem) "Garra híbrida monstruosa".
- 008: Imperial Navy Leather Boots "Botas de cuero de Armada Imperial"; Imperial Navy Leather Cuirass "Coraza de cuero de Armada Imperial".
- 009: Red Dome Templar Boots "Botas templares de la Cúpula Roja"; Red Dome Templar Cuirass "Coraza templar de la Cúpula Roja"; Expensive Imperial Cap "Gorro imperial caro"; Mananaut Boots "Botas de mananauta"; Mananaut Cuirass "Coraza de mananauta"; Spelldrinker Cuirass "Coraza bebehechizos"; Haafinheim Royal Guard Boots "Botas de la Guardia Real Haafinheim"; Haafinheim Royal Guard Helm "Casco de la Guardia Real Haafinheim".
- 010: Haafinheim Royal Guard Boots "Botas de la Guardia Real Haafinheim"; Haafinheim Royal Guard Helm "Casco de la Guardia Real Haafinheim"; Reach Royal Guard Boots "Botas de la Guardia Real del Confín"; Reach Royal Guard Cuirass "Coraza de Guardia Real del Confín".
- 011: Grinder (MiscItem) "Molinillo"; Ebony Helm "Casco de ébano"; Direnni Bracer Left "Brazal izq. Direnni"; Direnni Bracer Right "Brazal der. Direnni"; Scrapling "Mariposa retazo"; Amberwing Butterfly "Mariposa ámbar"; Cloud Flutterling "Mariposa nube".
- 012: Cave Troll "Troll de las cavernas"; Diseased Cave Troll "Troll de las cavernas enfermo"; Cephalopod "Cefalópodo"; Diseased Cephalopod "Cefalópodo enfermo"; Clam "Almeja"; Giant Clam "Almeja gigante"; Aspis Venom Gland "Glándula venenosa de áspid"; Donkey "Burro"; Dusky Parrotfish (Container) "Pez loro oscuro"; Eyestar (Container) "Estrella ojo"; Diseased Eyestar "Estrella ojo enferma"; Floater "Flotador"; Frost Troll "Troll de hielo"; Goat "Cabra"; Gold Tantha "Tantha dorada"; Hagraven "Bruja cuervo"; Hoom "Hoom"; Hoom Eggs "Huevos de hoom"; Diseased Sharai Hopper "Saltador sharai enfermo"; Sharai Hopper "Saltador sharai"; Horker Pup "Cría de horker"; Diseased Horker "Horker enfermo"; Ice Wraith "Aparición de hielo"; Kobold "Kóbold"; Kwoom Eggs "Huevos de kwoom"; Lamia "Lamia".
- 013: Minotaur "Minotauro"; Moon Moth "Polilla lunar"; Ancestor Moth "Polilla ancestral"; Yellow Moth "Polilla amarilla"; Arrow Moth "Polilla flecha"; Cusp Moth "Polilla cúspide"; Rosy Moth "Polilla rosada"; Blight Moth "Polilla de la plaga"; Ash Moth "Polilla de ceniza"; Lute Moth "Polilla laúd"; Umber Moth "Polilla parda"; Buck Moth "Polilla ciervo"; Antler Moth "Polilla asta"; Clearwing Moth "Polilla cristalina"; Mummy "Momia"; Diseased Muskrat "Rata almizclera enferma"; Muskrat "Rata almizclera"; Diseased Nirthfly "Nirthfly enfermo"; Nirthfly "Nirthfly"; Oyster "Ostión"; Diseased Raki "Raki enfermo"; Raki "Raki"; Red Shark "Tiburón rojo"; Wild Hunting Hound "Sabueso salvaje de caza"; Redoran Hunting Hound "Sabueso de caza Redoran"; Roc "Roc"; Diseased Saber Cat "Tigre dientes de sable enfermo"; Saber Cat "Tigre dientes de sable"; Sea Urchin "Erizo de mar"; Diseased Mole Crab "Cangrejo topo enfermo"; Mole Crab "Cangrejo topo"; Diseased Parastylus "Parastylus enfermo"; Parastylus "Parastylus"; Silver Spade "Pez pala plateado"; Skyrender Queen "Reina rasgacielos"; Diseased Skyrender "Rasgacielos enfermo"; Skyrender "Rasgacielos".
- 014: Diseased Spikeworm "Gusano de púas enfermo"; Spikeworm "Gusano de púas"; Starfish "Estrella de mar"; Sturgeon "Esturión"; Velk "Velk"; Wormmouth "Bocagusano"; Alchemist's Globe (Container) "Globo del alquimista"; Alkanet "Orcaneta"; Aloe Vera "Aloe vera"; Anemic Twinstipe (Container) "Pie gemelo anémico"; Aquilegia "Aguileña"; Arrowroot (Container) "Arrurruz"; Ashdew (Container) "Rocío de ceniza"; Aspyr Tea "Té de aspyr"; Dried Aspyr Tea Leaves "Hojas secas de té de aspyr"; Asteria (Container) "Asteria"; Azure Psilocybe (Container) "Psilocybe azur"; Bearclaw "Garra de oso"; Beautyberry (Container) "Calicarpa"; Benighted Cortinar (Container) "Cortinario tenebroso"; Bertpod "Vaina de bert".
- 015: Bird's Nest Fungus "Hongo nido de pájaro"; Bitterstar "Estrellamarga"; Bjoulsae Rose (Container) "Rosa del Bjoulsae"; Black Rose (Container) "Rosa negra"; Black Spore Cap (Container) "Hongo de esporas negras"; Bleakstar "Estrella sombría"; Bleeding Heart (Container) "Corazón sangrante"; Blister Spore (Container) "Espora ampolla"; Blistering Fomentarius (Container) "Fomentarius vesicante"; Blacknettle (Container) "Ortiga negra"; White Bloatroot (Container) "Raíz hinchada blanca"; Bloodgrass (Container) "Hierba de sangre"; Blood Lily "Lirio de sangre"; Blue Felt Lichen (Container) "Liquen de fieltro azul"; Blue Lichen "Liquen azul"; Blue Kanet (Container) "Kanet azul"; Blue Pinkgill (Container) "Entoloma azul"; Bluefoot (Container) "Pie azul"; Bluetooth "Diente azul"; Bog Beacon "Faro de pantano"; Boreal Hydnum (Container) "Hydnum boreal"; Bottomweed (Container) "Hierba de fondo"; Bride's Blusher (Container) "Rubor de novia"; Brunven (Container) "Brunven"; Buttery Collybia (Container) "Collybia mantecosa"; Ramaria Formosa "Ramaria formosa"; Cabbage "Col"; Caelic Chlorophyte (Container) "Clorófita celeste"; Cairn Bolete "Boletus de túmulo"; Canis Root (Container) "Raíz de canis"; Canna Lily (Container) "Achira"; Carline Thistle "Cardo carlina"; Cinnabar Polypore Red Cap (Container) "Políporo cinabrio rojo"; Cinnabar Polypore Yellow Cap (Container) "Políporo cinabrio amarillo"; Clouded Funnel "Pardilla".
- 016: Coconut "Coco"; Comatus Corpinus (Container) "Comatus corpinus"; Common Waxbite (Container) "Muerdecera común"; Cornflower "Aciano"; Cramp Ball (Container) "Quitacalambres"; Widow's Mortar (Container) "Mortero de viuda"; Cyanula Fomoria (Container) "Cyanula fomoria"; Dark Sage "Salvia oscura"; Dried Dark Sage "Salvia oscura seca"; Death Bell (Container) "Campanilla de la muerte"; Delicate Icecrust (Container) "Costra de hielo delicada"; Dephilti (Container) "Dephilti"; Desert Rose "Rosa del desierto"; Dragynia "Dragynia"; Draketail "Coladragón"; Drift Puff "Borla errante"; Drumpear "Pera tambor"; Dryad's Saddle Polypore "Políporo escamoso"; Dust Bush (Container) "Arbusto polvoriento"; Elf Cup "Copa de elfo"; Emetic Russula "Russula emética"; False Chanterelle (Container) "Falso rebozuelo"; Fennel "Hinojo"; Field Yellowgill (Container) "Lámina amarilla de campo"; Duskbell (Container) "Campanilla del ocaso"; Flax "Lino"; Fly Amanita (Container) "Amanita matamoscas"; Foxglove "Dedalera"; Fungal Pod (Container) "Vaina fúngica"; Ghost Laurel (Container) "Laurel fantasma"; Ginseng (Container) "Ginseng"; Glasswort "Salicornia".
- 017: Roridomyces Phyllostachydis (Container) "Roridomyces phyllostachydis"; Golden Watcher "Vigía dorado"; Golden Chanterelle (Container) "Rebozuelo dorado"; Goldenrod "Vara de oro"; Grass Pod (Container) "Vaina de hierba"; Green Stain Cup "Cardenillo de copa"; Green Stain Shelf "Cardenillo de repisa"; Grey Tick Polypore "Políporo garrapata gris"; Hamum Root (Container) "Raíz de hamum"; Harrada Root "Raíz de harrada"; Hellebore "Eléboro"; Hemlock "Cicuta"; Hibiscus "Hibisco"; Hogweed "Esfondilio"; Honey Armillaria (Container) "Armillaria de miel"; Honey Lily "Lirio de miel"; Horn Nut Tree "Árbol de nuez cornuda"; Water Hyacinth "Jacinto de agua"; Icy Shell Fungus (Container) "Hongo de concha helada"; Jarmush "Jarmush"; Jelly Ear (Container) "Oreja gelatinosa"; King Bolete (Container) "Boletus rey"; King Thistle "Cardo rey"; Lady's Mantle "Alquimila"; Lady's Smock "Berro de prado"; Lavender (Container) "Lavanda"; Lazarum Lazandrum (Container) "Lazarum lazandrum"; Blue Lichen (Container) "Liquen azul"; Blue Felt Lichen "Liquen de fieltro azul"; Moonglow Lichen (Container) "Liquen de fulgor lunar"; Orange Lichen (Container) "Liquen naranja"; White Lichen (Container) "Liquen blanco"; Yellow Lichen (Container) "Liquen amarillo"; Lotus Poppy "Amapola loto"; Sacred Lotus "Loto sagrado".
- 018: Mandrake "Mandrágora"; Mara's Beads (Container) "Cuentas de Mara"; Mara's Milkcap (Container) "Lactario de Mara"; Marrow Drop (Container) "Gota de tuétano"; Marsh Stalk "Tallo de pantano"; Midnight Entoloma (Container) "Entoloma de medianoche"; Midwinter Polypore (Container) "Políporo de pleno invierno"; Milk Thistle "Cardo mariano"; Mindcap (Container) "Hongo de la mente"; Mistletoe "Muérdago"; Monarda Flower "Flor de monarda"; Monk's Tonsure "Tonsura de monje"; Monkshood (Container) "Acónito"; Morning Glory "Campanilla"; Motherwort (Container) "Agripalma"; Mountain Damask (Container) "Rosa damascena de montaña"; Mustard "Mostaza"; Nightsky Agate Polypore (Container) "Políporo ágata nocturna"; Nightshade (Container) "Hierba mora"; Nirnroot (Container) "Raíz de Nirn"; Nodding Streakwort (Container) "Hierba rayada cabeceante"; Ogre's Puffball (Container) "Bejín de ogro"; Okra (Container) "Okra"; Nerium Rose "Rosa laurel"; Orange Moss (Container) "Musgo naranja"; Orcscrown (Container) "Corona de orco"; Poison Bloom "Flor venenosa"; Perrif's Lotus "Loto de Perrif"; Padomaic Sage "Salvia padomaica"; Parasola Plicatilis (Container) "Parasola plicatilis"; Peony "Peonía".
- 019: Persarine "Persarine"; Pink Kollop Mushroom (Container) "Hongo ostra rosa"; Pitcher "Planta jarro"; Porous Exidia (Container) "Exidia porosa"; Primrose "Prímula"; Pyrous Uracia (Container) "Uracia ígnea"; Quintonil (Container) "Quintonil"; Red Coral (Container) "Coral rojo"; Red Grass (Container) "Pasto rojo"; Red Poppy (Container) "Amapola roja"; Rockburst "Rompepiedras"; Rosegill Grisette (Container) "Volvaria de láminas rosas"; Rouge Camillea (Container) "Camillea carmín"; Rust Belt (Container) "Cinturón de óxido"; Rust Russula (Container) "Russula herrumbrosa"; Sabe (Container) "Sabe"; Salt Crocus "Azafrán salino"; Saltstrap Leaf (Container) "Hoja de cinta salada"; Saltstrap "Cinta salada"; Scallion (Container) "Cebollín"; Spotted Gillsieve (Container) "Criba branquial moteada"; Seaglass Dewcup (Container) "Copa de rocío de vidrio marino"; Shadowfly "Moscasombra"; Sharp Tah (Container) "Tah punzante"; Sheggo's Shelf (Container) "Repisa de Sheggo"; Siyat "Siyat"; Snow Blossom (Container) "Flor de nieve"; Snowmelt Clitocybe (Container) "Clitocybe del deshielo"; Somber Widow "Viuda sombría".
- 020: Spiddal (Container) "Spiddal"; Sponge Lotus "Loto esponja"; St. Jahn's Wort "Hierba de San Jahn"; Steel Blue Entoloma "Entoloma azul acero"; Stinkhorn "Falo hediondo"; Sweetgrass "Hierba dulce"; Kuj Sprout "Brote de kuj"; Sulphur Firedot (Container) "Chispa azufrada"; Summer Bolete "Boletus de verano"; Sweedledee (Container) "Sweedledee"; Sweetbread Polypore (Container) "Políporo molleja"; Swamp Chalice (Container) "Copa de pantano"; Tacca "Tacca"; Tanna (Container) "Tanna"; Taragetis "Taragetis"; Tawny Funnel Cap (Container) "Embudo leonado"; Temarin Bugloss "Viborera de Temarin"; Temple Dome (Container) "Cúpula de templo"; Thirrine Water Lily (Container) "Nenúfar del Thirr"; Thorntail "Colaespina"; Thungleweed "Hierba thungle"; Thyrwort "Hierba thyr"; Tigara "Tigara"; Tiger Lily "Lirio tigre"; Tinder Polypore "Políporo yesquero"; Tobacco (Container) "Tabaco"; Trametes (Container) "Trametes"; Trefoil "Trébol"; Tremble Weed "Tembladera"; Turnip (Container) "Nabo".
- 021: Umber Morchella (Container) "Morchella parda"; Veiled Urnula (Container) "Urnula velada"; Verdigris Navel (Container) "Ombligo cardenillo"; Vicar Herb "Hierba del vicario"; Dried Vicar Herb Leaves "Hojas secas de hierba del vicario"; Vile Morchella (Container) "Morchella vil"; White Meadowsweet (Container) "Ulmaria blanca"; Weeping Widow (Container) "Viuda llorona"; Weeping Veil (Container) "Velo llorón"; Widow Kiss "Beso de viuda"; Dried Widow Kiss "Beso de viuda seco"; Wine Cap Stropharia (Container) "Estrofaria vinosa"; Woad Flower "Flor de glasto"; Wood Blewit (Container) "Pie azul"; Worm Wheat "Trigo de gusano"; Wormwood "Ajenjo"; Water Lilly (Container) "Nenúfar"; Wurrina (Container) "Wurrina"; Yam Orb (Container) "Orbe de batata"; Yuin "Yuin"; Zukoma Blossom (Container) "Flor de zukoma"; Ash-Fowl "Ave de ceniza"; Ash-Fowl Tongue "Lengua de ave de ceniza"; Bridethorn "Espino de novia".
- 022: Cloudy Corn (Container) "Maíz nublado"; Diseased Mole Crab "Cangrejo topo enfermo"; Mole Crab "Cangrejo topo"; Diseased Ornada "Ornada enferma"; Ornada "Ornada"; Seagull "Gaviota"; Trout "Trucha"; Chrysophant (Container) "Crisofante"; Cod (Container) "Bacalao"; Pike "Lucio"; Pikeperch "Lucioperca"; Salmon "Salmón"; Diseased Slaughterfish "Pez carnicero enfermo"; Small Diseased Slaughterfish "Pez carnicero pequeño enfermo"; Spearmouth (Container) "Bocalanza"; Stridfish (Container) "Pez del Strid"; Garlic (Container) "Ajo".
- 023: Ironrye (Container) "Centeno de hierro"; Leek (Container) "Puerro"; Diseased Wild Boar "Jabalí enfermo"; Wild Boar "Jabalí"; Chicken "Pollo"; Chicken "Gallina"; Dolphin "Delfín"; Goat "Cabra"; Diseased Guar "Guar enfermo"; Diseased Wild Guar "Guar salvaje enfermo"; Diseased Horker "Horker enfermo"; Horse "Caballo"; Diseased Ornada "Ornada enferma"; Ornada "Ornada"; Diseased Parastylus "Parastylus enfermo"; Parastylus "Parastylus"; Squirrel "Ardilla"; Onion (Container) "Cebolla".
- 024: Polyp Pear (Container) "Pera pólipo"; Poppad Gourd (Container) "Calabaza poppad"; Potato (Container) "Papa"; Radish (Container) "Rábano"; Waterstrider Eggs "Huevos de zancador de agua"; Siyat "Siyat"; Strawberry (Container) "Fresa"; Diseased Tiger Guar "Guar tigre enfermo"; Tiger Guar "Guar tigre"; Wasabi "Wasabi"; Amber (Container) "Ámbar"; Raw Amethyst "Veta de amatistas".
- 025: Raw Diamond "Veta de diamantes"; Raw Garnet "Veta de granates"; Raw Jade "Veta de jade"; Raw Lapis Lazuli "Veta de lapislázuli"; Raw Bitterstone "Veta de piedra amarga"; Raw Cobalt "Veta de cobalto"; Raw Copper "Veta de cobre"; Raw Orichalcum "Veta de oricalco"; Raw Platinum "Veta de platino"; Raw Quicksilver Ore "Veta de azogue".
- 026: Raw Peridot "Veta de peridotos"; Raw Sapphire "Veta de zafiros"; Spellstone (Container) "Piedra de hechizo"; Raw Spinel "Veta de espinelas"; Raw Topaz "Veta de topacios"; Raw Turquoise "Veta de turquesa"; Drumpear "Pera tambor"; Hibiscus "Hibisco"; Parsleydown (Container) "Perejil velloso".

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

## Mainland

The same pass for `tamriel-rebuilt` (TR_Mainland), prepared on
2026-11-30. Each item's row goes to that layer's `names` table, and the
dry run is `nix develop -c just batch-apply-dry tamriel-rebuilt <file>`.
What differs from TD:

- TD binds as core does: a TD row in `applied_names` or a TD term in
  `term_reasons` is followed, as "Settled in earlier waves" says.
- `c14-tr-people` holds the NPC names that are only a person's name
  ("Mohryl Daranith"). A script prewrote each as its English, so only the
  verifier runs: it translates what is not a bare name (a byname, a
  title, a common word) and passes the rest.
- `c14-tr-places` holds the keys and the names that name a Mainland
  cell. The orchestrator proposes they run after C15's Mainland cell rows
  and take the cell's words, as prose and signs do (DEC-0014, DEC-0333);
  the owner decides.
- The editor-marker books and pinned developer notes are `unseen:` rows
  (DEC-0662) and in no chunk.
- Mainland's terms (`layers/tamriel-rebuilt/terms/collection.json`) hold
  the owner's rulings of 2026-11-30: Measurehall, Vault, Estate, Farm,
  Farmhouse, Residence, Trickster, Blunted and Baalvayn. Follow
  `term_reasons`. Hetman is "Cacique" and a woman "Cacica" (core term
  `hetman.title`), Elden Root "Eldenroot" (TD term `elden-root.place`), Speaker "portavoz" and Plantation
  "plantación", as core's names in `applied_names` show.
- "Fair Copy of <book>" is "Copia en limpio de <core's Spanish title>",
  the title always in full, never initials (DEC-0025): "Copia en limpio
  de La comunidad del Templo", "... de El libro del amanecer y el
  anochecer", "Copia en limpio de Manual para el devoto", and the sermons
  "Copia en limpio del sermón 10".
- "Mudrab of Unusual Size" is "Cangrejo de fango de tamaño inusual" (the
  English typo is not copied).
- The Narsis Arena's ranks are weighing-scale trophies (mesh
  `tr_misc_de_scales_04`): "Balanza de hierro", "de plata", "de oro",
  "de ébano", never "Escama". So the trophies `TR_m7_Ns_Arena*Scale` are
  "Balanza de hierro del Coliseo" and so on. Syvvit Tong's rank "Member"
  is "Miembro". Both factions' ranks are applied.
- An arena is "Coliseo" (DEC-0296; term `arena.place`): "Coliseo de
  Narsis", never "Arena", which reads as sand.
- A pet named with a plain English word takes a Spanish nickname; a given
  or opaque pet name stays (DEC-0673).
- An Argonian name of one unhyphenated word stays as written, even when it
  looks like an English word ("Baleen", "Lung", "Keel").

## Faction ranks (step 5)

This is step 5's addendum. A `c14-td-ranks` chunk holds TD's faction rank
names: 482 strings of 63 factions (2026-11-30). Each of those factions has
its `names` row already. One is core's: TD renames the one rank of the
Twin Lamps, "Twin Lamps", to "Abolitionist". Mainland's own rank names
are not in this run.

### The input

A rank item is one rank of one faction, not a `names` item:

- `type` is `Faction`, `id` the faction's record id and `field`
  `rank_names[N]`; rank 0 is the lowest.
- `en` is the rank. `twins` lists core's ranks with the same English, with
  their Spanish and faction. `term_reasons` lists the settled terms it
  matches.
- `context.source` is the faction record with its whole English ladder.
  The faction's name is not in it: `just ctx Faction <id> --layer
  tamriel-data` shows it, and `rg` on
  `layers/tamriel-data/tables/names.tsv` gives its Spanish.

A chunk holds whole ladders, and ladders that share words go in one chunk.
Answer each item with `es_new` and `note`, and a `rationale` where an
answer departs from a twin. A rank item has no `own`.

### Rules

- Core first. A ladder that copies a core ladder takes core's ranks letter
  for letter, and `twins` shows them: TD's Blades, Census and Excise, Dark
  Brotherhood, Fighters, Mages and Thieves Guilds, Imperial Cult, vampire
  clans and Imperial Legion. Where core gives one English rank two
  Spanish ones, take the one of the ladder yours copies: Novice is
  "Novicio" in a cult, "Novato" in the Blades and the Census.
- A new rank follows DEC-0071 and DEC-0072. Two different English ranks
  never share a Spanish one, in TD or in core: core's Underling is
  "Peón", so the Ja-Natta Peon needs another word. No English word
  survives, save a native title core would keep, as it keeps "Ashkhan".
  "Master X" is "X maestro", and "Grand X" is "Gran x", as core's "Gran
  inspector". The Great House words stay: Secuaz, Servidor, Juramentado,
  Letrado, Pariente, Vocal.
- Sentence case and the singular, as core's ranks are ("Hermano de la
  Casa", "Caballero del Dragón Imperial").
- Gender: a Faction record holds one name per rank, and %PCRank prints it
  for a player of either sex. A rank takes core's masculine generic
  ("Asesino", "Hermano oscuro"); DEC-0444 and DEC-0445 give the feminine
  only in prose. A rank the English makes female or male keeps that sex:
  "Kin Sister", "Kin Daughter", "Matriarch" and "Queen Regent" are
  feminine, "King" and "Prince" masculine.
- Length: a rank holds at most 31 characters, the file's fixed field
  (DEC-0025). It has no pixel budget. The dry run does not count it, but
  TD's `lint` does (`name-shape.length`), so count it yourself.
- A rank word this pass had to choose is a TD term before the run, and
  `term_reasons` carries it. Follow it as any term.

## Tamriel_Data Activators

The last TD names wave, run c14-td-act (2026-12-09, 19 chunks), after
TD's cells and regions (RUN-A469), so a sign takes its place's row.
What binds it beyond the sections above:

- Every name is translated, the ones made for other projects too: the
  Cyrodiil saint shrines, the wayshrines, the circuits (DEC-0743). Only
  a developer record with evidence is "unseen?:" (DEC-0662).
- Follow `term_reasons`: "santuario" (shrine), "Ermita de <dios>"
  (wayshrine; DEC-0743), "Paso" (a pass), "Marca de las X" (a march),
  "Circuito <Color>" with the color agreeing, "caravasar". "St." is "San"
  or "Santa" by the saint's sex: look it up (UESP, TD's books and
  lines) and cite it in the note; never guess.
- An article contracts inside another name, and a sign no cell names
  takes sentence case (DEC-0697). Brina Cross is "Cruce de Brina", Rift
  Pass "Paso de la Grieta".
- "Khalaan Propylon" is "Propylon de Khalaan" and "Oblivion Stream
  Conduit" "Conducto de corriente de Oblivion", as TR's rows say.
- "Sound Effect: Haunted Choir" is translated: TR's script
  TR_m3_HH_GM_ritualshrine_scr places it. The "Art by …" plaques in
  T_Gallery are translated too ("Obra de …"): no door reaches the cell,
  but the tool counts only `t_test` cells as test cells.
- The dry run is `nix develop -c just batch-apply-dry tamriel-data <file>`.
