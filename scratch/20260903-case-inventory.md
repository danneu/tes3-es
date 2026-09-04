# Case inventory: sizing a Title Case -> sentence case pass

Scope: rows of `tmp/aligned.tsv` where `field` is `name` or starts with
`rank_names`, and where the Spanish differs from the English. Identical
strings (untranslated proper names) are excluded.

**7085 rows** are in scope (11075 `name` rows + 204 `rank_names` rows = 11279 total;
the rest are identical en/es).

Small words ignored when judging case, per the brief:
`de del la las el los y en con a al para por`.

## 1. Counts

| bucket | rows |
|---|---|
| in scope (name / rank_names, es != en) | 7085 |
| single word | 1415 |
| multiword | 5670 |

Of the 5670 multiword names, judging only non-initial words that are not in
the small-word list:

| case pattern | rows | share of multiword |
|---|---|---|
| Title Case (every significant non-initial word capitalized) | 5355 | 94.4% |
| sentence case (no significant non-initial word capitalized) | 99 | 1.7% |
| mixed | 216 | 3.8% |

The convention is close to uniform: 94% strict Title Case. The 99 "sentence
case" rows include names whose only non-initial words are small words
(`Bote de remos`-shaped), so the true count of deliberate sentence case is
lower still.

## 2. Capitalized non-initial words

Collecting every capitalized non-initial, non-small word across the 5670
multiword names:

| | count |
|---|---|
| total occurrences | 8563 |
| distinct words | 2260 |
| distinct words with 2+ occurrences | 1053 |

### Classification method

Classes are (a) common noun/adjective, (b) proper noun that must stay
capitalized, (c) demonym or material adjective that Spanish lowercases,
(d) ambiguous.

The classification is not purely manual. The corpus itself supplies a strong
signal: **a word that is never once written in lowercase across the 28919
lines of Spanish dialogue prose is almost always a proper noun.** Applying
that test to the 2260 distinct words splits them cleanly, and I then hand-
corrected it with three curated lists:

- an explicit class (a) override list (~250 words) for things that never
  appear lowercase in prose but are plainly common: abbreviations and
  31-character truncations (`Izq`, `Der`, `Hab`, `Arm`, `Asequibl`, `Aseq`,
  `Exclusiv`, `Secrt`, `Eléctr`), item-only vocabulary that prose never uses
  (`Peltre`, `Adamantio`, `Bambú`, `Abrasadora`, `Magistral`, `Drenante`),
  and coined creature/plant words;
- an explicit class (c) list of 33 demonyms and people-names;
- an explicit class (d) list of 47 words with a stated reason each.

Everything else falls to class (a) by default. Result:

| class | distinct words | occurrences | distinct with 2+ occurrences |
|---|---|---|---|
| (a) common noun / adjective | 1476 | 6670 | 740 |
| (b) proper noun, keep capitalized | 704 | 1320 | 253 |
| (c) demonym / material adjective | 33 | 371 | 23 |
| (d) ambiguous, needs a human | 47 | 202 | 37 |

The class (b) list -- **704 words** -- is the proper-noun seed list this
inventory was meant to produce. It is dominated by Morrowind person and
place names (`Divayth`, `Aryon`, `Kogoruhn`, `Nchuleftingth`), Great House
names, Daedric Prince names, and Nord epithet surnames
(`Corazón-de-Piedra`, `Persigue-Lobos`, `Melena-Helada`).

### Class (d): ambiguous, with reasons

| word | count | reason |
|---|---|---|
| Casa | 18 | Great House (`Casa Dagoth`) vs `casa` the building |
| San | 23 | `san` is lowercase before a saint's name but capitalized in place names (`Cantón de San Delyn`) |
| Skaal | 12 | tribe/people name; Spanish lowercases peoples, but it is also a settlement name (`Aldea Skaal`) |
| Almsivi | 9 | deity triad acronym, used adjectivally in `Intervención Almsivi` |
| Imperio | 11 | the Empire as a polity vs generic `imperio` |
| Propylon | 10 | Dunmer term of art, capitalized in-world but arguably a common noun |
| Templar | 8 | Temple order member vs verb / common noun |
| Templares | 2 | Temple order members vs common noun |
| Templo | 4 | the Tribunal Temple (institution) vs a generic temple building |
| Gremio | 6 | named Guilds (`Gremio de Magos`) vs generic guild |
| Consejo | 3 | the Grand Council vs generic council |
| Legión | 3 | organization (Legión Imperial) vs common noun `legion` |
| Ministerio | 4 | `Ministerio de la Verdad` (proper) vs generic ministry |
| Abadía | 2 | named abbey vs common noun |
| Censo | 2 | Census and Excise office (institution) vs common noun |
| Armiger | 3 | Buoyant Armiger order title, unclear if proper in Spanish |
| Ordenanza | 2 | Ordinator as an order title vs common noun |
| Apóstol | 2 | Temple rank/title vs common noun |
| Inquisidor | 2 | Temple rank/title vs common noun |
| Nerevarine | 1 | prophesied title; may be a role (lowercase) or a name |
| Morag | 1 | part of the `Morag Tong` organization name |
| Tong | 1 | part of the `Morag Tong` organization name |
| Wyrd | 7 | Wyrd Tree / Wyrd sisters; loanword used as both name and modifier |
| Stalhrim | 5 | material name of Nord origin; material or proper substance |
| Molagmer | 2 | Dunmer word used as a modifier |
| Santo | 4 | saint title vs adjective |
| Santa | 4 | saint title vs adjective |
| Este | 3 | compass direction (lowercase) vs part of a region name |
| Norte | 2 | compass direction (lowercase) vs part of a region name |
| Oeste | 2 | compass direction (lowercase) vs part of a region name |
| Sur | 1 | compass direction (lowercase) vs part of a region name |
| Anuad | 2 | title of a work (`Anuad Pictórico`) vs in-world common noun |
| Ícaro | 2 | mythological name used as a product name (`Suerte de Ícaro`) |
| Panacea | 2 | generic remedy noun vs artifact name |
| Aegis | 1 | loanword used as an artifact name |
| Nirn | 1 | world name, always proper, but appears adjectivally |
| Ysmir | 1 | epithet/deity name used as a title |
| Firmamento | 1 | the Firmament (in-world cosmology work) vs common noun |
| Sector | 1 | map sector label vs common noun |
| I II III IV V VI VII VIII | 8 words, 32 total | roman numerals in book volume titles; not words, must stay uppercase |

### Full classified list (2+ occurrences)

1053 words, ordered by count.

