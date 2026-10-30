# Vanilla engine support

Research started: 2026-10-29.

- [findings.md](findings.md) -- the append-only evidence chain.
- [decisions.md](decisions.md) -- the auditable decision log.
- [roadmap.md](roadmap.md) -- the provisional order of implementation slices.

## Purpose

This doc owns one question: what must change for every plugin the release
ships to load cleanly in the Construction Set and play in the vanilla
engine. That is the three core plugins, `Morrowind (es)`, `Tribunal (es)`
and `Bloodmoon (es)`, and the plugins in the `pfp-es` and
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

## Task ledger

### Phase 1 -- establish evidence

- DONE: Record the VM agent's report (F1).
- DONE: Check the report's claims in the source JSON: master lists and
  sizes (F2), script line lengths (F3), name lengths (F4).
- DONE: Take stock of the OpenMW-only setup (F5).
- DONE: Check what the mod plugins share with the core findings (F6).
- TODO: T8. Run F3's and F4's measures on the built mod plugins and the
  errata plugin, and record the counts. If a mod line is long, move the
  `script-lines` rule into the mod generator, which sees the full lines
  (F11).
- DONE: T3. Decide how the build reaches `vanilla_bytecode` (F7): a
  command-line tool in `danmw`, pinned in this repo's flake (D3 A).
- RESEARCH: T4. Choose a name rule for vanilla's 31-byte limit. Gate: D4,
  deferred by the owner on 2026-10-29.

### Phase 2 -- after roadmap A1 and A2 land

- TODO: T5. Ask the VM agent to load a fresh build of all three plugins
  through to the end of the reference checks, and send back the full
  warning log. Then do the same for the `pfp-es` and
  `expansion-delay-es` plugins and the errata plugin, each on top of the
  core plugins. Also open one renamed cell, such as `Roca del Cuervo,
  Bar`, and its English twin, and report what each shows (tests H4).
  Report where PfP lands in the load order (tests H5). The build is F12. The first run stopped after 28 minutes, so `Morrowind (es)`
  and `Tribunal (es)` have not been checked. Record it as the next
  finding; it tests H1.
- TODO: T6. Audit dialogue links in the repo: list each info whose
  previous or next id exists in no loaded file, and each order change
  that no later file restores. Compare each with its upstream record to
  test H3. Record it as a finding and draft a check from it.
- TODO: T7. Check what the vanilla engine needs in place of the OpenMW
  setup in F5: which `fallback=` settings `layers/core/assets/Morrowind.ini`
  already holds (F10), whether vanilla's fonts draw ¿ ¡ ñ and the accented
  letters, and what replaces the `l10n` files and the `.omwfont`.

## Rejected

None yet.

## Open questions and caveats

- F3 measures `vampdreamScript` line 65 at 516 bytes; F1 says 519. Both
  are over the limit, but the gap may mean the VM agent counts tabs or
  the line ending differently. Settle it before the check's limit is
  fixed.
- The release zips and the built `.esp` files may differ from the source
  JSON; F2 to F4 read the source only.

## Outcome

Investigation in progress.
