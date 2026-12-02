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
topic. The rows are derived, never written by hand: every Topic row of the
layer's own `topics.tsv` (the topics the mod adds, which neither core nor
an ancestor carries; tools/mods/renames.py#Maps.own_rows), keyed by its
Spanish id, and also by its English id when the two differ only in case,
since the English mod then loads first and its spelling is the one the
store keeps (apps/openmw/mwworld/store.cpp, `Store<ESM::Dialogue>::load`).

A layer that declares `[mod] plain_links = true` (tools/layout.py#Layer.markup)
writes none: its topics keep plain matching, as core's do. The engine reads
every content file's `.mrk` into one map, the first file's row winning, so
`keywords` merges the ancestry's rows in load order.
"""
from __future__ import annotations

from pathlib import Path

from tools.build.companions import companion_bytes
from tools.layout import Tree, tree
from tools.links import topics as topic_registry
from tools.tree.fold import engine_fold

SUFFIX = '.mrk'
# The mark around a keyword. No text of the game holds it: `linkmap` and
# `link-oracle` seed the copy of the matcher with the keywords, so a text
# that held one would link there as in game, and fail as an undeclared link.
MARK = '~'


def keyword(topic: str) -> str:
    """The keyword a markup topic is seeded with: its id between marks."""
    return f'{MARK}{topic}{MARK}'


def rows(layer: str | None, layout: Tree | None = None) -> list[tuple[str, str]]:
    """The `.mrk` rows of the topics `layer` itself defines, (key, keyword),
    sorted; none for a layer that keeps plain links (module doc)."""
    layout = layout or tree()
    item = layout.layer(layer)
    if not item.markup or not layout.has(item.id, 'topics'):
        return []
    path = layout.place(item.id, 'topics')
    registry = topic_registry.registry_text(path.read_text(encoding='utf-8'), path,
                                            layout.masters_everywhere())
    out: set[tuple[str, str]] = set()
    for row in registry.rows:
        if row.kind != 'Topic' or not row.topic_es.strip():
            continue
        out.add((row.topic_es, keyword(row.topic_es)))
        if row.topic_en != row.topic_es and engine_fold(row.topic_en) == engine_fold(row.topic_es):
            out.add((row.topic_en, keyword(row.topic_es)))
    return sorted(out)


def keywords(layer: str | None, layout: Tree | None = None) -> dict[str, str]:
    """Every `.mrk` row the game of `layer` loads: its ancestry's, root
    first, as the engine's one map holds them (the first row of a key wins).
    Empty for a translation layer's game."""
    layout = layout or tree()
    out: dict[str, str] = {}
    for item in layout.ancestry(layer):
        for key, value in rows(item.id, layout):
            out.setdefault(key, value)
    return out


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
