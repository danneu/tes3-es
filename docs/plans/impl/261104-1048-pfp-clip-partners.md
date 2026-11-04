# PfP lines take core's Spanish by clip

Status: draft, 2026-11-04. The owner chose "match by clip" after the
Nord female takes (commits 05de9faa, 4c601143, 57eee47f) and answered
the open questions on the same day (Owner decisions). Two Codex reviews
are folded in (Implementation notes).

## Problem

Patch for Purists adds some vanilla dialogue again under new INFO ids,
mostly Hello greetings. The generator pairs a mod line with core's by id
(`tools/mods/renames.py#Maps.info`), so these lines find no partner
(`tools/mods/generate.py#NEW_STRING`). They need our own Spanish in
`layers/pfp/plugins/Dialogue.json`, which was translated apart from core
and drifted. Each one plays the same recording as a core line with the
same English. Once voice-ui publishes that clip,
`tools/mods/generate.py#Texts.unused` rejects an own entry that says
other words (plan D4 of `docs/plans/20261023-pfp-replacement-layer.md`,
TOOL-0536). The PfP build then fails and voice-ui blocks. Lines that are
paired by id but change their English to another core line's on the
same clip drift the same way.

A scan of the current pin found the following. It was a scratch script,
not committed; C1's report gives the numbers the tool computes.

- E1. 300 lines with no partner share a clip and exact English with
  core lines. 246 of them meet unsplit core lines; 218 of those have own
  entries, and all 218 already say core's Spanish. 3 of the core lines
  carry a vanilla `PcSex` filter ("Yes, sir?", "Yes, madame?",
  "Madame.").
- E2. The other 54 meet lines that core splits by player sex
  (DEC-0388), and every core twin there plays its own `F` clip.
  - 51 have a `split` row (DEV-PFP-13). Their twins play the male clip
    and say our own Spanish, and 18 twin texts drifted.
  - 3 (Hlo_IF083 to Hlo_IF085) fill all six filter slots, so they stay
    one line.
- E3. 31 of the 300 match only through core's `said.tsv` row.
- E4. 27 have several core lines on their clip with that English. All
  27 agree for each sex, and one spans two topics.
- E5. 199 lines paired by id change their English to that of another
  core line on the same clip (the crime-greeting swaps of
  plan/261103-1304). 92 of them hold own entries, all equal to core's
  today.
- E6. Expansion Delay has none of these.

## Decisions

- D1. The rule. A line of a mod layer takes its `text` from its donors.
  Donors are the live lines of the parent's merged state (D5) that play
  the same clip and have the same English, where:
  - the mod line has a nonempty sound path and a nonempty text;
  - "same clip" means the same `renames.py#clip_key` as the donor's own
    path;
  - "same English" means the mod's text equals the donor's master text,
    or the English of the `said.tsv` row keyed by the donor's topic and
    id (a twin uses its male line's key).

  The rule applies in two cases:
  - (a) The line has no partner by id.
  - (b) The line is paired by id, its English differs from the
    partner's, and no `said` row of the partner covers it (`CHANGED_STRING`
    today). The partner itself is never a donor.

  A mod line never plays an `F` path, since the English game has none,
  so a donor is always a male or unsplit line. Its twin comes with it as
  the female half.
- D2. Text only. The mod line keeps its id, topic, filters, speaker
  fields, result script and quest flags. For case (b), the partner's
  flags and literals still come by id, as now. Script literals keep
  their own entries. Inherited text wins over voiced text
  (`Generator.voice`): core's `voice-text` holds a clip's owners to one
  text, so the two differ only when that check already fails.
- D3. Agreement. Group the donors' lines by their effective audience:
  any sex, PcSex 0 or PcSex 1. This counts a vanilla PcSex filter too
  (`#halves` returning `pc_sex=None` means only that core added no
  filter). Within each group, every donor must give the same Spanish.
  Split donors must also give the same twin sound rule
  (`align.twin_sound`). The build never picks one donor.
