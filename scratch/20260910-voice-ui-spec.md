# Voice UI spec (2026-09-10)

A local web tool for producing the Spanish voice files under `data/Sound/Vo/`
from the English game files, using the ElevenLabs API. Owner decision:
one ElevenLabs voice per voice bank (race + sex) for now; finer-grained
voices (per class, per named NPC) are a later polish pass, so the config
keys must not assume "bank" forever.

Style: typed Python (annotate everything), stdlib only (no new deps), plain
ASCII in all text, Conventional Commits. Do not touch ROADMAP.md,
DECISIONS.md, GUIDELINES.md, README.md or justfile unless this spec says so.

## Facts about the data

- English voice root: `$MW_DATA/Sound/Vo` (justfile exports MW_DATA with a
  default of `/Users/dan/Documents/ThElderScr3IIMoMorrowindGOTYGOG/Data Files`).
  About 6,400 mp3 files; ignore `*.import` sidecars. Layout:
  `<race>/<sex>/<File>.mp3` for a b d h i k n o r w (f|m), plus `ord/`
  (Ordinators, male), `v/` (vampire hit grunts, no speech), `ww/` (3
  werewolf noises, no speech), `Misc/` (336 scripted lines, with subdirs
  such as `Misc/slpr`, `Misc/dagoth`).
- Race letters: a Argonian, b Breton, d Dark Elf, h High Elf, i Imperial,
  k Khajiit, n Nord, o Orc, r Redguard, w Wood Elf.
- All files are mono 44.1 kHz 64 kbps MP3. Spanish output must match.
- Spanish overrides live at `data/Sound/Vo/<same relative path>`; keep the
  original file name casing. `just voice-progress` regenerates the README
  progress bar from the two trees (`scripts/voice_progress.py`).
- Transcriptions: dialogue records with a `sound_path` field.
  English: `tmp/en/{Morrowind,Tribunal,Bloodmoon}.json` (one flat list of
  records per plugin; 183 MB for Morrowind, load once, cache the result).
  Spanish: `src/Espanol - <Plugin>/*_Dialogue/*.json` (one file per topic;
  record `type` is `DialogueInfo`, fields `id`, `sound_path`, `text`,
  `speaker_id`, `speaker_race`, `speaker_class`, `speaker_faction`,
  `data.dialogue_type`). The topic name is the JSON file name after the
  numeric prefix (`0839_Idle.json` -> `Idle`). Later plugins override
  earlier ones for the same record id (order Morrowind, Tribunal, Bloodmoon).
- `sound_path` values are inconsistent: `Vo\Misc\CharGen Cap1.mp3`,
  `vo\d\m\Hlo_DM085.mp3`, `Vo/a/m/Hlo_AM000a.mp3`. Normalize: backslash to
  slash, strip a leading `vo/`, casefold; that is the join key against the
  file tree.
- Scripted lines: `Script` records (`*_Script.json` / `08_Script.json` in
  src, same list in tmp/en) whose `text` has lines like
  `Say "Vo\Misc\bill_intruderalert.wav", "Intruder Alert! Intruder Alert!"`
  (comma optional, case-insensitive `say`). Skip lines whose first
  non-blank char is `;` (comments). Some Say paths are `.wav` while the
  shipped file is `.mp3`: match on the stem, ignoring extension.
- `.envrc` at the repo root contains `ELEVENLABS_API_KEY=...` (possibly
  without `export`). Read `os.environ` first, then fall back to parsing
  `.envrc` for that variable.
- ffmpeg and ffprobe are on PATH with libmp3lame.

## Files to create

    scripts/voice_ui/__init__.py
    scripts/voice_ui/catalog.py     # file tree + record join -> groups
    scripts/voice_ui/eleven.py      # ElevenLabs client (urllib)
    scripts/voice_ui/audio.py       # ffprobe/ffmpeg helpers
    scripts/voice_ui/store.py       # voices.json, provenance.json, candidates
    scripts/voice_ui/server.py      # http.server app, `python3 scripts/voice_ui/server.py`
    scripts/voice_ui/ui.html        # the SPA (single file, vanilla JS + CSS)
    voice/voices.json               # group -> voice config (checked in)
    voice/provenance.json           # promoted file -> how it was made (checked in)
    tests/test_voice_catalog.py     # normalization, grouping, Say parsing

justfile: add, next to `voice-progress`:

    # Local UI for generating and promoting Spanish voice files (ElevenLabs).
    voice-ui:
        python3 scripts/voice_ui/server.py

