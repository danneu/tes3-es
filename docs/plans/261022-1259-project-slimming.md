# Project slimming: git is the archive

Status: draft, revised once after a second opinion (section 6).

## 1. Problem and evidence

The logs and boards only grow, and every agent session pays for that
history in tokens.

- E1. A session's required reading (AGENTS.md "What this is") is about
  290 KB, about 70k tokens, before any work. `STATUS.md` alone is 190 KB.
  Its run log is most of that, and one row can pass 600 characters.
- E2. `docs/DECISIONS.md` (630 KB, 277 entries) and `docs/TOOLING.md`
  (405 KB, 160 entries) are append-only by rule. Agents grep them, so dead
  entries cost tokens too. DEC-0417 was superseded by 418 the same
  day and is still read.
- E3. Entries tell a story (run ids, record ids, writer and verifier
  moves) where the rule that lives on is one line. 418 is really one term
  ("snowman") with a reason, and the reason reaches no reader of the four
  lines it covers: `tools/edit/ctx.py` shows no term rows.
- E4. Facts are stored twice. TOOLING entries repeat commit bodies, which
  the global commit rule already requires to explain why. The run log
  repeats commits; its own header says the commit holds the details.
- E5. Cites use many spellings (<!-- history-note -->`## 417.`, `DECISIONS 417`, `D417`,
  `417(3)`, `STATUS A385`, bare `A385`<!-- /history-note -->). A git search for one misses the
  others and a bare number hits record ids and counts.
- E6. Other dead weight under the same rule: the run-log archive
  (265 KB, deleted in C6), the term-to-decision index that `just term-index` generated
  beside the term store (330 KB, with heading-slug links that break on
  any heading edit), `docs/evidence/` (4.9 MB), `docs/briefs/` (280 KB)
  and finished plans.
- E7. Records already carry notes. DEC-0006 makes any `_` key on a
  record editor-only; `tools/tree/split.py#strip_private` drops it at
  build. 132 records in `layers/core/plugins/` have a `_note`. Nothing
  checks them and `just ctx` does not show them.
- E8. The term store has `rationale`, `rejected`, `decision_refs` and
  `historical_decision_refs` (`tools/terms/term_store.py`). A term with
  provenance "documented" must name at least one decision ref, and the
  store parses only numeric DECISIONS headings.
- E9. `player-sex-reviewed.tsv` pins a text hash per record: the model for
  stale-note detection.
- E10. A DialogueInfo id is unique only inside its topic
  (`tools/tree/align.py` module docstring), so (plugin, type, id) does not
  name one record.
- E11. `tools/checks/digest_check.py`, `tools/checks/doc_paths.py`,
  `tools/terms/term_store.py` and `tools/runs/run_loop.py` parse or write
  the old heading and cite spellings.
- E12. `STATUS.md`'s resolved and conventions sections still hold open
  follow-ups (the stale sermon term rationales, the Real Barenziah body
  titles), so "resolved" does not mean disposable.
- E13. `plan/261020-0900/D8` keeps DECISIONS and TOOLING append-only. This
  plan supersedes that decision.

## 2. Decisions

- D1. Git is the archive. The tree holds only what is in force. A
  superseded entry, a resolved owner call, an old run row, an orphan
  evidence file, a finished brief or a finished plan is deleted; the
  deleting commit names what replaced it, if anything.
- D2. Every slimmed file (DECISIONS, TOOLING, STATUS, DIGEST, GUIDELINES)
  opens with this note, with N the policy entry's number:

  <!-- history-note -->
  > This file holds only what is in force. Superseded entries and older
  > wording are deleted; git keeps them. Find an entry with
  > `git log -S DEC-0417`, a run with `git log --grep RUN-A385`, and old
  > wording with `git log -S "<phrase>" -- <file>`. Commits before
  > DEC-N spell these `## 417.`, `DECISIONS 417` and `A385`.
  <!-- /history-note -->

- D3. One searchable token per entry and run: `DEC-0417`, `TOOL-0325`,
  `RUN-A392`; a sub-item is `DEC-0399(3)`. Four digits, zero padded. The
  shared number sequence and every existing number are kept, gaps
  allowed. Headings read `## DEC-0417. Title (date)`.
- D4. A reason lives once, at the widest scope it is true for, and tools
  bring it to each record:
  - a rule over many records: a DECISIONS entry (an ADR);
  - one term everywhere: its term row's `rationale` and `rejected`;
  - one record: its record note.
- D5. A DECISIONS entry has three parts: Rule (1 to 3 sentences), Why
  (1 to 3 sentences), Rejected (one line each). No context story, no
  consequences list, no run ids; record ids only when the rule is about
  those records.
