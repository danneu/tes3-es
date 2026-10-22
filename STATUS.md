# STATUS.md

<!-- history-note -->
> This file holds only what is in force. Superseded entries and older
> wording are deleted; git keeps them. Find an entry with
> `git log -S DEC-0417`, a run with `git log --grep RUN-A385`, and old
> wording with `git log -S "<phrase>" -- <file>`. Commits before
> DEC-0447 spell these `## 417.`, `DECISIONS 417` and `A385`.
<!-- /history-note -->

The working board: what is in flight, queued and deferred. docs/ROADMAP.md
keeps the passes and their done tests; docs/DECISIONS.md and
docs/TOOLING.md keep the why. Every agent reads this file first, and
subagents edit it when they finish or defer something. Update it in the
same commit as the work. Done work leaves this file: git keeps it, and a
run's commit subject ends in its `RUN-A###` token, so
`git log --grep RUN-A###` finds the run. Plain ASCII except Spanish text.

## Current position (2026-10-22)

Every numbered pass in ROADMAP.md is closed, and so is the engine UI track
(`layers/core/assets/l10n`, DEC-0145, DEC-0147, DEC-0148; TOOL-0146).
Release 0.0.4 is built (`tes3-es-0.0.4.zip`), a private build for testers.
The player-sex split stands at 3969 pairs; the scan lists 0 candidates and
0 unreviewed, and the check set fails on any unreviewed line (judge one
with `player_sex_review none` or the sweep workflow). Open: everything
blocked or deferred is in "Open owner calls"; read it first.

A run goes through `just run` (TOOL-0345). For books, use the combined
brief `docs/briefs/20260924-books-brief-combined.md` (the books brief
`docs/briefs/20260909-books-brief.md` plus
`docs/briefs/20260924-books-brief-addendum.md`):

    just run prepare book <from> <to> --brief docs/briefs/20260924-books-brief-combined.md --what "books (...)"
    # Workflow translate-batches, args: the JSON prepare wrote (tmp/runs/book-<from>-<to>.args.json)
    just run finish tmp/runs/book-<from>-<to>.args.json   # disputes -> tmp/runs/<name>.disputes.json, dry-run, spelling, draft commit subject
    # dispute review: an Opus agent decides each dispute and patches the verified files
    just run finish tmp/runs/book-<from>-<to>.args.json --apply --decided   # apply, then the check set

A player-sex run takes `docs/briefs/20261021-player-sex-brief.md` plus an
addendum with its rules and per-line notes; model the next on the last
four: `docs/briefs/20261022-ps-p11-addendum.md`,
`docs/briefs/20261022-ps-p12-addendum.md`,
`docs/briefs/20261022-ps-p13-addendum.md` and
`docs/briefs/20261022-ps-p14-addendum.md`.

Pass 7 set names with `docs/evidence/A256/20260911-pass7/apply_names.py`;
DEC-0152, DEC-0153, DEC-0154, DEC-0155, DEC-0156, DEC-0157, DEC-0158, DEC-0159 cite it by its old path, tmp/pass7/apply_names.py.

## Queue

### Remaining units

Hand-kept: `layers/core/tables/prose-plan.tsv` minus the units of the runs
done; update it in the same commit as the run. The unit partition is
frozen in that file (written once by `just prose-report --write-plan`); do
not regenerate it mid-pass, or unit membership shifts. Required units
remaining: 0 (the books finished with run B24). Optional units remaining:
189. The per-book notes are all done.

| Family | Remaining | Next unit | Priority |
|---|---:|---|---|
| books | 0 | (done) | required |
| mw-voice | 143 | mw-voice-001 | optional |
| tr-voice | 21 | tr-voice-01 | optional |
| bm-voice | 25 | bm-voice-01 | optional |

## Open owner calls

The one list of blocked or deferred work. ROADMAP.md "Deferred" and
TODO.md "Owner" point here. Each item names its owning entry and who can
unblock it. Close an item by doing the work and deleting it here; the
commit names what closed it, and a ruling that outlives the item goes to
its live owner (an entry, term row, note or docstring; DEC-0447).

