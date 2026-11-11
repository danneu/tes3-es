# Vanilla engine support

Research started: 2026-10-29.

Parked by the owner on 2026-10-30: vanilla support waits until the
OpenMW translation is polished and has players, then the owner decides
whether it is worth taking up. Nothing here is in progress or blocks
other work, and the VM agent cancelled its vm-es3 and vm-es4 Construction
Set runs, so no results are pending. What is built (the headers, the
master flag, the link fix, the vanilla font) stays: it is correct either
way and costs OpenMW nothing. On resuming,
start with the open roadmap slices, D4, D5 and D8's follow-up for
Á Í Ó Ú.

- [findings.md](findings.md) -- the append-only evidence chain.
- [decisions.md](decisions.md) -- the auditable decision log.
- [roadmap.md](roadmap.md) -- the provisional order of implementation slices.

## Purpose

This doc owns one question: what must change for every plugin the release
ships to load cleanly in the Construction Set and play in the vanilla
engine. That is the three core plugins, `Morrowind (es)`, `Tribunal (es)`
and `Bloodmoon (es)`, and the plugins in the `patch-for-purists-es` and
`expansion-delay-es` zips, plus the errata plugin. Today only OpenMW is
supported (README.md, DEV-CORE-2).

The boundary: OpenMW keeps working exactly as it does now. A vanilla fix
that would make the OpenMW release worse, such as a shorter name, is a
decision for the owner, not a quiet change. The core plugins go first,
since the mod plugins master them; each fix then extends to the mod
plugins in the same slice where the same code builds both.

## Investigation rules

- Construction Set and vanilla evidence comes from an agent that runs the
  kit in a VM. Record each report as a finding, with the release or build
  it ran on. Treat its counts as claims until a repo command reproduces
  them.
- Several current rules assume OpenMW: DEC-0025 (no limit on names other than faction ranks), and DEC-0200,
  DEC-0202 and DEV-CORE-2 (bytecode never touched). A slice that changes
  one of them adds the DECISIONS or TOOLING entry that replaces it, in the
  same commit.
- Each fix that a check could catch gets that check (AGENTS.md "Tooling
  is our only real verification").

## Trigger and current evidence

On 2026-10-29 the VM agent loaded release 0.0.6 in the Construction Set
and reported five blockers and three open areas (F1). A repo check
confirmed the master lists, the master sizes, both long script lines and
the name counts (F2, F3, F4).

## Current hypotheses

### H1 -- the missing `Tribunal.esm` master explains the Bloodmoon reference warnings

`Bloodmoon (es)` lists `Bloodmoon.esm` second (F2), but `Tribunal.esm`
always loads second, so the Construction Set may read master 2 as
Tribunal. Confirmed if a copy with `Tribunal.esm` inserted and the
references renumbered loads without "missing in master file" warnings.
Rejected if the warnings stay.

### H2 -- vanilla runs stale script bytes for 187 of 326 scripts

The build keeps the upstream bytecode verbatim (DEC-0200), and the
Construction Set changed 187 scripts' bytes when it recompiled them (F1).
Vanilla would then run the old logic and show the old strings for those.
Confirmed in-game by a script whose message differs between text and
bytecode.

### H3 -- the dangling dialogue links came from the earlier translation

F1 found `VA_VampMarara` linking to an info id no file has. Competing
explanation: our own tools (renames, errata) dropped or rewrote a link.
The T6 audit tells the two apart by comparing each link with the
upstream plugin.

Settled by F19, in a mixed form: the odd links are Correccion Quests',
and folding it in (DEC-0202) dropped the quest-name infos 558 of them
named.

### H4 -- renamed cells play differently in vanilla

`Bloodmoon (es)` gives each renamed interior cell new copies of its
objects and keeps the English cell's originals (F9). Vanilla knows a
cell by its name, so an old save's state for those objects may not carry
over, and objects may show twice. Confirmed if a vanilla save made
before entering a renamed cell, then loaded with the plugin, shows lost
state or doubled objects. Rejected if it plays as in OpenMW.

### H5 -- vanilla loads our PfP before the Spanish plugins it masters

Our `Patch for Purists.esm` is a master file whose masters include the
three Spanish `.esp` plugins (F12). If vanilla loads every `.esm` before
any `.esp`, it loads PfP before its own masters. Confirmed if the
Construction Set or the game refuses PfP, or puts it ahead of the Spanish
plugins. Rejected if it loads after them.

Settled by F14 and F18: the CS loads the Spanish plugins first, in
reverse, and resolves PfP's references into them only when they carry
the master flag.

## Task ledger

### Phase 1 -- establish evidence

- DONE: Record the VM agent's report (F1).
- DONE: Check the report's claims in the source JSON: master lists and
  sizes (F2), script line lengths (F3), name lengths (F4).
- DONE: Take stock of the OpenMW-only setup (F5).
- DONE: Check what the mod plugins share with the core findings (F6).
- DONE: T8. Measured names, infos and script lines in every built
  plugin (F17). No mod script line is long; PfP holds 108 long names and
  196 long infos of its own, and the errata plugin 1 info.
- DONE: T3. Decide how the build reaches `vanilla_bytecode` (F7): a
  command-line tool in `danmw`, pinned in this repo's flake (D3 A).
- RESEARCH: T4. Choose a name rule for vanilla's 31-byte limit. Gate: D4,
  deferred by the owner on 2026-10-29.

### Phase 2 -- after roadmap A1 and A2 land

- DONE: T5. The Construction Set load of the F12 build, core and all
  nine files (F14). It confirms H1, confirms H5 in a reversed form, and
  finds two new limits: names over 31 bytes and infos over 512 bytes.
- DONE: T6. Audited the dialogue links against the English masters and
  upstream (F19): 558 name no info, all left by the Correccion Quests
  fold; OpenMW's order is unaffected. D7 A fixed them; TOOL-0562 holds
  it.
- DONE: T7. What vanilla needs in place of the OpenMW setup (F20): the
  shipped ini holds every text value; `l10n` needs no replacement; the
  stock fonts lack ¿ ¡ Ñ and most accented capitals. D8 chooses the
  font.
- PARKED: T12. Ask the VM agent for an in-game screenshot of a line with
  á ¿ ¡ Ñ under the new vanilla font, to confirm F21's slots. Needs the
  owner's OK for the game run.

- DONE: T9. The Spanish plugins' master flag resolves all 660 PfP
  references and fixes the order; reordering and an `.esp` PfP do not
  (F18). D6 selected the flag; TOOL-0561 sets it.
- RESEARCH: T10. Choose how info texts fit in 512 bytes (F14, F17).
  Gate: D5, deferred by the owner on 2026-10-29 with D4: both limits are
  known vanilla limits, not blockers, until vanilla support is decided.
- DONE: T11. The two Voice cell boxes come from run 2's reversed load
  order, not from the infos: both cells are defined in `Morrowind (es)`,
  which loaded after `Bloodmoon (es)` (F15). T9 covers them.

## Rejected

None yet.

## Open questions and caveats

- F3 measures `vampdreamScript` line 65 at 516 bytes; F1 says 519. Both
  are over the limit, but the gap may mean the VM agent counts tabs or
  the line ending differently. Settle it before the check's limit is
  fixed. Settled by F14: the CS counts the `\r` of each line ending.
  `script-lines` does not, so it may pass a line one byte too long; no
  core line is within 9 bytes of the limit, and B2's `danmw-vanilla`
  step fails on such a line.
- The release zips and the built `.esp` files may differ from the source
  JSON; F2 to F4 read the source only.

## Outcome

Investigation in progress.
