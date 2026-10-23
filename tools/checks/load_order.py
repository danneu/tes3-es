"""The `load-order` check: a mod layer's plugin, merged as OpenMW merges it.

Plan D7, I1, I3, I7. Replays the release's content order through the
engine's merge (tools/mods/merge.py): the English masters, the parent's
content, then the layer's plugin. The final state must hold:

  - no refused file, no INFO with no dialogue, no INFO after a DELETED DIAL;
  - no live topic whose English id the parent erases (a renamed topic);
  - every record the source defines live from the layer's plugin, by
    mapped key, with the plugin's text (a draft's refused records aside,
    tools/mods/generate.py#read_refused);
  - each topic the plugin touches in the parent's order, the plugin's lines
    in place.

The plugin's header masters list the parent plugins it needs, so a plugin
loaded without them or before them is refused (plan E3). Prints one line
per problem, then `load-order: N problems, F files`.

Usage: python3 -m tools.checks.load_order --layer ID
"""
from __future__ import annotations

import argparse
import sys
from typing import Any

from tools.checks.check_esm_reverts import header_masters
from tools.layout import Tree, tree
from tools.mods import generate, merge, source as mod_source
from tools.mods.renames import MapError, Maps

Record = dict[str, Any]
Key = tuple[str, ...]


def plugin_file(name: str, records: list[Record]) -> merge.File:
    """A built plugin as a content file: its header masters and records."""
    return merge.File(name, header_masters(records),
                      [r for r in records if r.get('type') not in ('Header', 'TES3')])


def live_file(state: merge.State, key: Key) -> tuple[Record, str] | None:
    """The live record of a mapped key and the file that wrote it."""
    if key[0] == 'Dialogue':
        found = state.topics.get(key[1])
        return (found.record, found.file) if found is not None else None
    if key[0] == 'DialogueInfo':
        found = state.topics.get(key[1])
        line = found.order.lines.get(key[2]) if found is not None else None
        return (line.record, line.file) if line is not None and not line.deleted else None
    return state.flat.get((key[0], key[1]))


def check(files: list[merge.File], plugin: str, keys: list[Key], erased: set[str],
          parent: merge.State, built: dict[Key, Record]) -> list[str]:
    """Every problem of the merged state of `files` for the plugin named
    `plugin` (see the module docstring). `keys` are the source's records'
    mapped keys, `erased` the English topic ids the parent erases,
    `parent` the state without the plugin and `built` the plugin's records
    by key, whose text the live ones must carry."""
    state = merge.load(files)
    out = list(state.problems)
    for topic in sorted(erased & set(state.topics)):
        live = state.topics[topic]
        out.append(f'the topic {live.record.get("id")!r}, which the parent erases, is live '
                   f'again from {live.file}')
    touched: set[str] = set()
    for key in keys:
        if key[0] == 'Header':
            continue
        if key[0] in ('Dialogue', 'DialogueInfo'):
            touched.add(key[1])
        found = live_file(state, key)
        if found is None:
            out.append(f'{generate.show_key(key)} is not live')
        elif merge.fold(found[1]) != merge.fold(plugin):
            out.append(f'{generate.show_key(key)} is live from {found[1]}, not {plugin}')
        elif key[0] != 'Dialogue' and key in built and found[0] != built[key]:
            out.append(f'{generate.show_key(key)} is live with other values than {plugin} holds')
    for topic in sorted(touched):
        now = [merge.fold(line.record.get('id')) for line in state.order(topic)]
        before = [merge.fold(line.record.get('id')) for line in parent.order(topic)]
        if now != before:
            moved = [rid for rid in now if rid not in before] or [
                rid for rid in before if rid not in now] or ['the order']
            out.append(f'the topic {topic!r} changes against the parent\'s: '
                       + ', '.join(moved[:5]))
    return out


def problems(layout: Tree, layer: str) -> tuple[list[str], int]:
    maps = Maps(layout, layer)
    name = layout.layer(layer).mod
    assert name is not None
    source = mod_source.load(layout, layer)
    built = generate.read_built(layout, layer)
    keys = [generate.mapped_key(maps, rec, dial)
            for rec, dial in generate.emitted_source(layout, layer, source.records)]
    by_key = {generate.emitted_key(rec, dial): rec
              for rec, dial in generate.with_dialogue(built)}
    files = maps.english_files + maps.parent_files + [plugin_file(name, built)]
    return (check(files, name, keys, maps.erased_topics, maps.parent_state, by_key),
            len(files))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', required=True)
    args = parser.parse_args(argv)
    layout = tree()
    try:
        found, count = problems(layout, layout.layer(args.layer).id)
    except (mod_source.SourceError, generate.GenerateError, MapError, OSError,
            ValueError) as error:
        found, count = [str(error)], 0
    for line in found:
        print(f'load-order: {line}')
    print(f'load-order: {len(found)} problems, {count} files')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
