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

## Current position (2026-10-22)

Every ROADMAP.md pass is closed, as is the engine UI track (DEC-0145,
DEC-0147).
Release 0.0.4 (`tes3-es-0.0.4.zip`) is private, for testers.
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

### Remaining units

Hand-kept from `layers/core/tables/prose-plan.tsv`, updated with each
run. Its unit partition is frozen (written once by `just prose-report
--write-plan`); regenerating it shifts units.

| Family | Remaining | Next unit | Priority |
|---|---:|---|---|
| books | 0 | (done) | required |
| mw-voice | 143 | mw-voice-001 | optional |
| tr-voice | 21 | tr-voice-01 | optional |
| bm-voice | 25 | bm-voice-01 | optional |

## Open owner calls

Blocked or deferred work. Each item names its entry and who can unblock
it; do the work, then delete it (AGENTS.md says where a lasting ruling
goes).

Wording and register calls are the editor's;
destructive steps, rows of the two protected lists and reversals of an
earlier owner call go to the owner.

### Waiting on the owner (from 2026-10-15)

- **In-game look at 0.0.4** (DEC-0025; owner, deferred 2026-10-20).
  Where OpenMW clips with no ellipsis (repair, recharge, quick-key magic,
  magic menu), check the 33 names that clipped in 0.0.4 in their new
  forms (RUN-A320) and those within 8 px of their budget
  (`tmp/width/research.md`; e.g. `gauntlet_fists_l_unique`,
  `adamantium_shortsword_db` at 277 px), plus the l10n labels "Compartir
  con el compañero" (Share) and "Precio por tu cabeza" (sBounty). Shorten
  a clipped name by the rungs of DEC-0025. Once a split ships, check
  that `Morrowind (es).top` links "forastera" (TOOL-0389).
- **No-op records** (DEC-0202; owner). 4574 records byte-identical to
  their last English master stay in the plugins. Deleting them fails `just
  coverage` (2727 en-only), and a gate that accepts absence would hide
  untranslated names. Revisit at the project's end.
- **Voice units** (DEC-0311; owner). Optional, declined 2026-10-16; a later pass uses the same workflow and brief.
- **Lines to voice again** (DEC-0399; owner). RUN-A350 deleted 7 clips
  that did not say their text: a/m/Hlo_AM017, Hlo_AM019, Hlo_AM022,
  bIdl_AM005, a/f/Hlo_AF017, n/m/Hlo_NM019, Hlo_NM022; RUN-A371 deleted
  a/m/Atk_AM003 (24269295112880914218); the Voice-drift run deleted
  b/m/Atk_BM008, a/m/Hlo_AM011, Hlo_AM016, Hlo_AM027, a/f/Hlo_AF011,
  Hlo_AF012 (DEC-0455); the release audit deleted a/m/Atk_AM002
  (17319245691500610508: the English hisses, the clip growled). Their lines, and 138079613065014340
  and 286181469480679397 that shared a deleted clip, play the English;
  `just voice-ui` lists them. The twins of n/f/bIdl_NF007 say "tonta"
  and "boba", so voice-ui refuses one clip until their texts agree.
- **Hit "Fetcher!" clips to hear** (DEC-0388; owner, from RUN-A375).
  Five Hit lines say "Fetcher!", but their script comment says the
  clip does not: i/f/Hit_IF003, o/f/Hit_OF003, h/f/Hit_HF003,
  b/m/Hit_BM003, a/f/Hit_AF003. RUN-A375 split them ("¡Recadero!" /
  "¡Recadera!"); none has a Spanish clip. If the owner hears grunts, the
  male text becomes the grunt and the twins are undone (`player_sex
  unsplit`).
- **Voiced female twins** (DEC-0399(3), DEC-0415; owner). A voiced twin
  plays its male line's clip until the owner makes it its own.
- **Preferred locale** (owner; not a call). No release file sets
  `preferred locales` (OpenMW reads no data-directory `settings.cfg`), so
  a player picks "español" under Language (LEEME.txt). Raise it if
  obscure.

### Open for the orchestrator

- **Release audit** (2026-10-23, RUN-A416). A full read of every spoken
  line and player-visible script fixed 724 verified findings; a fix to a
  finding a later read makes takes `docs/briefs/20261023-release-audit-brief.md`.
- **Expansion Delay layer** (the current focus; DEC-0479). Built and
  checked (`just build expansion-delay`); left: the in-game smoke test of
  `docs/plans/20261023-expansion-delay-layer.md#5-done-test`, then the first
  release. A fresh clone needs `just mod-fetch expansion-delay <ESP>`.
