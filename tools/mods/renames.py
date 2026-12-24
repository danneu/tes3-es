"""The one reader of a parent layer's rename maps for a mod layer (plan D5).

A mod layer's records name English topics, INFO ids and script literals;
its parent (core) renamed some of them. A cell keeps its English name in
every layer (DEC-0634), so this module maps none. Both the generator
(tools/mods/generate.py) and the mod layer's checks ask this module, so
they cannot disagree, and nothing copies a map into the layer:

  topics    an English topic id -> the parent's Spanish id (topics.tsv),
            one Spanish id across the masters or an error; a topic the
            parent renames per master has one Spanish id per master
            (`topics_of`), and an AddTopic of it takes the layer's recorded
            destination (`addtopic`, tools/mods/split_topics.py); a topic
            the parent lacks takes the layer's own `topics.tsv` row
            (`own_rows`, plan G5), whose Spanish id is new too unless its
            note declares that it folds into a topic of the parent
            (`folds`);
  infos     an English INFO -> the parent's paired id (align's id pairs,
            `tools/tree/align.py#id_pairs_path`, else the same id under the
            one Spanish topic that holds it, else the layer's recorded
            destination) and back;
  literals  a script's English visible literal -> the parent's Spanish one,
            paired by position (plan E7).

It also holds the parent's merged state (`merge.load` over the English
masters and the parent's content), which says which record of the parent
is live, in which file, and in what order a topic's lines are. Every part
loads on first use: `layer-clash` needs only the light maps.

The parent is core or a mod layer (plan/261126-1044/D2). Every map reads
the parent's whole ancestry, each ancestor alike: its English files, its
Spanish content, its `topics.tsv` rows and its `said` rows; the INFO pairs
are the translation layer's (tools/layout.py#Tree.translation). So a mod
layer on a mod layer sees the parent mod's records as its parent's.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from functools import cached_property
import os
from pathlib import Path
from typing import Any

from tools.checks.check_esm_reverts import Layer, load_plugin
from tools.checks import deviations
from tools.layout import Tree
from tools.links import topics as topic_registry
from tools.mods import merge, overlay, overrides as overrides_module, source, split_topics
from tools.mods.source import SourceError, record_key
from tools.tree import align, said as said_table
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


class InputError(MapError):
    """An input of the whole chain is missing or broken (an ancestor's
    build, an English dump, a pinned mod): no record is to blame, so the
    generator stops at the first one instead of refusing every record
    (tools/mods/generate.py#Generator.emit)."""


class held_property(cached_property[Any]):
    """A `cached_property` that also keeps a failure: a later read raises
    the same error at once instead of loading again. A load that fails
    stays failed for the run, and a caller that refuses one record per
    failure would otherwise repeat the load once per record (Regression:
    `just ctx --layer tamriel-rebuilt` with no tamriel-data build re-read
    core's plugin for each of TR's records, for hours)."""

    def __get__(self, instance: Any, owner: type | None = None) -> Any:  # type: ignore[override]
        if instance is None:
            return self
        failed = instance.__dict__.get(FAILED, {}).get(self.attrname)
        if failed is not None:
            raise failed.with_traceback(None)
        try:
            return super().__get__(instance, owner)
        except Exception as error:
            instance.__dict__.setdefault(FAILED, {})[self.attrname] = error
            raise


# Where an instance keeps the failures of its `held_property`s.
FAILED = '_held_failures'


# Refusal reasons more than one lookup gives.
PER_MASTER = 'topic core renames per master'
NEW_TOPIC = 'new topic'
FOLD_CLASH = 'INFO id the parent holds under the topic its topic folds into'
LITERALS = "literals core's script pairs by position do not match"
# What decides who says a line and when, which two copies of one line are
# told apart by (`Maps.held_copies`).
LOGIC: tuple[str, ...] = ('speaker_id', 'speaker_race', 'speaker_class', 'speaker_faction',
                          'speaker_cell', 'player_faction', 'data', 'filters')
COPY_UNCLEAR = 'which English copy the parent holds is unclear'
# The audio files a Spanish clip is (tools/voice/voice_progress.py#AUDIO_SUFFIXES).
AUDIO_SUFFIXES: frozenset[str] = frozenset({'.mp3', '.wav'})


fold = merge.fold


class Maps:
    """The parent's maps and merged state, seen from one mod layer."""

    def __init__(self, layout: Tree, layer: str, world: bool = True, *,
                 on_source: Callable[[str, list[merge.Record]], None] | None = None) -> None:
        """Without `world`, each mod ancestor's records are read without the
        world's bulk (tools/mods/source.py#WORLD_FIELDS). `on_source` reads
        each verified mod's records before the merge changes topic order."""
        self.layout = layout
        self.world = world
        self.locations: dict[str, tuple[Path, str]] = {}
        self.on_source = on_source
        self.layer = layout.layer(layer)
        if self.layer.parent is None:
            raise MapError(f'layer {self.layer.id} has no parent')
        self.parent = self.layer.parent
        # The parent may be a mod layer (plan/261126-1044/D2): every view
        # here reads the parent's whole ancestry, each ancestor giving the
        # same things whatever its kind (`english_files`, `spanish`,
        # `registries`), so no reader asks which kind of parent it has.
        self.masters: list[str] = layout.masters(self.parent)
        # The translation layer whose alignment pairs the INFOs.
        self.translation: str = layout.translation(self.parent)
        self._orders: dict[str, tuple[list[merge.Line], dict[str, int]]] = {}

    # The caches that read only the parent, which `sibling` shares.
    PARENT_ONLY: tuple[str, ...] = (
        'registries', 'registry', 'topic_rows', 'id_pairs', 'info_pairs', 'info_back',
        'parent_dialogue', 'english_files', 'translations', 'parent_plugins', 'parent_files',
        'english_state', 'parent_state', 'erased_topics', 'held_copies', 'spanish_clips', 'clip_owners',
        'clip_says', 'clip_partners', 'parent_said', 'translation_states', 'core_names')

    def sibling(self, layer: str) -> Maps:
        """The maps of another layer of the same parent, sharing every cache
        of the parent this one has filled, so a check that reads two mod
        layers loads the parent once."""
        other = Maps(self.layout, layer, self.world)
        if other.parent != self.parent:
            raise MapError(f'layer {layer} has another parent than {self.layer.id}')
        for name in self.PARENT_ONLY:
            if name in self.__dict__:
                other.__dict__[name] = self.__dict__[name]
        other._orders = self._orders
        return other

    # --- light maps ---------------------------------------------------------

    @held_property
    def registries(self) -> list[topic_registry.Registry]:
        """The `topics.tsv` of each layer of the parent's ancestry, root
        first: a translation layer's renames and a mod layer's new topics
        are alike the parent's Spanish ids to this layer."""
        return [topic_registry.read_registry(self.layout.place(item.id, 'topics'))
                for item in self.layout.ancestry(self.parent)]

    @held_property
    def registry(self) -> topic_registry.Registry:
        """The translation layer's `topics.tsv` (`translation`), whose
        rows the link tools read beside its aligned table."""
        return self.registries[[item.id for item in self.layout.ancestry(self.parent)]
                               .index(self.translation)]

    @held_property
    def own_registry(self) -> topic_registry.Registry:
        """The layer's own `topics.tsv`: the Spanish id of each topic the
        mod adds, which the parent does not carry (plan G5). A layer that
        adds none has none."""
        return topic_registry.read_registry(self.layout.place(self.layer.id, 'topics'))

    @staticmethod
    def rows_of(*registries: topic_registry.Registry) -> dict[str, set[str]]:
        """English Topic id (folded) -> the Spanish ids the rows give it,
        a fold's included: a topic core holds under another English id's
        Spanish record takes that id (tools/links/topics.py#fold_targets)."""
        out: dict[str, set[str]] = defaultdict(set)
        for registry in registries:
            for row in registry.rows:
                spanish = registry.spanish(row)
                if row.kind == 'Topic' and row.topic_en and spanish:
                    out[fold(row.topic_en)].add(spanish)
        return out

    @held_property
    def topic_rows(self) -> dict[str, set[str]]:
        """English Topic id (folded) -> the Spanish ids the parent's
        ancestry's topics.tsv files give it (`registries`)."""
        return self.rows_of(*self.registries)

    @held_property
    def own_rows(self) -> dict[str, set[str]]:
        """English Topic id (folded) -> the Spanish id the layer's own
        topics.tsv gives a topic the parent lacks."""
        return self.rows_of(self.own_registry)

    @held_property
    def folds(self) -> dict[str, str]:
        """English Topic id (folded) -> the parent's Spanish id (folded) of
        each own row that declares a fold: the mod's topic is one the
        parent's Spanish already holds, as where the mod mends a slip in
        the English id. Its note reads `<DEV id>: <why>`, a live entry of
        this layer (tools/checks/deviations.py#note_problem), as a fold
        within one master does (tools/links/topics.py#fold_targets).
        `own_problems` holds each to a topic of the parent."""
        rows = [row for row in self.own_registry.rows if row.kind == 'Topic' and row.topic_en
                and row.topic_es and deviations.NOTE.fullmatch(row.note)]
        if not rows:
            return {}
        live = deviations.live_ids(self.layout, self.layer.id)
        return {fold(row.topic_en): fold(row.topic_es) for row in rows
                if deviations.note_problem(row.note, live) is None}

    @held_property
    def es_to_en(self) -> dict[str, set[str]]:
        """Spanish topic id (folded) -> its English ids (folded), as
        `check_esm_reverts.registry_map` reads topics.tsv, a fold's rows
        included (`rows_of`): the rows of the parent's ancestry and the
        layer's own."""
        out: dict[str, set[str]] = defaultdict(set)
        for registry in (*self.registries, self.own_registry):
            for row in registry.rows:
                spanish = registry.spanish(row)
                if spanish and row.topic_en:
                    out[fold(spanish)].add(fold(row.topic_en))
        return out

    @held_property
    def overrides(self) -> overrides_module.Overrides:
        """The layer's declared changes to the mod's logic (tools/mods/overrides.py);
        a file it cannot read raises OverrideError, which no record is to
        blame for."""
        return overrides_module.read(self.layout, self.layer.id)

    @held_property
    def split_topics(self) -> split_topics.Table:
        """The layer's destinations for the topics the parent renames per
        master (tools/mods/split_topics.py); a file it cannot read is a
        MapError no record is to blame for."""
        try:
            return split_topics.read(self.layout, self.layer.id)
        except split_topics.SplitTopicError as error:
            raise MapError(str(error)) from error

    def destination(self, english: str, record: str) -> str:
        """The Spanish id a use of the English topic `english`, which the
        parent renames per master, takes in the source record of pin key
        `record`: the row the layer records for it (`split_topics`), never
        a registry row of the parent's. A use no row covers is refused, and
        so is a row that names none of the topic's Spanish ids."""
        halves = self.topics_of(english)
        row = self.split_topics.row(english, record)
        if row is None:
            raise MapError(f'the parent renames {english!r} per master '
                           f'({", ".join(halves)}) and the layer records no destination for '
                           f'it: a `{split_topics.ALL}` row of the topic or a row of the record '
                           f'in {self.layout.place(self.layer.id, "split-topics").name}, '
                           'with the English evidence', split_topics.UNRECORDED)
        found = [name for name in halves if fold(name) == fold(row.spanish)]
        if not found:
            raise MapError(f'{row.where}: {row.spanish!r} is not one of the parent\'s ids of '
                           f'{english!r} ({", ".join(halves)})', split_topics.NOT_A_HALF)
        return found[0]

    def addtopic(self, english: str, record: str) -> str:
        """The parent's id an AddTopic of the English topic `english` names
        in the source record of pin key `record`: the topic's one Spanish id
        (`topic`), or of a topic the parent renames per master, the layer's
        recorded destination (`destination`)."""
        if len(self.topics_of(english)) > 1:
            return self.destination(english, record)
        return self.topic(english)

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

    @held_property
    def speaker_split_lines(self) -> dict[tuple[str, str], overrides_module.Override]:
        """(Spanish topic, parent id), folded -> its row, for each line of
        the parent the layer splits by speaker sex (tools/mods/overrides.py
        `speaker-split`)."""
        return self.override_lines(overrides_module.SPEAKER_SPLIT)

    def override_lines(self, change: str) -> dict[tuple[str, str], overrides_module.Override]:
        """(Spanish topic, parent id), folded -> its row, for each row of
        the change `change`."""
        out: dict[tuple[str, str], overrides_module.Override] = {}
        for rows in self.overrides.rows.values():
            for row in rows:
                if row.change != change:
                    continue
                spanish, pid = self.override_line(row.record)
                out[(fold(spanish), fold(pid))] = row
        return out

    def override_line(self, key: str) -> tuple[str, str]:
        """(Spanish topic, parent id) of the INFO of pin key `key`."""
        _kind, topic, rid = key.split(':', 2)
        # Only a Topic is renamed (`topics_of`), and every Topic the
        # build maps has a row, so a topic with none is another kind.
        named = fold(topic) in self.topic_rows or fold(topic) in self.own_rows
        return self.info(topic, rid, 'Topic' if named else 'Greeting')

    def parent_line(self, key: str) -> Record | None:
        """The parent's live record of the mod's INFO of pin key `key`, None
        for a line it lacks. Of a line the parent splits by player sex, less
        the PcSex filter of the split, which the build gives each half
        itself (tools/mods/generate.py#Generator.split)."""
        topic, rid = self.override_line(key)
        order, places = self.parent_order(topic)
        at = places.get(fold(rid))
        if at is None:
            return None
        rec = order[at].record
        if any(align.pc_sex(half) is not None for half, _of in self.copies(topic, rid)):
            return dict(rec, filters=[f for f in rec.get('filters') or []
                                      if f.get('function') != align.PC_SEX])
        return rec

    def declared(self, key: str, rec: Record) -> Record:
        """The mod's INFO `rec` of pin key `key` with the filters the layer
        declares for it (tools/mods/overrides.py#Overrides.filters): the
        build and every reader of the source's filters ask here, so all
        judge the line by the filters the plugin writes."""
        if not any(row.changes_filters for row in self.overrides.of(key)):
            return rec
        return dict(rec, filters=self.overrides.filters(key, rec, lambda: self.parent_line(key)))

    def own_problems(self) -> list[str]:
        """The layer's own rows that cannot name a new topic: one the
        parent already renames, two Spanish ids for one topic, or a Spanish
        id the parent's merged state already holds (the lines would join
        that topic) with no declared fold (`folds`). A fold names a topic
        the parent holds, spelled as the parent spells it."""
        out: list[str] = []
        for english, spanish in sorted(self.own_rows.items()):
            if english in self.topic_rows:
                out.append(f'{self.own_registry.path}: the topic {english!r} is the parent\'s '
                           '(its topics.tsv renames it); a layer row may only name a new topic')
            if len({fold(s) for s in spanish}) > 1:
                out.append(f'{self.own_registry.path}: the topic {english!r} has '
                           f'{len(spanish)} Spanish ids ({", ".join(sorted(spanish))})')
            for name in sorted(spanish):
                held = self.parent_state.topics.get(fold(name))
                where = f'{self.own_registry.path}: the Spanish id {name!r} of {english!r} '
                if english not in self.folds:
                    if held is not None:
                        out.append(where + 'is already a topic of the parent; a fold into it is '
                                   'declared by a note `<DEV id>: <why>` that names a live '
                                   'entry of the layer\'s DEVIATIONS.md')
                elif held is None:
                    out.append(where + 'is no topic of the parent, and its note declares a fold '
                               'into one')
                elif held.record.get('id') != name:
                    out.append(where + f'folds into the parent\'s {held.record.get("id")!r}: '
                               'spell it so')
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

    @held_property
    def held_copies(self) -> dict[tuple[str, str], tuple[str, list[str]]]:
        """(Spanish topic, INFO id), folded -> the English topic (folded)
        whose copy of the line the parent holds, and every English topic
        with a live copy, for each line the English masters ship under two
        English topics the parent folds into one (tools/links/topics.py
        #fold_targets). The Spanish topic holds one line of an id, so the
        parent keeps one copy's logic (`LOGIC`): that names the copy, and of
        copies alike in logic, the one whose row names the Spanish record.
        Empty when neither names one."""
        english: dict[str, set[str]] = defaultdict(set)
        for name, found in self.topic_rows.items():
            for spanish in found:
                english[fold(spanish)].add(name)
        record = {fold(row.topic_en) for registry in self.registries for row in registry.rows
                  if row.kind == 'Topic' and row.topic_es}
        out: dict[tuple[str, str], tuple[str, list[str]]] = {}
        for spanish, names in english.items():
            if len(names) < 2:
                continue
            copies: dict[str, dict[str, Record]] = defaultdict(dict)
            for name in sorted(names):
                topic = self.english_state.topics.get(name)
                for line in topic.order.final() if topic is not None else []:
                    copies[fold(line.record.get('id'))][name] = line.record
            for rid, found_in in copies.items():
                if len(found_in) < 2:
                    continue
                lines, places = self.parent_order(spanish)
                if rid not in places:
                    continue
                mine = logic(lines[places[rid]].record)
                same = [name for name, rec in found_in.items() if logic(rec) == mine]
                if len(same) > 1:
                    same = [name for name in same if name in record]
                out[(spanish, rid)] = (same[0] if len(same) == 1 else '', list(found_in))
        return out

    def spare_copy(self, topic: str, rid: str, kind: str = 'Topic') -> bool:
        """Whether the English INFO `rid` of `topic` is a copy the parent
        dropped: the parent folds `topic` into the Spanish topic of another
        English one that ships the line too, and holds that one's copy
        (`held_copies`). The mod's edit of it changes no line of the Spanish
        game, so no plugin writes it: written, it would replace the copy the
        mod left alone. An error when the parent's line does not say which
        copy it is."""
        topics = self.topics_of(topic, kind)
        # The light tests first: most lines need no merged state.
        if kind != 'Topic' or len(topics) != 1 or not self.holders(topics, rid) \
                or not self.folded_together(topic):
            return False
        found = self.held_copies.get((fold(topics[0]), fold(rid)))
        if found is None or fold(topic) not in found[1]:
            return False
        if not found[0]:
            raise MapError(f'INFO {topic}/{rid}: the masters ship the line under '
                           f'{", ".join(map(repr, found[1]))}, which the parent folds into '
                           f'{topics[0]!r}, and its line there does not say whose copy it is',
                           COPY_UNCLEAR)
        return found[0] != fold(topic)

    def folded_together(self, topic: str) -> bool:
        """Whether the parent gives another English topic the Spanish id
        of `topic` too."""
        mine = {fold(name) for name in self.topic_rows.get(fold(topic), ())}
        return any(mine & {fold(name) for name in found}
                   for other, found in self.topic_rows.items() if other != fold(topic))

    def copy_problems(self, records: list[Record]) -> list[str]:
        """Where the source `records` change one of two English topics the
        parent folds into one, and the Spanish cannot follow: the mod
        deletes a topic, or deletes or gives other logic to the copy of a
        line the parent holds (`held_copies`), and leaves the other alone.
        The English game still has that other, the Spanish one does not."""
        out: list[str] = []
        lines: dict[tuple[str, str], Record] = {}
        gone: list[str] = []
        topic = ''
        for rec in records:
            if rec.get('type') == 'Dialogue':
                topic = str(rec['id']) if rec.get('dialogue_type') == 'Topic' or merge.deleted(rec) \
                    else ''
                if topic and merge.deleted(rec) and fold(topic) in self.topic_rows:
                    gone.append(topic)
            elif rec.get('type') == 'DialogueInfo' and topic and fold(topic) in self.topic_rows:
                lines[(fold(topic), fold(rec.get('id')))] = rec
        for name in gone:
            left = [other for other, found in self.topic_rows.items()
                    if other not in {fold(each) for each in gone}
                    and other in self.english_state.topics
                    and {fold(s) for s in found} & {fold(s) for s in self.topics_of(name)}]
            if left:
                out.append(f'Dialogue:{name}: the mod deletes the topic, and the parent holds '
                           f'{", ".join(map(repr, sorted(left)))} in the same Spanish topic, '
                           'which the mod leaves')
        for (name, rid), rec in lines.items():
            if not self.folded_together(name):
                continue
            for spanish in self.topics_of(name):
                held, copies = self.held_copies.get((fold(spanish), rid), ('', []))
                left = [other for other in copies if other != name and (other, rid) not in lines
                        and other not in {fold(each) for each in gone}]
                if held != name or not left:
                    continue
                known = self.english_state.topics[name].order.lines[rid].record
                if merge.deleted(rec) or logic(rec) != logic(known):
                    out.append(f'DialogueInfo:{name}:{rid}: the mod changes who says this copy of '
                               f'the line, which {spanish!r} holds, and leaves the copy under '
                               f'{", ".join(map(repr, left))}, which the Spanish game then lacks')
        return out

    def erased_by(self, rec: Record) -> list[str]:
        """The ids a DELETED Dialogue `rec` of the mod erases from the
        parent: every one of `topics_of` the parent still holds, else the
        English id alone, which erases nothing. The type comes from the
        English masters, since a deleted record's own can be lost
        (references/openmw, components/esm3/loaddial.cpp#Dialogue::loadData)."""
        english = str(rec['id'])
        held = self.english_state.topics.get(fold(english))
        kind = str((held.record if held is not None else rec).get('dialogue_type'))
        return [name for name in self.topics_of(english, kind)
                if fold(name) in self.parent_state.topics] or [english]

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

    @held_property
    def id_pairs(self) -> list[align.IdPair]:
        """The translation layer's id pairs (`translation`): a mod layer
        keeps each INFO id it does not pair, so a mod ancestor adds none."""
        path = align.id_pairs_path(str(self.layout.aligned(self.translation)))
        try:
            return align.read_id_pairs(path)
        except OSError as error:
            raise MapError(f'{os.path.relpath(path, self.layout.root)} is missing; '
                           f'run `just align` first ({error})') from error

    @held_property
    def info_pairs(self) -> dict[tuple[str, str], list[tuple[str, str]]]:
        """(English topic, English id), folded -> (Spanish topic, parent id)."""
        out: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(list)
        for pair in self.id_pairs:
            out[(fold(pair['en_topic']), fold(pair['en_id']))].append(
                (pair['topic'], pair['id']))
        return out

    @held_property
    def info_back(self) -> dict[tuple[str, str], tuple[str, str]]:
        """(Spanish topic, parent id), folded -> (English topic, English id)."""
        return {(fold(p['topic']), fold(p['id'])): (p['en_topic'], p['en_id'])
                for p in self.id_pairs}

    def info(self, topic: str, rid: str, kind: str = 'Topic') -> tuple[str, str]:
        """(Spanish topic, parent id) of an English INFO: align's pair when
        it regenerated the id, else the same id under the mapped topic. Of
        a topic the parent renames per master, the line keeps its pair: the
        one Spanish topic whose parent lines hold its id (G4); a line none
        of them holds takes the layer's recorded destination
        (`destination`, plan/261126-1044/D3). A line of a topic the layer
        folds into the parent's (`folds`) is a new one there, so an id the
        parent holds there is another English topic's line, and an error."""
        found = self.info_pairs.get((fold(topic), fold(rid)), [])
        if len(found) > 1:
            raise MapError(f'INFO {topic}/{rid}: align pairs it with '
                           + ', '.join(f'{t}/{i}' for t, i in found), 'INFO paired twice')
        if found:
            return found[0]
        topics = self.topics_of(topic, kind)
        if len(topics) < 2:
            spanish = self.topic(topic, kind)
            if kind == 'Topic' and fold(topic) in self.folds and self.holders([spanish], rid):
                raise MapError(f'INFO {topic}/{rid}: the layer folds {topic!r} into {spanish!r}, '
                               'which holds a line of that id already', FOLD_CLASH)
            return spanish, rid
        holders = self.holders(topics, rid)
        if len(holders) > 1:
            raise MapError(f'INFO {topic}/{rid}: the parent renames {topic!r} per master '
                           f'({", ".join(topics)}) and {len(holders)} of them hold it',
                           'INFO held under two Spanish ids of its topic')
        if holders:
            return holders[0], rid
        return self.destination(topic, record_key({'type': 'DialogueInfo', 'id': rid}, topic)), rid

    def holders(self, topics: list[str], rid: str) -> list[str]:
        """The Spanish ids of `topics` whose parent lines hold the id `rid`."""
        return [name for name in topics if fold(rid) in self.parent_lines.get(fold(name), ())]

    def needs_destination(self, topic: str, rid: str, kind: str = 'Topic') -> bool:
        """Whether `info` places the English INFO `rid` of `topic` by the
        layer's recorded destination: a line of a topic the parent renames
        per master that align does not pair and no Spanish id holds."""
        topics = self.topics_of(topic, kind)
        return (len(topics) > 1 and not self.info_pairs.get((fold(topic), fold(rid)))
                and not self.holders(topics, rid))

    @held_property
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
            for _path, records in plugin_files(plugin):
                # Every file is walked, not only a plugin folder's dialogue
                # files: a mod ancestor's records are one list, its topics
                # among its other records, and only a topic and its lines
                # change what the walk keeps.
                current = ''
                infos: list[Record] = []
                # The line the copies run after, and the chain so far.
                head: tuple[str, str] | None = None
                for rec in records:
                    if rec.get('type') == 'Dialogue':
                        current, infos, head = fold(rec.get('id')), [], None
                        if merge.deleted(rec):
                            lines.pop(current, None)
                            for gone in [key for key in heads if key[0] == current]:
                                del heads[gone]
                                chains.pop(gone, None)
                            current = ''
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

    def load_source(self, layer: str) -> source.Source:
        """Keep the checked path and digest so a later cell read in this
        game can use the same dump without parsing the pin again."""
        loaded = source.load(self.layout, layer, world=self.world)
        self.locations[layer] = loaded.path, loaded.pin.sha256
        if self.on_source is not None:
            self.on_source(layer, loaded.records)
        return loaded

    @held_property
    def english_files(self) -> list[merge.File]:
        """The English files of the parent's ancestry, in load order
        (tools/layout.py#Tree.english_names): each layer's masters' dumps,
        and a mod ancestor's pinned English mod after them."""
        out: list[merge.File] = []
        for item in self.layout.ancestry(self.parent):
            for master in item.masters:
                path = self.layout.english(master)
                if not path.is_file():
                    raise InputError(f'{path.relative_to(self.layout.root)} is missing; '
                                     'run `just align` first')
                data = load_english(path)
                records = data if isinstance(data, list) else [data]
                out.append(merge.plugin_file(f'{master}.esm', records))
            if item.mod is not None:
                try:
                    loaded = self.load_source(item.id)
                    out.append(overlay.english_file(self.layout, item.id, loaded)[0])
                except (overlay.OverlayError, SourceError) as error:
                    raise InputError(f'layer {item.id}: {error}') from error
        return out

    @held_property
    def translations(self) -> dict[str, list[Layer]]:
        """Both views of a translation plugin share the loader's one parse."""
        return {item.id: [load_plugin(str(path)) for path in self.layout.plugin_dirs(item.id)]
                for item in self.layout.ancestry(self.parent)}

    def spanish(self, *, shipped: bool) -> Iterator[Layer]:
        """The parent's plugins in load order. A mod has two views.
        Read only the one the caller needs, checking its build either way."""
        from tools.mods import generate  # it imports this module
        for item in self.layout.ancestry(self.parent):
            yield from self.translations[item.id]
            if item.overlay is None:
                continue
            try:
                if shipped:
                    # Name a missing build before its overlay, without parsing both.
                    generate.require_file(self.layout, generate.built_json(self.layout, item.id))
                    records = generate.read_shipped(self.layout, item.id)
                else:
                    records = generate.read_built(self.layout, item.id, self.world)
                    generate.require_file(self.layout, generate.shipped_json(self.layout, item.id))
            except generate.GenerateError as error:
                raise InputError(f'layer {item.id}: {error}') from error
            body = [r for r in records if r.get('type') not in ('Header', 'TES3')]
            paths: list[str] = []
            if not shipped:
                body = carried_in_place(body)
                paths = [str(generate.built_json(self.layout, item.id))] * len(body)
            yield Layer(item.overlay, merge.header_masters(records), body, paths)

    @held_property
    def parent_plugins(self) -> list[Layer]:
        """Walk built records with their source paths and a split line
        before its copies, even when the build moved it (`carried_in_place`)."""
        return list(self.spanish(shipped=False))

    @held_property
    def parent_files(self) -> list[merge.File]:
        """Load the shipped overlays after `english_files` as the engine
        does. An overlay restates each line twice."""
        return [merge.File(p.name, p.masters, p.records) for p in self.spanish(shipped=True)]

    @held_property
    def english_state(self) -> merge.State:
        return merge.load(self.english_files)

    @held_property
    def parent_state(self) -> merge.State:
        return merge.load(self.english_files + self.parent_files)

    @held_property
    def translation_states(self) -> tuple[merge.State, merge.State]:
        """The translation layer's English and Spanish merged states
        (`translation`): the parent's own when the parent is it, else the
        load-order prefix of the parent's files that ends with it, so no
        mod ancestor's records count."""
        if self.parent == self.translation:
            return self.english_state, self.parent_state
        english = spanish = 0
        for item in self.layout.ancestry(self.translation):
            english += len(item.masters) + (item.mod is not None)
            spanish += len(self.layout.plugin_dirs(item.id)) + (item.overlay is not None)
        files = self.english_files[:english]
        return merge.load(files), merge.load(files + self.parent_files[:spanish])

    @held_property
    def core_names(self) -> dict[tuple[str, str], frozenset[str]]:
        """(name kind, English name) -> every Spanish name the translation
        layer's live records of that kind and English name show
        (tools/mods/names.py, plan/261126-1044/D6)."""
        from tools.mods import names  # it imports this module
        english, spanish = self.translation_states
        found: dict[tuple[str, str], set[str]] = defaultdict(set)
        for flat, (rec, _file) in english.flat.items():
            shown = spanish.flat.get(flat)
            kind = names.kind_of(rec)
            if shown is None or kind is None:
                continue
            name, spanish_name = str(rec.get('name') or ''), str(shown[0].get('name') or '')
            if name and spanish_name:
                found[(kind, name)].add(spanish_name)
        return {key: frozenset(value) for key, value in found.items()}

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

    @held_property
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
        pairs = self.es_to_en.get(fold(topic), set())
        names = pairs | {fold(topic)}
        held = self.held_copies.get((fold(topic), fold(rid)), ('', []))[0] \
            if len(pairs) > 1 else ''
        # The copy the parent holds first, then a fixed order.
        for english in sorted(names, key=lambda name: (name != held, name)):
            found = self.english_state.topics.get(english)
            line = found.order.lines.get(fold(rid)) if found is not None else None
            if found is not None and line is not None and not line.deleted:
                return str(found.record.get('id')), str(line.record.get('id'))
        return None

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

    @held_property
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

    @held_property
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

    @held_property
    def clip_owners(self) -> dict[str, list[Record]]:
        """Folded clip key -> the parent's lines that own that Spanish clip,
        in load order: each live line on its path, less a female twin that
        plays its male line's clip, which owns none (DEC-0415)."""
        out: dict[str, list[Record]] = defaultdict(list)
        clips = self.spanish_clips
        # The walked files, not the loaded ones: a mod ancestor's shipped
        # plugin restates each line twice (`spanish`).
        for content in self.parent_plugins:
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

    @held_property
    def clip_says(self) -> dict[str, list[str]]:
        """Folded clip key -> what each Say of the parent's live scripts
        that plays that Spanish clip speaks
        (tools/voice/ui/catalog.py#say_text), in load order: the text of a
        clip no line owns (`clip_owners`), as core's followers' "Gracias."
        on Flw_DM004."""
        # Local: the voice catalog is needed only on a line with no owner.
        from tools.voice import box_says
        from tools.voice.ui.catalog import box_links, parse_says, say_text
        clips = self.spanish_clips
        scripts: dict[str, Record] = {}
        for content in self.parent_plugins:
            for rec in content.records:
                if rec.get('type') == 'Script':
                    scripts[str(rec.get('id') or '').casefold()] = rec
        links = box_links(box_says.tables(self.layout, self.parent))
        out: dict[str, list[str]] = defaultdict(list)
        for rec in scripts.values():
            if merge.deleted(rec):
                continue
            for say in parse_says(str(rec.get('text') or '')):
                key = clip_key(say.sound)
                if key and key in clips:
                    out[key].append(say_text(str(rec.get('id') or ''), say, links))
        return dict(out)

    @held_property
    def parent_said(self) -> dict[said_table.Key, said_table.Said]:
        """The parent's `said` rows (tools/tree/said.py): what the recording
        of each of its lines says; a malformed row is the `said` check's."""
        return said_table.read(self.layout, self.parent)[0]

    @held_property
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
                # Each line follows the one before it here, whatever its
                # prev_id: a copy a mod ancestor's build carries holds its
                # line's prev_id (`carried_in_place`).
                copied = align.sex_copy_of(after(rec, prev),
                                           after(prev, before) if prev is not None else None,
                                           before)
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
                row = said.get((fold(topic), partner.id))
                if row is not None:
                    texts.add(row.english)
                for text in sorted(texts - {''}):
                    out[(key, text)].append(partner)
        return dict(out)


def logic(rec: Record) -> dict[str, Any]:
    """What decides who says a line and when (`LOGIC`), without a sex
    split's PcSex filter and the slots, which a split may shift."""
    out = {name: rec.get(name) or None for name in LOGIC}
    out['filters'] = [{k: v for k, v in item.items() if k != 'index'}
                      for item in rec.get('filters') or [] if item.get('function') != align.PC_SEX]
    return out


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


def after(rec: Record, prev: Record | None) -> Record:
    """`rec` with its prev_id the id of `prev`, the line the engine holds
    before it: the link the sex-copy tests (align.sex_copy_of) read."""
    if prev is None or fold(rec.get('prev_id')) == fold(prev.get('id')):
        return rec
    return dict(rec, prev_id=prev.get('id'))


def carried_in_place(records: list[Record]) -> list[Record]:
    """A mod ancestor's built records in the engine's order. Its build
    writes the copies of a split line it moves before the line, the last
    copy first, each with the line's new prev_id
    (tools/mods/generate.py#Generator.carry); the engine inserts each right
    after that prev_id, so it holds the line, then its copies in turn
    (references/openmw components/esm3/infoorder.hpp#InfoOrder::insertInfo).
    Each run of live INFOs that share a prev_id is turned around and
    relinked so (`after`), as the build's own `place` gives no two other
    lines one prev_id."""
    out: list[Record] = []
    n = 0
    while n < len(records):
        rec, end = records[n], n + 1
        if rec.get('type') == 'DialogueInfo' and not merge.deleted(rec):
            link = fold(rec.get('prev_id'))
            while end < len(records) and records[end].get('type') == 'DialogueInfo' \
                    and not merge.deleted(records[end]) \
                    and fold(records[end].get('prev_id')) == link:
                end += 1
        run = records[n:end][::-1]
        out += run[:1] + [after(line, run[k]) for k, line in enumerate(run[1:])]
        n = end
    return out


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

