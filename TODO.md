# TODO

Infrastructure to build before Tamriel Rebuilt, in the order it should be
done. Each item names the pain point it removes. Written after pass 6 run 27.

- [x] **Structured term store with scopes.** One record per term: English key,
      Spanish form, inflections, match rule, rationale, rejected alternatives,
      scope (core Morrowind or a mod layer), link to the decision. Removes the
      former TSV authorities and the guesswork about which layer owns a term.
      Status: done -- `layers/core/terms/` with `just term` lookup, `layers/core/terms/decisions.md` as
      the generated index and `layers/core/terms/legacy/migration-report.md` (DECISIONS 80).
- [x] **Explicit matching rules in the glossary checker.** Per term: whole
      word, case sensitivity, plurals via the inflection list, and an optional
      context regex for "this English sense only". Removes the remaining sense
      ambiguity and most record exceptions.
      Status: done -- whole-word, case/accent folding and escaped-whitespace
      normalization as before; a term's `matching.excluded_english`
      (case-sensitive regexes for the senses it does not cover) and
      `matching.names_only` replace 170 of the 285 record exceptions, with
      the same stale policy (TOOLING 328). Plurals stay explicit in
      `forward_english_forms`: inflections do not add matching (entry 80).
- [x] **One-command run loop.** A script that owns extract, workflow launch,
      dispute extraction from `journal.jsonl`, apply with a per-file force
      list, sweeps, checks, spell-allow prompts and the STATUS run-log row.
      Removes the hand-copied Python snippets and the "(next commit fills)"
      dance, whose per-run overhead multiplies with TR's dialogue volume.
      Status: done as a thin loop over the existing pieces --
      `tools/runs/run_loop.py` (`just run`), TOOLING 345. `prepare`
      extracts and writes the workflow args; the session launches the
      workflow; `finish` collects disputes from the journals, dry-runs,
      spellchecks (spell-allow candidates), drafts the run-log row, and
      with `--apply` applies (per-file `--force`) and runs the checks.
      Not owned: the workflow launch (the session's Workflow tool) and the
      sweeps (judgment, different every run).
- [ ] **Topic graph enforced by the batch checker.** Ids, the speakers who
      answer each topic, prefix relations, deleted topics. Turns the speaker
      test (DECISIONS 67, 76), the prefix-id rule (DECISIONS 75) and dead-topic
      links into hard failures with a reason. Needed before TR, whose topics
      overlap Morrowind's ids; it can wait until TR's topic list is in hand.
      Status: partly. For a spoken line, `batch-apply` refuses a batch whose
      links disagree with `layers/core/links.tsv`, judged with the engine model
      `linkmap check` uses (TOOLING 325). What TR needs beyond that is not
      assessed. The earlier advisory diagnostic (`just missing-topic-links`,
      TOOLING 113 to 124) was removed.
- [x] **Bundle `just ctx` output into each batch file.** Writers and verifiers
      get the English, speaker, filters, quest journal, neighbours,
      identical-English twins and the ids to keep verbatim without running
      anything; the same format serves any mod. Removes the separate context
      lookup each writer and verifier has to make by hand.
      Status: done (STATUS A174, TOOLING 327): each DialogueInfo
      item carries `context`, the journals sit once in
      `<batch>.journals.json`, and books need none.

## Owner

- [ ] **Female-form smoke test** (player-sex split, DECISIONS 243, ROADMAP
      Deferred). Only the owner can run it, in game. Follow
      `docs/evidence/243/20261016-smoke/STEPS.md`: a throwaway test plugin gives
      Ra'Virr in Balmora one greeting for a female player. Its three links
      show whether OpenMW reads `Espanol - Morrowind.top` and maps
      `@forastera#` to the topic `forastero`, and an accented row too.
      Nothing in `layers/core/plugins/` or the build changes. The result unblocks the
      design's four questions (`docs/plans/20261015-player-sex-split-design.md`,
      listed in STATUS.md#open-owner-calls).
- [ ] **Licence and redistribution note.** Settle a licence and write a
      redistribution note before any public release; 0.0.1 is private, for
      testers. It must cover the upstream Spanish plugins that `layers/core/plugins/`
      derives from (retired from the tree, DECISIONS 348(5)), the upstream art in `layers/core/assets/Bookart`
      and `layers/core/assets/Textures`, the ElevenLabs clips in `layers/core/assets/Sound/Vo` (some
      with voices cloned from the English lines), and the Bethesda record
      data the plugins carry.

Not planned: an Obsidian-style wiki (the knowledge is structured and should
be queryable by scripts; generate a browsable view from the store if wanted),
and merging the ESP sources into one layout.