- D4. Audience.
  - (a) Donors with no split:
    - A mod line restricted to one sex takes the group for that sex.
    - An unrestricted line takes the single group, when there is only
      one. Its English then says those words to everyone, just as PfP's
      does ("Yes, madame?").
    - Any other mix is refused (R2).
  - (a) Donors split by core, unrestricted mod line: the build
    reproduces the split, placed as `Generator.own_split` places one.
    - The male half keeps the mod's id and gets PcSex 0 in the highest
      free slot.
    - The twin is `align.twin_id(<mod id>)` with PcSex 1.
  - (a) Donors split by core, mod line with `PcSex Equal 0` or `Equal 1`:
    the line takes that half's text and gets no twin. With `Equal 1`, it
    also plays the donor twin's sound, as below.
  - (b) The donors set the audience, not the partner's halves (owner,
    Q4). Over split donors the line splits as in (a): the twin is
    `align.twin_id(<partner id>)`, refused if taken (R5), and a `split`
    row there is redundant. Over unsplit donors, a split partner's
    copies go out deleted, as under an `unsplit` row, and the line takes
    the donors' one text. A split partner over split donors needs their
    twin sound rule. Each half takes its own group's text.
  - Sound, in every case: a female half plays the donor twin's rule
    applied to the mod's path. That means path plus F where the donor
    twin has its own clip, else the male path. The rule holds whether or
    not a clip is published. It replaces, for these lines, the
    published-clip test of `Generator.split`.
- D5. One function decides D1 to D4: `tools/mods/generate.py#clip_donors`,
  which returns the inheritance or raises a refusal. These call it, as
  `own_clip` is shared today:
  - the generator;
  - `generate.mapped_keys`, which adds the D4 twin key;
  - through `mapped_keys`: `esm-reverts`, `load-order`, `mod-coverage`
    and `layer-clash`.

  Its index, the cached property `renames.py#Maps.clip_partners`, is
  built from the parent's resolved live lines. Those come from
  `Maps.parent_state`'s merged topic order, which holds each id's winning
  version, twins included. It is not built from `Maps.parent_files`,
  which are ordered files, nor from `#clip_owners`, which walks those
  files raw. The index is keyed by (clip key, English) and never names
  core.
- D6. Own text is never kept for an inherited string unless an
  `own-text` row covers it (D11).
  - The build records each inherited (key, field), as it records
    `Texts.voiced`. `Texts.unused` reports every own entry on one, even
    a matching one, naming the donors.
  - A `split` row on a line with split donors is redundant, because D4
    makes that split. On a line with unsplit donors it is refused (R7):
    core judged that English not to gender the player.
  - An `unsplit` row keeps a split-donor line whole (DEV-PFP-2).
- D7. A new status, `INHERITED` (`'core, same clip'`), joins
  `generate.RESOLVED` and gets a short name in `tools/mods/strings.py`.
  The strings report row names the donors, so `just ctx` and the checks
  see them.
