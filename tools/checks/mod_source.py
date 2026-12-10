"""The `mod-source` check: a mod layer's English source matches its pin.

Plan D3, I5: the build and every check read only a source whose sha256
equals the pin (tools/mods/source.py). A missing file fails with the text
that says how to fetch it. A file with another sha256 fails with the
records it adds, removes or changes against the pin's fingerprints; once
the pin is rewritten, `mod-coverage` names the own strings those changes
make stale (tools/mods/store.py). Each other English file the pin holds
(`tools/mods/source.py#pinned_files`), such as a Lua catalog, must be in
place with its pinned sha256. A text that names the English mod with
a version (`TEXTS`) names the pinned one (TOOL-0616). Prints one line per
problem, then `mod-source: N problems, R records`.

Usage: python3 -m tools.checks.mod_source --layer ID
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

from tools.layout import Tree, tree
from tools.mods import source as mod_source


def texts(layout: Tree) -> list[Path]:
    """The hand-kept texts that name an English mod's version and that no
    release fills from the pin (`tools/mods/release.py#fill`): the README,
    which GitHub shows as it is, and the Nexus Mods description, which the
    owner pastes as it is."""
    root = layout.ordered()[0].id
    return [layout.root / 'README.md', layout.place(root, 'nexus') / 'description.bbcode']


def typed(pin: mod_source.Pin, text: str) -> list[tuple[int, str]]:
    """(line number, version) of each place `text` names the English mod
    with a version after it; the name may be a Markdown or BBCode link."""
    named = re.compile(re.escape(Path(pin.file).stem)
                       + r'(?:\]\([^)\n]*\)|\[/url\])?[ \t]+v?(\d+(?:\.\d+)+)')
    return [(number, match.group(1))
            for number, line in enumerate(text.splitlines(), 1)
            for match in named.finditer(line)]


def stale(layout: Tree, pin: mod_source.Pin) -> list[str]:
    """One line per place a text of `texts` names another version of the
    English mod than the pin's."""
    out: list[str] = []
    for path in texts(layout):
        if not path.is_file():
            continue
        out += [f'{path.relative_to(layout.root)}:{number} names {Path(pin.file).stem} '
                f'{version}, the pin {pin.version}'
                for number, version in typed(pin, path.read_text(encoding='utf-8'))
                if version != pin.version]
    return out


def problems(layout: Tree, layer: str) -> tuple[list[str], int]:
    """(one line per problem, the pinned record count)."""
    pin = mod_source.pin_of(layout, layer)
    path = layout.source(layer) / pin.file
    out = stale(layout, pin)
    try:
        mod_source.pinned_files(layout, layer, pin)
    except mod_source.SourceError as error:
        out.append(str(error))
    if not path.is_file():
        return [*out, f'{path.relative_to(layout.root)} is missing; '
                + mod_source.fetch_text(layout, layer, pin)], len(pin.records)
    sha, found = mod_source.candidate(layout, layer, path)
    if sha != pin.sha256:
        out.append(f'{pin.file} has sha256 {sha}, the pin {pin.sha256} (version {pin.version})')
    out += mod_source.changes(pin.records, found).lines()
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
