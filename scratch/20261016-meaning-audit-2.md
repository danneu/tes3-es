# Meaning audit, second pass: the suppressed negation pairs (2026-10-16)

Read-only. Nothing in src/ was edited.

## What was read

The first audit (scratch/20261016-meaning-audit.md) set aside 1035 sentence
pairs (scratch/20261016-meaning-audit/flags-negES-suppressed.json). In each,
the Spanish has a negation the English sentence lacks, but the English has an
implicit negative cue (un-, -less, unless, barely, few, little, fail, lack,
only, but...). This pass reads them.

Method:
- tmp/aligned.tsv was rebuilt from the current src/ (scripts/align.py), and
  the first audit's screen (scratch/20261016-meaning-audit/screen.py) was run
  again on it. A pair was kept only if the same pair (ref, sentence, English,
  Spanish) still comes out of the current src/. One pair no longer matched;
  the screen now also yields 4 pairs the first run did not. All 5 are 36
  Lessons sentences changed by DECISIONS 337, so they are out of scope.
- Records in spell-nofix.txt and variety-keep.txt were dropped: 16 pairs
  before merging, then 31 more merged pairs once the match was made
  case-insensitive (the lists write "BookSkill_Armorer4" where the record id
  is "bookskill_armorer4"). Voice-type lines and lines with a sound file were already
  excluded by the screen; 6 script Say strings were skipped as voiced.
- Identical (English, Spanish) pairs were merged: 789 distinct pairs before
  the keep filter, 758 in scope. Each pair carried its whole unit
  (full English and Spanish), its topic, and the cue words that suppressed it.
- Ten Opus readers read 80 pairs each under the first audit's brief
  (scratch/20261016-meaning-audit/brief.md) plus an addendum: check that the
  cue really carries the Spanish negation; the traps are "unless" read as a
  second condition, "barely"/"hard" read as "not"/"impossible", "a few" read
  as "few"; spans copied verbatim from src/ and counted with `rg -c -F`.

Result: 758 pairs read (752 classified, 6 Say strings skipped); 3 ERROR
groups covering 13 records plus 1 found in passing (1 record); 0 UNCLEAR.
In every other pair the cue carries the negation ("were unable to find" ->
"no encontramos", "unreasonable" -> "no hay forma de razonar", "only" ->
"no ... más que", and so on).

## ERROR

### A. "Nevermind" button as "No me importa." (6 records)

- English Choice "Nevermind" / "Nevermind." (the player backs out).
- Current Spanish span: `\"No me importa.\"` ("I don't care"). Inside the
  Siento-lo-que-hice choice it reads as defiance; beside "Lo pago." as
  refusing a fine out of contempt; in the ransom talk as not caring about the
  hostage.