README.md "Spanish voice acting" section: add two sentences pointing at
`just voice-ui`, `voice/voices.json` and `voice/provenance.json`. Delete
`data/Sound/Vo/Misc/README.md` after copying its voice notes into
`voice/voices.json` as `note` fields on the matching groups (the chargen
files were made by hand before this tool; record them in provenance.json
with `"tool": "manual"` and the voice name from that README).

## Groups

A group is one page in the sidebar and one voice assignment.

- Bank groups: key `a/f` ... `w/m`, `ord`, `v`, `ww`; label like
  `Dark Elf, male`, `Ordinator`, `Vampire (grunts)`, `Werewolf (noises)`.
- Misc groups: key `Misc/<stem-prefix>` where the stem prefix is the file
  stem with a trailing `[ _-]*[0-9]+[a-z]?` removed, casefolded for the key
  (label keeps original casing of the first file seen); files in Misc
  subdirs use `Misc/<subdir>/<stem-prefix>`. Example: `CharGen Cap1.mp3`
  and `CharGen Cap2.mp3` -> `Misc/chargen cap`; `chargenname1..4` ->
  `Misc/chargenname`.
- Each group reports: file count, files with text, files with Spanish audio,
  files with at least one candidate.

Per file: `path` (original-case relative path such as `d/m/Hlo_DM001.mp3`),
`key` (normalized), `group`, `english` (text or null), `spanish` (text or
null), `sources` (list of `{plugin, kind: "info"|"script", id, topic,
speaker_id}`), `duration_en` (seconds, from ffprobe, cached),
`has_spanish` (bool), `voice_id` and `voice_name` (from the file's provenance
entry, null when there is none), `voice_mismatch` (bool: the file has Spanish
audio and its provenance voice_id differs from the group's current voice_id,
either one missing while the other is known included), `candidates` (list, see
below).

