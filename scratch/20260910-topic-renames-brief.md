# Topic renames brief (2026-09-10), DECISIONS 163

Rename 23 topic ids and rewrite every line that must keep linking them.
The 24th, magia -> magicka, is a separate run (DECISIONS 164).

## The renames (old id -> new id, English topic)

Fondo -> Trasfondo (Background)
Fuertes -> fuertes de la Legión (Forts)
Favor -> un favor (Favor)
prueba -> pruebas (proof)
picos -> picos de minero (pick axes)
Encargo -> encargo de Sharn (Errand)
Lamento -> hoja Lamento (Keening)
perdido -> esposo desaparecido (gone missing)
asesinado -> asesinato de Falco (assassinated)
robado -> pieles de guar robadas (robbed me)
encanta -> encantar (enchant)
sacarme -> liberarme (get me out)
entrega -> rendición (surrender)
ceder -> rendirse (yield)
reclamado -> regreso de Caius (recalled)
inestable -> el Mecánico inestable (unstable)
Nórdica -> armas nórdicas (Nordic)
bailar -> el baile (dance)
someto -> quiero ser vampiro (submit myself)
Consejo -> tu consejo (Counsel)
Manos -> Sus Manos (Hands)
escrito -> mandato (Writ)
recompensa -> precio por tu cabeza (bounty)

Before renaming a topic, run `just ctx Dialogue <old id>` and read the
English of its responses. If the new id above does not fit what the topic
is actually about, or the Bloodmoon/Tribunal sibling of the same English id
has a different Spanish id that also needs the change, say so in the report
and pick the id that fits; the list is a decision, but the English settles
the wording. Case: Morrowind topic ids are case-insensitive to the engine
but the file name and AddTopic calls follow the id as written; use the
casing above.

## Procedure per topic

1. `python3 scripts/rename_topic.py --dry-run "<old>" "<new>" src/*/`, read
   the report (it lists AddTopic calls and the filters it leaves alone),
   then run it without --dry-run.
2. `just links`: every line that links the topic in English and no longer
   contains the new id in Spanish is listed. Rewrite each so the new id
   appears verbatim and the line still reads as natural Spanish with the
   same meaning. Examples: "necesito tu consejo" for Counsel; "Sus Manos"
   for the Hands of Almalexia (the capital is part of the id; the engine
   matches case-insensitively, so "sus manos" links too, but write the
   capital where the English capitalizes Hands); "un favor" for Favor;
   "mandato" for every Writ line (an "escrito de ejecución" becomes
   "mandato de ejecución"; keep "honorable" where the English has it);
   "precio por tu cabeza" for bounty lines (the corpus addresses the
   player as tú; check the line's register and say in the report if a line
   uses usted).
3. A line that already contained the old id only by accident (the English
   does not have the topic word) must NOT be changed to contain the new id.
4. `just links` must be 0 before the next topic. `just typecheck` 0.
5. Write one row per rewritten line to tmp/triage/renames-lines.tsv:
   topic_new, type, id, en, es_old, es_new.

Use the batch tooling if it helps (`just batch-extract` / `batch-apply`,
README.md), or edit through a typed Python script in tmp/triage/; either
way write every plugin copy of a record (Morrowind, Tribunal, Bloodmoon
trees under src/). Never hand-edit JSON with an editor; use split.py's dump
via rename_cell.dump or the batch apply so diffs stay minimal.

## Terms

Two renames change a rendering and need a term in terms/core/collection.json
(shape: see any recent term; decision_refs ["163"]; run
`python3 scripts/term.py --index > terms/decisions.md` after): Writ ->
"mandato" (english canonical "Writ", aliases "writ of execution",
"Honorable Writ of Execution"; spanish preferred "mandato", inflections
"mandatos", "mandato de ejecución"; rejected "escrito"), and bounty ->
"precio por tu cabeza" (english "bounty" in the crime sense; rejected
"recompensa" with reason "the reward word; the bounty is what the player owes").
Check `just term "<form>"` first; if a term already exists, update it
instead. Any prose line that still says "escrito" for Writ or "recompensa"
for bounty outside dialogue (Script messages, GameSetting, Book) gets the
same sweep; report the count.

## Checks and report

At the end: `sh scripts/pass6/checks.sh` (lint name rows 0, links 0,
typecheck 0, build, spell 0; add new words to spell-allow.txt only if they
are real Spanish or settled coinage). Then `nix develop -c just
topic-collisions` and record the new hit total.

Write tmp/triage/renames-report.md: per topic the number of lines rewritten
and anything you changed against the list, the spell words added, the
new collision total, and any line you could not rewrite naturally (leave it
linking the old way and list it).

Do not edit ROADMAP.md, DECISIONS.md, GUIDELINES.md, README.md, TOOLING.md,
STATUS.md or justfile. Do not touch data/. Never git add or commit. Do not
touch scripts/spell.py, scripts/spell_seed.py, tests/test_spell_batch.py
(another session owns them).
