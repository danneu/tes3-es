"""The one reader of a parent layer's rename maps for a mod layer (plan D5).

A mod layer's records name English topics, INFO ids, cells and script
literals; its parent (core) renamed some of them. Both the generator
(tools/mods/generate.py) and the mod layer's checks ask this module, so
they cannot disagree, and nothing copies a map into the layer:

  topics    an English topic id -> the parent's Spanish id (topics.tsv),
            one Spanish id across the masters or an error; a topic the
            parent renames per master has one Spanish id per master
            (`topics_of`), and a topic the parent lacks takes the layer's
            own `topics.tsv` row (`own_rows`, plan G5);
  infos     an English INFO -> the parent's paired id (align's id pairs,
            `tools/tree/align.py#id_pairs_path`, else the same id under the
            one Spanish topic that holds it) and back;
  cells     a cell value -> the Spanish value that covers the same cells
            (cell-parity's pairing and cover, tools/checks/cell_parity.py),
            and an exact cell name -> its Spanish name; the mod's cell
            records on the parent's clones (`world`, tools/mods/cells.py);
  literals  a script's English visible literal -> the parent's Spanish one,
            paired by position (plan E7).

It also holds the parent's merged state (`merge.load` over the English
masters and the parent's content), which says which record of the parent
is live, in which file, and in what order a topic's lines are. Every part
loads on first use: `layer-clash` needs only the light maps.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from functools import cached_property
import os
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tools.checks import cell_parity
from tools.checks.check_esm_reverts import Layer, header_masters, load_plugin
from tools.layout import Tree
from tools.links import topics as topic_registry
from tools.mods import merge, overrides as overrides_module
from tools.mods.source import record_key
from tools.tree import align, said as said_table
from tools.tree.english import load as load_english
from tools.tree.literals import script_literals

if TYPE_CHECKING:
    from tools.mods.cells import World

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
PER_MASTER = 'topic core renames per master'
NEW_TOPIC = 'new topic'
LITERALS = "literals core's script pairs by position do not match"
# The audio files a Spanish clip is (tools/voice/voice_progress.py#AUDIO_SUFFIXES).
AUDIO_SUFFIXES: frozenset[str] = frozenset({'.mp3', '.wav'})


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
        if layout.layer(self.parent).mod is not None:
            # A mod layer declares no plugin and no master, so every view
            # here (`parent_plugins`, `english_files`) would miss its records
            # (plan D10 of docs/plans/impl/261104-1048-pfp-clip-partners.md).
            raise MapError(f'layer {self.layer.id}: its parent {self.parent} is a mod layer, '
                           'which a mod layer cannot build on yet')
        self.masters: list[str] = layout.masters(self.parent)
        self._orders: dict[str, tuple[list[merge.Line], dict[str, int]]] = {}

    # The caches that read only the parent, which `sibling` shares.
    PARENT_ONLY: tuple[str, ...] = (
        'registry', 'topic_rows', 'id_pairs', 'info_pairs', 'info_back', 'parent_dialogue',
        'english_files', 'parent_plugins', 'parent_files', 'english_state', 'parent_state', 'erased_topics',
        'cover', 'parent_world', 'cell_pairs', 'spanish_clips', 'clip_owners', 'clip_partners',
        'parent_said')

    def sibling(self, layer: str) -> Maps:
        """The maps of another layer of the same parent, sharing every cache
        of the parent this one has filled, so a check that reads two mod
        layers loads the parent once."""
        other = Maps(self.layout, layer)
        if other.parent != self.parent:
            raise MapError(f'layer {layer} has another parent than {self.layer.id}')
        for name in self.PARENT_ONLY:
            if name in self.__dict__:
                other.__dict__[name] = self.__dict__[name]
        other._orders = self._orders
        return other

    # --- light maps ---------------------------------------------------------

    @cached_property
    def registry(self) -> topic_registry.Registry:
        return topic_registry.read_registry(self.layout.place(self.parent, 'topics'))

    @cached_property
    def own_registry(self) -> topic_registry.Registry:
        """The layer's own `topics.tsv`: the Spanish id of each topic the
        mod adds, which the parent does not carry (plan G5). A layer that
        adds none has none."""
        return topic_registry.read_registry(self.layout.place(self.layer.id, 'topics'))

    @staticmethod
    def rows_of(registry: topic_registry.Registry) -> dict[str, set[str]]:
        out: dict[str, set[str]] = defaultdict(set)
        for row in registry.rows:
            if row.kind == 'Topic' and row.topic_en and row.topic_es:
                out[fold(row.topic_en)].add(row.topic_es)
        return out

    @cached_property
    def topic_rows(self) -> dict[str, set[str]]:
        """English Topic id (folded) -> the Spanish ids topics.tsv gives it."""
        return self.rows_of(self.registry)

    @cached_property
    def own_rows(self) -> dict[str, set[str]]:
        """English Topic id (folded) -> the Spanish id the layer's own
        topics.tsv gives a topic the parent lacks."""
        return self.rows_of(self.own_registry)

    @cached_property
    def es_to_en(self) -> dict[str, set[str]]:
        """Spanish topic id (folded) -> its English ids (folded), as
        `check_esm_reverts.registry_map` reads topics.tsv: the parent's rows
        and the layer's own."""
        out: dict[str, set[str]] = defaultdict(set)
        for registry in (self.registry, self.own_registry):
            for row in registry.rows:
                if row.topic_es and row.topic_en:
                    out[fold(row.topic_es)].add(fold(row.topic_en))
        return out

    @cached_property
    def overrides(self) -> overrides_module.Overrides:
        """The layer's declared changes to the mod's logic (tools/mods/overrides.py);
        a file it cannot read raises OverrideError, which no record is to
        blame for."""
        return overrides_module.read(self.layout, self.layer.id)

    def unsplit(self, topic: str, rec: Record) -> overrides_module.Override | None:
        """The row that keeps the mod's INFO `rec` of the English `topic`
        whole though the parent splits it by player sex, if any."""
        return self.overrides.unsplit(record_key(rec, topic))

    def split(self, topic: str, rec: Record) -> overrides_module.Override | None:
        """The row that splits the mod's INFO `rec` of the English `topic`
        by player sex though the parent does not, if any."""
        return self.overrides.split(record_key(rec, topic))

    def unsplit_lines(self) -> dict[tuple[str, str], overrides_module.Override]:
        """(Spanish topic, parent id), folded -> its row, for each line the
        layer keeps whole."""
        return self.override_lines(overrides_module.UNSPLIT)

    def split_lines(self) -> dict[tuple[str, str], overrides_module.Override]:
        """(Spanish topic, parent id), folded -> its row, for each line the
        layer splits by player sex itself."""
        return self.override_lines(overrides_module.SPLIT)

    def override_lines(self, change: str) -> dict[tuple[str, str], overrides_module.Override]:
        """(Spanish topic, parent id), folded -> its row, for each row of
        the change `change`."""
        out: dict[tuple[str, str], overrides_module.Override] = {}
        for rows in self.overrides.rows.values():
            for row in rows:
                if row.change != change:
                    continue
                _kind, topic, rid = row.record.split(':', 2)
                # Only a Topic is renamed (`topics_of`), and every Topic the
                # build maps has a row, so a topic with none is another kind.
                named = fold(topic) in self.topic_rows or fold(topic) in self.own_rows
                spanish, pid = self.info(topic, rid, 'Topic' if named else 'Greeting')
                out[(fold(spanish), fold(pid))] = row
        return out

    def own_problems(self) -> list[str]:
        """The layer's own rows that cannot name a new topic: one the
        parent already renames, two Spanish ids for one topic, or a Spanish
        id the parent's merged state already holds (the lines would join
        that topic)."""
        out: list[str] = []
        for english, spanish in sorted(self.own_rows.items()):
            if english in self.topic_rows:
                out.append(f'{self.own_registry.path}: the topic {english!r} is the parent\'s '
                           '(its topics.tsv renames it); a layer row may only name a new topic')
            if len({fold(s) for s in spanish}) > 1:
                out.append(f'{self.own_registry.path}: the topic {english!r} has '
                           f'{len(spanish)} Spanish ids ({", ".join(sorted(spanish))})')
            for name in sorted(spanish):
                if fold(name) in self.parent_state.topics:
                    out.append(f'{self.own_registry.path}: the Spanish id {name!r} of '
                               f'{english!r} is already a topic of the parent')
        return out

    def topics_of(self, english: str, kind: str = 'Topic') -> list[str]:
        """Every id the parent (or, for a topic the parent lacks, the layer)
        gives an English dialogue, in a fixed order: one for most topics,
        one per master for a topic the parent renames per master (G4),
        none for a topic nobody names. Only Topic ids differ between the
        languages."""
        if kind != 'Topic':
            return [english]
        found = self.topic_rows.get(fold(english)) or self.own_rows.get(fold(english), set())
        return sorted({fold(s): s for s in found}.values(), key=fold)

    def topic(self, english: str, kind: str = 'Topic') -> str:
        """The parent's id of an English dialogue: a Topic through
        topics.tsv (one Spanish id, the layer's own row for a topic the
        parent lacks, or an error), any other kind unchanged."""
        found = self.topics_of(english, kind)
        if len(found) != 1:
            if found:
                raise MapError(f'topic {english!r}: topics.tsv gives {len(found)} Spanish ids '
                               f'({", ".join(found)})', PER_MASTER)
            raise MapError(f'topic {english!r}: neither the parent\'s topics.tsv nor the '
                           f'layer\'s ({self.layout.place(self.layer.id, "topics").name}) '
                           'gives it a Spanish id; the owner names a new topic', NEW_TOPIC)
        return found[0]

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
        it regenerated the id, else the same id under the mapped topic. Of
        a topic the parent renames per master, the line goes to the one
        Spanish topic whose parent order holds its id (G4); a line none of
        them holds has no master to follow."""
        found = self.info_pairs.get((fold(topic), fold(rid)), [])
        if len(found) > 1:
            raise MapError(f'INFO {topic}/{rid}: align pairs it with '
                           + ', '.join(f'{t}/{i}' for t, i in found), 'INFO paired twice')
        if found:
            return found[0]
        topics = self.topics_of(topic, kind)
        if len(topics) < 2:
            return self.topic(topic, kind), rid
        holders = [name for name in topics if fold(rid) in self.parent_lines.get(fold(name), ())]
        if len(holders) != 1:
            raise MapError(f'INFO {topic}/{rid}: core renames {topic!r} per master '
                           f'({", ".join(topics)}) and '
                           + (f'{len(holders)} of them hold it' if holders else
                              'none holds it, so the line has no master to follow'),
                           'new INFO under a topic core renames per master')
        return holders[0], rid

    @cached_property
    def parent_dialogue(self) -> tuple[dict[str, set[str]],
                                       dict[tuple[str, str], list[tuple[Record, str]]],
                                       dict[tuple[str, str], Record]]:
        """One walk of the parent's dialogue files (`parent_plugins`):
        `parent_lines`, each line's sex copies in file order (`copies`,
        before its English test), and the record of each line that has
        copies (`split_line`). A later plugin's file replaces an earlier
        one's chain."""
        lines: dict[str, set[str]] = defaultdict(set)
        chains: dict[tuple[str, str], list[tuple[Record, str]]] = {}
        heads: dict[tuple[str, str], Record] = {}
        for plugin in self.parent_plugins:
            for path, records in plugin_files(plugin):
                if not Path(path).parent.name.endswith('_Dialogue'):
                    continue
                current = ''
                infos: list[Record] = []
                # The line the copies run after, and the chain so far.
                head: tuple[str, str] | None = None
                for rec in records:
                    if rec.get('type') == 'Dialogue':
                        current = '' if merge.deleted(rec) else fold(rec.get('id'))
                        infos, head = [], None
                    elif rec.get('type') == 'DialogueInfo' and current and \
                            not merge.deleted(rec):
                        rid = fold(rec.get('id'))
                        lines[current].add(rid)
                        prev = infos[-1] if infos else None
                        before = infos[-2] if len(infos) > 1 else None
                        copied = align.sex_copy_of(rec, prev, before)
                        if copied is not None and head is not None:
                            chains.setdefault(head, []).append((rec, copied))
                        else:
                            head = (current, rid)
                            chains.pop(head, None)
                            heads[head] = rec
                        infos.append(rec)
        return lines, chains, {key: heads[key] for key in chains}

    @property
    def parent_lines(self) -> dict[str, set[str]]:
        """Folded Spanish topic -> the folded ids of the live INFOs the
        parent's dialogue files put under it: the light index `info` reads
        for a topic renamed per master, which needs no merged state."""
        return self.parent_dialogue[0]

    def split_line(self, topic: str, rid: str) -> Record | None:
        """The parent's record of its line `rid` under the Spanish `topic`
        when the parent's file has copies after it (`copies`), else None."""
        return self.parent_dialogue[2].get((fold(topic), fold(rid)))

    def copies(self, topic: str, rid: str) -> list[tuple[Record, str]]:
        """The parent's copies of its line `rid` under the Spanish `topic`
        that split it by player or speaker sex (DEC-0388, DEC-0274), each
        with the id of the line it copies: the lines right after it in its
        file that copy it or one another (align.sex_copy_of) and have no
        English line of their own; empty for a line the parent does not
        split. Two English lines that differ only in speaker sex are no
        split. Read from the light index (`parent_dialogue`), so a check
        that keys the records the plugin emits (generate.mapped_keys) needs
        no merged state. A female twin is one by its id and filters alone
        (align.player_sex_copy_of); only a speaker-sex copy needs the
        English test, which loads the masters."""
        out: list[tuple[Record, str]] = []
        for rec, copied in self.parent_dialogue[1].get((fold(topic), fold(rid)), []):
            if fold(rec.get('id')) != fold(align.twin_id(copied)) and \
                    self.english_of(topic, str(rec.get('id'))) is not None:
                break
            out.append((rec, copied))
        return out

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
    def parent_plugins(self) -> list[Layer]:
        """The parent's plugins in load order, each record with the file it
        comes from: the one read of the parent's content. Every view of it
        (`parent_files`, `parent_dialogue`, a check's walk file by file,
        `plugin_files`) shares these records, so none reads the files again:
        a forked check gets the loader's parse only once
        (tools/tree/shared.py)."""
        return [load_plugin(str(directory)) for item in self.layout.ancestry(self.parent)
                for directory in self.layout.plugin_dirs(item.id)]

    @cached_property
    def parent_files(self) -> list[merge.File]:
        """The parent's content, in load order, as the engine reads it."""
        return [merge.File(plugin.name, plugin.masters, plugin.records)
                for plugin in self.parent_plugins]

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
    def parent_world(self) -> World:
        """The parent's cells (tools/mods/cells.py#World; imported here, as
        it raises MapError)."""
        from tools.mods.cells import World
        return World(self.english_files, self.parent_files)

    @cached_property
    def world(self) -> World:
        """The parent's cells for the mod's cell records, with the layer's
        own names for the interiors its mod adds (its `cells.tsv`)."""
        from tools.mods.cells import read_own
        return self.parent_world.naming(read_own(self.layout.place(self.layer.id, 'cells')))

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

    def cell_within(self, english: str, spanish: str) -> None:
        """Refuse a Spanish cell value a `cell` override row writes for the
        English `english` (tools/mods/overrides.py) unless it covers some
        of the English value's cells and no other."""
        target = self.cover.english((False, english))
        got = self.cover.runtime((False, spanish))
        if not got or not got <= target:
            extra = self.cover.shown(got - target)
            raise MapError(f'cell value {spanish!r} for {english!r} covers '
                           + (f'cells the English does not: {", ".join(extra)}' if got
                              else 'no cell'), CELL_VALUE)

    def exact_cell(self, value: str) -> str:
        """The Spanish name of the cell an exact cell argument names: the
        layer's own for an interior its mod adds, else the parent's pair."""
        own = self.world.own.get(fold(value))
        if own is not None:
            return own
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


    # --- voice ----------------------------------------------------------------

    @cached_property
    def spanish_clips(self) -> frozenset[str]:
        """The folded clip keys (`clip_key`) of the Spanish clips the
        parent's ancestry ships under its `audio` part: a line on one of
        those paths plays Spanish."""
        out: set[str] = set()
        for item in self.layout.ancestry(self.parent):
            if not self.layout.has(item.id, 'audio'):
                continue
            base = self.layout.place(item.id, 'audio')
            if base.is_dir():
                out.update(path.relative_to(base).as_posix().lower() for path in base.rglob('*')
                           if path.is_file() and path.suffix.lower() in AUDIO_SUFFIXES)
        return frozenset(out)

    @cached_property
    def own_clips(self) -> frozenset[str]:
        """The folded clip keys of the clips the layer's own `audio` holds
        (plan/261103-1304/D6). They decide where a twin plays, never a
        line's text: each was recorded from the built text."""
        base = self.layout.place(self.layer.id, 'audio')
        if not base.is_dir():
            return frozenset()
        return frozenset(path.relative_to(base).as_posix().lower() for path in base.rglob('*')
                         if path.is_file() and path.suffix.lower() in AUDIO_SUFFIXES)

    def spanish_clip(self, sound_path: str) -> str | None:
        """The folded clip key a sound path plays when it is a Spanish clip
        of the parent's, else None."""
        key = clip_key(sound_path)
        return key if key and key in self.spanish_clips else None

    @cached_property
    def clip_owners(self) -> dict[str, list[Record]]:
        """Folded clip key -> the parent's lines that own that Spanish clip,
        in load order: each live line on its path, less a female twin that
        plays its male line's clip, which owns none (DEC-0415)."""
        out: dict[str, list[Record]] = defaultdict(list)
        clips = self.spanish_clips
        for content in self.parent_files:
            before: Record | None = None
            for rec in content.records:
                prev, before = before, (rec if rec.get('type') == 'DialogueInfo' else None)
                key = clip_key(str(rec.get('sound_path') or '')) \
                    if rec.get('type') == 'DialogueInfo' else ''
                if not key or key not in clips or merge.deleted(rec):
                    continue
                if prev is not None and align.player_sex_copy_of(rec, prev) is not None \
                        and align.twin_sound(rec, prev) == 'male':
                    continue
                out[key].append(rec)
        return dict(out)

    @cached_property
    def parent_said(self) -> dict[said_table.Key, said_table.Said]:
        """The parent's `said` rows (tools/tree/said.py): what the recording
        of each of its lines says; a malformed row is the `said` check's."""
        return said_table.read(self.layout, self.parent)[0]

    @cached_property
    def clip_partners(self) -> dict[tuple[str, str], list[ClipPartner]]:
        """(folded clip key, English) -> the parent's live lines that play
        that recording and translate that English: the donors a new mod
        line on the clip with those words takes its Spanish from
        (tools/mods/generate.py#clip_donors). Read from the parent's merged
        state (`parent_order`), so a line a later file re-records or
        deletes counts as the engine holds it; each with the sex copies
        that follow it there. A line's English is its master's text, and
        also that of the parent's `said` row for it (tools/tree/said.py),
        so the words its recording says match too. A line with no English
        of its own (a twin) is no donor: it comes with its line."""
        said = self.parent_said
        out: dict[tuple[str, str], list[ClipPartner]] = defaultdict(list)
        for found in self.parent_state.topics.values():
            topic = str(found.record.get('id'))
            heads: list[ClipPartner] = []
            head: ClipPartner | None = None
            lines = self.parent_order(topic)[0]
            for n, line in enumerate(lines):
                rec = line.record
                rid = str(rec.get('id'))
                prev = lines[n - 1].record if n else None
                before = lines[n - 2].record if n > 1 else None
                english = self.english_of(topic, rid)
                copied = align.sex_copy_of(rec, prev, before)
                if copied is not None and head is not None and (
                        fold(rid) == fold(align.twin_id(copied)) or english is None):
                    head.chain.append((rec, copied))
                    head.chain_files.append(line.file)
                    continue
                head = None
                if english is None:
                    continue
                en_topic = self.english_state.topics.get(fold(english[0]))
                en_line = en_topic.order.lines.get(fold(english[1])) if en_topic else None
                if en_line is None:
                    continue
                head = ClipPartner(topic, rec, en_line.record, [], line.file)
                heads.append(head)
            for partner in heads:
                key = clip_key(str(partner.record.get('sound_path') or ''))
                if not key:
                    continue
                texts = {str(partner.english.get('text') or '')}
                row = said.get((topic.lower(), partner.id))
                if row is not None:
                    texts.add(row.english)
                for text in sorted(texts - {''}):
                    out[(key, text)].append(partner)
        return dict(out)


