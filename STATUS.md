# STATUS.md

<!-- history-note -->
> This file holds only what is in force; git keeps the rest. Find an entry
> with `git log -S DEC-0417`, a run with `git log --grep RUN-A385`, old
> wording with `git log -S "<phrase>" -- <file>`. Commits before DEC-0447
> spell these `## 417.`, `DECISIONS 417` and `A385`.
<!-- /history-note -->

The working board: what is in flight, queued and deferred.

## Current position (2026-12-28)

Release 0.2.0 (tag `v0.2.0`, 2026-12-27) is current, on GitHub and on
[Nexus Mods](https://www.nexusmods.com/morrowind/mods/60800). ROADMAP.md
passes 1 to 7 are closed; pass 8 is parked (below). Every layer is live and
every visible string has Spanish. The texts cover OpenMW 0.51 and 0.52.

In the tree, not released:

- Core holds no number GameSetting (DEC-0202), and `rebirth-skills` carries
  Rebirth's Skills add-on. In 0.2.0 core undoes that add-on and Game
  Settings.
- The player notes say to load untranslated mods below the (es) files.

## In flight

- The second audit (quests, characters, themes; `tmp/audit2/`): judge its
  verdicts, then apply. The project review's confirmed findings are in
  `tmp/audit2/project-results.md`.

## Waiting on the owner

- **Look in the game.** Rebirth beyond its two book pictures; the 0.52 menu
  texts ("Método de cálculo de los planos de sombra" may be cut); the
  in-game checks PO6, PO10 and PO11 of plan/261126-1044, which have no
  recorded result; names that OpenMW clips with no ellipsis (repair,
  recharge, quick-key magic, magic menu; DEC-0025).
- **Lines to voice again.** The House Cousin greetings, Tribunal Hello
  1641213955310482285 (tHlo_IF034), 226041041265723271 (tHlo_IM038),
  29689312641009010913 (tHlo_DM148) and 3226012030751624658 (tHlo_DF120),
  each with its F twin's own clip (DEC-0219, DEC-0399).
- **Rebirth's three English thank-yous.** `BILL_assantus`, `BILL_bulfim` and
  `BILL_lette` (Vo\Misc) need Spanish text that says what the recording
  says (DEC-0538), then clips.
- **No-op records** (DEC-0202). About 4100 records equal to their last
  English master stay, since `just coverage` reads a missing name as
  untranslated. Revisit at the project's end.
- **Published clips against the pronunciation table** (TOOL-0558): about
  870 to hear, deferred on 2026-11-09.
- **Voice-ui's `#/characters` pages** (plan/261109-1221/PO7): the look.
- **Nexus video** (`layers/core/nexus/reel.toml`, `just nexus-clip <shot>`,
  `just nexus-reel`). Next shots: Vivec, Ghostgate / Red Mountain,
  Mournhold / Solstheim.
- **Errata rows for Patch for Purists' author** (a later idea).

## Open for the orchestrator

- **Rebirth's in-game warning.** Its folder ships no TOOL-0775 guard, so
  nothing warns of the Alternate main plugin, a missing partner or a wrong
  order.
- **Rebirth's donor clips.** `rebirth-patch` takes six of `pfp`'s voiced
  lines, and its folder leaves their Spanish clips out.
- **danmw-inspect** (another repository) refuses a topic type of four bytes
  that OpenMW skips; TOOL-0898 mends a copy until `flake.nix` pins a fix.
- **Slips to fix.** Core 53667529148037731 says "Empeño de Falvilo" and
  pfp's copy "Empeño de Falvillo" for the ship "Conato de Falvillo";
  26351180222618218171 (Mantle of Woe) drops "Tymvaul".
- **Nine stale verdict notes** in tamriel-rebuilt's
  `player-sex-reviewed.tsv` (2432479163191224986, 1222193731250126762,
  1091220809107867723, 29048300262981417112, 16883202554620582,
  117652165099457038, 32464254181489024343, 13611110791201632695,
  25323253452156513709) give the twin "las de tu clase/calaña", now "los"
  (DEC-0443). They fail nothing. The review tool must learn to rewrite or
  drop a split line's row.
- **Journal links.** `tools/links/linkmap.py#EnglishLinks.owed` finds spoken
  lines only, so TOOL-0832's exception never reaches a journal entry.
- **Name mentions** (TOOL-0843) report without failing;
  `docs/checks.md#lint` says what gating takes.
- **Ids keyed by `str.lower`** (TOOL-0640, TOOL-0642). Some check-only
  modules still use it. `id-case` catches the one harmful case.
- **Engine comparison** (plan/261113-1855): its Linux build is unproven, and
  FU1, a scripted run that asserts Caius offers "órdenes", is not done.
- **Align cache timing** (TOOL-0594): PO19 and the real-tree PO18 need an
  idle machine; the cache stays only if a hit saves at least 6 s.

## Known and left

Reopen one if a player reports it.

- A save from 0.0.7 or earlier breaks (doors, HUD; research/2 D2).
- A 0.0.9 save that learned the topic "Órdenes" was never tried (DEC-0639).
- The launcher sorts the official plugins' Spanish files above PfP's, which
  loses 7 records and 4 lines; the notes say to drag them down (TOOL-0638).
- With Firemoth and PfP, a player without papers hears the chargen
  captain's "Soy %name" too early.
- No release file can set OpenMW's language; LEEME.txt says how.

## Parked

- **Vanilla engine** (ROADMAP pass 8, `docs/research/1-vanilla-engine/`),
  since 2026-10-30, until the OpenMW version has players. `docs/VANILLA.md`
  lists each vanilla change and how to reverse it.
- **Next mods** are chosen in `docs/research/3-top-mods/`.

## Running work

- A run goes through `just run` (TOOL-0345,
  docs/DEVELOPMENT.md#a-batch-run). Its commit subject ends in its
  `RUN-A###` token.
- A new version of a mod is pinned with `just mod-pin` (TOOL-0657) and takes
  its briefs again: `docs/briefs/20261024-pfp-p1-brief.md`,
  `docs/briefs/20261024-pfp-p5-brief.md`,
  `docs/briefs/20261024-pfp-split-addendum.md` and
  `docs/briefs/20261027-said-brief.md` for Patch for Purists;
  `docs/briefs/20261129-c14-names-brief.md`,
  `docs/briefs/20261201-c17-dialogue-pilot-brief.md`,
  `docs/briefs/20261201-c17-topic-ids-brief.md`,
  `docs/briefs/20261202-c17-dialogue-brief.md` and
  `docs/briefs/20261208-c18-dialogue-brief.md` for the Tamriel set;
  `docs/briefs/20261222-rebirth-names-brief.md`,
  `docs/briefs/20261223-rebirth-prose-brief.md`,
  `docs/briefs/20261223-rebirth-patch-brief.md` and
  `docs/briefs/20261223-rebirth-mercenaries-brief.md` for Rebirth.
- Books take `docs/briefs/20260924-books-brief-combined.md`
  (`docs/briefs/20260909-books-brief.md` plus
  `docs/briefs/20260924-books-brief-addendum.md`); a player-sex run
  `docs/briefs/20261021-player-sex-brief.md` plus an addendum; a fix to a
  finding of a later full read
  `docs/briefs/20261023-release-audit-brief.md`.
- A sweep keyed on an English word checks the speaker and the English of
  every hit (DEC-0055).
- Two processes never write `layers/core/plugins/` at once: a review agent
  patches only `tmp/batches/*.verified.json`; sweeps and renames wait for
  the workflow.
- Subagents never edit ROADMAP.md, DECISIONS.md, GUIDELINES.md, README.md or
  justfile, never `git add` or commit, and never run `just lint` or `just
  align` while the orchestrator might. They may edit this file.
