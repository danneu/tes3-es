# TODO

Infrastructure to build before Tamriel Rebuilt, in order. Each open item
names the pain point it removes.

- [x] **Structured term store with scopes.** Done: `layers/core/terms/`,
      `just term` (TOOLING 80).
- [x] **Explicit matching rules in the glossary checker.** Done: a term's
      `matching.excluded_english` and `matching.names_only` (TOOLING 328).
- [x] **One-command run loop.** Done as a thin loop over the existing
      pieces: `just run` (TOOLING 345). It does not own the workflow launch
      (the session's Workflow tool) or the sweeps (judgment, different every
      run).
- [ ] **Topic graph enforced by the batch checker.** Ids, the speakers who
      answer each topic, prefix relations, deleted topics. Turns the speaker
      test (DECISIONS 67, 76), the prefix-id rule (DECISIONS 75) and
      dead-topic links into hard failures with a reason. Needed before TR,
      whose topics overlap Morrowind's ids; it can wait until TR's topic
      list is in hand. Status: partly. For a spoken line, `batch-apply`
      refuses a batch whose links disagree with `layers/core/links.tsv`,
      judged by the engine model `linkmap check` uses (TOOLING 325). What TR
      needs beyond that is not assessed.
- [x] **Bundle `just ctx` output into each batch file.** Done: each
      DialogueInfo item carries `context`, and the journals sit once in
      `<batch>.journals.json` (TOOLING 327).

## Owner

- [ ] **Female-form smoke test** (player-sex split, DECISIONS 243, ROADMAP
      Deferred). Only the owner can run it, in game: follow
      `docs/evidence/243/20261016-smoke/STEPS.md`. A throwaway test plugin
      gives Ra'Virr in Balmora one greeting for a female player. Its three
      links show whether OpenMW reads `Espanol - Morrowind.top`, maps
      `@forastera#` to the topic `forastero`, and handles an accented row.
      Nothing in `layers/core/plugins/` or the build changes. The result
      unblocks the design's four questions
      (`docs/plans/20261015-player-sex-split-design.md`, listed in
      STATUS.md#open-owner-calls).
- [ ] **Licence and redistribution note.** Settle a licence and write a
      redistribution note before any public release; 0.0.1 is private, for
      testers. It must cover the upstream Spanish plugins that
      `layers/core/plugins/` derives from (DECISIONS 348(5)), the upstream
      art in `layers/core/assets/Bookart` and `layers/core/assets/Textures`,
      the ElevenLabs clips in `layers/core/assets/Sound/Vo` (some with
      voices cloned from the English lines), and the Bethesda record data
      the plugins carry.

Not planned: an Obsidian-style wiki (the knowledge is structured and
should be queryable by scripts; generate a browsable view from the store
if wanted), and merging the ESP sources into one layout.