| word | count | class | example name |
|---|---|---|---|
| Madera | 171 | a | Libro Grabados d Madera de No-h |
| Acero | 127 | a | Botas Imperiales de Acero |
| Dwemer | 113 | c | Palanca Dwemer |
| Plata | 97 | a | Coraza Imperial de Plata |
| Normal | 90 | a | Poción de Sobrecarga Normal |
| Hierro | 83 | a | Botas de Hierro |
| Fuego | 81 | a | Resistencia al Fuego Normal |
| Imperial | 74 | c | Alquímia Imperial |
| Hielo | 65 | a | Estatua de Hielo Hombre-lobo |
| Izq | 64 | a | Muñequera Izq. de Adamantio |
| Der | 60 | a | Guantelete Der. de Oso |
| Pequeño | 58 | a | Arcón Pequeño |
| Común | 56 | a | Alfombra Común (Trampa) |
| Vivec | 54 | b | Santuario de la Furia de Vivec |
| Vidrio | 49 | a | Botas de Vidrio |
| Calidad | 46 | a | Poción de Sobrecarga de Calidad |
| Ébano | 45 | a | Arnés de Ébano |
| Esquirlas | 41 | a | Anillo Brutal de Esquirlas |
| Hueso | 39 | a | Guantelete de Hueso Danzante |
| Habilidad | 37 | a | Drenar Habilidad Acrobacias |
| Rayos | 37 | a | Pergamino de Explosión: Rayos |
| Sermón | 37 | a | 36 Lecciones de Vivec, Sermón 2 |
| Asequible | 35 | a | Poción de Sobrecarga Asequible |
| Esclavo | 35 | a | Esposa Izq. de Esclavo |
| Víbora | 35 | a | Anillo Brutal de Rayo de Víbora |
| Barata | 34 | a | Poción de Sobrecarga Barata |
| Enfermedad | 34 | a | Poción Curar Enfermedad Común |
| Guerra | 34 | a | La Guerra del Primer Consejo |
| Rojo | 34 | a | Yelmo de Piel Rojo Coloviano |
| Magia | 33 | a | Fortalecer Magia Asequible |
| Oxidada | 33 | a | Palanca Oxidada |
| Sanguíneo | 32 | a | Amuleto de Iniciativa Sanguíneo |
| Corprus | 30 | a | Cojitranco Corprus |
| Reina | 30 | a | La Reina Loba, Libro VIII |
| Oso | 29 | a | Botas de Oso |
| Cuero | 28 | a | Botas de Cuero Nórdico |
| Daédrica | 28 | c | Coraza Daédrica |
| Maestro | 28 | a | Alambique de Gran Maestro |
| Sagrada | 28 | a | Palabra Sagrada |
| Drenante | 27 | a | Toque Drenante: Acrobacias |
| Grande | 27 | a | Baúl Grande |
| Lobo | 27 | a | Botas de Lobo |
| Magistral | 27 | a | Bálsamo Magistral de Balyna |
| Veneno | 27 | a | Poción de Curar Veneno |
| Audaz | 26 | a | Aumento Audaz: Acrobacias |
| Exclusiva | 26 | a | Poción de Sobrecarga Exclusiva |
| Cruel | 25 | a | Susurro Cruel |
| Insuperable | 25 | a | Armadura Media Insuperable |
| Redoran | 24 | b | Cantón Redoran |
| Salvaje | 24 | a | Pergamino de Tiranía Salvaje |
| Barro | 23 | a | Lámpara de Barro Rojo |
| Extravagante | 23 | a | Amuleto Extravagante de Zafiro |
| Fuerza | 23 | a | Fortalecer Fuerza Asequible |
| Horrenda | 23 | a | Debilidad Horrenda al Fuego |
| San | 23 | d | Cantón de San Delyn |
| Nórdica | 22 | c | Coraza Nórdica de Malla |
| Nórdico | 22 | c | Aguamiel Nórdico |
| Oscura | 22 | a | Grieta Oscura |
| Telvanni | 22 | b | Cantón Telvanni |
| Abrasadora | 21 | a | Cuchilla de Hierro Abrasadora |
| Armadura | 21 | a | Cinturón de la Armadura de Dios |
| Libro | 21 | a | El Libro Azul de los Acertijos |
| Mayor | 21 | a | Pergamino: Dominación Mayor |
| Resistencia | 21 | a | Fortalece Resistencia Asequible |
| Ceniza | 20 | a | Batata de Ceniza |
| Electricidad | 20 | a | Resistencia Electricidad Aseq. |
| Larga | 20 | a | Espada Larga Vinculada |
| Quitina | 20 | a | Botas de Quitina |
| Real | 20 | a | Botas de la Guardia Real |
| Suerte | 20 | a | Poción de Suerte del Tonto |
| Bambú | 19 | a | Candelabro de Bambú |
| Barrera | 19 | a | Pergamino de la Quinta Barrera |
| Corta | 19 | a | Drenar Habilidad Espada Corta |
| Ejecución | 19 | a | Mandato Real de Ejecución |
| Luz | 19 | a | Extraña Luz Enana |
| Manos | 19 | a | Botas de Sus Manos |
| Nieves | 19 | a | Botas de Oso de las Nieves |
| Normales | 19 | a | Pantalones Normales |
| Sus | 19 | a | Botas de Sus Manos |
| Tela | 19 | a | Muñequera Izq. de Tela |
| Velocidad | 19 | a | Fortalecer Velocidad Asequible |
| Voluntad | 19 | a | Fortalecer Voluntad Asequible |
| Casa | 18 | d | La Casa de los Problemas |
| Centurión | 18 | a | Arquero Centurión |
| Cuerpo | 18 | a | Pergamino: Pureza del Cuerpo |
| Dagoth | 18 | b | Casa Dagoth |
| Hlaalu | 18 | b | Cantón Hlaalu |
| Muerto | 18 | a | Ordenanza de Élite Muerto |
| Tormenta | 18 | a | Escudo de Tormenta |
| Cara | 17 | a | Túnica Cara |
| Daédrico | 17 | c | Rostro Daédrico de Inspiración |
| Enana | 17 | c | Extraña Luz Enana |
| Negro | 17 | a | Club del Shalk Negro |
| Papel | 17 | a | Farol de Papel |
| Pequeña | 17 | a | Ostra Pequeña |
| Robusto | 17 | a | Cofre Dwemer Robusto |
| Salud | 17 | a | Fortalecer Salud Asequible |
| Sanguínea | 17 | a | Amuleto Arm. Ligera Sanguínea |
| Adamantio | 16 | a | Botas de Adamantio |
| Agilidad | 16 | a | Fortalecer Agilidad Asequible |
| Escrito | 16 | a | Honorable Escrito de Ejecución |
| Fatiga | 16 | a | Fortalecer Fatiga Asequible |
| Hab | 16 | a | Drenar Hab. Arma Contundente |
| Malla | 16 | a | Botas Nórdicas de Malla |
| Negra | 16 | a | La Oscuridad más Negra |
| Pesada | 16 | a | Pergamino: Carne Pesada d Fader |
| Batalla | 15 | a | Escudo de Batalla Dwemer |
| Bronce | 15 | a | Puerta de Bronce |
| Inteligencia | 15 | a | Fortalecer Inteligencia Asequib |
| Kwama | 15 | a | Nido de Huevo de Kwama |
| Llave | 15 | a | Poción de Detectar Llave |
| Mercader | 15 | a | Verick Germain: Mercader |
| Netch | 15 | a | Coraza de Cuero Cocido de Netch |
| Personalidad | 15 | a | Fortalecer Personalidad Asequib |
| Sangre | 15 | a | Escudo de Gesta de Sangre |
| Superior | 15 | a | Llave de Banco Redoran Superior |
| Armero | 14 | a | Hodlismod: Armero |
| Caro | 14 | a | Amuleto Caro |
| Celda | 14 | a | Puerta de Celda |
| Corazón | 14 | a | Yelmo del Corazón del Lobo |
| Crudo | 14 | a | Adamantio Crudo |
| Eléctrico | 14 | a | Anillo de Rayo Eléctrico |
| Espada | 14 | a | Parte Rota de Espada Dwemer |
| Habitación | 14 | a | La Habitación Cerrada |
| Hermandad | 14 | a | Botas de la Hermandad Oscura |
| Mago | 14 | a | El Mago |
| Piedra | 14 | a | Corazón de Piedra |
| Puerta | 14 | a | Santuario de Puerta Espiritual |
| Puño | 14 | a | Guante Izq. del Puño Óseo |
| Viaje | 14 | a | Linterna de Viaje |
| Comunes | 13 | a | Mercancías Comunes Hlaalu |
| Decorado | 13 | a | Cofre Dwemer Decorado |
| Guardia | 13 | a | Botas de la Guardia Real |
| Maldita | 13 | a | Invisibilidad Maldita |
| Piel | 13 | a | Coraza de Piel del Salvador |
| Sombra | 13 | a | Poción de Sombra Asequible |
| Trama | 13 | a | Arbusto de Trama |
| Agua | 12 | a | Piedra del Agua |
| Alma | 12 | a | Pergam. Alma Podrida de Drathis |
| Caros | 12 | a | Pantalones Caros |
| Cazador | 12 | a | Amuleto Velocidad del Cazador |
| Escudo | 12 | a | Poción de Escudo de Fuego Asequ |
| Feudo | 12 | a | Venta del Feudo Rethan |
| Hechizo | 12 | a | Absorción de Hechizo Asequible |
| Largo | 12 | a | Anillo de Largo Alcance |
| Mordisco | 12 | a | Anillo de Mordisco del Corazón |
| Skaal | 12 | d | Calavera de un guerrero Skaal |
| Verde-Amarga | 12 | a | Planta de Verde-Amarga |
| Vinculada | 12 | a | Coraza Vinculada |
| Derecho | 11 | a | Guantelete Derecho de Sus Manos |
| Divayth | 11 | b | Respuesta de Divayth Fyr |
| Imperio | 11 | d | Breve Historia del Imperio: v 1 |
| Indomable | 11 | a | Torpeza Indomable |
| Indoril | 11 | b | Botas Indoril |
| Ligera | 11 | a | Amuleto Arm. Ligera Sanguínea |
| Severa | 11 | a | Maldición Severa: Agilidad |
| Veloz | 11 | a | Poción Podrida de Nado Veloz |
| Óseo | 11 | a | Guante Izq. del Puño Óseo |
| Antiguo | 10 | a | Guant. Izq. Antiguo de Acero |
| Barato | 10 | a | Fortalecer Agilidad Barato |
| Curar | 10 | a | Poción de Curar Plaga |
| Dunmer | 10 | c | Taberna Dunmer |
| Eléctrica | 10 | a | Pergamino: Descarga Eléctrica |
| Esqueleto | 10 | a | Pergamino de Convocar Esqueleto |
| Glenmoril | 10 | b | Nota de la Bruja de Glenmoril |
| Gris | 10 | a | Pergamino de Muerte Gris |
| Llamas | 10 | a | Túnica de Reflejo de Llamas |
| Media | 10 | a | Armadura Media |
| Ojo | 10 | a | Pergamino: Ojo Experto d Dedres |
| Peltre | 10 | a | Candelabro de Peltre |
| Podrida | 10 | a | Poción Podrida Curar Enfermedad |
| Propylon | 10 | d | Índice Propylon de Andasreth |
| Raída | 10 | a | Una Raída Puerta de Cueva |
| Roja | 10 | a | Mapa de la Montaña Roja |
| Veloth | 10 | b | Santuario de San Veloth |
| Verde | 10 | a | Anillo d Saber Verde Sanguíneo |
| Abrasador | 9 | a | Pergamino del Castigo Abrasador |
| Almsivi | 9 | d | Pergamino Intervención Almsivi |
| Azura | 9 | b | Estatua de Azura |
| Barenziah | 9 | b | Biografía de Barenziah: v. I |
| Bestia | 9 | a | Piedra de la Bestia |
| Boethiah | 9 | b | Santuario Arruinado de Boethiah |
| Distancia | 9 | a | Absorber Agilidad [Distancia] |
| Dorada | 9 | a | La Cinta Dorada del Mérito |
| Dragón | 9 | a | Coraza de Hueso de Dragón |
| Encantamiento | 9 | a | Poción Detectar Encantamiento |
| Enfermo | 9 | a | Alit Enfermo |
| Espantosa | 9 | a | Bola de Electricidad Espantosa |
| Exclusivo | 9 | a | Fortalecer Agilidad Exclusivo |
| Goblin | 9 | a | Rodela Goblin |
| Izquierdo | 9 | a | Guante Izquierdo |
| Loba | 9 | a | La Reina Loba, Libro VIII |
| Parlante | 9 | a | Estatua Parlante de Azura |
| Parálisis | 9 | a | Resistir Parálisis |
| Plaga | 9 | a | Poción de Curar Plaga |
| Restauración | 9 | a | Perg.: Restauración corporal |
| Saber | 9 | a | Anillo del Saber Transcendente |
| Silencio | 9 | a | Poción de Silencio Asequible |
| Viviente | 9 | a | Muerto Viviente |
| Abichado | 8 | a | Elíxir Abichado Fabricante |
| Alquimista | 8 | a | Cienne Sintieve: Alquimista |
| Antepasado | 8 | a | Anillo de Antepasado |
| Aprendiz | 8 | a | Alambique de Aprendiz |
| Arrojadiza | 8 | a | Estrella Arrojadiza de Quitina |
| Baile | 8 | a | Un Baile en el Fuego, Cap. 1 |
| Bal | 8 | b | Estatua de Molag Bal |
| Campeón | 8 | a | Cinturón de Campeón |
| Derecha | 8 | a | Muñequera Derecha de Adamantio |
| Diabólico | 8 | a | Cefalópodo Diabólico |
| Dreugh | 8 | a | Coraza de Dreugh |
| Gran | 8 | a | Alambique de Gran Maestro |
| Guar | 8 | a | Huella de Guar |
| I | 8 | d | Biografía de Barenziah: v. I |
| II | 8 | d | Biografía de Barenziah: v. II |
| Lunar | 8 | a | Cangrejo Lunar Diabólico |
| Magos | 8 | a | Gremio de Magos |
| Mano | 8 | a | Perg. de Mano del Cielo de Uth |
| Molag | 8 | b | Estatua de Molag Bal |
| Parte | 8 | a | Misterio de Talara, Parte 1 |
| Raído | 8 | a | Cofre Raído |
| Tel | 8 | b | Amuleto de Tel Fyr |
| Templar | 8 | d | Brazal Templar Imperial Izq. |
| Tirador | 8 | a | Guardia Hlaalu Tirador de 1ª  |
| Vapor | 8 | a | Extraño Aparato de Vapor |
| Venenosa | 8 | a | Canción Venenosa I |
| Vinculado | 8 | a | Guantelete Izq. Vinculado |
| Zenithar | 8 | b | Mano Izquierda de Zenithar |
| Almalexia | 7 | b | Homilías d la Bendita Almalexia |
| Amarillo | 7 | a | Calavera de Griss el Amarillo |
| Ancha | 7 | a | Espada Ancha de Ébano |
| Arma | 7 | a | Desintegrar Arma |
| Armas | 7 | a | Contrato de Armas y Armaduras |
| Aryon | 7 | b | Mensaje del Maestro Aryon |
| Blanco | 7 | a | Yelmo de Piel Blanco Coloviano |
| Bruja | 7 | a | Nota de la Bruja de Glenmoril |
| Caius | 7 | b | Paquete para Caius Cosades |
| Caldera | 7 | a | Gremio de Magos de Caldera |
| Cap | 7 | a | Un Baile en el Fuego, Cap. 1 |
| Cieno | 7 | a | Esponja de Cieno |
| Cueva | 7 | a | Santuario de la Cueva Koal |
| Daedra | 7 | c | Aedra y Daedra de Tarer |
| Desatada | 7 | a | Extenuación Desatada |
| Diamantes | 7 | a | Veta de Diamantes |
| Dren | 7 | b | Anotaciones de Envíos de Dren |
| Frío | 7 | a | Resistencia al Frío Asequible |
| Fuerte | 7 | a | Prisioneros del Fuerte Pelagiad |
| Hacha | 7 | a | El Hombre Hacha |
| Herrero | 7 | a | Dandera Selaro: Herrero |
| Historia | 7 | a | Breve Historia del Imperio: v 1 |
| Honor | 7 | a | El Honor entre Ladrones |
| Horrendo | 7 | a | Anillo Horrendo de Llamarada |
| Imperiales | 7 | c | Mercancías Imperiales |
| Infestado | 7 | a | Alit Infestado |
| Lord | 7 | a | Malla del Lord |
| Luchador | 7 | a | Anillo de Luchador |
| Metal | 7 | a | Puertas Pesadas de Metal |
| Noble | 7 | a | El Código del Verdadero Noble |
| Odral | 7 | b | Historia del Imperio 1 de Odral |
| Oficial | 7 | a | Alambique de Oficial |
| Pesado | 7 | a | Elíxir Pesado Fabricante |
| Ropero | 7 | a | Falanaamo: Ropero |
| Salto | 7 | a | Poción de Salto Asequible |
| Sencilla | 7 | a | Llave Sencilla |
| Ur | 7 | b | Mensaje de Dagoth Ur |
| Wyrd | 7 | d | Ettiene de Glenmoril Wyrd |
| Acrobacias | 6 | a | Drenar Habilidad Acrobacias |
| Adornado | 6 | a | Cofre Dwemer Adornado |
| Aguamiel | 6 | a | Caja de Aguamiel |
| Alteración | 6 | a | Drenar Habilidad Alteración |
| Antigua | 6 | a | Coraza Antigua de Acero |
| Argénteo | 6 | a | Pergamino de Fulgor Argénteo |
| Arm | 6 | a | Precios: Arm. de Piel a Medida |
| Atletismo | 6 | a | Drenar Habilidad Atletismo |
| Atronach | 6 | a | El Atronach |
| Balyna | 6 | b | Amuleto del Antídoto de Balyna |
| Banco | 6 | a | Libro Cuentas del Banco Redoran |
| Bloqueo | 6 | a | Drenar Habilidad Bloqueo |
| Cabaña | 6 | a | Puerta de Cabaña |
| Carne | 6 | a | Pergamino: Carne Pesada d Fader |
| Castigo | 6 | a | Pergamino del Castigo Abrasador |
| Conjuración | 6 | a | Drenar Habilidad Conjuración |
| Criatura | 6 | a | Calmar Criatura |
| Desesperación | 6 | a | Pergamino d Desesperación Negra |
| Desprotegido | 6 | a | Drenar Habilidad Desprotegido |
| Destrucción | 6 | a | Drenar Habilidad Destrucción |
| Dialogar | 6 | a | Drenar Habilidar Dialogar |
| Dorado | 6 | a | Pergamino de Santo Dorado |
| Enano | 6 | c | Espectro de Enano |
| Entrada | 6 | a | Diario de Beram: Entrada 1 |
| Esfera | 6 | a | Anillo de Esfera de Negación |
| Evasiva | 6 | a | Espada Evasiva Dwemer Dañada |
| Fango | 6 | a | Pergamino del Fango de Tranasa |
| Gremio | 6 | d | Convenio: Gremio de Luchadores |
| Guerrero | 6 | a | El Guerrero |
| Impasible | 6 | a | Cinto Arm. Impasible Sanguínea |
| Invisibilidad | 6 | a | Poción de Invisibilidad Asequ. |
| Izquierda | 6 | a | Hombrera Izquierda de Adamantio |
| Juicio | 6 | a | Daga del Juicio |
| Lanza | 6 | a | Drenar Habilidad Lanza |
| Levitación | 6 | a | Poción de Levitación Asequible |
| Luminosa | 6 | a | Russula Luminosa |
| Mephala | 6 | b | Santuario de Mephala |
| Mercantil | 6 | a | Drenar Habilidad Mercantil |
| Misticismo | 6 | a | Drenar Habilidad Misticismo |
| Nado | 6 | a | Poción Podrida de Nado Veloz |
| Ocultación | 6 | a | Drenar Habilidad Ocultación |
| Olms | 6 | b | Cantón de San Olms |
| Orca | 6 | c | Muñequera Izq. Orca |
| Orco | 6 | c | Casco Orco |
| Primera | 6 | a | Pergamino de la Primera Barrera |
| Rayo | 6 | a | Anillo Brutal de Rayo de Víbora |
| Recusador | 6 | a | Alto Recusador |
| Sagrado | 6 | a | Santuario Sagrado |
| Seguridad | 6 | a | Drenar Habilidad Seguridad |
| Sobrecarga | 6 | a | Poción de Sobrecarga Asequible |
| Sol | 6 | a | Piedra del Sol |
| Sublime | 6 | a | Anillo Saber Sublime Sanguíneo |
| Talara | 6 | b | Misterio de Talara, Parte 1 |
| Tercera | 6 | a | La Tercera Puerta |
| Toro | 6 | a | Netch Toro |
| Transcendente | 6 | a | Anillo del Saber Transcendente |
| Transfigurante | 6 | a | Anillo del Saber Transfigurante |
| Vibora | 6 | a | Flecha de Vibora Devastadora |
| Vida | 6 | a | Libro de la Vida y el Servicio |
| Vieja | 6 | a | Puerta Vieja |
| Viento | 6 | a | Piedra del Viento |
| Volumen | 6 | a | La Flecha Negra: Volumen 1 |
| Almacén | 5 | a | Llave del Almacén |
| Alquímia | 5 | a | Fortalecer Habilidad Alquímia |
| Auténtica | 5 | a | La Auténtica Barenziah: v. I |
| Bendición | 5 | a | Pergamino: Bendición de Daerir |
| Beram | 5 | b | Diario de Beram: Entrada 1 |
| Beso | 5 | a | Anillo del Beso del Vampiro |
| Bosque | 5 | a | Per.Halcón del Bosque de Tevral |
| Brutal | 5 | a | Pergamino de Poder Brutal |
| Buckmoth | 5 | b | Fuerte de la Legión Buckmoth |
| Caja | 5 | a | Azura y la Caja |
| Capitán | 5 | a | Diario: Capitán Barco Volador |
| Coda | 5 | a | Planta de Coda |
| Contundente | 5 | a | Drenar Hab. Arma Contundente |
| Cristal | 5 | a | Cuenco de Cristal Marrón |
| Córneo | 5 | a | Guante d Puño Córneo Sanguíneo |
| Delyn | 5 | b | Cantón de San Delyn |
| Desatado | 5 | a | Aliento Desollador Desatado |
| Dios | 5 | a | Rostro Daédrico de Dios |
| Dist | 5 | a | Absorber Inteligencia [Dist.] |
| Divina | 5 | a | Metafísica Divina... |
| Emplumar | 5 | a | Poción de Emplumar Asequible |
| Esclavos | 5 | a | Nota para los Esclavos |
| Espejo | 5 | a | El Espejo |
| Espiritual | 5 | a | Puerta Espiritual |
| Esquina | 5 | a | Bendición de la Cuarta Esquina |
| Exquisito | 5 | a | Amuleto Exquisito |
| Frernis | 5 | b | Aurane Frernis: Apotecario |
| Gah-Julan | 5 | b | Coraza de Hueso Gah-Julan |
| Helvi | 5 | b | Baúl de Odral Helvi |
| Hircine | 5 | b | Anillo de Hircine |
| Humanoide | 5 | a | Calmar Humanoide |
| III | 5 | d | Biografía de Barenziah: v. III |
| Ilusión | 5 | a | Drenar Habilidad Ilusión |
| Infravisión | 5 | a | Poción de Infravisión Asequible |
| Lenta | 5 | a | Poción Podrida de Caída Lenta |
| Luchadores | 5 | a | Gremio de Luchadores |
| Luna | 5 | a | Santuario de Parar la Luna |
| Marciales | 5 | a | Cinto Artes Marciales Sanguíneo |
| Marrón | 5 | a | El Libro Marrón del 426 3E |
| Mehrunes | 5 | b | Estatua de Mehrunes Dagon |
| Montaña | 5 | a | Espíritu de Montaña |
| Mortero | 5 | a | Maja y Mortero de Aprendiz |
| Muerta | 5 | a | Aventurera Muerta |
| Muerte | 5 | a | Legiones de la Muerte |
| Místico | 5 | a | Galerion El Místico |
| Oculto | 5 | a | Anillo Saber Oculto Sang. |
| Ogrul | 5 | b | Capellán Ogrul |
| Paralizar | 5 | a | Poción de Paralizar Asequible |
| Reflejo | 5 | a | Pergamino de Reflejo de Tranasa |
| Reflexión | 5 | a | Poción de Reflexión Asequible |
| Rey | 5 | a | Cinco Odas del Rey Wulfharth |
| Riekling | 5 | c | Escudo Riekling |
| Sangrienta | 5 | a | Cofre Arm. Luna Sangrienta |
| Secreto | 5 | a | Alambique de Maestro Secreto |
| Semilla | 5 | a | Primera Semilla del Árbol |
| Stalhrim | 5 | d | Daga de Stalhrim |
| Supremo | 5 | a | nota del Canónigo Supremo |
| Torre | 5 | a | Escudo Torre Antiguo de Acero |
| Ulfgar | 5 | b | Piedra de Ulfgar |
| Verdad | 5 | a | El Progreso de la Verdad |
| Áureo | 5 | a | Anillo d Saber Áureo Sanguíneo |
| Alada | 4 | a | Penumbra Alada |
| Amarga | 4 | a | Mano Amarga |
| Armaduras | 4 | a | Armas/Armaduras Dunmer |
| Armun-An | 4 | b | Coraza de Hueso de Armun-An |
| Arrojadizo | 4 | a | Cuchillo Arrojadizo de Vidrio |
| Atada | 4 | a | Carne Atada de Corprus Grande |
| Aurane | 4 | b | Recetas de Aurane Frernis |
| Auriel | 4 | b | Escudo de Auriel |
| Azul | 4 | a | El Libro Azul de los Acertijos |
| Baja | 4 | a | Arcón de Baja Calidad |
| Belladonna | 4 | a | Capullo de Belladonna |
| Brillante | 4 | a | Perg. Ojo Brillante de Lliros |
| Bruto | 4 | a | Ébano en Bruto |
| Cadáver | 4 | a | Preparación de Cadáver: Tomo I |
| Carga | 4 | a | La Carga del Guerrero |
| Castillo | 4 | a | El horror del Castillo Xyr |
| Caída | 4 | a | Poción Podrida de Caída Lenta |
| Cerámica | 4 | a | Candelabro de Cerámica |
| Corcho | 4 | a | Bulbo de Corcho |
| Cosades | 4 | b | Paquete para Caius Cosades |
| Dagon | 4 | b | Estatua de Mehrunes Dagon |
| Debilidad | 4 | a | Pergamino de Debilidad Negra |
| Defensa | 4 | a | Pergamino: Defensa de Fuego  |
| Desollador | 4 | a | Arkming el Desollador |
| Detectar | 4 | a | Poción de Detectar Criaturas |
| Devastadora | 4 | a | Flecha de Llama Devastadora |
| Dominación | 4 | a | Pergamino: Dominación Mayor |
| Doncella | 4 | a | La Doncella |
| Duque | 4 | a | Coraza de Plata de Duque |
| Emperador | 4 | a | Por mis Dioses y Emperador |
| Erna | 4 | b | Nota de Erna a Brandr |
| Espíritu | 4 | a | Las Puertas del Espíritu |
| Exquisita | 4 | a | Túnica Exquisita |
| Extravagantes | 4 | a | Pantalones Extravagantes |
| Extraño | 4 | a | Aparato Extraño |
| Fantasma | 4 | a | Fetiche de Fantasma |
| Fino | 4 | a | Dardo Negro Fino |
| Flotando | 4 | a | Barril Flotando |
| Fluida | 4 | a | Evasión Fluida |
| Férrea | 4 | a | Cinturón de Voluntad Férrea |
| Gloria | 4 | a | Guante Izq. de Gloria |
| Gnisis | 4 | b | Libro: Mina de Huevos de Gnisis |
| Grizzly | 4 | a | Oso Grizzly |
| Gusano | 4 | a | Casco de Sangre de Gusano |
| Heridas | 4 | a | Escudo de Heridas |
| Hlormaren | 4 | b | Propylon de Hlormaren |
| Hombre | 4 | a | El Hombre Hacha |
| Hueca | 4 | a | Estalagmita Hueca |
| Impuestos | 4 | a | Registro de Impuestos |
| Infectada | 4 | a | Rata Infectada |
| Inocente | 4 | a | Hombre-Lobo Inocente |
| Intervención | 4 | a | Pergamino Intervención Almsivi |
| Juego | 4 | a | Un Juego En La Cena |
| Juramento | 4 | a | Pergamino del Juramento |
| Kanet | 4 | a | Flor de Kanet Dorada |
| Koniinge | 4 | b | Charwich y Koniinge, Volumen 2 |
| Ladrón | 4 | a | El Ladrón |
| Ley | 4 | a | Antecedentes de la Ley Dwemer |
| Librero | 4 | a | Codus Callonus: Librero |
| Libros | 4 | a | Estante de Libros |
| Lobos | 4 | a | Pergamino: Finalizador de Lobos |
| Locuaz | 4 | a | Discurso Locuaz |
| Madre | 4 | a | Palabras Madre Clan Ahnissi |
| Maestra | 4 | a | Trampa de Fuego Maestra |
| Maligna | 4 | a | Hacha de Batalla Maligna |
| Marca | 4 | a | Poción de Marca |
| Menor | 4 | a | Pergamino de Dominación Menor |
| Mina | 4 | a | Libro: Mina de Huevos de Gnisis |
| Ministerio | 4 | d | Llave Celda Ministerio d Verdad |
| Mortal | 4 | a | Golpe Mortal de Abernanit |
| Máscara | 4 | a | Santuario de la Máscara |
| Naga | 4 | a | Llave de Tel Naga |
| Nativo | 4 | a | Casco Nativo de Hueso Armun-An |
| Nerevar | 4 | b | Santuario de San Nerevar |
| Nigromante | 4 | a | Diario del Nigromante Pícaro |
| Obstruída | 4 | a | Puerta Obstruída |
| Oro | 4 | a | Las Flores de Oro |
| Oxidado | 4 | a | Cofre Oxidado |
| Palacio | 4 | a | Santuario del Palacio |
| Paz | 4 | a | Pergamino de la Paz de Tevil |
| Pirata | 4 | a | Nota del Capitán Pirata |
| Plumas | 4 | a | Escudo de Plumas |
| Prestamista | 4 | a | Irgola: Prestamista |
| Prisión | 4 | a | Pergamino de Prisión Psíquica |
| Profundo | 4 | a | Mordisco Profundo |
| Proximidad | 4 | a | Mina de Fuego de Proximidad |
| Quarra | 4 | b | Sangre de los Maestros Quarra |
| Robusta | 4 | a | Puerta de Madera Robusta |
| Roris | 4 | b | Santuario de San Roris |
| Rota | 4 | a | Cañería Rota |
| Sabio | 4 | a | La Abadía de San Delyn el Sabio |
| Salón | 4 | a | Puerta al Salón del Aguamiel |
| Santa | 4 | d | Santuario de Santa Meris |
| Santo | 4 | d | Escudo del Santo |
| Santuario | 4 | a | Amuleto de Santuario Daédrico |
| Sarethi | 4 | b | Nota para Salyn Sarethi |
| Scrib | 4 | a | Col Scrib |
| Segunda | 4 | a | Pergamino de la Segunda Barrera |
| Sello | 4 | a | Pergamino del Sello de Galmes |
| Seryn | 4 | b | Santuario de Santa Seryn |
| Sheogorath | 4 | b | Estatua de Sheogorath |
| Sotha | 4 | b | Discernimiento de San Sotha |
| Templo | 4 | d | La Compañía del Templo |
| Thirsk | 4 | b | Trabajador de Thirsk |
| Tierras | 4 | a | Venta Tierras en Islas Ascadian |
| Tomo | 4 | a | Preparación de Cadáver: Tomo I |
| Trampa | 4 | a | Alfombra Común (Trampa) |
| Tranasa | 4 | b | Pergamino del Fango de Tranasa |
| Troll | 4 | a | Casco Nórdico de Hueso de Troll |
| Vampiro | 4 | a | Anillo del Beso del Vampiro |
| Var | 4 | a | Resistir Enfermedad Común Var. |
| Variable | 4 | a | Resistencia al Fuego Variable |
| Viejo | 4 | a | Cofre Viejo |
| Violeta | 4 | a | Coprinus Violeta |
| Adalid | 3 | a | Cinturón del Adalid |
| Adornada | 3 | a | Copa Dwemer Adornada |
| Ancestral | 3 | a | Pico Ancestral Nórdico |
| Aplastante | 3 | a | Sobrecarga Aplastante |
| Apotecario | 3 | a | Jolda: Apotecario |
| Aralor | 3 | b | Santuario de San Aralor |
| Arcilla | 3 | a | Marmita de Arcilla Azul |
| Arco | 3 | a | Puerta Con Arco Robusta |
| Armiger | 3 | d | Llave celdas Fortaleza Armiger |
| Arobar | 3 | b | Amuleto de Arobar |
| Ascadian | 3 | c | Venta Tierras en Islas Ascadian |
| Asequibl | 3 | a | Resistencia Enfermedad Asequibl |
| Aundae | 3 | b | Amuleto Aundae |
| Avanzado | 3 | a | Vapor Centurión Avanzado |
| Azote | 3 | a | El Legendario Azote |
| Barco | 3 | a | Diario: Capitán Barco Volador |
| Bendito | 3 | a | Escudo Bendito |
| Bola | 3 | a | Anillo de Bola de Fuego |
| Bribón | 3 | a | Cinturón del Bribón Escurridizo |
| Brinne | 3 | b | Urna grabada "Lord Brinne" |
| Bulbo | 3 | a | Raíz de Bulbo de Corcho |
| Bálsamo | 3 | a | Amuleto del Bálsamo Calmante |
| Cabeza | 3 | a | La Cabeza del Lagarto |
| Caenlorn | 3 | b | Lobo Caenlorn |
| Callonus | 3 | b | Codus Callonus: Librero |
| Carmesí | 3 | a | Amuleto d Desesperación Carmesí |
| Cefalópodo | 3 | a | Casco de Cefalópodo Telvanni |
| Celestial | 3 | a | Toque Celestial |
| Cielo | 3 | a | Hijos del Cielo |
| Cinco | 3 | a | Las Cinco Estrellas Lejanas |
| Cloaca | 3 | a | Rata de Cloaca Telvanni |
| Cofre | 3 | a | Llave de Cofre |
| Colmena | 3 | a | Scrib de Colmena |
| Coloviano | 3 | c | Casco de Cuero Coloviano |
| Compañía | 3 | a | Cuentas Compañía Imperio Este |
| Complejo | 3 | a | Llave Celda del Complejo Hlaalu |
| Consejo | 3 | d | Club del Consejo |
| Corto | 3 | a | Arco Corto de Quitina |
| Costa | 3 | a | Región de la Costa de Azura |
| Cuentas | 3 | a | Libro de Cuentas de Caldera |
| Cura | 3 | a | Poción de Cura de Trebonius |
| Daédricas | 3 | c | Botas Daédricas |
| Defensor | 3 | a | Escudo Defensor Hlaalu |
| Demoniaco | 3 | a | Arco Largo Demoniaco |
| Desdén | 3 | a | Pergamino del Negro Desdén |
| Deshonra | 3 | a | Bastón de Plata de la Deshonra |
| Destino | 3 | a | Pergamino del Negro Destino |
| E | 3 | a | El Libro Marrón del 426 3E |
| Energía | 3 | a | Amuleto de Energía |
| Escama | 3 | a | Coraza Imperial Escama Dragón |
| Escarcha | 3 | a | La canción del Abuelo Escarcha |
| Este | 3 | d | Cuentas Compañía Imperio Este |
| Exclusiv | 3 | a | Resistencia Enfermedad Exclusiv |
| Explosión | 3 | a | Pergamino de Explosión: Fuego |
| Extra | 3 | a | Magia Extra |
| Fabricante | 3 | a | Elíxir Pesado Fabricante |
| Fantasmal | 3 | a | Habilidad Fantasmal |
| Felms | 3 | b | Santuario de San Felms |
| Feroz | 3 | a | Escudo de Fuego Feroz |
| Fryse | 3 | b | Vieja Bruja Fryse |
| Fyr | 3 | b | Respuesta de Divayth Fyr |
| Gaenor | 3 | b | Amuleto de Gaenor |
| Gan | 3 | b | Roca Mágica de Maar Gan |
| Gedna | 3 | b | Daño de Gedna |
| Gimothran | 3 | b | Llave del sepulcro de Gimothran |
| Griss | 3 | b | Calavera de Griss el Amarillo |
| Guardián | 3 | a | Amuleto de Guardián de Sepulcro |
| Guñazú | 3 | a | Cinturón de Cuero de Guñazú |
| HECHIZO | 3 | a | PARA LANZAMIENTO DE HECHIZO |
| Hembra | 3 | a | Netch Hembra |
| Herir | 3 | a | Casco de Herir |
| Hogar | 3 | a | 2920, Fuego del Hogar |
| Hombre-lobo | 3 | a | Estatua de Hielo Hombre-lobo |
| Hueco | 3 | a | Témpano Hueco |
| Huevos | 3 | a | Libro: Mina de Huevos de Gnisis |
| Insecto | 3 | a | Lámpara de Insecto |
| Irano | 3 | b | La Lengua Común: Copia de Irano |
| IV | 3 | d | Canción Venenosa IV |
| Kagrenac | 3 | b | Diario de Kagrenac |
| Kand | 3 | b | Santuario del Monte Kand |
| Ladrones | 3 | a | El Honor entre Ladrones |
| LANZAMIENTO | 3 | a | PARA LANZAMIENTO DE HECHIZO |
| Legión | 3 | d | Fuerte de la Legión Buckmoth |
| Llamarada | 3 | a | Anillo Brutal de Llamarada |
| Llethri | 3 | b | Llave de Llaro Llethri |
| Llothis | 3 | b | Santuario de San Llothis |
| Maar | 3 | b | Roca Mágica de Maar Gan |
| Malacath | 3 | b | Estatua de Malacath |
| Mara | 3 | b | Blusa de Mara |
| Medida | 3 | a | Precios: Arm. de Piel a Medida |
| Mente | 3 | a | Pergamino de Mente Negra |
| Meris | 3 | b | Santuario de Santa Meris |
| Merisan | 3 | b | Casco de Merisan |
| Morrowind | 3 | b | Las Grandes Casas de Morrowind |
| Mortecino | 3 | a | Bribón Mortecino |
| Morvayn | 3 | b | Llave del Feudo Morvayn |
| Museo | 3 | a | Bienvenida al Museo Dwemer |
| Nuncius | 3 | b | Armario de Antonius Nuncius |
| Obsequio | 3 | a | El Obsequio de Mara |
| Odros | 3 | b | Llave de Dagoth Odros |
| Ola-Gris | 3 | b | Thormoor Ola-Gris |
| Ondusi | 3 | b | Pergamino: Apertura de Ondusi |
| Oscuro | 3 | a | Escudo de Sol Oscuro |
| Pasta | 3 | a | Flecha de Pasta de Hueso |
| Pecado | 3 | a | Carga del Pecado |
| Pelagiad | 3 | b | Prisioneros del Fuerte Pelagiad |
| Pereza | 3 | a | Pergamino de Pereza Negra |
| Pop | 3 | a | Amuleto de Pop |
| Porfídica | 3 | a | Hemofilia Porfídica |
| Portón | 3 | a | Un Portón Místico |
| Puntos | 3 | a | Absorber Puntos de Hechizo |
| Puzzle | 3 | a | Santuario del Canal Puzzle |
| Ravel | 3 | b | Hlormaren - Llave de Avon Ravel |
| Redas | 3 | b | Túnica de Hazañas Redas |
| Relampagueo | 3 | a | Anillo Brutal de Relampagueo |
| Reluciente | 3 | a | Llave Reluciente |
| Retorno | 3 | a | Poción de Retorno |
| Rilm | 3 | b | La Cura de Rilm |
| Ropas | 3 | a | Saco de Ropas |
| Rotheran | 3 | b | Propylon de Rotheran |
| Salado | 3 | a | Arroz Salado |
| Salyn | 3 | b | Nota para Salyn Sarethi |
| Sang | 3 | a | Anillo Saber Argénteo Sang. |
| Sarano | 3 | b | Casco de Ébano de Sarano |
| Saryoni | 3 | b | Manuscrito Sermones de Saryoni |
| Sauce | 3 | a | Flor de Sauce |
| Secreta | 3 | a | Puerta Secreta |
| Sepulcro | 3 | a | Amuleto de Guardián de Sepulcro |
| Señor | 3 | a | Coraza del Señor |
| Shalk | 3 | a | Club del Shalk Negro |
| Simple | 3 | a | Llave Simple |
| Skooma | 3 | a | Buena Pipa de Skooma |
| Sombras | 3 | a | Amuleto de Sombras |
| Soñador | 3 | a | Guardia Soñador |
| Stendarr | 3 | b | Cinturón de Stendarr |
| Suelta | 3 | a | Verja Suelta |
| Sueño | 3 | a | Fetiche del Sueño |
| Sótano | 3 | a | Llave del Sótano |
| Tajo | 3 | a | Cinto de Tajo Sanguíneo |
| Tamriel | 3 | b | Famosos Artefactos de Tamriel |
| Teneran | 3 | b | Bivale Teneran: Ropero |
| Traicionero | 3 | a | Champiñón Traicionero |
| Tumba | 3 | a | Llave de la Tumba de Arano |
| Tureynul | 3 | b | Llave de Dagoth Tureynul |
| V | 3 | d | Canción Venenosa V |
| Vabdas | 3 | b | Venta Tierras de Widow Vabdas |
| Vampírico | 3 | a | Anillo Vampírico |
| Venenoso | 3 | a | Brote Venenoso |
| Vuelo | 3 | a | Botas de Vuelo Dwemer |
| Vvardenfell | 3 | b | Guía de Vvardenfell |
| Wulfharth | 3 | b | Cinco Odas del Rey Wulfharth |
| Yngling | 3 | b | Libro de Cuentas de Yngling |
| Abadía | 2 | d | La Abadía de San Delyn el Sabio |
| Abebaal | 2 | b | Llave del Esclavo de Abebaal |
| Absorción | 2 | a | Amuleto de Hechizo de Absorción |
| Acertijos | 2 | a | El Libro Azul de los Acertijos |
| Acuchillador | 2 | a | Espíritu Acuchillador |
| Addamasartus | 2 | b | Llave d Esclavo de Addamasartus |
| Adusamsi | 2 | b | Anillo de Adusamsi |
| Aesliip | 2 | b | Barrera de Aesliip |
| Aevar | 2 | b | Historia de Aevar Piedracantor |
| Agarre | 2 | a | El Agarre de los Erabenimsun |
| Agustas | 2 | b | Cadáver de Agustas |
| Ahaz | 2 | b | Padre Ahaz |
| Ajira | 2 | b | Informe sobre Hongos de Ajira |
| Akatosh | 2 | b | Anillo de Akatosh |
| Alba | 2 | a | 2920, Lucero del Alba |
| Aleri | 2 | b | Baúl de Aleri Aren |
| Aleta | 2 | a | Pergamino de la Aleta de Reynos |
| Alimentado | 2 | a | Cohesor Dwemer Alimentado |
| Alit | 2 | a | Piel de Alit |
| Alusannah | 2 | b | Baúl de Alusannah |
| Amanecer | 2 | a | Libro del Amanecer y Anochecer |
| Amante | 2 | a | El Amante |
| Andalen | 2 | b | Llave del cofre de Andalen |
| Andasreth | 2 | b | Propylon de Andasreth |
| Andrano | 2 | b | Balen Andrano: Mercader |
| Anochecer | 2 | a | Libro del Amanecer y Anochecer |
| Antepasados | 2 | a | Los Antepasados y los Dunmer |
| Antera | 2 | a | Planta de Antera Negra |
| Antiguas | 2 | a | Botas Antiguas de Acero |
| Antonius | 2 | b | Armario de Antonius Nuncius |
| Anuad | 2 | d | El Comentado Anuad |
| Aparato | 2 | a | Extraño Aparato de Vapor |
| Apertura | 2 | a | Pergamino: Apertura de Ondusi |
| Apóstol | 2 | d | Botas del Apóstol |
| Arano | 2 | b | Llave del cofre de Arano |
| Araynys | 2 | b | Mano de Araynys |
| Araña | 2 | a | Centurión Araña |
| Ardiente | 2 | a | Mano Ardiente |
| Aren | 2 | b | Baúl de Aleri Aren |
| Arenim | 2 | b | Llave del sepulcro de Arenim |
| Arácnida | 2 | a | Daga de Hierro Arácnida |
| Arácnido | 2 | a | Toque Arácnido |
| Ascuas | 2 | a | Mano de Ascuas |
| Aseq | 2 | a | Poción de Escudo de Hielo Aseq. |
| Asequ | 2 | a | Poción de Escudo de Fuego Asequ |
| Asequib | 2 | a | Fortalecer Inteligencia Asequib |
| Asesino | 2 | a | Nota del Asesino Escondido |
| Asmelech | 2 | b | Llave de Asmelech  |
| Assarnibibi | 2 | b | Santuario Assarnibibi |
| Balmora | 2 | b | Indicaciones de Elone a Balmora |
| Barilzar | 2 | b | Cinta Laberíntica de Barilzar |
| Barril | 2 | a | Viejo Barril Podrido |
| Bendita | 2 | a | Homilías d la Bendita Almalexia |
| Berandas | 2 | b | Propylon de Berandas |
| Berne | 2 | b | Amuleto de Berne |
| BiPolar | 2 | a | Espada BiPolar |
| Bivale | 2 | b | Órdenes para Bivale Teneran |
| Bolas | 2 | a | Anillo de Bolas de Fuego |
| Brallion | 2 | b | Anillo Exquisito de Brallion |
| Bryant | 2 | b | Urna grabada "D. Bryant" |
| Caballero | 2 | a | Coraza Imp.de Caballero Templar |
| Calmante | 2 | a | Amuleto del Bálsamo Calmante |
| Caminar | 2 | a | Poción de Caminar Sobre el Agua |
| Camino | 2 | a | Taberna A Medio Camino |
| Camisero | 2 | a | Clagius Clanler: Camisero |
| Campos | 2 | a | Santuario de los Campos Kummu |
| Canal | 2 | a | Santuario del Canal Puzzle |
| Canción | 2 | a | Una Burda Canción |
| Canción-de-Nieve | 2 | b | Svenja Canción-de-Nieve |
| Cangrejo | 2 | a | Casco Cangrejo Lunar Diabólico |
| Canónigo | 2 | a | nota del Canónigo Supremo |
| Carius | 2 | b | Capitán Falx Carius |
| Carmín | 2 | a | Dardo Carmín |
| Carnicero | 2 | a | Pez Carnicero |
| Caza | 2 | a | Artículo sobre la Caza |
| Caído | 2 | a | Cadáver de un Guerrero Caído |
| Cegadora | 2 | a | Botas de Velocidad Cegadora |
| Censo | 2 | d | Entrada del Censo e Impuestos |
| Cercanía | 2 | a | Mina de Proyectiles de Cercanía |
| Chodala | 2 | b | Botas de Conoon Chodala |
| Cocido | 2 | a | Coraza de Cuero Cocido de Netch |
| Coliseo | 2 | a | Cantón del Coliseo |
| Combate | 2 | a | Mago de Combate |
| Comentado | 2 | a | El Comentado Anuad |
| Conmemorativo | 2 | a | Plato Conmemorativo |
| Conoon | 2 | b | Botas de Conoon Chodala |
| Contrabandista | 2 | a | La Isla del Contrabandista |
| Corazón-Colmillo | 2 | b | Tharsten Corazón-Colmillo |
| Corazón-de-Piedra | 2 | b | Radd Corazón-de-Piedra |
| Cuarta | 2 | a | Pergamino de la Cuarta Barrera |
| Cuento | 2 | a | El Cuento del Maestro Zoaraym |
| Cuervo | 2 | a | Anillo de Ojo del Cuervo |
| Culto | 2 | a | Altar del Culto Imperial |
| Cultos | 2 | a | Sinopsis de Dioses y Cultos |
| Curación | 2 | a | Pergamino de Curación |
| Cárcel | 2 | a | Llave Cárcel Esclavos Tel Vos |
| D | 2 | a | Urna grabada "D. Bryant" |
| Daerir | 2 | b | Pergamino: Bendición de Daerir |
| Dardo | 2 | a | Un Dardo de Ébano Tallado |
| Darvel | 2 | b | Dorisa Darvel: Librera |
| Dedos | 2 | a | Anillo d los Cinco Dedos de Pai |
| Demoniaca | 2 | a | Katana Demoniaca |
| Derivación | 2 | a | Dardo de Derivación Fino |
| Descanso | 2 | a | Libro del Descanso y el Final |
| Despertar | 2 | a | El Despertar de Hanin |
| Diabólica | 2 | a | Katana Diabólica |
| Diamante | 2 | a | El Pastel y el Diamante |
| Diez | 2 | a | Botas de Diez Pasos |
| Difamación | 2 | a | Maza de la Difamación |
| Dioses | 2 | a | Por mis Dioses y Emperador |
| Diradeni | 2 | b | Baúl de Diradeni Farano |
| Discurso | 2 | a | Respuesta al Discurso de Bero |
| Dispersión | 2 | a | Poción de Dispersión |
| Divino | 2 | a | Bastón Plata del Juicio Divino |
| Dolor | 2 | a | Los Cinco Dedos del Dolor |
| Dormir | 2 | a | Saco de Dormir |
| Dralas | 2 | b | Llave del cofre de Dralas |
| Dralen | 2 | b | Baúl de Milvela Dralen |
| Dralor | 2 | b | Llave de Guldrise Dralor |
| Drathis | 2 | b | Pergam. Alma Podrida de Drathis |
| Dredil | 2 | b | Carta de Llaalam Dredil |
| Dremora | 2 | c | Lord Dremora |
| Drinar | 2 | b | Llave de Drinar Varyon |
| Droth | 2 | b | Daga Droth |
| Drusus | 2 | b | Baúl de Drusus Gratus |
| Durgok | 2 | b | Baúl de Durgok |
| Día | 2 | a | Perg. Día Abrasador de Taldam |
| Elanande | 2 | b | Túnica de Elanande |
| Electrizante | 2 | a | Anillo de Toque Electrizante |
| Eleidon | 2 | b | Custodia de Eleidon |
| Elvul | 2 | b | Venda Negra de Elvul |
| Empalamiento | 2 | a | Cinto d Empalamiento Sanguíneo |
| Endus | 2 | b | Mano de Endus |
| Erlendr | 2 | b | Piedra de Erlendr |
| Erur-Dan | 2 | b | Coraza de Erur-Dan |
| Ervis | 2 | b | Baúl de Ervis Verano |
| Escarabajo | 2 | a | Esquemas de Escarabajo Dwemer |
| Escondido | 2 | a | Nota del Asesino Escondido |
| Espant | 2 | a | Maldición Espant.: Inteligencia |
| Espectral | 2 | a | Guardamano Espectral |
| Esperanza | 2 | a | La Esperanza de los Redoran |
| Espinosa | 2 | a | Lila Espinosa |
| Espía | 2 | a | Maestro Espía |
| Excl | 2 | a | Poción de Escudo de Hielo Excl. |
| Exclusi | 2 | a | Fortalecer Inteligencia Exclusi |
| Exquisitos | 2 | a | Pantalones Exquisitos |
| Extraña | 2 | a | Agua Extraña |
| Falas | 2 | b | Llave del cofre de Falas |
| Falasmaryon | 2 | b | Propylon de Falasmaryon |
| Falensarano | 2 | b | Propylon de Falensarano |
| Falx | 2 | b | Capitán Falx Carius |
| Familia | 2 | a | Cinturón de la Familia Ralen |
| Farano | 2 | b | Baúl de Diradeni Farano |
| Fe | 2 | a | La Pasión y la Fe de Nchunak |
| Fenrick | 2 | b | Anillo Puerta Trabada d Fenrick |
| Flecha | 2 | a | La Flecha Negra: Volumen 1 |
| Flor | 2 | a | Buentonel en Flor |
| Flores | 2 | a | Las Flores de Oro |
| Forajido | 2 | a | Llave de Odibaal el Forajido |
| Forma | 2 | a | Pergamino de Forma de Viento |
| Fortaleza | 2 | a | Cinturón de Fortaleza |
| Fralinie | 2 | b | Simine Fralinie: Librero |
| Fundador | 2 | a | Casco del Fundador Redoran |
| Furia | 2 | a | Santuario de la Furia de Vivec |
| G | 2 | a | Urna grabada "G. Lyngas" |
| Garra | 2 | a | Yelmo de Oreyn Garra de Oso |
| Germain | 2 | b | Verick Germain: Mercader |
| Gilvoth | 2 | b | Mano de Gilvoth |
| Golpe | 2 | a | Anillo de Golpe de Suerte |
| Gondolier | 2 | a | Escudo de Gondolier |
| Gothren | 2 | b | Casco de Cefalópodo de Gothren |
| Grabado | 2 | a | Anillo Grabado de Curación |
| Grabados | 2 | a | Libro Grabados d Madera de No-h |
| Grandes | 2 | a | Las Grandes Casas de Morrowind |
| Gratus | 2 | b | Baúl de Drusus Gratus |
| Gruta | 2 | a | Rata de Gruta |
| Gustav | 2 | b | Cofre de Gustav |
| Halcón | 2 | a | Per.Halcón del Bosque de Tevral |
| Hanin | 2 | b | El Despertar de Hanin |
| Hasedoki | 2 | b | Bastón de Hasedoki |
| Hasphat | 2 | b | Notas de Hasphat para Cosades |
| Haynekhtnamet | 2 | b | Colmillo de Haynekhtnamet |
| Hechicero | 2 | a | Miun-Gei: Hechicero |
| Helas | 2 | b | Llave de la tumba de Helas |
| Helseth | 2 | b | Collar de Helseth |
| Herder | 2 | b | Cinturón de Herder |
| Hlervu | 2 | b | Medallón de Hlervu |
| Hoja | 2 | a | Guante de Hoja Veloz Sanguínea |
| Hrothmund | 2 | b | Hacha de Hrothmund |
| Huevo | 2 | a | El Huevo del Tiempo |
| Hunroor | 2 | b | Piedra de Hunroor |
| Ienith | 2 | b | Llave del cofre de Ienith |
| Imponente | 2 | a | Llave Imponente |
| Inacabable | 2 | a | Ulfgar el Inacabable |
| Inconsciencia | 2 | a | Sobre la Inconsciencia |
| Indalen | 2 | b | Llave de Indalen |
| Indigno | 2 | a | Llave de Erich el Indigno |
| Indoranyon | 2 | b | Propylon de Indoranyon |
| Infestada | 2 | a | Rata Infestada |
| Inquisidor | 2 | d | Escritorio del Gran Inquisidor |
| Insuperables | 2 | a | Cabriolas Insuperables |
| Islas | 2 | a | Venta Tierras en Islas Ascadian |
| Iulus | 2 | b | Amuleto Maran de Linus Iulus |
| Ivulen | 2 | b | Baúl de Ivulen Irano |
| J'zhirr | 2 | b | Nota de J'zhirr |
| Je | 2 | a | Cadáver de Pop Je |
| Jobasha | 2 | b | Libros Raros de Jobasha |
| Juncia | 2 | a | Flores de Juncia Dorada |
| Kagouti | 2 | a | Hábitos Reproductivos Kagouti |
| Karstaag | 2 | b | Pasaje al Castillo Karstaag |
| Koal | 2 | b | Santuario de la Cueva Koal |
| Kummu | 2 | b | Santuario de los Campos Kummu |
| Kvakis | 2 | b | ¡N'Gasta! ¡Kvata! ¡Kvakis! |
| Kvata | 2 | b | ¡N'Gasta! ¡Kvata! ¡Kvakis! |
| Laberíntica | 2 | a | Cinta Laberíntica de Barilzar |
| Lava | 2 | a | Bravera de Lava |
| Lección | 2 | a | La Última Lección |
| Lengua | 2 | a | La Lengua Común |
| Libre | 2 | a | Cinturón de Acción Libre |
| Librera | 2 | a | Dorisa Darvel: Librera |
| Liche | 2 | a | Túnica del Liche |
| Ligereza | 2 | a | Cinturón de Ligereza |
| Linus | 2 | b | Amuleto Maran de Linus Iulus |
| Llaalam | 2 | b | Carta de Llaalam Dredil |
| Llama | 2 | a | Flecha de Llama Devastadora |
| Llanto | 2 | a | Anillo del Llanto |
| Llevule | 2 | b | Calavera de Llevule Andrano |
| Lorkhan | 2 | b | El Lorkhan Lunar |
| Lyngas | 2 | b | Urna grabada "G. Lyngas" |
| Lágrimas | 2 | a | Anillo de Lágrimas |
| Madach | 2 | b | Tienda de Madach |
| Madura | 2 | a | Belladonna Madura |
| Magistrales | 2 | a | Cabriolas Magistrales |
| Magnus | 2 | b | Bastón de Magnus |
| Malar | 2 | b | Cosas de Malar |
| Maldito | 2 | a | Casco Maldito |
| Maligno | 2 | a | Arco Largo Maligno |
| Maran | 2 | b | Amuleto Maran de Linus Iulus |
| Marandus | 2 | b | Propylon de Marandus |
| Maren | 2 | b | Llave de la tumba de Maren |
| Maurrie | 2 | b | Guante Izquierdo de Maurrie |
| Medio | 2 | a | Taberna A Medio Camino |
| Medio-Troll | 2 | a | Greidil Medio-Troll |
| Medusa | 2 | a | Anillo de la Mirada de Medusa |
| Melena-Helada | 2 | b | Engar Melena-Helada |
| Milvela | 2 | b | Baúl de Milvela Dralen |
| Minero | 2 | a | Contrato Minero de Caldera |
| Misterioso | 2 | a | Aparato Dwemer Misterioso |
| Molagmer | 2 | d | Guante Izq. de Bal Molagmer |
| Monarca | 2 | a | Espada de Hielo del Monarca |
| Monte | 2 | a | Santuario del Monte Kand |
| Mora | 2 | b | Guía de Sadrith Mora |
| Mournhold | 2 | b | Puertas de Mournhold |
| Mudan | 2 | b | Llave Caja Fuerte Dwemer Mudan |
| Muro | 2 | a | El Hoyo de Fara en el Muro |
| Murudius | 2 | b | Cofre de Murudius |
| Naciones | 2 | a | Club de las Naciones Élficas |
| Nada | 2 | a | Sabueso de la Nada |
| Nadador | 2 | a | El Nadador |
| Nchardahrk | 2 | b | Llave de Nchardahrk |
| Nchuleftingth | 2 | b | Llave de Nchuleftingth |
| Negación | 2 | a | Anillo de Esfera de Negación |
| Nerano | 2 | b | Llave del cofre de Nerano |
| Nieve | 2 | a | Escudo de Nieve |
| Nikulas | 2 | b | Piedra de Nikulas |
| Nirthfly | 2 | b | Tallos de Nirthfly |
| No-h | 2 | a | Libro Grabados d Madera de No-h |
| Norte | 2 | d | Cinturón del Toc Toc del Norte |
| Norvayn | 2 | b | Llave del cofre de Norvayn |
| Nórdicas | 2 | c | Botas Nórdicas de Malla |
| Ocho | 2 | a | Los Ocho Obsequios |
| Oeste | 2 | d | Región de la Cuchilla del Oeste |
| Ogrim | 2 | a | Titán Ogrim |
| Ojos | 2 | a | Pergamino Ojos Turbios de Breva |
| Orcas | 2 | c | Botas Orcas |
| Orcos | 2 | c | La Real Naturaleza de los Orcos |
| Ordenanza | 2 | d | Guardia Ordenanza |
| Orethi | 2 | b | Llave de Aryni Orethi |
| Oreyn | 2 | b | Casco de Oreyn Garra-de-Oso |
| Oros | 2 | a | Cinturón de Sota de Oros |
| Osado | 2 | a | Garding el Osado |
| Oscuridad | 2 | a | Los Hermanos de la Oscuridad |
| Othril | 2 | b | Anillo de Othril |
| Otras | 2 | a | Restaurar Otras de Almsivi |
| Padre | 2 | a | Cinturón del Padre |
| Panacea | 2 | d | Pergamino: Panacea de Chriditte |
| Parar | 2 | a | Santuario de Parar la Luna |
| Pasarela | 2 | a | Aparición de Pasarela |
| Pasos | 2 | a | Botas de Diez Pasos |
| Peke | 2 | b | Últimas Palabras de Peke Utchoo |
| Perdición | 2 | a | Zapatillas de la Perdición |
| Perdido | 2 | a | Diario de un Marinero Perdido |
| Peregrino | 2 | a | El Camino del Peregrino |
| Persigue-Lobos | 2 | b | Skjoldr Persigue-Lobos |
| Pesadas | 2 | a | Puertas Pesadas de Metal |
| Phynaster | 2 | b | Anillo de Phynaster |
| Piedad | 2 | a | Lanza de la Amarga Piedad |
| Piedracantor | 2 | a | Historia de Aevar Piedracantor |
| Plagado | 2 | a | Oso Plagado |
| Planta | 2 | a | Carlos la Planta |
| Pocilga | 2 | a | Pergamino de Pocilga de Elevram |
| Podrido | 2 | a | Viejo Barril Podrido |
| Potente | 2 | a | Veneno Potente |
| Pradera | 2 | a | Centeno de la Pradera |
| Preservada | 2 | a | Llave Antigua Preservada |
| Problemas | 2 | a | La Casa de los Problemas |
| Promesa | 2 | a | Pergamino: Promesa de Vaermina |
| Protector | 2 | a | Caballero Protector |
| Proyectiles | 2 | a | Mina de Proyectiles de Cercanía |
| Prueba | 2 | a | Cofre Grabado "Prueba" |
| Pruebas | 2 | a | Túnica de las Pruebas |
| Príncipe | 2 | a | Pergamino: Luz del Príncipe Ov |
| Puertas | 2 | a | Las Puertas del Espíritu |
| Pulga | 2 | a | Anillo de Picadura de Pulga |
| Puntería | 2 | a | La Lección de Puntería |
| Pícaro | 2 | a | Diario del Nigromante Pícaro |
| Randagulf | 2 | b | Guante Izq. Puño de Randagulf |
| Raros | 2 | a | Libros Raros de Jobasha |
| Redonda | 2 | a | Puerta Redonda Pequeña |
| Región | 2 | a | Solstheim, Región Arb. Brodir |
| Rencor | 2 | a | El Rencor de Dratha |
| Repartedulces | 2 | b | La canción de Tío Repartedulces |
| Rethandus | 2 | b | Llave del cofre de Rethandus |
| Revisada | 2 | a | Thirsk, una historia: Revisada |
| Reynos | 2 | b | Perg. Busca-Bestias de Reynos |
| Rilms | 2 | b | Santuario de Santa Rilms |
| Sabia | 2 | a | Mujer Sabia |
| Sabiduría | 2 | a | Sala de Sabiduría |
| Sadrith | 2 | b | Guía de Sadrith Mora |
| Saltarín | 2 | a | Perg. Sapo Saltarín de Tinur |
| Salvador | 2 | a | Coraza de Piel del Salvador |
| Salvel | 2 | b | Llave del cofre de Salvel |
| Sangrador | 2 | a | Dardo Sangrador |
| Sangrante | 2 | a | Herida Sangrante |
| Sanguíneos | 2 | a | Zapatos de Salto Sanguíneos |
| Sapo | 2 | a | Perg. Sapo Saltarín de Tinur |
| Saren | 2 | b | Llave del cofre de Saren |
| Savile | 2 | b | Llave de los Esclavos de Savile |
| Seca | 2 | a | Belladonna Seca |
| Sexta | 2 | a | Pergamino de la Sexta Barrera |
| Sha-Adnius | 2 | b | Llave de Sha-Adnius |
| Shashev | 2 | b | Anillo de Shashev |
| Siervo | 2 | a | Cinturón Siervo |
| Siete | 2 | a | Las Siete Visiones |
| Sigilo | 2 | a | Restaurar Sigilo de Almsivi |
| Silenciosa | 2 | a | Anillo de Erna la Silenciosa |
| Silvestre | 2 | a | Anillo de la Pocilga Silvestre |
| Sintieve | 2 | b | Cienne Sintieve: Alquimista |
| Sirilonwe | 2 | b | Arcón de Sirilonwe |
| Sobre | 2 | a | Poción de Caminar Sobre el Agua |
| Soscean | 2 | b | Coraza de Soscean |
| Sueldo | 2 | a | Asesino a Sueldo |
| Sul-Senipul | 2 | b | Aparación de Sul-Senipul |
| Suldreni | 2 | b | Amuleto de Suldreni |
| Sup | 2 | a | Resist. Enfermedad Corprus Sup. |
| Suran | 2 | b | Tienda de Suran |
| Symmachus | 2 | b | Daga de Symmachus |
| Taberna | 2 | a | Puerta de la Taberna |
| Talos | 2 | b | Culto de Talos |
| Telasero | 2 | b | Propylon de Telasero |
| Templares | 2 | d | Botas Imperiales Templares |
| Terror | 2 | a | Rostro Daédrico de Terror |
| Tesorería | 2 | a | Órdenes de la Tesorería |
| Tevral | 2 | b | Per.Halcón del Bosque de Tevral |
| Timsa-Viene | 2 | b | Flores Timsa-Viene |
| Tinur | 2 | b | Perg. Sapo Saltarín de Tinur |
| Toc | 2 | a | Cinturón del Toc Toc del Norte |
| Todd | 2 | b | Barril de Pruebas de Todd |
| Toque | 2 | a | Anillo de Toque Helado |
| Trebonius | 2 | b | Poción de Cura de Trebonius |
| Trol | 2 | a | Coraza Nórdica de Hueso de Trol |
| Tsiya | 2 | b | Pipa de Skooma de Tsiya |
| Tóxica | 2 | a | Anillo de Nube Tóxica |
| Udyrfrykte | 2 | b | El Udyrfrykte |
| Umbra | 2 | b | Espada de Umbra |
| Uno | 2 | a | Hueso, Parte Uno |
| Utchoo | 2 | b | Últimas Palabras de Peke Utchoo |
| Uthol | 2 | b | Mano de Uthol |
| Valenvaryon | 2 | b | Propylon de Valenvaryon |
| Variner | 2 | b | Anillo de Variner |
| Varyon | 2 | b | Llave de Drinar Varyon |
| Velothiano | 2 | c | Casco Velothiano |
| Vemyn | 2 | b | Mano de Vemyn |
| Venim | 2 | b | Llave grabada "Venim" |
| Venta | 2 | a | Arcón de Libros de Venta Común |
| Verano | 2 | a | Baúl de Ervis Verano |
| Verdadera | 2 | a | Llama Verdadera |
| VI | 2 | d | Canción Venenosa VI |
| Vigor | 2 | a | Pergamino de Vigor |
| VII | 2 | d | Canción Venenosa VII |
| Vinculadas | 2 | a | Botas Vinculadas |
| Vital | 2 | a | Fuerza Vital |
| Xyr | 2 | b | El horror del Castillo Xyr |
| Árbol | 2 | a | Piedra del Árbol |
| Élficas | 2 | c | Club de las Naciones Élficas |
| Élite | 2 | a | Ordenanza de Élite Muerto |
| Ícaro | 2 | d | Pergamino del Vuelo de Ícaro |
| Úlcera | 2 | a | Planta de Úlcera |
| Único | 2 | a | El Mito Único |

