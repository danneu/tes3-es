# A mod's build record holds the clip lookups it made, not the audio folders it listed

Status: draft, 2026-11-05. Not reviewed. The owner asked for it after
voice review sessions kept making both mods stale
(plan/261104-2045/OOS4).

## STOP: is this net positive?

- Do not implement this plan until someone has decided it is net positive.
- plan/261104-2045/C1 (TOOL-0582) already rebuilds stale mods inside
  `just check`. So the only gain is wall time per check, or per voice-tool
  load, after a new clip.
- The cost is more complexity, and more soundness risk, in the build
  record. The record decides whether a mod is trusted as current.
- Implement it only if the measured rebuild cost per new clip, times how
  often that happens, is large enough to justify that risk. See
  [Cost and benefit](#cost-and-benefit). Its finding: this plan does not
  fix the symptom the owner reported (both mods stale after a female twin
  clip). That comes from core's plugin JSON, not from the clip.

## Cost and benefit

Evidence, read from what already exists. Nothing new was timed.

- What a stale mod costs. These are the four `just check` runs whose
  receipts show a rebuild (`tmp/core/checks/20261105T*/receipt.json`,
  field `rebuild`). The voice tools' rebuild ran 31.6 s, 41.1 s and 51.9 s
  for both mods, with core's alignment and build included; the fourth run
  failed. Per job: `align` 16 to 25 s, core's `build` 20 to 29 s,
  `pfp:build` 7.5 to 18.2 s, `expansion-delay:build` 3.8 to 10.2 s, each
  `mod-source` under 1 s. Core's `align` and `build` run in every
  `just check` anyway. So a stale PfP alone adds about 8 to 19 s to a
  check, plus PfP's checks that cannot reuse their cache (not measured).
  In voice-ui or voice-fill (`tools/voice/rebuild.py#rebuild`) the whole
  chain runs, about 30 to 50 s.
- How often clips arrive. Git shows 5,757 new clip paths over 11 active
  days since 2026-10-20 (about 520 a day, up to 1,083), 1,383 of them
  female twin paths (`...F.mp3`, 24 %). A rebuild happens once per check
  or per load after a batch of publishes, not once per clip. The count of
  such events was not cheap to read. None of the four rebuild receipts
  named a clip: they named a missing record, an unrecorded process,
  `tools/mods/generate.py` and `tools/tree/align.py`. The record is only
  a day old (TOOL-0578).
- What this plan removes. Only PfP reads the audio tree. A new clip path
  makes PfP stale through its folder listings. Expansion Delay's record
  holds no audio read at all, so clips never make it stale. Removing the
  listings saves PfP's rebuild only where the same window changed no core
  plugin JSON. But a female twin publish always changes core's JSON
  (below). Of 64 voice commits since 2026-10-27, 59 also edit core plugin
  JSON.
- The risk added. The record gains a way to drop folder listings in
  favour of logical answers. If that code hides a listing it should not,
  or misses a question, a mod reads as current with a twin on the wrong
  clip or a line with the wrong text. No check after the record would
  notice: voice-text and voice-fill trust it (plan/261104-1800/I1).

Recommendation: not worth it now. The saving is PfP's 8 to 19 s per check
(30 to 50 s in the voice tools), and only after publishes that move no
twin. The owner's actual complaint, both mods stale after a twin clip, is
untouched (E2). The price is a new hiding rule in the one component that
must never be wrong. Revisit if a count of voice-ui rebuilds per session
shows PfP-only stales are frequent, or if E2 is fixed first. Without that
fix, PfP still rebuilds on nearly every review session.

## Problem

- E1. A new clip path makes PfP stale even when no clip lookup of its
  build would answer differently. The generator reads the audio tree as
  whole sets: `tools/mods/renames.py#Maps.spanish_clips` and
  `Maps.own_clips` run `rglob('*')` over each audio root and `is_file()`
  on each entry. The trace (`tools/checks/trace.py`) therefore records:
  - every folder under each root as listed (31 in PfP's record, part
    `dirs`, held to a digest of names and kinds);
  - every existing file as a `stat:file` probe (5,321 in part `probes`).

  The build's real questions are set memberships: `Maps.spanish_clip`,
  `renames_clip_key(twin) in maps.own_clips` in
  `tools/mods/generate.py#Generator.split`, and `key in clips` in
  `Maps.clip_owners`. The trace cannot see those. So a new file in any
  listed folder changes that folder's digest, and
  `tools/build/record.py#dir_differs` stales the mod.

  Probe (scratchpad, read-only, an empty-file skeleton of
  `layers/core/assets/Sound/Vo/r/f`): the skeleton matches the sealed
  listing; after `Hlo_RF999F.mp3` is added, the `dir` part differs; and
  the build never probed that path. Its 220 probes in the folder are the
  220 files `rglob` found.
- E2. Both mods go stale after a female twin clip for another reason.
  Promoting it (`tools/voice/ui/server.py#promote`, with `twin_of` set)
  calls `tools/voice/clips.py#move_twins`. That rewrites the twin's
  `sound_path` in core's plugin JSON, the dialogue files under
  `layers/core/plugins/`.
  Each mod's generator reads all 8,626 core plugin files itself (its
  process trace), and so does the parent's alignment. So the `files`
  part stales both mods by design (plan/261104-1800/D1). The move also
  lengthens core's built `.esp`. PfP's header lists that size
  (`tools/mods/renames.py#parent_size`, record part `plugins`), so PfP's
  output really does change. Expansion Delay's header lists only
  `Tribunal (es).esp` and `Bloodmoon (es).esp`. This plan does not
  address E2 (OOS1).

