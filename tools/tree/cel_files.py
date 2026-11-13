#!/usr/bin/env python3
"""Write the root layer's `.cel` files from its cell-names table.

Usage:
    python3 -m tools.tree.cel_files build [--layer <id>] [--out <dir>]

`build` writes the whole table to `<plugin>.cel` for each plugin of the
root layer, in the layer's out folder, in the bytes of a `.top`
(tools/build/companions.py#companion_bytes), and removes them when the
table has no rows (plan/261112-1826/D1, D3, D6). A table its reader cannot
read fails the build and writes nothing (D4); the `cell-names` gate owns
every other rule. A mod layer is refused: its plugin loads after core's,
so no row could win a key until it has rows of its own (roadmap C2; D2, D9).

Apart from tools/tree/cell_names.py, whose gate reads the English dumps,
because the build runs beside `align`: this module reads only the table (D5),
through tools/tree/cell_table.py (plan/261112-1915/D1).
Prints `cel-files: N .cel files written, R rows each`; exit 1 on a refusal,
each reason on stderr.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tools.build.companions import companion_bytes
from tools.layout import tree
from tools.tree.cell_table import Refused, Row, rows_of

SUFFIX = '.cel'


def build(layer: str | None, out: Path) -> list[Path]:
    """Write `<plugin>.cel` for each plugin of the root layer; the paths
    written."""
    return write(rows_of(layer), layer, out)


def write(rows: list[Row], layer: str | None, out: Path) -> list[Path]:
    """Write `rows` as each plugin's `.cel`, or remove the files when there
    are none; the paths written."""
    data = companion_bytes((row.english, row.spanish) for row in rows)
    written: list[Path] = []
    out.mkdir(parents=True, exist_ok=True)
    for plugin in tree().layer(layer).plugins:
        path = out / f'{plugin.directory}{SUFFIX}'
        if rows:
            path.write_bytes(data)
            written.append(path)
        elif path.exists():
            path.unlink()
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    parser.add_argument('command', choices=('build',))
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    parser.add_argument('--out', type=Path, help="the folder (default: the layer's out)")
    args = parser.parse_args(argv)
    try:
        rows = rows_of(args.layer)
    except Refused as refused:
        for line in refused.lines:
            print(line, file=sys.stderr)
        return 1
    written = write(rows, args.layer, args.out or tree().out(args.layer))
    print(f'cel-files: {len(written)} .cel files written, {len(rows)} rows each')
    return 0


if __name__ == '__main__':
    sys.exit(main())