- **Patch for Purists layer** (DEC-0477; next after Expansion Delay). A
  replacement `Patch for Purists.esm` like Expansion Delay's; the owner's
  calls and the phases are in `docs/plans/20261023-pfp-replacement-layer.md`
  (P0-P3 done: a draft layer with its own records store, brief
  `docs/briefs/20261024-pfp-p1-brief.md`, the format review in
  `layers/pfp/keep/format-reviewed.tsv`, dialogue order (TOOL-0483), and
  core's sex splits (TOOL-0484); P4, the cells,
  is next). Each layer lists where its plugin leaves its source in its
  `DEVIATIONS.md` (`DEV-<TAG>-N`, tools/checks/deviations.py); a change to
  the mod's logic is a row of the layer's `overrides.tsv` naming its entry
  (tools/mods/overrides.py): DEV-PFP-1 and DEV-PFP-2 settle the four
  six-filter split lines; core lists its own in `layers/core/DEVIATIONS.md`. When P5 lands D4's
  voiced lines, each gets a DEV entry. For P5: `pfp:speaker-sex` finds the Khuul
  shipmaster greetings (`Greeting 9` 301282770163852570,
  19535169871985317815 and twins), which PfP gives to Talmeni Drethan.
  Also for P5: `player-sex-scan` and `twins` need a mod mode once the
  layer has its own spoken Spanish. A core gap: `speaker_sex.py#passes`
  compares a Not- filter's value, which OpenMW ignores.
  Open for the layer: `pfp:linkmap-learnable` lists 5 lost
  topics until P5: `Bal Ur` and `Cursed People` need their lines' Spanish
  and link rows in a layer `links.tsv`, and `fire petals`, `the Dark Elven Curse`
  and `Varus Vantinius` are taught only by PfP's changed lines. Core keeps
  vanilla typos PfP fixes and core spells right elsewhere ("de Rilm", "San
  Felm", "M'aiq", "Hort Ledd", "Dro'zhirr", "Ald'Ruhn", `%PCCLass`), names
  left in lowercase, settings with no final period, and a singular "el
  cangrejo de fango" for "mudcrabs": check each in core.
  `just build pfp` writes the
  draft plugin and `tmp/pfp/Patch for Purists.refused.tsv`, the refusals by
  reason; `python3 -m tools.mods.strings list --layer pfp --counts` counts
  the strings by kind and reason. A fresh clone needs `just mod-fetch pfp <ESM>`. Open
  for the owner: PfP's author plus " (traducción: danneu)" is 50 bytes, over
  the header's 32 (refused in the draft). Credit PfP's authors when it ships.
- **Core deviations no entry states** (`just esm-reverts` counts each
  excuse by its DEV entry, tools/checks/check_esm_reverts.py#DEVS). Open:
  the `topic-merge` excuse has none: two English topics under one Spanish
  one ("Advancement" and Bloodmoon's "promotion" as "Ascenso", "making a
  deal" and "make a deal" as "hacer un trato", "Empire" and "the Empire" as
  "Imperio"); DEV-CORE-6 covers only "peregrinaje". Write the entry (or
  entries) and set its id in DEVS. Also, DEV-CORE-4 names only renamed
  interiors, but `cell-rename` also excuses 13 script arguments that name
  a renamed exterior or region ("Roca del Cuervo", "Solstheim, Glaciar
  Mortrag"); widen its text or split the category.
- **Base-game corrections** (DEC-0431, DEC-0477; deferred). The plugin is
  not shipped; the log and its checks stay live. PfP 5.0.7's dialogue
  leads are all judged (`pfp-leads.tsv`); its NPC, creature and spell
  leads were reviewed and verified (`tmp/pfp-mine/objects/out/`, 33 log,
  44 owner, not imported; brief docs/briefs/20261023-pfp-objects-brief.md).
  Open, not logged (RUN-A395): the Dark Elf "You've betrayed the clan"
  male clip lines on FactionRankDifference; the Imperial female
  disposition-90 2528422419209697394; the Redguard female Attack `== 25`
  / `== 15` rungs; the Dark Elf and Breton female disposition-30 clothing
  ladders; the Dark Elf crime runs; the same-threshold duplicates no cap
  can split; the Random100 ladders still out of order.
- **FU1, FU2** (TOOL-0369;
  `docs/plans/impl/261020-0900-layer-first-layout.md`): after one release,
  remove the scripts/pass6/checks.sh stub and `just run-checks`; fix the
  build-failure test that passes vacuously.
- **Own art** (DEC-0469; blocks the public release): replace
  the upstream `Bookart/` maps and `Textures/` buttons in
  `layers/core/assets/`. The release notice already reads as if it were done.

## Conventions worth remembering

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