### Single-occurrence words classified b / c / d

These are the long tail of the proper-noun seed list: 470 words that each
appear once as a capitalized non-initial word.

| word | count | class | example name |
|---|---|---|---|
| Abelmawia | 1 | b | Cacique Abelmawia |
| Abernanit | 1 | b | Golpe Mortal de Abernanit |
| Adren | 1 | b | Dardo Negro Adren |
| Aegis | 1 | d | Cuchilla Evasiva Acero de Aegis |
| Aharunartus | 1 | b | Llave de Esclavo de Aharunartus |
| Ahemmusa | 1 | b | Piedra Insana de los Ahemmusa |
| Ahnassi | 1 | b | Llave de Ahnassi |
| Ahnia | 1 | b | Nota para Ahnia |
| Ahnissi | 1 | b | Palabras Madre Clan Ahnissi |
| Airan | 1 | b | Hacha de Guerra de Airan Ammu |
| Airan-Ahhe | 1 | b | Lanza Espiritual de Airan-Ahhe |
| Akavir | 1 | b | El Misterioso Akavir |
| Akaviriano | 1 | c | Sentido del Peligro Akaviriano |
| Akrash | 1 | b | Última Vaina de Akrash |
| Alad | 1 | b | Calígine de Alad |
| Ald | 1 | b | Posada Ald Skar |
| Ald'ruhn | 1 | b | Guía de Ald'ruhn |
| Ald-ruhn | 1 | b | Club del Consejo de Ald-ruhn |
| Aliento-Veloz | 1 | b | Nelix Aliento-Veloz |
| Alleius | 1 | b | Llave de Rufinus Alleius |
| Alvur | 1 | b | Llave de Alvur |
| Alvusia | 1 | b | Pergamino de Colapso de Alvusia |
| Ammu | 1 | b | Hacha de Guerra de Airan Ammu |
| Amur | 1 | b | Región de Molag Amur |
| Anarenen | 1 | b | Tanto Demoniaco de Anarenen |
| Andavel | 1 | b | Llave de la tumba de Andavel |
| Andrethi | 1 | b | Llave del cofre de Andrethi |
| Andules | 1 | b | Llave del cofre de Andules |
| Andus | 1 | b | Tienda de Andus |
| Ane | 1 | b | Maza de Ane Teria |
| Anequina | 1 | b | Corazón de Anequina de Cherim |
| Angria | 1 | b | Cadáver de Angria |
| Anja | 1 | b | Llave de Anja |
| Anora | 1 | b | Garrote de Anora |
| Antabolis | 1 | b | Llave de Hasphat Antabolis |
| Aralen | 1 | b | Llave de las Tumbas de Aralen |
| Aran | 1 | b | Llave de la tumba de Aran |
| Arantamo | 1 | b | Piernas-Locas Arantamo |
| Arb | 1 | b | Solstheim, Región Arb. Brodir |
| Arcanix | 1 | b | Pergamino del Corrupto Arcanix |
| Arcturiana | 1 | c | La Herejía Arcturiana |
| Areleth | 1 | b | Bildren Areleth: Apotecario |
| Arethi | 1 | b | Edryno Arethi: Alquimista |
| Argoniana | 1 | c | La Lujuriosa Criada Argoniana |
| Arkngthand | 1 | b | Llave Planta Baja de Arkngthand |
| Arkngthunch | 1 | b | Llave del cofre de Arkngthunch |
| Arrille | 1 | b | Tienda de Arrille |
| Artaeum | 1 | b | Fragmento: En Artaeum |
| Aruhn | 1 | b | Llave del Esclavo de Tel Aruhn |
| Arvs-Drelen | 1 | b | Llave de Celda de Arvs-Drelen |
| Aryni | 1 | b | Llave de Aryni Orethi |
| Ashamanu | 1 | b | Amuleto de Ashamanu |
| Ashland | 1 | b | Himnos Ashland |
| Assarnud | 1 | b | Llave del Esclavo de Assarnud |
| Assi | 1 | b | Llave de Assi |
| Assirnarari | 1 | b | Ibarnadad Assirnarari: Apoteca |
| Athram | 1 | b | Ferele Athram: Mercader |
| Augustus | 1 | b | Amuleto de Augustus |
| Aumine | 1 | b | Amuleto de Julielle Aumine |
| Avon | 1 | b | Hlormaren - Llave de Avon Ravel |
| Bakarak | 1 | b | Nota de Bakarak |
| Balyn | 1 | b | Caldero de Balyn |
| Baram | 1 | b | Llave de la tumba de Baram |
| Baranat | 1 | b | Las Súplicas de Baranat |
| Barba-Horca | 1 | b | Fanar Barba-Horca |
| Barbablanca | 1 | b | Alvring Barbablanca |
| Bashuk | 1 | b | Nota de Bashuk |
| Belaram | 1 | b | Goldyn Belaram: Prestamista |
| Beleth | 1 | b | Llave de Tuveso Beleth |
| Beluelle | 1 | b | Cuenco de Plata de Beluelle |
| Benitah | 1 | b | Los 4 Pretendientes de Benitah |
| Berer | 1 | b | Galen Berer: Armero |
| Bero | 1 | b | Respuesta al Discurso de Bero |
| Berwen | 1 | b | Nota de Berwen |
| Bildren | 1 | b | Nota de Bildren |
| Blonia | 1 | b | Llave de Malpenix Blonia |
| Boca-de-Caballo | 1 | b | Sjorvar Boca-de-Caballo |
| Bolayne | 1 | b | Llave del cofre de Bolayne |
| Bourlor | 1 | b | Vernaccus y Bourlor |
| Brandr | 1 | b | Nota de Erna a Brandr |
| Branora | 1 | b | Llave de Esclavo de Tel Branora |
| Brara | 1 | b | Maestra Brara Morvayn |
| Braven | 1 | b | Tervur Braven: Mercader |
| Bretón | 1 | c | Un Cráneo Bretón |
| Brevusa | 1 | b | Impedimento Visual de Brevusa |
| Brodir | 1 | b | Solstheim, Región Arb. Brodir |
| Bthanchend | 1 | b | Llave del cofre de Bthanchend |
| Bthuand | 1 | b | Llave de Bthuand |
| Bthuangth | 1 | b | Segadora de Bthuangth |
| Bugharz | 1 | b | Cinturón de Bugharz |
| Bugrol | 1 | b | Nota de Bugrol |
| Cadiusus | 1 | b | Carta para Senilias Cadiusus |
| Carnius | 1 | b | Nota de Carnius |
| Caryarel | 1 | b | Llave de Caryarel |
| Cherim | 1 | b | Corazón de Anequina de Cherim |
| Chriditte | 1 | b | Pergamino: Panacea de Chriditte |
| Chuzei | 1 | b | Casco Nativo de Hueso Chuzei |
| Cienne | 1 | b | Llave de Cienne Sintieve |
| Clanler | 1 | b | Clagius Clanler: Camisero |
| Clavicus | 1 | b | Máscara de Clavicus Vile |
| Cloudrest | 1 | b | Mollimo de Cloudrest |
| Codus | 1 | b | Llave de Codus Callonus |
| Colovia | 1 | b | Bendición de Colovia |
| Crito | 1 | b | Jefe Crito |
| Daeus | 1 | b | Llave de Galom Daeus |
| Daggoth | 1 | b | Daga de Daggoth |
| Dahrk | 1 | b | Anillo de Dahrk Mezalf |
| Danar | 1 | b | Anillo de Danar |
| Dareleth | 1 | b | Llave de la tumba de Dareleth |
| Darvam | 1 | b | Llave de Darvam Hlaren |
| Daydene | 1 | b | Pergamino: Panacea de Daydene |
| Daynar | 1 | b | Perg. Etérea Burbuja de Daynar |
| Dedres | 1 | b | Pergamino: Ojo Experto d Dedres |
| Delyna | 1 | b | Dije de Delyna |
| Denstagmer | 1 | b | Anillo de Denstagmer |
| Derrumba-Casas | 1 | b | Horstar Derrumba-Casas |
| Didala | 1 | b | Pergamino de la Maña de Didala |
| Diente-Azul | 1 | b | Roggvar Diente-Azul |
| Diente-Largo | 1 | b | Rolf Diente-Largo |
| Diente-rojo | 1 | b | Hamlof Diente-rojo |
| Draren | 1 | b | Dardo Negro Draren |
| Dratha | 1 | b | El Rencor de Dratha |
| Dreloth | 1 | b | Llave de la tumba de Dreloth |
| Dreynos | 1 | b | Llave de Dreynos Elvul |
| Drothan | 1 | b | Andilu Drothan: Alquimista |
| Dumbuk | 1 | b | Llave Caja Fuerte de Dumbuk |
| Durgoc | 1 | b | Jefe de guerra Durgoc |
| Eddard | 1 | b | Furia de Eddard |
| Eddie | 1 | b | Edd "Eddie el Rápido" Theman |
| Ekash | 1 | b | Pergam. Parte-Cerrojos de Ekash |
| Elante | 1 | b | Notas de Elante |
| Elberoth | 1 | b | Sable de Elberoth |
| Elevram | 1 | b | Pergamino de Pocilga de Elevram |
| Elfo | 1 | c | Alto Elfo |
| Elfos | 1 | c | Los Elfos Salvajes |
| Elone | 1 | b | Indicaciones de Elone a Balmora |
| Elton | 1 | b | Estigma de Elton |
| Ence | 1 | b | Mebestien Ence |
| Erabenimsun | 1 | b | El Agarre de los Erabenimsun |
| Erelvam | 1 | b | Pocilga Salvaje de Erelvam |
| Erich | 1 | b | Llave de Erich el Indigno |
| Ernil | 1 | b | Nota de Ernil |
| Erud-Dan | 1 | b | Lanza de Erud-Dan |
| Esposa-Hacha | 1 | b | Grerid Esposa-Hacha |
| Fadathram | 1 | b | Llave de la tumba de Fadathram |
| Fader | 1 | b | Pergamino: Carne Pesada d Fader |
| Falanaamo | 1 | b | Nota para Falanaamo |
| Fals | 1 | b | Llave de Dagoth Fals |
| Fara | 1 | b | El Hoyo de Fara en el Muro |
| Faram | 1 | b | Pergamino de Milyn Faram |
| Fathasa | 1 | b | Anillo de Fathasa |
| Favel | 1 | b | Llave del cofre de Favel |
| Feldram | 1 | b | Pergamino del Temor de Feldram |
| Felen | 1 | b | Bastón de Ébano de Felen |
| Felm | 1 | b | Fuego de San Felm |
| Felsaad | 1 | b | Solstheim, Región Costa Felsaad |
| Ferele | 1 | b | Nota de Ferele |
| Fererus | 1 | b | Mevel Fererus: Mercader |
| Feril | 1 | b | Cadáver de Feril Salmyn |
| Firmamento | 1 | d | El Firmamento |
| Firsthold | 1 | b | La Rebelión de Firsthold |
| Flauta-Osada | 1 | b | Bathmar Flauta-Osada |
| Fphyggi | 1 | b | Perg. Alimenta-Gemas de Fphyggi |
| Fryssa | 1 | b | Diario de Fryssa |
| Gadar | 1 | b | Credenciales de Tiram Gadar |
| Gadayn | 1 | b | Carta de Gadayn |
| Galbedir | 1 | b | Escritorio de Galbedir |
| Galmes | 1 | b | Pergamino del Sello de Galmes |
| Galmis | 1 | b | Llave de Dagoth Galmis |
| Galom | 1 | b | Llave de Galom Daeus |
| Galos | 1 | b | Fantasma de Galos Heleran |
| Galtis | 1 | b | Nota de Galtis Guvron |
| Galur | 1 | b | Escritos de Galur Rithari |
| Garil | 1 | b | Hermano Garil |
| Giden | 1 | b | Nota para Giden |
| Gilur | 1 | b | Dardo Negro Gilur |
| Gilvayn | 1 | b | Ranosa Gilvayn: Camisero |
| Girith | 1 | b | Piel del Guar de Girith |
| Golanar | 1 | b | Camuflaje de Golanar |
| Golnara | 1 | b | Per. Ojo Enmarañado de Golnara |
| Gonar | 1 | b | Pergamino del Aguijón de Gonar |
| Gor | 1 | b | Minero Gor |
| Goris | 1 | b | Cofre Pequeño de Goris |
| Graff | 1 | b | Casco de Graff el Blanco |
| Granius | 1 | b | Nevado Granius |
| Grazelands | 1 | b | Región de las Grazelands |
| Guldrise | 1 | b | Llave de Guldrise Dralor |
| Guls | 1 | b | Cacique Guls |
| Guvron | 1 | b | Nota de Galtis Guvron |
| Guylaine | 1 | b | Arquitectura de Guylaine |
| Gyldenhul | 1 | b | Llave a Gyldenhul |
| Haakon | 1 | b | Suerte de Haakon |
| Habinbaes | 1 | b | Llave del Esclavo de Habinbaes |
| Hallgerd | 1 | b | El Cuento de Hallgerd |
| Harthoon | 1 | b | Ojos Pesados de Harthoon |
| Hastien | 1 | b | Milie Hastien: Ropero Elegante |
| Hawkmoth | 1 | b | Llave Celda Prisión de Hawkmoth |
| Heleran | 1 | b | Fantasma de Galos Heleran |
| Hentus | 1 | b | Pantalones de Hentus |
| Heran | 1 | b | Llave de la tumba de Heran |
| Herennia | 1 | b | Agrippina Herennia: Ropero |
| Hinnabi | 1 | b | Llave del Esclavo de Hinnabi |
| Hirstaang | 1 | b | Solstheim, Bosque Hirstaang |
| Hlaalo | 1 | b | Llave del Feudo Hlaalo |
| Hlaren | 1 | b | Llave de Darvam Hlaren |
| Hleras | 1 | b | Cadáver de Varner Hleras |
| Hlevala | 1 | b | Nota para Hlevala |
| Hort-Ledd | 1 | b | Túnica de Hort-Ledd |
| Hrelvesuu | 1 | b | Invocación de Hrelvesuu |
| Hrisskar | 1 | b | Carta para Hrisskar |
| Hroldar | 1 | b | Ráfaga mortífera de Hroldar |
| Huleen | 1 | b | Llave de la Cabaña de Huleen |
| Huleeya | 1 | b | Notas de Huleeya |
| Ienasa | 1 | b | Llave de Ienasa Radas |
| Igniis | 1 | b | Amuleto de Igniis |
| Illnea | 1 | b | Pergamino del Aliento de Illnea |
| Ilmeni | 1 | b | Guante de Ilmeni |
| Imayn | 1 | b | Llave d Jaula Esclavos de Imayn |
| Inas | 1 | b | Pergamino: Reprimenda de Inas |
| Inasi | 1 | b | Perg. del Dedo Místico de Inasi |
| Indaren | 1 | b | Llave oxidada de tumba Indaren |
| Indrele | 1 | b | Venta de la Casa de Indrele |
| Inorra | 1 | b | Nota para Inorra |
| Irgola | 1 | b | Nota de Irgola |
| Iryon | 1 | b | Daga Iryon |
| Isinfier | 1 | b | Solstheim, Planicies Isinfier |
| Itar | 1 | b | Llave de Itar |
| Itermerel | 1 | b | Notas de Itermerel |
| Ivrosa | 1 | b | Llave de Ivrosa Verethi |
| J'Zhirr | 1 | b | Carta de J'Zhirr |
| Jeanne | 1 | b | Llave de Jeanne |
| Jeleen | 1 | b | Triste adiós de Jeleen |
| Jim | 1 | b | Gentilhombre Jim Stacey |
| Jodoin | 1 | b | Capitán Roberto Jodoin |
| Jolda | 1 | b | Propiedad de Jolda |
| Jornibret | 1 | b | Último Baile de Lord Jornibret |
| Juiceda | 1 | b | Per. de Emplumar de Ulm Juiceda |
| Juillen | 1 | b | Minero Juillen |
| Julielle | 1 | b | Amuleto de Julielle Aumine |
| Karpal | 1 | b | Amiga de Karpal |
| Kati | 1 | b | Minera Kati |
| Kemel-Ze | 1 | b | Las Ruinas de Kemel-Ze |
| Ker | 1 | b | Indagaciones de Tal Marog Ker |
| Khajiita | 1 | c | Anillo del Khajiita |
| Kind | 1 | b | Llave de Kind |
| Kogoruhn | 1 | b | Llave de Kogoruhn Inferior |
| Kudanat | 1 | b | Llave del Esclavo de Kudanat |
| Kurog | 1 | b | Jefe de guerra Kurog |
| Labio-Blanco | 1 | b | Oddfrid Labio-Blanco |
| Labios-de-Azúcar | 1 | b | Habasi Labios-de-Azúcar |
| Lanza-Roja | 1 | b | Reinhardt Lanza-Roja |
| Lassnr | 1 | b | Llave del Pozo de Lassnr |
| Lengua-Severa | 1 | b | Onmi Lengua-Severa |
| Lisaa | 1 | b | Minera Lisaa |
| Llaro | 1 | b | Llave de Llaro Llethri |
| Lleran | 1 | b | Llave de la tumba de Lleran |
| Llervu | 1 | b | Llave de la tumba de Llervu |
| Llether | 1 | b | Llave de Llether Vari |
| Lliros | 1 | b | Perg. Ojo Brillante de Lliros |
| Llivam | 1 | b | Inversión de Llivam |
| Lloramor | 1 | b | Espinas de Lloramor |
| Llorayna | 1 | b | Llave de Llorayna Sethan |
| Lugrub | 1 | b | Hacha de Lugrub |
| Lustidrike | 1 | b | Combinado de Lustidrike |
| M'aiq | 1 | b | Caminar sobre el Agua de M'aiq |
| Majistral | 1 | b | Saber Rojo Majistral |
| Malipu-Ataman | 1 | b | Cinturón de Malipu-Ataman |
| Malpenix | 1 | b | Llave de Malpenix Blonia |
| Malsa | 1 | b | Nota para Malsa Ules |
| Mandas | 1 | b | Dije de la Familia Mandas |
| Manosebo | 1 | b | Horski Manosebo |
| Marara | 1 | b | Anillo de Marara |
| Maro | 1 | b | Nota de Oritius Maro |
| Marog | 1 | b | Indagaciones de Tal Marog Ker |
| Marsus | 1 | b | Piel del Guar de Marsus |
| Maryon | 1 | b | Bastón de Ébano de Maryon |
| Mebastien | 1 | b | Llave de Mebastien |
| Mebestien | 1 | b | Suministros de Mebestien |
| Menus | 1 | b | Nota para Menus |
| Merris | 1 | b | Descanso de San Merris |
| Methas | 1 | b | Amuleto de Methas Hlaalu |
| Mette | 1 | b | Llave de Mette |
| Mezalf | 1 | b | Anillo de Dahrk Mezalf |
| Mhas | 1 | b | Pergam. Venganza de Lord Mhas |
| Milo | 1 | b | Llave del Cuartel de Milo |
| Milyn | 1 | b | Pergamino de Milyn Faram |
| Minabi | 1 | b | Llave del Esclavo de Minabi |
| Moesring | 1 | b | Solstheim, Montañas Moesring |
| Monden | 1 | b | Pergamino: Instigador de Monden |
| Moonmoth | 1 | b | Fuerte de la Legión Moonmoth |
| Morag | 1 | d | Casco de Morag Tong |
| Murdrum | 1 | b | Anillo Murdrum |
| Muriel | 1 | b | Club de la Sucia Muriel |
| Mzahnch | 1 | b | Llave del cofre de Mzahnch |
| Mzanchend | 1 | b | Llave del cofre de Mzanchend |
| Mzuleft | 1 | b | Llave de Mzuleft |
| Nads | 1 | b | Llave de Nads Tharen |
| Navegante-Veloz | 1 | b | Anja Navegante-Veloz |
| Nchuleft | 1 | b | Crónicas de Nchuleft |
| Nchunak | 1 | b | La Pasión y la Fe de Nchunak |
| Necrom | 1 | b | Incidente en Necrom |
| Nedhelas | 1 | b | Llave de Nedhelas |
| Nelas | 1 | b | Llave del cofre de Nelas |
| Nelos | 1 | b | Nota de Nelos |
| Neminda | 1 | b | Órdenes de Neminda |
| Nerevarine | 1 | d | Notas del Culto Nerevarine |
| Nerusi | 1 | b | Pergamino: Tétano de Nerusi |
| Nervion | 1 | b | Anillo del Antepasado Nervion |
| Nibenay | 1 | b | Ingenio de Nibenay |
| Nirn | 1 | d | Espíritu de Nirn |
| Nithryon | 1 | b | Dralasa Nithryon: Prestamista |
| Nuccius | 1 | b | Anillo Maldito de Nuccius |
| Ocato | 1 | b | Carta de Ocato |
| Odas | 1 | b | Cinco Odas del Rey Wulfharth |
| Odibaal | 1 | b | Llave de Odibaal el Forajido |
| Odirniran | 1 | b | Llave de Odirniran |
| Ojo-de-Fuego | 1 | b | Eydis Ojo-de-Fuego |
| Ojo-de-Viento | 1 | b | Korst Ojo-de-Viento |
| Ojo-Mosca | 1 | b | Shunari Ojo-Mosca |
| Omalen | 1 | b | Llave de la tumba de Omalen |
| Omani | 1 | b | Llave del Feudo Omani |
| Omaren | 1 | b | Llave del cofre de Omaren |
| Oren | 1 | b | Rolasa Oren: Alquimista |
| Oril | 1 | b | Ralds Oril: Mercader |
| Oritius | 1 | b | Nota de Oritius Maro |
| Orsinium | 1 | b | Cómo Orsinium Pasó a los Orcos |
| Orvas | 1 | b | Llave de Orvas Dren |
| Othrelas | 1 | b | Llave de la tumba de Othrelas |
| Ov | 1 | b | Pergamino: Luz del Príncipe Ov |
| Pai | 1 | b | Anillo d los Cinco Dedos de Pai |
| Panat | 1 | b | Llave del Esclavo de Panat |
| Pelagius | 1 | b | La Demencia de Pelagius |
| Persiguelobos | 1 | b | Garras del Persiguelobos |
| Pierna-Larga | 1 | b | Hlora Pierna-Larga |
| Pies-Planos | 1 | b | Hrisskar Pies-Planos |
| Posaderas-Peludas | 1 | b | Godrod Posaderas-Peludas |
| Processus | 1 | b | Anillo de Processus Vitellius |
| Profundo-Raed | 1 | b | Hisin Profundo-Raed |
| Pyroil | 1 | b | Alquitrán Pyroil |
| Radas | 1 | b | Llave de Ienasa Radas |
| Radiya | 1 | b | Perg. Máscara Gélida de Radiya |
| Radras | 1 | b | Nota de Radras |
| Radrene | 1 | b | Per.Tritura-Hechizos de Radrene |
| Ralen | 1 | b | Cinturón de la Familia Ralen |
| Rathalas | 1 | b | Daga Rathalas |
| Ravila | 1 | b | En Memoria de Ravila |
| Raviro | 1 | b | Llave de la tumba de Raviro |
| Redothril | 1 | b | Daynes Redothril: Prestamista |
| Rels | 1 | b | Página del Diario de Rels Tenim |
| Reman | 1 | b | Ceñidura de Reman |
| Rendo | 1 | b | Verara Rendo: Ropero |
| Rethan | 1 | b | Venta del Feudo Rethan |
| Rigmor | 1 | b | Carta de Rigmor a Risi |
| Risi | 1 | b | Carta de Rigmor a Risi |
| Rithari | 1 | b | Escritos de Galur Rithari |
| Roberto | 1 | b | Capitán Roberto Jodoin |
| Roland | 1 | b | Lágrima de Roland |
| Rothan | 1 | b | Llave de la tumba de Rothan |
| Rufinus | 1 | b | Llave de Rufinus Alleius |
| Saccus | 1 | b | Martillo de Sirollus Saccus |
| Sadryon | 1 | b | Llave de la tumba de Sadryon |
| Sadus | 1 | b | Tiras Sadus: Mercader Común |
| Salmyn | 1 | b | Cadáver de Feril Salmyn |
| Sandas | 1 | b | Llave de la tumba de Sandas |
| Sanil | 1 | b | Murdrum de Sanil |
| Sanit-Kil | 1 | b | Corazón de Fuego de Sanit-Kil |
| Sarys | 1 | b | Llave del cofre de Sarys |
| Saturan | 1 | b | Llave del Esclavo de Saturan |
| Savel | 1 | b | Llave de la tumba de Savel |
| Sector | 1 | d | Llave Sector Ministerio Verdad |
| Selaro | 1 | b | Dandera Selaro: Herrero |
| Selis | 1 | b | Perg. Fiera Defensa de Selis |
| Seloth | 1 | b | Anis Seloth: Alquimista |
| Selvayn | 1 | b | Fadase Selvayn: Mercader |
| Selyn | 1 | b | Pergamino: Babuchas de Selyn |
| Senilias | 1 | b | Carta para Senilias Cadiusus |
| Senilius | 1 | b | Informe de Senilius |
| Senim | 1 | b | Llave del cofre de Senim |
| Sentinel | 1 | b | Cae la Noche En Sentinel |
| Sertises | 1 | b | Pergamino: Pórfido de Sertises |
| Sethan | 1 | b | Llave de Llorayna Sethan |
| Sethans | 1 | b | Tienda de Sethans |
| Severia | 1 | b | Espada Corta Imperial Severia |
| Shalidor | 1 | b | El Espejo de Shalidor |
| Shara | 1 | b | Para Shara, el día de mi muerte |
| Sharn | 1 | b | Legiones de la Muerte de Sharn |
| Shenk | 1 | b | Pala de Shenk |
| Sheogorad | 1 | b | Región de Sheogorad |
| Sheorgorath | 1 | b | Estatua Parlante de Sheorgorath |
| Shilipuran | 1 | b | Llave de Shilipuran |
| Shimmerene | 1 | b | Sondaale de Shimmerene |
| Shishi | 1 | b | Informe sobre Shishi |
| Shushan | 1 | b | Llave del Esclavo de Shushan |
| Sinsibadon | 1 | b | Llave del Esclavo de Sinsibadon |
| Sinyaramen | 1 | b | Poción de Sinyaramen |
| Sirollus | 1 | b | Martillo de Sirollus Saccus |
| Skar | 1 | b | Posada Ald Skar |
| Skink | 1 | b | Amuleto de Skink |
| Sondaale | 1 | b | Nota de Sondaale |
| Sottilde | 1 | b | Libro Codificado de Sottilde |
| Stacey | 1 | b | Gentilhombre Jim Stacey |
| Stendarran | 1 | c | Cinto Stendarran de Linus Iulus |
| Sur | 1 | d | Club del Muro Sur |
| Taldam | 1 | b | Perg. Día Abrasador de Taldam |
| Tamriélica | 1 | c | Ciencia Tamriélica |
| Tarer | 1 | b | Aedra y Daedra de Tarer |
| Tarhiel | 1 | b | Diario de Tarhiel |
| Tarvyn | 1 | b | Guar de Tarvyn |
| Telnim | 1 | b | Aryne Telnim: Herrero |
| Telvin | 1 | b | Pergamino del Coraje de Telvin |
| Telvon | 1 | b | Nota para Telvon |
| Tendil | 1 | b | Pergamino del Temblor de Tendil |
| Tenim | 1 | b | Página del Diario de Rels Tenim |
| Teria | 1 | b | Maza de Ane Teria |
| Tevil | 1 | b | Pergamino de la Paz de Tevil |
| Thalas | 1 | b | Llave de la tumba de Thalas |
| Tharen | 1 | b | Llave de Nads Tharen |
| Tharys | 1 | b | Llave del cofre de Tharys |
| Thauraver | 1 | b | Ordenes de Thauraver |
| Thelas | 1 | b | Llave del cofre de Thelas |
| Theman | 1 | b | Edd "Eddie el Rápido" Theman |
| Thendas | 1 | b | Llave Thendas |
| Therana | 1 | b | Falda de Therana |
| Thiralas | 1 | b | Llave de la tumba de Thiralas |
| Thorek | 1 | b | Llave de Thorek |
| Tiram | 1 | b | Credenciales de Tiram Gadar |
| Tomenta | 1 | b | Cuchilla de Vidrio de Tomenta |
| Tong | 1 | d | Casco de Morag Tong |
| Tousu | 1 | b | Perg. Bestia Constante de Tousu |
| Transmutados | 1 | b | Los Transmutados |
| Tsrazami | 1 | b | Carta de Tsrazami |
| Tuveso | 1 | b | Llave de Tuveso Beleth |
| Tyronius | 1 | b | Pergamino de Tyronius |
| Ules | 1 | b | Nota para Malsa Ules |
| Ulm | 1 | b | Per. de Emplumar de Ulm Juiceda |
| Ulms | 1 | b | Extracto de Pluma de Ulms |
| Ulvil | 1 | b | Llave de Ulvil |
| Urshilaku | 1 | b | Dientes de los Urshilaku |
| Urvyn | 1 | b | Dardo Negro Urvyn |
| Usheeja | 1 | b | Amuleto de Usheeja |
| Uth | 1 | b | Perg. de Mano del Cielo de Uth |
| Uulernil | 1 | b | Armería de Uulernil |
| Vaermina | 1 | b | Pergamino: Promesa de Vaermina |
| Valvius | 1 | b | Nota para Valvius |
| Vandus | 1 | b | Llave de la tumba de Vandus |
| Vari | 1 | b | Llave de Llether Vari |
| Varis | 1 | b | Abuela Varis |
| Varner | 1 | b | Cadáver de Varner Hleras |
| Varo | 1 | b | Llave Almacén de Tienda de Varo |
| Vedam | 1 | b | Duque Vedam Dren |
| Velothiánico | 1 | c | Escudo Velothiánico |
| Verelnim | 1 | b | Llave de la tumba de Verelnim |
| Verethi | 1 | b | Llave de Ivrosa Verethi |
| VIII | 1 | d | La Reina Loba, Libro VIII |
| Vile | 1 | b | Máscara de Clavicus Vile |
| Vitellius | 1 | b | Anillo de Processus Vitellius |
| Volrina | 1 | b | Llave de Volrina Quarra |
| Vorar | 1 | b | Llave de Vorar Helas |
| Vos | 1 | b | Llave Cárcel Esclavos Tel Vos |
| Weerhat | 1 | b | 'Diez-Lenguas' Weerhat |
| Yagrum | 1 | b | Llave de Yagrum |
| Yakanalit | 1 | b | Llave del Esclavo de Yakanalit |
| Ysmir | 1 | d | Tos de Ysmir |
| Zainab | 1 | b | Azote Zainab |
| Zainsipilu | 1 | b | Llave del Esclavo de Zainsipilu |
| Zainsubani | 1 | b | Notas de Zainsubani |
| Zapatos-Nuevos | 1 | b | Bragor Zapatos-Nuevos |
| Zarek | 1 | b | La Liberación de Zarek |
| Zebabi | 1 | b | Llave del Esclavo de Zebabi |
| Zeinthar | 1 | b | Tretas de Zeinthar |
| Zoaraym | 1 | b | El Cuento del Maestro Zoaraym |