@dataclass
class ClipPartner:
    """One of the parent's lines on a clip (`Maps.clip_partners`): its
    Spanish topic, its live record, its English line's record, and the sex
    copies that follow it in the parent's merged order, each with the id
    of the line it copies (as `Maps.copies` gives them); and the content
    file each of the line and its copies wins from (`merge.Line.file`), so
    a check reads that plugin's verdict of it, not an earlier one's."""
    topic: str
    record: Record
    english: Record
    chain: list[tuple[Record, str]] = field(default_factory=list)
    file: str = ''
    chain_files: list[str] = field(default_factory=list)

    @property
    def id(self) -> str:
        return str(self.record.get('id'))

    @property
    def shown(self) -> str:
        return f'{self.topic}:{self.id}'


def plugin_files(plugin: Layer) -> Iterator[tuple[str, list[Record]]]:
    """Each file of a loaded plugin with its records, in load order: the
    runs of `Layer.paths`. The header file is not among them, and a file
    with no records yields nothing."""
    start = 0
    for n in range(1, len(plugin.records) + 1):
        if n == len(plugin.records) or plugin.paths[n] != plugin.paths[start]:
            yield plugin.paths[start], plugin.records[start:n]
            start = n


def clip_key(sound_path: str) -> str:
    """A sound path as the audio tree keys it: forward slashes, no leading
    `Vo/`, folded (tools/voice/voice_stale.py#clip_key, folded)."""
    parts = [part for part in sound_path.replace('\\', '/').split('/') if part]
    if parts and parts[0].lower() == 'vo':
        parts = parts[1:]
    return '/'.join(parts).lower()

