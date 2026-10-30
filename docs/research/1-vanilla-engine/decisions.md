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

### D6 -- the master flag on the three Spanish plugins

- Status: selected (A) by the owner on 2026-10-30; implemented as
  TOOL-0561.
- Evidence used: F16, F18.
- Candidate solutions:
  - A. Flag `Morrowind (es)`, `Tribunal (es)` and `Bloodmoon (es)` as
    master files, keeping their `.esp` names. The source headers say
    `Esm`, and the build keeps it: tes3conv takes the type from the
    output's extension, so it writes `<name>.esm` and renames it.
  - B. Rename them to `.esm`. Every master list that names them, the
    OpenMW `content=` lines, the zips and the install steps change.
  - C. Leave PfP's references unresolved in vanilla.
- Tradeoffs and correctness risks: A changes one header byte per plugin
  and no name, and V3 loaded clean. B changes names the players' load
  orders and saves already hold. C leaves 660 PfP edits missing in
  vanilla. Under A, a vanilla save may treat the plugins' references as
  a master's; no game run has tested it. OpenMW orders by `content=`, so
  A is not expected to change it; a playtest build would show it.
- Recommendation: A, checked by `headers.py` and an OpenMW playtest.
- Direction review: the owner asked whether anything argues against A.
  The risks named were an untested game run, saves made before the flip,
  vanilla loading the plugins ahead of every `.esp`, and the CS not
  opening a master as its active file. None was a blocker.
- Selected direction: A.
- Behavioral verification: `headers` fails a plugin whose `file_type`
  is not Esm. The built core plugins carry type 1 with every master size
  matching, and equal the V3 files byte for byte, save the one byte F15
  changed in `Bloodmoon (es)`. OpenMW reads the type in
  `components/esm3/loadtes3.cpp#Header::load` and nothing in the game
  reads it after.

### D7 -- the dialogue links that name no info

- Status: selected (A) by the owner on 2026-10-30; implemented as
  TOOL-0562.
- Evidence used: F19.
- Candidate solutions:
  - A. Point each of the 558 links that name no info at what the English
    master links there, and add a check that fails a link naming no info
    in its topic in the English masters or the core plugins. The check
    covers future edits; the fix is a one-time source edit.
  - B. Have the build derive every `next_id` from the merged order, so no
    source link can drift. It rewrites thousands of links, and F19 could
    not show that it changes the CS's boxes.
  - C. Leave them: OpenMW ignores `next_id`, and the one dangling
    `prev_id` already lands where the English puts it.
- Tradeoffs and correctness risks: A changes no order in OpenMW: a
  `next_id` is unread, and the `prev_id` it fixes names the info OpenMW
  already places it after, so `esm-reverts` is unchanged. A leaves the
  172 Tribunal links and the other upstream layouts, which keep the
  English order in both engines but may still raise CS boxes. B is
  general but not needed for the order and hard to verify. C keeps a
  known bad link and lets more appear.
- Recommendation: A, then a CS run to count what boxes remain.
- Direction review: the owner asked whether B would make the links
  correct by construction. B derives only `next_id`, so the check stays
  for `prev_id` either way, and A's fixed values are the ones B would
  compute. B is reopened only if the CS run after A shows boxes from
  `next_id` disagreeing with the order.
- Selected direction: A.
- Behavioral verification: a one-time script set each of the 558 links
  to its English master's link (554 empty `next_id`, two `next_id` and
  one `prev_id` naming the English neighbour; 558 one-line changes).
  `dangling_links` finds the 558 on the unfixed plugins (557 `next_id`,
  1 `prev_id`) and none after; `esm-reverts` reports 0 drift, so
  OpenMW's order is unchanged.

### D8 -- the vanilla font

- Status: A selected and built; the follow-up is parked with the doc.
- Evidence used: F20, F21.
- Candidate solutions:
  - A. Draw a vanilla bitmap font (`.fnt` and `.tex`) from
    `TES3ES_Cards.ttf` at build time, with each glyph in the slot vanilla
    reads, and have the vanilla install name it in `[Fonts]`.
  - B. Ship no vanilla font, and list the missing ¿ ¡ Ñ and capitals as
    a known vanilla limit.
  - C. Drop ¿ and ¡ from a vanilla-only text. Rejected by TOOL-0374:
    the RAE requires them.
- Tradeoffs and correctness risks: A needs F20's slot question settled
  first, by one VM screenshot, and a tool that writes the format
  `FontLoader::loadBitmapFont` reads. It reuses the font OpenMW already
  ships, so both engines draw the same letters, and the `glyphs` check
  covers both. B costs nothing now but shows broken text in most lines.
- Recommendation: A, after the screenshot.
- Direction review: the owner chose A on 2026-10-30. F21 then settled
  the slots offline, so A no longer waits on a screenshot, and it limits
  A: Á Í Ó Ú show as plain A I O U whatever the font draws, short of
  patching Morrowind.exe.
- Selected direction: A.
- Behavioral verification: `just font` writes
  `TES3ES_Cards_Vanilla.fnt` and `.tex`, rebuilt byte for byte by
  `tests/test_font.py`. A scratch render of a test sentence through
  F21's table and the new glyph table shows ¿ ¡ Ñ ª where the stock font
  shows gaps. Not yet seen in the game (T12).
- Follow-up for Á Í Ó Ú, not taken: patch the four table entries in
  Morrowind.exe to free slots the font fills, or a vanilla-only build
  that writes them as spare bytes whose entries already point at unique
  slots (¤ to 0x0F, § to 0x15). The owner leans to the vanilla-only
  build, if vanilla is taken up again.
