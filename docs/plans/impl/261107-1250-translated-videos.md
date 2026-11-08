# Core ships its spoken videos in Spanish

Status: draft, 2026-11-07. The owner asked for it after a hand-built
Spanish `mw_cavern.bik` played in OpenMW on macOS. Its first two cases
are `mw_cavern.bik` and `mw_intro.bik`.

## Problem

- E1. Some of the game's speech plays only as a video's sound track. The
  `MoonAndStar` script runs `PlayBink "mw_cavern.bik"` (Azura in the
  Cavern of the Incarnate). The engine plays `mw_intro.bik` on a new game
  through the `Movies_New_Game` fallback (Azura, then Jiub on the boat).
  A Spanish clip in `Sound/Vo` changes neither.
- E2. A video's sound track mixes the voice with music and effects.
  Fitting and subtracting the English mp3 left the voice clearly audible
  (tested on `mw_cavern.bik`). Demucs (`htdemucs`, two stems) gave a
  music stem the owner judged good enough.
- E3. OpenMW opens a video with `avformat_open_input` and no forced format
  (`references/openmw/extern/osg-ffmpeg-videoplayer/videostate.cpp`), so
  ffmpeg detects the container from the bytes. A WebM (VP8 + Vorbis)
  saved as `mw_cavern.bik` played in OpenMW 0.51 on macOS. The Windows
  0.51.0 release's `avcodec-62.dll` and `avformat-62.dll` hold the VP8 and
  Vorbis decoders and the Matroska/WebM demuxer, and the Flatpak build
  keeps every decoder and demuxer.
- E4. Only one cavern clip has text today, through `layers/core/voice/unscripted.tsv`
  (TOOL-0598), because the game's data happens to ship the speech as an
  unused mp3 too (`Misc/A2-6_Azura_01.mp3`). The intro has no such mp3,
  and its speech is two speakers' lines.
- E5. The release machine has ffmpeg with libvpx and libvorbis. A finished
  video is about 10 MB, and the owner does not want finished videos in
  git.

## Desired behavior

Core's video part holds each translated video's lines (English, Spanish,
where the English came from, start time, voice). The
owner voices a video line in voice-ui like any line and promotes a take.
`just build` makes each translated video from the original picture, a
music stem it derives from the original sound track, and the promoted
lines. It does that work only when the video's Spanish audio or another
input changed, and core's release ships it. A video until every one of its lines has a
promoted take keeps the original.

## Decisions

- D1. A new core part `video` (`layers/core/video/`, `tools/layout.py
  #PARTS`) holds `videos.tsv` and each video's promoted line clips.
  Nothing in it ships as is, and nothing derived from the game's files is
  committed: the music stem is a build product (D10).
- D2. One `videos.tsv` row per spoken line: video file name, line number,
  start time in seconds, English, Spanish, English source, voice group,
  note. A video's mix settings (its voice loudness target) sit in rows
  of their own or a second table; the implementer picks the shape.
- D3. A line's English source is checked against an outside text where
  one exists (UESP quotes both speeches), as the cavern's was.
- D4. voice-ui shows each video line as an entry of a `Video` bank, keyed
  `Video/<video stem>/<line number>`. Its English audio is the original
  sound track cut at the line's start and the next line's start (music
  included). The row's voice group is the line's default voice: Azura's
  lines use `Misc/a2-6_azura`, Jiub's the group the ship prisoner already
  uses. A line override in `voice-tones` (plan/261106-1602/D1) wins over
  it, through `tools/voice/tones.py#resolve` as for any line.
- D5. Promoting a video line writes its clip into the video part (D1),
  not under `assets/Sound/Vo`, and records its provenance as a promoted
  VO clip's is recorded.
- D6. The cavern's text moves from `layers/core/voice/unscripted.tsv` to `videos.tsv`.
  `Misc/A2-6_Azura_01.mp3` goes back to a skipped clip whose reason names
  the video. Its existing takes, and a promoted one, carry over to the
  video line (PO7).
- D7. `just build` (core) makes `Video/<name>.bik` for each video whose
  every row has a promoted take: the original picture re-encoded as VP8, and
  Vorbis audio mixing the music stem with each promoted clip at its start
  time, raised to the video's voice loudness target and kept under a
  true-peak ceiling (`alimiter` with `level=false`). Container WebM, file
  name the original's. The build fails, naming the line, when a promoted
  clip runs past the next line's start or the video's end.