### Single-occurrence words classified a

737 words, listed inline rather than as a table since they are the
uninteresting default (common nouns and adjectives that sentence case
lowercases):

Abastos, ABC, Abierto, Abuelo, Acciones, Acción, Acecho, Acogida, Acrobáticos, Adepto, Adicción, Adivinanzas, Admonición, Adrenalina, Advertencia, Aeronave, Afortunada, Afortunadas, Agotado, Agotamiento, Aguante, Aguas, Aguijón, Ahogado, Alcance, Aleft, Alfarero, Aliento, Alimenta, Alimenta-Gemas, Alimentación, Almas, Almohadas, Alquimia, Amargura, Amarilla, Amasar, Amaya, Amor, Ampolla, Ancestro, Ancestros, Andas, Animunculi, Anquilosado, Anticipaciones, Antorcha, Antídoto, Anudnabia, Anulación, Anumidium, Anónimo, Aparición, Aposentos, Apoteca, Apoyo, Aquí, Argamasa, Arquero, Arruinada, Arruinado, Arte, Artefacto, Artefactos, Artes, Ascendido, Ashkhan, Ashlands, Aspecto, Asuntos, Ataque, Atrapa-Almas, Atributos, Atrás, Auténtico, Autóctona, Avaricioso, Aversión, Babuchas, Bajo, Banal, Bancos, Bandido, Bar, Baúl, Bendecida, Blasfemos, Bloqueada, BlueDev, Boda, Bodas, Bodega, Bonita, Bordada, Borrachín, Bote, Botín, Bravera, Brawler, Breva, Breve, Bristleback, Brujo, Brujos, Buen, Buena, Buhonero, Buque, Burbuja, Burda, Busca-Bestias, Calid, Calvario, Calígine, Camaleón, Caminos, Campanero, Campesinos, Camuflaje, Canales, Canalización, Canalla, Candil, Canija, Cantatas, Caos, Capilla, Capn, Capricho, Caprichos, Carcelero, Cargante, Carisma, Carnal, Casas, Casquete, Casualidad, Cegador, Celeridad, Celo, Cena, Cerdo, Cerrada, Cerveceros, Chanthrax, Charlatán, Chitin, Choza, CIE, Ciego, Cierre, Ciervo, Cimitarra, Cinta, Ciénaga, Ciénagas, Clan, Clannfear, Claro, Clientes, Clásico, Cobarde, Cocina, Codificado, Cojo, Colapsadas, Colapso, Colgante, Colgantes, Colmillo, Colonia, Completo, Comprar, Confuso, Congelación, Congelado, Conjuro, Conquista, Constante, Construcción, Consumida, Contagioso, Contra, Contund, Convenio, Convicción, Convocar, Copia, Coraje, Coraza, Corcel, Corrupto, Criada, Criaturas, Crispante, Cristalero, Cráneo, Cuartel, Cuchilla, Cuerno, Curativa, Curtidores, Custodia, Cyrodíilico, Cámara, Código, Cólera, Cómoda, Córnea, Cúspide, Daedroth, Danzante, Dañada, Dañino, Debilitador, Decay, Decorada, Decorativo, Dedo, Delantera, Delicias, Demencia, Denmother, Derrotar, Descarga, Desdicha, Desenredo, Deseo, Desierto, Desmoralizante, Despensa, Despropósito, Destellos, Devorador, Dewmer, Diario, Dique, Diseñador, Dispersor, Distanc, Distante, Distracción, Divinas, Doblada, Dominante, Dormitorio, Dos, Dote, Draque, Drenaje, Duende, Dulce, Dura, Durzog, Débil, Dónde, Eficaz, Elegante, Eléct, Eléctr, Eléctricas, Embarque, Embriaguez, Embrujador, Embrujo, Embustero, Emergente, Encanto, Enemigo, Enferm, Enferma, Enfurecedor, Engaño, Enmarañado, Enrollado, Enseña, Entorpecedor, Envenenada, Envíos, Equidad, Equilibr, Equipo, Errante, Escamas, Escarnio, Escurridizo, Esp, Espinoso, Esporas, Estima, Estrellas, Estropeado, Estómago, Etérea, Evasión, Exclu, Exclus, Exorcización, Experto, Extenuación, Extenuante, Exterior, Extracto, Extranjero, Extraviado, Extrañas, F, Falsa, Favor, Festín, Fibra, Fiera, Filogenia, Filosofía, Fin, Final, Finales, Finalizador, Firme, Flotante, Formulario, Fuera, Fulgor, Funcionario, Funesta, Funesto, Fértil, Ganso, Garabatos, Garra-de-Oso, Gema, Gemela, Gemelas, Gentil, Gesta, Ghoul, Gigante, Giratorio, Glaciar, Golpes, Grahl, Grajo, Grasa, Grave, Gruñona, Guante, Guardiana, Guardias, Guirnalda, Gélida, Gélido, H, Habilidar, Hambre, Hazañas, Hechizos, Helada, Helado, Helecho, Herejía, Heridanieve, Hermano, Hermanos, Heroísmo, Herrumbrada, Herrumbrado, Hijos, Hipotética, Hongos, Horker, Horripilación, Horror, Hoyo, Humildad, Huésped, Húmedo, Imp, Impacto, Imperfecto, Importancia, Impío, Inferior, Infernal, Infierno, Infortunio, Ingredientes, Iniciativa, Inmortal, Insana, Insectos, Insensatez, Inspector, Inspiración, Instigador, Insuperab, Integral, Intensa, Interior, Intruso, Intrépido, Invernal, Invocación, Isla, Iz, Jade, Jaramago, Jaula, Jornaleros, Joyero, Juntas, Justicia, Justo, Khan, Lagarto, Larva, Latido, Leal, LEER, Legendario, Legua, Lejanas, Lejano, Liberación, Licenciado, Ligero, Lila, Lizard, Llena, Lloroso, Lluvia, Loco, Lodo, Lujuriosa, Luna-y-Estrella, Maestros, Mal, Maldiciones, Malditos, Manarape, Manchado, Manso, Mar, Maravillas, Marchito, Marinero, Mascullador, Mazmorra, Maña, Mecánico, Mediamano, Mediana, Mediano, Mejorado, Memoria, Mendigo, Mensaje, Mensajero, Menta, Mentes, Mentor, Meteoro, Metálica, Metálico, Miedo, Miedoso, Milagro, Minera, Mineros, Mirada, Mismo, Misterio, Mito, Mojada, Mollismo, Montañas, Montañero, Morada, Mordedor, Mortecina, Mortífero, Mundo, Murcielagos, Mustias, Mágica, Máquina, Mérito, Na, Nato, Naturaleza, Navaja, Navegante, Negativa, Negras, Negros, Nevada, No-muertos, Noche, Nocturna, Nocturno, Nombre, Notorgo, Novena, Nube, Nubes, Obsequios, Olor, Olvido, Oración, Orgullo, Oriental, Oteador, Otro, Palabras, Palito, Palma-Lo, Paloma, Panfleto, Paralización, Paralizante, Parte-Cerrojos, Pasión, Paso, Pastel, Pasó, Pava, Peatón, Peces, Peligro, Pellizco, Pelo, Penumbra, Penumbras, Perdida, Perro, Perspicacia, Perturbador, Pesados, Pescado, Pescadores, Pescar, Picadura, Pie, Piedras, Pinchos, Pionero, Pipa, Piratas, Planes, Planicies, Plantación, Platos, Pluma, Poción, Poder, Poderosos, Poeta, Polilla, Pon, Posada, Poseedor, Pozo, Presión, Pretendientes, Primer, Prisioneros, Privada-NO, Privados, Probador, Producto, Profano, Profecía, Progreso, Prohibición, Protegidos, Provincias, Prínc, Psíquica, Puerto, Pulpa, Pureza, Puzle, Pórfido, Público, Quemada, Quemazón, Quinta, Racial, Raro, Rata, Rebelión, Receso, Recio, Reconfortante, Reexaminación, Reflejada, Reforzada, Refugio, Regeneración, Remos, Rencoroso, Reparación, Reprimenda, Reproductivos, Respirar, Restaurada, Retaguardia, Reto, Retortijones, Rezo, Ritual, Robada, Roca, Roedor, Roehuesos, Rompeolas, Rubí, Rugiente, Ruinas, Rusted, Rápida, Rápido, Sabueso, Saco, Sacrificio, Sala, Salen, Salvajes, Sanador, Sanadora-del-Hogar, Sangriento, Sanguíneas, Sant, Santos, Sastres, Secretas, Secrt, Sed, Seda, Seguro, Septim, Seria, Sermones, Serpiente, Serpigínea, Servicio, Sil, Sin, Sirviente, Sload, Soldado, Sonidos, Sospechosa, Sospechoso, Sota, Soñadora, Starlover, Sucia, Sumergido, Super, Suprema, Súplicas, Tachon, Tahúr, Tal, Tallado, Telar, Telequinesis, Temblor, Temor, Tensionante, Tentador, Terrenales, Tesoro, Tiempo, Tienda, Tierra, Tinieblas, Tintoreros, Tipo, Tiranía, Tonto, Torpeza, Trabada, Traga-Electricidad, Traga-fuegos, Traga-hielo, Traga-veneno, Traición, Tranquilizador, Tratados, Trenzado, Tribunal, Tritura-Hechizos, Tritón, Tropiezo, Trueno, Truenos, Tuerca, Tumbas, Turbios, Tácticas, Tétano, Tío, Unidad, Unidades, Vacuas, Vacío, Vaina, Vendido, Venganza, Verbosidad, Verdadero, Verdeamarga, Vespertina, Viejos, Vientos, Vigilancia, Vigilante, Vigía, Vinculados, Visionaria, Visiones, Visión, Visual, Vitalidad, Viuda, Vivificación, Volador, Voladora, Voz, Víctima, Warlock, Widow, Zafiro, Ígneo, Última

