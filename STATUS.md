# STATUS.md

<!-- history-note -->
> This file holds only what is in force. Superseded entries and older
> wording are deleted; git keeps them. Find an entry with
> `git log -S DEC-0417`, a run with `git log --grep RUN-A385`, and old
> wording with `git log -S "<phrase>" -- <file>`. Commits before
> DEC-0447 spell these `## 417.`, `DECISIONS 417` and `A385`.
<!-- /history-note -->

The working board: what is in flight, queued and deferred. A run's
commit subject ends in its `RUN-A###` token.

## Current position (2026-11-12)

Every ROADMAP.md pass is closed, as is the engine UI track (DEC-0145,
DEC-0147). Every spoken line, Say clip and video line is voiced in
Spanish or skipped with a reason (`just voice-ui`).
Release 0.0.7 is the first public release: the owner published it on
Nexus Mods on 2026-11-12 (https://www.nexusmods.com/morrowind/mods/60800),
the core zip as the main file and the two mod zips as optional files. Every
layer shares one version (TOOL-0532).
Read "Open owner calls" first.

A run goes through `just run` (TOOL-0345). Books take the combined brief
(`docs/briefs/20260909-books-brief.md` plus
`docs/briefs/20260924-books-brief-addendum.md`):

    just run prepare book <from> <to> --brief docs/briefs/20260924-books-brief-combined.md --what "books (...)"
    # Workflow translate-batches, args: the JSON prepare wrote (tmp/runs/book-<from>-<to>.args.json)
    just run finish tmp/runs/book-<from>-<to>.args.json   # disputes -> tmp/runs/<name>.disputes.json, dry-run, spelling, draft commit subject
    # dispute review: an Opus agent decides each dispute and patches the verified files
    just run finish tmp/runs/book-<from>-<to>.args.json --apply --decided   # apply, then the check set

A player-sex run takes `docs/briefs/20261021-player-sex-brief.md` plus an
addendum with its rules and per-line notes; git log has earlier
addenda (`git log --diff-filter=D -- docs/briefs/`).

## Queue

Every prose unit of `layers/core/tables/prose-plan.tsv` is done, books
and voiced lines both (DEC-0544; RUN-A421, RUN-A422, RUN-A424).

### Vanilla engine support

ROADMAP pass 8, owned by `docs/research/1-vanilla-engine/`. Parked by
the owner on 2026-10-30 until the OpenMW translation is polished and has
players; its index row names where to resume. It is not a goal while
parked: its open items (D7 B, B2, the game run, D4, D5) block nothing.
The 31-byte name rule is deferred by
the owner (`research/1/D4`). Script recompiling goes through a
command-line tool in `danmw` (`research/1/D3`, roadmap B).
`docs/VANILLA.md` lists each vanilla change and how to reverse it.

### Cell names through `.cel` files

Owned by `docs/research/2-cel-cell-names/`. The owner chose on 2026-11-12
to replace the Spanish clones of renamed interiors (DEC-0162) with
OpenMW's `.cel` files (`research/2/D1`), so that an untranslated mod's
interior edits land in the right cell. Its gate G1 passed on 2026-11-12:
two game tests showed a `.cel` row on every screen that names a cell and
an English plugin's cells merging under their Spanish names
(`research/2/F3`, `F6`). Its roadmap holds the slices and its index row
names the next one. The owner also ruled that region names move to
`.cel` rows (`research/2/D3`) and that saves from 0.0.7 are not carried
over (`research/2/D2`). Slice A1 landed (`plan/261112-1733`,
TOOL-0630): `layers/core/tables/cell-names.tsv` holds each renamed
cell's English and Spanish names, and `cell-names` checks it against the
records. Slice A2 landed (`plan/261112-1826`): the build writes a
`.cel` for each of core's plugins from the table, and the release ships
them beside the `.top` files. No plugin has changed yet, and no name a
player reaches by play has changed (`research/2/F9`). Until the records
revert (roadmap C1), a cell rename also edits its row; the check names
it. The owner saw the built file load in game on 2026-11-12
(`plan/261112-1826/PO7`). Slice B1 landed (`plan/261112-1915`,
TOOL-0632): no tool reads a Spanish cell name from a Cell record any
more. The checks of our text take the table's names, and protect and the
sign rule take every name the game shows, from the table and the
masters (`tools/tree/cell_table.py`). Slice B2 landed
(`plan/261112-2029`, TOOL-0633): `esm-reverts` compares every cell value
with the master's slot, copies and twins included, and every cell, path
grid, Region and cell setting name; until C1 it counts each rename
(core: `cell-value` 4684, `cell-rename` 3606). C1 runs by
`plan/261112-2155`: its first commit lets an errata Cell row name an
interior core does not override, which then resolves to the last
master's; the revert itself is its second.

## Open owner calls

Blocked or deferred work. Each item names its entry and who can unblock
it; do the work, then delete it (AGENTS.md says where a lasting ruling
goes).

Wording and register calls are the editor's;
destructive steps, rows of the two protected lists and reversals of an
earlier owner call go to the owner.

### Waiting on the owner (from 2026-10-15)

- **Expansion Delay's header names no page** (2026-11-12). Every other
  shipped plugin's description ends with the Nexus page's address. Its
  own is 230 of the header's 256 bytes, so the address fits only if the
  mod's description is shortened.
- **Errata rows for Patch for Purists** (owner; a later idea). Send the
  errata's rows to Patch for Purists' author.
- **In-game look at 0.0.4** (DEC-0025; owner, deferred 2026-10-20).
  Where OpenMW clips with no ellipsis (repair, recharge, quick-key magic,
  magic menu), check the 33 names that clipped in 0.0.4 in their new
  forms (RUN-A320) and those within 8 px of their budget
  (`tmp/width/research.md`; e.g. `gauntlet_fists_l_unique`,
  `adamantium_shortsword_db` at 277 px), plus the l10n labels "Compartir
  con el compañero" (Share) and "Precio por tu cabeza" (sBounty). Shorten
  a clipped name by the rungs of DEC-0025. Once a split ships, check
  that `Morrowind (es).top` links "forastera" (TOOL-0389). `just play`
  (TOOL-0515) starts the fresh builds in a profile of their own.
- **No-op records** (DEC-0202; owner). 4574 records byte-identical to
  their last English master stay in the plugins. Deleting them fails `just
  coverage` (2727 en-only), and a gate that accepts absence would hide
  untranslated names. Revisit at the project's end.
- **Voiced female twins** (DEC-0399(3), DEC-0415; owner). A voiced twin
  plays its male line's clip until the owner makes it its own.
- **Preferred locale** (owner; not a call). No release file sets
  `preferred locales` (OpenMW reads no data-directory `settings.cfg`), so
  a player picks "español" under Language (LEEME.txt). Raise it if
  obscure.

### Open for the orchestrator

- **Official GOTY plugins** (owner, 2026-11-12; for 0.0.8; plan
  `docs/plans/wip/261112-1236-official-plugins.md`). Each of the
  eight official plugins gets a mod layer whose Spanish plugin loads on
  the English one; they ship inside core's zip, switched off in the paste
  block. All eight are built. Done: the pilot,
  `layers/adamantiumarmor/` (no new text), which the owner saw in game
  on 2026-11-12. Also built: `layers/bcsounds/`,
  `layers/lefemmarmor/`, `layers/areaeffectarrows/`,
  `layers/firemoth/`, `layers/ebqartifact/`, `layers/masterindex/` and
  `layers/entertainers/`
  (none yet seen in game; the plan's C4 to C10 say where to look).
  A second reader read every record of the seven with text against the
  English on 2026-11-12, and its errors are fixed.
  EBQ_Artifact has an errata of its own, which puts the Suran pen doors'
  key back (DEC-0626); to see it, open a pen with Dranas Sarathram's key
  with EBQ_Artifact loaded. Left: the plan's C11 (PO5, the
  game started with none and with all eight enabled; PO7, the check
  time). A fresh clone needs, for each layer, `python3 -m
  tools.mods.source fetch --layer <layer> "$MW_DATA/<plugin>"`.
- **Cell names** (owner, 2026-11-12; DEC-0631). An audit of every cell
  name led to 117 renames, made with `rename_cell.py`; prose and signs
  follow. The cell table holds those names (TOOL-0630). One is left for
  the `.cel` work: "Solstheim, Domo" is the proper name Domme, which a
  clone cannot take while the English record is deleted beside it.
- **Expansion Delay layer** (DEC-0479). Released for testers as 0.0.1
  (on core 0.0.5), then with core from 0.0.6. The in-game smoke test
  of `docs/plans/20261023-expansion-delay-layer.md#5-done-test` passed on
  2026-10-24 with PfP loaded (`just play`), all but step 8 (a save made
  with the English ED); left: step 8. A fresh clone needs `just mod-fetch
  expansion-delay <download>`.
- **Patch for Purists layer** (DEC-0477). Released for testers as 0.0.1
  (on core 0.0.5), then with core from 0.0.6; plan AR2 passed in game on
  2026-10-24 (`docs/plans/20261023-pfp-replacement-layer.md`). A new PfP
  version takes its briefs again: `docs/briefs/20261024-pfp-p1-brief.md`,
  `docs/briefs/20261024-pfp-p5-brief.md`,
  `docs/briefs/20261024-pfp-split-addendum.md`, and for its rewrites of
  voiced lines `docs/briefs/20261027-said-brief.md` (DEC-0538). Each layer
  lists where its plugin leaves its source in its `DEVIATIONS.md`, and a
  change to the mod's logic is a row of its `overrides.tsv`
  (tools/mods/overrides.py). `just build pfp` writes
  `tmp/pfp/Patch for Purists.refused.tsv`; `python3 -m tools.mods.strings
  list --layer pfp --counts` counts the strings. A fresh clone needs `just
  mod-fetch pfp <download>`.
- **Errata** (DEC-0431, DEC-0477, DEC-0534). Each layer's errata,
  `<English name> - correcciones extra (es)`, is built on its own chain:
  each record's rows are judged together on its last definition there,
  and the record yields whole where a mod changed part of the fix its
  own way (`errata-build` lists them); `errata-base` rejudges each
  record from the log. Each log row's `pfp` column says whether PfP
  makes the same fix, its own or none (TOOL-0556). Every zip ships its
  layer's errata.
  PfP 5.0.7's dialogue, NPC, creature and spell leads are all judged
  (`pfp-leads.tsv`, DEC-0552); Brerama Selas (female) and the corprus
  spell (disease immunity) are logged on the owner's ruling of
  2026-10-28, once TOOL-0476 took the sex bit, hair and an appended
  effect (DEC-0475(1)).
- **Voice pronunciations** (plan `docs/plans/impl/261029-0945-voice-pronunciations.md`):
  new takes respell invented names (TOOL-0558). C2, the queue of published
  clips to hear against the table (about 870 clips, most on the
  capital-only race rows), is deferred by the owner (2026-11-09).
- **Align cache timing** (plan `docs/plans/impl/261105-1316-align-skip.md`,
  TOOL-0594): PO19 and the real-tree PO18 wait for an idle machine; the
  cache stays only if a hit saves at least 6 s (Q3).
- **Character voices** (plan `docs/plans/impl/261109-1221-characters.md`,
  TOOL-0611): characters own the voices, and voice-ui's `#/characters`
  pages review one speaker's lines together. Left for the owner: the look
  in voice-ui (plan/261109-1221/PO7). Per-NPC voices need record changes and a
  plan of their own (plan/261109-1221/OOS1).
- **Nexus video** (owner). A tour of well-known places, each with one
  voiced line and its subtitle (`layers/core/nexus/reel.toml`,
  `just nexus-clip <shot>`, joined by `just nexus-reel`). Recorded: the
  boat opening with Jiub, the walk down to the Seyda Neen dock, and the
  Balmora canal bank; Vivec, Ghostgate / Red Mountain and Mournhold /
  Solstheim are next.

## Conventions worth remembering

- A fix to a finding of a later full read takes the release audit's brief,
  `docs/briefs/20261023-release-audit-brief.md` (RUN-A416).
- A sweep keyed on an English word checks the speaker and the English of
  every hit (DEC-0055). Replacing "el X" inside "del
  X" needs a word-boundary aware pattern.
- `--force` on a batch apply is only for links the reviewer listed as
  accidental (DEC-0054, DEC-0067(1)); a topical link is never forced away.
- Twins: identical English and filters get identical Spanish; a single
  out-of-batch twin is swept to the faithful reading rather than matched.
- Two processes never write `layers/core/plugins/` at once: a review agent
  patches only `tmp/batches/*.verified.json`; sweeps and renames wait for
  the workflow.
- Subagents never edit ROADMAP.md, DECISIONS.md, GUIDELINES.md, README.md
  or justfile, never `git add` or commit, and never run `just lint` or
  `just align` while the orchestrator might. They may edit this file.
