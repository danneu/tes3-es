"""The `layer-clash` check: no two mod layers emit the same record unseen.

Plan D7. Two mod layers that both replace one record of their parent (by
mapped key, tools/mods/generate.py#mapped_key) cannot both win: the one
that loads later silently drops the other's change. For a layer, every
record it emits that an earlier mod layer (tree order) also emits is a
clash, unless a row of the layer's `clash-keep` file (layer, record,
note) names that earlier layer and the record's key. A dialogue header is
the parent's own record in every mod layer, so it never clashes. Prints
one line per clash, then `layer-clash: N clashes, K stale (J kept)`.

Usage: python3 -m tools.checks.layer_clash --layer ID
"""
from __future__ import annotations

import argparse
import sys

from tools.layout import Tree, tree
from tools.mods import generate, source as mod_source
from tools.mods.renames import MapError, Maps
from tools.tree import keeps

KEEP_COLUMNS: tuple[str, ...] = ('layer', 'record', 'note')


def emitted(layout: Tree, layer: str, maps: Maps | None = None) -> set[generate.Key]:
    """The mapped keys of the source records a mod layer's build emits,
    header and dialogue headers aside. A line the parent splits by sex
    counts once, by its own key: its halves come only with it
    (generate.mapped_keys), so a clash on a half is a clash on the line.
    `maps` is the layer's, when the caller has loaded them."""
    maps = maps or Maps(layout, layer)
    records = mod_source.load(layout, layer).records
    return {key for rec, dial in generate.emitted_source(layout, layer, records)
            if (key := generate.mapped_key(maps, rec, dial))[0] not in ('Header', 'Dialogue')}


def clashes(layout: Tree, layer: str) -> list[tuple[str, generate.Key]]:
    """(earlier layer, key) for each record `layer` and an earlier mod layer
    both emit."""
    order = [item.id for item in layout.mods()]
    name = layout.layer(layer).id
    maps = Maps(layout, name)
    mine = emitted(layout, name, maps)
    out: list[tuple[str, generate.Key]] = []
    for other in order[:order.index(name)]:
        # The other layer's maps share this one's parent caches, loaded once.
        out += [(other, key) for key in sorted(mine & emitted(layout, other,
                                                              maps.sibling(other)))]
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', required=True)
    args = parser.parse_args(argv)
    layout = tree()
    try:
        name = layout.layer(args.layer).id
        kept = keeps.read(str(layout.place(name, 'clash-keep')), KEEP_COLUMNS)
        found = clashes(layout, name)
    except (mod_source.SourceError, generate.GenerateError, MapError, OSError,
            ValueError) as error:
        print(f'layer-clash: {error}')
        print('layer-clash: 1 clashes, 0 stale (0 kept)')
        return 1
    used: set[keeps.Key] = set()
    left = 0
    for other, key in found:
        hit = kept.match((other.lower(), generate.show_key(key).lower()))
        if hit is None:
            left += 1
            print(f'layer-clash: {name} and {other} both emit {generate.show_key(key)}')
        else:
            used.add(hit)
    stale = kept.stale(used)
    for row in stale:
        print(row.stale_line('layer-clash'))
    print(f'layer-clash: {left} clashes, {keeps.summary(len(stale), len(kept))}')
    return 1 if left or stale else 0


if __name__ == '__main__':
    sys.exit(main())