- D6. A record note is the record's own `_note` (DEC-0006), plus a
  sibling `_note_pin`: a hash of the English and Spanish text of every
  record that shows the note, which is the owner and each member of its
  copy chain (female twin, speaker-sex copy, and the four-way chains of
  `tools/tree/align.py`). The record is the key, so reused INFO ids (E10)
  cannot misattach a note. Only the chain's original male line owns a
  note; the other members show it. A note is written only where the
  choice is not evident from the English and the rules: a departure from
  the literal, a choice between senses, an owner call, or an accepted
  weakness (example: "muñeca" carries a sexist edge we accept in an
  insult).
- D7. `just ctx` and `batch-extract` show the record's note and the
  `rationale` of each term the record's English matches. A batch item
  gets a new `rationale` field for the durable note, separate from the
  existing `note` field, which stays a control channel for the run
  (`"keeps"` in `tools/edit/batch.py`, `"unsplit:"` in
  `tools/runs/run_loop.py#unsplit_ids`) and is never persisted.
  `batch-apply` writes a returned `rationale` with a fresh pin, keeps an
  untouched note's pin only when no chain member's text changed, and
  never drops a note silently. The workflow verifier rejects a rationale
  that only restates a rule.
- D15. Before the note gate turns on, an audit of the existing `_note`s
  (E7) shortens the ones over the cap, moves notes on non-owner chain
  members to their owner (merging distinct reasons, keeping each), and
  drops notes that only restate a rule or a keep row. Only then are they
  pinned.
- D8. TOOLING keeps only standing principles that span tools. How a tool
  behaves goes in its docstring or the README; why it changed goes in the
  commit body.
- D9. STATUS keeps the current position, the queue and open owner calls.
  Before any STATUS section is deleted, an audit moves each unfinished
  item to the queue and each binding ruling to its live owner (an ADR,
  term row, note or docstring). Then the run log, resolved calls and
  the run-log archive are deleted. `just run finish` prints a commit
  subject ending in `(RUN-A###)` in place of a draft run-log row.
- D10. The term-to-decision index is no longer committed; `just term-index`
  writes it under `tmp/`. `historical_decision_refs` is dropped. A term's
  provenance counts as documented when its `rationale` is non-empty, with
  or without a decision ref, so a term-only decision can leave DECISIONS
  without leaving the term invalid.
- D11. DIGEST stays the topic index read at session start and loses its
  "History only" section.
- D12. Size budgets land as ratchet rows at today's sizes, fall with each
  slimming commit, and the last commit swaps them for fixed caps: STATUS
  at most 20 KB; DIGEST at most 50 KB with lines of at most 400
  characters; each DECISIONS or TOOLING entry at most 150 words.
- D13. Keep files are not merged into notes. Their reasons feed specific
  gates and their keys differ (text, word, pattern); notes hold reasons no
  check consumes.
- D14. The cite gate is live from the rename commit on. A commit that
  deletes or moves an entry, term ref, plan, brief or evidence file also
  rewrites every inbound cite in the same commit, so no later sweep is
  needed.

## 3. Invariants

- I1. Every `DEC-`, `TOOL-` or `RUN-` token in a live file is well formed,
  and every `DEC-`/`TOOL-` token names a live entry. Old spellings
  (<!-- history-note -->`DECISIONS 417`, `TOOLING 325`, `D417`, `T325`, `STATUS A385`<!-- /history-note -->) fail in
  live files. Live files: as `tools/checks/doc_paths.py` defines them,
  plus code comments, the justfile, term rows and `_note`s. The D2 header
  block is exempt, since it names the old spellings on purpose.
- I2. A `_note` whose `_note_pin` no longer matches its record's text (or
  its twin's) fails `just check` until it is re-confirmed or dropped. A
  `_note` without a pin, or a pin without a note, fails.
- I3. A note is at most 300 characters and never repeats the reason of a
  keep row for the same record.
- I4. Every DECISIONS and TOOLING entry is cited in DIGEST (the existing
  `just digest` rule, on the new tokens), and the check fails when it
  finds no entries at all, so a parser that matches nothing cannot pass.
- I5. A tracked evidence file, brief or plan is cited by a live file, or
  belongs to an open run or plan.
- I6. Player-visible output does not change. The built plugins are
  byte-identical before and after every commit of this plan.

## 4. Proof obligations

- PO1. Before deleting or moving any entry or board section, the verifier
  lists each live rule and each unfinished item it holds and shows where
  it now lives (ADR, term row, note, docstring, queue) or that it is dead
  and why.
- PO2. The ID rename is a script with a dry run; its test covers every old
  spelling in E5, sub-items, and a number that is a prefix of another.
  The parsers in E11 are tested on the new spellings in the same commit.
