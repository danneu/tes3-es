# GameSetting labels to sentence case (DECISIONS 184)

Owner decision 2026-09-11: GameSetting string values follow the names
rule (GUIDELINES "Names", DECISIONS 26/30): only the first word and proper
nouns are capitalized. Pass 4 converted `name` fields but never walked
GameSetting `value.data` strings, so ~300 upstream Title Case labels remain
("Clase de Armadura", "Correr Siempre", "Sensibilidad del Ratón"). The 21
GameSettings translated on 2026-09-10 already use sentence case.

## Scope

Every record of type GameSetting with `value.type == "String"` in the
three Spanish plugins under `src/`. A string qualifies when at least one
word after the first is capitalized and is not a proper noun.

## How

1. Extend `scripts/sentence_case.py` (or add `scripts/gmst_case.py` that
   imports its `convert`, `read_proper`, `read_exceptions`,
   `prose_lowercase_words`) so GameSetting `value.data` strings go through
   the same conversion with the same proper-noun and exception tables
   (`scratch/20260904-proper-nouns.tsv`, `-case-exceptions.tsv`). Same
   report format: TSV of type/id/field/before/after/flags, `--apply` to
   write. Keep the file format byte-identical elsewhere (split.py format).
   Keep the script typed (annotate parameters and returns). Add a unit
   test in `tests/` for the GameSetting path (a record converts, a
   proper noun survives, a `%s`/`%d` format token survives).
2. Dry-run, read the whole report. Things to watch:
   - Format tokens (`%s`, `%d`, `%.0f`) and trailing spaces/colons must
     survive untouched.
   - ALL-CAPS tokens stay (the script already does this).
   - Proper nouns: Tamriel, Morrowind, Vvardenfell, Imperial when it is
     the Empire, god and Daedra names, faction names. Anything the
     report flags `unknown:<word>` gets a decision: add to the proper-noun
     table or lowercase. Record each decision in the table so the run is
     idempotent.
   - `sDefaultCellname` "Tierra Salvaje" (Wilderness) is a cell name shown
     on the map: convert to "Tierra salvaje" -- it is a common noun phrase,
     not a place name. Note it in the report.
   - Skill and attribute names (sSkillX, sAttributeX): convert. Do NOT
     reword them (e.g. "Fuerza Voluntad" stays as "Fuerza voluntad"; a
     rewording is a separate call -- list any you think deserve one under
     "Noticed, not done").
   - Strings that are whole sentences or messages (sMagicPCResisted etc.)
     are already sentence case for the most part; convert any that are not.
3. Cross-references. GameSetting labels are quoted in prose: skill names
   in trainer/skill dialogue and books, attribute names, "Clase de
   armadura" in books. After the apply, `rg` the src tree, `ini/` and
   `terms/` for every `before` string (case-sensitive) and convert
   matches that quote the label; leave proper sentence starts alone.
   Report the count per string. The `terms/` store: if a term's current
   Spanish form is a converted label, use the script's `--terms` path or
   fix by hand so `just lint` name rows stay 0.
4. Run `sh scripts/pass6/checks.sh` (about 3 minutes, foreground, 400000
   ms timeout) and `python3 -m unittest discover -s tests -q`.
5. STATUS.md: add a run-log row at the top of the table (see the
   `flamebolt-family` row for shape) with commit `(next commit fills)`;
   also fill the `flamebolt-family` row's commit column with `d031de10`.
   Remove the game-setting casing item from "Open owner calls" if one is
   there.

## Never

Do not edit DECISIONS.md, TOOLING.md, ROADMAP.md, README.md,
GUIDELINES.md or the justfile. Do not git add or commit. Do not touch
`data/`, `scripts/spell.py`, `scripts/spell_seed.py`,
`tests/test_spell_batch.py`, `voice/`, `docs/`. Records listed in
`spell-nofix.txt` and `variety-keep.txt` are never edited by a script.

## Report

Counts (records converted per plugin, prose sweeps per string, proper
nouns added), the full list of `unknown:` decisions, anything under
"Noticed, not done", `git diff --stat`, checks and test results.
