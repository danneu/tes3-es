# Topic-id cleanup (DECISIONS 185)

Owner decisions 2026-09-11. Every rename goes through
`python3 scripts/rename_topic.py` (read its docstring first; it rewrites
the Dialogue record, every DialogueInfo of the topic, the lines and
scripts that mention the id, and the registry `topics.tsv`). Never edit a
topic id by hand. After all renames: `just topic-graph`, `just topics`,
`just dupes`, `just coverage` must be 0.

## 1. Title Case left inside topic ids (DECISIONS 184 deferral)

Rename to sentence case, matching the GameSetting/spell labels:
- `pociones de Restaurar Salud` -> `pociones de restaurar salud`
- `poción de Curar Enfermedad Común` -> `poción de curar enfermedad común`
- `pergaminos de Intervención Divina` -> `pergaminos de intervención divina`
- `Intervención Divina` -> `intervención divina` (check the English id's
  casing; if the English is "Divine Intervention" capitalized as a topic,
  keep the first capital: `Intervención divina`. Topic ids follow the
  English id's own first-letter casing.)
- `Armadura Ligera sanguínea` -> `Armadura ligera sanguínea`
Then recase the 11 dialogue lines and the one `AddTopic` script call that
the gmst-case sweep left in Title Case (they are listed in STATUS.md
Deferred items; `rg` for the old ids). Remove that deferred bullet.

## 2. Missing accents

- `luchar contra mi` -> `luchar contra mí`
- `Ultimo enano Vivo` -> `Último enano vivo` (check the English id
  "Last Living Dwarf"; keep the English's first capital, lowercase the rest
  unless a proper noun).

## 3. Lanza de la Piedad Amarga

The Weapon records (Morrowind 14_Weapon.json:9343 and Tribunal
09_Weapon.json:1437) say "Lanza de la amarga piedad". Rename the topic
`Lanza de la Piedad Amarga` -> `Lanza de la amarga piedad` and sweep any
prose that still says "Piedad Amarga". `just term` for the weapon to be
sure the term form is the same.

## 4. Reavers (Bloodmoon)

The topic `Reavers` keeps its English id. Owner's word: **Asoladores**.
Rename `Reavers` -> `Asoladores`. Then every Spanish line that writes
"Reavers" (the four lines of the topic, the three `ultimos rumores` lines
noted in STATUS, and anything else `rg -i reavers src/Espanol*` finds)
says "Asoladores"/"asoladores" in a way that keeps the link (the id must
appear whole-word; case-insensitive is fine). The line that glosses
Reavers as "asaltantes" is rewritten so the gloss is no longer needed --
read the English with `just ctx DialogueInfo <id>` first. Also check
`terms/` for a reaver term and update or add one (rejected: "Asaltantes",
literal). Books and creature/NPC names that say Reaver: sweep them too
if the English word is the same faction; report what you find first in
the report, do not guess.

## 5. Tumbas de Skaalara

Keep. It is a Spanish-only topic (one Korst Wind-Eye line). Leave the
registry row with its note; update the note to say "kept: owner call
2026-09-11 (DECISIONS 185)". Remove the deferred bullet from STATUS.md.

## 6. Hands

The `Hands` deferred note is stale: the registry already pairs `Hands`
to `las Manos` (run C03). Just remove the mention from the deferred
bullet in STATUS.md.

## STATUS.md

Run-log row at the top (shape of the `gmst-case` row) with commit `(next
commit fills)`; fill the `gmst-case` row's commit column with `5f6e631c`.
Update or remove the deferred bullets touched (1, 3, 4, 5, 6 above and the
accents). Do not edit DECISIONS.md, TOOLING.md, ROADMAP.md, README.md,
GUIDELINES.md, justfile. Do not commit.

## Checks

`sh scripts/pass6/checks.sh` (foreground, 400000 ms timeout) and
`python3 -m unittest discover -s tests -q`. Report every rename
old -> new, the line counts swept per item, the Reavers findings, the
term edits, `git diff --stat`, and the check results.
