# Voice baseline: generate every spoken line, then review

Status: draft. Settled with the owner in conversation on 2026-10-23
(tones, line tone, grunts, storage, cloning, budget, queue order).

## 1. Problem and evidence

The owner voices lines by hand in `just voice-ui`. For each tone they pick
English clips, join them into a sample, clone a voice, then press Generate
line by line. That does not scale to the whole game. The goal: one command
gives every spoken line a working Spanish clip, and the owner then steps
through the clips they have not heard yet.

- E1. Size. 6,694 voiced files with Spanish text have no clip and no
  no-speech mark: about 240K characters. 6,867 lines sit in the 23
  race/sex banks; 138 sit in 56 Misc groups. Six banks have a voice
  (a/f, a/m, b/m, d/f, n/m, o/f).
- E2. Plan limits (ElevenLabs, read 2026-10-23): Creator tier, 234,751
  characters a month, 30 voice slots with 14 used. The 17 banks with
  no voice need 17 slots; 16 are free.
- E3. v4's cost per character is unmeasured. Three test calls (103
  characters) moved the counter by 39, but the counter may lag.
- E4. The file prefix carries the tone: `Atk`, `bAtk`, `CrAtk`, `Thf`,
  `Int`, `int`, `OP` are combat; `Fle`, `bFle` fear; `Hit` pain; `Hlo`,
  `tHlo`, `bHlo`, `Idl`, `bIdl`, `tIdl`, `Srv`, `Flw` conversation.
  `Hlo` alone is 4,202 lines.
- E5. 194 unvoiced lines have Spanish equal to the English under
  `tools/voice/ui/catalog.py#normalize_voice_text`, mostly `Hit` and
  `CrAtk`. Most are grunts ("Arrgh.", "¡Oomph!"), but some are words:
  h/f/Fle_HF005 "¡No!", d/f/Hlo_DF119 "¿Muthsera?".
- E6. 15 Spanish lines hold bracketed stage directions ("[Gran
  bostezo.]"). Tag models read brackets as delivery, not speech.
- E7. 1,534 unvoiced files are female twins (DEC-0399(3)); none has
  differing texts today.
- E8. A probe on v4 showed seed and stability barely change delivery,
  while audio tags change it a lot. `tools/voice/ui/eleven.py#directed_text`
  already sends a direction ahead of the line.
- E9. `voices.json` holds one voice per group. The d/f voice is an
  "aggro" clone, so its calm lines would come out aggressive.
- E10. One promote in the server
  (`tools/voice/ui/server.py#State.promote`) reruns the progress
  subprocess and, for a twin, rescans and rewrites the plugin JSON
  (`tools/voice/clips.py#move_twins`). At thousands of clips this must
  run once per batch, not per clip.
- E11. Committed clips average about 21 KB; the repo packs to about
  190 MB. A full baseline adds about 140 MB to plain git.

## 2. Decisions

- D1. A tone is a voice plus an optional direction and settings. Each
  bank in `voices.json` maps tone names to `{voice_id, voice_name,
  model_id, settings, direction}`. A bank starts with one cloned voice
  shared by all its tones, each tone adding its direction tag; a tone
  gets its own clone only where the tag is not enough.
- D2. The tone set is `calm`, `aggressive`, `fear`, `pain`. A rule in code
  maps the file prefix to a tone (E4); anything unmapped is `calm`.
- D3. A per-line override table wins over the rule: a new layer part
  `voice-tones`, a TSV beside `voices.json` (clip path, tone,
  direction). Either column may be
  empty. Typing a direction in the UI and generating from it writes the
  override, so a retake and the next batch agree.
- D4. Text equality (E5) only proposes grunts; it never marks one. The
  UI lists a bank's candidates with English playback, and the owner
  gives the grunts a no-speech mark (reason "grunt; keeps the English")
  before filling that bank. An unmarked candidate is filled like any
  line.
