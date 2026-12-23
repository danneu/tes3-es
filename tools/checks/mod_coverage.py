"""The `mod-coverage` check: a mod layer's own records and plugin are complete.

Plan D7, I1, I3, G2. Over the pinned source, the layer's own records
(tools/mods/store.py) and the built plugin's JSON
(tools/mods/generate.py#built_json):

  store    no own string and no format-reviewed row names a string the
           source lacks, no own string's English fingerprint is stale, and
           none repeats what a donor layer gives without it;
           each file holds its records in the store's canonical order and
           form (tools/mods/store.py#unordered);
  texts    every visible string resolves: ours, the parent partner's while
           its English equals the source's, the partner's for a
           format-only change the review cleared, or a donor layer's; every map lookup the
           generator makes succeeds (tools/mods/generate.py#Texts);
  records  the plugin holds one record per source record, by mapped key
           (one per master for a dialogue the parent renames per master),
           and the two lines of each parent line the layer splits by
           speaker sex (tools/mods/generate.py#speaker_split_keys),
           and nothing else: a DELETED record only where its source record
           is DELETED, and no English id of a topic the parent erases;
  current  the plugin, a draft's placed plugin, the shipped records, the
           refusal report and the strings report are exactly what the
           generator makes now, so each visible string it holds is the
           Spanish it resolves to;
  overlay  the plugin as it ships, on the English mod, writes every record
           the English mod writes, live or as a delete, save the lines of a
           topic it deletes, each cell, reference, path grid, land or
           region the build holds as the mod does, and each other record
           but dialogue the build holds as the mod does that no core plugin
           writes; and it writes no cell, path grid, land or region, and
           none of those other records (tools/checks/mod_coverage.py#uncovered,
           plan/261111-1152/D2, plan/261111-1152/PO1,
           plan/261113-0850/D5).

A draft layer's build refuses records instead of failing: each refusal is
one problem here, and the record is not expected in the plugin (plan I1 of
docs/plans/20261023-pfp-replacement-layer.md).

Prints one line per problem, then `mod-coverage: N problems, R own strings`.

Usage: python3 -m tools.checks.mod_coverage --layer ID
"""
from __future__ import annotations

import argparse
from collections import Counter
import sys
from typing import Any

from tools.build import record
from tools.layout import Tree, tree
from tools.mods import generate, merge, overlay, source as mod_source, store as mod_store
from tools.mods.overlay import WORLD, Key, show
from tools.mods.renames import MapError, Maps

Record = dict[str, Any]


def store_keys(item: merge.File) -> dict[Key, Record]:
    """Every store key a content file writes, live or as a delete, with
    the record that writes it last: a topic, a line under its topic, a
    cell, a reference in its cell by RefNum, a path grid, a flat record."""
    out: dict[Key, Record] = {}
    topic = ''
    number = merge.ref_nums(item)
    for rec in item.records:
        kind = rec.get('type')
        if kind == 'Dialogue':
            topic = merge.fold(rec.get('id'))
            out[('Dialogue', topic)] = rec
        elif kind == 'DialogueInfo':
            out[('DialogueInfo', topic, merge.fold(rec.get('id')))] = rec
        elif kind == 'Cell':
            cell = merge.cell_key(rec)
            out[('Cell', cell)] = rec
            for ref in rec.get('references') or []:
                out[('Reference', cell, *number(ref))] = ref
        elif kind == 'PathGrid':
            out[('PathGrid', merge.grid_key(rec))] = rec
        elif kind not in ('Header', 'TES3'):
            flat = merge.flat_key(rec)
            out[flat if flat is not None else (str(kind), str(rec.get('id', rec.get('grid'))))] = rec
    return out


def unplaced(key: Key, rec: Record) -> Any:
    """A store key's record as the key holds it: a cell's header without its
    references, which have keys of their own; a reference without its
    `mast_index`, which its key already reads."""
    if key[0] == 'Cell':
        return {k: v for k, v in rec.items() if k != 'references'}
    if key[0] == 'Reference':
        return {k: v for k, v in rec.items() if k != 'mast_index'}
    return rec


