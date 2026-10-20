# TODO

Tooling to build for later layers such as Tamriel Rebuilt, in order. Each open item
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

Owner and other blocked items live in STATUS.md#open-owner-calls.

Not planned: an Obsidian-style wiki (the knowledge is structured and
should be queryable by scripts; generate a browsable view from the store
if wanted), and merging the ESP sources into one layout.
