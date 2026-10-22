# Titles and topic-id casing: apply brief (2026-10-19)

Read AGENTS.md, docs/evidence/356/20261019-titles/report.md, findings.tsv, and
DEC-0157, DEC-0185, DEC-0264, DEC-0293, DEC-0296, DEC-0304, DEC-0347, DEC-0356 first.

## The rule (owner, 2026-10-19)

A cited work title (book, poem, song, sermon, prophecy verse) is
sentence case inside straight double quotes. Proper names inside it keep
their capitals. A name of a thing in the world keeps its capitals even
when it names a text ("las Siete Visiones"). Two exceptions:
(a) official documents, laws and charters keep the capitals of their
significant words and take no quotes ("Ley de Gremios", "Estatutos del
Gremio de Magos");
(b) labels never take quotes: a Book's own name field, a quest name, a
title line inside a book.
Use straight `"` only: curly quotes or « break topic links
(keywordsearch.cpp separators).

## Owner and orchestrator answers to the report's questions

1. Kagrenac: `el "Libro de planos de Kagrenac" y los "Diarios de
   Kagrenac"`; the plural stays for the topic link.
2. Hospitality papers: lower case "papeles de hospitalidad" in prose.
3. Quest names: no quotes (exception b).
4. "Casa Redoran: Informe de Shishi": keep.
5. Trebonius 25870222012130220462: `Este libro, "El huevo del tiempo",`.
6. Topic ids: see below.
7. Red Book: `"Libro rojo de la Gran Casa Redoran"`, quoted, sentence case.
8. `"Enciclopedia tamriélica"` everywhere, quoted.
9. Foreign-language titles: quoted.
10. Laws and charters: exception (a).
11. Gnisis pass and ledger names: follow the decided cell name exactly.
- "la batalla de la Montaña Roja": generic noun lower case, everywhere.
  "las Herramientas de Kagrenac": capitalized, everywhere. Add rows to
  layers/core/tables/proper-nouns.tsv for both. If a term in terms/ or an earlier
  DECISIONS entry already settles either differently, stop and report.
- 'Diez-Lenguas' Weerhat in single quotes (1910120722584628677,
  244499154941416119): follow GUIDELINES "Text".
- "La reina loba" Book names -> "La Reina Loba"; bk_notefromj'zhirr ->
  "Nota de J'Zhirr".
- Prophecy titles inside Book texts that 353 did not reach: apply 353.

Investigate and report only, no change: DialogueInfo 2739375643256517662
also in unirte_al_Gremio_de_Ladrones with unrelated text; script
BILL_TT_Tralas_Rendas English MessageBoxes (is it vanilla, can a player
see it, what does Tribunal.esm have).

## Topic ids (owner: teach the script, then rename)

Add case-only support to tools/edit/rename_topic.py: macOS has a
case-insensitive disk, so the file rename goes through a temporary name
(and git sees the rename). Add tests. Then rename, following DEC-0185
(sentence case, the English id's own first capital):
La Lengua Común, El Progreso de la Verdad, Metafísica Divina (AddTopic in
Morrowind 08_Script must follow), Huevo del Tiempo (no "El" added),
Secretos de Cocina Redoran, Thirsk, una Historia, Antecedentes de la Ley
dwemer, Jardines Colgantes, La Profecía Perdida, Las Siete Maldiciones,
el Extraño, Durmientes, ataques de Durmientes. Durmientes is a member
noun (DEC-0046, DEC-0373): lower case unless the English id starts
with a capital and DEC-0185 says otherwise; report what you chose.

## Rules

- Voice gate: any line with a key in layers/core/voice/provenance.json on its sound
  path is listed in docs/evidence/356/20261019-titles/voice-held.md, not changed.
- Records in spell-nofix.txt or variety-keep.txt: edit only by hand
  with the Edit tool.
- Text edits go through batch-extract/batch-apply or a script with a
  per-record expected-before check; twins follow their group.
- Never edit DECISIONS, TOOLING, README, ROADMAP, GUIDELINES or the
  justfile. Draft one unnumbered entry,
  docs/evidence/356/20261019-titles/decisions-titles.md, for the rule, its
  exceptions, the answers and the counts (it generalizes the prophecy-verse
  title rule to every cited title), and one TOOLING draft if rename_topic.py changes.
- Commits: Conventional Commits, why-body, no attribution, STATUS run row
  in the same commit. One commit per kind: the quotes/case fixes; the
  names (batalla, Herramientas, Reina Loba, J'Zhirr); the script support
  with tests; the renames. Before each: `sh scripts/pass6/checks.sh`
  passes, `python3 tools/links/linkmap.py check` 0 problems, learnable 2032
  ok. Never --no-verify; 600000 ms timeout; one commit at a time; never
  push. One command per Bash call, plain git, rg. Prefix commands with
  env MW_DATA="/Users/dan/Documents/morrowind-goty/Data Files".

Report: per commit hash and counts, held voice items, the two
investigations, anything you stopped on, the draft file names.