- D8. Built videos go to core's out folder. A built video keeps a record
  of the digests of its inputs (the original video under MW_DATA, each
  promoted clip, its rows' mix fields) and of the building code, the
  stem's Demucs version included. A build whose record still matches
  keeps the file and does no work for it: no stem, no mix, no encode. The out folder holds exactly the videos D7 currently
  makes: a video that no longer qualifies is removed with its record.
- D9. Core's release and the bundle copy the built videos loose as
  `Video/<name>.bik`, as they copy tracked assets
  (`tools/build/release.py#copy_translation`). The BSA is not involved.
- D10. The build derives a video's music stem from the original sound
  track with Demucs (`htdemucs`, two stems, no random shift), pinned to
  one version, only when the video is to be built (D8). The stem is cached
  under core's tmp folder, keyed by the original video's digest and the
  Demucs version, so a rebuild for a changed clip reuses it. The build
  fails, naming the missing tool, when Demucs is needed and cannot run.

## Invariants

- I1. No finished video and no music stem is committed. The committed
  inputs are the tables and the promoted line clips.
- I2. A record or `said.tsv` stays the only text source for any clip a
  record plays; `videos.tsv` names videos, never `Sound/Vo` clips.
- I3. The built video's picture, length and frame rate are the
  original's; only the sound track differs.
- I4. A build with unchanged inputs does not re-encode a video (D8).

## Proof obligations

- PO1. The `videos` check fails: a row whose video is not in
  `$MW_DATA/Video`, a repeated (video, line), a start past the video's
  end, an empty required field, a voice group with no voice, and a video
  with no loudness target. `spell` and `typography` read the Spanish
  column.
- PO2. A unit test builds a short synthetic two-line video (ffmpeg
  `testsrc` plus a tone, with a fake stem maker): with both lines promoted, the output's
  streams are VP8 and Vorbis, its size, frame rate and frame count are
  the input's, and each clip is audible at its start time. With one line
  promoted, no video is made. A clip that runs into the next line, or
  past the end, fails the build naming that line.
- PO3. A second build with the same inputs reuses the file (no encoder
  run and no stem made); changing a clip, a start time, the loudness
  target, the original video or the building code rebuilds it, and a
  rebuild for a changed clip reuses the cached stem. Unpromoting a line or
  deleting a video's rows removes its built video. These run with fixture
  bytes, a fake stem maker and a fake encoder.
- PO4. voice-ui shows a video line with its English and Spanish, plays
  its English cut, generates from the row's Spanish with the row's
  voice, and promotes into the video part (D5). After an edit to
  `videos.tsv`, the next generate sends the new text. A `voice-tones`
  override on a video line wins over the row's group
  (tests/test_voice_line_choice.py).
- PO6. A release and a bundle hold each built video as `Video/<name>.bik`,
  and none of the music stems or line clips (tests/test_release.py).
- PO7. Moving the cavern (D6) keeps the clip's takes, and a promoted one
  with its bytes and provenance, as the video line's (a fixture test).
- PO5. Both `mw_cavern.bik` and `mw_intro.bik`, built by `just build`
  from promoted takes, play in OpenMW with Spanish voices over the
  original music (owner's in-game check, `PlayBink "<name>" 1`), after the
  hand-built test copy in the game's data folder
  (`/Users/dan/Games/tes3-es/Video/mw_cavern.bik`) is removed, so the check
  plays the built file.

## Out of scope

- OOS1. `mw_end.bik` and the Bloodmoon `bm_*` videos. Once the two cases
  work, each is only table rows.
- OOS3. Real Bink output for the original Morrowind.exe.

## Accepted risks

- AR1. A player's OpenMW built with ffmpeg's VP8 or Vorbis decoder turned
  off plays nothing for a translated video. The three official 0.51
  builds have both (E3).
- AR2. The Demucs stem keeps faint traces of the English voice and dulls
  the music slightly; the owner accepted the cavern's.

## Rejected ideas

- RI1. Committing the finished videos: about 10 MB each, rebuildable from
  smaller inputs.
- RI2. Subtracting the English mp3 from the sound track: the voice stayed
  audible (E2), and the intro has no mp3 to subtract.
- RI3. Changing the scripts to `Say` an mp3 instead of playing the video:
  loses the cinematic and changes game logic.
- RI4. Keying video lines on `Sound/Vo` clips through
  `layers/core/voice/unscripted.tsv`: the intro has none, and the cavern's mp3 is
  never played.

- RI6. Committing the music stems: they derive from the game's own files,
  as the videos do, and each lossless stem is several MB that every redo
  adds to the history again.

- RI7. Making the stem with `demucs-rs` from nixpkgs, which needs no
  Python environment: the owner judged its cavern stem really bad by ear,
  against the Python Demucs stem's passable one.

- RI5. Packing the videos into core's BSA: OpenMW can read a video from
  one, but releases ship loose files (`tools/build/release.py
  #copy_translation`), and loose is what the release already copies.

## Implementation discretion

- The table's exact columns and file shape (D2), the VP8 and Vorbis
  quality settings, and the record's file format and place (D8).

## Commit progress

- [x] C1. feat(video): core's video part holds each spoken video's lines, checked by `videos`
- [x] C2. feat(voice-ui): voice a video's lines in a Video bank, the cavern's takes moved onto its line
- [x] C3. feat(build): `just build` makes each fully voiced video, deriving its music stem, and does no work while its inputs hold
- [x] C4. feat(release): the release and the bundle ship the built videos

## Implementation notes

- 2026-11-08, pivot on the voice's loudness (D2, D7, D8, PO1, PO3): the
  build first brought each video's clips to `mix.tsv`'s `voice_lufs`, the
  integrated loudness of the original's Demucs vocals stem. Measured over
  the speech spans, the whole mix came out 1-3.5 dB quieter in Spanish
  than in English for all seven Bloodmoon videos (loud, compressed tracks
  near -9 LUFS; `bm_endgame` -6.8 LUFS English against -10.3 Spanish),
  while the Azura videos matched within 0.3 dB; the limiter cost only
  0.2-0.3 dB. The owner chose to match what the listener hears: the build
  now sets the clips' gain so the finished mix during the Spanish speech
  is as loud as the original during the English speech (spans found in
  the vocals stem), and `mix.tsv` with its check rule is gone
  (`tools/video/build.py#solve_gain`, TOOL-0601).
