# Majority-sweep audit (2026-09-04)

Re-reads every `glossary.tsv` line and every SETTLED item in
`scratch/20260904-term-decisions.md` against what the English word means,
not against how many records use a rendering -- the DECISIONS 27 mistake
("Nordic Fur" settled as Cuero because nine of ten records said so).

Counts from `tmp/aligned.tsv` at afe886a. Name limit 31 (DECISIONS 25).
Format: term -- current (count) -> proposed; records; fit; then one reason
line.

## SURE (the English settles it)

- **Colovian Fur Helm** -- "Casco de Cuero Coloviano" (1) -> "Casco de Piel
  Coloviano"; 1 record (Armor:fur_colovian_helm); 23 chars, fits.
  DECISIONS 27 fixed the ten Nordic Fur pieces but missed this one; its own
  siblings fur_colovian_helm_red/_white already say Piel.

- **Bloodworm Helm** -- "Casco de Sangre de Gusano" (3) -> "Casco Gusano de
  Sangre"; 2 Armor records + 1 book row; 22 chars, fits.
  A bloodworm is a worm; the Spanish reverses the compound into "a helm of
  worm's blood". Glossary line "Bloodworm Helm" carries the error.

- **Her Hand's ...** -- "de Sus Manos" (18 names) -> "de Su Mano"; 18 Armor
  records + 1 dialogue row; longest 29 chars ("Hombrera Izquierda de Su
  Mano"), fits.
  "Her Hand" is Almalexia's singular title, and Spell:her_hand already says
  "Su Mano"; the armor set reads "of her hands". Glossary "Her Hand's
  Greaves" carries it.

- **Gateway (Inn / Haunt / to Morrowind)** -- "Pasarela" (68 rows) ->
  "Portal" or "Puerta"; Creature:gateway_haunt, MiscItem key, ~65 prose
  rows, 1 Cell record and 2 dialogue topics; fits.
  A pasarela is a catwalk or footbridge. Costly: needs `rename_cell.py`
  and `rename_topic.py`, so it is a decision, not a sweep.

- **Peach Glass Pot / Bowl** -- "Cristal Marrón" (3) -> "Cristal
  Melocotón"; 3 MiscItem records; 27 chars, fits.
  Peach is a colour name, not brown; the glossary line kept Marrón only
  because both existing forms said it.

- **Spell "Hide"** -- "Escondite" (1) -> "Ocultarse"; 1 Spell record; fits.
  Escondite is a hiding place or the game hide-and-seek; the spell is the
  verb.

- **Dreugh Wax** -- "Cerumen de Dreugh" (1) -> "Cera de Dreugh"; 1
  Ingredient; 14 chars, fits.
  Cerumen is specifically earwax.

- **Bonemeal** -- "Pasta de Hueso" (1) -> "Harina de Huesos"; 1 Ingredient;
  16 chars, fits.
  Meal is ground bone; and "Pasta de Hueso" is already the Bonemold word on
  three weapons, so two English materials share one Spanish name.

- **Scuttle** -- "Barrena" (1) -> "Scuttle" (or "Cuajada de Scrib"); 1
  Ingredient; fits.
  Barrena is a drill bit, read off the nautical verb "to scuttle"; the
  ingredient is a scrib-based food.

- **Wickwheat** -- "Maíz torcido" (1) -> "Trigo Retorcido"; 1 Ingredient;
  15 chars, fits.
  Wheat is trigo; maíz is corn. (Meadow Rye is correctly "Centeno".)

- **Horn Lily Bulb** -- "Bulbo de Lila Espinosa" (1) -> "Bulbo de Lirio
  Cornudo"; 1 Ingredient; 22 chars, fits.
  Lila is lilac; a lily is a lirio, and "horn" is not "espinosa".

- **Holly Berries** -- "Bayas" (1) -> "Bayas de Acebo"; 1 Ingredient; 14
  chars, fits.
  The Spanish drops holly entirely and collides with Comberry "Baya".

- **Fearsome Grahl** -- "Grahl Miedoso" (1) -> "Grahl Temible"; 1 Creature;
  13 chars, fits.
  Miedoso means frightened, the opposite of fearsome.

- **Corky (the guar)** -- "Acorchado" (1) -> "Corky"; 1 Creature; fits.
  Corky is the animal's pet name, not the adjective "corky/spongy"; other
  named animals (Rollie, Old Blue Fin) keep or translate as names.

- **Dwemer Coherer** -- "Extraño Artefacto Dwemer" (1) -> "Cohesor Dwemer";
  1 MiscItem; 14 chars, fits.
  Not a translation at all, and its sibling "Powered Dwemer Coherer"
  already says "Cohesor Dwemer Alimentado".

- **Beaker** -- "Jarra" (1) -> "Vaso" (or "Probeta"); 1 MiscItem; fits.
  Jarra is the settled word for Mug (glossary), so the two collide; a
  beaker is a laboratory vessel.

- **Cup (misc_com_wood_cup_01)** -- "Copa" (1) -> "Taza"; 1 MiscItem; fits.
  Leftover from the vessel pass: Copa is a glossary variant only for
  Silverware/Limeware Cup, and its own sibling misc_com_wood_cup_02 says
  Taza. This is the only live row `just glossary-candidates` still flags.

- **Rusty Dwemer Key** -- "Llave Herrumbrada Dwemer" (1) -> "Llave Oxidada
  Dwemer"; 1 MiscItem (Tribunal/08_MiscItem.json:216); fits.
  DECISIONS 23 says this rename was applied; it was not. The glossary line
  matches "Rusted" only, so lint never sees "Rusty".

## ASK (taste, or the replacement needs a call)

- **Bonemold** -- "Hueso" (22 Armor) / "Pasta de Hueso" (3 Weapon).
  Bonemold is moulded bone paste, not bone, so the minority is the truer
  word -- but four armour names overflow ("Casco Nativo de Pasta de Hueso
  Gah-Julan" = 40), and Bonemeal above wants "Pasta de Hueso" freed.

- **Goblet / Cup** -- Cáliz (15) / Taza, with Copa reserved for Silverware
  and Limeware Cup.
  Read 1:1 the English says goblet = copa and cup = taza; the settled
  scheme swaps them so five vessels get five words. Flip only if 1:1 wins.

- **Bolt** -- "Saeta" (10 Weapon) / "Virote" (1, bm huntsmanbolt).
  Virote is the exact word for a crossbow bolt; saeta is an arrow, and the
  glossary "reserves" it for bolts while Dart takes Dardo.

- **Jinkblade** -- "Cuchilla Evasiva" (2) / "Espada Evasiva" (1) / "Puñal
  ... de Heridas" (1, adamantium_shortsword_db drops the jink).
  The silver family already uses Cuchilla for every "-blade"; pick one.

- **Fabricant** -- "Fabricante" (20 rows: 2 Creature, 1 MagicEffect, 3
  prose).
  A fabricante is a manufacturer; a Fabricant is the thing fabricated.
  "Fabricado"/"Engendro" both change the register, so this needs a call.
  Same records: "Verminous Fabricant" -> "Abichado", which is not Spanish.

- **Dead Rat / Scamp / Guar** -- "Mortecino" (4 Creature) vs the glossary's
  Dead Adventurer/Hero/Smuggler = "Muerto".
  RAE sense 1 of mortecino does cover an animal dead of natural causes, so
  it may be deliberate -- but the corpus then says Dead two ways.

- **Riekling Boarmaster** -- "Riekling Maestro" (1).
  Drops the boar; "Jinete de Jabalí" or "Domajabalíes" carries it but is
  longer.

- **Berserker** -- "Salvaje" (Skeleton Berserker) / "Luchador Salvaje" (2
  Bloodmoon silver weapons, where it also eats the name length).
  Berserker is a Nord warrior word, not "savage".

- **Cliff Racer** -- "Guñazú" (3 Creature + "Plumas de Guñazú").
  An invented word with no relation to the English; consistent, so it may
  be a deliberate localisation.

- **Scamp / Hunger / Nix-Hound** -- "Bribón" / "Devorador" / "Sabueso de la
  Nada".
  Daedra species names read as English common nouns; Bethesda keeps Scamp.

- **Bone- creatures** -- Bonelord "Señor Esqueleto", Bonewalker "Muerto
  Viviente", Bonewolf "Lobo de Hueso".
  Three treatments of one English prefix; only the third translates it.

- **Petty Soul Gem** -- "Gema de Alma Banal" (1).
  Banal is trivial, not small; the tier ladder is Banal/Menor/Común/Mayor/
  Grande.

- **Raw Adamantium** -- "Adamantio Crudo" (14 Container).
  Raw Ebony and Raw Glass rock containers are "Veta de X" and the
  ingredients "X en Bruto"; adamantium follows neither.

- **Raw Ebony (containers)** -- "Veta de Ébano" (7) / "Ébano en Bruto" (5,
  the `_colony` copies).
  Same English, same record type, two renderings; the glossary tolerates
  both as variants.

- **Plant ingredients read off English** -- Marshmerrow "Malvavisco"
  (marshmallow), Scathecraw "Úlcera", Roobrush "Rastrojo", Kresh Fiber
  "Fibra de Jaramago", Hackle-Lo "Hoja de Palma-Lo", Wolfsbane Petals
  "Perdición de Lobos" (wolfsbane is acónito), Heartwood "Corazón de la
  Madera" (heartwood is duramen), Fire Petal "Pétalos de Helecho de Fuego".
  Each invents or mistranslates a plant; none is in the glossary.

- **Glass** -- "Vidrio" (armour, weapons, ore veins) / "Cristal" (pottery).
  Defensible sense split (volcanic glass vs glassware) but undeclared; add
  a glossary variant so it stays deliberate rather than drifting.

- **Storage words** -- Warehouse "Bodega", Storeroom "Despensa", Storage
  "Almacén" across key names.
  Three Spanish words for one idea; bodega is a cellar and despensa a
  pantry.

- **Worn Key / Worn Imperial Key** -- "Raída" (2), "usada" (1).
  Raído is for cloth; a worn key is desgastada.

- **Faction ranks** -- Imperial Cult Primate "Cardenal" (a primate is a
  primado), Theurgist "Taumaturgo" (a theurgist is a teúrgo); Imperial
  Knights Gallant "Galán" (a leading man); vampire Reaver "Segador" (a
  reaper who mows); Blades/Thieves Operative "Operario" (a factory hand);
  Thieves Ringleader "Líder" / Mastermind "Cabecilla" (cabecilla is
  ringleader, cerebro is mastermind).
  Ranks were never in scope for pass 3; listed so the list exists.

- **Manor -> Feudo** (DECISIONS 14) and **Goldbrand -> Marca Dorada**
  (DECISIONS 24).
  Both are already known to be wrong on the English (a manor is a casa
  solariega, a fief is something else; "brand" is a blade, not a cattle
  brand) and were settled on other grounds. No new information -- just
  confirming the sweep did not clear them.

## Checked and correct

Fur/Hide/Leather/Bone/Chitin/Glass/Ebony/Adamantium/Dreugh/Netch/Silver/
Steel/Iron/Cloth material words; Mail = Cota de Malla, Plate = Plato,
Buckler = Rodela, Greaves, Pauldron, Bracer, Cuirass, Helm/Helmet,
Claymore, Dai-katana/Tanto/Wakizashi/Katana, Halberd, Spear, Saber, Club,
Staff, Mace, Warhammer, Dagger, Bow, Arrow, Dart, Crossbow, Tower Shield;
Jug/Pitcher/Flask/Bowl/Urn/Sack/Basket/Crate/Barrel/Keg/Pot/Tankard/Mug/
Bottle/Vase/Cupboard/Closet/Chest of Drawers; Robe/Shirt/Skirt/Pants/
Shoes/Boots/Belt/Ring/Amulet/Glove; potion tiers Bargain=Asequible,
Cheap=Barata, Standard=Normal, Quality=Calidad, Exclusive=Exclusiva; the
Common = Común tier; Chest = Cofre and every compound.
