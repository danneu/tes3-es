"""The `layer-clash` check: no two mod layers emit the same record unseen.

Plan D7. Two mod layers that both replace one record of their parent (by
mapped key, tools/mods/generate.py#mapped_key) cannot both win: the one
that loads later silently drops the other's change. For a layer, every
record it emits that an earlier mod layer (tree order) also emits is a
clash, unless a row of the layer's `clash-keep` file (layer, record, pin,
note) names that earlier layer, the record's key and the clash's pin.

The pin (`pin`) is a short fingerprint of what the row judged
(plan/261104-1800/D2): each layer's own change to the record (its mod's
source record, neighbour links aside, and its `overrides.tsv` changes to
it), the mod record each layer maps onto the key, the keys each layer's
build emits for it, and the sex split the parent's line and its halves
make. Inherited wording is not in it. When any of that changes, the row
excuses nothing, so the clash fails and is judged again; the check prints
the new pin to write once the note still holds. A dialogue header is the
parent's own record in every mod layer, so it never clashes. Prints one
line per clash, then `layer-clash: N clashes, K stale (J kept)`.

Usage: python3 -m tools.checks.layer_clash --layer ID
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from typing import Any

from tools.layout import Tree, tree
from tools.mods import generate, source as mod_source
from tools.mods.renames import MapError, Maps
from tools.tree import keeps

KEEP_COLUMNS: tuple[str, ...] = ('layer', 'record', 'pin', 'note')
# The fields of a source record that are its place among its neighbours,
# not its change: another line's insertion moves them.
LINKS = ('prev_id', 'next_id')
# A pin's length in hex digits: short to copy, long enough never to repeat.
PIN_LENGTH = 16

Record = dict[str, Any]
Source = tuple[Record, Record | None]


def sources(layout: Tree, layer: str, maps: Maps | None = None) -> dict[generate.Key, list[Source]]:
    """The source records a mod layer's build emits, by mapped key, header
    and dialogue headers aside. A line the parent splits by sex counts
    once, by its own key: its halves come only with it
    (generate.mapped_keys), so a clash on a half is a clash on the line.
    `maps` is the layer's, when the caller has loaded them."""
    maps = maps or Maps(layout, layer)
    records = mod_source.load(layout, layer).records
    out: dict[generate.Key, list[Source]] = {}
    for rec, dial in generate.emitted_source(layout, layer, records):
        key = generate.mapped_key(maps, rec, dial)
        if key[0] not in ('Header', 'Dialogue'):
            out.setdefault(key, []).append((rec, dial))
    return out


def emitted(layout: Tree, layer: str, maps: Maps | None = None) -> set[generate.Key]:
    """The mapped keys of `sources`."""
    return set(sources(layout, layer, maps))


def split_logic(rec: Record, copied: str) -> Record:
    """What a line of the parent's sex split decides: its id, the line it
    copies, its filters and its data (speaker sex among them); not its
    words, nor the Spanish cell name a Cell or NotCell filter carries."""
    filters = [{k: v for k, v in f.items() if k != 'id'}
               if f.get('function') in ('Cell', 'NotCell') else f
               for f in rec.get('filters') or []]
    return {'id': rec.get('id'), 'copies': copied, 'filters': filters,
            'data': rec.get('data')}


def change(maps: Maps, found: list[Source]) -> list[Record]:
    """One layer's own change to a record: each source record that maps
    onto it, by pin key, without its neighbour links; the layer's
    `overrides.tsv` changes to it; and the keys its build emits for it,
    each with whether it deletes that key (generate.mapped_states)."""
    out: list[Record] = []
    for rec, dial in found:
        name = mod_source.record_key(rec, str((dial or {}).get('id', '')))
        out.append({
            'record': name,
            'source': {k: v for k, v in rec.items() if k not in LINKS},
            'overrides': sorted(row.change for row in maps.overrides.of(name)),
            'emits': [[generate.show_key(k), deleted]
                      for k, deleted in generate.mapped_states(maps, rec, dial)]})
    return sorted(out, key=lambda item: str(item['record']))


def pin(key: generate.Key, earlier: tuple[Maps, list[Source]],
        later: tuple[Maps, list[Source]]) -> str:
    """The fingerprint a `clash-keep` row holds for the clash on `key`
    between the layers whose maps and source records are `earlier` and
    `later` (the module docstring says what it binds)."""
    halves: list[Record] = []
    if key[0] == 'DialogueInfo':
        maps = later[0]
        head = maps.split_line(key[1], key[2])
        if head is not None:
            halves = [split_logic(head, '')] + [split_logic(rec, copied) for rec, copied
                                                in maps.copies(key[1], key[2])]
    payload = {'key': generate.show_key(key), 'halves': halves,
               'earlier': change(*earlier), 'later': change(*later)}
    text = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:PIN_LENGTH]


def clashes(layout: Tree, layer: str) -> list[tuple[str, generate.Key, str]]:
    """(earlier layer, key, pin) for each record `layer` and an earlier mod
    layer both emit."""
    order = [item.id for item in layout.mods()]
    name = layout.layer(layer).id
    maps = Maps(layout, name)
    mine = sources(layout, name, maps)
    out: list[tuple[str, generate.Key, str]] = []
    earlier = order[:order.index(name)]
    if earlier:
        # Loaded here, so the siblings share it: both layers' keys and the
        # pins' halves read it.
        maps.parent_dialogue  # noqa: B018
    for other in earlier:
        # The other layer's maps share this one's parent caches, loaded once.
        theirs_maps = maps.sibling(other)
        theirs = sources(layout, other, theirs_maps)
        out += [(other, key, pin(key, (theirs_maps, theirs[key]), (maps, mine[key])))
                for key in sorted(set(mine) & set(theirs))]
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', required=True)
    args = parser.parse_args(argv)
    layout = tree()
    try:
        name = layout.layer(args.layer).id
        kept = keeps.read(str(layout.place(name, 'clash-keep')), KEEP_COLUMNS,
                          pinned=('pin',))
        found = clashes(layout, name)
    except (mod_source.SourceError, generate.GenerateError, MapError, OSError,
            ValueError) as error:
        print(f'layer-clash: {error}')
        print('layer-clash: 1 clashes, 0 stale (0 kept)')
        return 1
    # Each row by its layer and record, to name the row a changed clash outgrew.
    rows = {key[:2]: row for key, row in kept.rows.items()}
    used: set[keeps.Key] = set()
    outgrown: set[keeps.Key] = set()
    left = 0
    for other, key, now in found:
        shown = generate.show_key(key)
        hit = kept.match(kept.key(other, shown, now))
        if hit is not None:
            used.add(hit)
            continue
        left += 1
        row = rows.get(kept.key(other, shown, now)[:2])
        if row is None:
            print(f'layer-clash: {name} and {other} both emit {shown} (pin {now})')
        else:
            outgrown.add(row.key)
            print(f'layer-clash: {name} and {other} both emit {shown}, changed since '
                  f'{row.where()} judged it at pin {row.values[2]}: re-judge the clash, '
                  f'and write pin {now} if the note still holds')
    stale = kept.stale(used)
    for row in stale:
        if row.key not in outgrown:
            print(row.stale_line('layer-clash'))
    print(f'layer-clash: {left} clashes, {keeps.summary(len(stale), len(kept))}')
    return 1 if left or stale else 0


if __name__ == '__main__':
    sys.exit(main())
