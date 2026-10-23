"""The one reader of a parent layer's rename maps for a mod layer (plan D5).

A mod layer's records name English topics, INFO ids, cells and script
literals; its parent (core) renamed some of them. Both the generator
(tools/mods/generate.py) and the mod layer's checks ask this module, so
they cannot disagree, and nothing copies a map into the layer:

  topics    an English topic id -> the parent's Spanish id (topics.tsv),
            one Spanish id across the masters or an error;
  infos     an English INFO -> the parent's paired id (align's id pairs,
            `tools/tree/align.py#id_pairs_path`, else the same id) and
            back;
  cells     a cell value -> the Spanish value that covers the same cells
            (cell-parity's pairing and cover, tools/checks/cell_parity.py),
            and an exact cell name -> its Spanish name;
  literals  a script's English visible literal -> the parent's Spanish one,
            paired by position (plan E7).

It also holds the parent's merged state (`merge.load` over the English
masters and the parent's content), which says which record of the parent
is live, in which file, and in what order a topic's lines are. Every part
loads on first use: `layer-clash` needs only the light maps.
"""
from __future__ import annotations

from collections import defaultdict
from functools import cached_property
import os
from pathlib import Path
from typing import Any

from tools.checks import cell_parity
from tools.checks.check_esm_reverts import header_masters, load_plugin
from tools.layout import Tree
from tools.links import topics as topic_registry
from tools.mods import merge
from tools.tree import align
from tools.tree.english import load as load_english
from tools.tree.literals import script_literals

Record = dict[str, Any]


class MapError(ValueError):
    """A lookup the parent's maps cannot answer: the generator refuses the
    record. `reason` names the class of refusal for a draft build's report
    (tools/mods/generate.py#Refusal); empty for a missing input, which
    no record is to blame for."""

    def __init__(self, message: str, reason: str = '') -> None:
        super().__init__(message)
        self.reason = reason


# Refusal reasons more than one lookup gives.
CELL_VALUE = 'cell value with no Spanish value'
LITERALS = "literals core's script pairs by position do not match"


def fold(value: Any) -> str:
    return str(value or '').lower()


