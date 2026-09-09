# TODO

Infrastructure to build before Tamriel Rebuilt, in the order it should be
done. Each item names the pain point it removes. Written after pass 6 run 27.

- [x] **Structured term store with scopes.** One record per term: English
      key, Spanish form, inflections, match rule, rationale, rejected
      alternatives, scope (core Morrowind or a mod layer), link to the
      decision. Mod layers may only add or override with a recorded reason;
      lint runs against the merged view. Replaces the former TSV authorities
      with `terms/` and `just term` lookup. DECISIONS.md stays append-only
      history; `terms/decisions.md` is the generated term-to-decision index.
      Migration and limitations are recorded in `terms/migration-report.md`
      (DECISIONS 80).
- [ ] **Explicit matching rules in the glossary checker.** Per term: whole
      word, case sensitivity, plurals via the inflection list, and an
      optional context regex for "this English sense only". Removes remaining
      sense ambiguity and most record exceptions. Whole-word, case/accent
      folding and escaped-whitespace normalization are already implemented
      and tested: Construct does not match constructed. Current `legacy-v1`
      enforces only its listed forms; contextual qualifications and linguistic
      inflections alone are not selectors or match expansion.
- [ ] **One-command run loop.** A script that owns extract, workflow launch,
      dispute extraction from `journal.jsonl`, apply with a per-file force
      list, sweeps, checks, spell-allow prompts and the STATUS run-log row.
      Removes the hand-copied Python snippets and the "(next commit fills)"
      dance; the per-run overhead multiplies with TR's dialogue volume.
      Run state belongs to the project, with Claude Workflow and direct agent
      work supplying evidence through the same format. Preparation, Claude
      collection, and shared review registration/reporting are implemented;
      `run-state record` now registers ordinary direct results without handwritten
      specs, retaining explicit verifier parents and the same validator;
      reliable checks are implemented as `just run-checks`; launch,
      automatic bookkeeping and special application operations remain. `just
      apply-reviewed` preflights and applies reviewed dialogue/book text
      with exact link decisions and resumable, source-bound receipts.
      Live trial run 32 completed one Bloodmoon chunk through preparation,
      direct writing/review, reviewed application, checks and completion
      reporting without manual application exceptions.
      Run 33 also completed an exact-link amendment and a separately reviewed
      invitation twin in the same application. `prepare-run --companions FILE`
      now extracts explicit related targets with reasons into a fresh run,
      deduplicates them and preserves frozen-unit credit (DECISIONS 92).
      Run 34 used it for four companions through verified application and
      completion, with 27 accepted targets and one frozen unit credited.
      Run 36 used direct result registration for two writer/verifier pairs,
      including a companion and four corrections. `run-state amend-links` now
      records exact link decisions for unchanged reviewed dialogue without a
      spec wrapper, retaining explicit authority and exact dropped-link checks
      (DECISIONS 98). Text amendments and advanced operations still use specs.
      Run 37 used the helper for two independently researched accidental links
      through reviewed application. Its preparation overlap exposed a partial
      alignment-table read. Atomic publication, snapshot-bound candidates and
      content-bound twin caches now address that failure (DECISIONS 100).
      `run-state next` provides read-only work recommendations with exact
      writer parents, unresolved targets and stale/conflict handling (DECISIONS
      101). `run-state task --chunk PATH` now generates explicit writer/verifier
      handoffs with bound inputs and full-context instructions (DECISIONS 102).
      Agent dispatch and reservation remain with the orchestrator.
      Run 38 used generated handoffs through actual writing, independent review
      and application: 22 targets, three verifier corrections, no disputes or
      application exceptions (DECISIONS 103).
      Run 39 combined generated handoffs with fresh companion preparation and
      an exact-link amendment: 15 reviewed targets and one restored missing
      ancestry link (DECISIONS 104).
      Run 40 completed the same path for 22 Castle Karstaag targets, including
      an alternate-branch prophecy twin and one exact Security-skill exception,
      plus a valid redecorar spelling allowance (DECISIONS 105). Catching that
      dictionary gap after application required exact restoration and a fresh
      application receipt with the new rule. `just spell-batch` now checks
      proposed text before registration/preflight, keeping allowances explicit
      and final whole-corpus checks mandatory (DECISIONS 106).
      Run 41 caught and explicitly reviewed lamebotas before its first
      application, exercising this diagnostic without source restoration
      or replacement receipts (DECISIONS 107).
      Run 42 completed ten reviews with five changes, using the same handoffs,
      early spelling diagnostics and exact-link amendment without another
      infrastructure workaround (DECISIONS 108).
      Run 43 used fresh companion preparation for nine shared armor responses:
      35 accepted targets, no application exceptions or spelling allowances
      (DECISIONS 109).
      Application status now owns the explicit applied-source transition;
      original review status retains its preparation basis. `just complete-run`
      joins application and validation evidence into a read-only summary and
      STATUS row draft. New preparations now bind exact frozen-unit membership
      through review and application, allowing completion to report unit IDs
      and fill the count without crediting companions (DECISIONS 110). Older
      runs explicitly lack this coverage. `completion-ledger record` now saves
      fresh validated completions as immutable historical records; `status`
      counts overlapping units once per frozen-plan hash (DECISIONS 111).
      `progress-report --write` now projects baseline plus ledger credit into
      the marked STATUS queue/run-log section and resolves exact record commits
      from Git (DECISIONS 112). Existing manual history remains intact; refresh
      after recording or committing a run. Agent launch integration and special
      application operations remain; no further translation trial is needed
      just to exercise bookkeeping. Run44 now uses bound coverage, the first
      durable completion record and generated progress on a real translation
      run: 26 accepted targets and one newly credited unit (DECISIONS 117).