- D5. Clips are committed in plain git, no LFS (E11). Each clip's
  provenance entry gains `tone`, the `direction` sent, and `review`:
  `auto` (made by the batch) or `approved` (the owner heard it). A
  promote by hand in the UI writes `approved`. The 243 existing entries
  with tool `elevenlabs` or `manual` become `approved`.
- D6. The review queue is derived, never stored: every clip with
  `review: auto`, plus every stale clip
  (`tools/voice/ui/server.py#voice_stale`) whatever its review.
  Approving sets `approved` and, for a stale clip, records the current
  text as its source text, as keeping the text does today
  (`tools/voice/ui/server.py#State.accept_current_text`); a later text
  change makes it stale again. A voice mismatch stays a UI flag and does
  not enter the queue.
- D7. `just voice-clone <bank>` auto-picks the bank's sample from its
  longest calm clips within the cloning limits
  (`tools/voice/ui/server.py#check_sample_limits`), clones it, writes
  the bank's tones with default directions, and makes one test line per
  tone for the owner to audition. The owner re-clones by hand any that
  sound wrong before filling that bank. With no free slot it stops and
  says so; freeing one is the owner's call (I5, E2).
- D8. `just voice-fill <bank>... [--floor N%]` fills the named banks in the
  order given. For each file with Spanish text, no clip and no no-speech
  mark, it generates one take with the line's tone and promotes it as
  `auto`. It reads the usage counter once at the start; since the counter
  lags (E3), it then counts the characters it sends itself at a bound
  rate (PO2), and stops before the next line would take the total below
  the floor (default 10% of the month). A rerun picks up where it
  stopped. It reports the credits
  per character the counter shows once it catches up.
- D9. The batch calls the server's code in-process; it does not need
  `just voice-ui` running. It runs the progress refresh and the twin
  moves once per bank, not per clip (E10). The twin moves are derived
  from saved state: every run moves the twins of every twin clip in
  the bank, so a rerun with nothing left to generate still finishes a
  killed run's moves.
- D14. The batch publishes a clip by writing its provenance entry
  first and its file second. A file therefore never exists without its
  entry; an entry whose file is missing counts as unfilled, and the
  next run generates it again. The clip file and each plugin file a twin
  move rewrites are written to a temporary file and renamed into place,
  as `tools/voice/ui/store.py#write_json` already does, so a kill
  mid-write leaves the old file or the new one, never a partial one.
- D10. Female twins (E7) are filled with their bank, after its male
  lines. A twin group whose texts differ is skipped and reported, as the
  UI refuses it today.
- D11. The UI gets a Review mode: one clip at a time from the queue
  (D6), with Spanish and English playback and keys for approve, retake
  (optionally with a typed direction, D3), mark no-speech, and skip for
  later. Approve writes provenance at once, so the owner can stop
  anywhere.
- D12. Queue order: suspects first, then by bank and tone. A suspect
  fails a free check: a Spanish-to-English duration ratio far outside
  its bank's norm, a long inner silence, or a near-silent clip. The
  checks run when the batch promotes and are stored with the clip's
  provenance, so the queue does not re-probe audio.
- D13. Progress shows three counts: approved, auto, missing.
  `just voice-progress` prints them; the README bar keeps counting both
  approved and auto clips as ported, with the auto share marked.

## 3. Invariants

- I1. Every provenance entry is one of: a no-speech mark (`tool: none`),
  or a clip (`tool: elevenlabs | manual`) with `review` in
  `{auto, approved}`. A gate in `just check` fails any other shape.
- I2. The batch never overwrites a clip, a no-speech mark, or a voice
  in `voices.json`; it only fills files that have neither.
- I3. Clip state lives in the audio folder and `provenance.json` only.
  There is no queue or progress file; a killed run loses at most the
  takes in flight, and the next run completes its publications and
  twin moves (D9, D14).
