# Glossary curation report

## Size

99 entries in `glossary.tsv`: one for each of the 98 candidates in
`tmp/candidates.tsv`, plus one added bare head noun, `Lantern -> Farol`
(both "Paper Lantern" and "Travel Lantern" resolve to Farol, and the
Light record "Glass Lantern"/"Pilgrim's Lantern" already use it).

## Outright errors and typos found

| English | Current Spanish | Record | Suggested fix |
| --- | --- | --- | --- |
| Chest of Drawers | Cofre de cajone | Container `bm_drawers_clothing` | Cómoda |
| Goblet | Caliz | MiscItem `misc_com_metal_goblet_02` | Cáliz |
| Dead Hero | Heroina Muerta | Npc `thief dead 00`, `thief dead 01`, `wizard dead 01` | Heroína Muerta |
| Masterful Red Wisdom | Saber Rojo Majistral | Spell `masteful red wisdom` | Saber Rojo Magistral |
| Warlock's Ring | Anillo del Warlock | Clothing `ring_warlock_unique_x` | Anillo del Brujo (left untranslated) |
| Assassin | Assassin | Faction `dark brotherhood` rank_names[7] | Asesino (left untranslated) |
| Chitin Arrow | Flecha Chitin | Weapon `bm_arrow_riekling_uni` | Flecha de Quitina (material untranslated) |
| Jug | Botella | MiscItem `misc_com_bottle_07_float` | Bombona (Botella is the separate "Bottle" item) |
| Crate | Cajón | Container `crate_01_float1` | Caja |
| Crate | Arcón | Container `de_p_chest_02_miles` | Caja |
| Common Robe | túnica Común | Clothing `common_robe_eot` | Túnica Normal (lowercase head word) |
| Rowboat | Bote de remos | Activator `a_ex_colonyboat` | Bote de Remos (Title Case) |
| The Horror of Castle Xyr | El horror del Castillo Xyr | Book `bk_playscript` | El Horror del Castillo Xyr |
| Wooden Chest | Arcón de madera / Baúl de madera | Container `com_chest_01_arrows`, `com_chest_02_vault_03` | Cofre de Madera |

Other lowercase-only slips of the same kind, all covered by the glossary but
not repeated above: "Cofre pequeño" (Small Chest), "Saco de tela" (Cloth
Sack), "Barril de madera" (Wooden Barrel), "Liquen negro"/"Liquen verde"
(Ingredient records), "Ébano en bruto" (Raw Ebony), "Antigua Llave daédrica
oxidada", "Cojitranco Corprus " (stray trailing space on both sides).

