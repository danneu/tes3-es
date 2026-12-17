"""The topics a mod layer defines link only by markup (DEC-0720).

OpenMW seeds its keyword search with each topic's keyword, which a
`<content file>.mrk` beside the plugin may give: `key<TAB>keyword`, the key
the topic id exactly as the engine's store spells it, case and all
(`Translation::Storage::topicKeyword`, references/openmw tag openmw-0.51.0,
components/translation/translation.cpp; seeded in
apps/openmw/mwdialogue/dialoguemanagerimp.cpp#getKeywordSearch,
apps/openmw/mwgui/dialogue.cpp and apps/openmw/mwgui/journalviewmodel.cpp).
An explicit link `@form#` does not ask the keyword: it opens the topic its
standard form names (`KeywordSearch::parseHyperText`).

So a mod layer's `.mrk` gives each topic it defines the keyword `~<id>~`
(`keyword`), which no text contains: a plain mention of the word links
nothing and teaches nothing, and only a line that writes `@form#` links the
topic. The rows are derived, never written by hand, from every topic the
mod adds, which neither core nor an ancestor carries:

  named    a Topic row of the layer's own `topics.tsv`
           (tools/mods/renames.py#Maps.own_rows), keyed by its Spanish id,
           and also by its English id when the two differ only in case,
           since the English mod then loads first and its spelling is the
           one the store keeps (apps/openmw/mwworld/store.cpp,
           `Store<ESM::Dialogue>::load`);
  unnamed  a live Topic of the pinned English mod that no `topics.tsv` of
           the ancestry names and no ancestor's English mod defines
           (`unnamed`, as tools/mods/topic_ids.py#unnamed lists them),
           keyed by its English id: the store keeps it under that id until
           the owner names it, and the engine looks a keyword up by
           whatever id the store holds, so a row keyed by an English id
           works as one keyed by a Spanish id does.

A layer that declares `[mod] plain_links = true` (tools/layout.py#Layer.markup)
writes none: its topics keep plain matching, as core's do. The engine reads
every content file's `.mrk` into one map, the first file's row winning, so
`keywords` merges the ancestry's rows in load order.

A core `.mrk` stops plain mentions of core topics from linking in every
layer. A translation layer's rows (`translation_rows`) key every live
Topic of the layer's game by the
spelling the engine's store keeps (the English master's for a topic a
master defines: `Store<ESM::Dialogue>::load` keeps the first spelling and
core loads after the masters), so no topic keeps plain matching through a
case the `.mrk` lookup, which is exact, does not find.

Usage: python3 -m tools.links.markup build [--layer <id>] [--out <dir>]
writes the layer's `.mrk` files (`write`); `just build` runs it for a
translation layer, where it writes none while `TRANSLATION` is off.
"""
from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable
from pathlib import Path

from tools.build.companions import companion_bytes
from tools.layout import LayoutError, Tree, tree
from tools.links import topics as topic_registry
from tools.mods import merge, source as mod_source
from tools.tree import shared
from tools.tree.fold import engine_fold

SUFFIX = '.mrk'
# The mark around a keyword. No text of the game holds it: `linkmap` and
# `link-oracle` seed the copy of the matcher with the keywords, so a text
# that held one would link there as in game, and fail as an undeclared link.
MARK = '~'
# Whether a translation layer's topics link only by markup.
TRANSLATION = True


def keyword(topic: str) -> str:
    """The keyword a markup topic is seeded with: its id between marks."""
    return f'{MARK}{topic}{MARK}'


def rows(layer: str | None, layout: Tree | None = None, *,
         loaded: dict[str, tuple[str, ...]] | None = None) -> list[tuple[str, str]]:
    """The `.mrk` rows of the topics `layer` itself defines, (key, keyword),
    sorted: the named and the unnamed (module doc); none for a layer that
    keeps plain links. `loaded` holds English topic ids from this game's
    verified mod sources, by layer."""
    layout = layout or tree()
    item = layout.layer(layer)
    if item.mod is None:
        return translation_rows(item.id, layout)
    if not item.markup:
        return []
    out = {(topic, keyword(topic)) for topic in unnamed(item.id, layout, loaded)}
    if not layout.has(item.id, 'topics'):
        return sorted(out)
    path = layout.place(item.id, 'topics')
    registry = topic_registry.registry_text(path.read_text(encoding='utf-8'), path,
                                            layout.masters_everywhere())
    for row in registry.rows:
        if row.kind != 'Topic' or not row.topic_es.strip():
            continue
        out.add((row.topic_es, keyword(row.topic_es)))
        if row.topic_en != row.topic_es and engine_fold(row.topic_en) == engine_fold(row.topic_es):
            out.add((row.topic_en, keyword(row.topic_es)))
    return sorted(out)


def translation_rows(layer: str, layout: Tree,
                     masters: dict[str, merge.File] | None = None) -> list[tuple[str, str]]:
    """A translation layer's rows: every live Topic of its game (the
    masters, then the translation plugins of its ancestry), keyed as the
    engine's store spells it (`store_rows`). It reads the build's joined
    plugin JSON even when the caller supplies the English masters."""
    if not TRANSLATION:
        return []
    from tools.checks import link_oracle, merge_order
    files = merge_order.translation_files(layout, layer, masters, dialogue_only=True)
    return store_rows(link_oracle.store(file.records for file in files).values())


def store_rows(live: Iterable[tuple[str, str]]) -> list[tuple[str, str]]:
    """The rows for the engine's Dialogue store `live`, (id as the store
    spells it, type) per id (tools/checks/link_oracle.py#store): each
    Topic keyed by that spelling, its keyword that spelling between marks,
    sorted."""
    return sorted({(written, keyword(written)) for written, kind in live
                   if kind == 'Topic' and written.strip()})


