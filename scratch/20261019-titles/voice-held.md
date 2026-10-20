# Voice gate: held lines (titles brief, 2026-10-19)

None. No record touched by commits 2b6b30a1, 7aff1c46 or 8467255a has a
sound_path that is a key in voice/provenance.json.
scratch/20261019-titles/apply.py refuses such a record before writing.
The hand edits were all Book records, which have no sound path.
