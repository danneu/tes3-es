"""Write the built size of each Spanish master into a joined plugin's header.

A core plugin's source header lists its Spanish masters with size 0
(tools/checks/headers.py), since the size changes on every build. OpenMW
compares master names only, but the Construction Set and the vanilla
engine also compare sizes, and warn "One or more plugins could not find
the correct versions of the master files" on a mismatch
(docs/research/1-vanilla-engine/findings.md#f1----construction-set-report-on-release-006).
`just build` runs this on each joined plugin before tes3conv writes it,
against the folder that holds the masters before it already built
(tools/build/outputs.py#plugins). A mod layer's header gets the same sizes
from tools/mods/renames.py#parent_size.

Usage: python3 -m tools.build.master_sizes <joined.json> <built folder>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


class MissingMaster(ValueError):
    """A Spanish master whose built file is not in the out folder."""


def fill(header: dict[str, Any], out: Path) -> int:
    """Set each size-0 master of `header` to its built file's size in
    `out`, and return how many were set."""
    filled = 0
    for master in header.get('masters') or []:
        if master[1] != 0:
            continue
        built = out / str(master[0])
        if not built.is_file():
            raise MissingMaster(f'{built} is missing; it must be built first')
        master[1] = built.stat().st_size
        filled += 1
    return filled


def fill_file(path: Path, out: Path) -> None:
    """`fill` the header of the joined plugin at `path` in place."""
    records: list[dict[str, Any]] = json.loads(path.read_text(encoding='utf-8'))
    if not records or records[0].get('type') != 'Header':
        return
    if fill(records[0], out):
        path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    try:
        fill_file(Path(argv[1]), Path(argv[2]))
    except MissingMaster as error:
        print(f'master_sizes: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