Ask the owner one call at a time, with a recommendation and the option
rejected (AGENTS.md). Wording and register calls are the editor's;
destructive steps, rows of the two protected lists and reversals of an
earlier owner call go to the owner.

### Waiting on the owner (from 2026-10-15)

- **In-game look at 0.0.4** (DEC-0377; owner, deferred 2026-10-20).
  The owner checks the longest names (38 characters) where OpenMW clips
  with no ellipsis: the repair and recharge dialogs, the quick-key magic
  selection and the magic menu (e.g. `steel warhammer of smiting`,
  `shockbite battle axe`, `absorb spell points [ranged]`, `fortify blunt
  weapons skill`), plus the l10n labels "Compartir con el compañero"
  (Share) and "Precio por tu cabeza" (sBounty). A clipped name is
  shortened by the rungs of DEC-0377. Since DEC-0386, also check
  the 33 names that clipped in 0.0.4 in their new forms (RUN-A320) and the
  names within 8 px of their budget, the measurement's margin of error
  (`tmp/width/research.md`; e.g. `gauntlet_fists_l_unique` and
  `adamantium_shortsword_db` at exactly 277 px). Once the first split ships, also
  check that OpenMW loads `Morrowind (es).top` (TOOL-0389): a marked word
  such as "forastera" is a link that opens its topic.
- **Licence and redistribution note** (no entry yet; owner). Settle a
  licence and write a redistribution note before any public release; 0.0.3
  is private, for testers. It must cover the upstream Spanish plugins that
  `layers/core/plugins/` derives from (DEC-0348(5)), the upstream art
  in `layers/core/assets/Bookart` and `layers/core/assets/Textures`, the
  ElevenLabs clips in `layers/core/assets/Sound/Vo` (some with voices cloned
  from the English lines), and the Bethesda record data the plugins carry.
- **No-op records** (DEC-0204; owner). 4574 records byte-identical to
  their last English master stay in the plugins. Deleting them fails `just
  coverage` (2727 en-only), and a gate that accepts absence would hide
  untranslated names. Owner, 2026-09-11; on 2026-10-16 the owner said keep
  waiting. Revisit at the end of the project.
- **Voice units** (DEC-0311; owner). Optional, not planned, outside
  pass 6's done test; the owner declined them on 2026-10-16. Run them with
  the same workflow and brief if a later pass reaches them; "Remaining
  units" counts them.
- **Lines to voice again** (DEC-0399; owner). RUN-A350 deleted the 7
  clips that did not say their lines' text (the 8 lines of RUN-A345 and
  `just voice-stale`'s list): a/m/Hlo_AM017, Hlo_AM019, Hlo_AM022,
  bIdl_AM005, a/f/Hlo_AF017, n/m/Hlo_NM019, Hlo_NM022. They play the
  English until the owner voices them in `just voice-ui`, which lists them
  as files with no Spanish audio. Two lines that matched their shared clip
  lost it too: 138079613065014340 (a/m/Hlo_AM022) and 286181469480679397
  (n/m/Hlo_NM022). RUN-A371 deleted a/m/Atk_AM003 (24269295112880914218,
  "¡Estás acabado, muñeco de nieve!"; DEC-0418). The voiced female twins sit next to their male lines
  there; the twins of n/f/bIdl_NF007 say "tonta" and "boba", so voice-ui
  refuses one clip for them until their texts agree.
- **Hit "Fetcher!" clips to hear** (DEC-0388; owner, from RUN-A375).
  Five Hit lines say "Fetcher!" in English, but their script comment
  says the recording is not "Fetcher": 2302014900430613297
  (i/f/Hit_IF003), 1469926922318909927 (o/f/Hit_OF003),
  535423269352310731 (h/f/Hit_HF003), 976980263199715088
  (b/m/Hit_BM003) and 3129520123112069811 (a/f/Hit_AF003). RUN-A375 split
  them ("¡Recadero!" / "¡Recadera!"); none has a Spanish clip. The
  owner listens to the five English clips. If they are grunts, the male
  text becomes the grunt and their twins are undone with `player_sex
  unsplit`.
- **Voiced female twins** (DEC-0399(3), DEC-0415; owner). A voiced twin
  plays its male line's recording until the owner makes it its own clip.
