"""Local tooling for generating Spanish voice files with ElevenLabs (`just voice-ui`).

server.py joins the English voice files to their records (catalog.py),
one group per voice bank or Misc family, and serves one page (a Solid app
in web/, which `just voice-ui` builds with Vite):
a character per group by default, candidates per file or per group,
playback, and promotion into the layer's audio part. A candidate is
normalized to its English file's loudness and re-encoded to the game's
format (audio.py); the raw API output stays beside it.

store.py keeps core's character table (tools/voice/characters.py): each
character's voice and each group key's default character (a key is an
opaque string, so finer keys need no format change); and provenance.json, how
every promoted file was made, hand-made ones as `manual`. A file with no
spoken words is marked there with tool "none": it counts as done, and a
file cannot be both marked and promoted. Candidate ids are UUIDv7
strings, so a deleted and regenerated take never reuses a URL, and audio
URLs carry `?v=<created>` against a stale browser cache. A group's
character's voice can be cloned from a sample of the group's English lines,
within ElevenLabs' instant-cloning limits. Every file records the voice that
made it, and a file made with another voice than its character's is shown
as a mismatch. A line speaks with its tone's voice and direction, as its
group's default character or the one it picks (tools/voice/tones.py).
The API key comes from ELEVENLABS_API_KEY or, failing that, `.envrc`,
which git ignores.

Rejected: ElevenLabs dubbing (it translates on its own) and
speech-to-speech (it keeps the source language); a per-NPC voice for now
(the game shares one voice per race and sex); a no-speech file beside the
provenance; dropping wordless files from the catalog (the English is the
shipped audio, and the mark must be reversible); a counter file or integer
candidate ids (reused after a delete); professional voice cloning (30
minutes of audio and a verification step); joining a sample without
re-encoding (mixed frame headers, durations that drift); a browser dialog
for the voice name.
"""
