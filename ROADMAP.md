# Roadmap

Work is organized as passes. Each pass has its own tooling and a "done"
test, and is finished before the next starts so that later passes build on
settled text. The in-game loop (see a bad line, `just find`, edit, `just
build`) runs alongside every pass; fixes found that way go wherever they
belong.

Background and findings: `scratch/20260903-project-status.md`.

## 1. Correctness: spelling and accents

Mechanical, no style judgment. Shrinks noise for every later pass.

- [ ] `just spell`: hunspell es_ES over every text field in `src/`, with an
      allowlist built from names and ids (Dwemer, Vivec, Balmora, ...)
- [ ] Triage the report: real typos and missing accents vs allowlist gaps
- [ ] Fix the known ones: "Caliz", "Heroina Muerta" (3 NPCs), "Saber Rojo
      Majistral", "Cofre de cajone"
- [ ] Fix the rest; commit in batches by plugin
- [ ] Done: `just spell` reports zero unallowed words

## 2. Correctness: translation errors

Every fix defensible by pointing at the English.

- [ ] Fix the 14 errors in `scratch/20260903-glossary-report.md`
      (untranslated "Assassin" rank, "Anillo del Warlock", Robe of Burdens
      as a ring, Storm Helm as a shield, ...)
- [ ] Translate the ~6 untranslated dialogue lines listed in the status doc
- [ ] `just align` type check: English keyword implies an item kind
      ("Ring", "Helm", "Robe", "Shield") but the Spanish names another
- [ ] Grammar and agreement pass on names: gender/number mismatches
      between adjective and noun
- [ ] Done: type check reports zero mismatches

## 3. Term consistency for names

Settle terms before prose passes so prose is written against them.

- [ ] Decide Chest: Cofre / Baúl / Arcón (drives 239 lint rows)
- [ ] Decide the other 12 judgment calls in the glossary report
- [ ] Rename pass over the name-field lint rows (419); consider
      `glossary.py fix` for name fields
- [ ] Extend `glossary.tsv` from the remaining candidates list
- [ ] Done: `just lint` reports zero name-field divergences; prose
      divergences carried into pass 4

## 4. Naturalness in prose

Dialogue and books. Subjective; work by quest or topic in reviewed batches.

- [ ] Choose a batching unit (journal quest, dialogue topic, or book) and a
      review workflow (subagent proposes, human approves)
- [ ] Inventory of calques and English word order: literal idioms,
      progressive tenses, over-frequent "Vale", English punctuation
- [ ] Fix the 186 prose glossary divergences
- [ ] Main quest dialogue (Morrowind)
- [ ] Faction and side quest dialogue (Morrowind)
- [ ] Tribunal dialogue
- [ ] Bloodmoon dialogue
- [ ] Books
- [ ] Done: every batch reviewed once

## 5. Flavor and whimsy

Names where 1:1 is flat and a bolder rendering fits the world.

- [ ] Artifact and unique item names
- [ ] Creature names
- [ ] NPC epithets and titles
- [ ] Spell names
- [ ] Book titles
- [ ] Each change recorded in `glossary.tsv`; `just lint` clean after

## 6. Deferred convention changes

Each is one scripted pass and one commit. Held so hand work in passes 1-5
is not rebased on top of a mass diff. Sizing in
`scratch/20260903-case-inventory.md`.

- [ ] Decide Title Case vs sentence case for names
- [ ] If sentence case: build proper-noun table and phrase exception list,
      run the pass, update GUIDELINES.md
- [ ] Decide demonym capitalization across names and dialogue
- [ ] If lowercase: run the pass, update GUIDELINES.md
