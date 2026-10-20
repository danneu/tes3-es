## NNN. Cited work titles: sentence case, straight double quotes; laws and labels excepted (2026-10-19)

Context: 157(6) put Book names in sentence case. 353 put the three
prophecy-verse titles in sentence case and in quotes. Dialogue and books
still cited other works in three ways: bare ("un ejemplar de A
contrapelo", "MI copia de Legiones de muertos"), quoted in title case
("Metafísica Divina"), and quoted in sentence case. A bare
sentence-case title reads as prose. The audit
(scratch/20261019-titles/report.md, findings.tsv) reviewed every
citation and found 95 lines to fix. It left eleven questions and the
title-case topic ids for the owner. The owner answered on 2026-10-19.

Decision: (1) A cited work title is sentence case inside straight
double quotes. That covers a book, poem, song, sermon or prophecy
verse. Proper names inside it keep their capitals ("Libro de alcoba de
Boethiah", "Cuatro Esquinas de la Casa de los Problemas"). A Spanish
article that the sentence needs stays outside the quotes (`las
"Crónicas de Nchuleft"`). Only the straight `"` is used: curly quotes
and « are not separators in keywordsearch.cpp and break topic links.
(2) A name of a thing in the world keeps its capitals even when it
names a text ("las Siete Visiones", 264(2)). (3) Exception (a):
official documents, laws and charters keep the capitals of their
significant words and take no quotes ("Ley de Gremios", "Estatutos del
Gremio de Magos"). The charters' two quoted "Ley de Gremios" lose their
quotes. (4) Exception (b): labels never take quotes. A label is a
Book's own name field, a quest name or a title line inside a book.
"Gremio de Magos: Robar el Chimarvamidium" stays as it is.
(5) The owner's answers:
- Kagrenac: `el "Libro de planos de Kagrenac" y los "Diarios de
  Kagrenac"`. The plural stays for the topic link.
- Hospitality Papers in prose are a permit, not a work: "papeles de
  hospitalidad", lower case.
- 'Casa Redoran: Informe de Shishi' is kept.
- Trebonius (25870222012130220462): 'Este libro, "El huevo del tiempo",'.
- The Red Book is "Libro rojo de la Gran Casa Redoran" (short form
  "Libro rojo"), quoted, in sentence case.
- "Enciclopedia tamriélica" is quoted every time.
- Foreign-language titles are quoted ("Mnoriad Pley Bar", "Meh
  Ayleidion", "Dansir Gol", "Dirith Yalmillhiad").
- The Gnisis pass and ledger names keep their descriptive form as they
  are: "Pase: mina de huevos de Gnisis", "Cuentas de la mina de Gnisis"
  (owner, after the hold: the ledger cannot carry the cell name "Gnisis,
  Mina de Huevos" inside 31 characters).
(6) Names beside the rule:
- "la batalla de la Montaña Roja": "batalla" is a generic noun, lower
  case except at the start of a sentence or a name.
- "las Herramientas de Kagrenac" are named artifacts, capitalized
  everywhere.
- Both get a phrase row in tables/proper-nouns.tsv.
- "La Reina Loba" in the nine Wolf Queen Book names and title lines,
  for Potema's byname.
- J'Zhirr takes the Npc record's spelling everywhere it is text, per
  304(4): the Book "Nota de J'Zhirr", the key "Llave de J'Zhirr" and three
  dialogue lines (19521152372291710481, 274292533383316844,
  29246122175967962). Record ids, owners, speakers and filters keep the
  id "J'zhirr". The proper-nouns row "J'zhirr" is removed.
- 'Diez-Lenguas' Weerhat keeps its single quotes, as DECISIONS 333
  has it. The quotes are part of the Npc's name, which is a label, not a
  quotation, so GUIDELINES "Text" does not apply. The brief's item to put
  1910120722584628677 and 244499154941416119 in double quotes was wrong.
  2b6b30a1 applied it, and A230 reverted it. 333 stands.
(7) Topic ids that are titles take sentence case through
`rename_topic.py`, per 185(1): each word takes the case of its English
counterpart, and a capital inside the English id is lowered, as
"Divine Intervention scrolls" became "pergaminos de intervención
divina". "Durmientes" (English "Sleepers") keeps its capital: it is one
word, so it is the id's first word, and the English starts with a
capital. "ataques de Durmientes" (English "Sleeper attacks") becomes
"ataques de durmientes": the member noun is lower case inside the id,
per 347(2). This entry amends
353 only by generalizing it from the verse titles to every cited title.

Rejected:
- Capitals in quoted titles (title case), which follow the English.
- Leaving titles bare. Once quoted, no title read better with capitals.
- Quotes in quest names, which would put nested quotes in the journal
  heading.
- Lower case for Kagrenac's books as private notebooks: the term
  kagrenac-s-planbook.book pins the name.
- The Book form "Informe sobre Shishi" for the quest name, which would
  split it from the topic.
- "Tamrielica" as a fixed Latin-style title.
- Bare foreign titles, read as names of classics.
- Capitals for the battle, which is a generic noun.
- Lower case for Kagrenac's Tools, which are named artifacts.

Consequences: seven commits.
- 2b6b30a1 (STATUS A224): quotes and case in 120 records. These are 84
  audit fixes, 21 Kagrenac lines, 5 hospitality lines, the Trebonius
  line, 6 books (Alteration2, Block3, Marksman2, both charters, Sharn's
  notes), 2 'Diez-Lenguas' lines (reverted in A230) and
  BookSkill_Acrobatics2 by hand (spell-nofix).
- 7aff1c46 (A225): 39 records. The battle is lower case in 18, the
  Tools are capitalized in 12, plus the 9 Wolf Queen Books and
  J'Zhirr. bk_vivec_no_murder and bk_vivecs_plan were edited by hand
  (variety-keep). Two proper-nouns rows were added.
- 51405f38 (A226): case-only renames in `rename_topic.py` (TOOLING
  draft scratch/20261019-titles/tooling-rename-case.md).
- 8467255a (A227): 12 topic ids renamed: La lengua común, El progreso
  de la verdad, Metafísica divina, Huevo del tiempo, Secretos de cocina
  Redoran, Thirsk, una historia, Antecedentes de la ley dwemer,
  Jardines colgantes, La profecía perdida, Las siete maldiciones, el
  extraño, ataques de durmientes. 6 AddTopic calls followed, plus 12
  topics.tsv rows and 76 links.tsv rows.
- The follow-up (A228) clears GIT_* in the new git test, so that it
  cannot write the outer index from inside the pre-commit hook.
- 78478f19 (A229): J'Zhirr in the key and 3 dialogue lines; the
  proper-nouns row "J'zhirr" is removed.
- A230: the two 'Diez-Lenguas' journals go back to 333's single-quoted
  Npc name.

None of the changed lines is voiced. The checks pass, linkmap check
reports 0 problems, and learnable is 2032 ok.

Left open:
- The Gnisis names. "Pase: Mina de Huevos de Gnisis" (30 characters)
  fits the 31-character limit. The ledger does not: "Cuentas de la
  Mina de Huevos de Gnisis" is 38. The alternative that uses the cell
  name verbatim is "Cuentas: Gnisis, Mina de Huevos" (31), which is a
  new shape.
- Periodicals other than the Red Book, and scripture, have no case yet.