## 3. Cross-check with dialogue prose

Counts are over the 28919 `text` rows. `lower` = the word written in
lowercase; `Upper mid-sentence` = capitalized and not sentence-initial
(the meaningful signal); `Upper initial` = capitalized at the start of a
sentence (no signal, listed for completeness).

### Top 20 class (b) words

| word | name count | lower | Upper mid-sentence | Upper initial |
|---|---|---|---|---|
| Vivec | 54 | 0 | 1197 | 79 |
| Redoran | 24 | 0 | 891 | 0 |
| Telvanni | 22 | 0 | 1096 | 2 |
| Dagoth | 18 | 0 | 862 | 86 |
| Hlaalu | 18 | 0 | 872 | 0 |
| Divayth | 11 | 0 | 67 | 10 |
| Indoril | 11 | 0 | 79 | 1 |
| Glenmoril | 10 | 0 | 11 | 0 |
| Veloth | 10 | 0 | 89 | 2 |
| Azura | 9 | 0 | 248 | 15 |
| Barenziah | 9 | 0 | 215 | 56 |
| Boethiah | 9 | 0 | 75 | 15 |
| Bal | 8 | 0 | 227 | 14 |
| Molag | 8 | 0 | 313 | 12 |
| Tel | 8 | 0 | 421 | 71 |
| Zenithar | 8 | 0 | 61 | 7 |
| Almalexia | 7 | 0 | 194 | 40 |
| Aryon | 7 | 0 | 158 | 0 |
| Caius | 7 | 0 | 116 | 32 |
| Dren | 7 | 0 | 221 | 0 |

