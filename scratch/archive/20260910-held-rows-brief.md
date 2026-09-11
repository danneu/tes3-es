# Brief: apply the held pass 7 rows (DECISIONS 161)

Read AGENTS.md, then DECISIONS 154(7), 156(6), 157(8), 159(4-5), TOOLING 160 and DECISIONS 161 (the draft entry at the end of DECISIONS.md; do not edit it).

## Inputs

- `tmp/pass7/creatures-held.json` (13 rows, all Creature), `tmp/pass7/items-held.json` (9 rows, field `type` says Armor/Weapon/Clothing), `tmp/pass7/books-held.json` (17 rows, Book). Shape: id, en, es, es_new, family, note.
- Five more names from DECISIONS 159(5): Spell `surpassing sureflight` "Tiro insuperable" -> "Tiro firme insuperable"; Resist Fire records already say "Resistir fuego" (term only); Dead Adventurer / Dead Hero / Dead Smuggler FEMALE-flagged records already say "Aventurera muerta", "Heroína muerta", "Contrabandista muerta" (term only).
- `tmp/pass7/apply_names.py <Type> <glob> --write --decision 161` applies a proposal file: sets names, sweeps prose that quotes the old Spanish name where the English quotes the English name, renames a Topic whose id is the old Spanish name, appends a `terms/core` entry per changed English name unless the slug exists. Run it with `--dry-run` semantics first (without --write) and read the output. Split the items file per type first (it takes one type per run). Note the Creature rows' twin rule: same English must get the same Spanish; check "Muerto viviente mayor" (bonewalker_summon is en "Bonewalker" in the file, verify the record's English with `just en Creature bonewalker_summon`) and rename Greater Bonewalker too if its record exists ("Andahuesos mayor").

## The term work

For each held English name find the `.legacy` term that pinned it: `just term "<English>"` and `just term "<old Spanish>"` (e.g. nix-hound.legacy, bonewalker.legacy, flamebolt.legacy, finder.legacy; find the ones for Bonelord, Lame Corprus/Cojitranco, Goldbrand, Eltonbrand, Frostguard, Colovian, Honorable Writ, Resist Fire, Surpassing Sunlight, Dead Adventurer/Hero/Smuggler). For each such term edit `terms/core/collection.json` directly (typed Python, json.dump indent=2 ensure_ascii=False plus a trailing newline):
- `spanish.preferred` and `matching.forward_spanish_forms` take the new form(s); keep other accepted forms that still occur in src (check with rg) and drop those that no longer do; the retired form goes to `rejected` with a reason; `decision_refs` gains 161; `provenance` becomes "documented"; drop a "Missing decision provenance" limitation; keep `legacy_notes` untouched (the test requires the original note).
- For the feminine Dead X forms: add them to `spanish.alternatives` as {form, reason} and to `forward_spanish_forms`.
- If apply_names.py created a new core term for a name whose `.legacy` term you updated, delete the duplicate core term (one English form must belong to one term; `python3 scripts/term.py --index` and `just lint` report ambiguities).
- Where a legacy term's English form is a family word inside other names (Bonewalker inside Greater Bonewalker, Flamebolt inside the rings, Finder), check every name `just lint` then reports and add the rung forms to `forward_spanish_forms` (as `unclassified`) rather than exceptions: the store forbids name exceptions.

## Checks, in this order

1. `python3 scripts/term.py --index > terms/decisions.md`
2. `python3 -m unittest discover -s tests` must be OK (188 tests).
3. `sh scripts/pass6/checks.sh` must pass: lint name rows 0 and prose rows 42 (the standing false positives; if new prose rows appear, they are lines quoting an old name that the sweep missed: fix them in src, or if the English does not quote the name, add a prose exception with a reason citing DECISIONS 161), typecheck 0, build, spell 0, variety 0, links 0. `just spell` may report a new unknown word (nix, guardahielos, buscabestias, Andahuesos): add it to the spell dictionary the way earlier passes did (see `just spell` output and README "spell").

## Rules

- Never edit ROADMAP.md, DECISIONS.md, GUIDELINES.md, README.md, justfile, TOOLING.md, STATUS.md. Never git add or commit. Never touch `data/`, `scripts/spell.py`, `scripts/spell_seed.py`, `tests/test_spell_batch.py`, `scratch/untranslated.py`.
- Records in `spell-nofix.txt` and `variety-keep.txt` are never edited by a script.
- Plain ASCII in notes and code; Spanish text keeps its accents.
- Report: per file the counts (names, sweeps, topic renames), the legacy terms updated (id: old -> new), duplicates removed, lint/test/check results with the receipt path, and anything you left undone with the reason. Write the report to `tmp/pass7/held-apply-report.md` and return it.
