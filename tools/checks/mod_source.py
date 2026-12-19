"""The `mod-source` check: a mod layer's English source matches its pin.

Plan D3, I5: the build and every check read only a source whose sha256
equals the pin (tools/mods/source.py). A missing file fails with the text
that says how to fetch it. A file with another sha256 fails with the
records it adds, removes or changes against the pin's fingerprints; once
the pin is rewritten, `mod-coverage` names the own strings those changes
make stale (tools/mods/store.py). Each other English file the pin holds
(`tools/mods/source.py#pinned_files`), such as a Lua catalog, must be in
place with its pinned sha256. Each master the plugin's header lists is at
the size the file it names has (`master_sizes`,
TOOL-0876). Prints one line per problem, then
`mod-source: N problems, R records`.

Usage: python3 -m tools.checks.mod_source --layer ID
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

from tools.layout import Tree, tree
from tools.mods import source as mod_source
from tools.mods.merge import header_master_sizes
from tools.mods.source import Record


def master_sizes(layout: Tree, layer: str, pin: mod_source.Pin,
                 head: Record | None) -> list[str]:
    """One line per master the pinned plugin's header `head` lists at
    another size than the file it names has. A master that another mod
    layer's English mod is gets that layer's pin `size`, read from the
    pin's head alone; any other master, a base game file, the size of the
    file under MW_DATA.
    With no such file the master is skipped: `align` and the build read the
    base game files from MW_DATA and fail without them, while this check
    vouches only for the pinned sources and runs without MW_DATA."""
    owners = {item.mod.lower(): item.id for item in layout.mods()
              if item.mod is not None and item.id != layer}
    data = os.environ.get('MW_DATA', '')
    plugin = f'{pin.file} {pin.version}'
    out: list[str] = []
    for name, size in header_master_sizes([head] if head is not None else []):
        owner = owners.get(name.lower())
        if owner is not None:
            try:
                other = mod_source.pin_head(layout, owner)
            except (mod_source.SourceError, OSError) as error:
                out.append(f'{plugin} lists the master {name}, whose pin cannot be read: {error}')
                continue
            if other.size != size:
                out.append(f'{plugin} lists the master {name} at {size} bytes, the {owner} pin '
                           f'at {other.size} (version {other.version})')
            continue
        path = Path(data) / name
        if not data or not path.is_file():
            continue
        found = path.stat().st_size
        if found != size:
            out.append(f'{plugin} lists the master {name} at {size} bytes, MW_DATA holds it '
                       f'at {found}')
    return out


def problems(layout: Tree, layer: str) -> tuple[list[str], int]:
    """(one line per problem, the pinned record count)."""
    try:
        source = mod_source.read_source(layout, layer, world=False)
    except mod_source.SourceError:
        return diagnose(layout, layer)
    head = next((r for r in source.records if r.get('type') in ('Header', 'TES3')), None)
    pin = source.pin
    return master_sizes(layout, layer, pin, head), len(pin.records)


def diagnose(layout: Tree, layer: str) -> tuple[list[str], int]:
    """A load stops at the first mismatch. Show every change against the
    pin, including the records of a different plugin."""
    pin = mod_source.pin_of(layout, layer)
    path = layout.source(layer) / pin.file
    out: list[str] = []
    try:
        mod_source.pinned_files(layout, layer, pin)
    except mod_source.SourceError as error:
        out.append(str(error))
    if not path.is_file():
        return [*out, f'{path.relative_to(layout.root)} is missing; '
                + mod_source.fetch_text(layout, layer, pin)], len(pin.records)
    sha, found, head = mod_source.candidate(layout, layer, path)
    if sha != pin.sha256:
        out.append(f'{pin.file} has sha256 {sha}, the pin {pin.sha256} (version {pin.version})')
    out += mod_source.changes(pin.records, found).lines()
    out += master_sizes(layout, layer, pin, head)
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