## Decisions

- D1. One owner answers every clip question a build asks: a clip index
  per audio root. A question is a folded clip key
  (`tools/mods/renames.py#clip_key`). The answer is the root-relative
  spellings of the files under that root that fold to that key (empty
  when there is none), for each root of the ancestry in order. `Maps`
  keeps `spanish_clip(path)` and gains a membership test for the layer's
  own clips. It exposes no set of all clips, so a caller cannot iterate
  the tree and skip the record. `clip_owners` asks once per parent line's
  key, as it tests membership now.
- D2. In a traced chain, the index records each question with the answer
  it gave, as a new record part, `clips` (per root, key to answer). The
  index's own listings and stats under its root are not reads: the trace
  drops them because the index claims them. A listing or probe under an
  audio root made by any other code stays an ordinary `dirs` or `probes`
  read, so a folder the build truly iterated is still compared. Outside a
  traced chain (checks, `player_sex_scan`) the index records nothing.
- D3. `seal` checks each recorded answer against the tree as it stands at
  the seal. A different answer means the clip changed during the chain,
  so the record cannot vouch (the module rule for `probes` today). `check`
  builds each root's folded index once per `one_load`, then compares
  every recorded answer. An answer that differs stales the mod with
  "clip <key> appeared, went missing or changed spelling". The answer
  never includes bytes or stat, so a retake over an existing path stays
  current (plan/261104-1800/I2). A future reader of a clip's bytes reads
  the file through `open` and lands in `files`.
- D4. The record's `VERSION` goes up. A record of the old form loads as
  missing, so each mod rebuilds once.

## Invariants

- I1. A mod goes stale when, and for clips only when, a clip question its
  build asked now gets another answer. Every other part of the record
  holds as today (plan/261104-1800/I1).
- I2. A clip path no question of the build named leaves the mod current.
- I3. Only the index's own listings and stats under its root leave the
  record; any other read under an audio root is kept and compared.
- I4. No code of the chain can learn the set of clips except through
  recorded questions (D1).
- I5. A clip that appears, vanishes or changes spelling during the chain,
  at a key the build asked, leaves the record unverified.

## Proof obligations

Behavioural tests on small fixture trees, through `seal` and `check`, in
`tests/test_build_record.py` and `tests/test_mod_clips.py` unless noted.

- PO1. (I2) A mod whose build moves no twin: after a build, a new
  `<path>F.mp3` beside a parent clip it never asked about leaves it
  current. So does a new clip in a folder it never asked about.
