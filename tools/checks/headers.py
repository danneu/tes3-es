"""The `headers` check: each Spanish plugin masters the plugins before it.

A translation layer's plugin restates lines an earlier Spanish plugin also
holds, and the last file loaded wins, so a plugin loaded out of order
silently plays the stale copy. The engine refuses a content file whose
master is missing or loads later
(apps/openmw/mwworld/esmloader.cpp#EsmLoader::load), so a header that
lists every Spanish plugin loaded before it turns a wrong order into a
refusal at startup.

For each plugin of the layer, its header masters must be the layer's
English masters (tools/layout.py#Tree.masters) up to the one it
translates, none skipped, then every content file loaded before it: the
ancestry's (tools/layout.py#Tree.content), then the layer's own earlier
plugins. The Construction Set misreads the references of a plugin that
skips one (TOOL-0559). A Spanish master's size is 0 in the source, since
it changes on every build; `just build` writes the built size
(tools/build/master_sizes.py), which vanilla compares. A master's place in
the list is its index for the cell references (`mast_index`), so the
English masters keep their places and the Spanish ones follow them. Each
plugin is a master file (`file_type` Esm) under its `.esp` name: the
Construction Set resolves a reference into a master only when that master
carries the flag (TOOL-0561). Each errata builds
its own header (tools/build/errata.py#errata_header), whose masters
`errata-base` checks (tools/checks/errata_base.py#masters); a mod layer's comes
from its source (tools/mods/generate.py#Generator.header) and keeps its
file type. Its plugin as it ships (tools/mods/generate.py#read_shipped) must
master the English mod's masters, then the parent plugins it names in
load order, then the English mod last at the pin's size, so the engine
refuses it without the English mod or before it (`mod_problems`,
plan/261111-1152/D1, plan/261111-1152/I4).

Prints one line per problem, then `headers: N problems, F plugins`.

Usage: python3 -m tools.checks.headers [--layer ID]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from tools.layout import Tree, tree

# The header file type of every plugin the layer builds.
MASTER = 'Esm'


def problems(names: list[str], english: list[str], spanish: list[str]) -> list[str]:
    """Why a header that lists `names` is not `english` (the English masters
    the plugin loads on, in load order) followed by `spanish` (in load order)."""
    folded = [n.lower() for n in names]
    known = [n.lower() for n in english]
    head = [n for n in folded if n in known]
    out: list[str] = []
    absent = [n for n in english if n.lower() not in head]
    if absent:
        out.append(f'misses the English masters {absent}, which load before it')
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


def header_problems(head: dict[str, Any], english: list[str], spanish: list[str]) -> list[str]:
    """Why the source header `head` breaks a rule: its masters, a Spanish
    master's size or its file type."""
    masters = head.get('masters') or []
    out = problems([str(m[0]) for m in masters], english, spanish)
    folded = {s.lower() for s in spanish}
    out += [f'master {m[0]} has size {m[1]}, not 0'
            for m in masters if str(m[0]).lower() in folded and m[1] != 0]
    if head.get('file_type') != MASTER:
        out.append(f'file_type is {head.get("file_type")}, not {MASTER}')
    return out


def mod_problems(masters: list[list[Any]], english: list[str], parent: list[str], mod: str,
                 size: int) -> list[str]:
    """Why a mod layer's shipped header masters `masters` (name, size) are
    not `english` (the English mod's masters), then some of `parent` (the
    parent plugins in load order), in order, then `mod` at `size`."""
    names = [str(m[0]) for m in masters]
    out: list[str] = []
    if not names or names[-1].lower() != mod.lower():
        out.append(f'does not name the English mod {mod} last')
    elif masters[-1][1] != size:
        out.append(f'master {mod} has size {masters[-1][1]}, not the pin\'s {size}')
    rest = [n.lower() for n in names[:-1]] if names and names[-1].lower() == mod.lower() \
        else [n.lower() for n in names]
    head = [n.lower() for n in english]
    if rest[:len(head)] != head:
        out.append(f'does not start with the English mod\'s masters {english}')
    tail = rest[len(head):]
    order = [n.lower() for n in parent]
    if any(n not in order for n in tail) or tail != sorted(tail, key=order.index):
        out.append(f'lists {names[len(head):len(head) + len(tail)]} after the English masters, '
                   f'not parent plugins in load order {parent}')
    return out


def mod_header(layout: Tree, layer: str) -> list[str]:
    """The problems of a mod layer's shipped header (`mod_problems`)."""
    from tools.checks.check_esm_reverts import header_masters
    from tools.mods import generate, source as mod_source
    source = mod_source.load(layout, layer, world=False)
    head = generate.read_shipped(layout, layer)[0]
    parent = [name for other in layout.ancestry(layer)[:-1] for name in layout.content(other.id)]
    return mod_problems(head.get('masters') or [], header_masters(source.records), parent,
                        source.pin.file, source.pin.size)


def expected(layout: Tree, layer: str) -> list[tuple[Path, list[str], list[str]]]:
    """Each plugin directory of the layer with the English masters it loads
    on (the layer's, up to the one it translates) and the Spanish content
    files loaded before it."""
    item = layout.layer(layer)
    english = [f'{m}.esm' for m in layout.masters(layer)]
    translates = {p.directory: f'{p.master}.esm' for p in item.plugins}
    before = [name for other in layout.ancestry(layer) if other.id != item.id
              for name in layout.content(other.id)]
    out: list[tuple[Path, list[str], list[str]]] = []
    for directory in layout.plugin_dirs(layer):
        own = translates.get(directory.name)
        upto = english[:english.index(own) + 1] if own in english else english
        out.append((directory, upto, list(before)))
        before.append(f'{directory.name}.esp')
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--layer', help='the layer (default: the root layer)')
    args = ap.parse_args(argv[1:])
    layout = tree()
    layer = layout.layer(args.layer).id
    found: list[str] = []
    overlay = layout.layer(layer).overlay
    if overlay is not None:
        found = [f'{overlay}: {why}' for why in mod_header(layout, layer)]
        for line in found:
            print(line)
        print(f'headers: {len(found)} problems, 1 plugins')
        return 1 if found else 0
    plugins = expected(layout, layer)
    for directory, english, spanish in plugins:
        head = json.loads((directory / '00_Header.json').read_text(encoding='utf-8'))[0]
        found += [f'{directory.name}: {why}' for why in header_problems(head, english, spanish)]
    for line in found:
        print(line)
    print(f'headers: {len(found)} problems, {len(plugins)} plugins')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
