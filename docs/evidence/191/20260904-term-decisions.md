# Pass 3 term decisions (2026-09-04)

Decision sheet for ROADMAP pass 3 (term consistency for names). Counts are
from `tmp/aligned.tsv` at f72e9ed: "names" = `name`/`rank_names` fields,
"prose" = every other field. `just lint` today: 706 rows, 442 of them
name-field rows over 377 distinct records. Name limit is 31 characters
(DECISIONS 15); a rename that pushes a record past it is listed.

Bethesda column = what the official Spanish localizations of Oblivion,
Skyrim or ESO use, only where I am confident; "n/a" = the term does not
occur there or I am not sure.

Answer the ASK block in one message ("A1 Casco, A2 Comun, ..."). Everything
under SETTLED goes ahead unless you object.

## ASK

| # | Term | Options (names / prose today) | Recommendation |
| --- | --- | --- | --- |
| A1 | Helm, Helmet | (a) Casco everywhere: rename 25. (b) Yelmo everywhere: rename 46 names + ~94 prose. (c) split by English word, Helm = Casco / Helmet = Yelmo: rename 13. Today: Casco 46 / Yelmo 25 names; Casco 94 / Yelmo 16 prose. Bethesda: Yelmo. | (a) Casco. Majority in both names and prose, same length as Yelmo; Helm vs Helmet is not a distinction Morrowind's English makes on purpose (base game says Helm, expansions say Helmet). |
| A2 | Common (quality tier: Shirt, Shoes, Robe, Pants, Skirt, Glove, Ring, Amulet) | (a) Normal (glossary today): rename 51 (30 clothing + all 21 Common Ring/Amulet, which are uniformly "Común" and were never in the glossary). (b) Común: rename 52 clothing. Today: Normal 59 / Común 51 tier names. Bethesda: n/a. | (b) Común. Same churn either way; Común is the natural tier word next to Cara / Extravagante / Exquisita and needs no change to the 21 jewelry records. If you prefer Normal, the jewelry must follow ("Anillo Normal") or the tier is split. |
| A3 | Bracer | (a) Muñequera (25 names, 10 prose). (b) Brazal (2 names: Templar bracers). Esposa (2, Slave's Bracer) stays as a deliberate pun (shackle) either way. Bethesda (Skyrim): Brazales. | (b) Brazal: the armor word (RAE: pieza de la armadura que cubre el brazo); muñequera is a wristband. 3 characters shorter, which un-abbreviates the four 31-char "Muñequera ... d Tela Puño Óseo" names. Cost: 25 renames, no overflow. |
| A4 | Claymore | (a) Claymore (6 names, feminine: "Claymore Daédrica"). (b) Mandoble (0 today). Either way the 5 "Espada Larga" claymores must change: Espada Larga is Longsword (10 names), a real collision. Bethesda (Skyrim greatsword): Mandoble. | (b) Mandoble: Spanish word, unambiguous, Bethesda's. 11 renames, no overflow. |
| A5 | Daedra Lord(s) / Daedric Prince(s) (prose only, 0 names) | English itself uses both: "Daedra Lord" ~70 and "Daedric/Daedra Prince" ~30. Today: "Lord(s) Daedra" 49 (mostly singular titles: "el Lord Daedra Azura"), Señor(es) Daedra 12, Príncipe(s) Daedra 26, Daédrico(s) 5. (a) 1:1: Daedra Lord = Señor Daedra, Daedric Prince = Príncipe Daedra. (b) unify to Príncipe(s) Daédrico(s), Bethesda's term. | (a) 1:1. Follows the English, extends DECISIONS 9 to the singular ("el Señor Daedra Azura"; "la Señora Daedra Azura" where the prince is female), and touches only the 49 "Lord Daedra" rows in pass 4. (b) would also rewrite the 12+26 rows that already agree with their English. |
| A6 | Ebony Mail, Lord's Mail | Today: Ebony Mail = Cota de Malla de Ébano (1 name) / Arnés de Ébano (1 name + 10 prose) / Malla de Ébano (1 book); Lord's Mail = Coraza del Señor (1 name) / Malla del Lord (1 name + 19 prose). (a) glossary today: Cota de Malla de Ébano + Coraza del Señor. (b) one pattern: Cota de Malla de Ébano + Cota de Malla del Señor. (c) short: Malla de Ébano + Malla del Señor. Bethesda (Skyrim): Cota de ébano. | (b). Both are cuirasses named "Mail"; one pattern, and "Arnés" (harness) and "Lord" (untranslated) go. 2 renames, 30 prose rows for pass 4. |
| A7 | Goldbrand, Eltonbrand | Today: Goldbrand = Estigma de Oro (1 name + 2 prose) / Marca Dorada (1 name + 1 prose); Eltonbrand = Estigma de Elton (1). "brand" here is the archaic word for a sword, so neither Marca (cattle brand) nor Estigma (stigma) is right, and the pair must match. (a) Marca Dorada + Marca de Elton (glossary today). (b) Estigma de Oro + Estigma de Elton (upstream's pair). (c) keep Goldbrand + Eltonbrand as proper names, like Chrysamere, Volendrung and Bloodskal (but upstream translated Keening, Sunder, Trueflame, Hopesfire). Bethesda: n/a (not sure). | (a) for pass 3 so the pair is consistent and the glossary stands; put a real rendering ("Hoja Dorada"?) on the pass 5 artifact list. |
| A8 | Jug | Today: Bombona 3 / Botella 1 (names); prose says "jarra de sujamma" 7x. (a) Bombona (glossary): to a Spaniard a bombona is a butane cylinder. (b) Cántaro: large clay jug, already used once for a redware pitcher. (c) Garrafa. Jarra stays a prose variant. Bethesda: n/a. | (b) Cántaro. 4 renames. |

## SETTLED

### Chest family (owner's rule: Cofre)
- Names: Cofre 216 / Baúl 118 / Arcón 108 / Cómoda 25 / Peto 1 (468 rows
  containing Chest). Prose: Cofre 45 / Baúl 10 / Arcón 3 / Pecho 29 (body).
- Upstream split plain "Chest" by mesh, not at random: `com_chest_02` =
  Baúl (63), `de_p_chest_02` = Arcón (40), `de_r_chest_01` = Cofre (43),
  `com_chest_01` = Arcón (14). The English does not make that distinction,
  so one word is right (GUIDELINES: one English name, one Spanish name).
- Examples: Container:com_chest_02 "Chest" -> "Baúl"; Container:de_p_chest_02
  "Chest" -> "Arcón"; Container:chest_andrano00 "Small Chest" -> "Arcón
  Pequeño"; Container:com_chest_02_vault_03 "Wooden Chest" -> "Baúl de
  madera".
- Compounds follow: Wooden Chest = Cofre de Madera (27/16/2), Small Chest
  = Cofre Pequeño (33/21), Large Chest = Cofre Grande (2 vs Baúl 3, Arcón
  2), Ornate Dwemer Chest = Cofre Dwemer Decorado (7/3/2), Ancient Chest =
  Cofre Antiguo, Old Chest = Cofre Viejo, Salyn Sarethi's Chest = Cofre de
  Salyn Sarethi (new string), "Small Ornate Dwemer Chest" = Cofre Pequeño
  Dwemer Decorado (adjective order fix at the same time).
- Other Chest words stay: Chest of Drawers = Cómoda (25, all agree;
  Bethesda: Cómoda); "Chest of Fire" (Armor, 1) = Peto de Fuego, kept
  because the English deliberately says Chest, not Cuirass; add a glossary
  line so Chest -> Cofre stops flagging it. Chest keys already say "cofre"
  (36 keys, lowercase; case is pass 6).
- 31 chars: one overflow. Container:com_chest_02_mg_supply "Baúl de
  Abastos Gremio de Magos" -> "Cofre de Abastos Gremio de Magos" (32);
  use "Cofre de Abastos del Gremio" or "Cofre Abastos Gremio de Magos".
- Bethesda: Cofre (Oblivion, Skyrim).
- Renames: 226 records.

### Greaves: Grebas
- Names: Grebas 15 / Canilleras 12. Prose: Grebas 10 / Canilleras 2.
  Canilleras is the expansion translator's word (adamantium, bm bear/wolf,
  Royal Guard, Her Hand's, Dark Brotherhood, Ancient Steel); the base game
  says Grebas.
- Examples: Armor:glass_greaves "Grebas de Vidrio"; Armor:adamantium_greaves
  "Canilleras de Adamantio".
- 31 chars: Grebas is shorter; no overflow.
- Bethesda (Oblivion): Grebas.
- Renames: 12. Update the glossary line "Her Hand's Greaves".

### Belt: Cinturón, with Cinto as the length variant
- Names: Cinturón 55 / Cinto 11. Prose: Cinturón 66 / Cinto 30.
- All 11 Cinto names are one set: the 10 Sanguine belts plus "Cinto
  Stendarran de Linus Iulus". 6 of the 11 overflow 31 with Cinturón
  ("Cinturón Artes Marciales Sanguíneo" = 34), so upstream's Cinto there
  was deliberate.
- Recommendation: Cinturón canonical; Cinto an accepted variant, used
  only where 31 bites, and the Sanguine set stays uniform as Cinto. Prose
  says Cinturón (pass 4, no length limit).
- Bethesda: n/a (no belts).
- Renames: 0.

### Staff: Bastón
- Names: Bastón 39 / Báculo 2 (the `_x` copies of Magnus and Hasedoki).
  Prose: Bastón 109 / Báculo 5.
- Bethesda (Skyrim): Bastón de Magnus.
- Renames: 2 (+5 prose).

### Cuirass: Coraza
- Names: Coraza 51 / Peto 0. Prose: Coraza 41 / Peto 1. Nothing to decide;
  Peto survives only in "Peto de Fuego" (see Chest). Bethesda (Oblivion):
  Coraza.
- Renames: 0.

### Gauntlet: Guantelete
- Names: Guantelete 21 (+6 abbreviated "Guant.") / Guante 22. Prose:
  Guantelete 22 / Guante 3. Guante is Glove (27 Clothing records, all
  Guante), so Guante for Gauntlet is a head-noun collision: "Guante Izq.
  del Puño Óseo" is both the Armor gauntlet and the Clothing glove today.
- Examples: Armor:daedric_gauntlet_left "Guantelete Daédrico Izq.";
  Armor:iron_gauntlet_left "Guante Izq. de Hierro".
- 31 chars: 7 of 22 overflow (+4 chars): Randagulf x2, Imperial Steel
  x2, Netch Leather x2, Nordic Fur Right. Use the existing "Guant."
  abbreviation there ("Guant. Izq. Puño de Randagulf"), as the snow and
  ancient gauntlets already do.
- Bethesda (Skyrim): Guanteletes.
- Renames: 22.

### "Sanguine" agrees with the effect, not the item
- 54 names: 8 unambiguously agree with the effect ("Cinto de Negativa
  Sanguínea", spell "Negativa Sanguínea"), 5 with the item, the rest are
  masculine both ways. Agreeing with the effect makes the item name contain
  the Spell name verbatim, which is what the English does ("Belt of
  [Sanguine Denial]").
- The 5 to change: sanguineamuletenterprise -> "Amuleto de Iniciativa
  Sanguínea" (31), sanguineringfluidevasion -> "Anillo de Evasión
  Sanguínea", sanguineshoesleaping -> "Zapatos de Salto Sanguíneo",
  sanguineshoesstalking -> "Zapatos de Acecho Sanguíneo",
  sanguinebeltmartialcraft -> "Cinto Artes Marciales Sanguíneas" is 32:
  use "Cinto Artes Marc. Sanguíneas" (28).
- Bonus: the three rings abbreviated to "Sang." fit unabbreviated:
  "Anillo Saber Argénteo Sanguíneo" (31), "Anillo Transfigurante
  Sanguíneo" (31), "Anillo Saber Oculto Sanguíneo" (29).
- Renames: 5 (+3 optional).

### Spell Breaker: Rompehechizos
- Names: Rompehechizos 1 (`_x`) / Triturador de Hechizos 1. Prose:
  Triturador de Hechizos 6 / Rompe-Conjuros 1 (bk_artifacts_tamriel).
- Bethesda (Skyrim): Rompehechizos.
- Renames: 1 (+7 prose).

### Ice Blade of the Monarch: Espada de Hielo del Monarca
- Names: Espada de Hielo 2 / 0 others. Prose: Espada de Hielo 12 / Sable
  de Hielo 2 (two journal-title lines "Culto Imperial: Sable de Hielo del
  Monarca") / Hoja de Hielo 1 (bk_artifacts_tamriel). It is a claymore, so
  Espada. Add the glossary line.
- Renames: 0 (+3 prose).

### Growl interjections (prose only)
- "Growl!" -> "¡Grrrr!" 17, "Graaaul!" 2 (missing the opening mark),
  "¡Graaaul!" 1, "¡Graaaaawl!" 1. "Growl." -> "Gruñido." 12, "Gemido." 1.
- Keep the mapping the corpus already has: "Growl!" = "¡Grrrr!",
  "Growl." = "Gruñido." Fixes: 5 rows.

### Rusted: Oxidado (glossary line is wrong today)
- glossary.tsv says Rusted -> Herrumbrado, which produces 30 of today's
  lint rows. Names: Oxidado 39 / Herrumbrado 2 (Rusty Dwemer Key, Rusted
  Riekling Blade). Prose: Oxidado 4 / 0.
- Fix the glossary line to Oxidado; rename 2. Resolves 30 lint rows.

### Crate: Caja
- Names: Caja 117 / Cajón 1 / Arcón 1. Prose: Caja 9 / Cajón 1. Bethesda
  (Skyrim): Caja. Renames: 2.

### Centurions: Centurión first (glossary stands)
- Names: Centurión Esfera 5 / Esfera Centurión 3; Centurión Araña 2 /
  Araña Centurión 6; Centurión de Vapor 5 / Vapor Centurión 6 ("Vapor
  Centurión Avanzado" is not Spanish word order). Prose: Centurión-first
  19 / noun-first 1. Also "Centurion Archer" -> "Arquero Centurión" (2,
  consistent, not in glossary): add it as "Centurión Arquero" for the same
  pattern, or accept it; I would rename for one pattern.
- Renames: 13 (+2 Archer).

### Drinking vessels (report item 3 stands, except Jug -> A8)
- Cup = Taza (1; Copa 5 incl. "House Dagoth cup", Vaso 2). Goblet = Cáliz
  (15 / Copa 2). Mug = Jarra (1 / Taza 1). Pitcher = Jarro (2 / Jarra 4 /
  Cántaro 1). Tankard = Pichel (2, consistent). Flask = Frasco (5 /
  Redoma 1). Bottle = Botella (14, consistent).
- The scheme keeps five different objects on five words; Jarra's
  majority for Pitcher loses to keeping Jarra for Mug. Bethesda (Skyrim)
  uses Copa for goblet, but Copa here is needed for the Cup variants.
- Renames: about 12 (Cup 4, Goblet 2, Mug 1, Pitcher 5, Flask 1),
  counting Silverware Cup = Copa de Plata and Limeware Cup = Copa de Barro
  as accepted variants (already in glossary).

### Pots and bowls: Vasija, Cuenco
- Pot names: Marmita 5 / Vasija 4 / Tarro 1 / Tiesto 1. The `misc_de_pot_*`
  meshes are decorative ceramic vessels, not cooking pots, so Vasija
  (glossary); "Pot" the Container (pot_01) = Puchero stays (it is a
  cooking pot). Bowl: Cuenco 20 / Tazón 1 / Taza 1.
- Renames: 7 pots, 2 bowls. Peach Glass Pot keeps "Marrón" (report item
  12): 2 records, both already say it; correct it only if you care.

### Small settled items (one line each)
- Ornate: Decorado 14 / Adornado 9 -> Decorado (glossary). 9 renames.
- Basket: Cesto 13 / Cesta 4 / Canasta 1 -> Cesto. 5 renames.
- Cupboard: Aparador 14 / Alacena 1 -> Aparador. 1 rename.
- Simple Key: Llave Sencilla 7 / Llave Simple 2 -> Sencilla. 2 renames
  (+ "A Simple Key" -> "Una Simple Llave", key_gshipwreck: leave, it is a
  sentence not the item name pattern; or "Una Llave Sencilla").
- Werewolf: Hombre lobo 16 / Hombre-Lobo 5 -> Hombre lobo (Bethesda:
  Hombre lobo). 5 renames.
- Golden Saint: Santo Dorado 4 / Santo de Oro 2 -> Santo Dorado
  (Bethesda, Shivering Isles: Santo dorado). 2 renames.
- Lantern: Farol 40 / Linterna 4 -> Farol. 4 renames.
- Cloth Sack: Saco de Tela 11 / Saco de Ropas 2 -> Saco de Tela. 2.
- Tower Shield: Escudo-Torre 13 / Escudo Torre 1 -> Escudo-Torre. 1.
  (The hyphen is un-Spanish; revisit with the case pass, not now.)
- Club: Garrote 8 / Porra 1 ("Spiked Club") / Palo 1 ("Goblin Club") ->
  Garrote. 2 renames.
- Resist Fire: "Resistir el Fuego" 3 / "Resistir Fuego" 1 -> el Fuego. 1.
- Dreamer: Soñador 19 / Soñadora 2 by NPC sex (pass 2 already fixed the
  three women). Add the glossary line with the variant. 0 renames.
- Invoice (Book): Albarán 1 / Factura 1 -> Factura (an invoice is a bill;
  albarán is a delivery note). 1 rename.
- Warlock: Brujo (report item 7). Note the Class "Witch" is also "Brujo"
  today; make it "Bruja" (the Glenmoril witches are women) or the two
  classes collide. 2 renames.
- Novice = Novicio (religious) / Novato (secular guild), Clerk =
  Escribano / Funcionario (Census and Excise), Associate = Afiliado:
  report items 5-6 stand. 0 renames.
- Helm uniques (report item 9): follow A1; Bloodworm Helm, Helm of Oreyn
  Bearclaw, Imperial Silver Helm each have one record on each word, so 3
  renames whichever way A1 goes.
- Auriel's Bow = Arco de Auriel (Bethesda: Arco de Auriel), Eleidon's
  Ward = Protección de Eleidon ("Égida de Eleidon" is a pass 5 idea),
  Hlervu Locket = Medallón (Dije 1 name + 9 prose), Skull Crusher =
  Rompecráneos, Umbra Sword = Espada de Umbra, Cuirass of the Savior's
  Hide = "de la Piel", Soul Ring = "del Alma", Ten Pace Boots = "de Diez
  Pasos", Spear of Bitter Mercy = "de la Amarga Piedad", Dart of
  Judgment = Dardo, Frostguard Robe = "Túnica de Resistencia: Hielo",
  Wild Durzog = Salvaje: glossary stands, 1 rename each (19 rows,
  including the Flamebolt/Viperbolt weapon variants already accepted).
- Lint false positives to silence with a variant, not a rename: Raw
  Ebony ingredient "Ébano" (1), "Key to Gimothran master burial" flagged
  under Master (1), Cell Door "Puerta de la Celda" (1, rename is fine
  too), Heavy Dwemer Door word order (1, rename).

## Glossary lines this sheet adds or changes

Change: Rusted -> Oxidado; Her Hand's Greaves -> Grebas de Sus Manos;
Lord's Mail per A6; Common * per A2; Jug per A8; Bloodworm Helm, Helm of
Oreyn Bearclaw, Imperial Silver Helm per A1.

Add head nouns: Helm/Helmet, Greaves, Belt (variant Cinto), Bracer,
Gauntlet, Staff, Cuirass, Claymore, Common Ring / Common Amulet, Chest of
Fire = Peto de Fuego, Ice Blade of the Monarch, Daedra Lord (singular,
per A5), Centurion Archer, Pot, Bowl, Tankard, Flask, Ornate, Dreamer
(variant Soñadora), Witch, Tower Shield, Club, Invoice, Growl (prose
mapping, for pass 4).

The Sanguine agreement rule is not expressible in glossary.tsv; record it
in DECISIONS (like entry 15) and check it in `scripts/typecheck.py`.

## Lint rows resolved

Name-field lint today: 442 rows, 377 distinct records. By family
(distinct records; the recommendations above rename or add a variant for
every one of them):

| Family | Records |
| --- | --- |
| Chest family (Chest, Wooden, Small, Large, Ornate Dwemer, Ancient, Old, Salyn Sarethi's) | 229 |
| Rusted (glossary fix + 2 renames) | 30 |
| Common clothing (A2 either way; with Común the glossary flips and 52 other records are renamed instead) | 30 |
| Artifact one-offs (Mail x2, Goldbrand, Eleidon, Auriel, Hlervu, Spell Breaker, Skull Crusher, Umbra, ...) | 19 |
| Drinking vessels, pots, bowls | 17 |
| Centurions | 13 |
| Basket, Werewolf | 5 + 5 |
| Lantern | 4 |
| Simple Key, Resist Fire, Helm uniques, Staff | 3 each |
| Crate, Golden Saint, Cloth Sack, Warlock | 2 each |
| Cupboard, Heavy Dwemer Door, Cell Door, Raw Ebony, Gimothran key | 1 each |
| Total | 377 -> 0 |

Not visible to lint today (no glossary line yet) but renamed by this
sheet: Helm 25 (A1a), Greaves 12, Gauntlet 22, Bracer 25 (A3b), Claymore
11 (A4b), Sanguine 5, Ornate 9, Pots/Bowls 9, Common jewelry 0 (A2b) or
21 (A2a), plus the one-line items (about 15). Prose rows carried to pass 4
after these decisions: about 190 (Daedra Lord 49, Lord's Mail 19, Arnés
de Ébano 10, Dije 9, Triturador 6, Cinto 30 where prose, and the rest of
today's 264 prose lint rows minus false positives).