- PO2. (I1) A mod that moves a split parent line onto path P, with no
  clip at P+F at build time: publishing P+F makes it stale. The rebuild
  then gives the twin `sound_path` P+F (`Generator.split`). The same holds
  for the layer's own audio root (`own_clips`).
- PO3. (I1) Deleting a clip at an asked key stales the mod. Adding a
  second spelling that folds to an asked key stales it. A retake over an
  asked path's existing file leaves it current.
- PO4. (I3) A chain process that lists an audio folder itself
  (`os.listdir`) still records that folder in `dirs`, and a new file
  there stales the mod.
- PO5. (I5) A clip published during the chain at an asked key leaves the
  record unverified, with the key in the reason. One at an unasked key
  does not.
- PO6. (I4) `Maps` has no attribute that yields every clip key. `tools/checks/player_sex_scan.py`'s
  `spanish_clip` call gives the same verdicts with no recorder installed.
- PO7. On the real tree, after a rebuild: PfP's record holds no `dirs` or
  `probes` entry under an audio root. Its `clips` part names how many
  keys it asked. `tests/test_check_rebuild.py`'s runner path still
  converges: a second `just check` rebuilds nothing.
- PO8. With the owner's go-ahead, time `python3 -m tools.build.record
  check --layer pfp` and voice-ui's catalog load before and after
  (AGENTS.md, plan/261104-1800/PO3).

## Out of scope

- OOS1. E2: both mods stale whenever core's plugin JSON changes, a twin
  move included. That needs record-level reads of the parent, or an
  early cutoff on the parent's built output, with PfP's header size as a
  real output change. It is a separate plan, if the owner wants one (Q2).
- OOS2. The parent's archive and its freshness (plan/261104-1800/OOS6).
- OOS3. The check cache's own reads of audio (`tools/checks/cache.py`).

## Accepted risks

- AR1. The index answers by folded key, as `clip_key` folds, while the
  engine folds by its own rules. A clip whose match the two disagree on
  is judged as the generator judges it today.

## Rejected ideas

- RI1. Keeping the folder listings but ignoring entries that look like
  clips. Unsound: a new clip at a key the build asked would no longer
  stale it (PO2).
- RI2. Making the generator `stat` each candidate path, so the trace's
  existing `probes` catch it. Case-folded keys need a folded lookup. A
  plain `stat` answers differently on a case-sensitive disk, and
  `clip_owners` would `stat` thousands of paths per build.
- RI3. Putting a stat signature in each answer. A retake over an existing
  path would stale the mods again (plan/261104-1800/E3).
- RI4. Excluding the audio roots from the record. Unsound: PO2.

## Implementation discretion

- Where the index lives (`tools/mods/renames.py` or its own module), and
  how it tells the recorder which listings it claims.
- The exact form of the `clips` part, and of the stale message.

## Commit progress

- [ ] C1. fix(build): a mod's record holds the clip lookups its build made
  - One commit. The index, the trace's claim and the record part are
    sound only together: any one alone either hides listings with no
    answers recorded or records answers the check ignores.
  - Touches `tools/mods/renames.py` (`Maps`), `tools/mods/generate.py`
    (`Generator.split`), `tools/checks/trace.py`, `tools/build/record.py`,
    the three test files above, a TOOLING entry amending TOOL-0578 with
    its DIGEST line, and STATUS.md.

## Open questions for the owner

- Q1. Implement this plan at all? Recommended: no, not now. It saves PfP
  8 to 19 s per check (30 to 50 s in the voice tools), only after
  publishes that move no twin. It leaves the reported both-mods case
  (E2) as it is, and it adds a hiding rule to the record. Rejected:
  implementing now, which buys a partial speed-up at a soundness cost.
  First count PfP-only stales per review session from voice-ui.
- Q2. Open a plan for E2 (core JSON edits staling both mods)? Recommended:
  only with a count showing it matters, and knowing that PfP's header
  makes a core `.esp` size change a real output change. Rejected: folding
  it into this plan. It changes what "the chain read" means for the
  parent (plan/261104-1800/D1), a much larger design.