- [ ] **Topic graph enforced by the batch checker.** Ids, the speakers who
      answer each topic, prefix relations, deleted topics. Turns the speaker
      test (DECISIONS 67, 76), the prefix-id rule (DECISIONS 75) and
      dead-topic links into hard failures with a reason. Needed before TR,
      whose topics overlap Morrowind's ids. Run 39 found a concrete existing
      gap: the guard preserves existing matches but does not detect a link
      already absent from Spanish. Verification restored ancestros elfos
      from English Elven Ancestry (DECISIONS 104). Can wait until TR's topic
      list is in hand. A read-only first increment is now available as
      `just missing-topic-links` (DECISIONS 113). Run 39's missing ancestry link
      is detected; two additional candidates expose the approximate speaker
      test. Known NPC race/class/faction now resolve conservatively across source
      copies, removing both false positives while retaining the real defect
      (DECISIONS 114). The 123-target review found nine creature-speaker false
      positives and one runtime-dependent candidate (DECISIONS 115). Conservative
      actor-kind recognition and explicit creature speaker IDs are
      now implemented (DECISIONS 116), with NPC-only filters ignored for known
      creatures. Keep runtime eligibility advisory; review practical use before
      expanding the evaluator.
      Run44 used the diagnostic during fresh independent review. Zero candidates
      coexisted with 72 unmapped topics, including nieve; manual context settled
      the exact species-wording exception (DECISIONS 117). Investigate this
      pairing gap before relying on clean candidate counts. The audit now identifies
      68 structural ties, two below-threshold cases and two without overlap;
      translated cell filters explain the nieve/snow mismatch (DECISIONS 118).
      Failure reasons and candidate scores are now exposed by the existing
      matcher without changing its decisions (DECISIONS 119). Next: evaluate
      validated cell correspondence; do not lower the threshold or guess ties.
      Exterior-grid research now supports seven structural proposals but also
      changes an existing reused-ID pair (DECISIONS 120). Next: separate advisory
      cell-based suggestions with provenance; preserve existing origins and
      expose proposed replacements and surviving ties. These suggestions are now
      implemented with source/grid witnesses and rejected-copy evidence
      (DECISIONS 121). Next: full-context review of proposed pairs before any
      recovery becomes part of normal matching or link detection. Full-topic
      review now confirms all seven new names and the pilgrimage replacement,
      with partial-topic and prose-review boundaries recorded (DECISIONS 122).
      Next: bounded advisory recovery for unmapped names with complete unique
      INFO correspondence; preserve source/copy evidence and surviving ties.
      Five names now contribute to advisory detection (DECISIONS 123).
      All-copy matching leaves nieve and Imperial @ley# structurally ambiguous;
      consider input-bound reviewed correspondences for those two cases without
      weakening uniqueness or making the diagnostic block translations.
      Source-bound contextual choices now cover those two names (DECISIONS 124).
      Run44's 17 snow-bear references demonstrate incidental-match noise;
      the ancestry defect remains detected. Resume translation with advisory
      review, preserving the remaining 65 diagnostic gaps and stale-review checks.
      Launch automation is deferred as optional.
- [ ] **Bundle `just ctx` output into each batch file.** Writers and
      verifiers get the English, speaker, filters, quest journal, neighbours,
      identical-English twins and the ids to keep verbatim without running
      anything; the same format serves any mod.

Not planned: an Obsidian-style wiki (the knowledge is structured and should
be queryable by scripts; generate a browsable view from the store if wanted),
and merging the ESP sources into one layout before the term store exists.
