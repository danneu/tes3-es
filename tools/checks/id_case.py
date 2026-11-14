"""No two record ids differ only in the case of a letter the engine does
not fold.

The engine lowers A to Z and nothing else when it compares ids
(tools/tree/fold.py#engine_fold), so "Órdenes" and "órdenes" are two ids
to it. Many tools still key an id by `str.lower`, which calls them one.
While no such pair exists the two folds agree on every id, so a tool
that joins one record's id to another's answers as the engine does. This
check holds that: it fails on the first pair, at the record, where the
fix belongs. It does not hold a mention of an id in a table row, a
script or a text: the tool that reads one must fold as the engine does.

It reads the `id` of every record of the layer and of the layers it
loads on, and reports a pair only when the layer itself holds one of the
two.

Usage: python3 -m tools.checks.id_case [--layer ID]
Prints one `id-case: ...` line per pair, then
    id-case: N problems, M ids
Exit 1 on any problem.
"""
from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

from tools.layout import Tree, tree
from tools.tree import shared
from tools.tree.fold import engine_fold


def record_files(layout: Tree, layer: str) -> list[Path]:
    """The JSON files that hold a layer's own records."""
    if layout.layer(layer).mod is not None:
        # A mod layer's store sits flat in its `plugins` part
        # (tools/mods/store.py#home).
        return sorted(layout.place(layer, 'plugins').glob('*.json'))
    found: list[Path] = []
    for directory in layout.plugin_dirs(layer):
        found += sorted(directory.rglob('*.json'))
    return found


def ids_of(data: Any) -> Iterator[str]:
    """The id of every record in a parsed record file."""
    for record in data if isinstance(data, list) else [data]:
        if isinstance(record, dict) and isinstance(record.get('id'), str):
            yield record['id']


def pairs(own: Iterable[tuple[str, str]], below: Iterable[tuple[str, str]]) -> list[str]:
    """One line per id of `own` that another id matches under `str.lower`
    and not under the engine's fold. Each argument yields (id, where);
    `below` holds the ids of the layers `own` loads on."""
    forms: dict[str, dict[str, str]] = defaultdict(dict)
    mine: set[str] = set()
    for source, is_own in ((below, False), (own, True)):
        for name, where in source:
            if name.isascii():
                continue  # the two folds agree on every ASCII id
            forms[name.lower()].setdefault(engine_fold(name), f'{name!r} ({where})')
            if is_own:
                mine.add(name.lower())
    out: list[str] = []
    for lowered in sorted(mine):
        found = forms[lowered]
        if len(found) > 1:
            out.append(f'id-case: {" and ".join(found[key] for key in sorted(found))} '
                       f'differ only in the case of a letter the engine does not fold')
    return out


def layer_ids(layout: Tree, layer: str) -> list[tuple[str, str]]:
    """(id, file) for every record of one layer."""
    out: list[tuple[str, str]] = []
    for path in record_files(layout, layer):
        where = path.relative_to(layout.root).as_posix()
        out += [(name, where) for name in ids_of(shared.parsed(path))]
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or '').splitlines()[0])
    parser.add_argument('--layer', help='the layer (default: the root layer)')
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    own = layer_ids(layout, layer)
    below: list[tuple[str, str]] = []
    for item in layout.ancestry(layer):
        if item.id != layer:
            below += layer_ids(layout, item.id)
    found = pairs(own, below)
    for line in found:
        print(line)
    print(f'id-case: {len(found)} problems, {len(own)} ids')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
