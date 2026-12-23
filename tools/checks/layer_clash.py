"""The `layer-clash` check: no two mod layers emit the same record unseen.

Plan D7. Two mod layers that both replace one record (by mapped key,
tools/mods/generate.py#mapped_key) cannot both win: the one that loads
later silently drops the other's change. For a layer, every record it
emits that another mod layer it may load with (tools/layout.py#Tree.installed)
also emits is a clash: one before it that is not of its own ancestry,
whatever its parent, and one of the bundle's set after its own set
(plan/261126-1044/D14), which never sees this one, so this layer's run
judges it. A set's head also judges each two layers of the bundle's set
that its install loads in the other order than the bundle's
(`reversed_pairs`), once, with the pin in that order; its row's layer
names both, `<earlier>><later>` (`pair_name`). A pair both installs load
alike keeps the bundle's verdict. The pair is a
clash when both layers' shipped plugins write it (`shipped`; a key only
the English mods write is their interplay, plan/261113-0850/D7), unless both make the same change to it (`change`: two official
plugins that carry the same stray game settings, say) or a row of the layer's `clash-keep` file (layer, record, also,
pin, note) names that other layer, the record's key and the clash's pin.

The pin (`pin`) is a short fingerprint of what the row judged
(plan/261104-1800/D2): each layer's own change to the record (its mod's
source record, neighbour links aside, and its `overrides.tsv` changes to
it), the mod record each layer maps onto the key, the keys each layer's
build emits for it, and the sex split the parent's line and its halves
make. Inherited wording is not in it. A row's `also` names the other
records its note rests on (`-` for none, else keys joined by `+`), and the
pin binds each of them as it binds the record (`record_payload`); one
neither layer emits pins also by its logic in the parent's load order,
not its wording (`logic`), and a sex split's half by its line
(`rests_on`). When any of that
changes, the row excuses nothing, so the clash fails and is judged again;
the check prints the new pin to write once the note still holds. A
dialogue header is the parent's own record in every mod layer, so it
never clashes. Prints one line per clash, then
`layer-clash: N clashes, K stale (J kept)`.

Usage: python3 -m tools.checks.layer_clash --layer ID
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from typing import Any

from tools.layout import Tree, tree
from tools.mods import generate, merge, source as mod_source
from tools.mods.renames import MapError, Maps, fold, plugin_files
from tools.tree import align, keeps
from tools.tree.literals import sub_script_literals

KEEP_COLUMNS: tuple[str, ...] = ('layer', 'record', 'also', 'pin', 'note')
# The `also` of a row whose note rests on its record alone, and what joins
# the records of one that rests on more (a topic id may hold a comma).
NO_OTHERS = '-'
JOIN = '+'
# What joins the two layers of a pair a set's install reverses, in a row's
# layer column and a clash's other (`pair_name`).
PAIR = '>'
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
    maps = maps or Maps(layout, layer, world=False)
    records = mod_source.load(layout, layer, world=False).records
    out: dict[generate.Key, list[Source]] = {}
    for rec, dial in generate.emitted_source(layout, layer, records):
        if generate.spare(maps, rec, dial):
            continue
        key = generate.mapped_key(maps, rec, dial)
        if key[0] not in ('Header', 'Dialogue'):
            out.setdefault(key, []).append((rec, dial))
    return out


def emitted(layout: Tree, layer: str, maps: Maps | None = None) -> set[generate.Key]:
    """The mapped keys of `sources`."""
    return set(sources(layout, layer, maps))


def shipped(layout: Tree, layer: str) -> set[generate.Key]:
    """The keys the layer's shipped plugin writes, read from the shipped
    records its build wrote (tools/mods/overlay.py#records)."""
    return {generate.emitted_key(rec, dial)
            for rec, dial in generate.with_dialogue(generate.read_shipped(layout, layer))}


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
    each with whether it deletes that key (generate.mapped_states). A world
    record, whose bulk `sources` leaves unread, is read whole from its
    pinned source."""
    out: list[Record] = []
    for rec, dial in found:
        name = mod_source.record_key(rec, str((dial or {}).get('id', '')))
        if rec.get('type') in mod_source.WORLD_FIELDS:
            rec = mod_source.load_records(maps.layout, maps.layer.id, [name])[name]
        out.append({
            'record': name,
            'source': {k: v for k, v in rec.items() if k not in LINKS},
            'overrides': sorted(row.change for row in maps.overrides.of(name)),
            'emits': [[generate.show_key(k), deleted]
                      for k, deleted in generate.mapped_states(maps, rec, dial)]})
    return sorted(out, key=lambda item: str(item['record']))


def rests_on(row: keeps.Row, key: generate.Key, maps: Maps,
             emitted: dict[str, generate.Key]) -> list[generate.Key]:
    """The keys of the records the row's `also` names beyond its own: one
    either layer emits (`emitted`, by its shown key folded), else one of
    the parent's lines or its English masters' and plugins' records. A name
    that is none of these, the row's own record or a repeat fails, so a
    typo never pins nothing."""
    text = row.values[KEEP_COLUMNS.index('also')]
    if text == NO_OTHERS:
        return []
    out: list[generate.Key] = []
    for name in (part.strip() for part in text.split(JOIN)):
        found = emitted.get(fold(name)) or parent_key(maps, name)
        if found is None:
            raise ValueError(f'{row.where()}: also names {name!r}, which neither layer '
                             'emits and the parent does not hold')
        if found == key:
            raise ValueError(f'{row.where()}: also names {name!r}, which the pin '
                             'binds already')
        if found in out:
            raise ValueError(f'{row.where()}: also names {name!r} twice')
        out.append(found)
    return sorted(out)


def parent_key(maps: Maps, name: str) -> generate.Key | None:
    """The key of the parent's record `name` (a shown key), or None: a live
    line of the parent's dialogue, or a record its masters or plugins
    replace whole (merge.flat_key). A half of the parent's sex split is its
    line's key, as the layers' sources key it (`sources`). Only a row that
    names a record neither layer emits reads the masters."""
    kind, _, rest = name.partition(':')
    if kind.lower() == 'dialogueinfo':
        topic, _, rid = rest.rpartition(':')
        found = ('DialogueInfo', fold(topic), fold(rid))
        if found[2] not in maps.parent_lines.get(found[1], ()):
            return None
        for (head_topic, head), chain in maps.parent_dialogue[1].items():
            if head_topic == found[1] and any(fold(rec.get('id')) == found[2]
                                              for rec, _ in chain) and \
                    any(fold(rec.get('id')) == found[2]
                        for rec, _ in maps.copies(head_topic, head)):
                return ('DialogueInfo', head_topic, head)
        return found
    found_rec = inherited(maps, (kind, fold(rest)), any_case=True)
    return merge.flat_key(found_rec) if found_rec is not None else None


def inherited(maps: Maps, key: generate.Key, any_case: bool = False) -> Record | None:
    """The parent's live record on `key`: the last its plugins write, else
    the last its English masters do; None if neither holds it. `any_case`
    matches the record type's spelling case-folded, as a row writes it."""
    if key[0] == 'DialogueInfo':
        found: Record | None = None
        for plugin in maps.parent_plugins:
            for path, records in plugin_files(plugin):
                topic = ''
                for rec in records:
                    if rec.get('type') == 'Dialogue':
                        topic = fold(rec.get('id'))
                    elif rec.get('type') == 'DialogueInfo' and topic == key[1] and \
                            fold(rec.get('id')) == key[2]:
                        found = rec
        return found
    def same(rec: Record) -> bool:
        flat = merge.flat_key(rec)
        return flat is not None and flat[1] == key[1] and (
            flat[0].lower() == key[0].lower() if any_case else flat[0] == key[0])
    for records in ([plugin.records for plugin in reversed(maps.parent_plugins)],
                    [item.records for item in reversed(maps.english_files)]):
        for part in records:
            hits = [rec for rec in part if same(rec)]
            if hits:
                return hits[-1]
    return None


def logic(rec: Record) -> Record:
    """What an inherited record decides, not what it says: its fields but
    the text our translation owns (align.FIELDS), the player-visible
    literals of its scripts, its compiled bytecode and its neighbour links;
    a line's filters as `split_logic` reads them."""
    owned = set(align.FIELDS.get(str(rec.get('type')), ('', []))[1])
    out = {k: v for k, v in rec.items() if k not in owned and k not in LINKS
           and k != 'bytecode'}
    for field in ('text', 'script_text'):
        if field in out and isinstance(out[field], str):
            out[field] = sub_script_literals(out[field], lambda _text: '')
    if rec.get('type') == 'DialogueInfo':
        out['filters'] = split_logic(rec, '')['filters']
    return out


def record_payload(key: generate.Key, earlier: tuple[Maps, dict[generate.Key, list[Source]]],
                   later: tuple[Maps, dict[generate.Key, list[Source]]],
                   judge: Maps | None = None) -> Record:
    """What a pin binds of one record, the clash's own or one a row's
    `also` names: each layer's change to it, the parent's sex split of a
    line and, when neither layer emits it, the logic of the parent's live
    record (`logic`), which then is the one the load order ends on. The
    parent is that of `judge`, the layer whose run judges the clash
    (`later`'s when none is given), as `rests_on` reads it."""
    halves: list[Record] = []
    maps = judge or later[0]
    if key[0] == 'DialogueInfo':
        head = maps.split_line(key[1], key[2])
        if head is not None:
            halves = [split_logic(head, '')] + [split_logic(rec, copied) for rec, copied
                                                in maps.copies(key[1], key[2])]
    out: Record = {'key': generate.show_key(key), 'halves': halves,
                   'earlier': change(earlier[0], earlier[1].get(key, [])),
                   'later': change(later[0], later[1].get(key, []))}
    if key not in earlier[1] and key not in later[1]:
        # Never so for the clash's own record, which both layers emit, so
        # this field leaves the pin of a row with no `also` as it was.
        rec = inherited(maps, key)
        if rec is not None and rec.get('type') in mod_source.WORLD_FIELDS:
            # A mod ancestor's bulk is unread in these maps.
            rec = inherited(Maps(maps.layout, maps.layer.id), key)
        if rec is None:
            raise ValueError(f'{generate.show_key(key)}: neither layer emits it and '
                             'the parent does not hold it')
        out['parent'] = logic(rec)
    return out


def pin(key: generate.Key, earlier: tuple[Maps, dict[generate.Key, list[Source]]],
        later: tuple[Maps, dict[generate.Key, list[Source]]],
        also: list[generate.Key] | None = None, judge: Maps | None = None) -> str:
    """The fingerprint a `clash-keep` row holds for the clash on `key`
    between the layers whose maps and source records are `earlier` and
    `later`, judged in the run of `judge`'s layer (`record_payload`), and
    for each record of `also` the row rests on: each one's
    `record_payload`."""
    payload = record_payload(key, earlier, later, judge)
    if also:
        # Only a row that rests on more records has this field, so the pin
        # of every other row is the one it had before `also`.
        payload['also'] = [record_payload(other, earlier, later, judge) for other in also]
    text = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:PIN_LENGTH]