def uncovered(shipped: list[Record], name: str, english: merge.File,
              built: list[Record], core: frozenset[Key]) -> list[str]:
    """Report missing or redundant overlay records by store key.

    Resolve each reference in its own file before comparing the records.
    An omitted world record must agree with the English mod. A flat
    record may also stay out only if no core plugin writes its key."""
    plugin = merge.plugin_file(name, shipped)
    # The build replays the mod under its name (module doc).
    build = merge.plugin_file(english.name, built)
    theirs = store_keys(english)
    ours = store_keys(plugin)
    held = store_keys(build)
    dropped = {key[1] for key, rec in ours.items()
               if key[0] == 'Dialogue' and merge.deleted(rec)}
    out = [f'{show(key)}: {name} writes it; a mod plugin leaves every cell, path grid, land '
           'and region to its English mod' for key in ours if key[0] in WORLD]
    dialogue = ('Dialogue', 'DialogueInfo')
    out += [f'{show(key)}: {name} writes it as {english.name} does, and no core plugin writes '
            'it; a mod plugin leaves such a record to its English mod'
            for key, rec in ours.items()
            if key[0] not in (*WORLD, *dialogue, 'Reference') and key not in core
            and key in theirs and theirs[key] == rec]
    for key, rec in theirs.items():
        if key[0] == 'DialogueInfo' and key[1] in dropped:
            continue
        if key in ours:
            continue
        if key[0] in dialogue:
            out.append(f'{show(key)}: {english.name} writes it, {name} does not')
        elif key not in held:
            out.append(f'{show(key)}: {english.name} writes it, and neither {name} nor the '
                       'build does')
        # Shared records already match. The store keys above still resolve
        # each reference against its own file's masters.
        elif held[key] is not rec and unplaced(key, held[key]) != unplaced(key, rec):
            out.append(f'{show(key)}: {english.name} writes it, {name} does not, and the build '
                       'holds it otherwise')
        elif key[0] not in WORLD and key in core:
            out.append(f'{show(key)}: {english.name} writes it, {name} does not, and a core '
                       'plugin writes it')
    return out


def record_problems(maps: Maps, source: list[Record], built: list[Record],
                    refused: frozenset[str] = frozenset()) -> list[str]:
    """The source records the plugin lacks by mapped key, the records it
    holds that no source record maps to, and the stubs it must not hold.
    A refused record (by pin key) is not expected; a refusal of the header
    is one of its fields, and the header is always expected."""
    out: list[str] = []
    expected: Counter[generate.Key] = Counter()
    gone: set[generate.Key] = set()
    for rec, dial in generate.with_dialogue(source):
        key = mod_source.record_key(rec, str((dial or {}).get('id', '')))
        if key != 'Header' and key in refused:
            continue
        try:
            for mapped, deleted in generate.mapped_states(maps, rec, dial):
                expected[mapped] += 1
                if deleted:
                    gone.add(mapped)
        except MapError as error:
            out.append(f'{mod_source.record_key(rec, str((dial or {}).get("id", "")))}: {error}')
    # The plugin holds a topic the layer folds into once
    # (tools/mods/generate.py#Generator.place).
    for name in set(maps.folds.values()):
        if expected[('Dialogue', name)] > 1:
            expected[('Dialogue', name)] = 1
    # A parent line the layer splits by speaker sex, and its Female copy.
    expected.update(key for key, _row in generate.speaker_split_keys(maps))
    held: Counter[generate.Key] = Counter()
    for rec, dial in generate.with_dialogue(built):
        key = generate.emitted_key(rec, dial)
        held[key] += 1
        if merge.deleted(rec) != (key in gone):
            out.append(f'the plugin holds {generate.show_key(key)} '
                       + ('DELETED, which its source record is not' if merge.deleted(rec) else
                          'live, which its source record deletes'))
        if (rec.get('type') == 'Dialogue' and not merge.deleted(rec)
                and merge.fold(rec.get('id')) in maps.erased_topics):
            out.append(f'the plugin writes the topic {rec.get("id")!r}, which the parent erases')
    out += [f'the plugin lacks {generate.show_key(k)}' for k in expected - held]
    out += [f'the plugin holds {generate.show_key(k)}, which no source record maps to'
            for k in held - expected]
    return out