- I4. A line's tone and direction come from one function (override, then
  prefix rule, D2–D3). The batch, a UI retake and the provenance all
  read the line's tone from it.
- I5. The tools never delete an ElevenLabs voice. Freeing a slot is the
  owner's call, asked each time.
- I6. Bracketed text is sent only to models that read tags
  (`tools/voice/ui/eleven.py#TAG_MODELS`); a tone on another model is
  refused for lines with a direction or with brackets in the line
  itself. Today `directed_text` refuses only a separate direction.

## 4. Proof obligations

- PO1. Before the first fill, generate the 15 bracketed lines (E6) on
  one bank and hear that v4 performs Spanish tags, not reads them. If it
  reads them, translate the tag to English at send time and record that
  rule here.
- PO2. Before the first fill, send a few known lines on each fill
  model, wait for the counter to settle, and set the bound rate (D8) to
  at least the observed credits per character. Until then the bound is
  1 credit per character.
- PO3. Clone and fill one bank end to end (suggest d/m, the largest),
  review a sample, and adjust the default directions and the suspect
  thresholds before the next bank.
- PO4. Unit tests, with the API stubbed, extending the existing voice
  tests where they already cover the area:
  - an override beats the prefix rule, and an unmapped prefix is `calm`
    (I4);
  - equality proposes "¡No!" but marks nothing (D4);
  - migration turns existing entries `approved`, and the gate fails a
    clip with no `review` (D5, I1);
  - a run killed after an entry but before its file is completed by a
    rerun that generates that clip again (D14);
  - a run killed after its clips but before the twin moves is completed
    by a rerun that generates nothing (D9, I3);
  - a write that fails midway leaves the old clip or plugin file whole
    (D14);
  - a run never overwrites a clip, a no-speech mark or a voice (I2);
  - the run stops before the floor when the counter has not moved (D8);
  - approving an auto or stale clip removes it from the queue, and a
    later text change brings it back (D6);
  - the three progress counts (D13);
  - a non-tag model refuses bracketed line text (I6).

## 5. Out of scope

- OOS1. The 56 Misc groups (138 lines): each is a named character and
  gets a voice by hand, as today.
- OOS2. Splitting `Hlo` greetings by disposition filter into rude and
  friendly tones. The override table covers single lines for now.
- OOS3. Speech-to-text checks on each clip; they cost credits per clip.
- OOS4. Git LFS. Revisit if the repo nears 1 GB.

## 6. Accepted risks

- AR1. A calm clone with a tag may not sell rage or fear. Mitigation: a
  per-tone clone (D1) for the banks where review shows it.
- AR2. Unheard auto clips ship in a release built mid-review. The README
  bar shows how many.
- AR3. The full baseline may take more than one month of credits; the
  floor and resume (D8, I3) spread it out.
- AR4. Cloning every unvoiced bank needs one more slot than is free
  (E2), and extra per-tone clones need more. Voice-clone stops at a
  full account (D7) instead of planning around it; slots are the
  owner's to free (I5).
- AR5. The floor (D8) protects one run only. Spending the counter has
  not yet shown, from a killed earlier run or from takes made in the UI,
  can carry a new run into the reserve. The plan cannot overspend
  (`can_extend_character_limit` is false, so ElevenLabs refuses requests
  once the month is spent); the worst case is using the reserve early.
  Tracking every paid take across runs would need a ledger that
  outlives candidate cleanup, which costs more than the reserve it
  protects.

## 7. Rejected ideas

- RI1. A cloned voice per (bank, tone). Needs 46 to 69 voices against 30
  slots, so a run would have to clone, fill and delete voices bank by
  bank, and every later retake would mean re-cloning.
- RI2. One voice per bank with no tones. Battle and fear lines would
  come out conversational.
- RI3. A model pass that tags every line with a free direction. 6,700
  judgments to trust, and directions drift between twin-like lines.
- RI4. Keeping auto clips out of git until approved. The baseline would
  live on one machine, and a build elsewhere would lack it.
