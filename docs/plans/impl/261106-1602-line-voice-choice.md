# The owner picks the voice a line speaks with

Status: draft, 2026-11-06. Reviewed once, findings folded in. The owner
asked for it during voice review.
They wanted a Jiub retake in the Dark Elf male voice. The line's dropdown
offered only tones, and Generate failed with a 404 because the group's
copied voice ("Jiub 1") was gone from ElevenLabs.

## Problem

- E1. A line's voice is decided in one place: `tools/voice/tones.py
  #resolve` over the config `tools/voice/ui/server.py#State.line_voice`
  returns (plan/261023-0940/I4). That config is the line's group's, or,
  for a bank in `catalog.BORROWING_BANKS` (the vampire bank `v`), the
  race bank its file name codes (`catalog.voice_group`). Nothing lets
  one line speak with another group's voice.
- E2. The row dropdown in `web/src/Bank.jsx#ToneSelect` picks a tone
  (`tones.TONES`). A tone picks a voice only inside the group's own
  config (`tones.tone_config`). A Misc group with no `tones` map has one
  voice, whatever the dropdown says.
- E3. A Misc group that should sound like a bank copies that bank's
  voice fields into its own `voices.json` entry. Misc/chargendock and
  Misc/chargenname did that by hand today (commit 80c4ca75 and the
  working tree). A copy doesn't follow the bank's re-clone. Neither does
  a hand-made voice like "Jiub 1": once deleted in ElevenLabs, its group
  fails on every take.
- E4. Some groups hold lines that different existing characters speak:
  a Misc group with an Imperial male and an Argonian line, and vampire
  lines whose borrowed race the owner may want to choose. Today the
  group's (or the file name's) voice is the only choice.
- E5. A take and a promoted clip already record the voice they were made
  with (`voice_id`, `voice_name` in the candidate metadata and the
  provenance, `server.py#State.generate`). A later change to which voice
  a line uses never touches existing clips.

## Desired behavior

Each line has a voice dropdown in voice-ui. It shows the line's default
voice and lists every group that has a voice: the race/sex banks and the
Misc groups. Picking one saves it for the line, so Generate, a retake and
a batch fill all use it. A group can name another group as its default
voice instead of copying one, and the owner sets that from the group
header. Existing clips are untouched.

## Decisions

- D1. A line's voice override names a group key (`d/m`, `Misc/chargendock`),
  not an ElevenLabs voice ID. The line then speaks with that group's voice,
  under the line's own tone (`tones.tone_config` of the named group). A
  re-clone of the named group's voice carries over to every line that
  names it.
- D2. The override lives in the layer's `voice-tones` table
  (`layers/<layer>/voice/tones.tsv`) as a new `voice` column, beside
  `tone` and `direction`. An empty column means no override. A row with
  all three columns empty is dropped, as today.
- D3. A group's `voices.json` entry may hold `"voice_from": "<group>"`
  instead of its own voice fields. The group then speaks with the named
  group's config, its `tones` map included. Its `note` stays its own.
