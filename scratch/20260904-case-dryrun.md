# Sentence case: dry run

ROADMAP pass 4, DECISIONS 26. Groundwork; the numbers below are the state
before the pass ran. It has since been applied with `--demonyms`, which
DECISIONS 30 decided, so `src/` and `glossary.tsv` are converted: 4625 names
and 101 glossary rows, then 21 names and 12 hand corrections after the review
in section 4-5. The prose half is `scripts/demonyms.py`.

Command:

    python3 scripts/sentence_case.py --glossary glossary.tsv src/*/

Inputs:

- `scratch/20260904-proper-nouns.tsv` -- 776 protected words plus 34 multiword phrases (810 rows)
- `scratch/20260904-case-exceptions.tsv` -- record types, exact names and
  regexes the pass never touches, plus the policy recommendations

## 1. Counts

| | count |
|---|---|
| name fields in scope (`name` + `rank_names`, all types but Cell/PathGrid/Dialogue/DialogueInfo/Npc) | 7013 |
| names changed | 4497 |
| names untouched (already sentence case, or all-proper-noun) | 2423 |
| names exempt by the exception table | 93 |
| names carrying at least one word the tables do not know | 571 |
| distinct unknown words | 205 |
| glossary.tsv rows changed (`es` column and variants) | 83 |

"Unknown" here is a specific test, not a guess: the script builds the set of
every word the corpus writes in lower case anywhere in its 28919 lines of
prose, and flags any word it lowercases that is not in that set. A word never
once written lower case in the whole translation is either a proper noun the
table is missing or item-only vocabulary that prose never uses. In this run it
is overwhelmingly the second kind -- the 31-character UI truncations (`Izq`,
`Der`, `Hab`, `Arm`, `Asequibl`, `Exclusiv`) and material and quality words
that only ever appear on an item (`Peltre`, `Bambú`, `Magistral`, `Drenante`,
`Abrasadora`). The flag is a review queue, not an error.

The run with `--demonyms` (lowercasing `dwemer`, `nórdico`, `daédrico`, ...)
changes 4622 names instead of 4497: the demonym decision is worth 125 more
names, 2.8% of the pass.

## 2. What changes, by record type

| record type | names changed |
|---|---|
| Spell | 843 |
| Clothing | 494 |
| Book | 482 |
| Weapon | 481 |
| Container | 379 |
| Armor | 345 |
| MiscItem | 300 |
| Alchemy | 253 |
| Creature | 235 |
| Activator | 208 |
| Door | 185 |
| Light | 121 |
| Ingredient | 82 |
| Faction | 34 |
| Apparatus | 22 |
| Class | 14 |
| Lockpick | 6 |
| RepairItem | 5 |
| Probe | 5 |
| Race | 3 |
| **total** | **4497** |

`Faction` here is the 34 changed `rank_names`; the 27 Faction `name` fields
are exempt (organization proper names), as are Region and Birthsign names.

## 3. Sample of ordinary conversions

| before | after |
|---|---|
| Bote de Remos | Bote de remos |
| Espada de Hierro | Espada de hierro |
| Cofre de Madera | Cofre de madera |
| Alfombra Común (Trampa) | Alfombra común (trampa) |
| Escritorio del Carcelero | Escritorio del carcelero |
| Debilidad Horrenda a la Magia | Debilidad horrenda a la magia |
| Cinco Odas del Rey Wulfharth | Cinco odas del rey Wulfharth |
| Roca Mágica de Maar Gan | Roca mágica de Maar Gan |
| Página de Historia del Imperio | Página de historia del Imperio |
| Amuleto de la Sexta Casa | Amuleto de la Sexta Casa (unchanged, protected phrase) |

## 4. The 40 most doubtful conversions

Ranked by the strongest proper-noun signal available: how often the word the
pass lowercases is written capitalized *mid-sentence* in dialogue prose, given
that it is never written lower case there. Near-duplicates are collapsed after
the first dozen so the list shows 40 distinct problems, not 40 Sanguine belts.

| word(s) lowercased | mid-sentence capitals in prose | record | before | after |
|---|---|---|---|---|
| Arm, Sanguínea | 33 | `Clothing:sanguineamuletnimblearmor` | Amuleto Arm. Ligera Sanguínea | Amuleto arm. ligera sanguínea |
| Sanguínea | 33 | `Clothing:sanguineamuletenterprise` | Amuleto de Iniciativa Sanguínea | Amuleto de iniciativa sanguínea |
| Sanguínea | 33 | `Clothing:sanguineringfluidevasion` | Anillo de Evasión Sanguínea | Anillo de evasión sanguínea |
| Sanguínea | 33 | `Weapon:shortbow of sanguine sureflight` | Arco Corto d Puntería Sanguínea | Arco corto d puntería sanguínea |
| Sanguínea | 33 | `Spell:dynamic stolid armor` | Armadura Impasible Sanguínea | Armadura impasible sanguínea |
| Sanguínea | 33 | `Spell:dynamic nimble armor` | Armadura Ligera Sanguínea | Armadura ligera sanguínea |
| Sanguínea | 33 | `Spell:dynamic balanced armor` | Armadura Media Sanguínea | Armadura media sanguínea |
| Arm, Equilibr, Sanguínea | 33 | `Clothing:sanguinebeltbalancedarmor` | Cinto Arm. Equilibr. Sanguínea | Cinto arm. equilibr. sanguínea |
| Arm, Sanguínea | 33 | `Clothing:sanguinebeltstolidarmor` | Cinto Arm. Impasible Sanguínea | Cinto arm. impasible sanguínea |
| Ligereza, Sanguínea | 33 | `Clothing:sanguinebeltfleetness` | Cinto de Ligereza Sanguínea | Cinto de ligereza sanguínea |
| Sanguínea | 33 | `Clothing:sanguinebeltdenial` | Cinto de Negativa Sanguínea | Cinto de negativa sanguínea |
| Sanguínea | 33 | `Spell:dynamic safekeeping` | Custodia Sanguínea | Custodia sanguínea |
| Sanguínea | 33 | `Spell:dynamic fluid evasion` | Evasión Fluida Sanguínea | Evasión fluida sanguínea |
| Quemazón | 12 | `Book:sc_FiercelyRoastThyEnemy_unique` | Pergamino de Intensa Quemazón | Pergamino de intensa quemazón |
| Animunculi | 10 | `Book:bk_SecretsDwemerAnimunculi` | Secretos del Animunculi Dwemer | Secretos del animunculi Dwemer |
| Cerveceros | 9 | `Activator:furn_bannerd_goods_V_BFM` | Sala de Cerveceros y Pescadores | Sala de cerveceros y pescadores |
| Ligereza | 8 | `Clothing:belt of nimbleness` | Cinturón de Ligereza | Cinturón de ligereza |
| Mustias | 8 | `Book:bookskill_restoration1` | Espinillas Mustias | Espinillas mustias |
| Curtidores | 8 | `Activator:furn_bannerd_goods_V_TMH` | Sala de Curtidores y Mineros | Sala de curtidores y mineros |
| Tintoreros | 7 | `Activator:furn_bannerd_clothing_V_TDH` | Sala de Sastres y Tintoreros | Sala de sastres y tintoreros |
| Roehuesos | 6 | `Weapon:bonebiter_bow_unique` | Arco Roehuesos de Sul-Senipul | Arco roehuesos de Sul-Senipul |
| Colgantes | 6 | `Book:bk_hanginggardenswasten` | Jardines Colgantes... | Jardines colgantes... |
| Calvario, Funesto | 6 | `Book:sc_balefulsuffering` | Pergamino de Calvario Funesto | Pergamino de calvario funesto |
| Casquete | 5 | `Armor:icecap_unique` | El Casquete Glaciar | El casquete glaciar |
| Licenciado | 4 | `Faction:Imperial Legion` | Caballero Licenciado | Caballero licenciado |
| Argénteo | 3 | `Clothing:sanguineringsilverw` | Anillo Saber Argénteo Sanguíneo | Anillo saber argénteo sanguíneo |
| Transfigurante | 3 | `Clothing:sanguineringtransfigurw` | Anillo Transfigurante Sanguíneo | Anillo transfigurante sanguíneo |
| Áureo | 3 | `Clothing:sanguineringgoldenw` | Anillo d Saber Áureo Sanguíneo | Anillo d saber áureo sanguíneo |
| Sanguíneas | 3 | `Spell:dynamic martial craft` | Artes Marciales Sanguíneas | Artes marciales sanguíneas |
| Guirnalda | 3 | `Faction:Imperial Legion` | Caballero de la Guirnalda | Caballero de la guirnalda |
| Marc, Sanguíneas | 3 | `Clothing:sanguinebeltmartialcraft` | Cinto Artes Marc. Sanguíneas | Cinto artes marc. sanguíneas |
| Empalamiento | 3 | `Clothing:sanguinebeltimpaling` | Cinto d Empalamiento Sanguíneo | Cinto d empalamiento sanguíneo |
| Formulario | 3 | `Book:bk_AlchemistsFormulary` | El Formulario del Alquimista | El formulario del alquimista |
| Córneo | 3 | `Clothing:sanguinerglovehornyfist` | Guante d Puño Córneo Sanguíneo | Guante d puño córneo sanguíneo |
| Celo | 3 | `Creature:kagouti_mating` | Kagouti en Celo | Kagouti en celo |
| Córneo, Magistral | 3 | `Spell:masterful horny fist` | Puño Córneo Magistral | Puño córneo magistral |
| Argénteo, Magistral | 3 | `Spell:masterful silver wisdom` | Saber Argénteo Magistral | Saber argénteo magistral |
| Transfigurante, Insuperab | 3 | `Spell:surpassing transfiguring wisdom` | Saber Transfigurante Insuperab. | Saber transfigurante insuperab. |
| Transfigurante, Magistral | 3 | `Spell:masterful transfiguring wisdom` | Saber Transfigurante Magistral | Saber transfigurante magistral |
| Áureo, Magistral | 3 | `Spell:masterful golden wisdom` | Saber Áureo Magistral | Saber áureo magistral |

Reading the list: only the first block is a real decision. Everything from
`Quemazón` down is item-only vocabulary that prose happens never to use in
lower case, and lowercasing it is correct.

**`Sanguíneo/a` (33 names) is the one substantive question in the table.**
English calls these items "Sanguine Amulet of Enterprise": *Sanguine* is the
Daedric Prince's name used as a brand, not the colour adjective, so it behaves
like `Dwemer` and `Daédrico` -- a proper noun turned modifier. DECISIONS 21
settled which noun it agrees with but not its case. Recommend deciding it
together with the demonyms and, if demonyms stay capitalized, moving
`Sanguíneo/Sanguínea/Sanguíneos/Sanguíneas` into the proper-noun table as
`demonym` rows.

## 5. What to do before applying

1. Decide the demonyms (`Dwemer`, `Imperial`, `Nórdico/a`, `Daédrico/a`,
   `Enano/a`, `Dunmer`, `Orco/a`, ... -- 36 rows, category `demonym`). Not
   decided here, per GUIDELINES. Either run `--demonyms` or do not.
2. Decide the 44 words the 20260903 inventory marked ambiguous, carried into
   the proper-noun table with the `AMBIGUOUS` note (`Casa`, `San`, `Templo`,
   `Gremio`, `Imperio`, `Skaal`, `Stalhrim`, `Santa/Santo`, the compass
   directions, ...). They are protected by default, so a wrong answer leaves a
   stray capital rather than destroying a name.
3. Re-run the dry run and skim the `unknown:` rows once more; add any real
   proper noun found to the table rather than special-casing it in the script.
4. `python3 scripts/sentence_case.py --apply --glossary glossary.tsv src/*/`,
   then `just lint`, `just typecheck`, `just build`.
5. By hand, fix the prose that describes the old convention: the
   `glossary.tsv` header comment ("Item names use Title Case, which is the
   dominant pattern...") and the two glossary `notes` cells that say "Title
   Case"; the script rewrites the `es` and `variants` columns only.
6. Update GUIDELINES "Names" and set DECISIONS 26 to applied.

No name changes length in this pass, so the 31-character limit of DECISIONS 25
cannot be violated by it.