- Records and counts (`rg -c -F "\"No me importa.\""`, file-wide; these are
  the only occurrences in src/):
  - `src/Espanol - Morrowind/31_Dialogue/3527_expiar.json`: 3 --
    15582267831029918182 ("Lo pago." / "No me importa."),
    2547910443323663622 ("Los pago." / ...), 1102299932260711640 ("Siento lo
    que hice..." / ...).
  - `src/Espanol - Morrowind/31_Dialogue/2108_Beden_Giladren.json`: 2 --
    21279210302246322895, 2017414809104011237.
  - `src/Espanol - Morrowind/31_Dialogue/1064_escritura_falsificada.json`: 1
    -- 1107454491077912844 ("Toma tu escritura." / ...).
- Proposed span: `\"Olvídalo.\"`; for Beden Giladren `\"No me interesa.\"`,
  which the same quest's other "Nevermind" button already uses.
- The two expiar "Pay it" records have no final period in the English, so
  the first screen did not pair them; same fault, same fix.
- Corpus tally of "Nevermind" buttons for reference: "No me interesa." 28,
  "No le haces caso." 24, "No importa." 20, "No te interesa." 6, "No me
  importa." 6, "No te importa." 5, others 1-3 each.

### B. "Nevermind" button as "No te importa." (5 records)

- English Choice "Nevermind." Current Spanish span: `\"No te importa.\"`
  ("none of your business"). Orvas Dren asks "Why do you want to be
  Hortator?"; the Legion asks about the player's past. The Spanish makes the
  player insult the speaker; the English only drops the question.
- Records and counts (only occurrences in src/):
  - `src/Espanol - Morrowind/31_Dialogue/2440_adalid_Hlaalu.json`: 4 --
    25900322532069326821, 13995396844620528, 2598230672421517515,
    2537347112881121228 (same English, all four).
  - `src/Espanol - Morrowind/31_Dialogue/0711_unirte_a_la_Legión_Imperial.json`:
    1 -- 16481230832111917664 ("Fui una víctima de las circunstancias..." /
    ...).
- Proposed span: `\"Olvídalo.\"` (or "No importa.").

### C. DialogueInfo:1005153272593428750 (Tribunal, the scrib and rat seller)

- English: "These creatures are priceless... but since I find myself
  unexpectedly short of cash, I'm reduced to selling off my superbly trained
  scribs and rats as pets."
- Current Spanish span: "pero ando corto de dinero, así que tengo que poner
  en liquidación mis scribs y ratas entrenadas como mascotas." (file
  `src/Espanol - Tribunal/22_Dialogue/0639_scribs_y_ratas_entrenadas.json`;
  rg -c: 1)
- Proposed span: "pero como de pronto me encuentro corto de dinero, me veo
  obligado a poner en liquidación mis scribs y ratas entrenadas a la
  perfección como mascotas."
- Why: "unexpectedly" and "superbly" are dropped, and "I'm reduced to" goes
  flat. "superbly" sets up the joke of the pets' "limited capacities" later.
  The topic id "scribs y ratas entrenadas" (DECISIONS 75(5)) stays intact.
- Twins: none.

### D. Script:vampdreamscript, the elder vampire dream (found in passing)

- English: "... sure that he will now bestow even greater power upon you.
  The entire clan's eyes are upon you. Walking towards the dais where he
  stands, ..."
- Current Spanish span: "seguro que ahora incluso te otorgará grandes
  poderes. Los ojos de todo el clan están sobre ti. Caminado hacia" (file
  `src/Espanol - Morrowind/08_Script.json`; rg -c: 1)
- Proposed span: "seguro de que ahora te otorgará poderes aún mayores. Los
  ojos de todo el clan están sobre ti. Caminando hacia"
- Why: "even greater" lost its comparative; the typo "Caminado" is fixed and
  "seguro de que" restores the preposition. The sentence sits outside the
  flagged pair, in the same MessageBox. It is a MessageBox literal, not voiced.

## UNCLEAR

None.

## Notes (not errors; for a later pass if wanted)

- The Seven Curses gloss: "Desesperación" in DialogueInfo:253481798128665567
  and "Desesperanza" in DialogueInfo:26247323472996427214 for the same name.
- DialogueInfo:24847217841443619009 (`0520_DA_Mehrunes.json`): "la mítica
  daga, el Navaja de Mehrunes" has a gender clash, and the line later calls it
  "el Filo".
- DialogueInfo:317904973207495299: "amenazó con comprar ... si no bajamos los
  precios" breaks the sequence of tenses ("bajábamos").
- Uncle Sweetshare loses "little" in "little %PCName" (tone only).
- "Incluso eso no cubre" is a calque for "Ni siquiera eso cubre"
  (chunk 02, n=187).
- One "door over there" drops "over there" (chunk 04, n=380); "casa no
  llorada" for "unmourned house" is a calque.

## Evidence

The addendum brief and the ten readers' results are tracked in
scratch/20261016-meaning-audit-2/ (brief2.md, results00-09.md). The other
working files (prep.py, the re-pointed screen.py, chunk00-09.json) stayed in
the session scratchpad and were not kept; the chunks can be regenerated by
running the first audit's screen on a fresh tmp/aligned.tsv.
