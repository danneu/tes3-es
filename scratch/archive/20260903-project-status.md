# Project status, 2026-09-03

Where the Morrowind English->Spanish translation project stands after the
first session, what was found, and what is still undecided. Companion
reports in this directory:

- `20260903-glossary-report.md`: the curated glossary's error list and
  judgment calls.
- `20260903-case-inventory.md`: sizing of a Title Case -> sentence case
  pass, with the full classified word table.

## Where we are

Phase: inventory and deciding guidelines. No translation text has been
changed yet. Nothing about conventions is decided; the files below describe
what the upstream does, not what we have chosen.

### Working

- `original/` holds the upstream "Ultimate Pack Traduccion Morrowind" v2.2
  plugins; `src/` holds them unpacked as JSON (6042 files); `data/` holds the
  upstream art (Spanish maps, HD menu textures) and translated Morrowind.ini.
- `just build` rebuilds `out/*.esp` in about 2 seconds. OpenMW's config
  points at `data/` and `out/` directly, so edit -> build -> relaunch is the
  whole loop. Verified end to end with a test edit.
- `just check` compares `out/` to a normalized `original/` with tes3cmd
  diff; an unedited tree reports zero differences.
- `just align` builds `tmp/aligned.tsv`: 41508 rows of English vs Spanish
  text matched by record id across Morrowind/Tribunal/Bloodmoon.esm and the
  four Spanish plugins.
- `just glossary-candidates` and `just lint` drive `glossary.tsv`.

### Tooling decisions already made

- tes3conv does esp <-> JSON. tes3cmd cannot rebuild from its dump; it is
  used for `check` and ad hoc inspection. Both live outside git
  (`tools/`, `../tes3cmd`).
- tes3conv normalizes plugins on the first round trip (drops empty
  subrecords, trailing NULs, junk padding; recomputes NAM0; adds the Deleted
  header flag to records carrying DELE). Every category was verified
  harmless with tes3cmd diff. After one pass the output is a fixed point.
- Record order is preserved by numbered files; Cell+PathGrid and
  Dialogue+DialogueInfo stay grouped because the engine needs them adjacent.
- Not aligned by id, so not covered by the glossary tools: Cell names (the
  Spanish plugins delete the English cell and add a renamed one) and
  Dialogue topic names (the topic name is the id).

## Findings

### The upstream's own conventions

- Spain Spanish throughout: 421 vosotros/vuestro, 438 -áis/-éis forms, 343
  coger forms, 70 "Vale". Decision: keep it.
- Player is addressed with tú (766) not usted (6).
- Multiword names are Title Case: 5355 of 5670 (94%). Standard Spanish and
  Bethesda's official localizations use sentence case ("Espada de hierro").
  Open decision, see below.
- Demonyms are capitalized in prose as well as names: Dwemer 643 vs 7
  lowercase, Imperial 1522 vs 29, Dunmer 1027 vs 3. Standard Spanish
  lowercases them. Open decision.
- About a third of names (4174 of 11075) are identical in both languages;
  these are proper names left as is on purpose.
- 24 dialogue/book fields are byte-identical to English; most are cipher
  books and developer markers. About 6 are real untranslated lines
  (ids 2039573792836428252, 2995477702150928555, 31000343144618781,
  3248520215213614558, 33331678365682641, 801518214237073056).

### Inconsistencies found (glossary candidates)

98 English names have more than one Spanish rendering. Biggest:

- Chest: Cofre 69 / Baúl 68 / Arcón 67, a three-way tie. The glossary
  currently picks Cofre; this one choice drives 239 lint rows.
- Wooden Chest has five renderings; Small Chest, Large Chest, Ancient Chest
  follow the same split.
- Cup: Taza/Copa/Vaso. Pitcher: Jarro/Cántaro/Jarra. Basket:
  Cesto/Cesta/Canasta.
- Common (clothing): Normal vs Común. Lantern: Farol vs Linterna.
- Informant (journal titles): Informante 22 vs Informador 7.

### Outright errors (14, details with record ids in the glossary report)

Examples: "Cofre de cajone", "Caliz" (accent), "Heroina Muerta" (accent, 3
NPCs), "Saber Rojo Majistral", Dark Brotherhood rank "Assassin" left in
English, "Anillo del Warlock" half translated. Two mistranslations outside
the candidate list: Robe of Burdens as a ring, Storm Helm as a shield.

Not errors: "Expensive Shirt" -> "Falda Cara" and five similar cases are
English-side bugs in the vanilla masters (the record is a skirt). They are
recorded as accepted variants in the glossary.

### Lint baseline

`just lint` reports 605 divergences against the current glossary: 419 in
name fields (mechanically renameable), 186 in prose (books and dialogue
calling artifacts by non-canonical names). Estimated 12-15% false positives
from generic uses of common words (chest as body part, "associate with").

### Sentence-case pass sizing

- 2260 distinct capitalized non-initial words in names. Classified using the
  dialogue corpus (a word never lowercase in 28919 prose lines is almost
  always a proper noun) plus hand override lists.
- 704 proper nouns must stay capitalized; 470 of them occur once, so that
  tail cannot be validated from frequency alone.
- 33 demonyms/material adjectives (Dwemer, Daédrico, Imperial, Nórdico...).
- 47 ambiguous words, appearing in 196 rows: a one-sitting manual review.
- 4812 name rows (68%) would change.
- Risks: phrases that are proper as a whole but common word by word
  ("Sexta Casa"), so the pass needs a phrase exception list; hyphenated
  Nord epithets ("Corazón-de-Piedra") must tokenize on whitespace; 32 roman
  numeral tokens.
- Recommendation in the report: do the common-word pass and hold the
  demonym pass as a separate whole-corpus decision (names + dialogue).

## Open decisions

1. Title Case vs sentence case for names. If sentence case: one scripted
   pass, one commit, needs the proper-noun table and a phrase exception list
   from the case inventory.
2. Demonym capitalization, across names and dialogue together.
3. The 13 glossary judgment calls, Chest first (largest blast radius).
4. Whether `just lint` should stay report-only or gain a `--fix` for name
   fields.

## Suggested next steps

Superseded by `ROADMAP.md`, which orders the work as passes. Kept for the
reasoning.

1. Read the glossary report's judgment-call list and settle Chest.
2. Decide items 1 and 2 above; update GUIDELINES.md to state the decision
   rather than describe the upstream.
3. Fix the 14 errors and the ~6 untranslated lines (small, uncontroversial,
   good first real commits).
4. Then a rename pass over the 419 name-field lint rows.
