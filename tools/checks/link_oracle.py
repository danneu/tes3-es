"""The link model answers as OpenMW's own matcher does, on every spoken line.

Plan/261113-1855. Every link check asks `tools/tree/protect.py` what the
game links. That module is a hand-written copy of the engine's matcher, so
a wrong assumption in it passes every one of them: release 0.0.9 shipped a
topic the game never offered. This check holds the copy to the engine
itself, built from its source (`tools/links/link_oracle.py`).

The two sides are built apart, so the copy's seeding is under test too
(plan/261113-1855/D6):

- The engine's side seeds the matcher with every Dialogue record id its
  store would hold after the layer's load order, whatever the record's
  type (`store`), and the layer's phrase forms. A mod layer with markup
  rows has the engine read its built `.mrk` and `.top` from its out
  folder first (`loads`), so its topics take their keywords as in game
  (DEC-0720); a missing file fails the check. Of what the matcher
  answers, only a match that names a live Topic counts
  (`tools/links/link_oracle.py#acted_on`).
- The copy's side is the one the link checks build
  (`tools/links/topic_graph.py#Side`).

The lines are every spoken line the link checks judge and every spoken
line of the layer's built plugins. Journal text is not compared: the
journal draws its links with a matcher of its own
(plan/261113-1855/OOS4).

Usage: python3 -m tools.checks.link_oracle [--layer ID]
Prints one `link-oracle: <line id>: ...` line per difference, then
`link-oracle: N differences, L lines`. It fails on any difference, and
when it compared no line.
"""
from __future__ import annotations

import argparse
from collections.abc import Iterable, Sequence
from pathlib import Path
import sys
from typing import Any

from tools.checks import merge_order
from tools.checks.inspector import InspectError, ascii_fold
from tools.layout import Tree, tree
from tools.links import link_oracle as oracle
from tools.links import markup, phrase_forms, topic_graph
from tools.mods import merge
from tools.tree import protect

Record = dict[str, Any]

# The dialogue kinds the dialogue window speaks; a Voice line is a subtitle
# and a Journal line is the journal's (plan/261113-1855/OOS4).
SPOKEN: frozenset[str] = frozenset({'Topic', 'Greeting', 'Persuasion'})


def is_deleted(rec: Record) -> bool:
    return 'DELETED' in str(rec.get('flags') or '')


def store(files: Iterable[Iterable[Record]]) -> dict[str, tuple[str, str]]:
    """The engine's Dialogue store after `files` load in order: each live
    id by its ASCII fold, as (the id as written, its type).

    `Store<ESM::Dialogue>::load` (references/openmw,
    apps/openmw/mwworld/store.cpp) keeps the spelling of the record that
    first made the id and takes the type of the last one; `ESMStore::load`
    (apps/openmw/mwworld/esmstore.cpp) erases a deleted record's id, and a
    later record may make it again, with its own spelling.
    """
    live: dict[str, tuple[str, str]] = {}
    for records in files:
        for rec in records:
            if rec.get('type') != 'Dialogue':
                continue
            name = str(rec.get('id') or '')
            key = ascii_fold(name)
            if is_deleted(rec):
                live.pop(key, None)
                continue
            written = live[key][0] if key in live else name
            live[key] = (written, str(rec.get('dialogue_type') or ''))
    return live


def spoken(records: Iterable[Record]) -> list[tuple[str, str]]:
    """(line id, text) of each live spoken line with a text."""
    out: list[tuple[str, str]] = []
    for rec in records:
        if rec.get('type') != 'DialogueInfo' or is_deleted(rec):
            continue
        text = rec.get('text')
        if (rec.get('data') or {}).get('dialogue_type') in SPOKEN and isinstance(text, str) and text:
            out.append((str(rec.get('id') or ''), text))
    return out


def copy_game(layout: Tree, layer: str, *, filters: bool = True
              ) -> tuple[topic_graph.Side, list[topic_graph.Line]]:
    """The copy's matcher as the link checks build it for the layer, and
    the spoken lines they judge: `linkmap check` for a translation layer,
    `linkmap learnable` over the merged game for a mod layer. Displayed
    links need speaker filters. Matching every text does not."""
    if layout.layer(layer).mod is not None:
        from tools.links import linkmap
        game = linkmap.mod_game(layer)
        side, lines, _topics, _dead = topic_graph.scan_spanish_files(
            game.es_files, game.forms, structural=False, keywords=game.keywords, filters=filters)
    else:
        dirs = [str(d) for item in layout.ancestry(layer) for d in layout.plugin_dirs(item.id)]
        side, lines, _topics, _dead = topic_graph.scan_spanish(
            dirs, structural=False, filters=filters)
    return side, lines


