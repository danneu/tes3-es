# TODO

Infrastructure to build before Tamriel Rebuilt, in the order it should be
done. Each item names the pain point it removes. Written after pass 6 run 27.

- [x] **Structured term store with scopes.** One record per term: English key,
      Spanish form, inflections, match rule, rationale, rejected alternatives,
      scope (core Morrowind or a mod layer), link to the decision. Removes the
      former TSV authorities and the guesswork about which layer owns a term.
      Status: done -- `terms/` with `just term` lookup, `terms/decisions.md` as
      the generated index and `terms/migration-report.md` (DECISIONS 80).
- [ ] **Explicit matching rules in the glossary checker.** Per term: whole
      word, case sensitivity, plurals via the inflection list, and an optional
      context regex for "this English sense only". Removes the remaining sense
      ambiguity and most record exceptions.
      Status: whole-word, case/accent folding and escaped-whitespace
      normalization are implemented and tested; `legacy-v1` enforces only a
      term's listed forms, and contextual qualification is not implemented.
- [ ] **One-command run loop.** A script that owns extract, workflow launch,
      dispute extraction from `journal.jsonl`, apply with a per-file force
      list, sweeps, checks, spell-allow prompts and the STATUS run-log row.
      Removes the hand-copied Python snippets and the "(next commit fills)"
      dance, whose per-run overhead multiplies with TR's dialogue volume.
      Status: the run-state layer exists (preparation, registration, handoffs,
      checks, reviewed application, completion, ledger, progress); launch and
      the bookkeeping around it are still manual, and the batch workflow loop
      described in STATUS.md is the one in use. TOOLING.md has the manual.
- [ ] **Topic graph enforced by the batch checker.** Ids, the speakers who
      answer each topic, prefix relations, deleted topics. Turns the speaker
      test (DECISIONS 67, 76), the prefix-id rule (DECISIONS 75) and dead-topic
      links into hard failures with a reason. Needed before TR, whose topics
      overlap Morrowind's ids; it can wait until TR's topic list is in hand.
      Status: `just missing-topic-links` exists as a read-only advisory
      diagnostic (DECISIONS 113 to 124); nothing is enforced.
- [ ] **Bundle `just ctx` output into each batch file.** Writers and verifiers
      get the English, speaker, filters, quest journal, neighbours,
      identical-English twins and the ids to keep verbatim without running
      anything; the same format serves any mod. Removes the separate context
      lookup each writer and verifier has to make by hand.
      Status: not started.

Not planned: an Obsidian-style wiki (the knowledge is structured and should
be queryable by scripts; generate a browsable view from the store if wanted),
and merging the ESP sources into one layout before the term store exists.
