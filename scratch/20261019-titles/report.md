# Cited work titles: audit (2026-10-19, HEAD 9ceff10b)

Saved by the orchestrator from the audit agent's reply. Data:
findings.tsv (139 rows, fixes and owner lines; read without CSV
quoting), part-A/B/C.tsv (every reviewed unit), scan.py, esscan.py,
dump.py, lookup.py.

Rule under test (owner, amends DECISIONS 347(7)): a cited work title is
sentence case inside straight double quotes; proper names inside it keep
their capitals; a name of a thing in the world keeps its capitals even
when it names a text (264(2)).

Summary: 95 lines need a fix (65 quote only, 18 case only, 3 both, 1
name spelling); 52 lines plus 8 topic ids wait on owner questions. None
voiced. Straight `"` keeps topic links (keywordsearch.cpp separators);
curly quotes or « would break them.

## Fixes (clear)

- Crónicas de Nchuleft (15 lines), Chimarvamidium (14), Libro de alcoba
  de Boethiah (6), Cuatro Esquinas de la Casa de los Problemas (4
  journals, capitals stay), El camino del peregrino (4), Vampiros de
  Vvardenfell (4 unquoted + 3 "Volumen" -> "volumen", 157(3)), Sermones
  de Saryoni (4), Secretos de cocina Redoran (3), Legiones de muertos
  (3), Thirsk, una historia / Sovngarde, un reexamen (3), La guerra del
  Primer Consejo (2), Metafísica divina (3), Jardines colgantes (4), A
  contrapelo (1), Escritos de Galur Rithari (1), Libro rojo de los
  acertijos (1), Ley y costumbres en Morrowind (1), Canción del retorno
  (1 book, 2 places): add quotes and/or sentence case.
- Book names: "La reina loba" -> "La Reina Loba" in 9 Books (Potema's
  byname, proper-nouns row); bk_notefromj'zhirr "J'zhirr" -> "J'Zhirr"
  (304(4)).

## Owner questions (recommendation / rejected)

1. Kagrenac (21 lines): `el "Libro de planos de Kagrenac" y los "Diarios
   de Kagrenac"` / lower case as private notebooks.
2. Hospitality papers (5 lines): lower case "papeles de hospitalidad" /
   item-name capital.
3. Quest names naming a book: no quotes, labels / quotes in headings.
4. "Casa Redoran: Informe de Shishi" vs Book "Informe sobre Shishi": keep
   (matches topic) / the Book form.
5. Trebonius 25870222012130220462 `Este "El huevo del tiempo"` -> `Este
   libro, "El huevo del tiempo",`.
6. Title-case topic ids, case-only renames: La Lengua Común, El Progreso
   de la Verdad, Metafísica Divina (AddTopic in 08_Script), Huevo del
   Tiempo, Secretos de Cocina Redoran, Thirsk, una Historia, Antecedentes
   de la Ley dwemer, Jardines Colgantes; plus from the prophecy fix: La
   Profecía Perdida, Las Siete Maldiciones, el Extraño.
7. Red Book of Great House Redoran (6 lines + bk_redbook426): `"Libro rojo
   de la Gran Casa Redoran"` (157(4)) / periodical capitals.
8. "Enciclopedia tamriélica" quoted everywhere / Latin-style fixed name.
9. Foreign-language titles (Mnoriad Pley Bar, Mnoriad, Meh Ayleidion,
   Dansir Gol, Dirith Yalmillhiad): quote them / leave bare.
10. Laws and charters (Ley de Gremios 296(4), Estatutos del Gremio 214):
    confirm as an exception.
11. Gnisis "Pase: mina de huevos de Gnisis", "Cuentas de la mina de
    Gnisis": capitalize per the cell-label row / keep descriptive.

## Does the rule hold?

1. Unquoted sentence-case titles read as prose ("un ejemplar de A
   contrapelo", "La lengua común", "MI copia de Legiones de muertos");
   quotes fix every case, capitals would not. Labels (Book names, quest
   names, title lines in books) are unquoted by nature and their context
   marks them.
2. In-world names that name texts already keep capitals (Siete Visiones,
   Casa de los Problemas, "Historias del Corazón", "Canción Venenosa de
   Morrowind"). Real splits are in names: Batalla/batalla de la Montaña
   Roja (~15 vs book), Herramientas/herramientas de Kagrenac (~7 vs 12).
3. RAE DPD "mayúsculas": works first word only; sacred texts, periodicals
   and official documents capitalized. es.elderscrolls.fandom.com lists
   Spanish Skyrim titles in sentence case, "La Reina Loba" excepted.
4. No title read better with capitals once quoted.

Verdict: keep the rule with two exceptions: (a) official documents, laws
and charters keep significant-word capitals and no quotes; (b) labels
(the record's own name or heading) never take quotes. Periodicals (Q7)
and scripture (no case yet) stay open.

## Side findings

- Batalla/Herramientas casing splits need their own ruling.
- 1910120722584628677, 244499154941416119: `'Diez-Lenguas' Weerhat` in
  single quotes (GUIDELINES "Text").
- DialogueInfo 2739375643256517662 also exists in unirte_al_Gremio_de_Ladrones
  with unrelated text.
- Script BILL_TT_Tralas_Rendas has English MessageBox text ('Hit me
  again…', 'Die!'); check whether players can see it.