Every one of the top 20 class (b) words has zero lowercase uses in
28919 lines of dialogue. That is the definition of the heuristic used to
build the list, but it is also independent confirmation that these are
real proper nouns: the upstream translators never once wrote them in
lowercase running text.

### Top 20 class (c) words

| word | name count | lower | Upper mid-sentence | Upper initial |
|---|---|---|---|---|
| Dwemer | 113 | 7 | 643 | 5 |
| Imperial | 74 | 29 | 1522 | 0 |
| Daédrica | 28 | 30 | 69 | 0 |
| Nórdica | 22 | 1 | 28 | 0 |
| Nórdico | 22 | 6 | 246 | 0 |
| Daédrico | 17 | 2 | 44 | 0 |
| Enana | 17 | 4 | 7 | 0 |
| Dunmer | 10 | 3 | 1027 | 8 |
| Daedra | 7 | 81 | 452 | 8 |
| Imperiales | 7 | 19 | 349 | 0 |
| Enano | 6 | 18 | 25 | 4 |
| Orca | 6 | 5 | 15 | 0 |
| Orco | 6 | 30 | 134 | 0 |
| Riekling | 5 | 0 | 14 | 0 |
| Ascadian | 3 | 0 | 115 | 0 |
| Coloviano | 3 | 0 | 6 | 0 |
| Daédricas | 3 | 3 | 59 | 0 |
| Dremora | 2 | 12 | 8 | 0 |
| Nórdicas | 2 | 0 | 5 | 0 |
| Orcas | 2 | 0 | 0 | 0 |