Catalog cache: `tmp/voice-catalog.json`, rebuilt when missing or older than
any input (tmp/en/*.json, src dialogue and script files, the file tree
mtime is not reliable; just rebuild on `?rebuild=1` or missing/stale
against the JSON inputs). Durations and English loudness go in
`tmp/voice-audio-cache.json` keyed by path, computed lazily per group with
a thread pool (8 workers), never blocking the UI for the whole corpus.

## voices.json

    {
      "groups": {
        "d/m": {
          "voice_id": "...", "voice_name": "...",
          "model_id": "eleven_multilingual_v2",
          "settings": {"stability": 0.5, "similarity_boost": 0.75,
                       "style": 0.0, "use_speaker_boost": true, "speed": 1.0},
          "note": "free text",
          "cloned_from": {"sample": "<uuid7>", "paths": [...], "created": "..."}
        }
      }
    }

`cloned_from` is written when the voice was cloned from a sample built here,
and is carried through later saves of the group's voice config.

Keys are group keys today; the code must treat the key as an opaque
string (a later pass may add keys like `d/m:noble` or `d/m@speaker_id`).

## provenance.json

    { "d/m/Hlo_DM001.mp3": {"tool": "elevenlabs", "voice_id": "...",
        "voice_name": "...", "model_id": "...", "settings": {...},
        "text": "text that was synthesized", "seed": 123,
        "loudness_target": -19.2, "promoted": "2026-09-10T12:00:00Z",
        "candidate": "0199a1b2-c3d4-7e5f-8a0b-1c2d3e4f5a6b" } }

Manual entries: `{"tool": "manual", "voice_name": "...", "note": "..."}`,
plus `voice_id` when the recorded name matches a voice on the account
(`scripts/voice_ui/backfill_voices.py`, run once).
Sorted keys, 2-space indent, trailing newline, written atomically.

## Candidates

`tmp/voice-candidates/<path without .mp3>/<id>.raw.mp3` (as returned by the
API), `<id>.mp3` (normalized: loudnorm to the English file's integrated
loudness, TP -1.5, LRA 11, then mono 44.1 kHz libmp3lame 64k), `<id>.json`
(the same fields as a provenance entry minus `promoted`, plus `created`,
`duration`). `id` is a UUIDv7 string (RFC 9562: 48-bit unix milliseconds,
version 7, variant 10, the rest random), lowercase and hyphenated, so it is
globally unique and sorts in creation order; ids are never reused, not even
after the whole directory is deleted. Any `<int>.*` triple left by the
earlier numbering scheme is renamed to a fresh id on server start
(`Store.migrate_candidates`), and provenance entries naming a renamed number
are rewritten to the new id. Deleting a candidate removes its three files,
and the directory when it was the last one.

The `candidate` field in candidate metadata, in provenance entries and in
every request body is the id string. Candidate audio URLs carry a
`?v=<created>` cache-buster; the server ignores the query string.

Loudness: measure the English file once with
`ffmpeg -i <en> -af loudnorm=print_format=json -f null -` and parse
`input_i`; fall back to -18.0 if it cannot be measured. Cache it.

## ElevenLabs

Base `https://api.elevenlabs.io`, header `xi-api-key`. Endpoints used:

- `GET /v1/voices` -> `voices[]` with `voice_id`, `name`, `category`
  (premade / cloned / generated / professional), `labels`, `preview_url`,
  `description`. Cache for the server's lifetime; `?refresh=1` refetches.
- `POST /v1/text-to-speech/{voice_id}?output_format=mp3_44100_64`, JSON
  `{"text", "model_id", "voice_settings": {...}, "seed": int|absent}` ->
  audio/mpeg bytes. Surface HTTP errors with the response body text.
- `GET /v1/user/subscription` -> `character_count`, `character_limit`,
  `next_character_count_reset_unix`.
- `POST /v1/voices/add`, `multipart/form-data` (built by hand with
  `eleven.multipart_body`, boundary from `secrets.token_hex`) with the fields
  `name`, `description`, `labels` (a JSON string, `{"project": "tes3-es",
  "group": "<key>"}`), `remove_background_noise` ("true"/"false") and one
  `files` part carrying the mp3 -> `{"voice_id", "requires_verification"}`.
  Instant voice cloning: at most 25 files and 10 minutes of audio, and every
  call consumes a voice slot on the account.

Models to offer in the UI: `eleven_multilingual_v2` (default),
`eleven_v3`, `eleven_flash_v2_5`, `eleven_turbo_v2_5`. Pass `speed` inside
`voice_settings` only when it is not 1.0. Use a random seed per candidate
and record it.

## HTTP API (server.py, 127.0.0.1:8765, JSON unless noted)

    GET  /                          ui.html
    GET  /api/status                {mw_data, has_key, subscription|null, catalog_built}
    GET  /api/groups                [{key, label, kind, files, with_text, with_spanish, with_candidates, voice: config|null}]
    GET  /api/groups/<key>          {key, label, voice, files: [file...]}   (key is URL-encoded; slashes encoded as %2F)
    PUT  /api/groups/<key>/voice    body = voice config; writes voices.json; returns it
    GET  /api/voices[?refresh=1]    ElevenLabs voice list
    POST /api/generate              {path, text?} -> the new candidate; uses the file's group voice;
                                    `text` overrides the Spanish text for this candidate only
    POST /api/generate-missing      {key, only_without_spanish: bool} -> {job_id}; background job,
                                    3 concurrent requests, skips files with no Spanish text
    GET  /api/jobs/<id>             {done, total, failed: [{path, error}], running}
    POST /api/jobs/<id>/cancel
    POST /api/promote               {path, candidate: id} -> copies <id>.mp3 to data/Sound/Vo/<path>,
                                    writes provenance.json, runs scripts/voice_progress.py (same
                                    args as the justfile recipe); returns the file entry
    DELETE /api/candidates          {path, candidate: id}  (a malformed id is a 400)
    DELETE /api/spanish             {path} -> removes data/Sound/Vo/<path> and its provenance entry
    POST /api/samples               {key, paths: [...]} -> {sample: id, duration, paths};
                                    concatenates those English files in that order with 250 ms
                                    of silence between them (anullsrc + the concat demuxer,
                                    re-encoded mono 44.1 kHz 64k) into
                                    tmp/voice-samples/<key with / as _>/<uuid7>.mp3 beside a
                                    <uuid7>.json of {paths, duration, created}. At most 25
                                    files and 10 minutes; over either is a 400.
    GET  /api/samples/<key>         a group's samples, newest first
    DELETE /api/samples             {key, sample: id}  -> the samples that are left
    POST /api/voices                {key, sample, name, description?, remove_background_noise?}
                                    -> uploads the sample to POST /v1/voices/add (instant voice
                                    cloning), then sets the group's voice to the new voice and
                                    records `cloned_from` in it; returns
                                    {group: config, voice: entry|null, voice_id,
                                    requires_verification}
    GET  /audio/en/<path>           English mp3 (Content-Type audio/mpeg, supports Range)
    GET  /audio/es/<path>           Spanish mp3
    GET  /audio/cand/<path>/<id>    candidate mp3 (normalized); the query string is ignored
    GET  /audio/sample/<key>/<id>   voice sample mp3 (a malformed id is a 400)

Errors: JSON `{"error": "..."}` with 4xx/5xx. Paths are validated against
the catalog (no traversal). `ThreadingHTTPServer`. Print the URL on start.

## UI (ui.html)

Single page, no build step, no external resources. Layout:

- Left sidebar: status line (key present, characters used / limit), then
  groups in two sections, "Banks" and "Misc", each row showing label and
  `spanish/text` counts with a thin progress bar; the selected group is
  highlighted; a filter box at the top narrows the list.
- Main pane, group header: label, counts, voice picker (a searchable select
  built from /api/voices, grouped by category; cloned voices first),
  "Preview voice" button (plays `preview_url`), model select, settings
  sliders (stability, similarity, style, speed) and speaker-boost checkbox,
  a note field, Save. Then "Generate candidates for all missing" with a
  character estimate (sum of Spanish text lengths of the files it would
  touch) and a progress bar while the job runs, and a Cancel button.
- File list: one row per file. Columns: path (monospace), English text,
  Spanish text (editable textarea seeded from the record; edits only feed
  the next Generate and are not saved anywhere), a "Play EN" button with
  the English duration, a "Play ES" button (disabled if none) with its
  duration and a "Remove" link, "Generate" button, and the candidate strip:
  one chip per candidate with a short ordinal label (#1, #2 ... by creation
  order; the tooltip carries the full id), Play, duration, a "Promote"
  button, and "Delete". A promoted candidate's chip shows a check. A per-row
  Generate (the button or `g`) plays its new candidate at once through the
  chip's own play path, so `p` can promote it; generate-missing jobs never
  autoplay. Rows with no text
  render greyed with "no text" and no Generate.
- Voice sample bar, above the file list: every row carries a checkbox at the
  left, and the bar shows `n selected, total m:ss` (the sum of `duration_en`)
  with "Select shown" (every row passing the filters), "Clear" and "Build
  sample". The selection lives in memory per group and survives filter changes
  and lazy rendering; changing group drops it. Once a sample exists the bar
  also plays it, shows its duration and line count, offers "Delete sample" and
  opens "Create voice". That opens an in-page modal (no browser dialog) with
  the voice name (default `<group label> clone`), an optional description, a
  "remove background noise" checkbox, what will be uploaded and Cancel/Create:
  Enter submits, Escape cancels, focus lands on the name, the row shortcuts are
  trapped, Create is disabled while the name is empty and while the request is
  in flight, and a failure keeps the modal open with the server's error in it.
  On success the picker takes the new voice and a toast names it; candidates
  are then generated as usual and compared with Play ES.
- Rows with Spanish audio carry a "made with <voice_name>" line under the ES
  button; when `voice_mismatch` is true the line is amber and the row is
  marked. A candidate chip made with another voice gets an amber outline. The
  group header counts `k mismatched`.
- Filters above the list: text search, "missing Spanish only",
  "has candidates only", "voice mismatch only".
- Audio: one shared `Audio` element; clicking Play on another row stops the
  current one; the playing button shows a stop glyph. No browser dialogs
  (no alert/confirm/prompt); destructive buttons use a two-click confirm
  (button text turns into "Sure?" for 3 seconds).
- Keyboard: `j`/`k` move a row cursor, `e` plays English, `s` Spanish,
  `g` generates, `x` toggles the row's sample checkbox, `1`..`9` play the candidate
  with that ordinal, `p` promotes the last played
  candidate.
- Keep the page usable with 600 rows: render rows lazily (IntersectionObserver
  or chunked rendering), poll the job endpoint every 1.5 s while a job runs
  and refresh only the changed rows.
- Plain ASCII in the source; dark-neutral palette; system font; no
  emoji.

## Tests (tests/test_voice_catalog.py)

Pure functions only, no network, no ffmpeg: path normalization (the three
sound_path shapes above map to the same key; `.wav` Say paths match `.mp3`
files), group key derivation (bank, ord, Misc prefixes with the examples
above, Misc subdir), Say-line parsing (comma optional, comments skipped,
case-insensitive), plugin override order for records. Run with
`python3 -m pytest tests/test_voice_catalog.py`.

## Definition of done

- `just voice-ui` starts, prints the URL, `/api/groups` returns about 25
  bank groups plus the Misc groups, and `d/m` has ~610 files nearly all
  with English and Spanish text.
- Generating a candidate for one `b/m` Hello line produces the three files
  under tmp/voice-candidates and the normalized mp3 is mono 44.1 kHz 64k.
- Promoting it writes `data/Sound/Vo/b/m/<File>.mp3`, updates
  provenance.json and the README progress bar.
- Tests pass; existing tests still pass; `just typecheck` unaffected (it
  checks translation records, not Python).
