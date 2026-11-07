#!/usr/bin/env python3
"""The `voice-unscripted` table speaks only for clips no record plays (TOOL-0598).

Each row gives a clip of the English VO tree that no DialogueInfo or
script Say line names its English and Spanish (tools/voice/unscripted.py).
A row is a problem when its path is no file under `$MW_DATA/Sound/Vo`, when
a record or Say line of the layer's plugins plays its clip (that text
belongs in the record and `said.tsv`, DEC-0538; voice-ui already ignores
such a row, tools/voice/ui/catalog.py#build), when another row names the
same clip, or when its english, spanish, english_source or plays field is
empty. A table that will not parse is one problem. With rows to check and
no MW_DATA, the check fails, as `bookart` does: it cannot see the tree. A
missing table passes.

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
from tools.voice.ui import catalog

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
    if rows:
        data = os.environ.get("MW_DATA", "")
        plugins = [(plugin.master, directory) for plugin, directory in
                   zip(layout.layer(layer).plugins, layout.plugin_dirs(layer))]
        found = problems(rows, Path(data) / "Sound" / "Vo" if data else None,
                         catalog.played_keys(plugins))
    for line in found:
        print(line)
    print(f"unscripted: {len(found)} problems, {len(rows)} rows")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