**This is the most important finding in the report.** The upstream's prose
convention does *not* differ from its item-name convention for demonyms -- it
capitalizes them in both. `Dwemer` is capitalized 643 times mid-sentence in
dialogue against 7 lowercase uses; `Imperial` 1522 against 29; `Dunmer` 1027
against 3; `Nórdico` 246 against 6. Only three class (c) words show real
lowercase usage in prose: `Daedra` (81 lower vs 452 upper), `Orco` (30 vs
134) and `Enano` (18 vs 25), and even those lean capitalized.

So lowercasing demonyms in item names would leave the names inconsistent with
28919 lines of dialogue that capitalize the same words. A demonym pass is a
whole-corpus decision, not a name-field decision.

## 4. Sizing

| | rows |
|---|---|
| multiword name rows in scope | 5670 |
| rows that would change under a pass that lowercases (a) and (c) and keeps (b) | 4812 |
| rows containing at least one class (d) word (need a human look) | 196 |

**4812 of 7085 in-scope rows (68%) change.** The 858 multiword rows that do
not change are the all-proper-noun names (`Llave de Balmora`, `Túnica de
Divayth Fyr`) plus the 99 already in sentence case.

The class (d) exposure is small: 196 rows, 2.8% of the in-scope set. Those are
reviewable by hand in a single sitting.

