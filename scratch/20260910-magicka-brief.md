# Magicka brief (2026-09-10), DECISIONS 164

"Magicka" becomes the Spanish word for the pool wherever the English says
Magicka; "magia" stays wherever the English says magic. Read DECISIONS.md
entry 164 and GUIDELINES.md first.

## Scope of this run: every record type, dialogue included

Records to sweep (every plugin tree under src/): GameSetting (the stat
label, sMagDesc and the like, menu strings), MagicEffect descriptions,
Spell / Enchantment / Potion (Alchemy) / Ingredient / Armor / Clothing /
Weapon names, Class and Race descriptions, Birthsign descriptions, Book
text, Script message text (MessageBox strings only, never identifiers or
comments), Skill descriptions, DialogueInfo lines, and the topic itself: rename the
Spanish id of the English "magicka" topic (currently "magia") to
"magicka" with `python3 scripts/rename_topic.py --dry-run magia magicka src/*/`
then for real, and rewrite every line that links the topic in English
(its English contains "magicka" whole-word) so it contains "magicka";
`just links` must be 0 afterwards. Lines whose English says "magic" keep
"magia" and stop linking, which is the point (DECISIONS 163).

Method: use tmp/aligned.tsv (type, id, field, en, es) to find every field
whose English contains "magicka" (case-insensitive, whole word) and whose
Spanish says "magia"; decide the rendering from the English line, not from
the word count. "Fortify Magicka" is "Magicka extra" only if that is the
Fortify family's pattern (check `just term "Fortify"` and the sibling
names such as Fortify Health); "Restore Magicka" follows the Restore family;
"Resist Magicka" and "Weakness to Magicka" follow their families; "Spell
Absorption", "magicka multiplier", "magicka cost" and the rest are
translated in place. Grammar: feminine, "la magicka", never a plural.
Names have a 31-character limit; check `python3 scripts/typecheck.py` or
the existing length rule in scripts/ before writing a longer name.

A field whose English says "magic" (the craft) and whose Spanish says
"magia" is left alone. A field that mixes both is rewritten to keep both.

Write through a typed Python script in tmp/triage/magicka_apply.py that
writes every plugin copy with split.py's dump (see scripts/rename_cell.py
`dump`), and keep a row per changed field in tmp/triage/magicka-fields.tsv:
type, id, field, en, es_old, es_new.

## Terms and spelling

Add `magicka.attribute` to terms/core/collection.json (english canonical
"Magicka", sense "the pool of magical energy, not magic the craft";
spanish preferred "magicka"; rejected "magia" with the reason from
DECISIONS 164; decision_refs ["164"]; provenance "documented"), and update
any existing term whose Spanish form said "magia" for Magicka (Resist
Magicka "Resistir magia" from DECISIONS 152 is one; `just term magia`
lists them). Regenerate the index: `python3 scripts/term.py --index >
terms/decisions.md`. Add "magicka" (and "Magicka") to spell-allow.txt.

## Checks and report

`sh scripts/pass6/checks.sh` must pass: lint name rows 0, links 0,
typecheck 0, build, spell 0. Write tmp/triage/magicka-report.md: counts per
record type, the terms changed, any English line where the sense was hard
to call and what you chose, and any name that hit the length limit.

Do not edit ROADMAP.md, DECISIONS.md, GUIDELINES.md, README.md, TOOLING.md,
STATUS.md or justfile. Do not touch data/. Never
git add or commit. Do not touch scripts/spell.py, scripts/spell_seed.py,
tests/test_spell_batch.py (another session owns them).
