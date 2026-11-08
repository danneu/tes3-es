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
Release 0.0.6 (`tes3-es`, `pfp-es` and `expansion-delay-es` zips, one
shared version since TOOL-0532) is private, for testers. 0.0.5 added the
sharp buttons in our own font (TOOL-0516), the chained plugin headers
(TOOL-0559) and the text fixes since (TOOL-0503, TOOL-0505).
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
| voice (mw, tr, bm) | 0 | (done) | required |

Every voiced dialogue line is reviewed (DEC-0544, TOOL-0545): b/f in
RUN-A421, every other bank in RUN-A422 (`just voice-unit all voice-all
--skip b/f`), not by the plan's topic units, and the Say subtitles of
the Scripts those runs missed in RUN-A424 (TOOL-0603). The plan's voice rows stay as they are; the
table counts are not kept for them.

### Vanilla engine support

ROADMAP pass 8, owned by `docs/research/1-vanilla-engine/`. Parked by
the owner on 2026-10-30 until the OpenMW translation is polished and has
players; its index row names where to resume. It is not a goal while
parked: its open items (D7 B, B2, the game run, D4, D5) block nothing.
The 31-byte name rule is deferred by
the owner (`research/1/D4`). Script recompiling goes through a
command-line tool in `danmw` (`research/1/D3`, roadmap B).
`docs/VANILLA.md` lists each vanilla change and how to reverse it.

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
  that `Morrowind (es).top` links "forastera" (TOOL-0389). `just play`
  (TOOL-0515) starts the fresh builds in a profile of their own.
- **No-op records** (DEC-0202; owner). 4574 records byte-identical to
  their last English master stay in the plugins. Deleting them fails `just
  coverage` (2727 en-only), and a gate that accepts absence would hide
  untranslated names. Revisit at the project's end.
- **Lines to voice again** (DEC-0399; owner). RUN-A350 deleted 7 clips
  that did not say their text: n/m/Hlo_NM019, Hlo_NM022; the
  Voice-drift run deleted b/m/Atk_BM008 (DEC-0455); RUN-A422 deleted,
  for the owner's new wording, o/m/Atk_OM005, Hlo_OM013, OM050, OM090,
  o/f/Atk_OF005, n/m/Hlo_NM031 to NM039, bHlo_NM005, h/f/Hlo_HF014,
  HF014F, HF028, HF087, HF135, HF135F, HF136; RUN-A423 deleted 356
  more, named in its commit; the Argonian banks and RUN-A424's are
  voiced again. Their lines, and 138079613065014340
  and 286181469480679397 that shared a deleted clip, play the English;
  `just voice-ui` lists them.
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
  `docs/briefs/20261024-pfp-p5-brief.md` and
  `docs/briefs/20261024-pfp-split-addendum.md`. Each layer
  lists where its plugin leaves its source in its `DEVIATIONS.md`, and a
  change to the mod's logic is a row of its `overrides.tsv`
  (tools/mods/overrides.py). `just build pfp` writes
  `tmp/pfp/Patch for Purists.refused.tsv`; `python3 -m tools.mods.strings
  list --layer pfp --counts` counts the strings. A fresh clone needs `just
  mod-fetch pfp <download>`. Open: the PfP-only lines
  in the banks core has not cloned (r/f, r/m, w/f, w/m) keep the
  English until those banks are cloned in core (owner's call); then
  `just voice-fill <bank>` takes them with core's lines.
- **Recordings' words** (DEC-0538, TOOL-0539). Core follows every PfP
  rewrite of a voiced line (`said.tsv`, brief
  `docs/briefs/20261027-said-brief.md`). Owner, to hear: the lines bracketed "[Gruñe]",
  "[Sisea]", "[Suspira]" and "[Olfatea]" carry the master's label only,
  which PfP's transcriptions often contradict; a heard sound gets a
  `said.tsv` row and its spelling (DEC-0538(3)).
- **Errata** (DEC-0431, DEC-0477, DEC-0534). The errata,
  `Fe de erratas (es)`, is built on the whole set: each record's rows are
  judged together on its last definition, and the record yields whole
  where a mod changed part of the fix its own way (`errata-build` lists
  them); `errata-base` rejudges each record from the log. Each log row's
  `pfp` column says whether PfP makes the same fix, its own or none
  (TOOL-0556).
  The `tes3-es-completo` bundle ships it from the next release, with no
  PfP assets (the player keeps the English download). Open: done test 3 of
  `docs/plans/20261025-errata-plugin.md`, in game from that bundle
  (owner).
  PfP 5.0.7's dialogue, NPC, creature and spell leads are all judged
  (`pfp-leads.tsv`, DEC-0552); Brerama Selas (female) and the corprus
  spell (disease immunity) are logged on the owner's ruling of
  2026-10-28, once TOOL-0476 took the sex bit, hair and an appended
  effect (DEC-0475(1)).
- **Errata for a Script's Say clip** (owner, 2026-11-08). devalFollow's
  "Thank you." plays `d/m/Flw_DM003` ("Careful with that, friend!"),
  where every other Dark Elf male follower plays `Flw_DM004`; PfP keeps
  the slip. The errata takes no Script rows (DEC-0431, DEC-0534): extend
  it to fix a Say's sound path, with a DECISIONS entry, then log this row.
- **Voice baseline** (owner; draft plan
  `docs/plans/impl/261023-0940-voice-baseline.md`): generate a candidate
  for every spoken line by tone, then use or retake each in voice-ui's
  review (TOOL-0528).
- **Voice pronunciations** (plan `docs/plans/impl/261029-0945-voice-pronunciations.md`):
  new takes respell invented names (TOOL-0558); C2, the queue of published
  clips to hear against the table, is next.
- **Align cache timing** (plan `docs/plans/impl/261105-1316-align-skip.md`,
  TOOL-0594): PO19 and the real-tree PO18 wait for an idle machine; the
  cache stays only if a hit saves at least 6 s (Q3).
- **Character voices** (owner, deferred 2026-11-08; after the Bloodmoon
  videos). A Character owns one ElevenLabs voice and links to every clip
  it speaks, so voice-ui can review one speaker's lines together (Azura,
  Hircine) and later give some NPCs of one race and sex their own voice.
  Named speakers are the easy start; a shared bank clip plays for every
  NPC of its race and sex, so per-NPC voices need record changes.
- **Nexus video** (owner). A tour of well-known places, each with one
  voiced line and its subtitle (`layers/core/nexus/reel.toml`,
  `just nexus-reel`). Recorded: the boat opening with Jiub and the walk
  down to the Seyda Neen dock; the next shots are not chosen yet.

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
