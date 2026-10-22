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
      reason each (DEC-0012)
- [x] `just typecheck` and the grammar and agreement pass on names
- [x] Done: `just typecheck` reports zero mismatches

## 3. Term consistency for names

Settle terms before prose passes so prose is written against them.

- [x] Chest, Greaves, Helm, Bracer, Gauntlet, Belt, Sanguine and the other
      judgment calls (DEC-0016, DEC-0017, DEC-0018, DEC-0019, DEC-0020, DEC-0021, DEC-0050); names fixed with `just lint-fix`
      and by hand; Verminous Fabricant (DEC-0043)
- [x] Done: `just lint` reports zero name-field divergences; the prose
      divergences carried into pass 6

## 4. Sentence case for names

One scripted pass, run before the prose passes so dialogue and books are
written against final casing (DEC-0002 is superseded).

- [x] The proper-noun table and phrase exceptions
      (`layers/core/tables/proper-nouns.tsv`, `case-exceptions.tsv`); every
      name converted to sentence case; demonyms lower case (DEC-0026, DEC-0030)
- [x] Done: `just lint` and `just typecheck` clean; no Title Case name left
      outside the proper-noun table

## 5. Variety: neutral Latin American Spanish

The upstream is castellano; the target is neutral Latin American Spanish
with Mexican tie-break (DEC-0039). Done before prose because
naturalness is judged against the target variety.

- [x] `just variety`, the register keep list `variety-keep.txt` and the
      lexicon `variety-lexicon.tsv` (DEC-0039)
- [x] Pilot: Sonnet writes, Opus verifies (DEC-0040); dialogue, script
      literals, settings and names in reviewed batches (DEC-0041); books
      (DEC-0042)
- [x] Done: `just variety` reports 0 hits outside `variety-keep.txt`;
      spell, lint name rows and typecheck 0; `just build` clean

## 6. Naturalness in prose

Dialogue and books. Subjective; work by quest or topic in reviewed batches.

- [x] Batching unit and workflow: quest, topic and book units
      (DEC-0048), `translate-batches.js` with
      `docs/briefs/20260904-prose-brief.md`
- [x] Groundwork: demonym topic ids, DialogueInfo identity (type, id, topic)
      (DEC-0045), demonstrative accents, leísmo (DEC-0047), rank
      words (DEC-0046), book headings (DEC-0044), calques
      (DEC-0049), prose term divergences (DEC-0050), Bloodmoon
      journal titles (DEC-0081)
- [x] Morrowind main quest, faction and side quests, generic topics
      (DEC-0051, DEC-0052, DEC-0053, DEC-0054, DEC-0055, DEC-0056, DEC-0057, DEC-0058, DEC-0059, DEC-0060, DEC-0061, DEC-0062, DEC-0063, DEC-0064, DEC-0065, DEC-0066, DEC-0067, DEC-0068, DEC-0069, DEC-0070, DEC-0071, DEC-0072, DEC-0073, DEC-0074)
- [x] Tribunal (DEC-0075, DEC-0076, DEC-0077, DEC-0078, DEC-0082, DEC-0083, DEC-0084) and Bloodmoon (DEC-0086, DEC-0090,
      DEC-0091, DEC-0093, DEC-0095, DEC-0097, DEC-0099, DEC-0103, DEC-0104, DEC-0105, DEC-0107, DEC-0108, DEC-0109, DEC-0117, DEC-0122, DEC-0124, DEC-0125, DEC-0126, DEC-0127, DEC-0128, DEC-0129, DEC-0131, DEC-0132, DEC-0133,
      DEC-0136 for the run entries, DEC-0135 for the opening)
- [x] Books: runs B01-B25, every required book reviewed once (DEC-0273, DEC-0274, DEC-0277, DEC-0279, DEC-0280, DEC-0282, DEC-0283, DEC-0285, DEC-0286, DEC-0287, DEC-0288, DEC-0289, DEC-0290, DEC-0291, DEC-0292, DEC-0293, DEC-0294, DEC-0295, DEC-0296, DEC-0297, DEC-0298, DEC-0299, DEC-0300, DEC-0302, DEC-0303, DEC-0304, DEC-0305, DEC-0306, DEC-0307, DEC-0308, DEC-0309)
- [x] Protected books, by hand (DEC-0312; run P01, DEC-0313)
- [x] Done: every required batch reviewed once; the optional voice units
      stay a backlog outside the done test (DEC-0311, DEC-0312)

## 7. Flavor and whimsy

Names where 1:1 is flat and a bolder rendering fits the world.

- [x] Artifact and unique item names (DEC-0156), creatures (154), NPC
      epithets and titles (155), spells (152, 153), book titles (157)
- [x] The other 15 volumes of the 36 Lessons raised to the sermon register
      (DEC-0158)
- [x] Each change recorded in `layers/core/terms/`; `just lint` clean
      (DEC-0159)

## Deferred

Deferred and blocked work lives in STATUS.md#open-owner-calls.