def unnamed(layer: str, layout: Tree, loaded: dict[str, tuple[str, ...]] | None) -> list[str]:
    """The English ids of the live topics the mod layer's English mod adds
    that no `topics.tsv` of its ancestry (its own included) names and no
    ancestor's English mod defines, as the mod spells them, in its order."""
    def topics_of(name: str) -> tuple[str, ...]:
        if loaded is not None and name in loaded:
            return loaded[name]
        return english_topics(name, layout)

    named: set[str] = set()
    for item in layout.ancestry(layer):
        registry = topic_registry.read_registry(layout.place(item.id, 'topics'))
        named |= {engine_fold(row.topic_en) for row in registry.rows
                  if row.kind == 'Topic' and row.topic_en}
        if item.id != layer and item.mod is not None:
            named |= {engine_fold(topic) for topic in topics_of(item.id)}
    return [topic for topic in topics_of(layer) if engine_fold(topic) not in named]


# The live Topic ids of each English mod read in this process, by the
# stat of its pin and of its source folder's files, so the link tools that
# ask `keywords` several times check and read a large mod once.
_TOPICS: dict[tuple[object, ...], tuple[str, ...]] = {}


def english_topics(layer: str, layout: Tree) -> tuple[str, ...]:
    """The ids of the live Topic records of the mod layer's pinned English
    mod, as it spells them, in file order, each once. The file is checked
    against its pin (tools/mods/source.py#located); a missing one is a
    SourceError, since without it the rows would miss its topics."""
    folder = layout.source(layer)
    paths = [layout.place(layer, 'mod-source')]
    if folder.is_dir():
        paths.extend(sorted(folder.iterdir()))
    key = tuple((path, shared.signature(str(path))) for path in paths)
    if key not in _TOPICS:
        pin, path = mod_source.located(layout, layer)
        records = mod_source.dumped(layout, layer, path, pin.sha256, {'Dialogue'})
        _TOPICS[key] = topic_ids(records)
    return _TOPICS[key]


def topic_ids(records: Iterable[merge.Record]) -> tuple[str, ...]:
    """Live English topics in file order, keeping the first spelling."""
    found: dict[str, str] = {}
    for rec in records:
        if rec.get('type') != 'Dialogue':
            continue
        topic = str(rec.get('id') or '')
        if rec.get('dialogue_type') == 'Topic' and topic.strip() and not merge.deleted(rec):
            found.setdefault(engine_fold(topic), topic)
    return tuple(found.values())


def held_rows(layer: str, layout: Tree,
              held: dict[str, list[tuple[str, str]]] | None) -> list[tuple[str, str]]:
    """`rows`, read once per layer into `held` when given: the games of one
    check share their layers' rows."""
    if held is None:
        return rows(layer, layout)
    if layer not in held:
        held[layer] = rows(layer, layout)
    return held[layer]


def keywords(layer: str | None, layout: Tree | None = None,
             held: dict[str, list[tuple[str, str]]] | None = None) -> dict[str, str]:
    """Every `.mrk` row the game of `layer` loads: its ancestry's, root
    first, as the engine's one map holds them (the first row of a key wins).
    A translation layer's rows wait behind `TRANSLATION` (`rows`). `held`
    as `held_rows` takes it."""
    layout = layout or tree()
    out: dict[str, str] = {}
    for item in layout.ancestry(layer):
        for key, value in held_rows(item.id, layout, held):
            out.setdefault(key, value)
    return out


def keywords_for_dirs(src_dirs: Iterable[str],
                      loaded: dict[str, merge.File] | None = None) -> dict[str, str]:
    """`keywords` of the layer that declares the first of `src_dirs` a layer
    declares; none when no layer declares any (a test's fixture plugins). A
    folder no layer declares (an ini folder) is passed over. Reuse only
    the declared dumps. A command may supply other files of the same name."""
    layout = tree()
    for directory in src_dirs:
        try:
            layer = layout.plugin_layer(directory)
        except LayoutError:
            continue
        held: dict[str, list[tuple[str, str]]] = {}
        if loaded:
            base = layout.translation(layer)
            paths = {f'{m}.esm': str(layout.english(m)) for m in layout.masters(base)}
            if all(path in loaded for path in paths.values()):
                masters = {name: loaded[path] for name, path in paths.items()}
                held[base] = translation_rows(base, layout, masters)
        return keywords(layer, layout, held)
    return {}


def topics(found: dict[str, str]) -> set[str]:
    """The topics `keywords` gives a keyword, as `engine_fold` keys them."""
    return {engine_fold(key) for key in found}


def write(layer: str | None, out: Path, layout: Tree | None = None) -> list[Path]:
    """Write the layer's `.mrk` beside each of its content files in `out`,
    or remove it when the layer has no row; the paths written."""
    layout = layout or tree()
    found = rows(layer, layout)
    data = companion_bytes(found)
    written: list[Path] = []
    out.mkdir(parents=True, exist_ok=True)
    for content in layout.content(layer):
        path = out / f'{Path(content).stem}{SUFFIX}'
        if found:
            path.write_bytes(data)
            written.append(path)
        elif path.exists():
            path.unlink()
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("build",))
    parser.add_argument("--layer", default="", help="the layer (default: the root layer)")
    parser.add_argument("--out", type=Path, help="the folder (default: the layer's out)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    written = write(layer, args.out or layout.out(layer), layout)
    print(f"markup: {len(written)} .mrk files written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