class Maps:
    """The parent's maps and merged state, seen from one mod layer."""

    def __init__(self, layout: Tree, layer: str) -> None:
        self.layout = layout
        self.layer = layout.layer(layer)
        if self.layer.parent is None:
            raise MapError(f'layer {self.layer.id} has no parent')
        self.parent = self.layer.parent
        self.masters: list[str] = layout.masters(self.parent)
        self._orders: dict[str, tuple[list[merge.Line], dict[str, int]]] = {}

    # --- light maps ---------------------------------------------------------

    @cached_property
    def registry(self) -> topic_registry.Registry:
        return topic_registry.read_registry(self.layout.place(self.parent, 'topics'))

    @cached_property
    def topic_rows(self) -> dict[str, set[str]]:
        """English Topic id (folded) -> the Spanish ids topics.tsv gives it."""
        out: dict[str, set[str]] = defaultdict(set)
        for row in self.registry.rows:
            if row.kind == 'Topic' and row.topic_en and row.topic_es:
                out[fold(row.topic_en)].add(row.topic_es)
        return out

    @cached_property
    def es_to_en(self) -> dict[str, set[str]]:
        """Spanish topic id (folded) -> its English ids (folded), as
        `check_esm_reverts.registry_map` reads topics.tsv."""
        out: dict[str, set[str]] = defaultdict(set)
        for row in self.registry.rows:
            if row.topic_es and row.topic_en:
                out[fold(row.topic_es)].add(fold(row.topic_en))
        return out

    def topic(self, english: str, kind: str = 'Topic') -> str:
        """The parent's id of an English dialogue: a Topic through
        topics.tsv (one Spanish id or an error), any other kind unchanged
        (only Topic ids differ between the languages)."""
        if kind != 'Topic':
            return english
        found = {fold(s): s for s in self.topic_rows.get(fold(english), set())}
        if len(found) != 1:
            raise MapError(f'topic {english!r}: topics.tsv gives '
                           + (f'{len(found)} Spanish ids ({", ".join(sorted(found.values()))})'
                              if found else 'no Spanish id'),
                           'topic core renames per master' if found else 'new topic')
        return next(iter(found.values()))

    @cached_property
    def id_pairs(self) -> list[align.IdPair]:
        path = align.id_pairs_path(str(self.layout.aligned(self.parent)))
        try:
            return align.read_id_pairs(path)
        except OSError as error:
            raise MapError(f'{os.path.relpath(path, self.layout.root)} is missing; '
                           f'run `just align` first ({error})') from error

    @cached_property
    def info_pairs(self) -> dict[tuple[str, str], list[tuple[str, str]]]:
        """(English topic, English id), folded -> (Spanish topic, parent id)."""
        out: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(list)
        for pair in self.id_pairs:
            out[(fold(pair['en_topic']), fold(pair['en_id']))].append(
                (pair['topic'], pair['id']))
        return out

    @cached_property
    def info_back(self) -> dict[tuple[str, str], tuple[str, str]]:
        """(Spanish topic, parent id), folded -> (English topic, English id)."""
        return {(fold(p['topic']), fold(p['id'])): (p['en_topic'], p['en_id'])
                for p in self.id_pairs}

    def info(self, topic: str, rid: str, kind: str = 'Topic') -> tuple[str, str]:
        """(Spanish topic, parent id) of an English INFO: align's pair when
        it regenerated the id, else the same id under the mapped topic."""
        found = self.info_pairs.get((fold(topic), fold(rid)), [])
        if len(found) > 1:
            raise MapError(f'INFO {topic}/{rid}: align pairs it with '
                           + ', '.join(f'{t}/{i}' for t, i in found), 'INFO paired twice')
        if found:
            return found[0]
        return self.topic(topic, kind), rid

    # --- the merged state ---------------------------------------------------

    @cached_property
    def english_files(self) -> list[merge.File]:
        out: list[merge.File] = []
        for master in self.masters:
            path = self.layout.english(master)
            if not path.is_file():
                raise MapError(f'{path.relative_to(self.layout.root)} is missing; '
                               'run `just align` first')
            data = load_english(path)
            records = data if isinstance(data, list) else [data]
            out.append(merge.File(f'{master}.esm', header_masters(records),
                                  [r for r in records if r.get('type') not in ('Header', 'TES3')]))
        return out

    @cached_property
    def parent_files(self) -> list[merge.File]:
        """The parent's content, in load order, as the engine reads it."""
        out: list[merge.File] = []
        for item in self.layout.ancestry(self.parent):
            for directory in self.layout.plugin_dirs(item.id):
                plugin = load_plugin(str(directory))
                out.append(merge.File(plugin.name, plugin.masters, plugin.records))
        return out

    @cached_property
    def english_state(self) -> merge.State:
        return merge.load(self.english_files)

    @cached_property
    def parent_state(self) -> merge.State:
        return merge.load(self.english_files + self.parent_files)

    def parent_order(self, topic: str) -> tuple[list[merge.Line], dict[str, int]]:
        """A topic's live lines in the parent's merged order and each one's
        place by folded id, computed once per topic: the generator asks for
        every INFO, and a topic can hold thousands."""
        key = fold(topic)
        found = self._orders.get(key)
        if found is None:
            lines = self.parent_state.order(topic)
            found = self._orders[key] = (
                lines, {fold(line.record.get('id')): n for n, line in enumerate(lines)})
        return found

    @cached_property
    def erased_topics(self) -> set[str]:
        """English topic ids (folded) the parent's content leaves dead: the
        renamed topics' DELETED stubs. No later file may bring one back."""
        return set(self.english_state.topics) - set(self.parent_state.topics)

    def english_of(self, topic: str, rid: str) -> tuple[str, str] | None:
        """(English topic, English id) of a parent INFO, or None for a line
        the parent added (a sex twin or copy)."""
        back = self.info_back.get((fold(topic), fold(rid)))
        if back is not None:
            return back
        for english in self.es_to_en.get(fold(topic), {fold(topic)}) | {fold(topic)}:
            found = self.english_state.topics.get(english)
            line = found.order.lines.get(fold(rid)) if found is not None else None
            if found is not None and line is not None and not line.deleted:
                return str(found.record.get('id')), str(line.record.get('id'))
        return None

    # --- cells --------------------------------------------------------------

    @cached_property
    def cover(self) -> cell_parity.Cover:
        en, es = cell_parity.World(), cell_parity.World()
        for item in self.english_files:
            en.load(item.records)
            es.load(item.records)
        for item in self.parent_files:
            es.load(item.records)
        pairs, unpaired = cell_parity.pair_cells(en, es)
        return cell_parity.Cover(pairs, unpaired, es)

    @cached_property
    def cell_pairs(self) -> frozenset[tuple[str, str]]:
        """(English, Spanish) cell names, folded, as cell-parity pairs them."""
        return frozenset((p.english, p.spanish) for p in self.cover.pairs)

    def cell(self, value: str, showmap: bool = False) -> str:
        """The Spanish value of a prefix-matched cell value (a Cell or
        NotCell filter, a speaker cell, a GetPCCell or ShowMap literal):
        one whose runtime cover is the Spanish of the English value's cover.
        The value itself when it still covers them, else the common start of
        the covered cells' Spanish names; anything else is an error."""
        cover = self.cover
        target = cover.english((showmap, value))
        lost = cover.lost((showmap, value))
        if lost:
            raise MapError(f'cell value {value!r} covers English cells core pairs with '
                           f'no Spanish cell: {", ".join(lost)}', CELL_VALUE)
        if cover.runtime((showmap, value)) == target:
            return value
        shown = cover.shown(target)
        if shown:
            start = os.path.commonprefix([s.lower() for s in shown])
            candidate = shown[0][:len(start)]
            if candidate and cover.runtime((showmap, candidate)) == target:
                return candidate
        raise MapError(f'cell value {value!r}: no Spanish value covers the same '
                       f'{len(target)} cells', CELL_VALUE)

    def exact_cell(self, value: str) -> str:
        """The Spanish name of the cell an exact cell argument names."""
        found = {p.spanish for p in self.cover.pairs if p.english == fold(value)}
        if len(found) != 1:
            raise MapError(f'cell {value!r}: core pairs it with {len(found)} Spanish cells',
                           CELL_VALUE)
        spanish = next(iter(found))
        return self.cover.shown_as.get(spanish, spanish)

    # --- literals -----------------------------------------------------------

    def literals(self, script: str) -> dict[str, str]:
        """English visible literal -> the parent's Spanish one for a script
        both the masters and the parent carry, paired by position."""
        key = ('Script', fold(script))
        english = self.english_state.flat.get(key)
        spanish = self.parent_state.flat.get(key)
        if english is None or spanish is None:
            raise MapError(f'script {script!r}: '
                           + ('no master' if english is None else 'no core plugin')
                           + ' defines it', 'script with no core partner')
        en = script_literals(str(english[0].get('text') or ''))
        es = script_literals(str(spanish[0].get('text') or ''))
        if len(en) != len(es):
            raise MapError(f'script {script!r}: {len(en)} English literals, {len(es)} Spanish',
                           LITERALS)
        out: dict[str, str] = {}
        for a, b in zip(en, es):
            if out.setdefault(a, b) != b:
                raise MapError(f'script {script!r}: {a!r} has two Spanish forms', LITERALS)
        return out


def parent_size(layout: Tree, parent: str, name: str) -> int:
    """The size of one of the parent's built plugins, for a header's
    master list; the parent must be built first."""
    path: Path = layout.out(parent) / name
    if not path.is_file():
        raise MapError(f'{path.relative_to(layout.root)} is missing; run `just build` first')
    return path.stat().st_size