- D8. Player-sex verdicts (owner, Q2).
  - An inherited line has no verdict row of its own. The mod-layer
    lookup in `tools/checks/player_sex_scan.py` reads each donor's row
    for the matching half, by the donor's topic and id. The row's
    `player_sex_review.py#review_hash` (text and Choice labels, because
    scripts stay the mod's) must equal the line's.
  - All applicable donor rows must agree. Otherwise the line is
    unreviewed.
  - A `full-slots` verdict is never inherited without D12's check on the
    line itself.
  - `tools/checks/player_sex.py#mod_pairs` takes a D4 split as an
    accepted pair.
- D9. Prune. `python3 -m tools.mods.generate prune --layer <id>` runs the
  build's D6 logic and deletes exactly what it reports:
  - each redundant field and its `_english` entry;
  - any record left owning nothing, with its `_note`;
  - any topic record left with no lines;
  - each redundant `split` row;
  - the layer's verdict rows of inherited lines.

  It keeps literals, `own-text` lines, and the notes of records that
  still own something, and it lists every kept note. Running it again
  changes nothing.
- D10. Chains. Donors are whatever the parent ships, so a layer on PfP
  would inherit from PfP's lines. Today only a translation layer can be
  a parent:
  - `Maps.parent_plugins` reads `layout.plugin_dirs`;
  - a mod layer declares no plugins (`tools/layout.py`, "declares no
    master and no plugin");
  - `Maps.english_files` holds the masters only.

  So under a mod parent every `Maps` view would silently miss that
  parent's records. C1 makes `Maps` refuse a mod-layer parent loudly
  (PO9). FU1 lifts that refusal, and this index follows it unchanged.
- D11. Opt-out.
  - A layer that deliberately wants other Spanish for a line with donors
    declares an `overrides.tsv` row with change `own-text` and the note
    `<DEV id>: <why>` (docs/checks.md "Notes that cite a deviation"). Its
    `filters` fingerprint pins it to the mod's record. The build then
    keeps the own entry, and D6 and prune pass it by.
  - `Overrides` records each row used only when the build applies that
    change. Today `#check` marks the whole record key used and `#unused`
    checks keys. So an `own-text` row on a line with no donors fails,
    even beside another row of that record.
  - The entry's `_english` still fails as `STALE_OWN` when the English
    changes.
  - Limit: once the clip is published, plan D4 and TOOL-0536 still hold
    the line to the clip's words. A lasting difference needs a core fix
    and a retake.
- D12. Full slots (owner, Q1). A line kept unsplit because no filter
  slot is free carries the player-sex verdict `full-slots`
  (`tools/checks/player_sex_review.py`). It is valid only when all of
  these hold:
  - the line as built occupies every slot index from 0 to
    `align.FILTER_SLOTS - 1`; counting filters is not enough;
  - the line does not test PcSex;
  - the clip on its path is published and says the line's text
    (DEC-0390(4) as amended).

  The scan checks this before `classify` or `mod_scan` can skip the line
  as a PcSex line. So a slot that frees later fails the row again.
  - `player_sex.py#mod_unsplit` today requires a parent split by id, and
    rejects any text that keeps words telling the halves apart. It will
    also take a D4 donor split as the split given up, and accept a valid
    `full-slots` verdict as the one excuse for such words.
  - The `unsplit` row and its fingerprint stay the mod-side record.
  - Hlo_IF083 to Hlo_IF085 (PfP 400128951413329415, 22631196693193331427,
    25213172192161325476) take the verdict. Their notes cite
    DEC-0390(4).
- D13. Cites. `cites` reads keep and table notes already, but
  `tools/checks/cites.py#Entries` holds entry numbers only. It will parse
  each entry's Rule item definitions and fail a cite to a missing item,
  a range with a gap, or a reversed range. A definition is an `(n)` that
  opens the Rule or a sentence. An incidental parenthesis such as
  "(DEC-0265)" is not one.

## Unaffected lines

Only the lines of D1's two cases change. These are untouched and keep
today's rules (own entry, partner, NEW_STRING, plan D4):

- a genuinely new line: new English, or a sound path no parent line
  plays;
- a line with no sound path;
- a reworded line, whose English differs from every candidate donor's,
  even only in format;
- a paired line whose English is its partner's or its `said` row's.

## Refusals

Each refusal names the mod line and every donor id, and counts as a
string refusal (`STRING_REASONS`) where it is one.

- R1. Donors give different Spanish for one audience group
  (`CLIP_PARTNERS`).
- R2. The audience does not fit: unsplit donors whose groups the line
  cannot pick from; split donors mixed with unsplit ones; twin sound
  rules that differ; or, in case (b), a split partner over split donors
  with another twin sound rule (`CLIP_AUDIENCE`).
- R2b. Case (b), a split partner over unsplit donors whose live twin
  (the winning version of each copy) differs from its male half in
  filters other than PcSex, result script or quest flags, or whose
  Choice labels or script literals differ by player sex. Deleting that
  twin would lose behavior or wording, so the line is refused.
  `align._shared_with_twin` ignores literals and is not enough here.
- R3. Split donors, and the mod tests PcSex other than `Equal 0` or
  `Equal 1` (`SPLIT_CLASH`).
- R4. Split donors, no free slot and no `unsplit` row (`SPLIT_FULL`).
- R5. The D4 twin id is taken by a line of the mod or the parent in
  that topic (`CLIP_TWIN_ID`).
- R6. A donor split by speaker sex (DEC-0274). The scan found none.
- R7. A `split` row on a line with unsplit donors.

## Invariants

- I1. No line of D1's cases holds Spanish of its own, except under an
  `own-text` row (D11). Its text comes from the parent alone, and a
  parent edit reaches it on the next build.
- I2. Publishing or deleting a clip never changes an inherited line's
  text or sound path, and never fails its build.
- I3. Inheriting never changes a mod line's filters, script, quest
  flags or id, except for D4's PcSex filter and twin, which
  `esm-reverts` excuses as `sex-split`.
- I4. Each player sex hears and reads the half whose words fit them.
  The one exception is a valid `full-slots` line (D12), whose published
  clip speaks for it.

## Proof obligations

These are fixture tests in `tests/test_mod_voice.py` (text) and
`tests/test_mod_layer.py` (splits and checks).

- PO1. A new line on a donor's clip with its English takes the donor's
  text and stays `INHERITED`, with and without the clip published. Both
  ids survive.
- PO2. An edit of the donor's Spanish reaches the mod line with no layer
  change.
- PO3. Agreeing donors in two topics are accepted. Disagreeing donors
  are refused (R1), naming both. A line with other English, or with no
  path, is unmatched and keeps today's rule.
- PO4. A donor's said row matches the mod's English (E3). The donor's
  master text matches whatever its said row says (commit 557cc2bb).
- PO5. Splits.
  - An unrestricted line over split donors makes the male half (mod id,
    PcSex 0) and the twin `<id>F` (PcSex 1). The twin plays path plus F
    or the male path by the donor twin's rule, before and after
    publication.
  - A `PcSex 1` line takes the female text and the donor twin's sound.
  - A native-PcSex donor is matched by its group.
  - R2 to R5 are refused, and an `unsplit` row lifts R4.
  - The mod's other filters, script and flags are unchanged.
- PO6. An own entry on an inherited string is a problem, even a
  matching one. Prune deletes the field and `_english` and keeps
  literals, kept notes and `own-text` lines. It drops an emptied record
  and a redundant `split` row, and changes nothing on a second run. R7
  is refused.
- PO7. Checks on the result.
  - `mapped_keys` holds the D4 twin.
  - `load-order` proves the order.
  - `esm-reverts` counts `sex-split`.
  - `mod_pairs` accepts the pair.
  - The scan reads the donor verdict only under a full review-hash match
    and agreeing donors, and asks again after the donor's text or the
    line's Choice labels change.
- PO8. Expansion Delay builds byte-identical before and after.
- PO9. The donor index reads the parent's live state. A donor
  re-recorded in a later parent file wins. A twin replaced or deleted on
  its own, separately from its male line, is seen as such. A deleted
  donor is no donor. `Maps` refuses a mod-layer parent. A two-deep chain
  test waits for FU1, since the fixtures (`mod_fixture`) build one mod
  layer on core.
- PO10. Opt-out.
  - An `own-text` row keeps the entry, with no D6 problem, and prune
    leaves it.
  - Beside a `drop-filter` row on the same record, it still fails as
    unused when the line has no donors.
  - With no live DEV entry it fails, and with changed English it fails
    as stale.
  - Once the clip is published, the clip's words win.
- PO11. Case (b): a moved line with the donor's English inherits before
  and after publication. A split partner's halves take their groups'
  texts. An unsplit partner over split donors splits, with twin
  `<partner id>F`, and its own `split` row is pruned. A split partner
  over unsplit donors is kept whole: its copies are deleted, and
  `mapped_states`, `topic_order`, `esm-reverts` and `mod_pairs` count
  that as they count an `unsplit` row, with no doubled pair row. R2b
  refuses a twin replaced on its own by a later parent file with its own
  script, and one whose Choice labels differ. A split partner over donors
  with another twin sound rule is refused.
- PO12. `full-slots` is checked as follows.
  - It passes on a line occupying slots 0 to 5 whose published clip
    says its text.
  - It fails with a slot index missing (even at six filters), after a
    slot frees, on a PcSex line, or with no published clip.
  - `mod_unsplit` passes a D4 donor-split line kept whole under a valid
    verdict, and fails it without one. This extends the existing
    unsplit test.
- PO13. `cites` passes `DEC-0390(4)` and fails a missing item, a range
  with a gap and a reversed range. It ignores "(DEC-0265)" as a
  definition, and it checks a note column of a table file.

## Out of scope

- OOS1. Matching by English alone, without a clip (RI1).

## Commit progress

The commits land in the order listed. Every commit passes
`just precommit`.

- [x] C4. feat(checks): mark a line kept unsplit for want of a slot, and
  check sub-rule cites (D12 without donor splits, D13, PO12, PO13).
  - The orchestrator amends DEC-0390(4) in the same commit: an exception
    for a voiced six-slot line whose published clip already speaks for
    it, keeping the clip's words. DEC-0399's text-wins rule is untouched
    elsewhere.
  - DEV-PFP-2 is amended to say so.
  - The three pfp rows become `full-slots`, citing DEC-0390(4).
  - Every dead cite the sharper check finds is fixed in this commit.

  It lands first because it stands alone and C2 needs it. The Imperial
  lines are one line today, so the verdict holds already.
- [x] C1. feat(mods): a new mod line takes the Spanish of the parent's
  lines on its clip with its English.
  - Covers D1(a), D2, D3, D4 without splits, D5 to D11; R1, R2 and R6.
  - Lines with split donors keep today's path until C2.
  - Refuses a mod parent.
  - Prunes the E1 entries and their verdict rows.
  - PO1 to PO4, PO6 to PO10 without splits.
  - Measures generate's time on pfp before and after (best of three
    `python3 -m tools.mods.generate build --layer pfp`). It must stay
    within noise; the numbers go in the body.
  - The orchestrator writes the TOOLING entry and its DIGEST line, and
    narrows TOOL-0536 to lines with no donor.
- [x] C2. feat(mods): reproduce core's player-sex split on such a line.
  - Covers D4 splits, R3 to R5, R7 and D12's `mod_unsplit` part.
  - Prunes the 51 redundant `split` rows and their twin entries.
  - Gives Hlo_IF083 to Hlo_IF085 `unsplit` rows (DEV-PFP-2).
  - Amends DEV-PFP-3 and trims DEV-PFP-13.
  - Runs `just sweep-player-sex` on pfp for what remains unreviewed.
  - PO5, PO7 and PO12 with splits, and the time again.
  - The body lists the records changed beyond the request: the 18 twin
    texts and the twins now on core's `F` clips. The orchestrator amends
    the TOOLING entry.
- [x] C3. feat(mods): the same rule for a line paired by id
  (D1(b), D4(b)).
  - Prunes the 92 E5 entries.
  - PO11, and the time again.
  - The orchestrator amends the TOOLING entry.

## Follow Up

- FU1. Let a mod layer be a parent. `Maps.parent_plugins` takes the mod
  ancestor's built plugin (`generate.read_built`), and the English side
  takes its pinned source. Then C1's refusal goes.
- [ ] FU2. Time `python3 -m tools.mods.generate build --layer pfp`, best
  of three, at dfc37826 and after each of C1, C2 and C3, once the owner
  says the machine is idle.
- [x] FU3. `tools/mods/batch.py#shown_es` shows an empty Spanish for an
  inherited or voiced string, whose `core_es` is None.

## Owner decisions (2026-11-04)

- Q1. A line left unsplit for want of a slot carries a checked marker
  (D12). DEC-0390(4) is amended as C4 states; the orchestrator writes
  DECISIONS, and the implementer edits DEVIATIONS.md.
- Q2. An inherited line takes its donor's player-sex verdict (D8).
- Q3. Yes: lines paired by id are in the contract (D1(b), C3).
- Q4. A moved line whose partner's split differs from its donors' follows
  the donors (C3, D4(b)). The partner-shape rule would refuse 22 crime
  greetings that today hold their right shape only by 11 `split` and 11
  `unsplit` rows of their own.

## Rejected ideas

- RI1. Match by English alone. The same words from another voice or in
  another topic can need other Spanish. The clip pins the speaker and
  the recording.
- RI2. Pair the line with the donor's id through `Maps.info`. The
  donor's filters, script and flags would replace the mod's, and two
  mod lines on one donor would clash.
- RI3. Drop the published-clip test in `Generator.voice` and let
  `Maps.clip_owners` decide. It leaves out a twin on its male line's
  clip, and an unsplit mod line never reads the `F` path, so the female
  text is lost.
- RI4. A separate check script for redundant entries. It would repeat
  `clip_donors`, while the build's store problems already are the check.
- RI5. Rewrite the entries by hand, as commit 57eee47f did. They drift
  again.
- RI6. Pick one donor when donors disagree. That hides a fault that
  belongs to the parent.
- RI7. A keep-file row for the opt-out. Keep files excuse a finding that
  is no fault, and an `own-text` row changes what the build emits.

## Implementation notes

The first review's constraints, as this plan sharpens them:

- A vanilla PcSex on a donor is not a split, but it is an audience
  (D3, D4).
- Full-slot lines are real (E2).
- Own `split` rows are pruned rather than reconciled. Their twins move
  to core's `F` clips.
- The build is the redundancy check (RI4). Agreement is checked per
  audience group (E4).

The second review: every finding holds, checked against the code, and
each is integrated.

- C3's compatibility rule is in D4(b) and R2.
- `mod_unsplit` and slot indices are in D12.
- The female sound path and native audiences are in D3 and D4.
- Resolved live state, twin replacement and the mod-parent refusal are
  in D5, D10 and PO9.
- Semantic use of an `own-text` row is in D11.
- The full review hash and donor verdict agreement are in D8.
- The DEC-0390(4) amendment and the DEV-PFP-2 amendment are in C4.
- Rule item parsing is in D13.
- Prune idempotence and keeping literals, notes and exception rows are
  in D9 and PO6.
- I1 and I4 are qualified.

I only narrowed one finding. "Preserve native PcSex when assessing
audience" does not refuse an unrestricted line over a donor with one
native group. PfP's English says those words to everyone, and the
Spanish translates the same English (D4(a), 1 line today: "Yes,
madame?").

C4:

- The scan checks `full-slots` on whatever row a line gets, its own or
  an inherited one, so D8's rule needs nothing more in C1.
- `published_texts` reads only the ancestors' provenance. So a root layer
  can never hold the verdict, and a mod line passes only on a parent's
  clip, as DEC-0390(4) says.
- `mod_unsplit`'s new excuse touches no real record until C2, because the
  Hello lines get their `unsplit` rows then.
- DEV-PFP-2 now names Hlo_IF083 to Hlo_IF085 too. At HEAD it named only
  the three Greeting 1 lines.
- To stay under the size caps, DEC-0390(2), (3) and Rejected were
  reworded with the same meaning, and the DIGEST TOOL-0389 line dropped
  its pointer to `tools/tree/markers.py` (TOOLING keeps it).

C1:

- Split and unsplit donors that meet on one line are refused (R2)
  already in C1, not in C2. No pfp line meets such donors.
- E3's 31 counts every line that has a donor reached through `said`.
  22 of them match only through `said`. No `said` match is missed.
- Timing is deferred: the owner said to skip it until the machine is
  idle. C1's subagent and reviewer timed CPU only: `clip_partners` adds
  0.24 s to the 4.26 s of views the build already loads.
- To stay under the size caps, the DIGEST's `just bsa` and TOOL-0546
  lines were reworded with the same meaning. The "Mod plugin" line lost
  "reviewed" and "words kept", which TOOL-0503 and TOOL-0566 still hold.

C2:

- Prune keeps a line's own `full-slots` row, and the scan reads that row
  before any donor lookup. D9 as written would have deleted the
  Hlo_IF083 to Hlo_IF085 exception (a Codex review of C1).
- `donor_verdict` reads the row of the donor's winning plugin, which
  `donor_files` names in the strings report. A file that resolves to no
  plugin leaves the line unreviewed. C1 took the first plugin's row
  (the same Codex review).
- An `own-text` row on a line over split donors is refused
  (`OWN_TEXT_SPLIT`). The twin would otherwise be checked against the
  male clip. `own-text` bypasses only string refusals.
- R5 and R7 are record-level refusals (`CLIP_TWIN_ID`, `SPLIT_ROW`), not
  string refusals.
- `mod_unsplit` skips the "its copy is live" test for donor copies,
  which are core's, and checks instead that the line's own twin id is
  not live.
- Shipped changes: 51 twins of the E2 lines move from the male path to
  its `F` path, and 19 twin texts take core's Spanish. The plan said
  about 18. No male half or other record changed.

C3:

- The tool finds 106 D1(b) lines, not E5's 199, and their 92 own
  entries. 84 have donors of their partner's shape. 11 unsplit partners
  have split donors, and 11 split partners have unsplit donors. The 2
  lines whose English differs from their partner's in format only stay
  out (Q4's decision).
- The 11 split partners over unsplit donors already carried `unsplit`
  rows (DEV-PFP-3), so their female halves shipped DELETED. The female
  halves were never live with the old line, contrary to the first C3
  report. Those rows now repeat the donors' shape, so they are
  redundant like a `split` row (D6), and prune deletes them.
- R2b's refusal is `generate.py#LIVE_TWIN`, a record-level reason. It
  compares the twin's live version with its male line in filters other
  than PcSex, the whole result script and the quest flags. No pfp line
  hits it.
- `mod_pairs` drops the parent's pair row for any line with donors. The
  build's shape wins: either a `donor_twins` row or no pair.
- Prune removed 110 store entries, 97 verdict rows, 11 `split` rows and
  11 `unsplit` rows. The entries are the 92 and 18 twin entries: 11 of
  the own splits and 7 of split partners over split donors.
- Shipped changes: 9 twins of the unsplit partners move to core's `F`
  path, and 2 of them take core's Spanish. No other record changed.
