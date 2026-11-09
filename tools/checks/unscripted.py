#!/usr/bin/env python3
"""The `voice-unscripted` table speaks only for clips no record plays (TOOL-0598).

Each row gives a clip of the English VO tree that no DialogueInfo or
script Say line names its English and Spanish (tools/voice/unscripted.py).
A row is a problem when its path is no file under `$MW_DATA/Sound/Vo`, when
a record or Say line of the layer's plugins plays its clip (that text
belongs in the record and `said.tsv`, DEC-0538; voice-ui already ignores
such a row, tools/voice/ui/catalog.py#build), when another row names the
same clip, or when its english, spanish, english_source or plays field is
empty. A table that will not parse is one problem.

On the root layer, an English clip no record plays is a problem too unless
it has a Spanish clip, a row or a no-speech mark (`unaccounted`). Voice-ui
lists only played clips and rows, so such a clip shows nowhere, yet the
README's bar counts it missing (tools/voice/voice_progress.py#counts).

Without MW_DATA, the check fails whenever it has a clip to look up, as
`bookart` does: it cannot see the tree.

The plugins are the layer's Spanish ones (tools/voice/ui/catalog.py#played_keys),
so the check runs beside `align`.

Usage: python3 -m tools.checks.unscripted [--layer ID]
Prints one line per problem, then
    unscripted: N problems, M rows
Exit 1 on any problem.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

from tools.voice import unscripted
from tools.voice.ui import catalog, store
from tools.voice.voice_progress import audio_paths

REQUIRED: tuple[str, ...] = ("english", "spanish", "english_source", "plays")


def problems(rows: list[unscripted.Row], vo_root: Path | None, played: set[str]) -> list[str]:
    """One line per bad row; `vo_root` None when the English tree is unknown."""
    out: list[str] = []
    if rows and vo_root is None:
        out.append('unscripted: MW_DATA is not set; the check reads the English Sound/Vo tree')
    seen: set[str] = set()
    for row in rows:
        name = f"unscripted: {row.path or '(empty path)'}"
        key = catalog.join_key(row.path)
        if vo_root is not None and not (row.path and (vo_root / row.path).is_file()):
            out.append(f"{name}\n  no such file in the English VO tree ({vo_root})")
        if key in played:
            out.append(f"{name}\n  a record or Say line plays this clip; its text belongs in "
                       f"the record and said.tsv, so delete the row")
        if key in seen:
            out.append(f"{name}\n  another row names the same clip")
        seen.add(key)
        empty = [column for column in REQUIRED if not getattr(row, column)]
        if empty:
            out.append(f"{name}\n  empty {', '.join(empty)}")
    return out


def unaccounted(english: list[str], played: set[str], accounted: set[str]) -> list[str]:
    """One line per English clip no record plays whose join key is not in
    `accounted` (its Spanish clips, rows and no-speech marks)."""
    return [f"unscripted: {path}\n  no record plays it, and it has no Spanish clip, row or "
            f"no-speech mark: give it a voice-provenance entry with tool \"none\" and reason "
            f"\"no record plays it\" (store.Store.mark_skip), or a row to voice it"
            for path in english
            if catalog.join_key(path) not in played and catalog.join_key(path) not in accounted]


def main(argv: list[str] | None = None) -> int:
    from tools.layout import tree
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    try:
        rows = unscripted.read(layout.place(layer, "voice-unscripted"))
    except ValueError as error:
        print(f"unscripted: {error}")
        print("unscripted: 1 problems, 0 rows")
        return 1
    found: list[str] = []
    root = layout.layer(layer).mod is None  # a mod layer counts no bar
    if rows or root:
        data = os.environ.get("MW_DATA", "")
        vo_root = Path(data) / "Sound" / "Vo" if data else None
        plugins = [(plugin.master, directory) for plugin, directory in
                   zip(layout.layer(layer).plugins, layout.plugin_dirs(layer))]
        played = catalog.played_keys(plugins)
        found = problems(rows, vo_root, played)
        if root and vo_root is None and not rows:
            found.append('unscripted: MW_DATA is not set; the check reads the English '
                         'Sound/Vo tree')
        elif root and vo_root is not None:
            provenance = store.read_json(layout.path(layer, "voice-provenance"), {})
            accounted = {catalog.join_key(path) for path in audio_paths(layout.path(layer, "audio"))}
            accounted |= {catalog.join_key(row.path) for row in rows}
            accounted |= {catalog.join_key(path) for path, entry in provenance.items()
                          if isinstance(entry, dict) and entry.get("tool") == store.SKIP_TOOL}
            found += unaccounted(catalog.english_files(vo_root), played, accounted)
    for line in found:
        print(line)
    print(f"unscripted: {len(found)} problems, {len(rows)} rows")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
