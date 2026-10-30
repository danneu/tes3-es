# Decisions

### D1 -- plugin headers the Construction Set accepts

- Status: selected.
- Evidence used: F1 items 3 and 4, F2.
- Candidate solutions: list every English master in load order, so
  `Bloodmoon (es)` gets `Tribunal.esm` second with its references
  renumbered from 2 to 3; write each master's real size, building the
  masters first.
- Tradeoffs and correctness risks: real sizes change on every build, the
  reason the old size rule chose 0. A build that writes them in order makes that
  harmless. Renumbering references must touch only master indices.
- Recommendation: both changes, plus a `tools/checks/headers.py` gate for
  each.
- Direction review: the owner asked on 2026-10-29 to fix the main
  blockers; neither change has a trade-off for OpenMW.
- Selected direction: as recommended. TOOL-0559 replaces the old size rule.
- Behavioral verification: pending T5.

### D2 -- script lines at most 512 bytes

- Status: selected.
- Evidence used: F1 item 2, F3.
- Candidate solutions: shorten the two lines, or split each message
  across two MessageBoxes; add a check that counts cp1252 bytes past
  leading whitespace, before the `\r\n`.
- Recommendation: shorten where the Spanish allows it, split otherwise;
  add the check.
- Direction review: as for D1.
- Selected direction: as recommended.
- Behavioral verification: the check passes; the Construction Set
  compiles both scripts (T5).

### D3 -- shipping compiled script bytes

- Status: selected (A).
- Evidence used: F1 item 1, F7.
- Candidate solutions:
  - A. Add a small command to `danmw` around `vanilla_bytecode`. It reads
    the load order and a built plugin and rewrites that plugin's compiled
    script data, with a check mode. This repo's flake builds it at a
    pinned revision, as it does tes3conv, and `just build` runs it after
    tes3conv writes each plugin.
  - B. Copy the crate into this repo. That puts a second copy of a Rust
    crate in a Python repo, and the two drift apart.
  - C. Port the compiler to Python. It would have to be validated against
    the Construction Set all over again.
  - D. Keep the upstream bytes (today's rule, which leaves vanilla
    running stale scripts).
- Tradeoffs and correctness risks: it reverses DEC-0200, DEC-0202 and
  DEV-CORE-2. The build gains a dependency on a compiler the VM agent
  validated against all 326 scripts; a compiler bug would ship to vanilla
  players while OpenMW, which compiles from text, would hide it.
- Recommendation: A. Fail the build on a compile error, and list the
  compiler's warnings so a script that compiles into something it does
  not say gets read.
- Direction review: the owner chose A on 2026-10-29, and wants the
  command to be a general command-line tool, not only a build step.
- Selected direction: A. A DECISIONS entry replaces DEC-0200's "compiled
  bytecode is never touched" and DEC-0202's script rule, and DEV-CORE-2
  goes, in the commit that ships recompiled bytes.
- Behavioral verification: pending roadmap B.

### D4 -- the 31-byte name limit

- Status: deferred by the owner on 2026-10-29. Vanilla shows these names
  cut until it is taken up.
- Evidence used: F1 item 5, F4.
- Candidate solutions:
  - A. One 31-byte limit for every name, in both engines.
  - B. A vanilla-only build that shortens names.
  - C. Accept the cut names in vanilla.
- Tradeoffs and correctness risks: A shortens 471 names for OpenMW too and
  replaces DEC-0025's "other names have no limit". B keeps two names in
  step for each of 471 records. C shows names cut mid-word, which goes
  against the project's goal.
- Recommendation: A, by DEC-0025's existing rungs for shortening.
- Direction review: deferred.

### D5 -- the 512-byte info text limit

- Status: deferred by the owner on 2026-10-29, as a known vanilla limit
  rather than a blocker. The owner is not ready to shorten content for
  vanilla and has not yet decided to support it. Relayed by the VM agent.
  The same applies to D4's names.
- Evidence used: F14, F17.
- Candidate solutions:
  - A. Shorten each info over 512 bytes, in both engines, with a check.
  - B. A vanilla-only build that shortens them.
  - C. Accept that vanilla cuts them.
- Tradeoffs and correctness risks: 773 infos are over (575 core, 196 in
  PfP, 1 in the errata plugin); many share one text across speakers. A
  is prose work through a batch run and changes the OpenMW text too. B
  keeps two texts in step. C drops each text's tail, often mid-word.
- Recommendation: A, when vanilla support is taken up.
- Direction review: deferred.
