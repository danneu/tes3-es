# Roadmap

Work is organized as passes. Each pass has its own tooling and a "done"
test and is finished before the next starts, so later passes build on
settled text. The in-game loop (see a bad line, `just find`, edit, `just
build`) runs alongside every pass; its fixes go wherever they belong.
Every numbered pass is closed. Background:
`docs/evidence/191/20260903-project-status.md`; details of each item are in
its entry and in git history.

## 1. Correctness: spelling and accents

Mechanical, no style judgment.

- [x] `just spell` with an allowlist seeded from the English masters; the
      report triaged and fixed with `just replace`, skipping `spell-nofix.txt`
- [x] Topic ids and cells carrying a misspelling renamed with
      `rename_topic.py` and `rename_cell.py`; "yurt" is "yurta"
- [x] Done: `just spell` reports zero unallowed words

## 2. Correctness: translation errors

Every fix defensible by pointing at the English.

- [x] The glossary-report errors, the untranslated dialogue and the 389
      English words of `spell-allow.txt`'s untranslated section, by record
      family; deliberately English words moved to permanent sections with a
      reason each (DECISIONS 12)
- [x] `just typecheck` and the grammar and agreement pass on names
- [x] Done: `just typecheck` reports zero mismatches

## 3. Term consistency for names

Settle terms before prose passes so prose is written against them.

- [x] Chest, Greaves, Helm, Bracer, Gauntlet, Belt, Sanguine and the other
      judgment calls (DECISIONS 16-21, 50); names fixed with `just lint-fix`
      and by hand; Verminous Fabricant (DECISIONS 43)
- [x] Done: `just lint` reports zero name-field divergences; the prose
      divergences carried into pass 6

## 4. Sentence case for names

One scripted pass, run before the prose passes so dialogue and books are
written against final casing (DECISIONS 2 is superseded).

- [x] The proper-noun table and phrase exceptions
      (`layers/core/tables/proper-nouns.tsv`, `case-exceptions.tsv`); every
      name converted to sentence case; demonyms lower case (DECISIONS 26, 30)
- [x] Done: `just lint` and `just typecheck` clean; no Title Case name left
      outside the proper-noun table

## 5. Variety: neutral Latin American Spanish

The upstream is castellano; the target is neutral Latin American Spanish
with Mexican tie-break (DECISIONS 39). Done before prose because
naturalness is judged against the target variety.

- [x] `just variety`, the register keep list `variety-keep.txt` and the
      lexicon `variety-lexicon.tsv` (DECISIONS 39)
- [x] Pilot: Sonnet writes, Opus verifies (DECISIONS 40); dialogue, script
      literals, settings and names in reviewed batches (DECISIONS 41); books
      (DECISIONS 42)
- [x] Done: `just variety` reports 0 hits outside `variety-keep.txt`;
      spell, lint name rows and typecheck 0; `just build` clean

## 6. Naturalness in prose

Dialogue and books. Subjective; work by quest or topic in reviewed batches.

- [x] Batching unit and workflow: quest, topic and book units
      (DECISIONS 48), `translate-batches.js` with
      `docs/briefs/20260904-prose-brief.md`
- [x] Groundwork: demonym topic ids, DialogueInfo identity (type, id, topic)
      (DECISIONS 45), demonstrative accents, leísmo (DECISIONS 47), rank
      words (DECISIONS 46), book headings (DECISIONS 44), calques
      (DECISIONS 49), prose term divergences (DECISIONS 50), Bloodmoon
      journal titles (DECISIONS 81)
- [x] Morrowind main quest, faction and side quests, generic topics
      (DECISIONS 51-74)
- [x] Tribunal (DECISIONS 75-78, 82-84) and Bloodmoon (DECISIONS 86, 90,
      91, 93, 95, 97, 99, 103-105, 107-109, 117, 122, 124-129, 131-133,
      136 for the run entries, 135 for the opening)
- [x] Books: runs B01-B25, every required book reviewed once (DECISIONS
      273, 274, 277, 279, 280, 282, 283, 285-300, 302-309)
- [x] Protected books, by hand (DECISIONS 312; run P01, DECISIONS 313)
- [x] Done: every required batch reviewed once; the optional voice units
      stay a backlog outside the done test (DECISIONS 311, 312)

## 7. Flavor and whimsy

Names where 1:1 is flat and a bolder rendering fits the world.

- [x] Artifact and unique item names (DECISIONS 156), creatures (154), NPC
      epithets and titles (155), spells (152, 153), book titles (157)
- [x] The other 15 volumes of the 36 Lessons raised to the sermon register
      (DECISIONS 158)
- [x] Each change recorded in `layers/core/terms/`; `just lint` clean
      (DECISIONS 159)

## Deferred

- [ ] Split lines that gender the player by player sex (DECISIONS 243): a
      female DialogueInfo with the PcSex filter right before each masculine
      line, a pair list, and a lint so one half of a pair cannot change
      without the other. First solve the lost topic link: the feminine word
      often no longer contains the topic id ("forastera" vs the topic
      "forastero"). Journals, script MessageBoxes and game settings cannot
      be split and need another answer. The female version says
      "señora"/"hermana" where the English says "sir"/"brother" to either
      sex. Research: `docs/evidence/243/20260923-t58-gender-research.md`.
      Design: `docs/plans/20261015-player-sex-split-design.md`, waiting on
      the owner's in-game smoke test (TODO.md "Owner").
- [ ] After 0.0.1, replace the upstream art in `layers/core/assets/`
      (`Bookart/` maps, `Textures/` menu and journal buttons) with the
      project's own (DECISIONS 348(6)).