- PO3. Tests for the note gate: stale pin, an edit to each member of a
  four-way chain, a note on a non-owner member, missing pin, orphan pin,
  length, dead cite, and two lines with the same INFO id in different
  topics. Tests for the batch round trip: `note` control values still
  work beside a `rationale`, and `note` is never persisted.
- PO4. `just check` passes at every commit; I6 is checked by building
  before and after and comparing bytes.

## 5. Out of scope, risks, rejected ideas

- OOS1. Rewriting git history to update old spellings.
- OOS2. Tests and fixtures, not measured.
- AR1. A reason the compaction drops is only in git. PO1 and the per-topic
  owner review bound this.
- AR2. Commits before the cutover use old spellings; D2's note names
  them.
- AR3. The audit (D15) reads each existing note against its current
  text, but a stale note it misses stays unflagged until a chain member's
  text next changes.
- AR5. `doc_paths`' exemption for old log entries and historically
  tracked paths stays until the logs are compacted, so dead paths inside
  not-yet-compacted entries pass until their topic's commit rewrites
  them.
- AR4. Byte-identical builds prove the game output survived, not that
  rules, pending work or provenance did. PO1 carries that.
- RI1. Freezing the current logs as read-never archives and starting new
  ones: leaves a 1 MB tree that grep keeps hitting.
- RI2. Renumbering entries: breaks every cite in commit messages.
- RI3. Bare-number or one-letter ids (`D-0417`): collide with ordinary
  text.
- RI4. Copying a term-wide reason into a note on each record: the copies
  drift.
- RI5. A sidecar notes table: a second record identity that must follow
  renames, splits and reused INFO ids (E10), when the record can carry its
  own note (E7).
- RI6. A commit-msg hook for `RUN-` tokens: a second hook to keep for a
  miss that costs only searchability.
- RI7. Fixed size caps from the first commit: they fail until the
  compaction ends.
- RI8. Renaming ids in one commit and fixing the parsers in the next: the
  first commit leaves `just digest` passing on nothing and the term store
  failing (E11).
- RI9. One dead-cite sweep after all compaction: every deletion before it
  would leave the cite gate failing.

## 6. Review log

- 2026-10-22, second opinion (Astra, gpt-6-astra, low effort). Adopted:
  notes inline as `_note` (E7, D6, RI5); a note key must survive reused
  INFO ids (E10, PO3); rename and parsers in one commit (E11, RI8, I4);
  audit STATUS before deleting (E12, D9); cites migrate with each
  deletion and the D2 header is exempt (D14, I1, RI9); term rationale
  alone documents a term (E8, D10). Nothing rejected.
- 2026-10-22, second round (Astra). Adopted: audit existing notes before
  the gate (D15, AR3; three exceed 300 characters, some sit on twins);
  keep `doc_paths`' log exemption until compaction ends (AR5, C3, Cn+2);
  a separate batch `rationale` field, since `note` is a control channel
  (D7, PO3); the pin covers every chain member that shows the note (D6,
  PO3). Nothing rejected.

## Commit progress

- [x] C1. Policy: the DECISIONS entry (DEC-0447; supersedes
  plan/261020-0900/D8 and the append-only rule), its DIGEST line, AGENTS.md
  rules, the compaction brief in `docs/briefs/`.
- [x] C2. ID rename over the tree, the parsers of E11 on the new
  spellings, the cite gate, and the D2 header notes, which name the new
  tokens and so wait for them (D2, D3, D14, I1, I4, PO2).
- [x] C3. Size ratchet (D12) and the orphan check for evidence, briefs and
  plans (I5). `doc_paths`' log exemption stays (AR5).
- [x] C4. Audit of the existing notes (D15), then note pins and gate, the
  batch `rationale` field, and term rationale and notes in `just ctx`,
  `batch-extract`, `batch-apply` and the workflow verifier (D6, D7, I2,
  I3, PO3).
- [x] C5. Term index untracked, `historical_decision_refs` dropped, term
  provenance by rationale (D10).
- [x] C6. STATUS audit and slimming, `run finish` subject, run-log
  archive deleted (D9, PO1).
- [ ] C7..Cn. DECISIONS compaction, one commit per DIGEST topic, through a
  workflow (Opus writer, Opus verifier, owner review per diff; D4, D5,
  D14, PO1).
- [ ] Cn+1. TOOLING to principles (D8, D14).
- [ ] Cn+2. `doc_paths`' log exemption removed with any path it still hid
  fixed (AR5). Orphans need no sweep: `just orphans` is a gate from C3 on,
  so each commit that orphans a file deletes it in the same commit (I5,
  D1, D14).
- [ ] Cn+3. Fixed caps replace the size ratchet (D12).
