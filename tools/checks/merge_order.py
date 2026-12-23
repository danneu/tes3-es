"""Our merged dialogue order is OpenMW's, for every topic of every build.

Plan/261104-2045/D5, I4. Every mod check and the mod generator rest on
`tools/mods/merge.py`, our model of how OpenMW merges a content list
(`ESM::InfoOrder`). This check holds it to an independent port:
`danmw-inspect order` (tools/checks/inspector.py), over the same build.

For a translation layer's build (the English masters and its plugins), a
mod layer's (the parent's build with the English mod and the plugin on it,
which holds each line twice, plan/261111-1152/PO2) and the erratas' (the
masters, every English mod, core and its errata, every mod layer and its
errata, as the bundle ships them; from a set head's run, its set's),
the set of topics and
each topic's live INFO ids, in order, deleted lines dropped, must be the
same on both sides. Links (prev_id, next_id) are not compared: the order
they make is. A difference names the topic and the first line where the
two part.

Our side merges what the build converted, so it holds what the plugins
hold: the English dumps `align` writes, each translation layer's joined
plugin JSON (tools/build/outputs.py#plugins), a mod layer's English mod and
the records the pack packs (tools/mods/generate.py#read_shipped) and each
errata's
(tools/build/errata.py#plugin_json), never a draft's placed records
(`read_placed`), which hold lines the plugin refused. danmw's side reads
the plugin files themselves. Ids are compared as danmw-inspect compares
them, folded by ASCII alone, so two topics only Python's case folding
joins are two topics.

Usage: python3 -m tools.checks.merge_order [--layer ID]
Prints one `merge-order: <build>: topic ...` line per difference, then
`merge-order: N differences, T topics`.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from pathlib import Path

from tools.checks.inspector import (InspectError, ascii_fold, errata_run, mod_line, run,
                                    spanish_order, with_erratas)
from tools.layout import Tree, tree
from tools.mods import merge

# A topic's folded id -> (its id as written, its live lines' folded ids).
Orders = dict[str, tuple[str, list[str]]]


def builds(layout: Tree, layer: str, data: str) -> list[tuple[str, tuple[Path, ...]]]:
    """Each build the check compares, by name, with its load order: the
    layer's; on the root layer with an errata log also the whole set with
    each layer's errata (tools/checks/inspector.py#with_erratas), as the
    bundle ships it (plan/261111-1730/D5), and on the head of a set outside
    the bundle's its set's (plan/261126-1044/FU9)."""
    out = [(layer, spanish_order(layout, layer, data))]
    if errata_run(layout, layer):
        out.append(('errata', with_erratas(layout, layer, data)))
    return out


def load_orders(layout: Tree, layer: str, data: str | None = None) -> list[list[str]]:
    """The load orders the check hands danmw-inspect, for the check cache
    (tools/checks/cache.py#declared)."""
    if data is None:
        data = os.environ.get('MW_DATA', '')
    return [[str(p) for p in order] for _name, order in builds(layout, layer, data)]


def content(name: str, records: list[merge.Record]) -> merge.File:
    """A plugin's records as a content file: its header's masters, then
    the rest."""
    masters: list[str] = []
    for rec in records:
        if rec.get('type') in ('Header', 'TES3'):
            masters = [str(name) for name, _size in rec.get('masters') or []]
            break
    return merge.File(name, masters, [r for r in records if r.get('type') not in ('Header', 'TES3')])


def errata_files(layout: Tree, layer: str) -> list[merge.File]:
    """The `errata` build's content as our merge reads it, in the order of
    tools/checks/inspector.py#with_erratas: each errata's JSON
    (tools/build/errata.py#plugin_json) right after its layer's plugins."""
    from tools.build import errata as gen
    base = layout.translation(layer)
    mods = [m.id for m in layout.errata_set(layer)]
    plain = with_mod_files(layout, base, mods)
    count = len(plain) - len(mods)
    out = plain[:count]
    for item, plugins in [(base, []), *((m, [plain[count + n]]) for n, m in enumerate(mods))]:
        out += plugins
        for name in layout.errata_files(item):
            joined = gen.plugin_json(item)
            if not joined.is_file():
                raise InspectError(f'{joined.relative_to(layout.root)} is missing; '
                                   'build the errata')
            out.append(content(name, json.loads(joined.read_text(encoding='utf-8'))))
    return out


def with_mod_files(layout: Tree, layer: str, mods: list[str]) -> list[merge.File]:
    """A layer's build with the mod layers `mods` on it, in the order
    tools/checks/inspector.py#with_mods gives: the English mod of each mod
    layer of the layer's ancestry (tools/checks/inspector.py#mod_line) and
    of `mods` after the masters, and each one's records as its plugin
    ships them, on its English mod (tools/mods/generate.py#read_shipped).
    The inspector loads the files on disk, so each English mod is whole,
    with what its layer leaves to a later one (tools/mods/shadow.py)."""
    from tools.mods import generate, overlay
    translation = layout.translation(layer)
    base = files(layout, translation)
    count = len(layout.masters(translation))
    line = [*mod_line(layout, layer), *mods]
    english = [overlay.english_file(layout, m, world=False, whole=True)[0] for m in line]
    shipped = [content(str(layout.layer(m).overlay), generate.read_shipped(layout, m))
               for m in line]
    return base[:count] + english + base[count:] + shipped


def files(layout: Tree, layer: str) -> list[merge.File]:
    """The build's content as our merge reads it, in load order (see the
    module docstring)."""
    item = layout.layer(layer)
    if item.mod is not None:
        return with_mod_files(layout, item.id, [])
    return translation_files(layout, layer)


def translation_files(layout: Tree, layer: str,
                      masters: dict[str, merge.File] | None = None, *,
                      dialogue_only: bool = False) -> list[merge.File]:
    """The translation's masters in load order and its joined plugins.
    A caller that already loaded the masters can supply them by file name.
    For keyword rows only the joined plugins' DIALs affect the store."""
    from tools.mods.source import read_kinds
    from tools.tree.english import load as load_english
    out = [masters[f'{master}.esm'] if masters is not None else
           content(f'{master}.esm', load_english(layout.english(master)))
           for master in layout.masters(layer)]
    for each in layout.ancestry(layer):
        for plugin in each.plugins:
            joined = layout.tmp(each.id) / f'{plugin.directory}.json'
            if not joined.is_file():
                raise InspectError(f'{joined.relative_to(layout.root)} is missing; '
                                   f'run `just build {each.id}`')
            records = (read_kinds(joined, {'Header', 'TES3', 'Dialogue'}) if dialogue_only
                       else json.loads(joined.read_text(encoding='utf-8')))
            out.append(content(f'{plugin.directory}.esp', records))
    return out


def ours(state: merge.State) -> Orders:
    """Each topic of our merged store and its live lines, by ASCII fold."""
    out: Orders = {}
    for topic in state.topics.values():
        name = str(topic.record.get('id') or '')
        out[ascii_fold(name)] = (name, [ascii_fold(line.record.get('id'))
                                        for line in topic.order.final()])
    return out


def theirs(items: list[dict[str, object]]) -> Orders:
    """danmw-inspect's order lines by topic; a topic printed twice is an
    error."""
    out: Orders = {}
    for item in items:
        name = str(item['topic'])
        key = ascii_fold(name)
        if key in out:
            raise InspectError(f'danmw-inspect printed the topic {name} twice')
        infos = item['infos']
        assert isinstance(infos, list)
        out[key] = (name, [ascii_fold(i) for i in infos])
    return out


def differences(build: str, mine: Orders, engine: Orders) -> list[str]:
    """Where our order and OpenMW's part: a topic one side lacks, or the
    first line of a topic where the two lists differ."""
    out: list[str] = []
    for key in sorted(set(mine) | set(engine)):
        if key not in engine:
            out.append(f'{build}: topic {mine[key][0]}: ours only')
            continue
        if key not in mine:
            out.append(f'{build}: topic {engine[key][0]}: OpenMW\'s only')
            continue
        name, a = mine[key]
        b = engine[key][1]
        if a == b:
            continue
        at = next((n for n, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        here = a[at] if at < len(a) else '(end)'
        there = b[at] if at < len(b) else '(end)'
        out.append(f'{build}: topic {name}: line {at + 1}: ours {here}, OpenMW {there}')
    return out


def check(layout: Tree, layer: str) -> tuple[list[str], int]:
    """(differences, topics) over the layer's builds (`builds`)."""
    found: list[str] = []
    topics = 0
    for name, order in builds(layout, layer, os.environ.get('MW_DATA', '')):
        made = errata_files(layout, layer) if name == 'errata' else files(layout, layer)
        engine = theirs(run('order', order))
        found += differences(name, ours(merge.load(made)), engine)
        topics += len(engine)
    return found, topics


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--layer', help='the layer (default: the root layer)')
    args = ap.parse_args(argv[1:])
    layout = tree()
    layer = layout.layer(args.layer).id
    try:
        found, topics = check(layout, layer)
    except InspectError as error:
        # No summary: the runner passes a draft's check that prints one.
        print(f'merge-order: {layer}: {error}', file=sys.stderr)
        return 2
    for line in found:
        print(f'merge-order: {line}')
    print(f'merge-order: {len(found)} differences, {topics} topics')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