- **Preferred locale** (no entry; owner, noted, not a call). Nothing in
  the release sets `preferred locales`, so a player picks "español" once
  from the Language dropdown (LEEME.txt says where). The release folder is
  a data directory, not a config directory, so a `settings.cfg` in it would
  not be read; presetting the locale would mean one more line for the
  player to paste into their own settings.cfg. Raise it only if the
  dropdown proves too obscure.

### Open for the orchestrator

- **Project slimming** (DEC-0447, plan/261022-1259). Its "Commit
  progress" says which commits are done; next is C7, the DECISIONS
  compaction. Open: the five "encantación" notes hold one term-wide reason
  that a term row should own (D4). The compaction brief is
  `docs/briefs/20261022-compaction-brief.md`.
- **Player-sex leftovers** (DEC-0388; editor). The twin
  2743228013242411209F says "Querida amiga, no seas prestatario ni
  comerciante honrado", a proverb said to her; it needs a ruling (from
  RUN-A379). 23 groups of twins share their English but sit on different
  recordings and follow their male lines' different wording ("Que
  seas"/"Ojalá seas", "servirte"/"ser de utilidad"); both halves were left
  to a later pass (RUN-A367).
- **Helseth's "poderoso"** (editor; from RUN-A358). 113622580206369781
  says "Los necesito a todos cerca de mí para ser poderoso", which makes
  the speaker powerful; the English asks that those close to him be
  powerful.
- **Base-game corrections** (DEC-0431; owner). The log and the generated
  plugin `Correcciones (es).esp` ship. Open for the owner, not logged
  (RUN-A395): the Dark Elf "You've
  betrayed the clan" lines (27144723304283456 and its male clip lines on
  FactionRankDifference and PcExpelled); the Imperial female disposition-90
  2528422419209697394 (SameFaction under a reaction comment); the Redguard
  female Attack `== 25` / `== 15` rungs (13267238411534410563,
  15580324002056016972), which shadow nothing, so `>=` is the fix to weigh;
  the Dark Elf female and Breton female disposition-30 clothing ladders on
  `>=` whose text mocks poor clothes; the Dark Elf crime runs whose values
  disagree with their comments and text; the same-threshold duplicates no
  cap can split (the `<= 0` clothing lines behind disposition-0 ones, the
  Imperial male and Dark Elf male `>= 1000` pairs); the Random100 ladders
  still out of order (Redguard male d10, High Elf male d90, Dark Elf male
  d90, the Dark Elf caravaners); the Wood Elf female 5716288182357430080
  on the speaker's Reputation. Left: an in-game test that the logged lines
  fire as their rows intend.
- **Patch for Purists layer** (owner, parked until the player-sex work is
  finished and checked): the first mod layer and the test of the layer
  system; research and owner decisions in
  `docs/plans/20261022-pfp-layer-research.md`.
- **FU1**: remove the scripts/pass6/checks.sh stub and `just run-checks`
  after one release (TOOL-0369;
  `docs/plans/impl/261020-0900-layer-first-layout.md`).
- **FU2**: the build-failure test that passes vacuously (TOOL-0369; the
  same plan).
- **Replace the upstream art** in `layers/core/assets/` (`Bookart/` maps,
  `Textures/` menu and journal buttons) with the project's own. Long-term,
  tied to no version (DEC-0348(6), DEC-0371).

## Conventions worth remembering

- A sweep keyed on an English word checks the speaker and the English of
  every hit (DEC-0055, the honey lesson). Replacing "el X" inside "del
  X" needs a word-boundary aware pattern (the "dla señora" slip of run 21).
- `--force` on a batch apply is only for links the reviewer listed as
  accidental (DEC-0054, DEC-0067); a topical link is never forced away.
- Twins: identical English and filters get identical Spanish; a single
  out-of-batch twin is swept to the faithful reading rather than matched.
- Two processes never write `layers/core/plugins/` at once: a review agent
  patches only `tmp/batches/*.verified.json`; sweeps and renames wait for
  the workflow.
- Subagents never edit ROADMAP.md, DECISIONS.md, GUIDELINES.md, README.md
  or justfile, never `git add` or commit, and never run `just lint` or
  `just align` while the orchestrator might. They may and should edit this
  file.