Note that the accent and capitalisation cases (Caliz, Heroina, "túnica
Común", "El horror...") do NOT show up in `tmp/lint.tsv`: `glossary.py`
folds case and accents when matching, by design.

Two mistranslations outside the candidate list, spotted in passing and worth
a look: Clothing "Robe of Burdens" -> "Anillo de Sobrecarga" (ring, not
robe), and Armor "Storm Helm" -> "Escudo de Tormenta" (shield, not helm).

## Upstream English-side data bugs (not translation errors)

Several "candidates" are two different records that share one English name
because vanilla Morrowind has the wrong string in the record. The Spanish is
correct for the actual object, so these are entered as accepted variants,
not as errors:

- `expensive_skirt_03` is named "Expensive Shirt" in English; Spanish "Falda
  Cara" (skirt) is right. Task brief listed this as a mistranslation; it is
  actually the English that is wrong.
- Spell `hand of azura` is named "Hand of Dagoth"; Spanish "Mano de Azura".
- Spell `surpassing sureflight` is named "Surpassing Sunlight"; Spanish
  "Tiro Insuperable".
- Weapon `silver shardskewer` is named "Silver Flameskewer"; Spanish
  "Espiga de Plata de Esquirlas".
- Weapon `silver_staff_dawn_uniq` is named "Silver Staff"; Spanish "Bastón
  del Alba de Plata".
- Flamebolt and Viperbolt each name both a Spell and a crossbow-bolt Weapon;
  Llamarada/Rayo de Víbora for the spells, Saeta de ... for the ammo.

## Judgment calls to double check

1. **Chest -> Cofre.** Cofre (69) / Baúl (68) / Arcón (67) is a three-way
   tie; Cofre was picked because the compounds (Wooden Chest, Small Chest)
   already favour it. This drives 239 of the 605 lint rows, so it is the
   single most expensive decision in the file.
2. **Common -> Normal**, uniformly (Camisa/Túnica/Falda Normal, Pantalones
   Normales, Zapatos Normales). "Zapatos Normales" is the minority form (5
   vs 6); chosen for uniformity.
3. **Drinking vessels.** Cup -> Taza, Goblet -> Cáliz, Mug -> Jarra,
   Pitcher -> Jarro, Jug -> Bombona. Dialogue says "una jarra de sujamma"
   for a jug, so Jarra is accepted as a variant of Jug rather than made
   canonical, to keep Jarra for Mug.
4. **Centurions.** Centurión stays the head noun: "Centurión Esfera",
   "Centurión Araña", "Centurión de Vapor". "Araña Centurión" was the
   majority (4 vs 2) and was overruled for consistency.
5. **Novice -> Novicio, variant Novato**: Novicio for Imperial Cult and
   Temple, Novato for Blades/Census and Excise. Kept as a real sense split.
6. **Clerk -> Escribano, variant Funcionario** for Census and Excise, where
   the civil-service reading is better.
7. **Warlock -> Brujo**, so the Class record stops colliding with Sorcerer,
   which is already Hechicero. Matches Warlock's Ring -> Anillo del Brujo.
8. **Lord's Mail -> Coraza del Señor** and **Ebony Mail -> Cota de Malla de
   Ébano** translate "Mail" two different ways. Both artifacts are cuirasses;
   if you prefer one pattern, "Cota de Malla del Señor" is the alternative.
9. **Helm -> Casco** for the three unique helms (Bloodworm, Oreyn Bearclaw,
   Imperial Silver). Yelmo is used elsewhere for "Helmet"; the split is by
   English head word, which is not fully consistent in the existing data.
10. **Salyn Sarethi's Chest -> Cofre de Salyn Sarethi** is a new string:
    neither existing rendering (Baúl / Arcón) matched the canonical Chest.
    Same for "Jarra Dwemer" vs "Jarro Dwemer Decorado" being deliberately
    different words.
11. **Goldbrand -> Marca Dorada**, **Eleidon's Ward -> Protección de
    Eleidon**, **Auriel's Bow -> Arco de Auriel**: coin-flips between two
    one-off renderings, decided on literalness.
12. **Peach Glass Pot -> Vasija de Cristal Marrón** keeps "Marrón" although
    the English colour is peach; both existing renderings already did.
13. Several entries carry plural/inflected Spanish variants (Vampiros,
    Envenenado, Adoradores, Resistencia al Fuego, ...). These exist only to
    stop the checker firing on ordinary prose; they are not alternative
    names and should not be used in record names.

## Lint result

`python3 scripts/glossary.py check glossary.tsv tmp/aligned.tsv`
-> **605 divergences** (`tmp/lint.tsv`).

Of those, 419 are `name` / `rank_names` fields, i.e. records that should
simply be renamed, and 186 are `text`/`description` prose. Most of the prose
rows are also real: books and dialogue calling an artifact by a name the
item record does not use (Lord's Mail, Ebony Mail, Hlervu Locket, Spell
Breaker, Goldbrand, Salyn Sarethi's Chest). The remaining false positives
are generic uses of a common word (chest as part of the body, "I don't
associate with criminals", "resistance to fire") and are roughly 12-15% of
the output. Down from 725 rows before the variant tuning.

### Top 10 terms by divergences

| Term | Rows |
| --- | --- |
| Chest | 239 |
| Small Chest | 22 |
| Lord's Mail | 22 |
| Wooden Chest | 21 |
| Resist Fire | 15 |
| Ebony Mail | 14 |
| Vampire | 13 |
| Common Shirt | 13 |
| Associate | 13 |
| Hlervu Locket | 11 |

(Chest, Small Chest and Wooden Chest overlap: a "Wooden Chest" record is
counted once under each term that matches it.)