Splitting the change by cause:

- lowercasing class (a) words alone accounts for the large majority (6670 of
  the 8563 capitalized-word occurrences);
- class (c) demonyms account for 371 occurrences, concentrated in
  `Dwemer` (113), `Imperial` (74), `Daédrica`/`Daédrico` (48),
  `Nórdica`/`Nórdico` (44).

Sample of what changes:

| English | current Spanish | after the pass |
|---|---|---|
| Rowboat | Bote de Remos | Bote de remos |
| Travel Lantern | Linterna de Viaje | Linterna de viaje |
| Silt Strider | Zancador de Ciénagas | Zancador de ciénagas |
| Common Rug (Trapped) | Alfombra Común (Trampa) | Alfombra común (trampa) |
| Strange Dwarven Light | Extraña Luz Enana | Extraña luz enana |
| Magic Rock of Maar Gan | Roca Mágica de Maar Gan | Roca mágica de Maar Gan |
| Koal Cave Shrine | Santuario de la Cueva Koal | Santuario de la cueva Koal |
| Dwarven Chest | Cofre Dwemer Robusto | Cofre dwemer robusto |

## 5. Recommendation

**A mechanical pass is feasible, but it needs the 704-word proper-noun list
plus a review of 196 rows, and the demonym half of it should be split off.**

Concretely:

1. **Do the class (a) pass.** Lowercasing ordinary nouns and adjectives is
   the bulk of the win, it is what Spanish orthography actually requires, and
   the proper-noun list needed to protect it is well characterized. The
   never-lowercase-in-prose heuristic gives a high-precision first cut, and
   the curated override list closes the gap.
2. **Hold the class (c) demonym pass as a separate decision.** It is
   orthographically correct (`cofre dwemer`, `coraza nórdica`) but it puts
   371 name occurrences out of step with roughly 5000 capitalized demonym
   uses in dialogue prose. Either do both together or neither.
3. **Hand-review the 196 class (d) rows** before or after the pass. They are
   a bounded, one-sitting job.

### Main risks

- **Words that are proper in one name and common in another.** This is the
  real hazard and it is not hypothetical. `Casa` is an organization in
  `Gran Casa Redoran` and `Sexta Casa` (the Sixth House) but a building in
  `Llave de la Casa de Maren`. Worse, `Amuleto de la Sexta Casa` naively
  becomes `Amuleto de la sexta casa`, destroying an organization name out of
  two words that are both class (a) in isolation. Likewise `Monte` is proper
  in `Monte Kand` and common elsewhere, and `Este`/`Norte`/`Oeste` are
  directions in most names but region-name components in a few. A word-level list cannot
  resolve these; they need either a phrase-level exception list
  (`Casa Dagoth`, `Casa Redoran`, ... as fixed strings) or the 196-row manual
  pass. Recommend the phrase-level list, since House names recur.
- **The proper-noun list has a long tail.** 470 of the 704 class (b) words
  occur exactly once. Each is a single name, so a misclassification costs one
  row, but it also means the list cannot be validated by eyeballing the top
  of a frequency table -- the tail is 67% of it.
- **Truncations and abbreviations.** The 31-character UI limit has produced
  fragments (`Asequibl`, `Aseq`, `Eléctr`, `Secrt`, `Insuperab`) and
  abbreviations (`Izq.`, `Der.`, `Hab.`, `Arm.`). They classify as (a) and
  lowercase correctly, but they defeat any dictionary-based validation, so
  the override list has to carry them explicitly.
- **The English source is not a reliable guide.** English Title Case
  capitalizes both proper and common words, so the `en` column cannot be used
  to distinguish them. All the signal has to come from the Spanish side.
- **Hyphenated Nord epithets** (`Corazón-de-Piedra`, `Persigue-Lobos`,
  `Melena-Helada`, `Diente-Azul`) are proper names whose internal words are
  common nouns. Tokenize on whitespace, not on hyphens, or these will be
  mangled.
- **Roman numerals** (`Libro VIII`, `Volumen III`) must be protected. There
  are 8 such tokens across 32 occurrences; a naive lowercase turns `V` into
  `v`.
