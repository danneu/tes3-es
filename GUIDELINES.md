# Translation guidelines

These describe the conventions the upstream translation already follows, so
that every fix stays consistent with the text around it. When in doubt,
match the majority usage in `src/`; `just align` and `grep` on
`tmp/aligned.tsv` show how a term is used elsewhere.

## Variety

- Spain Spanish (castellano), as in the upstream. Keep vosotros/vuestro,
  "coger", "vale", and the rest of the peninsular vocabulary.
- NPCs address the player with tú. "Usted" appears only a handful of times;
  do not introduce it.
- The player is addressed by placeholders that must survive untouched:
  `%PCName`, `%PCRace`, `%PCClass`, `%PCRank`, `%Name`, `%Race`, `%Class`,
  `%Faction`, `%Rank`, `%Cell`, `%NextPCRank`, and the like. They are
  replaced by the engine at run time.

## Names

- Item, container, creature, spell, and faction rank names use Title Case:
  "Cofre de Madera", "Túnica Normal". Prepositions and articles stay lower
  case ("de", "la"). This is the upstream's convention (about 98% of
  multiword names), not standard Spanish, which capitalizes only the first
  word and proper nouns ("Espada de hierro", as in Bethesda's official
  Spanish localizations). Switching would be a single mechanical pass with
  a proper-noun list; until that is decided, keep matching the upstream.
- One English name gets one Spanish name. `glossary.tsv` is the list of
  decided terms; `just lint` reports records that disagree with it.
- Proper nouns of people and places are kept as in English unless the
  upstream already translated them (for example "Sexta Casa" for Sixth
  House). Check `tmp/aligned.tsv` before translating a name that looks
  English: about a third of names are identical in both languages on
  purpose.
- Gendered NPC names follow the NPC's sex: "Vampiro" / "Vampiresa",
  "Devoto" / "Devota". Both forms are listed in the glossary as variants.

## Text

- Accents are written on capitals too: "Ébano", "Índice".
- Inverted marks always open questions and exclamations.
- Journal entries are first person, past tense, matching the English.
- Book text is HTML-ish markup from the original. Edit only the words; keep
  every `<BR>`, `<DIV>`, `<FONT>` tag and the `\r\n` sequences exactly.
- Dialogue "text" fields are shown verbatim in the dialogue window. Keep
  paragraph breaks where the English has them.

## What never changes

- Record ids, script names, mesh and icon paths, sound paths.
- Dialogue topic ids are the topic names players see, and the Spanish
  plugins already renamed them. The engine links a topic when its id appears
  verbatim (accent-sensitive) in dialogue text, so a topic id and the text
  that mentions it must be spelled identically. Rename topics only with
  `scripts/rename_topic.py`, which also updates every AddTopic reference.
- Cell names are ids too: doors, path grids, AI packages, dialogue filters
  and scripts all name a cell as a string. Rename cells only with
  `scripts/rename_cell.py`, which updates every reference, including the
  cell literals in scripts.
- Records listed in `spell-nofix.txt` contain deliberate misspellings
  (illiterate letters, drunk or hissing speech). Scripted passes skip them;
  edit them by hand only.
- Anything inside a dialogue result script (the `script_text` field), other
  than string literals shown to the player via MessageBox. The same holds
  for `Script.text`, which OpenMW compiles from the source text at load
  time, ignoring the compiled bytecode tes3conv preserves -- so a `text`
  edit is authoritative here (only the vanilla engine would need a
  construction set recompile).

## Workflow for a fix

1. `just find "phrase seen in game"` to locate the record.
2. `just en <type> <id>` to read the English before changing a line.
3. Edit the Spanish field in `src/`. Leave a `"_note"` on the record when the
   choice is not obvious from the text; `just build` strips it. If the choice
   affects more than one record or will come up again, add an entry to
   `DECISIONS.md` instead.
4. If the change is a term choice, add or update the line in `glossary.tsv`
   and run `just lint` to find the other records that use the old form.
5. `just build`, relaunch OpenMW, verify.
6. Commit with a message naming the record type and id or topic.