def judging(kept: keeps.Keeps) -> dict[keeps.Key, keeps.Row]:
    """Each row by its layer and record, folded: the one row that judges a
    clash. Two rows for one clash fail."""
    out: dict[keeps.Key, keeps.Row] = {}
    for row in kept.rows.values():
        if row.key[:2] in out:
            raise ValueError(f'{row.where()}: {out[row.key[:2]].where()} already '
                             f'judges {row.values[0]} {row.values[1]}')
        out[row.key[:2]] = row
    return out


def reversed_pairs(layout: Tree, layer: str) -> list[tuple[str, str]]:
    """(earlier, later) for each two layers of the bundle's set that the
    install of `layer`'s set loads in the other order than the bundle's
    (tools/layout.py#Tree.installed), judged once, in the run of that set's
    head; none for any other layer. A pair both installs load alike keeps
    the bundle's verdict."""
    name = layout.layer(layer).id
    root = layout.root_id
    if layout.head(name) != name or name == root:
        return []
    bundle = {item.id: at for at, item in enumerate(layout.installed(root))}
    here = [item.id for item in layout.installed(name) if item.id in bundle]
    return [(first, last) for at, first in enumerate(here) for last in here[at + 1:]
            if bundle[first] > bundle[last]]


def pair_name(first: str, last: str) -> str:
    """How a row and a clash name a pair `reversed_pairs` gives: both
    layers in load order, joined by `PAIR`."""
    return f'{first}{PAIR}{last}'