- RI5. Driving the batch over the UI's HTTP API. It would need the
  server running and would repeat the per-clip progress and twin work
  (E10).

## Commit progress

Each commit passes `just check` and carries its TOOLING entry and
DIGEST line (AGENTS.md "How work is organized").

- [x] C7. feat(voice): tones per bank, resolved by prefix rule and
  per-line override, used by generate and the UI (D1–D3, I4, I6)
- [x] C8. feat(voice): review state in provenance, existing clips
  approved, its shape gate and three-way progress (D5, D13, I1)
- [x] C9. feat(voice): propose grunt candidates per bank for the owner
  to mark no-speech (D4)
- [x] C10. fix(voice): publish clips and rewrite plugins for twin moves
  atomically (D14)
- [x] C11. feat(voice): `just voice-clone` auto-samples, clones and
  auditions a bank (D7)
- [x] C12. feat(voice): `just voice-fill` fills banks under a credit
  floor, resumes, and flags suspects (D8–D10, D12, D14, I2, I3)
- [x] C13. feat(voice): review mode in voice-ui serving the derived
  queue (D6, D11, D12)

## Implementation notes

- C7: a bank keeps its base voice at the top level and its `tones` map
  holds only what a tone changes (direction, or its own voice, model or
  settings); `tools/voice/tones.py#tone_config` lays a tone over the
  base. The UI's voice editor and the Misc groups keep working unchanged.
  A bank with no `tones` map speaks every tone with the base voice and no
  direction, so the existing banks sound as before until the owner sets
  directions; voice-clone (D7) writes `DEFAULT_DIRECTIONS`.
- C7: the line's direction box holds its override; an empty box sends the
  tone's direction, so one line cannot ask for no direction while its
  tone has one.
- C7: DIGEST.md sits 2 bytes under its size cap after C7; C8–C13 each
  owe a line, so they must fold into existing lines or something must give.
- C8: the I1 shape rule lives in the `voice-text` gate, which already
  reads the provenance and is in the check set, rather than a new check.
  The 243 existing clips became `approved` by a one-time rewrite of
  provenance.json, not a migration in code.
- C11: `voice-clone` refuses a bank that already has a voice (re-cloning
  is by hand in voice-ui, as D7 says), and its test take per tone is the
  bank's median-length line of that tone. `tools/voice/baseline.py` will
  also hold `fill` (C12).
- C12: takes run three at a time, as the UI's job does; each line's
  credits are reserved before its take is sent, so the floor holds with
  takes in flight. A take that fails still counts as spent. Five failures
  in a row stop the run.
- C12: the suspect checks use `tools/voice/ui/audio.py#silence_profile`
  (ffmpeg silencedetect and volumedetect). The ratio norm is the median of
  the bank's recorded ratios once it has ten, else 1.2, and English lines
  under a second are not judged by ratio. The thresholds are constants in
  `tools/voice/baseline.py` for PO3 to tune.
- C12: concurrent takes exposed a race in
  `tools/voice/ui/audio.py#AudioCache.save` (every thread wrote one
  temporary file); saves are now serialized. The UI's own job had the same
  race.
- C12: `--dry-run` needs neither a key nor a voice, so it can size a bank
  before it is cloned.
- C13: "no speech" in review deletes the clip as `just voice-drop` does,
  then marks the line, since a mark refuses a line that has a clip. A
  retake is a candidate the owner picks by ear, so promoting it writes
  `approved`, as any promote does. The UI waits for the first key or click
  before it autoplays, since browsers refuse sound before one.
- DIGEST.md stays at its size cap after C13; the voice lines were
  shortened to fit each commit's cite, and the next voice entry will need
  room made elsewhere or a higher cap.

## Follow Up

- FU1. Run PO1–PO3 on one bank, then fill the rest in the owner's order.
- FU2. OOS2 if review shows many rude greetings voiced calm.