- D4. A line's voice group is decided in this order: the line's override
  (D1), else the group `catalog.voice_group` gives today (its own, or the
  race bank a vampire line's name codes). Then `voice_from` (D3) is
  followed once from that group.
- D5. The vampire effect stays a property of the line's own group
  (`entry["group"] in BORROWING_BANKS`, as `State.generate` reads it
  today). A vampire line with an override still gets the effect.
- D6. The row dropdown splits in two: tone (as today) and voice. The
  voice dropdown's first option is "auto: <default group>" (no override),
  then every group with a resolvable voice. The group header gets a
  "voice from" dropdown: its own voice, or any bank's.
- D7. Misc/chargendock and Misc/chargenname move to `voice_from`
  (`i/m` and `d/m`), keeping their notes. That drops their copied voice
  fields.
- D8. Every check that a line has a voice follows the resolved choice
  (D4), not the line's original group: `State.generate`'s guard and a
  fill's per-bank voice check (`baseline.py#require_voices`) today read
  the original group's own `voice_id`. A line with a valid override, or
  a group with only `voice_from`, generates and fills.
- D9. A borrowing group (`catalog.BORROWING_BANKS`) has no group-default
  dropdown: its default stays the bank its file names code (TOOL-0593),
  and only its lines' overrides change it.
- D10. A clone's audition takes (`baseline.py#clone`) use only lines
  whose resolved voice is the bank being cloned; a line with an override
  to another group is skipped, and a clone with no such line says so.

## Invariants

- I1. `tones.resolve` stays the one place a line's voice, model, settings
  and direction are decided (plan/261023-0940/I4). Generation, fill, the
  views and the provenance all read it.
- I2. `voice_from` is one hop: its target must have its own voice fields,
  not another `voice_from`. Setting one that would chain or loop is
  refused, and so is a `voices.json` that holds one.
- I3. An override or `voice_from` naming a group with no voice is refused
  when it is set. A table row that names one when read makes that line
  fail to generate with the row's path and group named. It doesn't break
  the other lines.
- I4. No change to a line's voice choice edits a candidate, a clip or the
  provenance (E5).
- I5. The tools never delete an ElevenLabs voice (plan/261023-0940/I5).

## Proof obligations

- PO1. A row with a `voice` column makes `resolve` return the named
  group's voice for the line's tone, and the line's own direction.
- PO2. The `voice-tones` table round-trips: the old three-column table
  reads; a write keeps every column of every row; clearing all three
  drops the row.
- PO3. A group with `voice_from` resolves to its target's voice and
  tones. A chain or a loop is refused at set time and at read.
- PO4. `State.generate` uses the override's voice, also when the line's
  original group has no voice of its own, and for a group with only
  `voice_from` (D8). A vampire line with an override still gets the
  effect (D5), and its take's metadata names the voice used.
- PO5. A batch fill (`tools/voice/baseline.py#fill`) takes a line's
  override voice and fills it when its original group has no voice
  (D8), and counts a bank's lines by their own group, not by the voice
  they borrow.
- PO7. One bad row doesn't hide its siblings (I3): with one line naming
  a group with no voice and a valid sibling, the group view and the
  review queue still list both, the bad line's Generate fails naming its
  path and group, and the sibling generates and fills. Setting an
  invalid choice is refused and leaves the saved one unchanged.
- PO8. The choice is a reference (D1, I4): save a line's override,
  replace the named group's voice, and the next take uses the new voice;
  clear the override and the next take uses the default. The earlier
  candidate, the promoted clip and its provenance are unchanged.
- PO9. A clone of a bank auditions only lines whose resolved voice is
  that bank (D10): with an overridden line among the candidates, the
  voice the audition sends is the cloned one.
- PO6. Manual check in voice-ui: on Misc/chargenname, pick `d/m` for one
  line, Generate, and see the take made with "Dark Elf, male". Switch the
  group header to another bank and see the automatic rows' default
  change with no restart, while the overridden row keeps its choice. The
  vampire bank shows no group-default dropdown (D9).

## Out of scope

- OOS1. Checking that every voice ID in `voices.json` still exists in
  ElevenLabs. It needs an API call per run; a separate follow-up.
- OOS2. A voice per character (NPC id). The game picks a clip by its
  path, and a Misc group is already the unit a unique speaker's clips
  share.
- OOS3. Re-cloning or deleting voices from the dropdown.

## Accepted risks

- AR1. A line whose override names a bank follows that bank's re-clone,
  even if the owner liked the old voice for that line. Existing clips
  keep their recorded voice (I4); only new takes change.

## Rejected ideas

- RI1. A raw ElevenLabs voice ID per line. It pins a line to one clone,
  so a re-clone or a deletion (as "Jiub 1") breaks or strands every line
  that names it. Naming a group gets the same choice with one place to
  fix a voice.
- RI2. Copying a bank's voice fields into a Misc group (today's way). The
  copy goes stale on a re-clone (E3).

## Implementation discretion

- The UI wording and placement of the two dropdowns.
- The API shape of the new write endpoints.

## Commit progress

- [x] C1. feat(voice): resolve a line's voice from its own pick or its group's voice_from, with the API to set both
- [x] C2. feat(voice-ui): pick a line's voice and a group's default voice in voice-ui

## Implementation notes

- The `voice` column is written only while some row names a voice
  (`tools/voice/tones.py#_set_override`), so the committed three-column
  table keeps its form and its diff stays small until a line picks a voice.
- `set_voice_from` keeps a group's own voice fields beside `voice_from`,
  unread while it is set, so switching the group back to its own voice
  loses nothing (D3 says "instead of"; this keeps the same behavior with no
  data loss). Saving a voice (`Store.set_voice`, a clone) drops
  `voice_from`. The D7 migration dropped the two copied entries' fields by
  hand.
- A group that exists but has no voice ID for the line's tone resolves with
  an error, like a missing group, so generate, fill and the views share
  one rule (`tools/voice/tones.py#resolve`).
- PO6 was checked on a second server with this code: on Misc/chargenname
  the rows read "auto: Dark Elf, male"; picking d/m on one row and
  switching the header to Imperial male turned the other rows to
  "auto: Imperial, male" with no restart, and the picked row kept its
  choice; the vampire bank has no "voice from" dropdown. Both were set back
  after. Generate was left to the owner so no credits were spent and no
  take entered review; PO4's tests cover the take's voice.