def clashes(layout: Tree, layer: str,
            kept: keeps.Keeps | None = None) -> list[tuple[str, generate.Key, str]]:
    """(other layer, key, pin) for each record `layer` and another mod
    layer it may load with (tools/layout.py#Tree.installed, the module
    docstring) both emit and both ship; the pin reads the two in load
    order. A head's run also gives each such record of a pair its set's
    install reverses (`reversed_pairs`), its other named by `pair_name`. A
    clash a row of `kept` judges is pinned with the records the row's
    `also` names."""
    order = [item.id for item in layout.installed(layer)]
    name = layout.layer(layer).id
    maps = Maps(layout, name, world=False)
    mine = sources(layout, name, maps)
    rows = judging(kept) if kept is not None else {}
    out: list[tuple[str, generate.Key, str]] = []
    # A mod ancestor's plugin is the base this layer's English mod changes,
    # as that mod masters the ancestor's, so writing over it is the English
    # order, no clash (plan/261126-1044/D2).
    chain = {item.id for item in layout.ancestry(name)}
    at = order.index(name)
    earlier = [other for other in order[:at] if other not in chain]
    # A layer of the bundle's set that loads after this set never sees it,
    # so this layer's run judges their clashes too (plan/261126-1044/D14).
    later = [other for other in order[at + 1:]
             if layout.head(other) != layout.head(name)]
    pairs = reversed_pairs(layout, name)
    ours: set[generate.Key] = set()
    if earlier or later or pairs:
        # Loaded here, so the siblings share it: both layers' keys and the
        # pins' halves read it.
        maps.parent_dialogue  # noqa: B018
        ours = set(mine) & shipped(layout, name)
    # One loaded maps per parent: each other layer's share its parent's
    # caches, loaded once (FU6: a layer of another parent gets its own).
    kin: dict[str | None, Maps] = {maps.parent: maps}
    # Each other layer's maps, source records and shipped keys, read once.
    loaded: dict[str, tuple[Maps, dict[generate.Key, list[Source]], set[generate.Key]]] = {}

    def of(other: str) -> tuple[Maps, dict[generate.Key, list[Source]], set[generate.Key]]:
        if other not in loaded:
            parent = layout.layer(other).parent
            found = kin[parent].sibling(other) if parent in kin \
                else Maps(layout, other, world=False)
            kin.setdefault(parent, found)
            loaded[other] = (found, sources(layout, other, found), shipped(layout, other))
        return loaded[other]

    def judge(shown: str, key: generate.Key, first: tuple[Maps, dict[generate.Key, list[Source]]],
              last: tuple[Maps, dict[generate.Key, list[Source]]], judging: Maps) -> None:
        if change(first[0], first[1][key]) == change(last[0], last[1][key]):
            return  # both make one change, so neither drops the other's
        row = rows.get((fold(shown), fold(generate.show_key(key))))
        emitted = {fold(generate.show_key(k)): k for k in set(first[1]) | set(last[1])}
        also = rests_on(row, key, judging, emitted) if row is not None else []
        out.append((shown, key, pin(key, first, last, also, judging)))

    for other in earlier + later:
        theirs_maps, theirs, theirs_shipped = of(other)
        first, last = ((theirs_maps, theirs), (maps, mine)) if other in earlier \
            else ((maps, mine), (theirs_maps, theirs))
        for key in sorted(ours & set(theirs) & theirs_shipped):
            judge(other, key, first, last, maps)
    for one, two in pairs:
        if one in {item.id for item in layout.ancestry(two)}:
            continue  # a mod ancestor's plugin is the base, as above
        one_maps, one_src, one_shipped = of(one)
        two_maps, two_src, two_shipped = of(two)
        for key in sorted(set(one_src) & one_shipped & set(two_src) & two_shipped):
            # Judged as the later layer's own run judges a layer before it.
            judge(pair_name(one, two), key, (one_maps, one_src), (two_maps, two_src), two_maps)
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
        found = clashes(layout, name, kept)
        rows = judging(kept)
    except (mod_source.SourceError, generate.GenerateError, MapError, OSError,
            ValueError) as error:
        print(f'layer-clash: {error}')
        print('layer-clash: 1 clashes, 0 stale (0 kept)')
        return 1
    held = KEEP_COLUMNS.index('pin')
    used: set[keeps.Key] = set()
    outgrown: set[keeps.Key] = set()
    left = 0
    for other, key, now in found:
        shown = generate.show_key(key)
        row = rows.get((fold(other), fold(shown)))
        if row is not None and row.values[held] == now:
            used.add(row.key)
            continue
        left += 1
        first, _, last = other.partition(PAIR)
        who = f'in the install of {name}, {first} before {last}: both' if last \
            else f'{name} and {other} both'
        if row is None:
            print(f'layer-clash: {who} emit {shown} (pin {now})')
        else:
            outgrown.add(row.key)
            print(f'layer-clash: {who} emit {shown}, changed since '
                  f'{row.where()} judged it at pin {row.values[held]}: re-judge the clash, '
                  f'and write pin {now} if the note still holds')
    stale = kept.stale(used)
    for row in stale:
        if row.key not in outgrown:
            print(row.stale_line('layer-clash'))
    print(f'layer-clash: {left} clashes, {keeps.summary(len(stale), len(kept))}')
    return 1 if left or stale else 0


if __name__ == '__main__':
    sys.exit(main())