def copy_side(layout: Tree, layer: str) -> tuple[topic_graph.Side, list[tuple[str, str]]]:
    """`copy_game`'s side and its lines' (id, text), those with a text."""
    side, lines = copy_game(layout, layer, filters=False)
    return side, [(line.id, line.text) for line in lines if line.text]


def copy_matches(side: topic_graph.Side, text: str) -> list[oracle.Match]:
    """What the copy links in `text`, in the engine's shape."""
    return [(begin, end, topic, protect.is_explicit(text, (begin, end, topic)))
            for begin, end, topic in side.matches(text)]


def shown(text: str, match: oracle.Match) -> str:
    begin, end, topic, _explicit = match
    return f'{text[begin:end]!r} at {begin} -> {topic}'


def differences(lines: Sequence[tuple[str, str]], engine: Sequence[Sequence[oracle.Match]],
                copy: Sequence[Sequence[oracle.Match]]) -> list[str]:
    """One message per line the two sides link differently, naming each
    match only one side makes."""
    out: list[str] = []
    for (name, text), theirs, ours in zip(lines, engine, copy, strict=True):
        if list(theirs) == list(ours):
            continue
        parts = [f'OpenMW only {shown(text, m)}' for m in theirs if m not in ours]
        parts += [f'copy only {shown(text, m)}' for m in ours if m not in theirs]
        out.append(f'{name}: {"; ".join(parts) or "same matches, another order"}')
    return out


def loads(layout: Tree, layer: str, files: Sequence[merge.File]) -> list[tuple[Path, str]]:
    """(out folder, content file) of each layer of the ancestry with
    markup rows (tools/links/markup.py#rows), whose companion files the
    engine reads; OracleError when its built `.mrk` is missing."""
    out: list[tuple[Path, str]] = []
    loaded: dict[str, tuple[str, ...]] = {}
    for item in layout.ancestry(layer):
        if item.mod is not None:
            # Only reuse a verified English mod when its name identifies one file.
            matches = [f for f in files if merge.fold(f.name) == merge.fold(item.mod)]
            if len(matches) == 1:
                loaded[item.id] = markup.topic_ids(matches[0].records)
        if not markup.rows(item.id, layout, loaded=loaded):
            continue
        for content in layout.content(item.id):
            folder = layout.out(item.id)
            if not (folder / f'{Path(content).stem}{markup.SUFFIX}').is_file():
                raise oracle.OracleError(f'{item.id}: {Path(content).stem}{markup.SUFFIX} is '
                                         f'missing from {folder}; run `just build {item.id}`')
            out.append((folder, content))
    return out


def companions(layout: Tree, layer: str) -> list[Path]:
    """Every companion file the engine side may read: each suffix of
    tools/build/companions.py#SUFFIXES beside each content file of the
    ancestry, a superset of what `loads` hands it. The driver reads them
    out of the trace's sight, so the cache declares them
    (tools/checks/cache.py#declared, TOOL-0728)."""
    from tools.build.companions import SUFFIXES
    return [layout.out(item.id) / f'{Path(content).stem}{suffix}'
            for item in layout.ancestry(layer) for content in layout.content(item.id)
            for suffix in SUFFIXES]


def check(layout: Tree, layer: str) -> tuple[list[str], int]:
    """(differences, lines compared) for one layer's build."""
    files = merge_order.files(layout, layer)
    item = layout.layer(layer)
    own = files[-1:] if item.mod is not None else files[len(layout.masters(layer)):]
    built = [pair for file in own for pair in spoken(file.records)]
    live = store(file.records for file in files)
    paths = loads(layout, layer, files)
    del files, own
    side, judged = copy_side(layout, layer)
    # One text is matched once, under the first line that says it.
    lines = list({text: (name, text) for name, text in reversed(judged + built)}.values())
    topics = {protect.engine_fold(written) for written, kind in live.values() if kind == 'Topic'}
    answers = oracle.engine_matches([written for written, _kind in live.values()],
                                    phrase_forms.forms(layer), [text for _name, text in lines],
                                    layout.root, paths)
    return differences(lines, [oracle.acted_on(matches, topics) for matches in answers],
                       [copy_matches(side, text) for _name, text in lines]), len(lines)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--layer', help='the layer (default: the root layer)')
    args = ap.parse_args(argv[1:])
    layout = tree()
    layer = layout.layer(args.layer).id
    try:
        found, lines = check(layout, layer)
    except (oracle.OracleError, InspectError) as error:
        # No summary: the runner passes a draft's check that prints one.
        print(f'link-oracle: {layer}: {error}', file=sys.stderr)
        return 2
    if not lines:
        found = [f'{layer}: no spoken line to compare']
    for line in found:
        print(f'link-oracle: {line}')
    print(f'link-oracle: {len(found)} differences, {lines} lines')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
