# Small wording cleanup (DECISIONS 186)

Owner decisions 2026-09-11. Each item is a few records. Use `just ctx
<type> <id>` / `just en <type> <id>` before editing a line. Edit JSON
with byte-precise edits (sed or a tiny python that preserves the split.py
format: indent 2, ensure_ascii False, trailing newline); verify with
`git diff --stat` that only intended lines changed.

## 1. GameSetting wordings (Morrowind 01_GameSetting.json)

- `sAttributeWillpower`: "Fuerza voluntad" -> "Fuerza de voluntad". Then
  `rg "Fuerza voluntad" src ini terms` and follow every quotation of the
  attribute label (dialogue, books, class descriptions, terms current
  forms). Check the attribute label also appears in `src/Espanol -
  Morrowind/*Attribute*` or Skill descriptions and align them.
- `sEditNote`: "Edit note" -> "Editar nota".
- `sSkillClassMajor` / `sSkillClassMinor`: "Habilidades primarias" /
  "Habilidades secundarias" -> "Habilidades mayores" / "Habilidades
  menores". Also `sChooseClassMenu3`/`4` ("Habilidades Primarias:" etc.
  now sentence case) and any other GameSetting or prose that says
  primarias/secundarias for Major/Minor skills (`rg -i "habilidades
  (primarias|secundarias)" src ini`; the English is Major/Minor Skills).
  Class descriptions and the chargen dialogue may quote them.

## 2. "mujer sabia" casing (DECISIONS 63(3))

Rule: lowercase where the English of the same line writes "wise woman",
capitals where it writes "Wise Woman". `tmp/aligned.tsv` (columns type,
id, field, en, es, ...) pairs each Spanish text with its English. Find
every es text containing "Mujer Sabia"/"Mujeres Sabias" whose en says
lowercase "wise wom" and lowercase it (12 expected, journals about
"wise woman Manirai" among them). Do NOT touch the two Class records
`wise woman` / `wise woman service`, which stay "Mujer sabia" as class
names (sentence case like every class). Do not capitalize any lowercase
line. If a Spanish topic id is involved, stop and report instead of
editing.

## 3. Leftovers from DECISIONS 173

- Spell "armor eater": now "Devorador de armas" or similar; rename to
  "Comearmaduras" (the verb+noun coinage family, DECISIONS 156(3)).
  Update the term (`just term` first) and sweep prose.
- The TT_HairShirt journal entries say "la cilicio": cilicio is masculine;
  fix article and agreement in every journal entry and line that says it
  (`rg -i "la cilicio|una cilicio|esa cilicio" src`).
- DialogueInfo 25257250481672719256: "the one-time pledge of 50 gold"
  rendered "la única fianza"; retranslate that clause (a one-off pledge,
  not the only one). Read the full line with `just ctx`.
- DialogueInfo 12088220111058631751: "taken their toll on you" rendered
  "la ha tomado contigo"; retranslate ("te han pasado factura" or the
  like; neutral Latin American register, no calques). Read the full line.
- Sermon 13 (Book `BookSkill_Alteration4`) wraps the sermon in straight
  double quotes where the other 36 Lessons volumes use the single quote
  (DECISIONS 158). Change the double quotes to the single-quote shape the
  other volumes use; look at Sermon 12 and 14 for the exact form. NOTE:
  the sermons are listed in `variety-keep.txt`, which scripts must not
  edit: make this one edit by hand (a targeted sed on that record only is
  fine) and say so in the report.

## STATUS.md

Run-log row at the top (shape of the rows above it) with commit `(next
commit fills)`; fill the previous row's `(next commit fills)` with the
hash given to you. Remove or update the deferred bullets touched
(DECISIONS 173 leftovers, mujer sabia, Sermon 13). Do not edit
DECISIONS.md, TOOLING.md, ROADMAP.md, README.md, GUIDELINES.md, justfile.
Do not commit.

## Checks

`sh scripts/pass6/checks.sh` (foreground, 400000 ms timeout). Report each
edit old -> new with record ids, counts per sweep, term edits, `git diff
--stat`, checks result.
