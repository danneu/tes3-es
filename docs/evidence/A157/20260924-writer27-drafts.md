# Writer 27 drafts (2026-09-24)

## 287. The Hist and Heartland sweep: scope and edge forms (2026-09-24)

Context: writer 27 applied DECISIONS 285 ("las Tierras Centrales") and 286
("los Hist") to every record. The English has "Hist" in bk_annotatedanuad,
bk_childrensanuad, bk_manyfacesmissinggod (lower-case "the hist"),
BookSkill_Axe3 and two dialogue lines (Trasfondo 18255178579924776,
Reeh-Jah 120501284514593885); "Heartland" in BookSkill_Heavy Armor2 (twice),
bk_arcturianheresy ("the Eastern Heartland"), bk_varietiesoffaithintheempire
("the Valley Heartland"), BookSkill_Speechcraft3 ("this Heartland wood"),
"Heartlanders" six times in bk_reflectionsoncultworship..., and lower-case
"heartland" in bk_provinces_of_tamriel and its five Cyrodiil dialogue copies
("The Imperial City is in the heartland, the fertile Nibenay Valley"),
bk_great_houses ("the heartland of Morrowind"), bookskill_enchant5 ("the
Colovian heartland") and BookSkill_Mysticism4 ("the heartland of Veloth").

Decision: (1) "the Hist tree" is "el árbol Hist"; "Hist sap" is "savia de los
Hist"; the lower-case "hist" of bk_manyfacesmissinggod is the same beings
("los Hist"). Every other "arboleda" in the corpus (Brodir Grove, the
Raven Rock grove, ordinary groves in books) is a real grove and stays.
(2) "the Eastern Heartland" is "las Tierras Centrales del Este", "the Valley
Heartland" "las Tierras Centrales del Valle", "this Heartland wood" "este
bosque de las Tierras Centrales". (3) "Heartlanders" is "los nativos de las
Tierras Centrales"; the same edit fixed the reflectionsoncultworship clause
that said the Heartlanders "respect" the Alessian Order "since time
immemorial" where the English says they "regard [it] as a dark age", and
the garbled "partes menores en los nativos y la historia imperiales"
("minor parts in Heartland and Imperial history"). (4) "The Imperial City is
in the heartland, the fertile Nibenay Valley" names the same central region
of Cyrodiil, so the book and its five dialogue copies say "en las Tierras
Centrales" despite the lower case. (5) A lower-case "heartland" of another
land (Morrowind, Veloth, Colovia) is a plain noun and keeps its rendering;
terms/core `heartland.place` carries three accepted exceptions for them.

Rejected: keeping the Nibenay line generic ("el corazón del país"): it is the
region the owner named, and the term would need five more exceptions to
hide it; aligning the Morrowind and Veloth "heartland" (the region name
belongs to Cyrodiil).

Consequences: terms/core gains `hist.lore` and `heartland.place`, so lint
enforces both; tables/proper-nouns.tsv gains "Hist" and "Tierras Centrales";
the books brief addendum and combined brief state both rules for the
remaining runs.
