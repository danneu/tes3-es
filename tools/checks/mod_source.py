"""The `mod-source` check: a mod layer's English source matches its pin.

Plan D3, I5: the build and every check read only a source whose sha256
equals the pin (tools/mods/source.py). A missing file fails with the text
that says how to fetch it. A file with another sha256 fails with the
records it adds, removes or changes against the pin's fingerprints, and the
text table rows those changes make stale. Prints one line per problem, then
`mod-source: N problems, R records`.

Usage: python3 -m tools.checks.mod_source --layer ID
"""
from __future__ import annotations

import argparse
import sys

from tools.layout import Tree, tree
from tools.mods import source as mod_source, table


def problems(layout: Tree, layer: str) -> tuple[list[str], int]:
    """(one line per problem, the pinned record count)."""
    pin = mod_source.pin_of(layout, layer)
    path = layout.source(layer) / pin.file
    if not path.is_file():
        return [f'{path.relative_to(layout.root)} is missing; '
                + mod_source.fetch_text(layout, layer, pin)], len(pin.records)
    sha, found = mod_source.candidate(layout, layer, path)
    out: list[str] = []
    if sha != pin.sha256:
        out.append(f'{pin.file} has sha256 {sha}, the pin {pin.sha256} (version {pin.version})')
    changes = mod_source.changes(pin.records, found)
    out += changes.lines()
    gone = set(changes.removed) | set(changes.changed)
    try:
        rows = table.read(layout.path(layer, 'mod-text'))
    except (table.TableError, OSError) as error:
        return out + [f'text table: {error}'], len(pin.records)
    out += [f'stale row {row.record} {row.field} (line {row.line}): its record changed'
            for row in rows if row.record in gone]
    return out, len(pin.records)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', required=True)
    args = parser.parse_args(argv)
    layout = tree()
    try:
        found, count = problems(layout, layout.layer(args.layer).id)
    except (mod_source.SourceError, OSError, ValueError) as error:
        found, count = [str(error)], 0
    for line in found:
        print(f'mod-source: {line}')
    print(f'mod-source: {len(found)} problems, {count} records')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
