## NNN. `original/`, `just unpack` and `just check` are retired (2026-10-19)

Context: DECISIONS 348(5) retires `original/` and `just unpack`; `src/` is
the only source. `original/` held the three upstream plugins (`Espanol -
Morrowind.esp`, `Espanol - Tribunal.esp`, `Espanol - Bloodmoon.esp`).
Two justfile recipes read them. `just unpack` rebuilt `src/` from them and
would have wiped every edit. `just check` diffed `out/` against them with
tes3cmd. After thousands of edits that diff is all noise, and nothing
calls it. No script or test reads `original/`. The `unpack` subcommand of
`scripts/ini_text.py` and the "unpacked plugin directories" help strings
are a different thing: they turn an INI into JSON, or name `src/`.

Decision: `git rm -r original/`; the justfile loses `unpack`, `check` and
the `tes3cmd` variable only `check` used. README drops them from the
layout, workflow and dependency notes and says git history keeps the
upstream plugins (last in fc08b69d). TODO's licence item names the
upstream plugins without a path. The `scripts/rename_topic.py` docstring
says `split.py split` instead of "a fresh unpack".

Rejected: (1) Keeping `original/` read-only as a reference. DECISIONS
348(2) keeps nothing of upstream alive, and a tracked copy invites a tool
to read it again. (2) Moving the plugins to another tracked path, for the
same reason. (3) Keeping `just check` against the plugins in git history.
Parity is now checked against the GOG masters
(`scripts/check_esm_reverts.py`, `scripts/check_cell_stubs.py`), not
against upstream.

Consequences: `src/` cannot be regenerated from anything; git history is
the only way back to the upstream plugins (`git show
fc08b69d:"original/Espanol - Morrowind.esp"`). tes3cmd is an optional
tool for ad hoc inspection only. DECISIONS 348's status line can mark
(5) done.
