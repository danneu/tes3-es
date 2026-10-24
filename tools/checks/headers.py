"""The `headers` check: each Spanish plugin masters the plugins before it.

A translation layer's plugin restates lines an earlier Spanish plugin also
holds, and the last file loaded wins, so a plugin loaded out of order
silently plays the stale copy. The engine refuses a content file whose
master is missing or loads later
(apps/openmw/mwworld/esmloader.cpp#EsmLoader::load), so a header that
lists every Spanish plugin loaded before it turns a wrong order into a
refusal at startup.

For each plugin of the layer, its header masters must be its English
masters (the layer's, tools/layout.py#Tree.masters), then every content
file loaded before it: the ancestry's (tools/layout.py#Tree.content), then
the layer's own earlier plugins. The engine compares names only
(components/esm3/esmreader.cpp#ESMReader::resolveParentFileIndices), so a
Spanish master's size is 0. A master's place in the list is its index for
the cell references (`mast_index`), so the English masters keep their
places and the Spanish ones follow them. The corrections plugin builds
its own header (tools/build/corrections.py#header); a mod layer's comes
from its source (tools/mods/generate.py#Generator.header).

Prints one line per problem, then `headers: N problems, F plugins`.

Usage: python3 -m tools.checks.headers [--layer ID]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from tools.layout import Tree, tree


def problems(names: list[str], english: list[str], spanish: list[str]) -> list[str]:
    """Why a header that lists `names` is not `english` (any English master
    of the layer, in load order) followed by `spanish` (in load order)."""
    folded = [n.lower() for n in names]
    known = [n.lower() for n in english]
    head = [n for n in folded if n in known]
    out: list[str] = []
    if head != [n for n in known if n in head]:
        out.append(f'English masters {head} are out of load order')
    tail = folded[len(head):]
    if folded[:len(head)] != head:
        out.append('a Spanish master comes before an English one')
    want = [n.lower() for n in spanish]
    if tail != want:
        missing = [n for n in spanish if n.lower() not in tail]
        if missing:
            out.append(f'misses {missing}, which load before it')
        extra = [n for n in names[len(head):] if n.lower() not in want]
        if extra:
            out.append(f'lists {extra}, which do not load before it')
        if not missing and not extra:
            out.append(f'lists the Spanish masters out of load order: {names[len(head):]}')
    return out


def expected(layout: Tree, layer: str) -> list[tuple[Path, list[str]]]:
    """Each plugin directory of the layer with the Spanish content files
    loaded before it."""
    item = layout.layer(layer)
    before = [name for other in layout.ancestry(layer) if other.id != item.id
              for name in layout.content(other.id)]
    out: list[tuple[Path, list[str]]] = []
    for directory in layout.plugin_dirs(layer):
        out.append((directory, list(before)))
        before.append(f'{directory.name}.esp')
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--layer', help='the layer (default: the root layer)')
    args = ap.parse_args(argv[1:])
    layout = tree()
    layer = layout.layer(args.layer).id
    english = [f'{m}.esm' for m in layout.masters(layer)]
    found: list[str] = []
    plugins = expected(layout, layer)
    for directory, spanish in plugins:
        head = json.loads((directory / '00_Header.json').read_text(encoding='utf-8'))[0]
        names = [str(m[0]) for m in head.get('masters') or []]
        found += [f'{directory.name}: {why}' for why in problems(names, english, spanish)]
        found += [f'{directory.name}: master {m[0]} has size {m[1]}, not 0'
                  for m in head.get('masters') or []
                  if str(m[0]).lower() in {s.lower() for s in spanish} and m[1] != 0]
    for line in found:
        print(line)
    print(f'headers: {len(found)} problems, {len(plugins)} plugins')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
