# Roadmap

Work is organized as passes. Each pass has its own tooling and a "done"
test and is finished before the next starts, so later passes build on
settled text. The in-game loop (see a bad line, `just find`, edit, `just
build`) runs alongside every pass; its fixes go wherever they belong.
Passes 1 to 7 are closed; pass 8 is open. Background:
`docs/evidence/191/20260903-project-status.md`; details of each item are in
its entry and in git history.

## 1. Correctness: spelling and accents

Mechanical, no style judgment.

- [x] `just spell` with an allowlist seeded from the English masters; the
      report triaged and fixed with `just replace`, skipping `spell-nofix.txt`
- [x] Topic ids and cells carrying a misspelling renamed; "yurt" is
      "yurta". `tools/edit/rename_topic.py` renames a topic; a cell's
      name is now a row of `layers/core/tables/cell-names.tsv`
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
      judgment calls (DEC-0016, DEC-0015); names fixed with `just lint-fix`
      and by hand; Verminous Fabricant (term verminous-fabricant.legacy)
- [x] Done: `just lint` reports zero name-field divergences; the prose
      divergences carried into pass 6

## 4. Sentence case for names

One scripted pass, run before the prose passes so dialogue and books are
written against final casing.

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
      `translate-batches.js` with
      `docs/briefs/20260904-prose-brief.md`
- [x] Groundwork: demonym topic ids, DialogueInfo identity (type, id, topic)
      (DEC-0045), demonstrative accents, leísmo (DEC-0047), rank
      words (DEC-0046), book headings (DEC-0044), calques
      (DEC-0049), prose term divergences (DEC-0214), Bloodmoon
      journal titles
- [x] Morrowind main quest, faction and side quests, generic topics
      (DEC-0051, DEC-0052, DEC-0053, DEC-0054, DEC-0055, DEC-0056, DEC-0058, DEC-0059, DEC-0060, DEC-0062, DEC-0063, DEC-0064, DEC-0065, DEC-0066, DEC-0067, DEC-0068, DEC-0071, DEC-0072, DEC-0073, DEC-0074)
- [x] Tribunal (DEC-0075, DEC-0076, DEC-0077, DEC-0078) and Bloodmoon (DEC-0086,
      DEC-0109, DEC-0128, DEC-0129, DEC-0133,
      DEC-0135 for the opening; git holds the run entries)
- [x] Books: runs B01-B25, every required book reviewed once (DEC-0274, DEC-0277, DEC-0283, DEC-0290, DEC-0291, DEC-0293, DEC-0294, DEC-0295, DEC-0296, DEC-0297, DEC-0298, DEC-0299, DEC-0300, DEC-0302, DEC-0303, DEC-0304, DEC-0307, DEC-0309)
- [x] Protected books, by hand (DEC-0003; run P01, DEC-0313)
- [x] Every non-voiced batch reviewed once (DEC-0003)
- [x] Voiced lines, reviewed before the rest of the banks are voiced
      (DEC-0544, `docs/briefs/20261028-voice-prose-brief.md`; RUN-A421,
      RUN-A422)
- [x] Done: every voiced line reviewed once

## 7. Flavor and whimsy

Names where 1:1 is flat and a bolder rendering fits the world.

- [x] Artifact and unique item names (DEC-0156), creatures (154), NPC
      epithets and titles (155), spells (152, 153), book titles (157)
- [x] The other 15 volumes of the 36 Lessons raised to the sermon register
      (DEC-0158)
- [x] Each change recorded in `layers/core/terms/`; `just lint` clean
      (DEC-0159)

## 8. Vanilla engine

Every shipped plugin loads in the Construction Set and plays in the
vanilla engine, with OpenMW unchanged. The slices and their evidence live
in `docs/research/1-vanilla-engine/roadmap.md`; `docs/VANILLA.md` lists
each change against OpenMW and how to reverse it. Parked by the owner
on 2026-10-30 until the OpenMW translation has players (STATUS.md).

- [x] Plugin headers and script lines (research/1 roadmap A; TOOL-0559,
      TOOL-0560)
- [x] The Spanish plugins flagged as master files (research/1/D6;
      TOOL-0561)
- [x] Every dialogue link names an info (research/1/D7; TOOL-0562)
- [x] A vanilla bitmap font with ¿ ¡ Ñ (research/1/D8; TOOL-0563)
- [ ] Compiled script bytes (research/1 roadmap B)
- [ ] Names within 31 bytes (research/1 roadmap C)
- [ ] Dialogue links and the vanilla install
- [ ] Done: each shipped plugin loads in the Construction Set with no
      master, script or reference warning the plugin causes

## Deferred

Deferred and blocked work lives in STATUS.md#open-owner-calls.