def current_problems(made: list[Record], built: list[Record]) -> list[str]:
    """Where the built plugin differs from what the generator makes now."""
    if len(made) != len(built):
        return [f'the plugin holds {len(built)} records, the generator makes {len(made)}; '
                'run the build']
    return [f'record {n} ({rec.get("type")} {rec.get("id", "")}) differs from what the '
            'generator makes; run the build'
            for n, (rec, now) in enumerate(zip(built, made)) if rec != now]


def verified(layout: Tree, layer: str) -> bool:
    """Only a complete build can prove every string resolved. A draft
    still needs the generator to explain refusals and check placement."""
    if layout.layer(layer).draft:
        return False
    try:
        return bool(record.sealed(layout, layer, record.RECORDS).get('generated'))
    except record.StaleBuild:
        return False


@record.one_load()
@mod_source.held()
def problems(layout: Tree, layer: str) -> tuple[list[str], int]:
    source = mod_source.load(layout, layer)
    store = mod_store.read(layout, layer)
    owned = sum(1 for _own in store.owned())
    out: list[str] = [f'store: {line}' for line in mod_store.unordered(store, layer)]
    maps = Maps(layout, layer)
    made: generate.Generated | None = None
    if not verified(layout, layer):
        try:
            made = generate.Generator(layout, layer, maps, source, store).run()
        except generate.GenerateError as error:
            out += str(error).splitlines()
        except MapError as error:
            out.append(str(error))
    refused = frozenset(item.record for item in made.refused) if made is not None else frozenset()
    if made is not None:
        out += made.problems
        out += [f'refused {item.record}: {item.reason}' for item in made.refused]
    try:
        built = generate.read_built(layout, layer)
        if made is not None:
            report = generate.read_refused(layout, layer)
            listed = generate.read_strings(layout, layer)
    except generate.GenerateError as error:
        return out + [str(error)], owned
    out += record_problems(maps, source.records, built, refused)
    try:
        english, size = overlay.english_file(layout, layer, source)
        core = overlay.core_keys(maps.parent_files)
        shipped = overlay.records(built, english, size, core)
    except overlay.OverlayError as error:
        out.append(str(error))
    else:
        # A draft's refused record is one problem already, its refusal.
        kept = merge.File(english.name, english.masters, [
            rec for rec, dial in generate.with_dialogue(english.records)
            if mod_source.record_key(rec, str((dial or {}).get('id', ''))) not in refused])
        out += uncovered(shipped, str(layout.layer(layer).overlay), kept, built, core)
        try:
            if generate.read_shipped(layout, layer) != shipped:
                out.append('the shipped records differ from the overlay of the records; '
                           'run the build')
        except generate.GenerateError as error:
            out.append(str(error))
    if made is not None:
        out += current_problems(made.records, built)
        if layout.layer(layer).draft:
            try:
                placed = generate.read_placed(layout, layer)
            except generate.GenerateError as error:
                out.append(str(error))
            else:
                out += [f'placed: {line}' for line in current_problems(made.placed, placed)]
        if report != {item.record: generate.one_line(item.reason) for item in made.refused}:
            out.append('the refusal report differs from what the generator refuses; '
                       'run the build')
        if listed != [item.row() for item in made.strings]:
            out.append('the strings report differs from what the generator resolves; '
                       'run the build')
    return out, owned


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', required=True)
    args = parser.parse_args(argv)
    layout = tree()
    try:
        found, count = problems(layout, layout.layer(args.layer).id)
    except (mod_source.SourceError, mod_store.StoreError, MapError, OSError, ValueError) as error:
        found, count = [str(error)], 0
    for line in found:
        print(f'mod-coverage: {line}')
    print(f'mod-coverage: {len(found)} problems, {count} own strings')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
